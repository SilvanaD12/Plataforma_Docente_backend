"""GEN-P4: estadística de la repetición entre tipos, con y sin plan, a partir de informes ya guardados.

Solo lee los JSON de measure_duplication.py: no llama a ninguna API ni genera nada.

    python evaluation/p4_stats.py                     # informes v6 de docs/evidence/calidad-ia/GEN-P4
    python evaluation/p4_stats.py --baseline a.json --plan b.json --out stats.json

Sin --baseline/--plan usa el recálculo con embeddings (`v6-gemini-baseline.json`, `v6-gemini-plan.json`) si existe, y
si no los informes de generación (`v6-gemini-*-gen.json`, similitud léxica, provisional).

**Métrica por corrida:** oraciones con una casi igual en un recurso de otro tipo ÷ oraciones de la corrida
(`runs[].sentences.crossType`). Se calcula para todos los recursos y para aiOnly (solo los recursos que redactó el
modelo: `runs[].aiOnly.sentences`). Una corrida sin oraciones en un grupo queda fuera de ese grupo y se avisa.

**Prueba:** U de Mann–Whitney con la hipótesis de que con plan hay menos repetición que sin plan (unilateral) y la
bilateral. U es la de la línea base, como en la celda 6 del notebook de validación. Con scipy: exacta si no hay
empates; con empates, aproximación normal con corrección por empates y por continuidad (lo que hace scipy). Sin
scipy: siempre la aproximación normal, y se avisa.

**p exacto por permutación (el que se informa):** con muestras chicas y muchos empates (varias corridas con tasa 0)
la aproximación normal se aleja del valor real. Por eso también se calcula el p exacto: se recorren todas las formas
de repartir las corridas entre los dos grupos (C(18, 8) = 43 758 con n = 10 y 8) y se cuenta en cuántas U es al menos
tan extrema como la observada. No necesita scipy. Con más de MAX_PERMUTATIONS repartos se omite.

**Tamaño del efecto:** correlación biserial por rangos, 2U/(n₁n₂) − 1 (positiva: la línea base repite más), y
r = z/√N, con z de U con corrección por empates y sin corrección por continuidad.
"""

from __future__ import annotations

import argparse
import itertools
import json
import math
import statistics
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any

EVIDENCE = Path(__file__).resolve().parents[2] / "docs" / "evidence" / "calidad-ia" / "GEN-P4"
RECOMPUTED = ("v6-gemini-baseline.json", "v6-gemini-plan.json")
GENERATED = ("v6-gemini-baseline-gen.json", "v6-gemini-plan-gen.json")
GROUPS = ("all", "aiOnly")
MAX_PERMUTATIONS = 2_000_000

try:
    from scipy.stats import mannwhitneyu
except ImportError:  # pragma: no cover - depende del entorno
    mannwhitneyu = None


def default_reports(folder: Path = EVIDENCE) -> tuple[Path, Path, bool]:
    """(línea base, plan, recalculados): los recalculados con embeddings si existen los dos; si no, los -gen."""
    baseline, plan = (folder / name for name in RECOMPUTED)
    if baseline.exists() and plan.exists():
        return baseline, plan, True
    return folder / GENERATED[0], folder / GENERATED[1], False


def run_rates(report: dict[str, Any], group: str) -> tuple[list[float], list[str]]:
    """La tasa crossType de cada corrida del grupo, y las corridas que quedaron fuera por no tener oraciones."""
    rates, skipped = [], []
    for position, run in enumerate(report["runs"], start=1):
        sentences = run["sentences"] if group == "all" else (run.get("aiOnly") or {}).get("sentences") or {}
        total = sentences.get("sentences", 0)
        if not total:
            skipped.append(run.get("requestId") or f"corrida {position}")
            continue
        rates.append(sentences["crossType"]["nearDuplicateSentences"] / total)
    return rates, skipped


def _ranks(values: Sequence[float]) -> list[float]:
    order = sorted(range(len(values)), key=lambda i: values[i])
    ranks = [0.0] * len(values)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and values[order[j + 1]] == values[order[i]]:
            j += 1
        for k in range(i, j + 1):
            ranks[order[k]] = (i + j) / 2 + 1
        i = j + 1
    return ranks


def _normal_parts(x: Sequence[float], y: Sequence[float]) -> tuple[float, float, float]:
    """U de x, su media y su desviación con corrección por empates."""
    n1, n2 = len(x), len(y)
    ranks = _ranks(list(x) + list(y))
    u = sum(ranks[:n1]) - n1 * (n1 + 1) / 2
    n = n1 + n2
    ties = {}
    for value in list(x) + list(y):
        ties[value] = ties.get(value, 0) + 1
    tie_term = sum(t**3 - t for t in ties.values())
    sigma = math.sqrt(n1 * n2 / 12 * ((n + 1) - tie_term / (n * (n - 1))))
    return u, n1 * n2 / 2, sigma


