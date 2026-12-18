"""GEN-P4: evaluation/p4_stats.py con dos informes pequeños de ejemplo. Solo lee JSON: sin red."""

from __future__ import annotations

import importlib.util
import json
import math
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / "evaluation" / "p4_stats.py"


@pytest.fixture(scope="module")
def stats():
    spec = importlib.util.spec_from_file_location("p4_stats", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)  # type: ignore[union-attr]
    return module


def run(sentences, cross, ai_sentences, ai_cross, *, ai_steps=6, fallback_steps=2, plan_source=None):
    return {
        "requestId": f"gen-req-{sentences}-{cross}",
        "generators": {"aiSteps": ai_steps, "fallbackSteps": fallback_steps},
        "planGenerator": {"source": plan_source} if plan_source else None,
        "sentences": {"sentences": sentences, "crossType": {"nearDuplicateSentences": cross}},
        "aiOnly": {"sentences": {"sentences": ai_sentences, "crossType": {"nearDuplicateSentences": ai_cross}}},
        "conceptReexplanation": {"reexplained": 1},
    }


def report(runs, similarity="lexical (provisional)"):
    return {"similarity": similarity, "sentenceThreshold": 0.6, "runs": runs}


BASELINE = report([run(50, 10, 40, 4), run(40, 6, 30, 3), run(60, 6, 50, 2), run(20, 4, 10, 1)])
PLAN = report([run(50, 1, 40, 0, plan_source="ai"), run(40, 2, 0, 0, ai_steps=0, fallback_steps=8, plan_source="ai"),
               run(30, 0, 20, 0, plan_source="ai")])


def test_rates_are_cross_type_sentences_over_sentences_and_empty_ai_runs_are_left_out(stats):
    assert stats.run_rates(BASELINE, "all") == ([0.2, 0.15, 0.1, 0.2], [])
    assert stats.run_rates(BASELINE, "aiOnly")[0] == [0.1, 0.1, 0.04, 0.1]
    rates, skipped = stats.run_rates(PLAN, "aiOnly")
    assert rates == [0.0, 0.0] and skipped == ["gen-req-40-2"]  # sin recursos del modelo: no hay tasa aiOnly


def test_the_comparison_gives_medians_u_both_p_values_and_the_effect_size(stats):
    result = stats.compare(BASELINE, PLAN)
    every = result["all"]
    assert every["medianBaseline"] == 0.175 and every["medianPlan"] == 0.02  # plan: 0.02, 0.05 y 0
    test = every["test"]
    # Cada tasa de la línea base supera a todas las del plan: U = n1·n2 = 12, biserial 1.
    assert (test["nBaseline"], test["nPlan"], test["U"], test["rankBiserial"]) == (4, 3, 12.0, 1.0)
    assert test["pOneSidedExact"] == round(1 / math.comb(7, 4), 4)  # el único reparto con U = 12
    assert test["pTwoSidedExact"] == round(2 / math.comb(7, 4), 4)  # U = 12 y su espejo U = 0
    assert 0 < test["pOneSided"] < test["pTwoSided"] <= 1
    assert result["aiOnly"]["skippedPlan"] == ["gen-req-40-2"] and result["aiOnly"]["test"]["nPlan"] == 2


def test_exact_permutation_handles_ties(stats):
    # 3 corridas con repetición entre 18; las 3 en la línea base: p = C(10,3)/C(18,3), como en aiOnly de v6.
    baseline, plan = [0.0] * 7 + [0.04, 0.05, 0.05], [0.0] * 8
    one, two = stats.exact_permutation(baseline, plan)
    assert one == pytest.approx(math.comb(10, 3) / math.comb(18, 3))
    assert two == pytest.approx((math.comb(10, 3) + math.comb(8, 3)) / math.comb(18, 3))
    assert stats.mann_whitney(baseline, plan)["U"] == 52.0


def test_without_scipy_the_normal_approximation_is_used_and_said(stats):
    test = stats.mann_whitney([0.2, 0.15, 0.1, 0.25], [0.01, 0.05, 0.0], use_scipy=False)
    assert test["method"].startswith("aproximación normal sin scipy")
    assert test["U"] == 12.0 and 0 < test["pOneSided"] < 0.05
    if stats.mannwhitneyu is not None:  # con scipy y sin empates, la exacta de scipy coincide con la permutación
        with_scipy = stats.mann_whitney([0.2, 0.15, 0.1, 0.25], [0.01, 0.05, 0.0])
        assert with_scipy["method"] == "scipy exact"
        assert with_scipy["pOneSided"] == with_scipy["pOneSidedExact"]


def test_the_recomputed_reports_are_preferred_when_both_exist(stats, tmp_path):
    for name in stats.GENERATED:
        (tmp_path / name).write_text("{}", encoding="utf-8")
    assert stats.default_reports(tmp_path)[2] is False
    (tmp_path / stats.RECOMPUTED[0]).write_text("{}", encoding="utf-8")
    assert stats.default_reports(tmp_path)[2] is False  # falta el de plan: siguen los -gen
    (tmp_path / stats.RECOMPUTED[1]).write_text("{}", encoding="utf-8")
    baseline, plan, recomputed = stats.default_reports(tmp_path)
    assert recomputed and (baseline.name, plan.name) == stats.RECOMPUTED


def test_the_command_prints_the_table_and_writes_the_json(stats, tmp_path, capsys):
    base_file, plan_file, out = tmp_path / "b.json", tmp_path / "p.json", tmp_path / "stats.json"
    base_file.write_text(json.dumps(BASELINE), encoding="utf-8")
    plan_file.write_text(json.dumps(PLAN), encoding="utf-8")
    assert stats.main(["--baseline", str(base_file), "--plan", str(plan_file), "--out", str(out)]) == 0
    printed = capsys.readouterr().out
    assert "aiOnly (solo recursos del modelo)" in printed and "U = 12" in printed
    saved = json.loads(out.read_text(encoding="utf-8"))
    assert saved["all"]["test"]["U"] == 12.0 and saved["aiOnly"]["skippedPlan"] == ["gen-req-40-2"]
