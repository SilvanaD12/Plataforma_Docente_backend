"""Calcula métricas agregadas por escalón a partir de un archivo JTL de JMeter.

Genera <prefijo>-tiers.csv, <prefijo>-tiers.md y <prefijo>-endpoints.md en la carpeta indicada.
"""
from __future__ import annotations

import argparse
import csv
from dataclasses import dataclass
from pathlib import Path
import re
from typing import Sequence


TIER_DEFINITIONS = [
    ("Tier 1", 50, "Tier-1-50-Threads"),
    ("Tier 2", 100, "Tier-2-100-Threads"),
    ("Tier 3", 200, "Tier-3-200-Threads"),
    ("Tier 4", 400, "Tier-4-400-Threads"),
    ("Tier 5", 800, "Tier-5-800-Threads"),
]


@dataclass
class TierMetrics:
    tier: str
    threads: int
    samples: int
    duration_s: float
    rps: float
    mean_ms: float
    p50_ms: float
    p95_ms: float
    max_ms: float
    error_pct: float
    error_count: int
    expected_429_pct: float
    expected_429_count: int
    sla_status: str
    rate_limit_429_count: int = 0
    active_requests_429_count: int = 0
    unclassified_429_count: int = 0


@dataclass
class EndpointMetrics:
    endpoint: str
    samples: int
    error_count: int
    error_pct: float
    expected_429_count: int
    expected_429_pct: float
    rate_limit_429_count: int
    active_requests_429_count: int
    unclassified_429_count: int


def is_expected_429(response_code: str) -> bool:
    return response_code.strip() == "429"


def classify_429_message(response_message: str | None) -> str:
    msg = (response_message or "").strip()
    if "RATE_LIMIT_EXCEEDED" in msg:
        return "rate_limit"
    if "TOO_MANY_ACTIVE_REQUESTS" in msg:
        return "active_requests"
    return "unclassified"


def is_server_or_network_error(response_code: str, success_str: str) -> bool:
    code = response_code.strip()
    success = success_str.strip().lower() == "true"
    if is_expected_429(code):
        return False
    if code.startswith("5"):
        return True
    if not success:
        return True
    return False


def calculate_percentile(sorted_values: Sequence[float], percentile: float) -> float:
    if not sorted_values:
        return 0.0
    n = len(sorted_values)
    index = int(n * percentile)
    return sorted_values[min(index, n - 1)]


def format_thousand(value: int) -> str:
    return f"{value:,}".replace(",", " ")


def format_ms(value: float) -> str:
    return f"{int(round(value)):,} ms".replace(",", " ")


def read_jtl_rows(jtl_path: Path) -> list[dict[str, str]]:
    with open(jtl_path, "r", encoding="utf-8", errors="replace") as f:
        return list(csv.DictReader(f))


def group_rows_by_tier(rows: list[dict[str, str]]) -> dict[str, list[dict[str, str]]]:
    grouped_rows: dict[str, list[dict[str, str]]] = {
        prefix: [] for _, _, prefix in TIER_DEFINITIONS
    }
    for row in rows:
        thread_name = row.get("threadName", "").strip()
        for _, _, prefix in TIER_DEFINITIONS:
            if thread_name.startswith(prefix):
                grouped_rows[prefix].append(row)
                break
    return grouped_rows


def parse_jtl_file(jtl_path: Path) -> dict[str, list[dict[str, str]]]:
    return group_rows_by_tier(read_jtl_rows(jtl_path))


def _count_status_outcomes(rows: list[dict[str, str]]) -> tuple[int, int, int, int, int]:
    """Cuenta errores, 429 totales y el desglose por código de 429."""
    error_count = 0
    expected_429_count = 0
    rate_limit_429_count = 0
    active_requests_429_count = 0
    unclassified_429_count = 0

    for r in rows:
        code = r.get("responseCode", "")
        success = r.get("success", "true")
        if is_expected_429(code):
            expected_429_count += 1
            kind = classify_429_message(r.get("responseMessage"))
            if kind == "rate_limit":
                rate_limit_429_count += 1
            elif kind == "active_requests":
                active_requests_429_count += 1
            else:
                unclassified_429_count += 1
        elif is_server_or_network_error(code, success):
            error_count += 1

    return (
        error_count,
        expected_429_count,
        rate_limit_429_count,
        active_requests_429_count,
        unclassified_429_count,
    )


