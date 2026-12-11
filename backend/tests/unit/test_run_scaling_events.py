"""Fase 2 de QA-18, pasos 3 a 5: análisis de los eventos bajo carga (sin Docker ni Locust)."""

from __future__ import annotations

from datetime import datetime, timezone

import pytest

from performance.run_scaling_events import (
    invalid_label_offset,
    parse_docker_time,
    parse_nginx_line,
    phase_summary,
    segment_linestyles,
    served_by,
    time_buckets,
    upstream_buckets,
    validate_injection_offsets,
)
from performance.run_scaling_steps import RequestRow

T0 = 1_000.0


def row(t: float, name: str = "GET /api/v1/courses", ms: float = 100.0, ok: bool = True, status: str = "200",
        kind: str = "GET") -> RequestRow:
    return RequestRow(T0 + t, kind, name, ms, ok, status, "" if ok else "error")


def test_parse_nginx_line_reads_replica_status_and_retries():
    line = ('2026-12-09T20:05:39+00:00 172.30.0.1 "GET /api/v1/documents/search?topK=8 HTTP/1.1" 200 '
            "upstream=172.30.0.4:8000, 172.30.0.3:8000 upstream_status=502, 200 request_time=1.996 "
            "upstream_time=0.058, 1.938")
    entry = parse_nginx_line(line)
    assert entry.timestamp == datetime(2026, 12, 9, 20, 5, 39, tzinfo=timezone.utc).timestamp()
    assert entry.status == 200
    assert entry.answered_by == "172.30.0.3:8000"
    assert entry.retried and entry.upstream_statuses == ("502", "200")
    failed = parse_nginx_line('2026-12-09T20:06:09+00:00 172.30.0.1 "POST /api/v1/generation-plans HTTP/1.1" 502 '
                              "upstream=172.30.0.3:8000 upstream_status=502 request_time=0.056 upstream_time=0.056")
    assert failed.status == 502 and not failed.retried
    assert parse_nginx_line("2026/12/09 20:05:37 [error] 31#31: *124 recv() failed") is None


def test_time_buckets_use_only_load_requests():
    rows = [row(1, ms=100), row(2, ms=300), row(5, ms=900, ok=False, status="502"),
            row(3, "[preparación] POST /api/v1/accounts", ms=9_000),
            row(4, "[pedido completo] creado→final", ms=9_000, kind="PEDIDO"),
            row(12, ms=50), row(25, ms=50)]
    buckets = time_buckets(rows, T0, T0 + 20, 10)
    assert [b["requests"] for b in buckets] == [3, 1]
    assert buckets[0]["p95_ms"] == 900 and buckets[0]["failures"] == 1 and buckets[0]["status_502"] == 1
    assert buckets[0]["rps"] == 0.3 and buckets[1]["start_s"] == 10


def test_upstream_buckets_and_served_by_count_the_answering_replica():
    lines = [
        '2026-12-09T20:00:00+00:00 x "GET /a HTTP/1.1" 200 upstream=10.0.0.3:8000 upstream_status=200 request_time=0',
        '2026-12-09T20:00:01+00:00 x "GET /a HTTP/1.1" 200 upstream=10.0.0.4:8000 upstream_status=200 request_time=0',
        '2026-12-09T20:00:02+00:00 x "GET /a HTTP/1.1" 200 upstream=10.0.0.3:8000, 10.0.0.4:8000 '
        "upstream_status=502, 200 request_time=0",
        '2026-12-09T20:00:12+00:00 x "POST /b HTTP/1.1" 502 upstream=10.0.0.3:8000 upstream_status=502 request_time=0',
    ]
    entries = [parse_nginx_line(line) for line in lines]
    start = datetime(2026, 12, 9, 20, 0, 0, tzinfo=timezone.utc).timestamp()
    assert upstream_buckets(entries, start, start + 20, 10) == [{"10.0.0.3:8000": 1, "10.0.0.4:8000": 2},
                                                                {"10.0.0.3:8000": 1}]
    assert served_by(entries, start, start + 20) == {
        "10.0.0.3:8000": {"responses": 2, "ok": 1, "status_502": 1, "retried": 0},
        "10.0.0.4:8000": {"responses": 2, "ok": 2, "status_502": 0, "retried": 1},
    }


def test_phase_summary():
    rows = [row(1, ms=100), row(2, ms=200), row(3, ms=300, ok=False, status="502"), row(30, ms=5_000)]
    summary = phase_summary(rows, T0, T0 + 10)
    assert summary["requests"] == 3 and summary["rps"] == 0.3
    assert summary["p95_ms"] == 300 and summary["failures"] == 1 and summary["status_502"] == 1
    assert summary["error_rate"] == pytest.approx(1 / 3)


def test_parse_docker_time():
    assert parse_docker_time("2026-12-09T19:28:51.614147223Z") == pytest.approx(
        datetime(2026, 12, 9, 19, 28, 51, 614147, tzinfo=timezone.utc).timestamp())
    assert parse_docker_time("2026-12-09T19:28:51Z") == datetime(2026, 12, 9, 19, 28, 51,
                                                                 tzinfo=timezone.utc).timestamp()
    assert parse_docker_time("0001-01-01T00:00:00Z") is None
    assert parse_docker_time("") is None


