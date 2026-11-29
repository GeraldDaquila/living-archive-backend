import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BENCHMARK_ID = "general-guide-baseline-coherence-spiritual-exposure-2026-11-29"
FIXTURE = ROOT / "tests/fixtures/general-guide-baseline-coherence-spiritual-exposure-2026-11-29-gold-star-2026-11-29.json"


def test_baseline_coherence_after_collective_exposure_is_approved_standalone_gold_star():
    registry = json.loads((ROOT / "docs/qa/gold_standard_registry.json").read_text(encoding="utf-8"))
    record = next(item for item in registry["records"] if item["benchmark_id"] == BENCHMARK_ID)
    fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))

    assert record == fixture
    assert record["status"] == "USER_APPROVED_GOLD_STANDARD"
    assert record["query"] == "What practice helps me return to baseline coherence after exposure to intense spiritual material or collective narratives?"
    assert record["user_reviewed_response"] is True
    assert record["explicit_user_elevation_approval"] is True
    assert record["runtime_transfer"] is False
    assert record["assistant_assessment_out_of_10"] == 9.2
    assert record["rating"] is None
    assert record["rating_out_of_10"] is None
    capabilities = record["gold_star_capabilities"]
    assert capabilities["generation_class"] == "user_approved_response_quality_exemplar"
    assert capabilities["standalone_response_quality_exemplar"] is True
    assert capabilities["exact_answer_authority"] is False
    assert capabilities["active_quality_contributor"] is False
    assert capabilities["deterministic_fallback_eligible"] is False
    assert record["numbering_status"] == "UNASSIGNED"
    assert record["numbering_unassigned_reason_code"] == "NO_SERIAL_ALLOCATION_REQUESTED"
    assert record["question_family_review"]["classification"] == "NEW_QUESTION_FAMILY"
    assert record["question_family_review"]["family_id"] == "qf-71e6fe38ab7c0b37"
    assert record["question_family_review"]["related_benchmark_ids"] == []
    assert record["doorway_status"] == "NOT_EVALUATED"
    assert record["expected_doorway"] is None
    assert record["provenance"]["visible_continuation_title"] == "Collective Nervous Systems: How Cultures Regulate Human Coherence"
    assert record["provenance"]["doorway_verification"]["url"] is None
    assert len(record["expected_response"].split("\\n\\n")) == 3
    assert "sensory anchors" in record["expected_response"]
    assert "structured reflection or journaling" in record["expected_response"]
