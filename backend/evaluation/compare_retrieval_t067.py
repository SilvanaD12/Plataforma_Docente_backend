"""Comparación reproducible de recuperación: BM25, densa (gemini-embedding-001),
TF-IDF léxico (referencia), RRF (BM25 + densa) y combinación convexa (BM25 + densa).

Requiere la variable de entorno GEMINI_API_KEY (o GOOGLE_API_KEY) para el método `densa`.
Nota metodológica: en muestras pequeñas (5 casos puntuados C-01..C-05), las variaciones
de MRR o Recall@k pueden deberse a un solo caso.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import re
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from platform5e.domain.materials.text_analysis import retrieve_relevant_chunks
from pptx import Presentation
from pypdf import PdfReader

DEFAULT_EMBEDDING_MODEL = "gemini-embedding-001"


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


def _cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    if na == 0.0 or nb == 0.0:
        return 0.0
    return dot / (na * nb)


def _get_genai_client():
    from google import genai  # import tardío para no fallar al importar sin red

    api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
    if not api_key:
        raise RuntimeError(
            "Falta GEMINI_API_KEY (o GOOGLE_API_KEY) en el entorno para calcular embeddings densos."
        )
    return genai.Client(api_key=api_key)


def embed_texts(
    client: Any,
    texts: list[str],
    model: str = DEFAULT_EMBEDDING_MODEL,
    batch_size: int = 20,
    pause_seconds: float = 15.0,
) -> list[list[float]]:
    vectors: list[list[float]] = []
    total = len(texts)
    for start in range(0, total, batch_size):
        batch = texts[start : start + batch_size]
        attempt = 0
        while True:
            try:
                resp = client.models.embed_content(model=model, contents=batch)
                for emb in resp.embeddings:
                    vectors.append(list(emb.values))
                print(f"Embedded {min(start + batch_size, total)}/{total} texts...")
                break
            except Exception as exc:
                attempt += 1
                msg = str(exc)
                if "429" in msg or "RESOURCE_EXHAUSTED" in msg:
                    wait = 20.0 * attempt
                    print(f"Rate limit (429) hit. Waiting {wait:.0f}s before retry #{attempt}...")
                    time.sleep(wait)
                    if attempt >= 5:
                        raise
                else:
                    raise
        if start + batch_size < total:
            time.sleep(pause_seconds)
    return vectors


def dense_cosine_retrieve(
    query_vec: list[float],
    chunks: list[dict[str, Any]],
    chunk_vecs: dict[str, list[float]],
    top_k: int,
) -> list[tuple[dict[str, Any], float]]:
    scored: list[tuple[dict[str, Any], float]] = []
    for chunk in chunks:
        cvec = chunk_vecs[chunk["id"]]
        sim = _cosine(query_vec, cvec)
        scored.append((chunk, round(sim, 6)))
    scored.sort(key=lambda pair: pair[1], reverse=True)
    return scored[:top_k]


def lexical_tfidf_cosine(query: str, chunks: list[dict[str, Any]], top_k: int) -> list[tuple[dict[str, Any], float]]:
    """Similitud coseno TF-IDF léxica local (método adicional de referencia)."""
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
    dense_list: list[dict[str, Any]],
    top_k: int,
    rrf_k: int = 60,
) -> list[dict[str, Any]]:
    scores: dict[str, float] = {}
    by_id: dict[str, dict[str, Any]] = {}
    for rank, item in enumerate(bm25_list):
        cid = item["id"]
        by_id[cid] = item
        scores[cid] = scores.get(cid, 0.0) + 1.0 / (rrf_k + rank + 1)
    for rank, item in enumerate(dense_list):
        cid = item["id"]
        by_id[cid] = item
        scores[cid] = scores.get(cid, 0.0) + 1.0 / (rrf_k + rank + 1)
    ranked = sorted(scores.items(), key=lambda kv: kv[1], reverse=True)[:top_k]
    return [{**by_id[cid], "score": round(sc, 6)} for cid, sc in ranked]


def fuse_convex(
    bm25_scored: list[tuple[dict[str, Any], float]],
    dense_scored: list[tuple[dict[str, Any], float]],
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
    d_norm = norm_map(dense_scored)
    by_id: dict[str, dict[str, Any]] = {c["id"]: c for c, _ in bm25_scored}
    for c, _ in dense_scored:
        by_id.setdefault(c["id"], c)
    all_ids = set(b_norm) | set(d_norm)
    combined = [
        (cid, alpha * d_norm.get(cid, 0.0) + (1.0 - alpha) * b_norm.get(cid, 0.0))
        for cid in all_ids
    ]
    combined.sort(key=lambda kv: kv[1], reverse=True)
    return [{**by_id[cid], "score": round(sc, 6)} for cid, sc in combined[:top_k]]


def evaluate(
    cases_path: Path,
    corpus_dir: Path,
    alpha: float = 0.5,
    rrf_k: int = 60,
    embedding_model: str = DEFAULT_EMBEDDING_MODEL,
) -> dict[str, Any]:
    payload = json.loads(cases_path.read_text(encoding="utf-8"))
    all_chunks = build_chunks(corpus_dir)

    client = _get_genai_client()
    chunk_texts = [c["text"] for c in all_chunks]
    chunk_embeddings = embed_texts(client, chunk_texts, model=embedding_model)
    chunk_vecs = {c["id"]: vec for c, vec in zip(all_chunks, chunk_embeddings)}

    queries = [case["instructions"] for case in payload["cases"]]
    query_embeddings = embed_texts(client, queries, model=embedding_model)

    methods = ["bm25", "densa", "rrf", "convex", "lexica_tfidf"]
    metrics: dict[str, dict[str, list[float]]] = {
        m: {"recall_at_k": [], "mrr": [], "doc_precision_at_k": []} for m in methods
    }
    no_evidence_check: dict[str, int] = {m: 0 for m in methods}
    per_case: list[dict[str, Any]] = []

    for case, q_vec in zip(payload["cases"], query_embeddings):
        allowed_docs = set(case.get("documents") or [])
        scoped_chunks = [c for c in all_chunks if not allowed_docs or c["document_name"] in allowed_docs]
        k = int(case.get("topK") or 5)
        query = case["instructions"]
        expected_doc = case.get("sourceDocument")

        # BM25
        bm25_raw = retrieve_relevant_chunks(query, scoped_chunks, top_k=k)
        bm25_pairs = [(c, float(c.get("relevance", 0.0))) for c in bm25_raw]

        # Densa (gemini-embedding-001 + coseno)
        dense_pairs = dense_cosine_retrieve(q_vec, scoped_chunks, chunk_vecs, top_k=k)
        dense_raw = [{**c, "score": s} for c, s in dense_pairs]

        # Fusión BM25 + densa
        rrf_raw = fuse_rrf(bm25_raw, dense_raw, top_k=k, rrf_k=rrf_k)
        convex_raw = fuse_convex(bm25_pairs, dense_pairs, top_k=k, alpha=alpha)

        # TF-IDF (referencia adicional)
        tfidf_pairs = lexical_tfidf_cosine(query, scoped_chunks, top_k=k)
        tfidf_raw = [{**c, "score": s} for c, s in tfidf_pairs]

        by_method = {
            "bm25": bm25_raw,
            "densa": dense_raw,
            "rrf": rrf_raw,
            "convex": convex_raw,
            "lexica_tfidf": tfidf_raw,
        }

        if case.get("expect") == "no_evidence":
            case_flags = {}
            for m, ranked in by_method.items():
                has_target = any(item["document_name"] == expected_doc for item in ranked)
                passed = 1 if not has_target else 0
                no_evidence_check[m] = passed
                case_flags[m] = {"no_evidence_pass": passed}
            per_case.append({"id": case["id"], "expect": "no_evidence", "results": case_flags})
            continue

        case_scores: dict[str, Any] = {}
        for m, ranked in by_method.items():
            docs = [item["document_name"] for item in ranked]
            recall_k = 1.0 if expected_doc in docs else 0.0
            rr = 0.0
            for idx, d in enumerate(docs, start=1):
                if d == expected_doc:
                    rr = 1.0 / idx
                    break
            prec = sum(1.0 for d in docs if d == expected_doc) / max(1, len(docs))
            metrics[m]["recall_at_k"].append(recall_k)
            metrics[m]["mrr"].append(rr)
            metrics[m]["doc_precision_at_k"].append(prec)
            case_scores[m] = {
                "recall_at_k": recall_k,
                "mrr": round(rr, 4),
                "doc_precision_at_k": round(prec, 4),
                "top_docs": docs,
            }
        per_case.append({"id": case["id"], "sourceDocument": expected_doc, "topK": k, "results": case_scores})

    summary = {}
    for m in methods:
        vals = metrics[m]
        n = max(1, len(vals["recall_at_k"]))
        summary[m] = {
            "recall_at_k": round(sum(vals["recall_at_k"]) / n, 4),
            "mrr": round(sum(vals["mrr"]) / n, 4),
            "doc_precision_at_k": round(sum(vals["doc_precision_at_k"]) / n, 4),
            "c06_no_evidence_pass": no_evidence_check[m],
        }

    return {
        "metadata": {
            "date": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
            "embedding_model": embedding_model,
            "fusion_inputs": ["bm25", "densa"],
            "alpha": alpha,
            "rrf_k": rrf_k,
            "num_chunks": len(all_chunks),
            "num_cases_scored": len(metrics["bm25"]["recall_at_k"]),
            "cases_file": str(cases_path),
            "corpus_dir": str(corpus_dir),
        },
        "summary": summary,
        "cases": per_case,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--cases", type=Path, default=Path("backend/evaluation/cases_t067.json"))
    parser.add_argument("--corpus", type=Path, default=Path("backend/evaluation/corpus_t067"))
    parser.add_argument("--alpha", type=float, default=0.5)
    parser.add_argument("--rrf-k", type=int, default=60)
    parser.add_argument("--embedding-model", type=str, default=DEFAULT_EMBEDDING_MODEL)
    parser.add_argument(
        "--out",
        type=Path,
        default=Path("docs/evidence/calidad-ia/recuperacion-comparada/results_t067.json"),
    )
    args = parser.parse_args()
    result = evaluate(
        args.cases,
        args.corpus,
        alpha=args.alpha,
        rrf_k=args.rrf_k,
        embedding_model=args.embedding_model,
    )
    print(json.dumps(result, indent=2, ensure_ascii=False))
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()