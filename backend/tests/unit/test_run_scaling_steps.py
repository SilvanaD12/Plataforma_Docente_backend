"""Fase 2 de QA-18: análisis de los escalones de carga (sin Docker ni Locust)."""

from __future__ import annotations

import csv
import gzip
import time

import pytest

from performance.run_scaling_steps import (
    RequestRow,
    SteadyWindow,
    compute_step_metrics,
    count_upstreams,
    find_steady_window,
    is_conforming,
    next_step,
    percentile,
    read_request_log,
    sampling_gaps,
    sampling_problems,
    window_cpu_means,
    write_comparison,
)

T0 = 1_000.0


def row(t: float, name: str, ms: float = 100.0, ok: bool = True, status: str = "200", kind: str = "GET"):
    return RequestRow(T0 + t, kind, name, ms, ok, status, "" if ok else "error")


def mark(t: float, label: str) -> RequestRow:
    return RequestRow(T0 + t, "MARK", label, 0.0, True, "", "")


def test_percentile_uses_nearest_rank():
    values = [float(v) for v in range(1, 101)]
    assert percentile(values, 95) == 95.0
    assert percentile(values, 50) == 50.0
    assert percentile([], 95) is None


def test_steady_window_comes_from_marks():
    rows = [mark(10, "spawning_complete"), mark(12, "steady_start"), row(50, "GET /api/v1/courses"),
            mark(192, "steady_end")]
    assert find_steady_window(rows) == SteadyWindow(T0 + 12, T0 + 192, False)
    assert find_steady_window(rows).seconds == 180


def test_steady_window_notes_ready_timeout_and_missing_start():
    rows = [mark(10, "spawning_complete"), mark(130, "ready_timeout"), mark(130, "steady_start"), row(140, "GET /x")]
    window = find_steady_window(rows)
    assert window.ready_timeout and window.end == T0 + 140
    assert find_steady_window([mark(10, "spawning_complete")]) is None


def test_metrics_exclude_preparation_marks_full_request_and_business_429():
    rows = [
        row(1, "[preparación] POST /api/v1/accounts", ms=9_000),
        row(2, "[preparación] POST /api/v1/documents/[id]/process", ms=9_000, ok=False, status="500"),
        mark(5, "steady_start"),
        row(6, "[preparación] POST /api/v1/sessions", ms=9_000),  # usuario rezagado: sigue fuera
        row(10, "GET /api/v1/courses", ms=100),
        row(11, "GET /api/v1/courses", ms=300, ok=False, status="502"),
        row(12, "POST /api/v1/generation-requests [429 pedidos activos]", ms=5, status=""),
        row(13, "[pedido completo] creado→final", ms=4_000, kind="PEDIDO"),
        row(14, "GET /api/v1/documents/search", ms=200, ok=False, status=""),
        row(15, "GET /api/v1/documents/search", ms=200),
        mark(25, "steady_end"),
        row(30, "GET /api/v1/courses", ms=50_000),  # después de la ventana
    ]
    metrics = compute_step_metrics(rows, find_steady_window(rows))
    assert metrics.requests == 4
    assert metrics.failures == 2
    assert metrics.error_rate == 0.5
    assert metrics.throughput_rps == 4 / 20
    assert metrics.max_ms == 300
    assert metrics.business_429 == 1
    assert metrics.full_request_count == 1 and metrics.full_request_p95_ms == 4_000
    assert metrics.preparation_requests == 3 and metrics.preparation_failures == 1
    assert metrics.failure_kinds == {"5xx": 1, "conexion_o_timeout": 1}


def test_conformity_uses_p95_and_error_limits():
    window = SteadyWindow(T0, T0 + 100, False)
    fast = [row(i, "GET /x", ms=1_000) for i in range(1, 100)]
    assert is_conforming(compute_step_metrics(fast, window))
    slow = [row(i, "GET /x", ms=6_000) for i in range(1, 100)]
    assert not is_conforming(compute_step_metrics(slow, window))
    failing = [row(i, "GET /x", ok=i > 6, status="200" if i > 6 else "503") for i in range(1, 100)]
    assert not is_conforming(compute_step_metrics(failing, window))
    assert not is_conforming(compute_step_metrics([], window))


def test_count_upstreams_takes_the_replica_that_answered():
    lines = [
        '2026-12-09T19:30:00+00:00 172.30.0.1 "GET /health HTTP/1.1" 200 upstream=172.30.0.3:8000 upstream_status=200',
        '2026-12-09T19:30:01+00:00 172.30.0.1 "GET /health HTTP/1.1" 200 upstream=172.30.0.5:8000 upstream_status=200',
        '2026-12-09T19:30:02+00:00 172.30.0.1 "GET /x HTTP/1.1" 200 upstream=172.30.0.3:8000, 172.30.0.5:8000',
        '2026-12-09T19:30:03+00:00 172.30.0.1 "GET /x HTTP/1.1" 499 upstream=- upstream_status=-',
        "nginx: notice",
    ]
    assert count_upstreams(lines) == {"172.30.0.3:8000": 1, "172.30.0.5:8000": 2}


