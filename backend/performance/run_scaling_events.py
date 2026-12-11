"""Escalamiento con Docker (pasos 3 a 5 de la fase 2 de QA-18): eventos bajo carga.

Solo contra la pila local `platform5e-scale` (`docker-compose.scale.yml`, `LLM_PROVIDER=rules`, sin claves de IA).
Nunca contra Render, Neon ni Vercel. Usa el mismo locustfile, `request_recorder.py` y el mismo muestreo y marcado de
escalones inválidos que `run_scaling_steps.py`.

Subcomandos (PowerShell, desde backend/):
- `scale-up`: carga fija con 1 réplica; tras `--before` s estables, `up -d --scale api=2 --no-recreate`, y sigue
  `--after` s. Mide p95, req/s y errores por tramos de 20 s y el reparto por réplica (`$upstream_addr` de nginx, el
  mismo valor que la cabecera `X-Upstream`).
- `crash`: carga fija con 2 réplicas; tras `--warmup` s estables, `kill -9` al proceso de una réplica. Registra si la
  otra siguió atendiendo, los errores y los 502, el tiempo hasta healthy, `RestartCount` y `docker events`.
- `availability` (`run3`): 1 réplica y carga fija durante `--duration` s, con `kill -9` en los instantes
  `--injections-at` (separados al menos 180 s) y `monitor_availability.py` sondeando /health. Al final calcula MTTR, MTBF,
  la tabla de caídas y la gráfica con el registro de inyecciones.
- `compare-chart`: gráfica de 1 frente a 2 réplicas a partir del `results.json` del paso 2.
- `replot`: vuelve a dibujar la gráfica del paso 3 o del paso 4 con los datos guardados.
- `probe-check`: sobre una corrida guardada de `availability`, el mayor intervalo entre envíos de sondeo en cada caída
  (más de 2 s: la caída no vale para el MTTR) y el MTTR con las caídas válidas y con todas.

El monitor de /health envía un sondeo cada 1 s a intervalo fijo, sin esperar la respuesta anterior, con un tiempo
límite de 10 s por sondeo; registra la hora de envío y la de respuesta.

`kill -9` se hace desde la VM de Docker (`docker run --rm --pid=host nginx:1.28.0-alpine kill -9 <PID>`). El PID se lee
justo antes de cada caída, porque cambia en cada reinicio, y la hora de cada caída se registra en `injections.csv`.
"""

from __future__ import annotations

import argparse
import csv
import gzip
import json
import os
import re
import subprocess
import sys
import threading
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from performance.run_scaling_steps import (  # noqa: E402
    BACKEND,
    HOST_CPU,
    LOCUST_CPU,
    PROJECT,
    RequestRow,
    ResourceSampler,
    SteadyWindow,
    compose,
    docker,
    find_steady_window,
    is_load_request,
    percentile,
    read_request_log,
    reset_stack,
    sampling_gaps,
    sampling_problems,
    window_cpu_means,
)

KILL_IMAGE = "nginx:1.28.0-alpine"
MIN_INJECTION_GAP_S = 180.0
# Regla aprobada antes de la corrida real: si entre dos envíos de sondeo a /health pasan más de 2 s (intervalo de 1 s
# más 1 s de tolerancia) durante una caída, el monitor no la observó entera y esa caída no vale para el MTTR.
PROBE_GAP_LIMIT_S = 2.0
INJECTION_LOOKBACK_S = 15.0
NGINX_LINE = re.compile(
    r'^(?P<time>\S+) \S+ "(?P<request>[^"]*)" (?P<status>\d{3}) upstream=(?P<upstream>.*?) '
    r"upstream_status=(?P<upstream_status>.*?) request_time="
)
EVENT_FILTERS = ("die", "start", "restart", "kill", "oom", "health_status", "create", "destroy")
SERIES_COLORS = ("#257de0", "#f47230")  # orden fijo de la paleta categórica (validada: azul y naranja)
TEXT = "#191919"
TEXT_SECONDARY = "#666666"
CRITICAL = "#dc3c3d"


# ---------------------------------------------------------------------------------------------------------------------
# Análisis (sin efectos secundarios; probado en tests/unit/test_run_scaling_events.py)
# ---------------------------------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class NginxEntry:
    timestamp: float
    request: str
    status: int
    upstreams: tuple[str, ...]
    upstream_statuses: tuple[str, ...]

    @property
    def answered_by(self) -> str:
        return self.upstreams[-1] if self.upstreams else "-"

    @property
    def retried(self) -> bool:
        return len(self.upstreams) > 1


def parse_nginx_line(line: str) -> NginxEntry | None:
    match = NGINX_LINE.match(line.strip())
    if not match:
        return None
    upstreams = tuple(u.strip() for u in match["upstream"].split(",") if u.strip() and u.strip() != "-")
    statuses = tuple(s.strip() for s in match["upstream_status"].split(",") if s.strip())
    return NginxEntry(datetime.fromisoformat(match["time"]).timestamp(), match["request"], int(match["status"]),
                      upstreams, statuses)


