"""Live critical-suite evaluator coverage for the feedback-loop regression."""
import json
from pathlib import Path

from scripts.guide_live_evaluation import evaluate_held

ROOT = Path(__file__).resolve().parents[1]
SUITE = json.loads((ROOT / "docs/qa/guide_live_critical_evaluation_cases.json").read_text())
CASE = next(item for item in SUITE["cases"] if item["case_id"] == "heldout-feedback-loop-distinction-001")
ANSWER = (ROOT / "tests/fixtures/feedback_loop_distinction_gold_star.md").read_text()
SOURCE_URL = CASE["source_url"]


def _body(answer):
    return {
        "ok": True,
        "response": answer,
        "answer_basis": {
            "kind": "verified_archive_source",
            "label": "Direct Living Archive passage",
            "explanation": "The source explicitly groups these conceptual examples under reinforcing and balancing loops; it does not establish empirical causation.",
        },
        "evidence": [{
            "title": "How Systems Shape Behavior (And Why It Feels Personal)",
            "url": SOURCE_URL,
            "support": "The article’s Feedback Loops section lists both reinforcing and balancing examples.",
        }],
        "recommendation": CASE["expected_doorway"],
    }


def test_live_critical_feedback_loop_case_accepts_source_bounded_exemplar():
    checks = evaluate_held(
        CASE,
        {"status": 200, "error": None, "body": _body(ANSWER)},
        expected_doorway=CASE["expected_doorway"],
    )
    assert all(item["passed"] for item in checks), checks


def test_live_critical_feedback_loop_case_rejects_original_epistemic_substitution():
    bad = "The Guide separates direct Archive claims, Guide synthesis, and orientation."
    checks = evaluate_held(
        CASE,
        {"status": 200, "error": None, "body": _body(bad)},
        expected_doorway=CASE["expected_doorway"],
    )
    failed = {item["name"] for item in checks if not item["passed"]}
    assert "feedback_loop_semantic_contract" in failed
    assert "reinforcing_and_balancing_examples" in failed
    assert "evidence_standard" in failed
