"""Comparación léxica reproducible sin red (BM25 vs. TF-IDF coseno, RRF y combinación convexa).

Nota metodológica: `lexica_tfidf` calcula similitud coseno TF-IDF local (sin embeddings
ni pgvector). En muestras pequeñas (p. ej., 5 casos puntuados), las variaciones de MRR o
puntaje pueden deberse a un solo caso, por lo que no deben interpretarse como una
ventaja concluyente de un método sobre otro.
"""

from __future__ import annotations

import argparse
import json
import math
import re
from collections import Counter
from pathlib import Path
from typing import Any

from platform5e.domain.materials.text_analysis import retrieve_relevant_chunks
from pypdf import PdfReader
from pptx import Presentation


def extract_text(path: Path) -> str:
    suffix = path.suffix.lower()
    if suffix in {".txt", ".md"}:
        return path.read_text(encoding="utf-8", errors="ignore")
    if suffix == ".pdf":
        reader = PdfReader(str(path))
        return "\n".join((page.extract_text() or "") for page in reader.pages)
    if suffix == ".pptx":
        prs = Presentation(str(path))
        parts: list[str] = []
        for slide in prs.slides:
            for shape in slide.shapes:
                if shape.has_text_frame:
                    parts.append(shape.text_frame.text)
        return "\n".join(parts)
    return ""


def build_chunks(corpus_dir: Path, chunk_size: int = 500, overlap: int = 100) -> list[dict[str, Any]]:
    chunks: list[dict[str, Any]] = []
    for file_path in sorted(corpus_dir.iterdir()):
        if not file_path.is_file() or file_path.name.lower() == "readme.md":
            continue
        text = re.sub(r"\s+", " ", extract_text(file_path)).strip()
        if not text:
            continue
        step = max(1, chunk_size - overlap)
        idx = 0
        for start in range(0, len(text), step):
            piece = text[start : start + chunk_size].strip()
            if not piece:
                continue
            chunks.append(
                {
                    "id": f"{file_path.name}::c{idx}",
                    "document_name": file_path.name,
                    "text": piece,
                }
            )
            idx += 1
            if start + chunk_size >= len(text):
                break
    return chunks


def _tokens(text: str) -> list[str]:
    return re.findall(r"[a-z0-9áéíóúüñ]{2,}", text.lower())


def lexical_tfidf_cosine(query: str, chunks: list[dict[str, Any]], top_k: int) -> list[tuple[dict[str, Any], float]]:
    """Similitud coseno TF-IDF léxica local reproducible sin red."""
    doc_tokens = [_tokens(c["text"]) for c in chunks]
    q_counts = Counter(_tokens(query))
    if not q_counts or not chunks:
        return []
    n_docs = len(chunks)
    df: Counter[str] = Counter()
    for toks in doc_tokens:
        for term in set(toks):
            df[term] += 1

    def tfidf_vec(counts: Counter[str]) -> dict[str, float]:
        vec: dict[str, float] = {}
        for term, tf in counts.items():
            idf = math.log((1 + n_docs) / (1 + df.get(term, 0))) + 1.0
            vec[term] = (1.0 + math.log(tf)) * idf if tf > 0 else 0.0
        norm = math.sqrt(sum(v * v for v in vec.values())) or 1.0
        return {k: v / norm for k, v in vec.items()}

    q_vec = tfidf_vec(q_counts)
    scored: list[tuple[dict[str, Any], float]] = []
    for chunk, toks in zip(chunks, doc_tokens):
        d_vec = tfidf_vec(Counter(toks))
        sim = sum(weight * d_vec.get(term, 0.0) for term, weight in q_vec.items())
        scored.append((chunk, round(sim, 6)))
    scored.sort(key=lambda pair: pair[1], reverse=True)
    return scored[:top_k]


def fuse_rrf(
    bm25_list: list[dict[str, Any]],
    tfidf_list: list[dict[str, Any]],
    top_k: int,
    rrf_k: int = 60,
) -> list[dict[str, Any]]:
    scores: dict[str, float] = {}
    by_id: dict[str, dict[str, Any]] = {}
    for rank, item in enumerate(bm25_list):
        cid = item["id"]
        by_id[cid] = item
        scores[cid] = scores.get(cid, 0.0) + 1.0 / (rrf_k + rank + 1)
    for rank, item in enumerate(tfidf_list):
        cid = item["id"]
        by_id[cid] = item
        scores[cid] = scores.get(cid, 0.0) + 1.0 / (rrf_k + rank + 1)
    ranked = sorted(scores.items(), key=lambda kv: kv[1], reverse=True)[:top_k]
    return [{**by_id[cid], "score": round(sc, 6)} for cid, sc in ranked]


