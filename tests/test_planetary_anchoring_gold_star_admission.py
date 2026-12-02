import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = json.loads((ROOT / "docs/qa/gold_standard_registry.json").read_text(encoding="utf-8"))
FIXTURE = json.loads((ROOT / "tests/fixtures/general-guide-planetary-anchoring-local-action-gold-star-2026-12-02.json").read_text(encoding="utf-8"))
NEAR_MISS = json.loads((ROOT / "tests/fixtures/general-guide-planetary-anchoring-local-action-nearmiss-2026-12-02.json").read_text(encoding="utf-8"))


def test_approved_visitor_answer_is_frozen_exactly_in_canonical_registry():
    record = next(item for item in REGISTRY["records"] if item["benchmark_id"] == FIXTURE["benchmark_id"])
    assert record["status"] == "USER_APPROVED_GOLD_STANDARD"
    assert record["query"] == FIXTURE["query"]
    assert record["expected_response"] == FIXTURE["expected_response"]
    assert record["expected_doorway"] is None
    assert record["doorway_status"] == "INTENTIONALLY_NONE_APPROVED"
    assert record["provenance"]["screenshot_sha256"] == FIXTURE["screenshot_sha256"]


def test_screenshot_and_intentional_doorway_omission_are_recorded_without_inference():
    record = next(item for item in REGISTRY["records"] if item["benchmark_id"] == FIXTURE["benchmark_id"])
    verification = record["provenance"]["live_render_verification"]
    assert verification["screenshot_sha256"] == FIXTURE["screenshot_sha256"]
    assert verification["visitor_question"] == FIXTURE["query"]
    assert verification["doorway_decision"] == "INTENTIONALLY_NONE"
    assert verification["doorway_title"] == ""
    assert verification["doorway_url"] == ""
    assert "no continuation card" in record["doorway_omission_exception_reason"]


def test_admission_is_standalone_and_grants_no_runtime_or_serial_authority():
    record = next(item for item in REGISTRY["records"] if item["benchmark_id"] == FIXTURE["benchmark_id"])
    capabilities = record["gold_star_capabilities"]
    assert record["runtime_transfer"] is False
    assert capabilities["generation_class"] == "user_approved_response_quality_exemplar"
    assert capabilities["standalone_response_quality_exemplar"] is True
    assert capabilities["exact_answer_authority"] is False
    assert capabilities["active_quality_contributor"] is False
    assert capabilities["deterministic_fallback_eligible"] is False
    assert record["numbering_status"] == "UNASSIGNED"
    assert "gold_star_number" not in record
    assert record["question_family_review"]["classification"] == "NEW_QUESTION_FAMILY"
    assert record["question_family_review"]["family_id"] == "qf-aa355d3c14f28a3e"


def test_original_near_miss_remains_immutable_and_separate():
    assert NEAR_MISS["status"] == "IMMUTABLE_NEAR_MISS"
    assert NEAR_MISS["question"] == FIXTURE["query"]
    assert NEAR_MISS["response"] != FIXTURE["expected_response"]
    assert NEAR_MISS["screenshot_sha256"] == "2c78fd86ea7613d074b5162255ee1e63de21a075605adb468f42064b2ad08ff1"
    assert NEAR_MISS["preservation_rule"].startswith("Keep this exact visitor response and screenshot provenance immutable.")