def _normal_sf(z: float) -> float:
    return 0.5 * math.erfc(z / math.sqrt(2))


def exact_permutation(baseline: Sequence[float], plan: Sequence[float]) -> tuple[float, float] | None:
    """p unilateral (U de la línea base ≥ la observada) y bilateral (|U − media| ≥ la observada), por permutación
    exacta con rangos medios (válida con empates). None si hay más de MAX_PERMUTATIONS repartos."""
    n1, n = len(baseline), len(baseline) + len(plan)
    if math.comb(n, n1) > MAX_PERMUTATIONS:
        return None
    ranks = _ranks(list(baseline) + list(plan))
    offset, mean = n1 * (n1 + 1) / 2, n1 * len(plan) / 2
    observed = sum(ranks[:n1]) - offset
    eps = 1e-9
    greater = extreme = total = 0
    for chosen in itertools.combinations(ranks, n1):
        u = sum(chosen) - offset
        total += 1
        greater += u >= observed - eps
        extreme += abs(u - mean) >= abs(observed - mean) - eps
    return greater / total, extreme / total


def mann_whitney(baseline: Sequence[float], plan: Sequence[float], use_scipy: bool = True) -> dict[str, Any]:
    """U de la línea base, p unilateral (línea base > plan, es decir plan < línea base) y bilateral, y efecto."""
    n1, n2 = len(baseline), len(plan)
    u, mean, sigma = _normal_parts(baseline, plan)
    has_ties = len(set(baseline) | set(plan)) < n1 + n2
    z = (u - mean) / sigma if sigma else 0.0
    result: dict[str, Any] = {"nBaseline": n1, "nPlan": n2, "U": u, "ties": has_ties,
                              "rankBiserial": round(2 * u / (n1 * n2) - 1, 4), "rZ": round(z / math.sqrt(n1 + n2), 4)}
    if use_scipy and mannwhitneyu is not None:
        method = "asymptotic" if has_ties else "exact"
        one = mannwhitneyu(baseline, plan, alternative="greater", method=method)
        two = mannwhitneyu(baseline, plan, alternative="two-sided", method=method)
        result.update(pOneSided=float(one.pvalue), pTwoSided=float(two.pvalue),
                      method=f"scipy {method}" + (" (corrección por empates y continuidad)" if has_ties else ""))
    else:
        if not sigma:
            p_one, p_two = 1.0, 1.0
        else:
            p_one = _normal_sf((u - mean - 0.5) / sigma)  # continuidad hacia la media, como scipy
            p_two = min(1.0, 2 * _normal_sf((abs(u - mean) - 0.5) / sigma))
        result.update(pOneSided=p_one, pTwoSided=p_two,
                      method="aproximación normal sin scipy (corrección por empates y continuidad)")
    result["pOneSided"], result["pTwoSided"] = round(result["pOneSided"], 4), round(result["pTwoSided"], 4)
    exact = exact_permutation(baseline, plan)
    result["pOneSidedExact"], result["pTwoSidedExact"] = (None, None) if exact is None else (
        round(exact[0], 4), round(exact[1], 4))
    return result


def compare(baseline: dict[str, Any], plan: dict[str, Any], use_scipy: bool = True) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for group in GROUPS:
        base_rates, base_skipped = run_rates(baseline, group)
        plan_rates, plan_skipped = run_rates(plan, group)
        entry: dict[str, Any] = {
            "baselineRates": [round(r, 4) for r in base_rates], "planRates": [round(r, 4) for r in plan_rates],
            "medianBaseline": round(statistics.median(base_rates), 4) if base_rates else None,
            "medianPlan": round(statistics.median(plan_rates), 4) if plan_rates else None,
            "meanBaseline": round(statistics.fmean(base_rates), 4) if base_rates else None,
            "meanPlan": round(statistics.fmean(plan_rates), 4) if plan_rates else None,
            "skippedBaseline": base_skipped, "skippedPlan": plan_skipped,
        }
        if base_rates and plan_rates:
            entry["test"] = mann_whitney(base_rates, plan_rates, use_scipy)
        out[group] = entry
    return out


