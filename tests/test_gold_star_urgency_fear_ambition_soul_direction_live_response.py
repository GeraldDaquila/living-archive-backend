import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BENCHMARK_ID = "general-guide-urgency-fear-ambition-soul-direction-live-response-2026-11-29"
PRIOR_BENCHMARK_ID = "general-guide-urgency-fear-ambition-soul-direction-2026-11-29"
FIXTURE = ROOT / "tests/fixtures/general-guide-urgency-fear-ambition-soul-direction-live-response-2026-11-29.json"

def test_live_urgency_fear_ambition_soul_direction_response_is_approved_standalone_gold_star():
    registry = json.loads((ROOT / "docs/qa/gold_standard_registry.json").read_text(encoding="utf-8"))
    record = next(item for item in registry["records"] if item["benchmark_id"] == BENCHMARK_ID)
    prior = next(item for item in registry["records"] if item["benchmark_id"] == PRIOR_BENCHMARK_ID)
    fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))

    assert record == fixture
    assert record["status"] == "USER_APPROVED_GOLD_STANDARD"
    assert record["query"] == prior["query"]
    assert record["expected_response"] != prior["expected_response"]
    assert record["user_reviewed_response"] is True
    assert record["explicit_user_elevation_approval"] is True
    assert record["runtime_transfer"] is False
    assert record["assistant_assessment_out_of_10"] == 9.5
    assert record["rating"] is None
    assert record["rating_out_of_10"] is None
    capabilities = record["gold_star_capabilities"]
    assert capabilities["generation_class"] == "user_approved_response_quality_exemplar"
    assert capabilities["standalone_response_quality_exemplar"] is True
    assert capabilities["exact_answer_authority"] is False
    assert capabilities["active_quality_contributor"] is False
    assert capabilities["deterministic_fallback_eligible"] is False
    assert record["numbering_status"] == "UNASSIGNED"
    assert record["question_family_review"]["classification"] == "STANDALONE_RESPONSE_QUALITY_EXEMPLAR"
    assert record["question_family_review"]["related_benchmark_ids"] == [PRIOR_BENCHMARK_ID]
    assert record["doorway_status"] == "NOT_EVALUATED"
    assert record["expected_doorway"] is None
    assert record["provenance"]["visible_continuation_title"] == "The Soul’s Journey Study Guides"
    assert record["provenance"]["doorway_verification"]["url"] is None
    assert len(record["expected_response"].split("\n\n")) == 6
    assert "Urgency presses for immediate action" in record["expected_response"]
    assert "Fear organizes attention around a perceived threat" in record["expected_response"]
    assert "A bounded experiment can help" in record["expected_response"]
    assert "not Archive doctrine" in record["expected_response"]
