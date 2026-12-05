"""Unit tests for the JMeter JTL summarizer script (QA-18)."""
from __future__ import annotations

import csv
from pathlib import Path
import sys

import pytest

# Ensure performance/jmeter is importable
JMETER_DIR = Path(__file__).resolve().parents[2] / "performance" / "jmeter"
if str(JMETER_DIR) not in sys.path:
    sys.path.insert(0, str(JMETER_DIR))

import summarize_jtl  # noqa: E402


def create_sample_jtl_file(path: Path) -> None:
    headers = [
        "timeStamp",
        "elapsed",
        "label",
        "responseCode",
        "responseMessage",
        "threadName",
        "dataType",
        "success",
        "failureMessage",
        "bytes",
        "sentBytes",
        "grpThreads",
        "allThreads",
        "URL",
        "Latency",
        "IdleTime",
        "Connect",
    ]

    rows = [
        # Tier 1 samples: 10 samples over 2000 ms (2.0s) -> RPS = 5.0
        # 8 successes (200), 1 expected 429, 1 error (500)
        # Latencies: 100, 200, 300, 400, 500, 600, 700, 800, 900, 1000
        ["1000", "100", "GET /health", "200", "OK", "Tier-1-50-Threads 1-1", "text", "true", "", "10", "10", "1", "1", "http://localhost", "100", "0", "1"],
        ["1200", "200", "GET /health", "200", "OK", "Tier-1-50-Threads 1-1", "text", "true", "", "10", "10", "1", "1", "http://localhost", "200", "0", "1"],
        ["1400", "300", "GET /health", "200", "OK", "Tier-1-50-Threads 1-1", "text", "true", "", "10", "10", "1", "1", "http://localhost", "300", "0", "1"],
        ["1600", "400", "GET /health", "200", "OK", "Tier-1-50-Threads 1-1", "text", "true", "", "10", "10", "1", "1", "http://localhost", "400", "0", "1"],
        ["1800", "500", "GET /health", "200", "OK", "Tier-1-50-Threads 1-1", "text", "true", "", "10", "10", "1", "1", "http://localhost", "500", "0", "1"],
        ["2000", "600", "GET /health", "200", "OK", "Tier-1-50-Threads 1-1", "text", "true", "", "10", "10", "1", "1", "http://localhost", "600", "0", "1"],
        ["2200", "700", "GET /health", "200", "OK", "Tier-1-50-Threads 1-1", "text", "true", "", "10", "10", "1", "1", "http://localhost", "700", "0", "1"],
        ["2400", "800", "GET /health", "200", "OK", "Tier-1-50-Threads 1-1", "text", "true", "", "10", "10", "1", "1", "http://localhost", "800", "0", "1"],
        ["2600", "900", "POST /req", "429", "Too Many Requests", "Tier-1-50-Threads 1-1", "text", "true", "", "10", "10", "1", "1", "http://localhost", "900", "0", "1"],
        ["3000", "1000", "POST /req", "500", "Internal Server Error", "Tier-1-50-Threads 1-1", "text", "false", "Boom", "10", "10", "1", "1", "http://localhost", "1000", "0", "1"],

        # Tier 2 sample: 1 connection reset error
        ["4000", "6000", "GET /courses", "Non HTTP response", "Connection reset", "Tier-2-100-Threads 2-1", "text", "false", "Reset", "0", "0", "1", "1", "http://localhost", "0", "0", "1"],
    ]

    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        writer.writerows(rows)


