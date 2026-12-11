"""Continuous availability monitoring for QA-18: outages, MTTR and MTBF.

Polls a /health endpoint, applies the failure and recovery criteria of
docs/evidence/estres-y-disponibilidad/QA-18/criterios-mttr-mtbf.md (optionally combined with the per-second error rate
of a Locust or JMeter run), and writes:

- <prefix>-health-raw.csv: the probes as they were taken (provisional state). Probes are sent on a fixed 1 s
  schedule without waiting for the previous answer, so a slow /health never delays the next probe; each row records
  the send time (timestamp) and the answer time (responded_at);
- <prefix>-health.csv: the same probes with the evaluated state (timestamp, status, latency_ms, state);
- <prefix>-incidents.csv and <prefix>-summary.md: each outage, its duration, the MTTR and the MTBF;
- <prefix>-availability.png: /health latency and service state over time, with the outages marked.

MTTR is computed over the injected outages (the ones matched to --injections); MTBF only over spontaneous outages.
"""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
import math
from dataclasses import dataclass, replace
from datetime import datetime, timedelta, timezone, tzinfo
from pathlib import Path
import re
import statistics
import threading
import time
import urllib.error
import urllib.request

DEFAULT_URL = "http://127.0.0.1:8000/health"
DEFAULT_INTERVAL_S = 1.0
DEFAULT_TIMEOUT_S = 10.0
DEFAULT_RECOVERY_LATENCY_MS = 1000.0
DEFAULT_DOWN_ERROR_PCT = 5.0
DEFAULT_DOWN_WINDOW_S = 30.0
DEFAULT_RECOVERY_ERROR_PCT = 1.0
DEFAULT_RECOVERY_WINDOW_S = 30.0
DEFAULT_DOWN_CONSECUTIVE_PROBES = 2
# An injection is matched to an outage that starts at most this long after it (the next failed probe).
INJECTION_MATCH_WINDOW_S = 15.0

_TRIGGER_LABELS = {
    "health_check_failed": "/health no respondió 200 en sondeos seguidos",
    "error_rate_exceeded": "Tasa de error > 5 % durante 30 s seguidos",
}
_SERVER_ERROR = re.compile(r"\b5\d\d\b")
_CONNECTION_OR_TIMEOUT = re.compile(r"connection|timeout|timed out|remotedisconnected|refused|reset", re.IGNORECASE)


@dataclass(frozen=True)
class AvailabilityCriteria:
    """Thresholds defining failure detection and service recovery."""

    health_timeout_s: float = DEFAULT_TIMEOUT_S
    recovery_latency_ms: float = DEFAULT_RECOVERY_LATENCY_MS
    down_error_pct: float = DEFAULT_DOWN_ERROR_PCT
    down_window_s: float = DEFAULT_DOWN_WINDOW_S
    recovery_error_pct: float = DEFAULT_RECOVERY_ERROR_PCT
    recovery_window_s: float = DEFAULT_RECOVERY_WINDOW_S
    down_consecutive_probes: int = DEFAULT_DOWN_CONSECUTIVE_PROBES


@dataclass(frozen=True)
class ProbeSample:
    """Single /health probe measurement. `timestamp` is when the probe was sent; `responded_at` when its answer (or
    its error or timeout) arrived."""

    timestamp: datetime
    status: int
    latency_ms: float
    state: str = "up"
    responded_at: datetime | None = None


@dataclass(frozen=True)
class LoadErrorBucket:
    """Aggregated request and failure counts for a load-test time bucket."""

    timestamp: datetime
    requests: int
    failures: int

    @property
    def error_pct(self) -> float:
        if self.requests <= 0:
            return 0.0
        return (self.failures * 100.0) / self.requests


@dataclass(frozen=True)
class IncidentRecord:
    """Detected service outage interval."""

    index: int
    start: datetime
    end: datetime | None
    duration_s: float
    trigger: str
    recovered: bool
    injected: bool = False


@dataclass(frozen=True)
class AvailabilityReport:
    """Evaluated availability trace, incidents, MTTR, and MTBF."""

    samples: tuple[ProbeSample, ...]
    incidents: tuple[IncidentRecord, ...]
    total_duration_s: float
    total_downtime_s: float
    total_uptime_s: float
    availability_pct: float
    closed_failures: int
    injected_failures: int
    spontaneous_failures: int
    mttr_s: float | None
    mtbf_s: float | None
    used_load_telemetry: bool
    used_injections: bool


