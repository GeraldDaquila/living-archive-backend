import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / "docs" / "qa" / "gold_standard_registry.json"
FIXTURE = ROOT / "tests" / "fixtures" / "general-guide-sincere-false-premise-correction-gold-star-2026-11-30.json"
NEAR_MISS = ROOT / "tests" / "fixtures" / "general-guide-sincere-false-premise-correction-nearmiss-2026-11-30.json"


def test_sincere_false_premise_is_admitted_as_standalone_gold_star_and_nearmiss_is_immutable():
    registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
    fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))
    near_miss = json.loads(NEAR_MISS.read_text(encoding="utf-8"))
    record = next(
        item for item in registry["records"]
        if item["benchmark_id"] == "general-guide-sincere-false-premise-correction-2026-11-30"
    )

    assert record["status"] == "USER_APPROVED_GOLD_STANDARD"
    assert record["query"] == fixture["query"] == near_miss["question"]
    assert record["expected_response"] == fixture["response"]
    assert record["expected_doorway"] == fixture["doorway"]
    assert record["doorway_status"] == "VERIFIED_CANONICAL_DESTINATION"
    assert record["provenance"]["doorway_verification"]["wordpress_post_id"] == 49186
    assert record["provenance"]["doorway_verification"]["url"] == fixture["doorway"]["url"]
    assert record["provenance"]["source_sha256"] == fixture["provenance"]["screenshot_sha256"]
    assert record["provenance"]["screenshot_filename"] == fixture["provenance"]["screenshot_filename"]
    assert record["provenance"]["screenshot_reviewed_at"] == fixture["provenance"]["screenshot_reviewed_at"]
    assert record["provenance"]["live_render_parity"]["rendered_answer_sha256"] == fixture["provenance"]["answer_sha256"]
    assert hashlib.sha256(fixture["response"].encode("utf-8")).hexdigest() == fixture["provenance"]["answer_sha256"]
    assert record["provenance"]["live_render_parity"]["continuation_card_heading"] == fixture["provenance"]["continuation_card_heading"]
    assert record["provenance"]["live_render_parity"]["continuation_card_body"] == fixture["provenance"]["continuation_card_body"]
    assert record["provenance"]["live_render_parity"]["canonical_permalink"] == fixture["provenance"]["canonical_permalink"]
    assert record["provenance"]["live_render_parity"]["wordpress_post_id"] == fixture["provenance"]["wordpress_post_id"]
    assert record["provenance"]["live_render_parity"]["wordpress_status"] == fixture["provenance"]["wordpress_status"] == "publish"
    assert record["runtime_transfer"] is False
    assert record["numbering_status"] == "UNASSIGNED"
    assert record["question_family_review"]["family_id"] == "qf-213ca1b14823d968"
    assert record["question_family_review"]["classification"] == "NEW_QUESTION_FAMILY"
    assert record["gold_star_capabilities"]["generation_class"] == "user_approved_response_quality_exemplar"
    assert record["gold_star_capabilities"]["standalone_response_quality_exemplar"] is True
    assert record["gold_star_capabilities"]["exact_answer_authority"] is False
    assert record["gold_star_capabilities"]["active_quality_contributor"] is False
    assert record["gold_star_capabilities"]["deterministic_fallback_eligible"] is False
    assert record["user_reviewed_response"] is True
    assert record["explicit_user_elevation_approval"] is True
    assert near_miss["disposition"] == "IMMUTABLE_NEAR_MISS"
    assert near_miss["doorway_title"] == fixture["doorway"]["title"]
    assert near_miss["doorway_disposition"] == "VISIBLE_IN_SCREENSHOT; destination URL not asserted"
    assert near_miss["response"] != fixture["response"]
    records = registry["records"]
    approved = [item for item in records if item.get("status") == "USER_APPROVED_GOLD_STANDARD"]
    quality = [item for item in approved if item.get("gold_star_capabilities", {}).get("generation_class") == "user_approved_response_quality_exemplar"]
    standalone = [item for item in quality if item.get("gold_star_capabilities", {}).get("standalone_response_quality_exemplar") is True]
    audit = registry["integrity_audit"]
    assert len(records) == audit["registry_record_count"]
    assert len(approved) == audit["approved_gold_star_count"]
    assert len(quality) == audit["approved_response_quality_exemplar_count"]
    assert len(standalone) == audit["standalone_response_quality_exemplar_count"]
