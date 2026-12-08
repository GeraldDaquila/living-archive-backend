import json
from pathlib import Path

from general_guide_gold_standards import resolve_exact_gold_standard

REGISTRY = Path("docs/qa/gold_standard_registry.json")
BENCHMARK_ID = "general-guide-philippines-parenting-risk-hope-family-choice-gold-star-2026-12-08"


def _record():
    payload = json.loads(REGISTRY.read_text(encoding="utf-8"))
    return next(item for item in payload["records"] if item["benchmark_id"] == BENCHMARK_ID)


def test_user_approved_gold_star_exact_answer_is_part_of_visitor_floor():
    record = _record()
    capabilities = record["gold_star_capabilities"]
    assert record["status"] == "USER_APPROVED_GOLD_STANDARD"
    assert record["explicit_user_elevation_approval"] is True
    assert record["runtime_exact_query_authority"] is True
    assert capabilities["exact_answer_authority"] is True
    assert capabilities["exact_question_only_serving"] is True
    assert capabilities["deterministic_fallback_eligible"] is False  # Recovery eligibility remains separately governed.
    assert capabilities["active_quality_contributor"] is False
    assert record["runtime_transfer"] is False


def test_approved_parenting_gold_star_replays_exactly_for_its_query_only():
    record = _record()
    resolved = resolve_exact_gold_standard(record["query"])
    assert resolved is not None
    assert resolved["benchmark_id"] == BENCHMARK_ID
    assert resolved["expected_response"] == record["expected_response"]
    assert resolve_exact_gold_standard(
        "Why do Filipino families value extended family support?"
    ) is None


def test_exact_query_authority_does_not_imply_cross_question_learning():
    record = _record()
    capabilities = record["gold_star_capabilities"]
    assert capabilities["exact_answer_authority"] is True
    assert capabilities["deterministic_fallback_eligible"] is False
    assert capabilities["active_quality_contributor"] is False
    assert record["runtime_transfer"] is False
    assert "Cross-question structural transfer" in capabilities["abstention_boundary"]