def test_read_request_log_accepts_gzip(tmp_path):
    path = tmp_path / "requests.csv.gz"
    with gzip.open(path, "wt", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["timestamp", "request_type", "name", "response_time_ms", "success", "status_code", "error"])
        writer.writerow(["1000.5", "GET", "GET /health", "12.5", "1", "200", ""])
    assert read_request_log(path) == [RequestRow(1000.5, "GET", "GET /health", 12.5, True, "200", "")]


def test_window_cpu_means_only_use_the_steady_window(tmp_path):
    path = tmp_path / "resources.csv"
    path.write_text(
        "timestamp,host_available_mb,host_cpu_pct,vm_available_mb,vm_swap_used_mb,container,cpu_pct,mem_mb\n"
        f"{T0 - 5},900,90.0,2800,0,,,\n"
        f"{T0 - 5},,,,,platform5e-scale-api-1,190.0,80\n"
        f"{T0 + 1},900,40.0,2800,0,,,\n"
        f"{T0 + 1},,,,,platform5e-scale-api-1,50.0,80\n"
        f"{T0 + 1},,,,,locust (host),10.0,60\n"
        f"{T0 + 3},880,60.0,2790,0,,,\n"
        f"{T0 + 3},,,,,platform5e-scale-api-1,70.0,81\n",
        encoding="utf-8",
    )
    means = window_cpu_means(path, SteadyWindow(T0, T0 + 10, False))
    assert means == {"host (% del total)": 50.0, "platform5e-scale-api-1": 60.0, "locust (host)": 10.0}


def test_next_step_alternates_configurations_and_stops_broken_ones():
    users, replicas = [25, 50, 100], [1, 2]
    assert next_step(users, replicas, set(), set()) == (1, 25)
    assert next_step(users, replicas, set(), {(1, 25)}) == (2, 25)
    assert next_step(users, replicas, set(), {(1, 25), (2, 25)}) == (1, 50)
    # 1 réplica quebró en 50: la de 2 réplicas sigue subiendo sola.
    done = {(1, 25), (2, 25), (1, 50)}
    assert next_step(users, replicas, {1}, done) == (2, 50)
    assert next_step(users, replicas, {1}, done | {(2, 50)}) == (2, 100)
    assert next_step(users, replicas, {1, 2}, done | {(2, 50)}) is None


def test_comparison_reports_breaking_point(tmp_path):
    def result(replicas, users, p95, conforming):
        return {
            "replicas": replicas, "users": users, "folder": f"r{replicas}-u{users:03d}", "note": "",
            "window_seconds": 180, "ready_timeout": False, "conforming": conforming, "upstreams": {},
            "metrics": {"requests": 100, "failures": 0, "throughput_rps": 5.0, "p50_ms": 10.0, "p95_ms": p95,
                        "p99_ms": p95, "error_rate": 0.0, "full_request_p95_ms": None, "failure_kinds": {},
                        "business_429": 0, "preparation_requests": 5, "preparation_failures": 0,
                        "full_request_count": 0, "full_request_failures": 0},
            "resources": {"host_min_available_mb": 400, "vm_min_available_mb": 1500, "vm_max_swap_used_mb": 0,
                          "container_peaks": {}},
        }

    path = tmp_path / "resultados.md"
    interleaved = [result(1, 25, 800.0, True), result(2, 25, 700.0, True), result(1, 50, 7_000.0, False),
                   result(2, 50, 900.0, True), result(2, 100, 950.0, True)]
    interleaved[3]["resources"].update({
        "cpu_mean_pct": {"host (% del total)": 61.4, "platform5e-scale-api-1": 93.2, "platform5e-scale-api-2": 91.0,
                         "platform5e-scale-db-1": 50.3, "locust (host)": 12.4},
        "pg_connection_peaks": {"172.30.0.3": 7, "total": 7},
    })
    interleaved[4].update({"valid": False, "invalid_reasons": ["1 hueco(s) de muestreo de más de 5 s (máx. 8.6 s)"]})
    baseline = {"started": "2026-12-09T16:30:00", "seconds": 60, "host_cpu_mean_pct": 12.3, "host_cpu_max_pct": 30.0,
                "host_available_mean_mb": 1500, "host_available_min_mb": 1450}
    write_comparison(interleaved, path, {"spawn_rate": 2, "steady": 180, "baseline": baseline})
    text = path.read_text(encoding="utf-8")
    assert "**1 réplica(s):** máxima conforme = 25 usuarios; punto de quiebre = 50" in text
    # El escalón de 100 usuarios cumple pero es inválido: no cuenta como carga máxima conforme.
    assert "**2 réplica(s):** máxima conforme = 50 usuarios; punto de quiebre = no se alcanzó" in text
    assert "| 1 | 50 | Sí | 5.0 | 7 000 | 0.00% | **No** |" in text
    assert "| 2 | 50 | Sí | 5.0 | 900 | 0.00% | Sí | 93 % | 91 % | 50 % | 12 % | 61 % | 400 |" in text
    assert "| 2 | 100 | **No**: 1 hueco(s) de muestreo de más de 5 s (máx. 8.6 s) |" in text
    assert "CPU media 12 % (máx. 30 %), memoria disponible media 1500 MB (mín. 1450 MB)" in text
    main_rows = [line for line in text.split("| Réplicas | Usuarios | Peticiones")[0].splitlines()
                 if line.startswith(("| 1 |", "| 2 |"))]
    assert [row.split("|")[1:3] for row in main_rows] == [
        [" 1 ", " 25 "], [" 1 ", " 50 "], [" 2 ", " 25 "], [" 2 ", " 50 "], [" 2 ", " 100 "]]
    assert "máximo por cliente: 172.30.0.3: 7, total: 7 (max_connections = 100)" in text