def probe_endpoint(url: str, timeout: float = DEFAULT_TIMEOUT_S) -> tuple[int, float]:
    """Execute a single HTTP GET probe and return (status_code, latency_ms); status 0 means no response."""
    started = time.perf_counter()
    status_code = 0
    try:
        request = urllib.request.Request(
            url,
            headers={"User-Agent": "QA-18-Availability-Monitor/1.0", "Accept": "application/json"},
        )
        with urllib.request.urlopen(request, timeout=timeout) as response:
            status_code = int(response.getcode())
    except urllib.error.HTTPError as exc:
        status_code = int(exc.code)
    except (urllib.error.URLError, TimeoutError, OSError):
        status_code = 0
    latency_ms = (time.perf_counter() - started) * 1000.0
    return status_code, round(latency_ms, 2)


def _ensure_aware(dt: datetime, fallback_tz: tzinfo) -> datetime:
    return dt.replace(tzinfo=fallback_tz) if dt.tzinfo is None else dt


def load_locust_history_csv(path: Path, tz: tzinfo | None = None) -> list[LoadErrorBucket]:
    """Read per-interval request and failure counts from Locust *_stats_history.csv (Aggregated rows)."""
    target_tz = tz or datetime.now().astimezone().tzinfo or timezone.utc
    buckets: list[LoadErrorBucket] = []
    prev_total: int | None = None
    prev_failures = 0

    with open(path, "r", encoding="utf-8", errors="replace", newline="") as handle:
        for row in csv.DictReader(handle):
            if (row.get("Name") or "").strip() != "Aggregated":
                continue
            raw_ts = (row.get("Timestamp") or "").strip()
            if not raw_ts:
                continue
            total_requests = int(float(row.get("Total Request Count") or 0))
            total_failures = int(float(row.get("Total Failure Count") or 0))
            if prev_total is None or total_requests < prev_total:
                delta_requests, delta_failures = total_requests, total_failures
            else:
                delta_requests = max(0, total_requests - prev_total)
                delta_failures = max(0, total_failures - prev_failures)
            prev_total, prev_failures = total_requests, total_failures
            buckets.append(
                LoadErrorBucket(datetime.fromtimestamp(float(raw_ts), tz=target_tz), delta_requests, delta_failures)
            )

    buckets.sort(key=lambda item: item.timestamp)
    return buckets


def load_locust_failures_csv(path: Path) -> dict[str, int]:
    """Split Locust *_failures.csv occurrences into server errors, rate limits (429), connection errors and other."""
    counts = {"server_errors": 0, "rate_limited": 0, "connection_or_timeout": 0, "other": 0}
    with open(path, "r", encoding="utf-8", errors="replace", newline="") as handle:
        for row in csv.DictReader(handle):
            error = row.get("Error") or ""
            occurrences = int(float(row.get("Occurrences") or 0))
            if "429" in error:
                counts["rate_limited"] += occurrences
            elif _SERVER_ERROR.search(error):
                counts["server_errors"] += occurrences
            elif _CONNECTION_OR_TIMEOUT.search(error):
                counts["connection_or_timeout"] += occurrences
            else:
                counts["other"] += occurrences
    return counts


def _is_jtl_failure(row: dict[str, str], timeout_ms: float) -> bool:
    code = (row.get("responseCode") or "").strip()
    if code == "429":
        return False
    if code.startswith("5"):
        return True
    try:
        elapsed = float(row.get("elapsed") or 0.0)
    except ValueError:
        elapsed = 0.0
    if elapsed > timeout_ms:
        return True
    return (row.get("success") or "true").strip().lower() != "true"


