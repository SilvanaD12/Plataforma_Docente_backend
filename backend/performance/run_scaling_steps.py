"""Escalamiento con Docker (fase 2 de QA-18): escalones de carga con 1 y con 2 réplicas detrás de nginx.

Solo contra la pila local `platform5e-scale` (`docker-compose.scale.yml`, `LLM_PROVIDER=rules`, sin claves de IA).
Nunca contra Render, Neon ni Vercel.

Las configuraciones se alternan por escalón: para cada carga, primero 1 réplica y luego 2, para que una lentitud
pasajera del host no caiga solo sobre una de ellas. En cada escalón:
1. Reinicia la pila con la base vacía: `down -v`, `up -d --scale api=<n>` (dbmate migra una sola vez).
2. Corre Locust con el mismo locustfile y el mismo spawn rate, más `request_recorder.py`, que marca la ventana estable:
   empieza cuando todos los usuarios arrancaron y terminaron su «[preparación]», y dura `--steady` segundos.
   Locust corre con `PYTHONUTF8=1`, para que sus CSV salgan en UTF-8.
3. Cada 2 s registra la memoria y la CPU del host, la memoria y el swap de la VM de Docker, `docker stats`, la CPU y la
   memoria del proceso de Locust, y las conexiones de PostgreSQL por réplica (`connections.csv`).
   Si la ventana estable tiene huecos de muestreo de más de 5 s o el host baja de 300 MB disponibles, el escalón se
   marca inválido y la corrida sigue. Solo se detiene todo (código 3) si la VM usa swap o el host sigue por debajo de
   `--host-min-mb` MB en 3 muestras seguidas.
Antes del primer escalón mide la línea base del host en reposo, con la pila detenida (`--baseline-seconds`).
4. Calcula las métricas de la ventana estable sin las peticiones «[preparación]» ni las marcas internas.
   Si el escalón no cumple (p95 > 5 s o errores > 5 %), es el punto de quiebre de esa configuración y esa configuración
   no sube más; la otra sigue.

Uso (PowerShell, desde backend/; en el intento 2 se corrió desde una copia en C:, ver el README de la evidencia):
    .venv\\Scripts\\python performance\\run_scaling_steps.py --replicas 1 2 --users 25 50 100 200 `
        --out-dir ..\\docs\\evidence\\estres-y-disponibilidad\\escalamiento-docker\\paso2
"""

from __future__ import annotations

import argparse
import csv
import gzip
import json
import math
import os
import re
import shutil
import subprocess
import sys
import threading
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
COMPOSE_FILE = "docker-compose.scale.yml"
PROJECT = "platform5e-scale"
DB_CONTAINER = f"{PROJECT}-db-1"
# Credenciales de prueba de la base local de docker-compose.scale.yml (no son secretos de producción).
DB_USER = os.environ.get("SCALE_DB_USER", "platform")
DB_NAME = os.environ.get("SCALE_DB_NAME", "platform5e")
P95_LIMIT_MS = 5000.0
ERROR_LIMIT = 0.05
HOST_CPU = "host (% del total)"
LOCUST_CPU = "locust (host)"
# Un escalón es inválido con huecos de muestreo de más de 5 s o el host por debajo de 300 MB disponibles en su ventana
# estable. La corrida entera se detiene solo si la VM usa swap o el host sigue por debajo de 300 MB en 3 muestras
# seguidas (unos 6 s).
GAP_LIMIT_S = 5.0
HOST_MIN_VALID_MB = 300
STOP_LOW_MEMORY_SAMPLES = 3
UPSTREAM_PATTERN = re.compile(r"upstream=([^\s,]+(?:,\s[^\s,]+)*)")
EXIT_RESOURCE_ABORT = 3


# ---------------------------------------------------------------------------------------------------------------------
# Análisis (sin efectos secundarios; probado en tests/unit/test_run_scaling_steps.py)
# ---------------------------------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class RequestRow:
    timestamp: float
    request_type: str
    name: str
    response_time_ms: float
    success: bool
    status_code: str
    error: str


@dataclass(frozen=True)
class SteadyWindow:
    start: float
    end: float
    ready_timeout: bool

    @property
    def seconds(self) -> float:
        return max(self.end - self.start, 0.0)


@dataclass
class StepMetrics:
    requests: int = 0
    failures: int = 0
    throughput_rps: float = 0.0
    p50_ms: float | None = None
    p95_ms: float | None = None
    p99_ms: float | None = None
    max_ms: float | None = None
    error_rate: float = 0.0
    business_429: int = 0
    full_request_count: int = 0
    full_request_failures: int = 0
    full_request_p95_ms: float | None = None
    preparation_requests: int = 0
    preparation_failures: int = 0
    failure_kinds: dict[str, int] = field(default_factory=dict)


def read_request_log(path: Path) -> list[RequestRow]:
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf-8", newline="") as handle:
        return [
            RequestRow(float(r["timestamp"]), r["request_type"], r["name"], float(r["response_time_ms"] or 0),
                       r["success"] == "1", r["status_code"], r["error"])
            for r in csv.DictReader(handle)
        ]