def time_buckets(rows: list[RequestRow], start: float, end: float, size: float) -> list[dict]:
    """p95, req/s, fallos y 502 por tramos de `size` s, solo con las peticiones de carga."""
    count = max(1, int((end - start) // size))
    buckets = [{"start_s": i * size, "times": [], "failures": 0, "status_502": 0} for i in range(count)]
    for row in rows:
        if not is_load_request(row) or not start <= row.timestamp < start + count * size:
            continue
        bucket = buckets[int((row.timestamp - start) // size)]
        bucket["times"].append(row.response_time_ms)
        bucket["failures"] += not row.success
        bucket["status_502"] += row.status_code == "502"
    result = []
    for bucket in buckets:
        times = bucket.pop("times")
        result.append({**bucket, "requests": len(times), "rps": round(len(times) / size, 2),
                       "p95_ms": percentile(times, 95)})
    return result


def upstream_buckets(entries: list[NginxEntry], start: float, end: float, size: float) -> list[dict[str, int]]:
    count = max(1, int((end - start) // size))
    buckets: list[dict[str, int]] = [{} for _ in range(count)]
    for entry in entries:
        if start <= entry.timestamp < start + count * size:
            bucket = buckets[int((entry.timestamp - start) // size)]
            bucket[entry.answered_by] = bucket.get(entry.answered_by, 0) + 1
    return buckets


def phase_summary(rows: list[RequestRow], start: float, end: float, include_end: bool = True) -> dict:
    """Peticiones de la carga entre `start` y `end`. Sin `include_end`, el tramo acaba justo antes de `end`: así el
    tramo «antes de la caída» no repite los fallos que caen en el mismo instante de la muerte."""
    load = [r for r in rows if is_load_request(r) and start <= r.timestamp and
            (r.timestamp <= end if include_end else r.timestamp < end)]
    seconds = max(end - start, 1e-9)
    failures = sum(not r.success for r in load)
    return {
        "seconds": round(end - start, 1),
        "requests": len(load),
        "rps": round(len(load) / seconds, 2),
        "p50_ms": percentile([r.response_time_ms for r in load], 50),
        "p95_ms": percentile([r.response_time_ms for r in load], 95),
        "failures": failures,
        "error_rate": failures / len(load) if load else 0.0,
        "status_502": sum(r.status_code == "502" for r in load),
    }


def served_by(entries: list[NginxEntry], start: float, end: float) -> dict[str, dict[str, int]]:
    """Por réplica: respuestas, 502 de nginx y reintentos hacia la otra réplica, entre `start` y `end`."""
    result: dict[str, dict[str, int]] = {}
    for entry in entries:
        if not start <= entry.timestamp <= end:
            continue
        item = result.setdefault(entry.answered_by, {"responses": 0, "ok": 0, "status_502": 0, "retried": 0})
        item["responses"] += 1
        item["ok"] += entry.status < 500
        item["status_502"] += entry.status == 502
        item["retried"] += entry.retried
    return result


def parse_docker_time(value: str) -> float | None:
    """`2026-12-09T19:28:51.614147223Z` → epoch. Docker usa `0001-01-01T00:00:00Z` cuando no hay valor."""
    if not value or value.startswith("0001-"):
        return None
    match = re.match(r"^(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2})(?:\.(\d+))?(Z|[+-]\d{2}:\d{2})$", value.strip())
    if not match:
        return None
    fraction = (match.group(2) or "0")[:6].ljust(6, "0")
    zone = "+00:00" if match.group(3) == "Z" else match.group(3)
    return datetime.fromisoformat(f"{match.group(1)}.{fraction}{zone}").timestamp()


def validate_injection_offsets(offsets: list[float], duration: float, minimum_gap: float = MIN_INJECTION_GAP_S) -> None:
    ordered = sorted(offsets)
    if len(ordered) < 3:
        raise ValueError("se necesitan al menos 3 inyecciones")
    gaps = [b - a for a, b in zip(ordered, ordered[1:])]
    if any(gap < minimum_gap for gap in gaps):
        raise ValueError(f"las inyecciones deben ir separadas al menos {minimum_gap:g} s")
    if ordered[-1] >= duration - 60:
        raise ValueError("la última inyección debe dejar al menos 60 s para observar la recuperación")


def iso_local(epoch: float) -> str:
    return datetime.fromtimestamp(epoch, tz=timezone.utc).astimezone().isoformat(timespec="milliseconds")


def gaps_text(gaps: list[dict]) -> str:
    """Los huecos que coinciden con una caída inyectada se esperan (`docker stats` espera al contenedor que se
    reinicia) y no invalidan el paso; el resto sí."""
    if not gaps:
        return "ninguno"
    return "; ".join(f"{g['start']} ({g['seconds']} s, "
                     f"{'durante una caída inyectada: esperado' if g['during_injection'] else 'fuera de las caídas'})"
                     for g in gaps)


def probe_gap_check(probe_times: list[float], incidents: list[dict], injections: list[float],
                    limit_s: float = PROBE_GAP_LIMIT_S) -> list[dict]:
    """Para cada caída (`start`, `end` en epoch; `end` None si sigue abierta), el mayor intervalo entre envíos de
    sondeo desde la inyección previa (o el inicio de la caída) hasta 2 s después de la recuperación, contando el
    sondeo anterior y el siguiente. Si supera `limit_s`, la caída no vale para el MTTR."""
    ordered = sorted(probe_times)
    result = []
    for incident in incidents:
        start, end = incident["start"], incident["end"]
        nearby = [t for t in injections if start - INJECTION_LOOKBACK_S <= t <= start]
        begin = min([start, *nearby]) - 2
        finish = (end if end is not None else (ordered[-1] if ordered else start)) + 2
        inside = [t for t in ordered if begin <= t <= finish]
        points = [t for t in ordered if t < begin][-1:] + inside + [t for t in ordered if t > finish][:1]
        intervals = [b - a for a, b in zip(points, points[1:])]
        largest = max(intervals) if intervals else None
        result.append({**incident, "probes": len(inside),
                       "max_probe_interval_s": round(largest, 2) if largest is not None else None,
                       "valid_for_mttr": largest is not None and largest <= limit_s})
    return result


def mttr_of(checked: list[dict], only_valid: bool = True) -> float | None:
    """Media de las caídas inyectadas y cerradas; con `only_valid`, solo las que el monitor observó sin huecos."""
    durations = [i["duration_s"] for i in checked
                 if i["injected"] and i["end"] is not None and (i["valid_for_mttr"] or not only_valid)]
    return round(sum(durations) / len(durations), 2) if durations else None


def effective_death(issued: float, died_at: float | None, failure_times: list[float]) -> float:
    """La muerte que ve el tráfico: el primer fallo entre la orden de `kill -9` y la muerte que registra Docker.
    `FinishedAt` y el evento `die` llegan 1 a 4 s tarde; sin fallos antes, se usa la hora de Docker."""
    limit = died_at if died_at is not None else float("inf")
    early = [t for t in failure_times if issued <= t <= limit]
    return min(early) if early else (died_at if died_at is not None else issued)


def health_during(probes: list[tuple[float, int, float]], start: float, end: float) -> dict:
    """Sondeos a /health (envío en epoch, estado, latencia en ms) enviados entre `start` y `end`: cuántos, cuántos sin
    200, la mayor latencia, el mayor intervalo entre envíos (con el sondeo anterior) y si todos dieron 200."""
    ordered = sorted(probes)
    inside = [p for p in ordered if start <= p[0] <= end]
    points = [p[0] for p in ordered if p[0] < start][-1:] + [p[0] for p in inside]
    intervals = [b - a for a, b in zip(points, points[1:])]
    non_200 = [p for p in inside if p[1] != 200]
    return {
        "probes": len(inside),
        "non_200": len(non_200),
        "statuses": sorted({p[1] for p in non_200}),
        "max_latency_ms": round(max((p[2] for p in inside), default=0.0), 1),
        "max_send_interval_s": round(max(intervals), 2) if intervals else None,
        "all_200": bool(inside) and not non_200,
    }


def outage_availability(rows: list[RequestRow], start: float, end: float) -> dict:
    """X = respuestas correctas ÷ peticiones de la carga entre `start` y `end`."""
    load = [r for r in rows if is_load_request(r) and start <= r.timestamp <= end]
    correct = sum(r.success for r in load)
    return {"requests": len(load), "correct": correct, "x": round(correct / len(load), 4) if load else None}


def _ms(value: float | None) -> str:
    return "—" if value is None else f"{value:,.0f}".replace(",", " ")


# ---------------------------------------------------------------------------------------------------------------------
# Ejecución
# ---------------------------------------------------------------------------------------------------------------------


def container_state(name: str) -> dict:
    raw = docker("inspect", "-f", "{{.RestartCount}}|{{.State.Status}}|{{if .State.Health}}{{.State.Health.Status}}"
                 "{{end}}|{{.State.Pid}}|{{.State.StartedAt}}|{{.State.FinishedAt}}|{{.State.ExitCode}}", name,
                 timeout=15).strip()
    restart_count, status, health, pid, started, finished, exit_code = raw.split("|")
    return {"restart_count": int(restart_count), "status": status, "health": health, "pid": int(pid),
            "started_at": parse_docker_time(started), "finished_at": parse_docker_time(finished),
            "exit_code": int(exit_code)}


def kill_replica(container: str, injections_csv: Path, log) -> dict:
    """`kill -9` al proceso de la réplica, con el PID leído en este momento (nunca uno anterior)."""
    before = container_state(container)
    if before["status"] != "running" or before["pid"] <= 0:
        raise RuntimeError(f"{container} no está corriendo: {before}")
    issued = time.time()
    docker("run", "--rm", "--pid=host", KILL_IMAGE, "kill", "-9", str(before["pid"]), timeout=60)
    returned = time.time()
    new_file = not injections_csv.exists()
    with injections_csv.open("a", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        if new_file:
            writer.writerow(["timestamp", "container", "pid", "restart_count_before", "method"])
        writer.writerow([iso_local(issued), container, before["pid"], before["restart_count"],
                         f"docker run --rm --pid=host {KILL_IMAGE} kill -9 <PID>"])
    log(f"kill -9 a {container} (PID {before['pid']}, RestartCount {before['restart_count']}) a las"
        f" {iso_local(issued)}")
    return {"container": container, "pid": before["pid"], "restart_count_before": before["restart_count"],
            "issued": issued, "command_returned": returned}


def watch_recovery(container: str, injection: dict, timeout: float = 180.0) -> dict:
    """Espera a que la réplica vuelva a healthy. Tiempos desde la muerte del proceso (`FinishedAt`)."""
    deadline = time.monotonic() + timeout
    healthy_at = None
    state = container_state(container)
    while time.monotonic() < deadline:
        state = container_state(container)
        if (state["restart_count"] > injection["restart_count_before"] and state["status"] == "running"
                and state["health"] == "healthy"):
            healthy_at = time.time()
            break
        time.sleep(0.25)
    died = state["finished_at"]
    return {
        **injection,
        "restart_count_after": state["restart_count"],
        "automatic_restart": state["restart_count"] > injection["restart_count_before"],
        "died_at": died,
        "restarted_at": state["started_at"],
        "healthy_at": healthy_at,
        "kill_to_restart_s": round(state["started_at"] - died, 2) if died and state["started_at"] else None,
        "kill_to_healthy_s": round(healthy_at - died, 2) if died and healthy_at else None,
    }


class EventStream:
    """`docker events` del proyecto durante el paso, filtrado a los eventos de ciclo de vida (sin los exec)."""

    def __init__(self, path: Path) -> None:
        self.path = path
        self.process: subprocess.Popen | None = None
        self.handle = None

    def __enter__(self):
        args = ["docker", "events", "--format", "{{json .}}", "--filter", f"label=com.docker.compose.project={PROJECT}"]
        for event in EVENT_FILTERS:
            args += ["--filter", f"event={event}"]
        self.handle = self.path.open("w", encoding="utf-8")
        self.process = subprocess.Popen(args, stdout=self.handle, stderr=subprocess.DEVNULL, text=True,
                                        encoding="utf-8")
        return self

    def __exit__(self, *_exc) -> None:
        if self.process and self.process.poll() is None:
            self.process.terminate()
            self.process.wait(timeout=10)
        if self.handle:
            self.handle.close()


def readable_events(path: Path) -> list[str]:
    lines = []
    for raw in path.read_text(encoding="utf-8").splitlines():
        try:
            event = json.loads(raw)
        except json.JSONDecodeError:
            continue
        attributes = event.get("Actor", {}).get("Attributes", {})
        when = datetime.fromtimestamp(event["timeNano"] / 1e9, tz=timezone.utc).astimezone()
        extra = f" exitCode={attributes['exitCode']}" if "exitCode" in attributes else ""
        lines.append(f"{when.isoformat(timespec='milliseconds')} {attributes.get('name', '?')} {event.get('Action')}"
                     f"{extra}")
    return lines


@dataclass
class LoadRun:
    rows: list[RequestRow]
    window: SteadyWindow | None
    nginx: list[NginxEntry]
    resources: dict
    invalid_reasons: list[str]
    gaps: list[dict]


def run_load(folder: Path, users: int, steady: float, spawn_rate: float, host: str, log, on_steady,
             host_min_mb: float = 300.0, extra_env: dict | None = None,
             expected: list[tuple[float, float]] | None = None) -> LoadRun:
    """Locust con el recorder; llama a `on_steady(steady_start)` en otro hilo cuando empieza la ventana estable."""
    folder.mkdir(parents=True, exist_ok=True)
    request_log = folder / "requests.csv"
    locust: dict[str, subprocess.Popen] = {}

    def abort(reason: str) -> None:
        log(f"DETENIDO: {reason}")
        if "p" in locust and locust["p"].poll() is None:
            locust["p"].terminate()

    sampler = ResourceSampler(folder / "resources.csv", host_min_mb, abort,
                              locust_pid=lambda: locust["p"].pid if "p" in locust else None)
    env = {**os.environ, "LOCUST_REQUEST_LOG": str(request_log), "LOCUST_STEADY_SECONDS": str(steady),
           "LOCUST_READY_TIMEOUT": "120", "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1", **(extra_env or {})}
    ramp = users / spawn_rate
    command = [
        str(Path(sys.executable).with_name("locust")),
        "-f", "performance/locust/locustfile.py,performance/locust/request_recorder.py",
        "--headless", "-u", str(users), "-r", str(spawn_rate), "-H", host,
        "--run-time", f"{int(ramp + 120 + steady + 60)}s",
        "--csv", str(folder / "locust"), "--only-summary", "--loglevel", "WARNING",
    ]
    errors: list[BaseException] = []

    def wait_for_steady() -> None:
        try:
            while locust["p"].poll() is None:
                if request_log.exists():
                    with request_log.open(encoding="utf-8") as handle:
                        for line in handle:
                            if ",MARK,steady_start," in line:
                                on_steady(float(line.split(",", 1)[0]))
                                return
                time.sleep(0.5)
        except BaseException as error:  # noqa: BLE001 - se informa al final del paso
            errors.append(error)
            log(f"ERROR durante el evento: {error!r}")

    sampler.start()
    with (folder / "locust-output.txt").open("w", encoding="utf-8") as output:
        locust["p"] = subprocess.Popen(command, cwd=BACKEND, env=env, stdout=output, stderr=subprocess.STDOUT)
        watcher = threading.Thread(target=wait_for_steady, daemon=True)
        watcher.start()
        locust["p"].wait()
        watcher.join(timeout=300)
    sampler.stop_event.set()
    sampler.join(timeout=30)
    raw_nginx = compose("logs", "--no-log-prefix", "--no-color", "lb", check=False)
    with gzip.open(folder / "nginx.log.gz", "wt", encoding="utf-8") as handle:
        handle.write(raw_nginx)
    nginx = [entry for entry in (parse_nginx_line(line) for line in raw_nginx.splitlines()) if entry]
    rows = read_request_log(request_log) if request_log.exists() else []
    window = find_steady_window(rows) if rows else None
    resources = sampler.summary()
    expected = expected or []
    invalid = (sampling_problems(folder / "resources.csv", window, expected=expected) if window
               else ["sin ventana estable"])
    gaps = [{"start": iso_local(start), "seconds": round(length, 1),
             "during_injection": any(begin - 2 <= start + length and start <= end + 2 for begin, end in expected)}
            for start, length in (sampling_gaps(folder / "resources.csv", window) if window else [])]
    if window:
        resources["cpu_mean_pct"] = window_cpu_means(folder / "resources.csv", window)
    if sampler.abort_reason:
        invalid.append(f"corrida detenida por recursos: {sampler.abort_reason}")
    if errors:
        invalid.append(f"error durante el evento: {errors[0]!r}")
    if request_log.exists():
        with request_log.open("rb") as source, gzip.open(f"{request_log}.gz", "wb") as target:
            target.write(source.read())
        request_log.unlink()
    return LoadRun(rows, window, nginx, resources, invalid, gaps)


def replica_addresses() -> dict[str, str]:
    result = {}
    for cid in compose("ps", "-q", "api").split():
        name, address = docker("inspect", "-f", "{{.Name}} {{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}",
                               cid).split()
        result[f"{address}:8000"] = name.lstrip("/")
    return result


def _plot_markers(axis, markers: list[tuple[float, str]], labels: bool = True) -> None:
    """Líneas verticales de los eventos. Las etiquetas van sobre el panel, alternando a la izquierda y a la derecha de
    su línea, para que dos eventos cercanos (por ejemplo, el kill y el healthy) no se pisen."""
    for index, (x, label) in enumerate(sorted(markers)):
        axis.axvline(x, color=TEXT_SECONDARY, linestyle="--", linewidth=1)
        if labels:
            left = index % 2 == 0
            axis.annotate(label, (x, 1), xycoords=("data", "axes fraction"), xytext=(-4 if left else 4, 4),
                          textcoords="offset points", fontsize=8, color=TEXT, ha="right" if left else "left",
                          va="bottom")


def _style(axis, ylabel: str) -> None:
    axis.set_ylabel(ylabel, color=TEXT)
    axis.grid(axis="y", color="#e5e5e5", linewidth=0.8)
    axis.set_axisbelow(True)
    for side in ("top", "right"):
        axis.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        axis.spines[side].set_color("#bdbdbd")
    axis.tick_params(colors=TEXT_SECONDARY, labelsize=8)


def plot_timeline(buckets: list[dict], shares: list[dict[str, int]], names: dict[str, str], size: float,
                  markers: list[tuple[float, str]], title: str, path: Path) -> None:
    """Tres paneles con el mismo eje de tiempo: p95, req/s y respuestas por réplica (sin doble eje)."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    x = [b["start_s"] + size / 2 for b in buckets]
    fig, axes = plt.subplots(3, 1, figsize=(10, 8), sharex=True, gridspec_kw={"height_ratios": [1, 1, 1.1]})
    axes[0].plot(x, [b["p95_ms"] or 0 for b in buckets], color=SERIES_COLORS[0], linewidth=2, marker="o", markersize=4)
    _style(axes[0], "p95 (ms)")
    axes[1].plot(x, [b["rps"] for b in buckets], color=SERIES_COLORS[0], linewidth=2, marker="o", markersize=4)
    failures = [b["failures"] / size for b in buckets]
    if any(failures):
        axes[1].bar(x, failures, width=size * 0.6, color=CRITICAL, label="fallos/s")
        axes[1].legend(frameon=False, fontsize=8, loc="lower right")
    _style(axes[1], "peticiones/s")
    # El color sigue a la réplica (api-1 azul, api-2 naranja), no a su posición ni a su IP.
    addresses = sorted({address for share in shares for address in share if address in names}, key=names.get)
    bottom = [0.0] * len(shares)
    for index, address in enumerate(addresses):
        values = [share.get(address, 0) / size for share in shares]
        axes[2].bar(x, values, width=size * 0.85, bottom=bottom, color=SERIES_COLORS[index % 2],
                    edgecolor="white", linewidth=1, label=names[address])
        bottom = [b + v for b, v in zip(bottom, values)]
    # Leyenda sobre el panel, fuera del área de las barras.
    axes[2].legend(frameon=False, fontsize=8, loc="lower left", bbox_to_anchor=(0, 1.0), ncol=2,
                   borderaxespad=0.2)
    _style(axes[2], "respuestas/s por réplica")
    axes[2].set_xlabel("segundos desde el inicio de la carga estable", color=TEXT)
    for index, axis in enumerate(axes):
        _plot_markers(axis, markers, labels=index == 0)
    fig.suptitle(title, color=TEXT, fontsize=11)
    fig.tight_layout()
    fig.savefig(path, dpi=130)
    plt.close(fig)


def scale_up(args, log) -> int:
    folder = args.out_dir
    folder.mkdir(parents=True, exist_ok=True)
    reset_stack(1, log)
    events: dict = {}

    def on_steady(steady_start: float) -> None:
        events["steady_start"] = steady_start
        time.sleep(max(0.0, steady_start + args.before - time.time()))
        events["scale_command"] = time.time()
        log(f"escala a 2 réplicas a las {iso_local(events['scale_command'])}")
        compose("up", "-d", "--scale", "api=2", "--no-recreate")
        events["scale_command_returned"] = time.time()
        while time.time() - events["scale_command"] < 180:
            ids = compose("ps", "-q", "api").split()
            states = [container_state(cid)["health"] for cid in ids]
            if len(ids) == 2 and all(s == "healthy" for s in states):
                events["second_replica_healthy"] = time.time()
                log(f"segunda réplica healthy a las {iso_local(events['second_replica_healthy'])}")
                break
            time.sleep(0.5)

    with EventStream(folder / "docker-events.jsonl"):
        run = run_load(folder, args.users, args.before + args.after, args.spawn_rate, args.host, log, on_steady)
    names = replica_addresses()
    (folder / "docker-events.txt").write_text("\n".join(readable_events(folder / "docker-events.jsonl")) + "\n",
                                              encoding="utf-8")
    if not run.window or "scale_command" not in events:
        log("sin ventana estable o sin evento de escalado")
        return 1
    start, end = run.window.start, run.window.end
    scaled, healthy = events["scale_command"], events.get("second_replica_healthy")
    second = next((a for a, n in names.items() if n.endswith("-api-2")), None)
    first_served = next((e.timestamp for e in sorted(run.nginx, key=lambda e: e.timestamp)
                         if e.answered_by == second and e.timestamp >= scaled - 1), None)
    buckets = time_buckets(run.rows, start, end, args.bucket)
    shares = upstream_buckets(run.nginx, start, end, args.bucket)
    phases = {
        "antes (1 réplica)": phase_summary(run.rows, start, scaled),
        "transición (orden → healthy)": phase_summary(run.rows, scaled, healthy or scaled),
        "después (2 réplicas)": phase_summary(run.rows, healthy or scaled, end),
    }
    result = {"users": args.users, "events": {k: iso_local(v) for k, v in events.items()},
              "seconds_to_healthy": round(healthy - scaled, 2) if healthy else None,
              "first_request_to_second_replica": iso_local(first_served) if first_served else None,
              "seconds_to_first_request": round(first_served - scaled, 1) if first_served else None,
              "replicas": names, "phases": phases, "buckets": buckets,
              "shares": shares, "valid": not run.invalid_reasons, "invalid_reasons": run.invalid_reasons, "sampling_gaps": run.gaps,
              "resources": run.resources}
    (folder / "metrics.json").write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    markers = [(scaled - start, "orden --scale api=2")]
    if healthy:
        markers.append((healthy - start, "api-2 healthy"))
    plot_timeline(buckets, shares, names, args.bucket, markers,
                  f"Entrada de la segunda réplica con {args.users} usuarios", folder / "escalado-timeline.png")
    write_scale_up_report(result, args, folder / "resultados-paso3.md")
    log("Fin del paso 3.")
    return 0


def write_scale_up_report(result: dict, args, path: Path) -> None:
    lines = [
        f"# Paso 3: entrada de la segunda réplica con {result['users']} usuarios",
        "",
        f"- Válido: {'Sí' if result['valid'] else 'No: ' + '; '.join(result['invalid_reasons'])}.",
        f"- Huecos de muestreo de más de 5 s: {gaps_text(result.get('sampling_gaps', []))}.",
        f"- Orden de escalado (`up -d --scale api=2 --no-recreate`): {result['events']['scale_command']}.",
        f"- Segunda réplica healthy: {result['events'].get('second_replica_healthy', '—')}"
        f" ({result['seconds_to_healthy']} s después de la orden).",
        f"- Primera respuesta atendida por la segunda réplica (registro de nginx, resolución de 1 s):"
        f" {result['first_request_to_second_replica']} ({result['seconds_to_first_request']} s después de la orden).",
        f"- Réplicas: {', '.join(f'`{n}` = {a}' for a, n in sorted(result['replicas'].items()))}.",
        "",
        "## Antes y después",
        "",
        "| Tramo | Duración (s) | Peticiones | req/s | p50 (ms) | p95 (ms) | Errores | 502 |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for name, phase in result["phases"].items():
        lines.append(f"| {name} | {phase['seconds']} | {phase['requests']} | {phase['rps']} | {_ms(phase['p50_ms'])} |"
                     f" {_ms(phase['p95_ms'])} | {phase['failures']} ({phase['error_rate']:.2%}) |"
                     f" {phase['status_502']} |")
    lines += ["", f"## Por tramos de {args.bucket:g} s", "",
              "| Desde (s) | req/s | p95 (ms) | Fallos | 502 | Respuestas por réplica |", "|---|---|---|---|---|---|"]
    for bucket, share in zip(result["buckets"], result["shares"]):
        split = ", ".join(f"{result['replicas'].get(a, a)}: {c}" for a, c in sorted(share.items())) or "—"
        lines.append(f"| {bucket['start_s']:.0f} | {bucket['rps']} | {_ms(bucket['p95_ms'])} | {bucket['failures']} |"
                     f" {bucket['status_502']} | {split} |")
    means = result["resources"].get("cpu_mean_pct", {})
    lines += ["", "## Recursos (media de toda la ventana estable)", "",
              f"- CPU del host: {means.get(HOST_CPU, '—')} %; Locust: {means.get(LOCUST_CPU, '—')} %.",
              f"- Host: disponible mín. {result['resources']['host_min_available_mb']} MB; swap de la VM máx."
              f" {result['resources']['vm_max_swap_used_mb']} MB.",
              "", "Gráfica: `escalado-timeline.png`. Eventos de Docker: `docker-events.txt`."]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


MONITOR_SCRIPT = Path(__file__).with_name("monitor_availability.py")


def start_monitor(folder: Path, prefix: str, seconds: float, host: str) -> subprocess.Popen:
    """`monitor_availability.py` sondeando /health por el balanceador cada 1 s, a intervalo fijo y sin esperar la
    respuesta anterior (tiempo límite de 10 s por sondeo)."""
    return subprocess.Popen(
        [sys.executable, str(MONITOR_SCRIPT), "--url", f"{host}/health", "--duration", f"{seconds:.0f}",
         "--interval", "1", "--timeout", "10", "--out-dir", str(folder), "--prefix", prefix, "--no-plot"],
        cwd=BACKEND, stdout=(folder / f"{prefix}-monitor-output.txt").open("w", encoding="utf-8"),
        stderr=subprocess.STDOUT, env={**os.environ, "PYTHONUTF8": "1"},
    )


def read_health_probes(path: Path) -> list[tuple[float, int, float]]:
    from performance.monitor_availability import read_probe_csv

    return [(p.timestamp.timestamp(), p.status, p.latency_ms) for p in read_probe_csv(path)]


def crash(args, log) -> int:
    folder = args.out_dir
    folder.mkdir(parents=True, exist_ok=True)
    reset_stack(2, log)
    container = f"{PROJECT}-{args.target}"
    recovery: dict = {}
    expected: list[tuple[float, float]] = []
    # Rampa, hasta 60 s de preparación, la carga y margen; se corta al terminar la carga.
    monitor_seconds = args.users / args.spawn_rate + 60 + args.warmup + args.after + 120
    monitor = start_monitor(folder, "health", monitor_seconds, args.host)
    log("monitor de /health por el balanceador arrancado (1 s, intervalo fijo)")
    time.sleep(5)

    def on_steady(steady_start: float) -> None:
        time.sleep(max(0.0, steady_start + args.warmup - time.time()))
        injection = kill_replica(container, folder / "injections.csv", log)
        recovery.update(watch_recovery(container, injection))
        expected.append((injection["issued"], recovery.get("healthy_at") or time.time()))
        log(f"{container}: RestartCount {recovery['restart_count_before']} → {recovery['restart_count_after']},"
            f" muerte → healthy {recovery['kill_to_healthy_s']} s")

    with EventStream(folder / "docker-events.jsonl"):
        run = run_load(folder, args.users, args.warmup + args.after, args.spawn_rate, args.host, log, on_steady,
                       expected=expected)
    time.sleep(12)  # que respondan los sondeos en vuelo (tiempo límite de 10 s)
    monitor.terminate()
    monitor.wait(timeout=30)
    names = replica_addresses()
    (folder / "docker-events.txt").write_text("\n".join(readable_events(folder / "docker-events.jsonl")) + "\n",
                                              encoding="utf-8")
    if not run.window or "issued" not in recovery:
        log("sin ventana estable o sin caída")
        return 1
    start, end = run.window.start, run.window.end
    healthy = recovery.get("healthy_at") or end
    nginx_errors = [line for line in gzip.open(folder / "nginx.log.gz", "rt", encoding="utf-8").read().splitlines()
                    if "[error]" in line]
    (folder / "nginx-errors.txt").write_text("\n".join(nginx_errors) + "\n", encoding="utf-8")
    error_times = [datetime.strptime(line[:19], "%Y/%m/%d %H:%M:%S").replace(tzinfo=timezone.utc).timestamp()
                   for line in nginx_errors if re.match(r"^\d{4}/\d{2}/\d{2} ", line)]
    load_failures = [r.timestamp for r in run.rows if is_load_request(r) and not r.success]
    died = effective_death(recovery["issued"], recovery.get("died_at"), load_failures)
    probes = read_health_probes(folder / "health-health-raw.csv")
    buckets = time_buckets(run.rows, start, end, args.bucket)
    shares = upstream_buckets(run.nginx, start, end, args.bucket)
    result = {
        "users": args.users, "target": container, "replicas": names,
        "recovery": {k: (iso_local(v) if k in {"issued", "command_returned", "died_at", "restarted_at", "healthy_at"}
                         and v else v) for k, v in recovery.items()},
        "effective_death": iso_local(died),
        "docker_lag_s": round(recovery["died_at"] - died, 2) if recovery.get("died_at") else None,
        "death_to_healthy_s": round(healthy - died, 2),
        "outage_availability": outage_availability(run.rows, died, healthy),
        "health_during_outage": health_during(probes, died, healthy),
        "health_during_window": health_during(probes, start, end),
        "phases": {
            "antes de la caída": phase_summary(run.rows, start, died, include_end=False),
            "caída (muerte → healthy)": phase_summary(run.rows, died, healthy),
            "después de healthy": phase_summary(run.rows, healthy, end),
        },
        # El registro de nginx tiene resolución de 1 s: la ventana se amplía 1 s por lado.
        "served_during_outage": served_by(run.nginx, died - 1, healthy + 1),
        "nginx_errors_during_outage": sum(died - 1 <= t <= healthy + 1 for t in error_times),
        "buckets": buckets, "shares": shares,
        "valid": not run.invalid_reasons, "invalid_reasons": run.invalid_reasons, "sampling_gaps": run.gaps, "resources": run.resources,
    }
    (folder / "metrics.json").write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    markers = [(died - start, f"kill -9 {args.target}")]
    if recovery.get("healthy_at"):
        markers.append((recovery["healthy_at"] - start, f"{args.target} healthy"))
    plot_timeline(buckets, shares, names, args.bucket, markers,
                  f"Caída de {args.target} con 2 réplicas y {args.users} usuarios", folder / "caida-timeline.png")
    write_crash_report(result, args, folder / "resultados-paso4.md")
    log("Fin del paso 4.")
    return 0


def _availability_line(item: dict) -> str:
    if item["x"] is None:
        return "- Disponibilidad durante la caída: sin peticiones en el tramo."
    return (f"- Disponibilidad durante la caída (X = correctas ÷ peticiones de la carga): {item['correct']} ÷"
            f" {item['requests']} = **{item['x']:.2%}**.")


def _health_line(label: str, item: dict) -> str:
    answer = "Sí" if item["all_200"] else f"**No**: {item['non_200']} sin 200 ({', '.join(map(str, item['statuses']))})"
    return (f"- `/health` por el balanceador {label}: ¿siempre 200? {answer}. {item['probes']} sondeos, latencia máxima"
            f" {item['max_latency_ms']:.0f} ms, mayor intervalo entre envíos {item['max_send_interval_s']} s.")


def write_crash_report(result: dict, args, path: Path) -> None:
    rec = result["recovery"]
    lines = [
        f"# Paso 4: caída de una réplica con 2 réplicas y {result['users']} usuarios",
        "",
        f"- Válido: {'Sí' if result['valid'] else 'No: ' + '; '.join(result['invalid_reasons'])}.",
        f"- Huecos de muestreo de más de 5 s: {gaps_text(result.get('sampling_gaps', []))}.",
        f"- Réplica tirada: `{result['target']}`, con `kill -9` al PID {rec['pid']} desde la VM de Docker, a las"
        f" {rec['issued']}.",
        f"- Muerte del proceso (`FinishedAt`): {rec['died_at']}. Rearranque (`StartedAt`): {rec['restarted_at']}."
        f" Healthy: {rec['healthy_at']}.",
        f"- Muerte → rearranque: {rec['kill_to_restart_s']} s. Muerte → healthy: **{rec['kill_to_healthy_s']} s**"
        " (según Docker).",
        f"- Muerte que ve el tráfico (primer fallo de la carga): {result['effective_death']}, "
        f"{result['docker_lag_s']} s antes de `FinishedAt`. Desde ahí hasta healthy: **{result['death_to_healthy_s']} s**."
        " Los tramos de abajo usan esta hora.",
        _availability_line(result["outage_availability"]),
        _health_line("durante la caída (muerte → healthy)", result["health_during_outage"]),
        _health_line("en toda la ventana estable", result["health_during_window"]),
        f"- `RestartCount`: {rec['restart_count_before']} → {rec['restart_count_after']}. Reinicio automático:"
        f" {'Sí' if rec['automatic_restart'] else '**No**'}.",
        f"- Errores de nginx (`[error]`) durante la caída: {result['nginx_errors_during_outage']}"
        " (detalle en `nginx-errors.txt`).",
        "",
        "## Quién atendió durante la caída (muerte → healthy, ±1 s por la resolución del registro de nginx)",
        "",
        "| Réplica | Respuestas | Correctas (< 500) | 502 | Reintentadas desde la otra réplica |",
        "|---|---|---|---|---|",
    ]
    for address, item in sorted(result["served_during_outage"].items()):
        lines.append(f"| {result['replicas'].get(address, address)} | {item['responses']} | {item['ok']} |"
                     f" {item['status_502']} | {item['retried']} |")
    lines += ["", "## Antes, durante y después", "",
              "| Tramo | Duración (s) | Peticiones | req/s | p95 (ms) | Errores | 502 |", "|---|---|---|---|---|---|---|"]
    for name, phase in result["phases"].items():
        lines.append(f"| {name} | {phase['seconds']} | {phase['requests']} | {phase['rps']} | {_ms(phase['p95_ms'])} |"
                     f" {phase['failures']} ({phase['error_rate']:.2%}) | {phase['status_502']} |")
    lines += ["", f"## Por tramos de {args.bucket:g} s", "",
              "| Desde (s) | req/s | p95 (ms) | Fallos | 502 | Respuestas por réplica |", "|---|---|---|---|---|---|"]
    for bucket, share in zip(result["buckets"], result["shares"]):
        split = ", ".join(f"{result['replicas'].get(a, a)}: {c}" for a, c in sorted(share.items())) or "—"
        lines.append(f"| {bucket['start_s']:.0f} | {bucket['rps']} | {_ms(bucket['p95_ms'])} | {bucket['failures']} |"
                     f" {bucket['status_502']} | {split} |")
    lines += ["", "Gráfica: `caida-timeline.png`. Eventos de Docker: `docker-events.txt`. Inyección: `injections.csv`."
              " Sondeos a /health: `health-health-raw.csv` (hora de envío y de respuesta de cada uno)."]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def availability(args, log) -> int:
    folder = args.out_dir
    folder.mkdir(parents=True, exist_ok=True)
    validate_injection_offsets(args.injections_at, args.duration, args.min_gap)
    reset_stack(1, log)
    container = f"{PROJECT}-{args.target}"
    injections_csv = folder / f"{args.prefix}-injections.csv"
    recoveries: list[dict] = []
    expected: list[tuple[float, float]] = []
    monitor_script = MONITOR_SCRIPT
    # 20 s antes de Locust, la rampa, hasta 60 s de preparación, la carga estable y 30 s de margen.
    monitor_seconds = 20 + args.users / args.spawn_rate + 60 + args.duration + 30
    monitor = start_monitor(folder, args.prefix, monitor_seconds, args.host)
    log(f"monitor de /health arrancado por {monitor_seconds:.0f} s")
    time.sleep(20)

    def on_steady(steady_start: float) -> None:
        for offset in sorted(args.injections_at):
            time.sleep(max(0.0, steady_start + offset - time.time()))
            injection = kill_replica(container, injections_csv, log)
            recovery = watch_recovery(container, injection)
            recoveries.append(recovery)
            expected.append((injection["issued"], recovery.get("healthy_at") or time.time()))
            log(f"  RestartCount {recovery['restart_count_before']} → {recovery['restart_count_after']},"
                f" muerte → healthy {recovery['kill_to_healthy_s']} s")

    with EventStream(folder / f"{args.prefix}-docker-events.jsonl"):
        run = run_load(folder / f"{args.prefix}-locust", args.users, args.duration, args.spawn_rate, args.host, log,
                       on_steady, expected=expected)
    (folder / f"{args.prefix}-docker-events.txt").write_text(
        "\n".join(readable_events(folder / f"{args.prefix}-docker-events.jsonl")) + "\n", encoding="utf-8")
    monitor.wait(timeout=monitor_seconds + 120)
    locust_folder = folder / f"{args.prefix}-locust"
    analysis = subprocess.run(
        [sys.executable, str(monitor_script), "--url", f"{args.host}/health", "--out-dir", str(folder),
         "--prefix", args.prefix, "--from-csv", str(folder / f"{args.prefix}-health-raw.csv"),
         "--injections", str(injections_csv), "--locust-history", str(locust_folder / "locust_stats_history.csv"),
         "--locust-failures", str(locust_folder / "locust_failures.csv")],
        cwd=BACKEND, capture_output=True, text=True, encoding="utf-8", env={**os.environ,
                                                                            "PYTHONUTF8": "1"},
    )
    (folder / "monitor-analysis.txt").write_text(analysis.stdout + analysis.stderr, encoding="utf-8")
    log(analysis.stdout.strip() or analysis.stderr.strip())
    with (folder / f"{args.prefix}-recovery-docker.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["injection", "container", "pid", "issued", "died_at", "restarted_at", "healthy_at",
                         "kill_to_restart_s", "kill_to_healthy_s", "restart_count_before", "restart_count_after",
                         "automatic_restart"])
        for index, item in enumerate(recoveries, start=1):
            writer.writerow([index, item["container"], item["pid"], iso_local(item["issued"]),
                             iso_local(item["died_at"]) if item["died_at"] else "",
                             iso_local(item["restarted_at"]) if item["restarted_at"] else "",
                             iso_local(item["healthy_at"]) if item["healthy_at"] else "",
                             item["kill_to_restart_s"], item["kill_to_healthy_s"], item["restart_count_before"],
                             item["restart_count_after"], item["automatic_restart"]])
    checked = check_incidents(folder, args.prefix, [r["issued"] for r in recoveries])
    log(f"MTTR (caídas observadas sin huecos de sondeo): {mttr_of(checked)} s; con todas: "
        f"{mttr_of(checked, only_valid=False)} s")
    summary = {
        "mttr_valid_s": mttr_of(checked), "mttr_all_s": mttr_of(checked, only_valid=False),
        "probe_check": [{**item, "start": iso_local(item["start"]),
                         "end": iso_local(item["end"]) if item["end"] else None} for item in checked],
        "users": args.users, "duration_s": args.duration, "injections_at_s": sorted(args.injections_at),
        "recoveries": len(recoveries), "valid": not run.invalid_reasons, "invalid_reasons": run.invalid_reasons, "sampling_gaps": run.gaps,
        "window": {"start": iso_local(run.window.start), "end": iso_local(run.window.end)} if run.window else None,
        "load": phase_summary(run.rows, run.window.start, run.window.end) if run.window else None,
        "resources": run.resources, "monitor_exit_code": analysis.returncode,
    }
    (folder / f"{args.prefix}-run.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False),
                                                    encoding="utf-8")
    log("Fin de run3.")
    return 0 if analysis.returncode == 0 else 1


def check_incidents(folder: Path, prefix: str, injections: list[float]) -> list[dict]:
    """Aplica `probe_gap_check` a las caídas del monitor y lo deja en `<prefix>-probe-check.csv`."""
    incidents = []
    with (folder / f"{prefix}-incidents.csv").open(encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            incidents.append({
                "incident": int(row["incident"]),
                "start": datetime.fromisoformat(row["start"]).timestamp(),
                "end": datetime.fromisoformat(row["end"]).timestamp() if row["end"] else None,
                "duration_s": float(row["duration_s"]), "injected": row["injected"] == "true",
            })
    probes = [p[0] for p in read_health_probes(folder / f"{prefix}-health-raw.csv")]
    checked = probe_gap_check(probes, incidents, injections)
    with (folder / f"{prefix}-probe-check.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["incident", "start", "end", "duration_s", "injected", "probes", "max_probe_interval_s",
                         "valid_for_mttr"])
        for item in checked:
            writer.writerow([item["incident"], iso_local(item["start"]), iso_local(item["end"]) if item["end"] else "",
                             item["duration_s"], item["injected"], item["probes"], item["max_probe_interval_s"],
                             item["valid_for_mttr"]])
    return checked


def replot(args, log) -> int:
    """Vuelve a dibujar la gráfica del paso 3 o del paso 4 con los datos guardados (`metrics.json` y
    `requests.csv.gz`), sin repetir la carga."""
    folder = args.out_dir
    metrics = json.loads((folder / "metrics.json").read_text(encoding="utf-8"))
    window = find_steady_window(read_request_log(folder / "requests.csv.gz"))
    epoch = lambda value: datetime.fromisoformat(value).timestamp()
    if "events" in metrics:
        events = metrics["events"]
        markers = [(epoch(events["scale_command"]) - window.start, "orden --scale api=2")]
        if events.get("second_replica_healthy"):
            markers.append((epoch(events["second_replica_healthy"]) - window.start, "api-2 healthy"))
        title, name, size = (f"Entrada de la segunda réplica con {metrics['users']} usuarios", "escalado-timeline.png",
                             20.0)
    else:
        target = metrics["target"].removeprefix(f"{PROJECT}-")
        died = epoch(metrics.get("effective_death") or metrics["recovery"]["died_at"])
        markers = [(died - window.start, f"kill -9 {target}")]
        if metrics["recovery"].get("healthy_at"):
            markers.append((epoch(metrics["recovery"]["healthy_at"]) - window.start, f"{target} healthy"))
        title, name, size = (f"Caída de {target} con 2 réplicas y {metrics['users']} usuarios", "caida-timeline.png",
                             5.0)
    size = metrics["buckets"][1]["start_s"] - metrics["buckets"][0]["start_s"] if len(metrics["buckets"]) > 1 else size
    plot_timeline(metrics["buckets"], metrics["shares"], metrics["replicas"], size, markers, title, folder / name)
    log(f"gráfica regenerada: {folder / name}")
    return 0


def probe_check(args, log) -> int:
    with (args.out_dir / f"{args.prefix}-injections.csv").open(encoding="utf-8") as handle:
        injections = [datetime.fromisoformat(row["timestamp"]).timestamp() for row in csv.DictReader(handle)]
    checked = check_incidents(args.out_dir, args.prefix, injections)
    for item in checked:
        log(f"caída {item['incident']}: {item['duration_s']} s, {item['probes']} sondeos, mayor intervalo "
            f"{item['max_probe_interval_s']} s, {'vale' if item['valid_for_mttr'] else 'NO vale'} para el MTTR")
    log(f"MTTR con caídas válidas: {mttr_of(checked)} s; con todas: {mttr_of(checked, only_valid=False)} s")
    return 0


def segment_linestyles(valid: list[bool]) -> list[str]:
    """Estilo de cada tramo entre escalones consecutivos: continuo solo si los dos escalones son válidos."""
    return ["-" if left and right else "--" for left, right in zip(valid, valid[1:])]


def invalid_label_offset(value: float, other: float | None) -> int:
    """Desplazamiento vertical (puntos) de la etiqueta «inválido»: por fuera de la otra serie en la misma carga."""
    return 10 if other is None or value >= other else -14


def compare_chart(args, log) -> int:
    """p95 y req/s por carga, 1 frente a 2 réplicas, en dos paneles. Los escalones inválidos van con marcador hueco,
    tramo discontinuo y la etiqueta «inválido»."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D

    results = json.loads(args.results.read_text(encoding="utf-8"))
    handles: list = []
    by_step = {(r["replicas"], r["users"]): r for r in results if r["metrics"]}
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2))
    for index, replicas in enumerate(sorted({r["replicas"] for r in results})):
        items = sorted((r for r in results if r["replicas"] == replicas and r["metrics"]), key=lambda r: r["users"])
        users = [r["users"] for r in items]
        valid = [item.get("valid", True) for item in items]
        color = SERIES_COLORS[index]
        label = f"{replicas} réplica" + ("s" if replicas > 1 else "")
        handles.append(Line2D([], [], color=color, linewidth=2, marker="o", markersize=7, label=label))
        for axis, key in ((axes[0], "p95_ms"), (axes[1], "throughput_rps")):
            values = [r["metrics"][key] for r in items]
            for start, style in enumerate(segment_linestyles(valid)):
                axis.plot(users[start:start + 2], values[start:start + 2], color=color, linewidth=2, linestyle=style)
            for user_count, value, is_valid in zip(users, values, valid):
                axis.plot(user_count, value, marker="o", markersize=8, color=color,
                          markerfacecolor=color if is_valid else "white", markeredgewidth=2)
                if not is_valid:
                    others = [by_step[(other, user_count)]["metrics"][key] for other in {r["replicas"] for r in results}
                              if other != replicas and (other, user_count) in by_step]
                    offset = invalid_label_offset(value, max(others, default=None))
                    axis.annotate("inválido", (user_count, value), xytext=(0, offset), textcoords="offset points",
                                  fontsize=7, color=TEXT_SECONDARY, ha="center", va="center")
            axis.annotate(label, (users[-1], values[-1]), xytext=(6, 0), textcoords="offset points", fontsize=8,
                          color=TEXT, va="center")
    axes[0].axhline(5000, color=CRITICAL, linestyle=":", linewidth=1)
    axes[0].annotate("límite p95 = 5 s", (1, 5000), xycoords=("axes fraction", "data"), xytext=(-4, 4),
                     textcoords="offset points", fontsize=8, color=TEXT_SECONDARY, ha="right")
    axes[0].set_ylim(0, 5600)
    _style(axes[0], "p95 (ms)")
    axes[1].set_ylim(0, None)
    _style(axes[1], "peticiones/s")
    handles.append(Line2D([], [], color=TEXT_SECONDARY, linewidth=2, linestyle="--", marker="o", markersize=7,
                          markerfacecolor="white", markeredgewidth=2, label="escalón inválido (exploratorio)"))
    for axis in axes:
        axis.set_xlabel("usuarios virtuales", color=TEXT)
        axis.set_xticks(sorted({r["users"] for r in results}))
        axis.set_xlim(15, 235)
    axes[1].legend(handles=handles, frameon=False, fontsize=8, loc="upper left")
    fig.suptitle("Paso 2: 1 frente a 2 réplicas (marcador hueco y tramo discontinuo = escalón inválido por huecos de "
                 "muestreo; solo exploratorio)", color=TEXT, fontsize=10)
    fig.tight_layout()
    fig.savefig(args.out, dpi=130)
    plt.close(fig)
    log(f"gráfica: {args.out}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)

    def common(p, bucket: float) -> None:
        p.add_argument("--users", type=int, required=True)
        p.add_argument("--spawn-rate", type=float, default=2.0)
        p.add_argument("--host", default="http://localhost:8080")
        p.add_argument("--bucket", type=float, default=bucket)
        p.add_argument("--out-dir", type=Path, required=True)

    p = sub.add_parser("scale-up")
    common(p, 20.0)
    p.add_argument("--before", type=float, default=120.0)
    p.add_argument("--after", type=float, default=180.0)
    p = sub.add_parser("crash")
    common(p, 5.0)
    p.add_argument("--target", default="api-1")
    p.add_argument("--warmup", type=float, default=60.0)
    p.add_argument("--after", type=float, default=180.0)
    p = sub.add_parser("availability")
    common(p, 20.0)
    p.add_argument("--target", default="api-1")
    p.add_argument("--duration", type=float, default=960.0)
    p.add_argument("--injections-at", type=float, nargs="+", default=[180.0, 420.0, 660.0])
    p.add_argument("--prefix", default="run3")
    p.add_argument("--min-gap", type=float, default=MIN_INJECTION_GAP_S,
                   help="separación mínima entre caídas (180 s; solo se baja en pruebas cortas del script)")
    p = sub.add_parser("replot")
    p.add_argument("--out-dir", type=Path, required=True, help="carpeta del paso 3 o del paso 4")
    p = sub.add_parser("probe-check")
    p.add_argument("--out-dir", type=Path, required=True, help="carpeta de una corrida de availability")
    p.add_argument("--prefix", default="run3")
    p = sub.add_parser("compare-chart")
    p.add_argument("--results", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if getattr(args, "host", None) and not re.match(r"^http://(localhost|127\.0\.0\.1)(:\d+)?$", args.host):
        parser.error("solo se permite la pila local (http://localhost o http://127.0.0.1)")
    out = getattr(args, "out_dir", None) or args.out.parent
    out.mkdir(parents=True, exist_ok=True)

    def log(message: str) -> None:
        line = f"{time.strftime('%H:%M:%S')} {message}"
        print(line, flush=True)
        if args.command in {"probe-check", "replot"}:
            return  # analiza una corrida guardada: no se toca su progress.log
        with (out / "progress.log").open("a", encoding="utf-8") as handle:
            handle.write(line + "\n")

    handlers = {"scale-up": scale_up, "crash": crash, "availability": availability, "compare-chart": compare_chart,
                "probe-check": probe_check, "replot": replot}
    return handlers[args.command](args, log)


if __name__ == "__main__":
    sys.exit(main())