def compute_tier_metrics(
    tier_name: str,
    threads: int,
    rows: list[dict[str, str]],
    p95_limit_ms: float = 5000.0,
    error_limit_pct: float = 5.0,
) -> TierMetrics:
    samples = len(rows)
    if samples == 0:
        return TierMetrics(
            tier=tier_name,
            threads=threads,
            samples=0,
            duration_s=0.0,
            rps=0.0,
            mean_ms=0.0,
            p50_ms=0.0,
            p95_ms=0.0,
            max_ms=0.0,
            error_pct=0.0,
            error_count=0,
            expected_429_pct=0.0,
            expected_429_count=0,
            sla_status="No ejecutado (parada automática)",
        )

    timestamps = [int(r["timeStamp"]) for r in rows if r.get("timeStamp")]
    elapsed_times = [float(r["elapsed"]) for r in rows if r.get("elapsed")]

    first_ts = min(timestamps) if timestamps else 0
    last_ts = max(timestamps) if timestamps else 0
    duration_s = (last_ts - first_ts) / 1000.0 if last_ts > first_ts else 0.0

    rps = samples / duration_s if duration_s > 0 else 0.0

    elapsed_sorted = sorted(elapsed_times)
    mean_ms = sum(elapsed_sorted) / samples if samples > 0 else 0.0
    p50_ms = calculate_percentile(elapsed_sorted, 0.50)
    p95_ms = calculate_percentile(elapsed_sorted, 0.95)
    max_ms = max(elapsed_sorted) if elapsed_sorted else 0.0

    (
        error_count,
        expected_429_count,
        rate_limit_429_count,
        active_requests_429_count,
        unclassified_429_count,
    ) = _count_status_outcomes(rows)

    error_pct = (error_count * 100.0) / samples
    expected_429_pct = (expected_429_count * 100.0) / samples

    if p95_ms > p95_limit_ms or error_pct > error_limit_pct:
        sla_status = "**Punto de quiebre alcanzado** (`p95 > 5 s`)"
    else:
        sla_status = "**Cumple SLA** (`p95 ≤ 5 s`, err `≤ 5 %`)"

    return TierMetrics(
        tier=tier_name,
        threads=threads,
        samples=samples,
        duration_s=duration_s,
        rps=rps,
        mean_ms=mean_ms,
        p50_ms=p50_ms,
        p95_ms=p95_ms,
        max_ms=max_ms,
        error_pct=error_pct,
        error_count=error_count,
        expected_429_pct=expected_429_pct,
        expected_429_count=expected_429_count,
        sla_status=sla_status,
        rate_limit_429_count=rate_limit_429_count,
        active_requests_429_count=active_requests_429_count,
        unclassified_429_count=unclassified_429_count,
    )


def compute_endpoint_metrics(rows: list[dict[str, str]]) -> list[EndpointMetrics]:
    grouped: dict[str, list[dict[str, str]]] = {}
    for row in rows:
        label = (row.get("label") or "").strip() or "(sin etiqueta)"
        grouped.setdefault(label, []).append(row)

    results: list[EndpointMetrics] = []
    for endpoint in sorted(grouped):
        ep_rows = grouped[endpoint]
        samples = len(ep_rows)
        (
            error_count,
            expected_429_count,
            rate_limit_429_count,
            active_requests_429_count,
            unclassified_429_count,
        ) = _count_status_outcomes(ep_rows)
        results.append(
            EndpointMetrics(
                endpoint=endpoint,
                samples=samples,
                error_count=error_count,
                error_pct=(error_count * 100.0) / samples if samples > 0 else 0.0,
                expected_429_count=expected_429_count,
                expected_429_pct=(expected_429_count * 100.0) / samples if samples > 0 else 0.0,
                rate_limit_429_count=rate_limit_429_count,
                active_requests_429_count=active_requests_429_count,
                unclassified_429_count=unclassified_429_count,
            )
        )
    return results


