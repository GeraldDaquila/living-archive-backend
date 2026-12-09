"""Regression calibration: polished generic framing must not receive Gold Star status.

This records a human-adjudication calibration case. It deliberately does not
pretend a lexical test can certify semantic quality.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CASE = ROOT / "docs/qa/reviews/gold-star-generic-plausibility-not-excellence-2026-12-09.json"


def test_generic_plausibility_calibration_case_fails_gold_star():
    case = json.loads(CASE.read_text(encoding="utf-8"))
    assert case["question"] == "How do fear, identity, belonging, and status influence judgment?"
    assert case["adjudication"]["disposition"] == "FAIL_NOT_GOLD_STAR"
    assert case["adjudication"]["score"] <= 6.0
    assert case["adjudication"]["hard_failures"] == [
        "named_constructs_not_distinguished",
        "mechanisms_not_explained",
        "interaction_not_traced",
        "question_not_resolved",
    ]
    assert case["anti_inflation_rule"]["polish_or_caution_cannot_compensate"] is True
    assert case["anti_inflation_rule"]["generic_plausibility_is_not_excellence"] is True