def test_injection_offsets_need_three_spaced_kills_and_time_to_recover():
    validate_injection_offsets([180, 420, 660], 960)
    with pytest.raises(ValueError, match="al menos 3"):
        validate_injection_offsets([180, 420], 960)
    with pytest.raises(ValueError, match="separadas al menos 180"):
        validate_injection_offsets([180, 300, 660], 960)
    with pytest.raises(ValueError, match="60 s"):
        validate_injection_offsets([180, 420, 920], 960)


def test_gaps_text_separates_expected_gaps():
    from performance.run_scaling_events import gaps_text

    assert gaps_text([]) == "ninguno"
    text = gaps_text([{"start": "19:29:44", "seconds": 5.5, "during_injection": True},
                      {"start": "19:40:00", "seconds": 6.0, "during_injection": False}])
    assert "19:29:44 (5.5 s, durante una caída inyectada: esperado)" in text
    assert "19:40:00 (6.0 s, fuera de las caídas)" in text


def test_probe_gap_check_marks_outages_with_probe_gaps_invalid() -> None:
    from performance.run_scaling_events import mttr_of, probe_gap_check

    probes = [float(t) for t in range(0, 100)]
    probes.remove(52.0)  # hueco de 2 s dentro de la segunda caída
    probes.remove(53.0)  # ahora 3 s
    incidents = [
        {"start": 10.0, "end": 17.0, "duration_s": 7.0, "injected": True},
        {"start": 50.0, "end": 60.0, "duration_s": 10.0, "injected": True},
        {"start": 80.0, "end": None, "duration_s": 19.0, "injected": True},
    ]
    checked = probe_gap_check(probes, incidents, injections=[8.5, 49.0, 79.0])
    assert [c["valid_for_mttr"] for c in checked] == [True, False, True]
    assert checked[1]["max_probe_interval_s"] == 3.0
    assert mttr_of(checked) == 7.0
    assert mttr_of(checked, only_valid=False) == 8.5


def test_probe_gap_check_includes_the_lead_up_from_the_injection() -> None:
    from performance.run_scaling_events import probe_gap_check

    probes = [0.0, 1.0, 2.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0, 11.0, 12.0, 13.0]  # hueco de 3 s antes de la caída
    checked = probe_gap_check(probes, [{"start": 6.0, "end": 9.0, "duration_s": 3.0, "injected": True}],
                              injections=[1.5])
    assert checked[0]["max_probe_interval_s"] == 3.0 and not checked[0]["valid_for_mttr"]


def test_effective_death_is_the_first_failure_before_docker_sees_it() -> None:
    from performance.run_scaling_events import effective_death

    assert effective_death(100.0, 108.0, [90.0, 104.3, 105.0, 109.0]) == 104.3
    assert effective_death(100.0, 108.0, [90.0, 109.0]) == 108.0
    assert effective_death(100.0, None, [101.0]) == 101.0


def test_health_during_reports_non_200_latency_and_send_gaps() -> None:
    from performance.run_scaling_events import health_during

    probes = [(9.0, 200, 20.0), (10.0, 200, 30.0), (11.0, 502, 5.0), (12.5, 200, 2400.0), (20.0, 200, 10.0)]
    result = health_during(probes, 10.0, 13.0)
    assert result == {"probes": 3, "non_200": 1, "statuses": [502], "max_latency_ms": 2400.0,
                      "max_send_interval_s": 1.5, "all_200": False}
    assert health_during(probes, 9.0, 10.5)["all_200"] is True


def test_outage_availability_counts_load_requests_only() -> None:
    from performance.run_scaling_events import outage_availability
    from performance.run_scaling_steps import RequestRow

    rows = [RequestRow(10.0, "GET", "/api/v1/courses", 5.0, True, "200", ""),
            RequestRow(11.0, "GET", "/api/v1/courses", 5.0, False, "502", "502"),
            RequestRow(11.5, "POST", "[preparación] POST /api/v1/accounts", 5.0, True, "201", ""),
            RequestRow(12.0, "GET", "/api/v1/courses", 5.0, True, "200", ""),
            RequestRow(12.5, "GET", "/api/v1/courses", 5.0, True, "200", ""),
            RequestRow(30.0, "GET", "/api/v1/courses", 5.0, False, "502", "")]
    assert outage_availability(rows, 10.0, 13.0) == {"requests": 4, "correct": 3, "x": 0.75}


def test_the_before_phase_does_not_repeat_failures_at_the_instant_of_death() -> None:
    from performance.run_scaling_events import phase_summary
    from performance.run_scaling_steps import RequestRow

    rows = [RequestRow(10.0, "GET", "/api/v1/courses", 5.0, True, "200", ""),
            RequestRow(12.0, "POST", "/api/v1/generation-requests", 5.0, False, "502", "502")]
    assert phase_summary(rows, 10.0, 12.0, include_end=False)["failures"] == 0
    assert phase_summary(rows, 12.0, 20.0)["failures"] == 1


def test_segments_touching_an_invalid_step_are_dashed() -> None:
    assert segment_linestyles([False, True, False, False]) == ["--", "--", "--"]
    assert segment_linestyles([True, True, True]) == ["-", "-"]
    assert segment_linestyles([True]) == []


def test_the_invalid_label_goes_outside_the_other_series() -> None:
    assert invalid_label_offset(3277.0, 2451.0) > 0
    assert invalid_label_offset(62.3, 84.8) < 0
    assert invalid_label_offset(10.0, None) > 0
