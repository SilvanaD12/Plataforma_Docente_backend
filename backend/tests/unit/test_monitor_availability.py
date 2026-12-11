"""Unit tests for monitor_availability.py (QA-18: failure/recovery criteria, MTTR and MTBF)."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
import itertools
from pathlib import Path
import time
from unittest.mock import patch

import pytest

from performance.monitor_availability import (
    AvailabilityCriteria,
    LoadErrorBucket,
    ProbeSample,
    evaluate_availability,
    generate_availability_chart,
    load_jtl_error_buckets,
    load_locust_failures_csv,
    load_locust_history_csv,
    injection_spacing_min,
    read_injection_times,
    read_probe_csv,
    run_availability_monitoring,
    send_intervals,
    write_availability_summary,
    write_probe_csv,
)

T0 = datetime(2026, 12, 9, 10, 0, 0, tzinfo=timezone.utc)


def at(second: float) -> datetime:
    return T0 + timedelta(seconds=second)


def probes(statuses: list[int], latency_ms: float = 20.0) -> list[ProbeSample]:
    """One probe per second, starting at T0."""
    return [ProbeSample(at(i), status, latency_ms if status == 200 else 0.0) for i, status in enumerate(statuses)]


def healthy(seconds: int) -> list[int]:
    return [200] * seconds


# --- Opening an outage from /health -------------------------------------------------------------------------------


def test_a_single_failed_probe_does_not_open_an_outage() -> None:
    report = evaluate_availability(probes(healthy(10) + [0] + healthy(40)))
    assert report.incidents == ()
    assert report.total_downtime_s == 0.0


def test_two_consecutive_failed_probes_open_an_outage_at_the_first_one() -> None:
    report = evaluate_availability(probes(healthy(10) + [0, 0, 0] + healthy(40)))
    [incident] = report.incidents
    assert incident.start == at(10)
    assert incident.end == at(13)  # first clean probe, followed by 30 s clean
    assert incident.duration_s == 3.0
    assert incident.recovered is True
    assert incident.trigger == "health_check_failed"


def test_a_slow_health_probe_over_the_timeout_counts_as_failed() -> None:
    samples = probes(healthy(5)) + [ProbeSample(at(5), 200, 10_500.0), ProbeSample(at(6), 200, 10_500.0)]
    samples += [ProbeSample(at(7 + i), 200, 20.0) for i in range(40)]
    [incident] = evaluate_availability(samples).incidents
    assert incident.start == at(5) and incident.end == at(7)


def test_recovery_needs_a_fast_health_response() -> None:
    """A 200 slower than 1 s does not start the recovery window."""
    samples = probes(healthy(5) + [0, 0])
    samples += [ProbeSample(at(7 + i), 200, 1_500.0) for i in range(5)]
    samples += [ProbeSample(at(12 + i), 200, 20.0) for i in range(40)]
    [incident] = evaluate_availability(samples).incidents
    assert incident.end == at(12)


def test_an_interrupted_recovery_keeps_the_outage_open_until_30_clean_seconds() -> None:
    statuses = healthy(5) + [0, 0] + healthy(10) + [0, 0] + healthy(40)
    report = evaluate_availability(probes(statuses))
    [incident] = report.incidents
    assert incident.start == at(5)
    assert incident.end == at(19)  # the first clean probe after the second interruption


def test_an_outage_that_never_recovers_stays_open() -> None:
    report = evaluate_availability(probes(healthy(5) + [0] * 10))
    [incident] = report.incidents
    assert incident.recovered is False and incident.end is None
    assert report.closed_failures == 0 and report.mttr_s is None


# --- Opening an outage from the load error rate ------------------------------------------------------------------


def test_an_error_rate_outage_starts_when_the_streak_starts() -> None:
    samples = probes(healthy(120))
    buckets = [LoadErrorBucket(at(i), 100, 10 if 20 <= i < 55 else 0) for i in range(120)]
    [incident] = evaluate_availability(samples, load_buckets=buckets).incidents
    assert incident.trigger == "error_rate_exceeded"
    assert incident.start == at(20)
    assert incident.end == at(55)


def test_a_short_error_burst_does_not_open_an_outage() -> None:
    samples = probes(healthy(90))
    buckets = [LoadErrorBucket(at(i), 100, 10 if 20 <= i < 40 else 0) for i in range(90)]
    assert evaluate_availability(samples, load_buckets=buckets).incidents == ()


# --- MTTR (injected outages) and MTBF (spontaneous outages) -----------------------------------------------------


def three_injected_outages() -> tuple[list[ProbeSample], list[datetime]]:
    statuses = healthy(60) + [0] * 4 + healthy(60) + [0] * 6 + healthy(60) + [0] * 8 + healthy(60)
    injections = [at(60), at(124), at(190)]
    return probes(statuses), injections


def test_mttr_is_the_mean_of_the_injected_outages() -> None:
    samples, injections = three_injected_outages()
    report = evaluate_availability(samples, injection_times=injections)
    assert [i.duration_s for i in report.incidents] == [4.0, 6.0, 8.0]
    assert all(i.injected for i in report.incidents)
    assert report.mttr_s == 6.0


def test_without_spontaneous_outages_mtbf_is_reported_as_a_lower_bound() -> None:
    samples, injections = three_injected_outages()
    report = evaluate_availability(samples, injection_times=injections)
    assert report.spontaneous_failures == 0
    assert report.mtbf_s is None


def test_a_spontaneous_outage_counts_for_mtbf_but_not_for_mttr() -> None:
    statuses = healthy(60) + [0] * 4 + healthy(60) + [0] * 10 + healthy(60)
    report = evaluate_availability(probes(statuses), injection_times=[at(60)])
    injected, spontaneous = report.incidents
    assert injected.injected and not spontaneous.injected
    assert report.mttr_s == 4.0
    assert report.spontaneous_failures == 1
    assert report.mtbf_s == report.total_uptime_s


def test_without_injection_times_every_closed_outage_counts_for_mttr() -> None:
    samples, _ = three_injected_outages()
    report = evaluate_availability(samples)
    assert report.mttr_s == 6.0
    assert report.spontaneous_failures == 3


def test_read_injection_times(tmp_path: Path) -> None:
    path = tmp_path / "injections.csv"
    path.write_text("timestamp,container\n2026-12-09T10:01:00.000+00:00,api-1\n2026-12-09T10:02:04+00:00,api-1\n", encoding="utf-8")
    assert read_injection_times(path) == [at(60), at(124)]


# --- Summary, CSV files and chart --------------------------------------------------------------------------------


def test_summary_reports_mttr_and_the_spontaneous_mtbf_bound(tmp_path: Path) -> None:
    samples, injections = three_injected_outages()
    report = evaluate_availability(samples, injection_times=injections)
    out = tmp_path / "summary.md"
    write_availability_summary(report, out, url="http://lb/health")
    text = out.read_text(encoding="utf-8")
    assert "MTTR" in text and "6.00 s" in text
    assert "0 fallas espontáneas en" in text and "MTBF >" in text
    assert "inyectada" in text


def test_monitoring_writes_the_raw_csv_and_keeps_it_apart(tmp_path: Path) -> None:
    raw = tmp_path / "run3-health-raw.csv"
    answers = itertools.cycle([(200, 5.0), (0, 1.0), (200, 4.0)])
    with patch("performance.monitor_availability.probe_endpoint", side_effect=lambda *a, **k: next(answers)):
        samples = run_availability_monitoring("http://x/health", duration_s=0.03, interval_s=0.01, raw_csv_path=raw)
    lines = raw.read_text(encoding="utf-8").splitlines()
    assert lines[0] == "timestamp,status,latency_ms,state,responded_at"
    assert len(lines) == len(samples) + 1
    assert [s.status for s in samples][:2] == [200, 0]


def test_the_chart_threshold_follows_the_active_criteria(tmp_path: Path) -> None:
    pytest.importorskip("matplotlib")
    samples, injections = three_injected_outages()
    report = evaluate_availability(samples, injection_times=injections)
    criteria = AvailabilityCriteria(recovery_latency_ms=750.0)
    with patch("matplotlib.axes.Axes.axhline", autospec=True) as axhline:
        generate_availability_chart(report, tmp_path / "chart.png", criteria=criteria)
    assert axhline.call_args.args[1] == 750.0


# --- Load telemetry ------------------------------------------------------------------------------------------------


def test_locust_history_is_turned_into_per_interval_deltas(tmp_path: Path) -> None:
    path = tmp_path / "run3_stats_history.csv"
    path.write_text(
        "Timestamp,User Count,Type,Name,Total Request Count,Total Failure Count\n"
        "1765274400,10,,Aggregated,100,0\n"
        "1765274401,10,GET,/x,50,0\n"
        "1765274401,10,,Aggregated,150,5\n",
        encoding="utf-8",
    )
    buckets = load_locust_history_csv(path, tz=timezone.utc)
    assert [(b.requests, b.failures) for b in buckets] == [(100, 0), (50, 5)]


def test_locust_failures_are_split_into_server_errors_rate_limits_and_connection_errors(tmp_path: Path) -> None:
    path = tmp_path / "run3_failures.csv"
    path.write_text(
        "Method,Name,Error,Occurrences\n"
        "POST,/api/v1/generation-requests,HTTPError('429 Client Error: Too Many Requests'),7\n"
        "GET,/api/v1/courses,HTTPError('502 Server Error: Bad Gateway'),3\n"
        "GET,/api/v1/courses,\"ConnectionRefusedError(10061, 'refused')\",2\n",
        encoding="utf-8",
    )
    assert load_locust_failures_csv(path) == {"server_errors": 3, "rate_limited": 7, "connection_or_timeout": 2, "other": 0}


def test_jtl_does_not_count_429_as_failure(tmp_path: Path) -> None:
    path = tmp_path / "run.jtl"
    path.write_text(
        "timeStamp,elapsed,responseCode,success\n"
        "1765274400000,20,200,true\n"
        "1765274400100,20,429,false\n"
        "1765274400200,20,503,false\n",
        encoding="utf-8",
    )
    [bucket] = load_jtl_error_buckets(path, tz=timezone.utc)
    assert (bucket.requests, bucket.failures) == (3, 1)


@pytest.mark.parametrize("probes_needed", [1, 3])
def test_the_number_of_failed_probes_is_configurable(probes_needed: int) -> None:
    criteria = AvailabilityCriteria(down_consecutive_probes=probes_needed)
    report = evaluate_availability(probes(healthy(5) + [0, 0] + healthy(40)), criteria=criteria)
    assert len(report.incidents) == (1 if probes_needed <= 2 else 0)


def slow_probe(seconds: float):
    def probe(url: str, timeout: float) -> tuple[int, float]:
        time.sleep(seconds)
        return 200, seconds * 1000.0
    return probe


def test_a_slow_health_does_not_delay_the_next_probe(tmp_path: Path) -> None:
    # Each answer takes 6 intervals; with sequential probes the gap between sends would be 6 intervals.
    samples = run_availability_monitoring("http://x/health", duration_s=0.5, interval_s=0.05,
                                          timeout_s=1.0, raw_csv_path=tmp_path / "raw.csv", probe=slow_probe(0.3))
    assert len(samples) >= 9
    assert max(gap for _, gap in send_intervals(samples)) < 0.05 * 2
    assert all(s.responded_at is not None and s.responded_at - s.timestamp >= timedelta(seconds=0.29)
               for s in samples)


def test_every_scheduled_probe_is_answered_before_returning(tmp_path: Path) -> None:
    raw = tmp_path / "raw.csv"
    samples = run_availability_monitoring("http://x/health", duration_s=0.2, interval_s=0.05, timeout_s=1.0,
                                          raw_csv_path=raw, probe=slow_probe(0.15))
    assert len(read_probe_csv(raw)) == len(samples) >= 4


def test_probe_csv_keeps_send_and_answer_times_and_sorts_by_send_time(tmp_path: Path) -> None:
    first = ProbeSample(at(0), 200, 2500.0, "up", at(2.5))
    second = ProbeSample(at(1), 502, 30.0, "down", at(1.03))
    path = tmp_path / "health.csv"
    write_probe_csv([second, first], path)
    assert read_probe_csv(path) == [first, second]


def test_reads_probe_csvs_written_before_the_answer_time_column(tmp_path: Path) -> None:
    path = tmp_path / "old.csv"
    path.write_text("timestamp,status,latency_ms,state" + chr(10) + "2026-12-09T10:00:00.000+00:00,200,12.00,up" + chr(10),
                    encoding="utf-8")
    assert read_probe_csv(path) == [ProbeSample(at(0), 200, 12.0, "up", None)]


def test_send_intervals_report_the_gap_after_each_probe() -> None:
    samples = [ProbeSample(at(t), 200, 10.0) for t in (2.0, 0.0, 1.0, 4.5)]
    assert send_intervals(samples) == [(at(0), 1.0), (at(1), 1.0), (at(2), 2.5)]


def test_availability_is_labelled_with_the_injection_spacing(tmp_path: Path) -> None:
    samples, injections = three_injected_outages()
    report = evaluate_availability(samples, injection_times=injections)
    out = tmp_path / "summary.md"
    write_availability_summary(report, out, url="http://x/health", injection_spacing=injection_spacing_min(injections))
    text = out.read_text(encoding="utf-8")
    assert "Disponibilidad con fallas inyectadas cada" in text
    assert "no es la disponibilidad real del sistema" in text
    assert "Disponibilidad observada" not in text


def test_injection_spacing_is_the_median_gap_in_minutes() -> None:
    assert injection_spacing_min([at(0), at(240), at(480)]) == 4.0
    assert injection_spacing_min([at(0)]) is None
