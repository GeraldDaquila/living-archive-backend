import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / "docs/qa/gold_standard_registry.json"
FIXTURE = ROOT / "tests/fixtures/general-guide-archive-fragmentation-relational-synthesis-gold-star-2026-12-07.json"
BENCHMARK_ID = "general-guide-archive-fragmentation-relational-synthesis-gold-star-2026-12-07"
NEAR_MISS_ID = "general-guide-archive-fragmentation-coherence-near-miss-2026-12-07"


def test_live_screenshot_gold_star_fixture_matches_registry_and_review_evidence():
    fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))
    registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
    record = next(r for r in registry["records"] if r["benchmark_id"] == BENCHMARK_ID)
    near_miss = next(r for r in registry["records"] if r["benchmark_id"] == NEAR_MISS_ID)

    assert record["status"] == "USER_APPROVED_GOLD_STANDARD"
    assert record["query"] == fixture["question"]
    assert record["expected_response"] == fixture["response"]
    assert record["provenance"]["screenshot_filename"] == fixture["screenshot"]["filename"]
    assert record["provenance"]["screenshot_sha256"] == fixture["screenshot"]["sha256"]
    assert record["expected_doorway"]["title"] == fixture["doorway"]["visible_title"]
    assert record["expected_doorway"]["url"] == fixture["doorway"]["canonical_url"]
    assert record["expected_doorway"]["destination_id"] == fixture["doorway"]["wordpress_page_id"]
    assert record["expected_doorway"]["observed_card_body"] == fixture["doorway"]["visible_body"]
    assert record["expected_doorway"]["wordpress_status"] == "publish"
    assert record["explicit_user_elevation_approval"] is True
    assert record["user_reviewed_response"] is True
    assert record["question_family_review"]["classification"] == "NEW_QUESTION_FAMILY"
    assert record["question_family_review"]["family_id"] == "qf-197d9ba1736368ed"
    assert record["question_family_review"]["related_benchmark_ids"] == []
    capabilities = record["gold_star_capabilities"]
    assert capabilities["generation_class"] == "user_approved_response_quality_exemplar"
    assert capabilities["standalone_response_quality_exemplar"] is True
    assert capabilities["exact_answer_authority"] is False
    assert capabilities["active_quality_contributor"] is False
    assert capabilities["deterministic_fallback_eligible"] is False
    assert record["runtime_transfer"] is False
    assert record["gold_star_number"] is None
    assert record["numbering_status"] == "UNASSIGNED"
    assert record["provenance"]["linked_near_miss_id"] == NEAR_MISS_ID
    assert near_miss["status"] == "RECOVERED_DIAGNOSTIC_FIXTURE_NOT_GOLD_STANDARD"
    assert near_miss["expected_response"] != record["expected_response"]