def test_summarize_jtl_computes_metrics_and_classifications(tmp_path: Path) -> None:
    jtl_file = tmp_path / "run1.jtl"
    out_dir = tmp_path / "evidence"
    create_sample_jtl_file(jtl_file)

    metrics = summarize_jtl.summarize_jtl(jtl_file, out_dir)

    assert len(metrics) == 5

    # Check Tier 1
    tier1 = metrics[0]
    assert tier1.tier == "Tier 1"
    assert tier1.threads == 50
    assert tier1.samples == 10
    # Duration: 3000 - 1000 = 2000 ms = 2.0s
    assert pytest.approx(tier1.duration_s, 0.01) == 2.0
    # RPS: 10 samples / 2.0s = 5.0 req/s
    assert pytest.approx(tier1.rps, 0.01) == 5.0
    # Mean latency: (100+200+300+400+500+600+700+800+900+1000) / 10 = 550.0 ms
    assert pytest.approx(tier1.mean_ms, 0.01) == 550.0
    # P50 (index 5): 600.0 ms
    assert tier1.p50_ms == 600.0
    # P95 (index 9): 1000.0 ms
    assert tier1.p95_ms == 1000.0
    # Errors: exactly 1 error (500)
    assert tier1.error_count == 1
    assert pytest.approx(tier1.error_pct, 0.01) == 10.0
    # Expected 429: exactly 1
    assert tier1.expected_429_count == 1
    assert pytest.approx(tier1.expected_429_pct, 0.01) == 10.0

    # Check Tier 2
    tier2 = metrics[1]
    assert tier2.tier == "Tier 2"
    assert tier2.threads == 100
    assert tier2.samples == 1
    assert tier2.error_count == 1
    assert tier2.p95_ms == 6000.0
    # Since p95_ms > 5000 and error_pct > 5%, breaking point is triggered
    assert "Punto de quiebre alcanzado" in tier2.sla_status

    # Check Tier 3 (empty tier)
    tier3 = metrics[2]
    assert tier3.tier == "Tier 3"
    assert tier3.samples == 0
    assert "No ejecutado" in tier3.sla_status

    # Check generated files
    csv_file = out_dir / "run1-tiers.csv"
    md_file = out_dir / "run1-tiers.md"
    assert csv_file.exists()
    assert md_file.exists()

    csv_content = csv_file.read_text(encoding="utf-8")
    assert "Tier 1,50,10" in csv_content

    md_content = md_file.read_text(encoding="utf-8")
    assert "| **Tier 1** | 50 | 10 |" in md_content

    endpoints_file = out_dir / "run1-endpoints.md"
    assert endpoints_file.exists()


