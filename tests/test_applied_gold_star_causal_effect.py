import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / "docs/qa/gold_standard_registry.json"
FIXTURE = ROOT / "tests/fixtures/general-guide-applied-gold-star-causal-effect-2026-11-29.json"
BENCHMARK_ID = "general-guide-applied-gold-star-causal-effect-2026-11-29"


def test_applied_gold_star_causal_effect_response_is_registered_as_standalone_exemplar():
    registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
    fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))
    record = next(item for item in registry["records"] if item["benchmark_id"] == BENCHMARK_ID)
    assert record["query"] == fixture["question"]
    assert record["expected_response"] == fixture["expected_response"]
    assert record["user_reviewed_response"] is True
    assert record["explicit_user_elevation_approval"] is True
    assert record["runtime_transfer"] is False
    assert record["numbering_status"] == "UNASSIGNED"
    assert record["expected_doorway"] is None
    assert record["doorway_status"] == "INTENTIONALLY_NONE_APPROVED"
    caps = record["gold_star_capabilities"]
    assert caps["generation_class"] == "user_approved_response_quality_exemplar"
    assert caps["standalone_response_quality_exemplar"] is True
    assert caps["exact_answer_authority"] is False
    assert caps["deterministic_fallback_eligible"] is False
    assert caps["active_quality_contributor"] is False
    assert record["question_family_review"]["family_id"] == "qf-0b4687b1028e8d4d"
    assert fixture["gold_star"]["approved"] is True
    assert fixture["gold_star"]["runtime_transfer"] is False
