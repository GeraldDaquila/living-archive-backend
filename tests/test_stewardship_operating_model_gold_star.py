import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
FIXTURE_PATH = ROOT / "tests/fixtures/general-guide-stewardship-centered-operating-model-gold-star-2026-12-07.json"
REGISTRY_PATH = ROOT / "docs/qa/gold_star_registry.json"
BENCHMARK_ID = "general-guide-stewardship-centered-operating-model-2026-12-07"


def test_stewardship_operating_model_gold_star_is_frozen_and_bounded():
    fixture = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    registry = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    records = [record for record in registry["records"] if record["benchmark_id"] == BENCHMARK_ID]

    assert len(records) == 1
    record = records[0]
    assert fixture["benchmark_id"] == BENCHMARK_ID
    assert record["query"] == fixture["question"]
    assert record["expected_response"] == fixture["response"]
    assert record["rating_out_of_10"] == fixture["rating_out_of_10"] == 9.2
    assert record["user_reviewed_response"] is True
    assert record["explicit_user_elevation_approval"] is True
    assert record["runtime_transfer"] is False
    assert record["gold_star_capabilities"]["exact_answer_authority"] is False
    assert record["gold_star_capabilities"]["active_quality_contributor"] is False
    assert record["gold_star_capabilities"]["deterministic_fallback_eligible"] is False
    assert record["numbering_status"] == "UNASSIGNED"
    assert record["expected_doorway"] is None
    assert record["doorway_status"] == "OBSERVED_UNVERIFIED_NOT_APPROVED"
    assert record["observed_doorway_title"] == fixture["doorway"]["title"]
    assert fixture["explicit_user_elevation_approval"] is True
    assert fixture["admission_boundary"].startswith("Standalone response-quality exemplar only")
