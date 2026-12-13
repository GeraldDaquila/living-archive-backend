import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BENCHMARK_ID = "general-guide-urgency-fear-ambition-soul-direction-response-v3-2026-12-13"
FIXTURE = ROOT / "tests/fixtures/general-guide-urgency-fear-ambition-soul-direction-response-v3-2026-12-13.json"


def test_owner_approved_soul_direction_response_v3_is_frozen_standalone_gold_star():
    registry = json.loads((ROOT / "docs/qa/gold_star_registry.json").read_text(encoding="utf-8"))
    record = next(item for item in registry["records"] if item["benchmark_id"] == BENCHMARK_ID)
    fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))

    assert record == fixture
    assert record["status"] == "USER_APPROVED_GOLD_STANDARD"
    assert record["query"] == "Where am I confusing urgency, fear, ambition, or spiritual excitement with genuine soul direction?"
    assert record["user_reviewed_response"] is True
    assert record["explicit_user_elevation_approval"] is True
    assert record["user_approved_at"] == "2026-12-13"
    assert record["assistant_assessment_out_of_10"] == 9.3
    assert record["runtime_transfer"] is False
    assert record["numbering_status"] == "UNASSIGNED"
    capabilities = record["gold_star_capabilities"]
    assert capabilities["standalone_response_quality_exemplar"] is True
    assert capabilities["exact_answer_authority"] is False
    assert capabilities["active_quality_contributor"] is False
    assert capabilities["deterministic_fallback_eligible"] is False
    assert record["expected_doorway"] is None
    assert record["doorway_status"] == "NOT_EVALUATED"
    assert len(record["expected_response"].split("\\n\\n")) == 6
    assert "A bounded experiment can help." in record["expected_response"]
    assert "not Archive doctrine" in record["expected_response"]
    assert "No external framework can decide the matter for you" in record["expected_response"]
