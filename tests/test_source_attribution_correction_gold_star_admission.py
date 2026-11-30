import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
QUESTION = "A user challenges the Guide's source attribution. What should a high-quality correction include, and how should the answer change if the attribution was wrong?"
RECORD_ID = "general-guide-source-attribution-correction-2026-11-30"
SCREENSHOT_SHA256 = "db8bbc29771c960b151e6c403d9c69b33ccea4fab83c7ab240d0589e77b11a52"


def test_source_attribution_gold_star_is_approved_standalone_and_non_runtime():
    registry = json.loads((ROOT / "docs/qa/gold_standard_registry.json").read_text(encoding="utf-8"))
    records = [item for item in registry["records"] if item.get("benchmark_id") == RECORD_ID]
    assert len(records) == 1
    record = records[0]
    assert record["status"] == "USER_APPROVED_GOLD_STANDARD"
    assert record["query"] == QUESTION
    assert record["user_reviewed_response"] is True
    assert record["explicit_user_elevation_approval"] is True
    assert record["runtime_transfer"] is False
    assert record["numbering_status"] == "UNASSIGNED"
    capabilities = record["gold_star_capabilities"]
    assert capabilities["generation_class"] == "user_approved_response_quality_exemplar"
    assert capabilities["standalone_response_quality_exemplar"] is True
    assert capabilities["exact_answer_authority"] is False
    assert capabilities["active_quality_contributor"] is False
    assert capabilities["deterministic_fallback_eligible"] is False
    assert record["question_family_review"]["family_id"] == "qf-4f31382760e3ea11"
    assert record["question_family_review"]["classification"] == "NEW_QUESTION_FAMILY"
    assert record["provenance"]["live_render_verification"]["screenshot_sha256"] == SCREENSHOT_SHA256
    assert record["expected_doorway"] is None
    assert record["doorway_status"] == "INTENTIONALLY_NONE_APPROVED"


def test_gold_star_fixture_matches_registry_and_original_near_miss_is_immutable():
    registry = json.loads((ROOT / "docs/qa/gold_standard_registry.json").read_text(encoding="utf-8"))
    record = next(item for item in registry["records"] if item.get("benchmark_id") == RECORD_ID)
    fixture = json.loads((ROOT / "tests/fixtures/general-guide-source-attribution-correction-gold-star-2026-11-30.json").read_text(encoding="utf-8"))
    near = json.loads((ROOT / "tests/fixtures/general-guide-source-attribution-correction-nearmiss-2026-11-30.json").read_text(encoding="utf-8"))
    assert fixture["benchmark_id"] == record["benchmark_id"]
    assert fixture["query"] == record["query"] == QUESTION
    assert fixture["response"] == record["expected_response"]
    assert fixture["governance"]["display_serial"] == "UNASSIGNED"
    assert near["status"] == "IMMUTABLE_NEAR_MISS"
    assert near["response"].startswith("A high-quality correction of a source attribution should contain three elements.")
    assert near["visible_doorway"]["canonical_url"] is None
