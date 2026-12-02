import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = json.loads((ROOT / "docs/qa/gold_standard_registry.json").read_text(encoding="utf-8"))
FIXTURE = json.loads((ROOT / "tests/fixtures/general-guide-inner-mission-pattern-response-gold-star-2026-12-02.json").read_text(encoding="utf-8"))
NEAR_MISS = json.loads((ROOT / "tests/fixtures/general-guide-inner-mission-pattern-response-candidate-2026-12-02.json").read_text(encoding="utf-8"))


def test_approved_live_answer_is_frozen_exactly_in_canonical_registry():
    record = next(item for item in REGISTRY["records"] if item["benchmark_id"] == FIXTURE["benchmark_id"])
    assert record["status"] == "USER_APPROVED_GOLD_STANDARD"
    assert record["query"] == FIXTURE["query"]
    assert record["expected_response"] == FIXTURE["expected_response"]
    assert record["expected_doorway"] == {
        "title": FIXTURE["expected_doorway"]["title"],
        "url": FIXTURE["expected_doorway"]["url"],
        "rationale": record["expected_doorway"]["rationale"],
    }


def test_live_screenshot_and_verified_projection_destination_are_paired():
    record = next(item for item in REGISTRY["records"] if item["benchmark_id"] == FIXTURE["benchmark_id"])
    verification = record["provenance"]["live_render_verification"]
    assert verification["screenshot_sha256"] == FIXTURE["screenshot_sha256"]
    assert verification["visitor_question"] == FIXTURE["query"]
    assert verification["doorway_title"] == FIXTURE["expected_doorway"]["title"]
    assert verification["doorway_url"] == FIXTURE["expected_doorway"]["url"]
    assert verification["doorway_verified_permalink"] == FIXTURE["expected_doorway"]["url"]
    assert FIXTURE["expected_doorway"]["wordpress_post_id"] == 2240
    assert FIXTURE["expected_doorway"]["wordpress_status"] == "publish"


def test_admission_is_standalone_and_does_not_grant_runtime_or_serial_authority():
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


def test_original_near_miss_remains_immutable_and_separate():
    near_miss = NEAR_MISS["immutable_near_miss"]
    assert near_miss["status"] == "IMMUTABLE_NEAR_MISS"
    assert "usually the psyche signaling an unresolved core need" in near_miss["response"]
    assert "masks an unhealed internal void" in near_miss["response"]
    assert near_miss["response"] != FIXTURE["expected_response"]
    assert NEAR_MISS["approval_boundary"]["runtime_transfer"] is False