def find_steady_window(rows: list[RequestRow]) -> SteadyWindow | None:
    marks = {r.name: r.timestamp for r in rows if r.request_type == "MARK"}
    if "steady_start" not in marks:
        return None
    end = marks.get("steady_end") or max(r.timestamp for r in rows)
    return SteadyWindow(marks["steady_start"], end, "ready_timeout" in marks)


def percentile(values: list[float], q: float) -> float | None:
    """Percentil por rango más cercano, el mismo criterio que usan los resúmenes de QA-17."""
    if not values:
        return None
    ordered = sorted(values)
    rank = max(1, math.ceil(q / 100 * len(ordered)))
    return ordered[rank - 1]


def is_business_429(row: RequestRow) -> bool:
    return "[429 pedidos activos]" in row.name


def is_load_request(row: RequestRow) -> bool:
    """Peticiones HTTP de la carga: sin marcas, sin «[preparación]», sin el pedido completo ni el 429 de negocio."""
    return row.request_type not in {"MARK", "PEDIDO"} and not row.name.startswith("[") and not is_business_429(row)


def failure_kind(row: RequestRow) -> str:
    if row.status_code.startswith("5"):
        return "5xx"
    if row.status_code == "429":
        return "429"
    if row.status_code in {"", "0"}:
        return "conexion_o_timeout"
    return "otro"


def compute_step_metrics(rows: list[RequestRow], window: SteadyWindow) -> StepMetrics:
    metrics = StepMetrics()
    preparation = [r for r in rows if r.name.startswith("[preparación]")]
    metrics.preparation_requests = len(preparation)
    metrics.preparation_failures = sum(not r.success for r in preparation)
    in_window = [r for r in rows if window.start <= r.timestamp <= window.end]
    load = [r for r in in_window if is_load_request(r)]
    times = [r.response_time_ms for r in load]
    metrics.requests = len(load)
    metrics.failures = sum(not r.success for r in load)
    metrics.throughput_rps = len(load) / window.seconds if window.seconds else 0.0
    metrics.p50_ms, metrics.p95_ms, metrics.p99_ms = (percentile(times, q) for q in (50, 95, 99))
    metrics.max_ms = max(times) if times else None
    metrics.error_rate = metrics.failures / metrics.requests if metrics.requests else 0.0
    metrics.business_429 = sum(is_business_429(r) for r in in_window)
    full = [r for r in in_window if r.request_type == "PEDIDO"]
    metrics.full_request_count = len(full)
    metrics.full_request_failures = sum(not r.success for r in full)
    metrics.full_request_p95_ms = percentile([r.response_time_ms for r in full], 95)
    for row in load:
        if not row.success:
            kind = failure_kind(row)
            metrics.failure_kinds[kind] = metrics.failure_kinds.get(kind, 0) + 1
    return metrics