def summarize_jtl(
    jtl_path: Path | str,
    output_dir: Path | str,
    prefix: str | None = None,
) -> list[TierMetrics]:
    jtl_file = Path(jtl_path)
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    if prefix and prefix.strip():
        run_prefix = prefix.strip()
    else:
        match = re.search(r"run(\d+)", jtl_file.name, re.IGNORECASE)
        run_prefix = f"run{match.group(1)}" if match else jtl_file.stem

    all_rows = read_jtl_rows(jtl_file)
    grouped_rows = group_rows_by_tier(all_rows)

    metrics_list: list[TierMetrics] = []
    for tier_name, threads, tier_prefix in TIER_DEFINITIONS:
        metrics = compute_tier_metrics(
            tier_name=tier_name,
            threads=threads,
            rows=grouped_rows.get(tier_prefix, []),
        )
        metrics_list.append(metrics)

    csv_path = out_dir / f"{run_prefix}-tiers.csv"
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([
            "tier",
            "threads",
            "samples",
            "duration_s",
            "rps",
            "mean_ms",
            "p50_ms",
            "p95_ms",
            "max_ms",
            "error_pct",
            "error_count",
            "expected_429_pct",
            "expected_429_count",
            "rate_limit_429_count",
            "active_requests_429_count",
            "unclassified_429_count",
            "sla_status",
        ])
        for m in metrics_list:
            writer.writerow([
                m.tier,
                m.threads,
                m.samples,
                f"{m.duration_s:.2f}",
                f"{m.rps:.2f}",
                f"{m.mean_ms:.2f}",
                f"{m.p50_ms:.2f}",
                f"{m.p95_ms:.2f}",
                f"{m.max_ms:.2f}",
                f"{m.error_pct:.2f}",
                m.error_count,
                f"{m.expected_429_pct:.2f}",
                m.expected_429_count,
                m.rate_limit_429_count,
                m.active_requests_429_count,
                m.unclassified_429_count,
                m.sla_status.replace("*", "").replace("`", ""),
            ])

    md_path = out_dir / f"{run_prefix}-tiers.md"
    with open(md_path, "w", encoding="utf-8") as f:
        f.write(
            "| Escalón (Tier) | Hilos concurrentes | Peticiones totales | Duración (s) | Throughput (RPS) | "
            "Latencia Media (ms) | Latencia P50 (ms) | Latencia P95 (ms) | Latencia Máx (ms) | "
            "Errores 5xx/Timeout (%) | 429 Esperados (%) | 429 RATE_LIMIT_EXCEEDED | "
            "429 TOO_MANY_ACTIVE_REQUESTS | 429 Sin clasificar | Estado SLA |\n"
        )
        f.write(
            "| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |\n"
        )
        for m in metrics_list:
            if m.samples == 0:
                f.write(
                    f"| **{m.tier}** | {m.threads} | — | — | — | — | — | — | — | — | — | — | — | — | {m.sla_status} |\n"
                )
            else:
                p95_str = format_ms(m.p95_ms)
                p95_fmt = f"**{p95_str}**" if m.p95_ms > 5000.0 else p95_str
                f.write(
                    f"| **{m.tier}** | {m.threads} | {format_thousand(m.samples)} | {m.duration_s:.1f} s | "
                    f"{m.rps:.2f} req/s | {m.mean_ms:.1f} ms | {format_ms(m.p50_ms)} | {p95_fmt} | "
                    f"{format_ms(m.max_ms)} | {m.error_pct:.2f} % ({m.error_count}) | "
                    f"{m.expected_429_pct:.2f} % ({m.expected_429_count}) | {m.rate_limit_429_count} | "
                    f"{m.active_requests_429_count} | {m.unclassified_429_count} | {m.sla_status} |\n"
                )

    endpoint_metrics = compute_endpoint_metrics(all_rows)
    total_samples = sum(e.samples for e in endpoint_metrics)
    total_errors = sum(e.error_count for e in endpoint_metrics)
    total_429 = sum(e.expected_429_count for e in endpoint_metrics)
    total_rl = sum(e.rate_limit_429_count for e in endpoint_metrics)
    total_active = sum(e.active_requests_429_count for e in endpoint_metrics)
    total_unclassified = sum(e.unclassified_429_count for e in endpoint_metrics)
    total_err_pct = (total_errors * 100.0) / total_samples if total_samples > 0 else 0.0
    total_429_pct = (total_429 * 100.0) / total_samples if total_samples > 0 else 0.0

    endpoints_md_path = out_dir / f"{run_prefix}-endpoints.md"
    with open(endpoints_md_path, "w", encoding="utf-8") as f:
        f.write(f"# Desglose por endpoint ({run_prefix})\n\n")
        f.write(
            "| Endpoint | Muestras | Errores 5xx/Timeout (%) | 429 Total (%) | "
            "429 RATE_LIMIT_EXCEEDED | 429 TOO_MANY_ACTIVE_REQUESTS | 429 Sin clasificar |\n"
        )
        f.write("| :--- | :---: | :---: | :---: | :---: | :---: | :---: |\n")
        for e in endpoint_metrics:
            f.write(
                f"| `{e.endpoint}` | {format_thousand(e.samples)} | "
                f"{e.error_pct:.2f} % ({e.error_count}) | "
                f"{e.expected_429_pct:.2f} % ({e.expected_429_count}) | "
                f"{e.rate_limit_429_count} | {e.active_requests_429_count} | {e.unclassified_429_count} |\n"
            )
        f.write(
            f"| **Total Global** | **{format_thousand(total_samples)}** | "
            f"**{total_err_pct:.2f} % ({total_errors})** | "
            f"**{total_429_pct:.2f} % ({total_429})** | "
            f"**{total_rl}** | **{total_active}** | **{total_unclassified}** |\n"
        )

    return metrics_list


def main() -> None:
    parser = argparse.ArgumentParser(description="Resume resultados de JMeter agrupados por escalón.")
    parser.add_argument("--jtl", required=True, type=Path, help="Ruta al archivo JTL en formato CSV.")
    parser.add_argument("--out", required=True, type=Path, help="Carpeta de salida para CSV y MD.")
    parser.add_argument("--prefix", default=None, help="Prefijo opcional para los archivos de salida.")
    args = parser.parse_args()

    summarize_jtl(args.jtl, args.out, prefix=args.prefix)
    print(f"Resumen generado exitosamente en {args.out}")


if __name__ == "__main__":
    main()