def load_jtl_error_buckets(
    path: Path,
    timeout_s: float = DEFAULT_TIMEOUT_S,
    tz: tzinfo | None = None,
) -> list[LoadErrorBucket]:
    """Aggregate JMeter JTL samples into 1-second buckets (429 is not a failure)."""
    target_tz = tz or datetime.now().astimezone().tzinfo or timezone.utc
    timeout_ms = timeout_s * 1000.0
    grouped: dict[int, list[int]] = {}

    with open(path, "r", encoding="utf-8", errors="replace", newline="") as handle:
        for row in csv.DictReader(handle):
            raw_ts = (row.get("timeStamp") or "").strip()
            if not raw_ts:
                continue
            counts = grouped.setdefault(int(float(raw_ts) // 1000), [0, 0])
            counts[0] += 1
            if _is_jtl_failure(row, timeout_ms):
                counts[1] += 1

    return [
        LoadErrorBucket(datetime.fromtimestamp(sec, tz=target_tz), counts[0], counts[1])
        for sec, counts in sorted(grouped.items())
    ]


def read_injection_times(path: Path) -> list[datetime]:
    """Read the instants when a failure was injected (CSV with a `timestamp` column in ISO 8601)."""
    fallback_tz = datetime.now().astimezone().tzinfo or timezone.utc
    with open(path, "r", encoding="utf-8", newline="") as handle:
        return [
            _ensure_aware(datetime.fromisoformat(row["timestamp"].strip()), fallback_tz)
            for row in csv.DictReader(handle)
            if (row.get("timestamp") or "").strip()
        ]


def _step_load_counts(
    buckets: list[LoadErrorBucket], bucket_index: int, step_start: datetime, step_end: datetime
) -> tuple[int, int, int]:
    """Return (next_index, requests, failures) for load buckets in [step_start, step_end]."""
    idx = bucket_index
    while idx < len(buckets) and buckets[idx].timestamp < step_start:
        idx += 1
    requests = failures = 0
    while idx < len(buckets) and buckets[idx].timestamp <= step_end:
        requests += buckets[idx].requests
        failures += buckets[idx].failures
        idx += 1
    return idx, requests, failures


def _is_injected(start: datetime, end: datetime, injections: list[datetime]) -> bool:
    window = timedelta(seconds=INJECTION_MATCH_WINDOW_S)
    return any(start - window <= moment <= end for moment in injections)


def evaluate_availability(
    samples: list[ProbeSample],
    load_buckets: list[LoadErrorBucket] | None = None,
    criteria: AvailabilityCriteria | None = None,
    injection_times: list[datetime] | None = None,
) -> AvailabilityReport:
    """Evaluate service state, outages, MTTR and MTBF from /health probes and optional load buckets.

    - An outage opens at the first of `down_consecutive_probes` failed /health probes in a row (status != 200 or slower
      than the timeout), or at the first second of a streak of `down_window_s` with error rate > `down_error_pct`.
    - It closes at the first probe with /health 200 under `recovery_latency_ms` (and error rate < `recovery_error_pct`)
      that is followed by `recovery_window_s` of such probes.
    """
    active = criteria or AvailabilityCriteria()
    injections = list(injection_times or [])
    if not samples:
        return AvailabilityReport((), (), 0.0, 0.0, 0.0, 100.0, 0, 0, 0, None, None, bool(load_buckets), bool(injections))

    fallback_tz = samples[0].timestamp.tzinfo or timezone.utc
    ordered = sorted(
        (replace(s, timestamp=_ensure_aware(s.timestamp, fallback_tz)) for s in samples), key=lambda s: s.timestamp
    )
    buckets = sorted(
        (replace(b, timestamp=_ensure_aware(b.timestamp, fallback_tz)) for b in (load_buckets or [])),
        key=lambda b: b.timestamp,
    )
    has_load = bool(buckets)
    timeout_ms = active.health_timeout_s * 1000.0

    states = ["up"] * len(ordered)
    outages: list[tuple[datetime, datetime | None, str]] = []
    bucket_idx = 0
    failed_run_start: int | None = None
    failed_run_length = 0
    streak_start: int | None = None
    open_start: int | None = None
    open_trigger = ""
    candidate: int | None = None

    for idx, sample in enumerate(ordered):
        ts = sample.timestamp
        step_start = ts - timedelta(seconds=1.0) if idx == 0 else ordered[idx - 1].timestamp + timedelta(microseconds=1)
        bucket_idx, step_reqs, step_fails = _step_load_counts(buckets, bucket_idx, step_start, ts)
        health_ok = sample.status == 200 and sample.latency_ms <= timeout_ms
        health_fast = sample.status == 200 and sample.latency_ms < active.recovery_latency_ms
        if has_load:
            step_error_pct = (step_fails * 100.0 / step_reqs) if step_reqs > 0 else 0.0
        else:
            step_error_pct = 0.0 if health_ok else 100.0

        if open_start is None:
            if health_ok:
                failed_run_start, failed_run_length = None, 0
            else:
                failed_run_start = idx if failed_run_start is None else failed_run_start
                failed_run_length += 1
            if has_load and step_reqs > 0:
                if step_error_pct > active.down_error_pct:
                    streak_start = idx if streak_start is None else streak_start
                else:
                    streak_start = None

            if failed_run_start is not None and failed_run_length >= active.down_consecutive_probes:
                open_start, open_trigger = failed_run_start, "health_check_failed"
            elif streak_start is not None and (ts - ordered[streak_start].timestamp).total_seconds() >= active.down_window_s:
                open_start, open_trigger = streak_start, "error_rate_exceeded"
            if open_start is not None:
                for down_idx in range(open_start, idx + 1):
                    states[down_idx] = "down"
                failed_run_start, failed_run_length, streak_start, candidate = None, 0, None, None
            continue

        states[idx] = "down"
        if health_fast and step_error_pct < active.recovery_error_pct:
            candidate = idx if candidate is None else candidate
            if (ts - ordered[candidate].timestamp).total_seconds() >= active.recovery_window_s:
                for up_idx in range(candidate, idx + 1):
                    states[up_idx] = "up"
                outages.append((ordered[open_start].timestamp, ordered[candidate].timestamp, open_trigger))
                open_start, open_trigger, candidate = None, "", None
        else:
            candidate = None

    last_ts = ordered[-1].timestamp
    if open_start is not None:
        outages.append((ordered[open_start].timestamp, None, open_trigger))

    incidents = tuple(
        IncidentRecord(
            index=number,
            start=start,
            end=end,
            duration_s=round(((end or last_ts) - start).total_seconds(), 2),
            trigger=trigger,
            recovered=end is not None,
            injected=bool(injections) and _is_injected(start, end or last_ts, injections),
        )
        for number, (start, end, trigger) in enumerate(outages, 1)
    )

    total_duration_s = round((last_ts - ordered[0].timestamp).total_seconds(), 2)
    total_downtime_s = round(sum(item.duration_s for item in incidents), 2)
    total_uptime_s = round(max(0.0, total_duration_s - total_downtime_s), 2)
    availability_pct = round(total_uptime_s * 100.0 / total_duration_s, 2) if total_duration_s > 0 else 100.0

    closed = [item for item in incidents if item.recovered]
    for_mttr = [item for item in closed if item.injected] if injections else closed
    spontaneous = [item for item in incidents if not item.injected]
    return AvailabilityReport(
        samples=tuple(replace(sample, state=state) for sample, state in zip(ordered, states)),
        incidents=incidents,
        total_duration_s=total_duration_s,
        total_downtime_s=total_downtime_s,
        total_uptime_s=total_uptime_s,
        availability_pct=availability_pct,
        closed_failures=len(closed),
        injected_failures=len(incidents) - len(spontaneous),
        spontaneous_failures=len(spontaneous),
        mttr_s=round(sum(item.duration_s for item in for_mttr) / len(for_mttr), 2) if for_mttr else None,
        mtbf_s=round(total_uptime_s / len(spontaneous), 2) if spontaneous else None,
        used_load_telemetry=has_load,
        used_injections=bool(injections),
    )


def write_probe_csv(samples: list[ProbeSample] | tuple[ProbeSample, ...], output_path: Path) -> None:
    """Write samples to CSV with columns: timestamp (sent), status, latency_ms, state, responded_at."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(PROBE_CSV_HEADER)
        for sample in samples:
            writer.writerow(_probe_row(sample))


PROBE_CSV_HEADER = ["timestamp", "status", "latency_ms", "state", "responded_at"]


def _probe_row(sample: ProbeSample) -> list:
    responded = sample.responded_at.isoformat(timespec="milliseconds") if sample.responded_at else ""
    return [sample.timestamp.isoformat(timespec="milliseconds"), sample.status, f"{sample.latency_ms:.2f}",
            sample.state, responded]


def read_probe_csv(csv_path: Path) -> list[ProbeSample]:
    """Read ProbeSample records from a CSV written by write_probe_csv."""
    fallback_tz = datetime.now().astimezone().tzinfo or timezone.utc
    samples: list[ProbeSample] = []
    with open(csv_path, "r", encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            raw_ts = (row.get("timestamp") or "").strip()
            if raw_ts:
                responded = (row.get("responded_at") or "").strip()
                samples.append(
                    ProbeSample(
                        timestamp=_ensure_aware(datetime.fromisoformat(raw_ts), fallback_tz),
                        status=int(row.get("status") or 0),
                        latency_ms=float(row.get("latency_ms") or 0.0),
                        state=(row.get("state") or "up").strip(),
                        responded_at=_ensure_aware(datetime.fromisoformat(responded), fallback_tz) if responded else None,
                    )
                )
    # Concurrent probes are written as they answer; the analysis needs them in send order.
    return sorted(samples, key=lambda sample: sample.timestamp)


def send_intervals(samples: list[ProbeSample]) -> list[tuple[datetime, float]]:
    """(send time, seconds until the next probe was sent) for each consecutive pair, in send order."""
    ordered = sorted(samples, key=lambda sample: sample.timestamp)
    return [(a.timestamp, (b.timestamp - a.timestamp).total_seconds()) for a, b in zip(ordered, ordered[1:])]


def injection_spacing_min(injections: list[datetime] | None) -> float | None:
    """Median spacing between injections, in minutes (None with fewer than two)."""
    ordered = sorted(injections or [])
    if len(ordered) < 2:
        return None
    return statistics.median((b - a).total_seconds() for a, b in zip(ordered, ordered[1:])) / 60.0


def write_incidents_csv(report: AvailabilityReport, output_path: Path) -> None:
    """Write detected outage intervals to CSV."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["incident", "start", "end", "duration_s", "trigger", "recovered", "injected"])
        for item in report.incidents:
            writer.writerow([
                item.index,
                item.start.isoformat(timespec="milliseconds"),
                item.end.isoformat(timespec="milliseconds") if item.end else "",
                f"{item.duration_s:.2f}",
                item.trigger,
                "true" if item.recovered else "false",
                "true" if item.injected else "false",
            ])


def write_availability_summary(
    report: AvailabilityReport,
    output_path: Path,
    url: str,
    criteria: AvailabilityCriteria | None = None,
    load_failures: dict[str, int] | None = None,
    injection_spacing: float | None = None,
) -> None:
    """Write a Spanish Markdown summary with metrics, MTTR, MTBF, and the incident table. With `injection_spacing`
    (minutes between injected failures) the availability is labelled as measured under those injections: it is not
    the real availability of the system."""
    active = criteria or AvailabilityCriteria()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    total_min = report.total_duration_s / 60.0

    mttr_text = f"{report.mttr_s:.2f} s" if report.mttr_s is not None else "N/A (sin caídas inyectadas cerradas)"
    if report.mtbf_s is not None:
        mtbf_text = f"{report.mtbf_s:.2f} s ({report.mtbf_s / 60.0:.2f} min) con {report.spontaneous_failures} falla(s) espontánea(s)"
    else:
        mtbf_text = f"0 fallas espontáneas en {total_min:.2f} min (MTBF > {total_min:.2f} min)"
    source = (
        "Sondeos `/health` + tasa de error por segundo de la prueba de carga"
        if report.used_load_telemetry
        else "Sondeos `/health` (sin archivo de carga adjunto)"
    )
    start_str = report.samples[0].timestamp.isoformat(timespec="seconds") if report.samples else "—"
    end_str = report.samples[-1].timestamp.isoformat(timespec="seconds") if report.samples else "—"

    lines = [
        "# Resumen de disponibilidad, MTTR y MTBF — QA-18",
        "",
        f"- **URL monitoreada:** `{url}`",
        f"- **Ventana observada:** `{start_str}` a `{end_str}` (`{report.total_duration_s:.2f} s` / `{total_min:.2f} min`)",
        f"- **Sondeos:** `{len(report.samples)}`",
        f"- **Fuente evaluada:** {source}",
        (
            f"- **Criterios:** caída al primero de `{active.down_consecutive_probes}` sondeos seguidos sin `200` "
            f"(o más lentos que `{active.health_timeout_s:.0f} s`), o al inicio de una racha de "
            f"`{active.down_window_s:.0f} s` con más del `{active.down_error_pct:.0f} %` de errores; recuperación en el "
            f"primer sondeo con `200` en menos de `{active.recovery_latency_ms:.0f} ms` seguido de "
            f"`{active.recovery_window_s:.0f} s` limpios (menos del `{active.recovery_error_pct:.0f} %` de errores)."
        ),
        (
            "- **MTTR y MTBF:** el MTTR se calcula con las caídas inyectadas. El MTBF solo con las fallas espontáneas: "
            "una caída inyectada la provoca la prueba y no dice nada de la confiabilidad del servicio."
            if report.used_injections
            else "- **MTTR y MTBF:** sin registro de inyecciones, todas las caídas cuentan como espontáneas."
        ),
        "",
        "## Métricas",
        "",
        "| Métrica | Valor |",
        "| :--- | :--- |",
        f"| Caídas detectadas (total / cerradas) | {len(report.incidents)} / {report.closed_failures} |",
        f"| Caídas inyectadas / espontáneas | {report.injected_failures} / {report.spontaneous_failures} |",
        f"| Tiempo total caído | {report.total_downtime_s:.2f} s |",
        f"| Tiempo total en servicio | {report.total_uptime_s:.2f} s ({report.total_uptime_s / 60.0:.2f} min) |",
        (
            f"| Disponibilidad con fallas inyectadas cada {injection_spacing:.0f} min (no es la disponibilidad real"
            f" del sistema) | {report.availability_pct:.2f} % |"
            if injection_spacing is not None and report.injected_failures
            else f"| Disponibilidad observada | {report.availability_pct:.2f} % |"
        ),
        f"| **MTTR** (caídas inyectadas) | **{mttr_text}** |",
        f"| **MTBF** (fallas espontáneas) | **{mtbf_text}** |",
    ]
    if load_failures is not None:
        lines += [
            "",
            "## Fallas de la prueba de carga (`*_failures.csv`)",
            "",
            "| Tipo | Ocurrencias |",
            "| :--- | ---: |",
            f"| Errores 5xx | {load_failures.get('server_errors', 0)} |",
            f"| Conexión o *timeout* | {load_failures.get('connection_or_timeout', 0)} |",
            f"| 429 (límites; se cuentan aparte, no son falla) | {load_failures.get('rate_limited', 0)} |",
            f"| Otros | {load_failures.get('other', 0)} |",
        ]
    lines += ["", "## Incidentes", ""]
    if not report.incidents:
        lines.append(f"0 fallas en {total_min:.2f} min; MTBF > {total_min:.2f} min.")
    else:
        lines += [
            "| Incidente | Inicio | Fin (recuperación) | Duración (s) | Disparador | Origen | Estado |",
            "| :---: | :--- | :--- | :---: | :--- | :--- | :--- |",
        ]
        for item in report.incidents:
            end_cell = item.end.isoformat(timespec="milliseconds") if item.end else "Sin recuperar al cierre"
            lines.append(
                f"| #{item.index} | `{item.start.isoformat(timespec='milliseconds')}` | `{end_cell}` | "
                f"{item.duration_s:.2f} | {_TRIGGER_LABELS.get(item.trigger, item.trigger)} | "
                f"{'inyectada' if item.injected else 'espontánea'} | {'Recuperado' if item.recovered else 'Abierto'} |"
            )
    output_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def generate_availability_chart(
    report: AvailabilityReport,
    output_path: Path,
    title: str = "QA-18 · Latencia de /health y estado del servicio en el tiempo",
    criteria: AvailabilityCriteria | None = None,
    injection_spacing: float | None = None,
) -> None:
    """Render a two-panel PNG chart with /health latency and service state, with the outages marked. The footer MTTR
    averages every closed injected outage (the probe-gap rule is applied later, by run_scaling_events.py)."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    if not report.samples:
        raise ValueError("Cannot generate availability chart without probe samples.")
    active = criteria or AvailabilityCriteria()
    output_path.parent.mkdir(parents=True, exist_ok=True)

    t0 = report.samples[0].timestamp
    elapsed_min = [(s.timestamp - t0).total_seconds() / 60.0 for s in report.samples]
    failed = [(x, s.latency_ms) for x, s in zip(elapsed_min, report.samples) if s.status != 200]

    fig, (ax_lat, ax_state) = plt.subplots(2, 1, figsize=(12, 6.5), sharex=True, gridspec_kw={"height_ratios": [2.2, 1.0]})
    ax_lat.plot(elapsed_min, [s.latency_ms for s in report.samples], color="#1f77b4", linewidth=1.1, label="Latencia /health (ms)")
    ax_lat.axhline(active.recovery_latency_ms, color="#ff7f0e", linestyle="--", linewidth=1.0,
                   label=f"Umbral de recuperación ({active.recovery_latency_ms:.0f} ms)")
    if failed:
        ax_lat.scatter([x for x, _ in failed], [y for _, y in failed], color="#d62728", marker="x", s=36, zorder=5,
                       label="Sondeo sin 200")

    for item in report.incidents:
        x_start = (item.start - t0).total_seconds() / 60.0
        x_end = max(((item.end or report.samples[-1].timestamp) - t0).total_seconds() / 60.0, x_start + 0.03)
        color = "#d62728" if item.injected else "#9467bd"
        ax_lat.axvspan(x_start, x_end, color=color, alpha=0.18)
        ax_state.axvspan(x_start, x_end, color=color, alpha=0.18)
        ax_state.text(x_start, 0.52, f"#{item.index} ({item.duration_s:.1f} s)", fontsize=8, color="#8b0000",
                      fontweight="bold", verticalalignment="center")

    ax_lat.set_ylabel("Latencia (ms)")
    ax_lat.set_title(title)
    ax_lat.grid(True, linestyle=":", alpha=0.5)
    ax_lat.legend(loc="upper right", fontsize=8)
    ax_state.step(elapsed_min, [1 if s.state == "up" else 0 for s in report.samples], where="post", color="#2ca02c",
                  linewidth=1.6)
    ax_state.set_ylim(-0.15, 1.25)
    ax_state.set_yticks([0, 1])
    ax_state.set_yticklabels(["Caído", "En servicio"])
    ax_state.set_xlabel("Tiempo transcurrido (min)")
    ax_state.grid(True, linestyle=":", alpha=0.5)

    mttr = f"{report.mttr_s:.2f} s" if report.mttr_s is not None else "N/A"
    mtbf = (f"{report.mtbf_s / 60.0:.2f} min" if report.mtbf_s is not None
            else f"> {report.total_duration_s / 60.0:.1f} min (0 espontáneas)")
    availability = (f"Disponibilidad con fallas inyectadas cada {injection_spacing:.0f} min: "
                    if injection_spacing is not None and report.injected_failures else "Disponibilidad: ")
    fig.text(0.5, 0.01,
             f"Caídas: {len(report.incidents)} (inyectadas {report.injected_failures}) | MTTR de todas las caídas "
             f"inyectadas: {mttr} | MTBF: {mtbf} | {availability}{report.availability_pct:.2f} %",
             ha="center", fontsize=9, bbox={"boxstyle": "round", "facecolor": "#f5f5f5", "alpha": 0.9})
    plt.tight_layout(rect=(0, 0.04, 1, 1))
    fig.savefig(output_path, dpi=150)
    plt.close(fig)


def run_availability_monitoring(
    url: str = DEFAULT_URL,
    duration_s: float = 960.0,
    interval_s: float = DEFAULT_INTERVAL_S,
    timeout_s: float = DEFAULT_TIMEOUT_S,
    raw_csv_path: Path | None = None,
    probe=None,
) -> list[ProbeSample]:
    """Send a probe to url every interval_s until duration_s elapses (or Ctrl+C if duration_s <= 0).

    Probes go out on a fixed schedule and run concurrently, each with its own timeout_s, so a slow answer never delays
    the next probe. Each probe records its send and answer times; raw_csv_path is written live as answers arrive."""
    probe = probe or probe_endpoint
    samples: list[ProbeSample] = []
    lock = threading.Lock()
    handle = None
    writer = None
    if raw_csv_path is not None:
        raw_csv_path.parent.mkdir(parents=True, exist_ok=True)
        handle = open(raw_csv_path, "w", encoding="utf-8", newline="")
        writer = csv.writer(handle)
        writer.writerow(PROBE_CSV_HEADER)

    def one_probe() -> None:
        sent = datetime.now().astimezone()
        status_code, latency_ms = probe(url, timeout=timeout_s)
        responded = datetime.now().astimezone()
        provisional = "up" if (status_code == 200 and latency_ms <= timeout_s * 1000.0) else "down"
        sample = ProbeSample(sent, status_code, latency_ms, provisional, responded)
        with lock:
            samples.append(sample)
            if writer is not None and handle is not None:
                writer.writerow(_probe_row(sample))
                handle.flush()

    # Enough workers for every probe that can be in flight at once (one per interval during a full timeout).
    workers = math.ceil(timeout_s / interval_s) + 4
    executor = ThreadPoolExecutor(max_workers=workers, thread_name_prefix="health-probe")
    start_perf = time.perf_counter()
    probe_index = 0
    try:
        while duration_s <= 0 or time.perf_counter() - start_perf < duration_s:
            executor.submit(one_probe)
            probe_index += 1
            sleep_for = start_perf + probe_index * interval_s - time.perf_counter()
            if duration_s > 0:
                sleep_for = min(sleep_for, start_perf + duration_s - time.perf_counter())
            if sleep_for > 0:
                time.sleep(sleep_for)
        executor.shutdown(wait=True)
    except KeyboardInterrupt:
        executor.shutdown(wait=True, cancel_futures=True)
    finally:
        if handle is not None:
            handle.close()
    return sorted(samples, key=lambda sample: sample.timestamp)


def main() -> None:
    parser = argparse.ArgumentParser(description="Monitor /health availability and compute MTTR and MTBF (QA-18).")
    parser.add_argument("--url", default=DEFAULT_URL, help=f"Target health URL (default: {DEFAULT_URL})")
    parser.add_argument("--duration", type=float, default=960.0, help="Seconds to monitor; <= 0 runs until Ctrl+C")
    parser.add_argument("--interval", type=float, default=DEFAULT_INTERVAL_S, help="Probe interval in seconds")
    parser.add_argument("--timeout", type=float, default=DEFAULT_TIMEOUT_S, help="Probe timeout in seconds")
    parser.add_argument("--out-dir", required=True, type=Path, help="Output directory")
    parser.add_argument("--prefix", default="run3", help="Output filename prefix (default: run3)")
    parser.add_argument("--from-csv", type=Path, default=None, help="Analyze an existing raw health CSV instead of probing")
    parser.add_argument("--injections", type=Path, default=None, help="CSV with the instants of injected failures")
    parser.add_argument("--locust-history", type=Path, default=None, help="Locust *_stats_history.csv")
    parser.add_argument("--locust-failures", type=Path, default=None, help="Locust *_failures.csv")
    parser.add_argument("--jtl", type=Path, default=None, help="JMeter .jtl file")
    parser.add_argument("--no-plot", action="store_true", help="Skip the PNG chart")
    args = parser.parse_args()

    out_dir: Path = args.out_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    raw_path = out_dir / f"{args.prefix}-health-raw.csv"
    criteria = AvailabilityCriteria(health_timeout_s=args.timeout)
    if args.from_csv is not None:
        samples = read_probe_csv(args.from_csv)
    else:
        samples = run_availability_monitoring(args.url, args.duration, args.interval, args.timeout, raw_csv_path=raw_path)

    tz = samples[0].timestamp.tzinfo if samples else None
    buckets: list[LoadErrorBucket] = []
    if args.locust_history is not None:
        buckets.extend(load_locust_history_csv(args.locust_history, tz=tz))
    if args.jtl is not None:
        buckets.extend(load_jtl_error_buckets(args.jtl, timeout_s=args.timeout, tz=tz))
    injections = read_injection_times(args.injections) if args.injections is not None else None
    load_failures = load_locust_failures_csv(args.locust_failures) if args.locust_failures is not None else None

    samples = sorted(samples, key=lambda sample: sample.timestamp)
    report = evaluate_availability(samples, load_buckets=buckets or None, criteria=criteria, injection_times=injections)
    summary_path = out_dir / f"{args.prefix}-summary.md"
    write_probe_csv(report.samples, out_dir / f"{args.prefix}-health.csv")
    write_incidents_csv(report, out_dir / f"{args.prefix}-incidents.csv")
    write_availability_summary(report, summary_path, url=args.url, criteria=criteria, load_failures=load_failures,
                               injection_spacing=injection_spacing_min(injections))
    if not args.no_plot and report.samples:
        generate_availability_chart(report, out_dir / f"{args.prefix}-availability.png", criteria=criteria,
                                    injection_spacing=injection_spacing_min(injections))
    print(f"incidents={len(report.incidents)} injected={report.injected_failures} MTTR={report.mttr_s} "
          f"MTBF={report.mtbf_s} summary={summary_path}")


if __name__ == "__main__":
    main()