def test_sampling_problems_flag_gaps_and_low_host_memory(tmp_path):
    path = tmp_path / "resources.csv"
    header = "timestamp,host_available_mb,host_cpu_pct,vm_available_mb,vm_swap_used_mb,container,cpu_pct,mem_mb\n"
    regular = "".join(f"{T0 + t},900,40.0,2800,0,,,\n{T0 + t},,,,,platform5e-scale-api-1,50.0,80\n"
                      for t in range(0, 21, 2))
    path.write_text(header + regular, encoding="utf-8")
    window = SteadyWindow(T0, T0 + 20, False)
    assert sampling_problems(path, window) == []
    gap = "".join(f"{T0 + t},900,40.0,2800,0,,,\n" for t in (0, 2, 4, 12, 14, 16, 18, 20))
    path.write_text(header + gap, encoding="utf-8")
    assert sampling_problems(path, window) == ["1 hueco(s) de muestreo de más de 5 s (máx. 8.0 s)"]
    low = "".join(f"{T0 + t},{250 if t == 10 else 900},40.0,2800,0,,,\n" for t in range(0, 21, 2))
    path.write_text(header + low, encoding="utf-8")
    assert sampling_problems(path, window) == ["host con 250 MB disponibles (< 300 MB)"]


def test_gaps_during_an_expected_event_do_not_invalidate(tmp_path):
    path = tmp_path / "resources.csv"
    header = "timestamp,host_available_mb,host_cpu_pct,vm_available_mb,vm_swap_used_mb,container,cpu_pct,mem_mb\n"
    path.write_text(header + "".join(f"{T0 + t},900,40.0,2800,0,,,\n" for t in (0, 2, 4, 12, 14, 16, 18, 20)),
                    encoding="utf-8")
    window = SteadyWindow(T0, T0 + 20, False)
    assert sampling_gaps(path, window) == [(T0 + 4, 8.0)]
    # La caída inyectada va de T0 + 5 a T0 + 11: el hueco se espera y no invalida.
    assert sampling_problems(path, window, expected=[(T0 + 5, T0 + 11)]) == []
    # Una caída lejos del hueco no lo explica.
    assert sampling_problems(path, window, expected=[(T0 + 30, T0 + 35)]) == [
        "1 hueco(s) de muestreo de más de 5 s (máx. 8.0 s)"]


def test_top_processes_keeps_the_five_busiest_without_the_idle_process() -> None:
    from performance.run_scaling_steps import top_processes

    usages = [("System Idle Process", 0, 250.0, 0.0), ("vmmem", 4100, 180.0, 2900.0), ("python.exe", 812, 40.0, 60.0),
              ("MsMpEng.exe", 3300, 95.0, 300.0), ("chrome.exe", 77, 12.0, 400.0), ("Docker Desktop.exe", 90, 12.0,
                                                                                       200.0),
              ("explorer.exe", 15, 1.0, 90.0)]
    assert [item[1] for item in top_processes(usages)] == [4100, 3300, 812, 77, 90]


def test_cpu_between_uses_the_cpu_time_spent_in_the_interval() -> None:
    from performance.run_scaling_steps import cpu_between

    previous = {10: 5.0, 20: 1.0, 30: 9.0}
    current = {10: 15.0, 20: 1.5, 30: 0.2, 40: 3.0}  # 30 reutilizó el PID; 40 es nuevo
    assert cpu_between(previous, current, 10.0) == {10: 100.0, 20: 5.0}
    assert cpu_between(previous, current, 0.0) == {}


def test_host_process_sampler_writes_ranked_rows(tmp_path: Path) -> None:
    pytest.importorskip("psutil")
    import csv as csv_module

    from performance.run_scaling_steps import HostProcessSampler

    sampler = HostProcessSampler(tmp_path / "host-processes.csv", interval=0.5)
    sampler.start()
    time.sleep(4.0)
    sampler.stop_event.set()
    sampler.join(timeout=10)
    rows = list(csv_module.DictReader((tmp_path / "host-processes.csv").open(encoding="utf-8")))
    assert rows and {row["rank"] for row in rows} <= {"1", "2", "3", "4", "5"}
    assert all(row["pid"] != "0" for row in rows)