def test_summarize_jtl_classifies_429_breakdown_and_endpoint_summary(tmp_path: Path) -> None:
    jtl_file = tmp_path / "run2.jtl"
    out_dir = tmp_path / "evidence"
    headers = [
        "timeStamp",
        "elapsed",
        "label",
        "responseCode",
        "responseMessage",
        "threadName",
        "dataType",
        "success",
        "failureMessage",
        "bytes",
        "sentBytes",
        "grpThreads",
        "allThreads",
        "URL",
        "Latency",
        "IdleTime",
        "Connect",
    ]
    rows = [
        ["1000", "50", "GET /health", "200", "OK", "Tier-1-50-Threads 1-1", "text", "true", "", "10", "10", "1", "1", "http://localhost", "50", "0", "1"],
        ["1200", "80", "POST /api/v1/generation-requests", "202", "Accepted", "Tier-1-50-Threads 1-2", "text", "true", "", "10", "10", "1", "1", "http://localhost", "80", "0", "1"],
        ["1400", "25", "POST /api/v1/generation-requests", "429", "RATE_LIMIT_EXCEEDED", "Tier-1-50-Threads 1-3", "text", "true", "", "10", "10", "1", "1", "http://localhost", "25", "0", "1"],
        ["1600", "30", "POST /api/v1/generation-requests", "429", "RATE_LIMIT_EXCEEDED", "Tier-1-50-Threads 1-4", "text", "true", "", "10", "10", "1", "1", "http://localhost", "30", "0", "1"],
        ["1800", "40", "POST /api/v1/generation-requests", "429", "TOO_MANY_ACTIVE_REQUESTS", "Tier-1-50-Threads 1-5", "text", "true", "", "10", "10", "1", "1", "http://localhost", "40", "0", "1"],
        ["2000", "35", "POST /api/v1/generation-requests", "429", "Too Many Requests", "Tier-1-50-Threads 1-6", "text", "true", "", "10", "10", "1", "1", "http://localhost", "35", "0", "1"],
        ["2200", "120", "GET /api/v1/courses", "503", "Service Unavailable", "Tier-1-50-Threads 1-7", "text", "false", "503", "10", "10", "1", "1", "http://localhost", "120", "0", "1"],
    ]
    with open(jtl_file, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        writer.writerows(rows)

    metrics = summarize_jtl.summarize_jtl(jtl_file, out_dir)
    tier1 = metrics[0]
    assert tier1.samples == 7
    assert tier1.error_count == 1
    assert tier1.expected_429_count == 4
    assert tier1.rate_limit_429_count == 2
    assert tier1.active_requests_429_count == 1
    assert tier1.unclassified_429_count == 1

    with open(out_dir / "run2-tiers.csv", "r", encoding="utf-8") as f:
        csv_rows = list(csv.DictReader(f))
    assert csv_rows[0]["expected_429_count"] == "4"
    assert csv_rows[0]["rate_limit_429_count"] == "2"
    assert csv_rows[0]["active_requests_429_count"] == "1"
    assert csv_rows[0]["unclassified_429_count"] == "1"

    tiers_md = (out_dir / "run2-tiers.md").read_text(encoding="utf-8")
    assert "429 RATE_LIMIT_EXCEEDED" in tiers_md
    assert "429 TOO_MANY_ACTIVE_REQUESTS" in tiers_md
    assert "| 2 | 1 | 1 |" in tiers_md

    endpoints_md = (out_dir / "run2-endpoints.md").read_text(encoding="utf-8")
    assert "| `POST /api/v1/generation-requests` | 5 | 0.00 % (0) | 80.00 % (4) | 2 | 1 | 1 |" in endpoints_md
    assert "| `GET /api/v1/courses` | 1 | 100.00 % (1) | 0.00 % (0) | 0 | 0 | 0 |" in endpoints_md
    assert "| `GET /health` | 1 | 0.00 % (0) | 0.00 % (0) | 0 | 0 | 0 |" in endpoints_md
    assert "| **Total Global** | **7** | **14.29 % (1)** | **57.14 % (4)** | **2** | **1** | **1** |" in endpoints_md


def test_summarize_jtl_cli_prefix_and_missing_response_message(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    jtl_file = tmp_path / "run2c.jtl"
    out_dir = tmp_path / "evidence"
    headers = ["timeStamp", "elapsed", "label", "responseCode", "threadName", "success"]
    rows = [
        ["1000", "45", "POST /api/v1/generation-requests", "429", "Tier-1-50-Threads 1-1", "true"],
        ["1500", "90", "GET /health", "200", "Tier-1-50-Threads 1-2", "true"],
    ]
    with open(jtl_file, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        writer.writerows(rows)

    monkeypatch.setattr(
        sys,
        "argv",
        ["summarize_jtl.py", "--jtl", str(jtl_file), "--out", str(out_dir), "--prefix", "run2c"],
    )
    summarize_jtl.main()

    assert (out_dir / "run2c-tiers.csv").exists()
    assert (out_dir / "run2c-tiers.md").exists()
    assert (out_dir / "run2c-endpoints.md").exists()

    with open(out_dir / "run2c-tiers.csv", "r", encoding="utf-8") as f:
        csv_rows = list(csv.DictReader(f))
    assert csv_rows[0]["expected_429_count"] == "1"
    assert csv_rows[0]["rate_limit_429_count"] == "0"
    assert csv_rows[0]["active_requests_429_count"] == "0"
    assert csv_rows[0]["unclassified_429_count"] == "1"