def window_cpu_means(resources_csv: Path, window: SteadyWindow) -> dict[str, float]:
    """CPU media de cada contenedor, de Locust y del host, solo dentro de la ventana estable."""
    samples: dict[str, list[float]] = {}
    with resources_csv.open(encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            if not window.start <= float(row["timestamp"]) <= window.end:
                continue
            if row["container"]:
                samples.setdefault(row["container"], []).append(float(row["cpu_pct"]))
            elif row.get("host_cpu_pct"):
                samples.setdefault(HOST_CPU, []).append(float(row["host_cpu_pct"]))
    return {name: round(sum(values) / len(values), 1) for name, values in samples.items() if values}


def _host_samples(resources_csv: Path, window: SteadyWindow) -> list[tuple[float, float]]:
    samples = []
    with resources_csv.open(encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            if row["container"] or not row["host_available_mb"]:
                continue
            timestamp = float(row["timestamp"])
            if window.start <= timestamp <= window.end:
                samples.append((timestamp, float(row["host_available_mb"])))
    return samples


def sampling_gaps(resources_csv: Path, window: SteadyWindow,
                  gap_limit_s: float = GAP_LIMIT_S) -> list[tuple[float, float]]:
    """Huecos del muestreo de más de `gap_limit_s` en la ventana estable, como (inicio, duración)."""
    edges = [window.start, *(t for t, _ in _host_samples(resources_csv, window)), window.end]
    return [(a, b - a) for a, b in zip(edges, edges[1:]) if b - a > gap_limit_s]


def sampling_problems(resources_csv: Path, window: SteadyWindow, gap_limit_s: float = GAP_LIMIT_S,
                      host_min_mb: float = HOST_MIN_VALID_MB,
                      expected: list[tuple[float, float]] | None = None) -> list[str]:
    """Motivos para marcar inválido un escalón: huecos del muestreo o memoria del host baja en la ventana estable.

    `expected` son intervalos (inicio, fin) en los que un hueco es esperable porque lo provoca la prueba, como una
    caída inyectada: `docker stats` espera al contenedor que se reinicia. Esos huecos no invalidan el escalón; se
    informan aparte (ver `sampling_gaps`).
    """
    samples = _host_samples(resources_csv, window)
    lowest = min((mb for _, mb in samples), default=math.inf)
    problems = []
    gaps = [length for start, length in sampling_gaps(resources_csv, window, gap_limit_s)
            if not any(begin - 2 <= start + length and start <= end + 2 for begin, end in expected or [])]
    if gaps:
        problems.append(f"{len(gaps)} hueco(s) de muestreo de más de {gap_limit_s:g} s (máx. {max(gaps):.1f} s)")
    if lowest < host_min_mb:
        problems.append(f"host con {lowest:.0f} MB disponibles (< {host_min_mb:g} MB)")
    return problems


def is_conforming(metrics: StepMetrics) -> bool:
    return (
        metrics.requests > 0
        and metrics.p95_ms is not None
        and metrics.p95_ms <= P95_LIMIT_MS
        and metrics.error_rate <= ERROR_LIMIT
    )


def count_upstreams(log_lines: list[str]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for line in log_lines:
        match = UPSTREAM_PATTERN.search(line)
        if match and match.group(1) != "-":
            # Con reintento, nginx anota «ip1, ip2»; cuenta la réplica que respondió (la última).
            address = match.group(1).split(",")[-1].strip()
            counts[address] = counts.get(address, 0) + 1
    return counts




def _pct(value: float | None) -> str:
    return "—" if value is None else f"{value:.0f} %"


def _ms(value: float | None) -> str:
    return "—" if value is None else f"{value:,.0f}".replace(",", " ")


def next_step(users: list[int], replicas: list[int], broken: set[int],
              done: set[tuple[int, int]]) -> tuple[int, int] | None:
    """Orden alternado: para cada carga, todas las configuraciones (1 réplica y luego 2) antes de subir.

    Una configuración que ya llegó a su punto de quiebre no sigue subiendo; las demás sí.
    """
    for user_count in users:
        for replica_count in replicas:
            if replica_count not in broken and (replica_count, user_count) not in done:
                return replica_count, user_count
    return None


def write_comparison(results: list[dict], path: Path, settings: dict) -> None:
    by_replicas: dict[int, list[dict]] = {}
    for result in results:
        by_replicas.setdefault(result["replicas"], []).append(result)
    lines = [
        "# Paso 2: escalones de carga con 1 y con 2 réplicas",
        "",
        f"- Generado: {time.strftime('%Y-%m-%d %H:%M:%S')} (hora local del host).",
        f"- Spawn rate: {settings['spawn_rate']} usuarios/s; carga estable: {settings['steady']:.0f} s por escalón,"
        " medida desde que todos los usuarios terminaron su «[preparación]».",
        "- Orden alternado: para cada carga, primero 1 réplica y luego 2. La tabla se ordena por configuración.",
        "- Las métricas excluyen «[preparación]», «[pedido completo]» y el 429 de negocio (se informan aparte).",
        "- CPU: las medias son de la ventana estable; los máximos y la memoria, de todo el escalón. La CPU de los"
        " contenedores y de Locust va en % de un núcleo (como `docker stats`); la del host, en % del total.",
        f"- Criterio de conformidad: p95 ≤ {P95_LIMIT_MS / 1000:g} s y errores ≤ {ERROR_LIMIT:.0%}. El primer escalón"
        " que no cumple es el punto de quiebre de esa configuración y no se sube más.",
        f"- Validez: un escalón es **inválido** si su ventana estable tiene huecos de muestreo de más de"
        f" {GAP_LIMIT_S:g} s o el host baja de {HOST_MIN_VALID_MB} MB disponibles. Se informa, pero no cuenta para la"
        " carga máxima conforme.",
    ]
    baseline = settings.get("baseline")
    if baseline:
        lines.append(
            f"- Línea base del host en reposo ({baseline['seconds']:.0f} s, pila detenida, {baseline['started']}):"
            f" CPU media {baseline['host_cpu_mean_pct']:.0f} % (máx. {baseline['host_cpu_max_pct']:.0f} %), memoria"
            f" disponible media {baseline['host_available_mean_mb']:.0f} MB (mín."
            f" {baseline['host_available_min_mb']:.0f} MB)."
        )
    lines += [
        "",
        "| Réplicas | Usuarios | Válido | req/s | p95 (ms) | Errores | Cumple | CPU api-1 | CPU api-2 | CPU PostgreSQL |"
        " CPU Locust | CPU host | Host mín. disp. (MB) |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    results = sorted(results, key=lambda r: (r["replicas"], r["users"]))
    for result in results:
        m = result["metrics"]
        means = result["resources"].get("cpu_mean_pct", {})
        validity = "Sí" if result.get("valid", True) else "**No**: " + "; ".join(result.get("invalid_reasons", []))
        if m is None:
            lines.append(f"| {result['replicas']} | {result['users']} | {validity} | — | — | — | Sin datos:"
                         f" {result['note']} | — | — | — | — | — | — |")
            continue
        lines.append(
            f"| {result['replicas']} | {result['users']} | {validity} | {m['throughput_rps']:.1f} |"
            f" {_ms(m['p95_ms'])} | {m['error_rate']:.2%} | {'Sí' if result['conforming'] else '**No**'} |"
            f" {_pct(means.get(f'{PROJECT}-api-1'))} | {_pct(means.get(f'{PROJECT}-api-2'))} |"
            f" {_pct(means.get(f'{PROJECT}-db-1'))} | {_pct(means.get(LOCUST_CPU))} | {_pct(means.get(HOST_CPU))} |"
            f" {result['resources']['host_min_available_mb']} |"
        )
    lines += [
        "",
        "| Réplicas | Usuarios | Peticiones | p50 (ms) | p99 (ms) | Fallos | Pedido completo p95 (ms) |"
        " Swap VM máx. (MB) | Conexiones PostgreSQL máx. | Reparto por réplica |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for result in results:
        m = result["metrics"]
        if m is None:
            continue
        upstreams = ", ".join(f"{k}: {v}" for k, v in sorted(result["upstreams"].items())) or "—"
        connections = result["resources"].get("pg_connection_peaks", {}).get("total", "—")
        lines.append(
            f"| {result['replicas']} | {result['users']} | {m['requests']} | {_ms(m['p50_ms'])} |"
            f" {_ms(m['p99_ms'])} | {m['failures']} | {_ms(m['full_request_p95_ms'])} |"
            f" {result['resources']['vm_max_swap_used_mb']} | {connections} | {upstreams} |"
        )
    lines += ["", "## Carga máxima conforme (solo escalones válidos)", ""]
    for replicas, items in sorted(by_replicas.items()):
        conforming = [r["users"] for r in items if r["conforming"] and r.get("valid", True)]
        breaking = next((r["users"] for r in items if not r["conforming"]), None)
        lines.append(
            f"- **{replicas} réplica(s):** máxima conforme = {max(conforming) if conforming else 'ninguna'} usuarios;"
            f" punto de quiebre = {breaking if breaking else 'no se alcanzó en los escalones probados'}."
        )
    lines += ["", "## Detalle por escalón", ""]
    for result in results:
        m = result["metrics"]
        lines.append(f"### {result['replicas']} réplica(s), {result['users']} usuarios")
        lines.append("")
        lines.append(f"- Carpeta: `{result['folder']}`. {result['note']}".rstrip())
        if m:
            lines.append(f"- Ventana estable: {result['window_seconds']:.0f} s"
                         + (" (la preparación no terminó a tiempo: `ready_timeout`)." if result["ready_timeout"]
                            else "."))
            lines.append(f"- Fallos por tipo: {m['failure_kinds'] or 'ninguno'}; 429 de negocio: {m['business_429']}.")
            lines.append(f"- Preparación: {m['preparation_requests']} peticiones, {m['preparation_failures']} fallidas"
                         " (excluidas de las métricas).")
            lines.append(f"- Pedido completo: {m['full_request_count']}, fallidos {m['full_request_failures']}.")
        res = result["resources"]
        lines.append(f"- Host: disponible mín. {res['host_min_available_mb']} MB. VM: disponible mín."
                     f" {res['vm_min_available_mb']} MB, swap máx. {res['vm_max_swap_used_mb']} MB.")
        means = res.get("cpu_mean_pct", {})
        if HOST_CPU in means:
            lines.append(f"- CPU del host (% del total de 4 hilos): media {means[HOST_CPU]:.0f} %.")
        for name, peak in sorted(res["container_peaks"].items()):
            mean = f"media {means[name]:.0f} %, " if name in means else ""
            lines.append(f"  - `{name}`: CPU {mean}máx. {peak['cpu_pct']:.0f} %, memoria máx. {peak['mem_mb']:.0f} MB")
        if res.get("pg_connection_peaks"):
            peaks = ", ".join(f"{k}: {v}" for k, v in sorted(res["pg_connection_peaks"].items()))
            lines.append(f"- Conexiones a PostgreSQL, máximo por cliente: {peaks} (max_connections = 100).")
        lines.append("")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


# ---------------------------------------------------------------------------------------------------------------------
# Ejecución (Docker, Locust y muestreo de recursos)
# ---------------------------------------------------------------------------------------------------------------------


def docker(*args: str, check: bool = True, timeout: float = 300) -> str:
    completed = subprocess.run(["docker", *args], cwd=BACKEND, capture_output=True, text=True, encoding="utf-8",
                               errors="replace", timeout=timeout)
    if check and completed.returncode != 0:
        raise RuntimeError(f"docker {' '.join(args)} falló: {completed.stderr.strip()[-400:]}")
    return completed.stdout


def compose(*args: str, check: bool = True, timeout: float = 600) -> str:
    return docker("compose", "-f", COMPOSE_FILE, *args, check=check, timeout=timeout)


def reset_stack(replicas: int, log) -> float:
    """Base vacía y `replicas` réplicas sanas. Devuelve los segundos que tardó."""
    started = time.monotonic()
    compose("down", "-v", "--remove-orphans")
    compose("up", "-d", "--scale", f"api={replicas}")
    deadline = time.monotonic() + 180
    while time.monotonic() < deadline:
        ids = compose("ps", "-q", "api").split()
        states = [docker("inspect", "-f", "{{.State.Health.Status}}", cid).strip() for cid in ids]
        if len(ids) == replicas and all(s == "healthy" for s in states):
            log(f"pila lista con {replicas} réplica(s) en {time.monotonic() - started:.0f} s")
            return time.monotonic() - started
        time.sleep(2)
    raise RuntimeError(f"las {replicas} réplicas no llegaron a healthy en 180 s")


def _mb(text: str) -> float:
    match = re.match(r"([\d.]+)\s*([KMG]i?B|B)", text.strip())
    if not match:
        return 0.0
    value, unit = float(match.group(1)), match.group(2)
    return value * {"B": 1 / 2**20, "KiB": 1 / 1024, "KB": 1 / 1024, "MiB": 1, "MB": 1, "GiB": 1024,
                    "GB": 1024}.get(unit, 1)


TOP_PROCESSES = 5
# Una pasada por los ~300 procesos de Windows cuesta unos 0.7 s de CPU: cada 10 s es ~7 % de un núcleo.
PROCESS_SAMPLE_S = 10.0
IDLE_PROCESS_PIDS = {0}  # "System Idle Process" en Windows: su CPU es la CPU libre.


def top_processes(usages: list[tuple[str, int, float, float]], count: int = TOP_PROCESSES
                  ) -> list[tuple[str, int, float, float]]:
    """Los `count` procesos con más CPU (nombre, PID, % de un núcleo, MB), sin el proceso inactivo del sistema."""
    busy = [item for item in usages if item[1] not in IDLE_PROCESS_PIDS]
    return sorted(busy, key=lambda item: (-item[2], item[1]))[:count]


def cpu_between(previous: dict[int, float], current: dict[int, float], seconds: float) -> dict[int, float]:
    """CPU de cada proceso entre dos lecturas de su tiempo de CPU acumulado, en % de un núcleo. Un proceso nuevo, o
    uno cuyo PID se reutilizó (tiempo menor que antes), no tiene dato todavía."""
    if seconds <= 0:
        return {}
    return {pid: (spent - previous[pid]) / seconds * 100.0 for pid, spent in current.items()
            if pid in previous and spent >= previous[pid]}


class HostProcessSampler(threading.Thread):
    """Cada 10 s, los 5 procesos del host con más CPU, en su propio hilo para que una espera de `docker stats` no lo
    retrase. Sirve para saber qué satura el equipo si la CPU del host llega al 100 %."""

    def __init__(self, path: Path, interval: float = PROCESS_SAMPLE_S) -> None:
        super().__init__(daemon=True)
        self.path = path
        self.interval = interval
        self.stop_event = threading.Event()

    def run(self) -> None:
        import psutil

        with self.path.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.writer(handle)
            writer.writerow(["timestamp", "rank", "process", "pid", "cpu_pct", "mem_mb"])
            before, names, memory = self._read(psutil)
            measured_at = time.monotonic()
            while not self.stop_event.wait(self.interval):
                now_wall = f"{time.time():.1f}"
                after, names, memory = self._read(psutil)
                now = time.monotonic()
                cpu = cpu_between(before, after, now - measured_at)
                usages = [(names.get(pid, "?"), pid, value, memory.get(pid, 0.0)) for pid, value in cpu.items()]
                for rank, (name, pid, value, mem) in enumerate(top_processes(usages), start=1):
                    writer.writerow([now_wall, rank, name, pid, f"{value:.1f}", f"{mem:.0f}"])
                handle.flush()
                before, measured_at = after, now

    @staticmethod
    def _read(psutil) -> tuple[dict[int, float], dict[int, str], dict[int, float]]:
        """Tiempo de CPU acumulado (s), nombre y memoria (MB) de cada proceso, en una sola pasada."""
        times: dict[int, float] = {}
        names: dict[int, str] = {}
        memory: dict[int, float] = {}
        for process in psutil.process_iter(["name", "cpu_times", "memory_info"]):
            info = process.info
            if info.get("cpu_times") is None:
                continue  # sin permiso para leerlo
            times[process.pid] = info["cpu_times"].user + info["cpu_times"].system
            names[process.pid] = info.get("name") or "?"
            memory[process.pid] = info["memory_info"].rss / 2**20 if info.get("memory_info") else 0.0
        return times, names, memory


class ResourceSampler(threading.Thread):
    """Cada 2 s: memoria y CPU del host, memoria y swap de la VM de Docker, `docker stats`, CPU y memoria del proceso de
    Locust (con sus hijos) y conexiones de PostgreSQL por cliente y estado. Aparte, en `host-processes.csv`, los 5
    procesos del host con más CPU cada 10 s (`HostProcessSampler`)."""

    def __init__(self, path: Path, host_min_mb: float, on_abort, locust_pid=lambda: None) -> None:
        super().__init__(daemon=True)
        self.path = path
        self.connections_path = path.with_name("connections.csv")
        self.host_min_mb = host_min_mb
        self.on_abort = on_abort
        self.locust_pid = locust_pid
        self.stop_event = threading.Event()
        self.abort_reason: str | None = None
        self.low_memory_streak = 0
        self.host_min = math.inf
        self.vm_min = math.inf
        self.swap_max = 0.0
        self.peaks: dict[str, dict[str, float]] = {}
        self.cpu_samples: dict[str, list[float]] = {}
        self.connection_peaks: dict[str, int] = {}
        self._locust_processes: dict[int, object] = {}
        self.process_sampler = HostProcessSampler(path.with_name("host-processes.csv"))

    def run(self) -> None:
        import psutil

        psutil.cpu_percent(None)
        self.process_sampler.start()
        try:
            self._sample(psutil)
        finally:
            self.process_sampler.stop_event.set()
            self.process_sampler.join(timeout=15)

    def _sample(self, psutil) -> None:
        with self.path.open("w", newline="", encoding="utf-8") as handle, \
                self.connections_path.open("w", newline="", encoding="utf-8") as connections_handle:
            writer = csv.writer(handle)
            writer.writerow(["timestamp", "host_available_mb", "host_cpu_pct", "vm_available_mb", "vm_swap_used_mb",
                             "container", "cpu_pct", "mem_mb"])
            connections_writer = csv.writer(connections_handle)
            connections_writer.writerow(["timestamp", "client", "state", "count"])
            while not self.stop_event.is_set():
                started = time.monotonic()
                now = f"{time.time():.1f}"
                host = psutil.virtual_memory().available / 2**20
                host_cpu = psutil.cpu_percent(None)
                vm_available, swap_used = self._vm_memory()
                self.host_min = min(self.host_min, host)
                self._add_cpu(HOST_CPU, host_cpu)
                if vm_available is not None:
                    self.vm_min = min(self.vm_min, vm_available)
                    self.swap_max = max(self.swap_max, swap_used)
                writer.writerow([now, f"{host:.0f}", f"{host_cpu:.1f}", _fmt(vm_available), _fmt(swap_used), "", "",
                                 ""])
                samples = self._docker_stats()
                locust = self._locust_usage(psutil)
                if locust is not None:
                    samples.append((LOCUST_CPU, *locust))
                for container, cpu, mem in samples:
                    writer.writerow([now, "", "", "", "", container, f"{cpu:.1f}", f"{mem:.0f}"])
                    peak = self.peaks.setdefault(container, {"cpu_pct": 0.0, "mem_mb": 0.0})
                    peak["cpu_pct"], peak["mem_mb"] = max(peak["cpu_pct"], cpu), max(peak["mem_mb"], mem)
                    self._add_cpu(container, cpu)
                connections = self._pg_connections()
                totals: dict[str, int] = {}
                for client, state, count in connections:
                    connections_writer.writerow([now, client, state, count])
                    totals[client] = totals.get(client, 0) + count
                    totals["total"] = totals.get("total", 0) + count
                for client, count in totals.items():
                    self.connection_peaks[client] = max(self.connection_peaks.get(client, 0), count)
                handle.flush()
                connections_handle.flush()
                self.low_memory_streak = self.low_memory_streak + 1 if host < self.host_min_mb else 0
                if self.abort_reason is None:
                    if self.low_memory_streak >= STOP_LOW_MEMORY_SAMPLES:
                        self.abort_reason = (f"memoria disponible del host {host:.0f} MB < {self.host_min_mb:.0f} MB"
                                             f" en {self.low_memory_streak} muestras seguidas")
                    elif swap_used and swap_used > 0:
                        self.abort_reason = f"la VM de Docker usa {swap_used:.0f} MB de swap"
                    if self.abort_reason:
                        self.on_abort(self.abort_reason)
                self.stop_event.wait(max(0.0, 2.0 - (time.monotonic() - started)))

    def _add_cpu(self, name: str, value: float) -> None:
        self.cpu_samples.setdefault(name, []).append(value)

    def _locust_usage(self, psutil) -> tuple[float, float] | None:
        """CPU (en % de un núcleo, como `docker stats`) y memoria del proceso de Locust y sus hijos."""
        pid = self.locust_pid()
        if pid is None:
            return None
        try:
            root = psutil.Process(pid)
            current = [root, *root.children(recursive=True)]
        except psutil.Error:
            return None
        cpu = mem = 0.0
        for process in current:
            cached = self._locust_processes.setdefault(process.pid, process)
            try:
                cpu += cached.cpu_percent(None)
                mem += cached.memory_info().rss / 2**20
            except psutil.Error:
                continue
        return cpu, mem

    @staticmethod
    def _vm_memory() -> tuple[float | None, float]:
        try:
            text = docker("exec", DB_CONTAINER, "cat", "/proc/meminfo", timeout=10)
        except (RuntimeError, subprocess.TimeoutExpired):
            return None, 0.0
        values = {k: int(v.split()[0]) / 1024 for k, v in (line.split(":", 1) for line in text.splitlines())}
        return values.get("MemAvailable"), values.get("SwapTotal", 0) - values.get("SwapFree", 0)

    @staticmethod
    def _docker_stats() -> list[tuple[str, float, float]]:
        try:
            output = docker("stats", "--no-stream", "--format", "{{json .}}", timeout=15)
        except (RuntimeError, subprocess.TimeoutExpired):
            return []
        stats = []
        for line in output.splitlines():
            item = json.loads(line)
            if not item.get("Name", "").startswith(PROJECT):
                continue
            stats.append((item["Name"], float(item["CPUPerc"].rstrip("%") or 0),
                          _mb(item["MemUsage"].split("/")[0])))
        return stats

    @staticmethod
    def _pg_connections() -> list[tuple[str, str, int]]:
        """Conexiones a la base de la aplicación, por IP de cliente (cada réplica) y estado."""
        query = ("select coalesce(host(client_addr), 'local'), coalesce(state, '-'), count(*) from pg_stat_activity"
                 " where datname = current_database() and pid <> pg_backend_pid() group by 1, 2")
        try:
            output = docker("exec", DB_CONTAINER, "psql", "-U", DB_USER, "-d", DB_NAME, "-AtF", ",", "-c", query,
                            timeout=10)
        except (RuntimeError, subprocess.TimeoutExpired):
            return []
        rows = []
        for line in output.splitlines():
            client, state, count = line.split(",")
            rows.append((client, state, int(count)))
        return rows

    def summary(self) -> dict:
        return {
            "host_min_available_mb": None if self.host_min == math.inf else round(self.host_min),
            "vm_min_available_mb": None if self.vm_min == math.inf else round(self.vm_min),
            "vm_max_swap_used_mb": round(self.swap_max),
            "container_peaks": self.peaks,
            "cpu_mean_pct": {name: round(sum(v) / len(v), 1) for name, v in self.cpu_samples.items() if v},
            "pg_connection_peaks": self.connection_peaks,
        }


def _fmt(value: float | None) -> str:
    return "" if value is None else f"{value:.0f}"


def measure_baseline(seconds: float, path: Path, log) -> dict:
    """Línea base del equipo en reposo: detiene la pila y mide CPU y memoria disponible del host cada 2 s."""
    import psutil

    compose("down", "-v", "--remove-orphans")
    log(f"línea base del host en reposo: {seconds:.0f} s con la pila detenida")
    started = time.strftime("%Y-%m-%dT%H:%M:%S")
    cpu: list[float] = []
    available: list[float] = []
    psutil.cpu_percent(None)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["timestamp", "host_cpu_pct", "host_available_mb"])
        deadline = time.monotonic() + seconds
        while time.monotonic() < deadline:
            time.sleep(2)
            cpu.append(psutil.cpu_percent(None))
            available.append(psutil.virtual_memory().available / 2**20)
            writer.writerow([f"{time.time():.1f}", f"{cpu[-1]:.1f}", f"{available[-1]:.0f}"])
    summary = {
        "started": started,
        "seconds": seconds,
        "host_cpu_mean_pct": round(sum(cpu) / len(cpu), 1),
        "host_cpu_max_pct": round(max(cpu), 1),
        "host_available_mean_mb": round(sum(available) / len(available)),
        "host_available_min_mb": round(min(available)),
    }
    log(f"línea base: CPU media {summary['host_cpu_mean_pct']} %, memoria disponible media"
        f" {summary['host_available_mean_mb']} MB (mín. {summary['host_available_min_mb']} MB)")
    return summary


def run_step(replicas: int, users: int, args, folder: Path, log) -> tuple[dict, str | None]:
    folder.mkdir(parents=True, exist_ok=True)
    reset_seconds = reset_stack(replicas, log)
    request_log = folder / "requests.csv"
    locust_process: dict[str, subprocess.Popen] = {}

    def abort(reason: str) -> None:
        log(f"DETENIDO: {reason}")
        process = locust_process.get("p")
        if process and process.poll() is None:
            process.terminate()

    sampler = ResourceSampler(folder / "resources.csv", args.host_min_mb, abort,
                              locust_pid=lambda: locust_process["p"].pid if "p" in locust_process else None)
    sampler.start()
    ramp = users / args.spawn_rate
    env = {**os.environ, "LOCUST_REQUEST_LOG": str(request_log), "LOCUST_STEADY_SECONDS": str(args.steady),
           "LOCUST_READY_TIMEOUT": str(args.ready_timeout), "PYTHONIOENCODING": "utf-8",
           # Sin esto, Locust escribe sus CSV en cp1252 y falla con la «→» de «[pedido completo] creado→final».
           "PYTHONUTF8": "1"}
    command = [
        str(Path(sys.executable).with_name("locust")),  # el Locust del mismo entorno virtual que corre este script
        "-f", "performance/locust/locustfile.py,performance/locust/request_recorder.py",
        "--headless", "-u", str(users), "-r", str(args.spawn_rate), "-H", args.host,
        "--run-time", f"{int(ramp + args.ready_timeout + args.steady + 60)}s",
        "--csv", str(folder / "locust"), "--only-summary", "--loglevel", "WARNING",
    ]
    started = time.strftime("%Y-%m-%dT%H:%M:%S")
    log(f"{replicas} réplica(s), {users} usuarios: Locust arranca ({started})")
    with (folder / "locust-output.txt").open("w", encoding="utf-8") as output:
        locust_process["p"] = subprocess.Popen(command, cwd=BACKEND, env=env, stdout=output,
                                               stderr=subprocess.STDOUT)
        locust_process["p"].wait()
    sampler.stop_event.set()
    sampler.join(timeout=30)
    upstream_lines = compose("logs", "--no-log-prefix", "lb", check=False).splitlines()
    upstreams = count_upstreams(upstream_lines)
    (folder / "upstreams.json").write_text(json.dumps(upstreams, indent=2), encoding="utf-8")

    rows = read_request_log(request_log) if request_log.exists() else []
    window = find_steady_window(rows) if rows else None
    metrics = compute_step_metrics(rows, window) if window else None
    resources = sampler.summary()
    if window and (folder / "resources.csv").exists():
        resources["cpu_mean_pct"] = window_cpu_means(folder / "resources.csv", window)
    note = ""
    if sampler.abort_reason:
        note = f"Detenido por recursos: {sampler.abort_reason}."
    elif window is None:
        note = "Sin ventana estable (Locust terminó antes de que la preparación acabara)."
    invalid_reasons = sampling_problems(folder / "resources.csv", window) if window else ["sin ventana estable"]
    if sampler.abort_reason:
        invalid_reasons.append("corrida detenida por recursos")
    result = {
        "replicas": replicas,
        "users": users,
        "folder": folder.name,
        "started": started,
        "reset_seconds": round(reset_seconds),
        "window_seconds": window.seconds if window else 0,
        "ready_timeout": bool(window and window.ready_timeout),
        "metrics": asdict(metrics) if metrics else None,
        "conforming": bool(metrics and not sampler.abort_reason and is_conforming(metrics)),
        "valid": not invalid_reasons,
        "invalid_reasons": invalid_reasons,
        "upstreams": upstreams,
        "resources": resources,
        "note": note,
    }
    (folder / "metrics.json").write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    if request_log.exists():
        with request_log.open("rb") as source, gzip.open(f"{request_log}.gz", "wb") as target:
            shutil.copyfileobj(source, target)
        request_log.unlink()
    return result, sampler.abort_reason


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--replicas", type=int, nargs="+", default=[1, 2])
    parser.add_argument("--users", type=int, nargs="+", default=[25, 50, 100, 200])
    parser.add_argument("--spawn-rate", type=float, default=2.0)
    parser.add_argument("--steady", type=float, default=180.0)
    parser.add_argument("--ready-timeout", type=float, default=120.0)
    parser.add_argument("--host", default="http://localhost:8080")
    parser.add_argument("--host-min-mb", type=float, default=float(HOST_MIN_VALID_MB))
    parser.add_argument("--baseline-seconds", type=float, default=60.0,
                        help="segundos de línea base del host en reposo, con la pila detenida (0 la omite)")
    parser.add_argument("--out-dir", type=Path, required=True)
    args = parser.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if not re.match(r"^http://(localhost|127\.0\.0\.1)(:\d+)?$", args.host):
        parser.error("solo se permite la pila local (http://localhost o http://127.0.0.1)")

    args.out_dir.mkdir(parents=True, exist_ok=True)
    progress = args.out_dir / "progress.log"

    def log(message: str) -> None:
        line = f"{time.strftime('%H:%M:%S')} {message}"
        print(line, flush=True)
        with progress.open("a", encoding="utf-8") as handle:
            handle.write(line + "\n")

    settings = {"spawn_rate": args.spawn_rate, "steady": args.steady}
    if args.baseline_seconds > 0:
        settings["baseline"] = measure_baseline(args.baseline_seconds, args.out_dir / "baseline.csv", log)
        (args.out_dir / "baseline.json").write_text(json.dumps(settings["baseline"], indent=2, ensure_ascii=False),
                                                    encoding="utf-8")
    results: list[dict] = []
    broken: set[int] = set()
    while (step := next_step(args.users, args.replicas, broken, {(r["replicas"], r["users"]) for r in results})):
        replicas, users = step
        result, abort_reason = run_step(replicas, users, args, args.out_dir / f"r{replicas}-u{users:03d}", log)
        results.append(result)
        (args.out_dir / "results.json").write_text(json.dumps(results, indent=2, ensure_ascii=False),
                                                   encoding="utf-8")
        write_comparison(results, args.out_dir / "resultados-paso2.md", settings)
        m = result["metrics"] or {}
        log(f"  → p95 {_ms(m.get('p95_ms'))} ms, errores {m.get('error_rate', 0):.2%},"
            f" {m.get('throughput_rps', 0):.1f} req/s, cumple: {result['conforming']},"
            f" válido: {result['valid']} {'; '.join(result['invalid_reasons'])}".rstrip())
        if abort_reason:
            log("Corrida detenida por recursos; no se siguen los escalones.")
            return EXIT_RESOURCE_ABORT
        if not result["conforming"]:
            log(f"Punto de quiebre de {replicas} réplica(s): {users} usuarios. No se sube más.")
            broken.add(replicas)
    log("Fin del paso 2.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