def fuse_convex(
    bm25_scored: list[tuple[dict[str, Any], float]],
    tfidf_scored: list[tuple[dict[str, Any], float]],
    top_k: int,
    alpha: float = 0.5,
) -> list[dict[str, Any]]:
    def norm_map(pairs: list[tuple[dict[str, Any], float]]) -> dict[str, float]:
        if not pairs:
            return {}
        vals = [s for _, s in pairs]
        lo, hi = min(vals), max(vals)
        span = (hi - lo) if hi > lo else 1.0
        return {c["id"]: (s - lo) / span for c, s in pairs}

    b_norm = norm_map(bm25_scored)
    t_norm = norm_map(tfidf_scored)
    by_id: dict[str, dict[str, Any]] = {c["id"]: c for c, _ in bm25_scored}
    for c, _ in tfidf_scored:
        by_id.setdefault(c["id"], c)
    all_ids = set(b_norm) | set(t_norm)
    combined = [
        (cid, alpha * t_norm.get(cid, 0.0) + (1.0 - alpha) * b_norm.get(cid, 0.0))
        for cid in all_ids
    ]
    combined.sort(key=lambda kv: kv[1], reverse=True)
    return [{**by_id[cid], "score": round(sc, 6)} for cid, sc in combined[:top_k]]


def evaluate(cases_path: Path, corpus_dir: Path, alpha: float = 0.5) -> dict[str, Any]:
    payload = json.loads(cases_path.read_text(encoding="utf-8"))
    all_chunks = build_chunks(corpus_dir)
    methods = ["bm25", "lexica_tfidf", "rrf", "convex"]
    metrics: dict[str, dict[str, list[float]]] = {
        m: {"hit_at_k": [], "mrr": [], "doc_precision_at_k": []} for m in methods
    }
    no_evidence_check: dict[str, int] = {m: 0 for m in methods}

    for case in payload["cases"]:
        allowed_docs = set(case.get("documents") or [])
        scoped_chunks = [c for c in all_chunks if not allowed_docs or c["document_name"] in allowed_docs]
        k = int(case.get("topK") or 5)
        query = case["instructions"]
        expected_doc = case.get("sourceDocument")

        bm25_raw = retrieve_relevant_chunks(query, scoped_chunks, top_k=k)
        bm25_pairs = [(c, float(c.get("relevance", 0.0))) for c in bm25_raw]
        tfidf_pairs = lexical_tfidf_cosine(query, scoped_chunks, top_k=k)
        tfidf_raw = [{**c, "score": s} for c, s in tfidf_pairs]
        rrf_raw = fuse_rrf(bm25_raw, tfidf_raw, top_k=k)
        convex_raw = fuse_convex(bm25_pairs, tfidf_pairs, top_k=k, alpha=alpha)

        by_method = {
            "bm25": bm25_raw,
            "lexica_tfidf": tfidf_raw,
            "rrf": rrf_raw,
            "convex": convex_raw,
        }

        if case.get("expect") == "no_evidence":
            for m, ranked in by_method.items():
                has_target = any(item["document_name"] == expected_doc for item in ranked)
                no_evidence_check[m] = 1 if not has_target else 0
            continue

        for m, ranked in by_method.items():
            docs = [item["document_name"] for item in ranked]
            hit = 1.0 if expected_doc in docs else 0.0
            rr = 0.0
            for idx, d in enumerate(docs, start=1):
                if d == expected_doc:
                    rr = 1.0 / idx
                    break
            prec = sum(1.0 for d in docs if d == expected_doc) / max(1, len(docs))
            metrics[m]["hit_at_k"].append(hit)
            metrics[m]["mrr"].append(rr)
            metrics[m]["doc_precision_at_k"].append(prec)

    summary = {}
    for m in methods:
        vals = metrics[m]
        n = max(1, len(vals["hit_at_k"]))
        summary[m] = {
            "hit_at_k": round(sum(vals["hit_at_k"]) / n, 4),
            "mrr": round(sum(vals["mrr"]) / n, 4),
            "doc_precision_at_k": round(sum(vals["doc_precision_at_k"]) / n, 4),
            "c06_no_evidence_pass": no_evidence_check[m],
        }
    return summary


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--cases", type=Path, default=Path("backend/evaluation/cases_t067.json"))
    parser.add_argument("--corpus", type=Path, default=Path("backend/evaluation/corpus_t067"))
    parser.add_argument("--alpha", type=float, default=0.5)
    parser.add_argument("--out", type=Path, default=None)
    args = parser.parse_args()
    result = evaluate(args.cases, args.corpus, alpha=args.alpha)
    print(json.dumps(result, indent=2, ensure_ascii=False))
    if args.out:
        args.out.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()