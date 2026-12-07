import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
FIXTURE_PATH = ROOT / "tests/fixtures/general-guide-constitutional-reference-purpose-gold-star-2026-12-07.json"
REGISTRY_PATH = ROOT / "docs/qa/gold_star_registry.json"
BENCHMARK_ID = "general-guide-constitutional-reference-purpose-2026-12-07"


def test_constitutional_reference_purpose_gold_star_is_frozen_and_bounded():
    fixture = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    registry = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    records = [record for record in registry["records"] if record["benchmark_id"] == BENCHMARK_ID]

    assert len(records) == 1
    record = records[0]
    assert fixture["benchmark_id"] == BENCHMARK_ID
    assert record["query"] == fixture["question"]
    assert record["expected_response"] == fixture["response"]
    assert record["rating_out_of_10"] == fixture["rating_out_of_10"] == 9.1
    assert record["user_reviewed_response"] is True
    assert record["explicit_user_elevation_approval"] is True
    assert record["freeze_policy"] == "immutable_user_approved_gold_standard"
    assert record["runtime_transfer"] is False
    caps = record["gold_star_capabilities"]
    assert caps["exact_answer_authority"] is True
    assert caps["active_quality_contributor"] is False
    assert record["runtime_transfer"] is False
    assert caps["deterministic_fallback_eligible"] is False
    assert record["numbering_status"] == "UNASSIGNED"
    assert record["expected_doorway"] is None
    assert record["doorway_status"] == "OBSERVED_UNVERIFIED_NOT_APPROVED"
    assert record["observed_doorway_title"] == fixture["doorway"]["title"] == "Constitution"
    assert fixture["explicit_user_elevation_approval"] is True
    assert fixture["screenshot_sha256"] == "78e5db6564a2431cdfe99ecd7d81a4d4d9d9cbc78950d4e65a382b1734b62335"
    assert fixture["admission_boundary"].startswith("Standalone response-quality exemplar only")