def per_run_rows(report: dict[str, Any]) -> list[dict[str, Any]]:
    rows = []
    for position, run in enumerate(report["runs"], start=1):
        generators = run.get("generators") or {}
        sentences, ai = run["sentences"], (run.get("aiOnly") or {}).get("sentences") or {}
        plan = run.get("planGenerator") or {}
        rows.append({
            "run": position, "ia": generators.get("aiSteps"), "respaldo": generators.get("fallbackSteps"),
            "plan": plan.get("source", "—"), "oraciones": sentences["sentences"],
            "entreTipos": sentences["crossType"]["nearDuplicateSentences"],
            "tasa": round(sentences["crossType"]["nearDuplicateSentences"] / sentences["sentences"], 4)
            if sentences["sentences"] else None,
            "oracionesIA": ai.get("sentences", 0),
            "entreTiposIA": (ai.get("crossType") or {}).get("nearDuplicateSentences", 0),
            "reexplicados": (run.get("conceptReexplanation") or {}).get("reexplained"),
        })
    return rows


def _pct(value: float | None) -> str:
    return "—" if value is None else f"{100 * value:.2f} %"


def render(baseline_path: Path, plan_path: Path, baseline: dict[str, Any], plan: dict[str, Any],
           result: dict[str, Any], recomputed: bool | None) -> str:
    lines = [f"Línea base: {baseline_path.name} ({len(baseline['runs'])} corridas) · similitud: {baseline['similarity']}",
             f"Con plan:   {plan_path.name} ({len(plan['runs'])} corridas) · similitud: {plan['similarity']}",
             f"Umbral de oración: {baseline['sentenceThreshold']} (línea base) / {plan['sentenceThreshold']} (plan)"]
    if recomputed is False:
        lines.append("AVISO: no hay recálculo con embeddings; las cifras son provisionales (similitud léxica).")
    if mannwhitneyu is None:
        lines.append("AVISO: scipy no está instalado; los valores p salen de la aproximación normal.")
    for name, report in (("Línea base", baseline), ("Con plan", plan)):
        lines += ["", f"{name}, por corrida:",
                  "  run  IA/resp  plan   oraciones  entre tipos  tasa      oraciones IA  entre tipos IA  reexplicados"]
        for row in per_run_rows(report):
            lines.append(f"  {row['run']:>3}  {row['ia']}/{row['respaldo']:<5}  {row['plan']:<5}  {row['oraciones']:>9}  "
                         f"{row['entreTipos']:>11}  {_pct(row['tasa']):>8}  {row['oracionesIA']:>12}  "
                         f"{row['entreTiposIA']:>14}  {row['reexplicados']!s:>12}")
    for group in GROUPS:
        entry = result[group]
        label = "Todos los recursos" if group == "all" else "aiOnly (solo recursos del modelo)"
        lines += ["", f"{label}:",
                  f"  mediana línea base {_pct(entry['medianBaseline'])} · mediana con plan {_pct(entry['medianPlan'])}",
                  f"  media línea base {_pct(entry['meanBaseline'])} · media con plan {_pct(entry['meanPlan'])}"]
        for side, skipped in (("línea base", entry["skippedBaseline"]), ("plan", entry["skippedPlan"])):
            if skipped:
                lines.append(f"  fuera por no tener oraciones ({side}): {', '.join(skipped)}")
        test = entry.get("test")
        if test:
            exact = ("  p exacto por permutación: unilateral = {:.4f} · bilateral = {:.4f}".format(
                test["pOneSidedExact"], test["pTwoSidedExact"]) if test["pOneSidedExact"] is not None
                else "  p exacto por permutación: omitido (demasiados repartos)")
            lines += [f"  n = {test['nBaseline']} frente a {test['nPlan']} · U = {test['U']:g}",
                      exact,
                      f"  {test['method']}: unilateral = {test['pOneSided']:.4f} · bilateral = {test['pTwoSided']:.4f}",
                      f"  biserial por rangos = {test['rankBiserial']:.2f} · r = z/√N = {test['rZ']:.2f}"]
    return "\n".join(lines)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--baseline", type=Path, help="informe de línea base (por defecto, los v6 de GEN-P4)")
    parser.add_argument("--plan", type=Path, help="informe con plan")
    parser.add_argument("--out", type=Path, help="guarda el resultado en JSON")
    args = parser.parse_args(argv)
    if bool(args.baseline) != bool(args.plan):
        parser.error("--baseline y --plan van juntos")
    if args.baseline:
        baseline_path, plan_path, recomputed = args.baseline, args.plan, None
    else:
        baseline_path, plan_path, recomputed = default_reports()
    baseline = json.loads(baseline_path.read_text(encoding="utf-8"))
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    result = compare(baseline, plan)
    print(render(baseline_path, plan_path, baseline, plan, result, recomputed))
    if args.out:
        payload = {"baseline": baseline_path.name, "plan": plan_path.name, "recomputed": recomputed,
                   "similarity": {"baseline": baseline["similarity"], "plan": plan["similarity"]},
                   "metric": "runs[].sentences.crossType: nearDuplicateSentences / sentences", **result}
        args.out.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
