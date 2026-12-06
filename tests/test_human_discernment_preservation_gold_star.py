import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REGISTRY_PATH = ROOT / "docs" / "qa" / "gold_standard_registry.json"
FIXTURE_PATH = ROOT / "tests" / "fixtures" / "general-guide-human-discernment-preservation-gold-star-2026-12-02.json"


def test_reviewed_human_discernment_response_is_frozen_verbatim():
    fixture = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    registry = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    matches = [item for item in registry["records"] if item["benchmark_id"] == fixture["benchmark_id"]]
    assert len(matches) == 1
    record = matches[0]
    assert record == fixture
    assert record["status"] == "USER_APPROVED_GOLD_STANDARD"
    assert record["query"] == "What does it mean for the Guide to preserve human discernment rather than substitute for it?"
    assert record["user_reviewed_response"] is True
    assert record["explicit_user_elevation_approval"] is True
    assert record["freeze_policy"] == "immutable_user_approved_gold_standard"
    assert "Provides context, not conclusions" in record["expected_response"]
    assert "Encourages reflective questioning" in record["expected_response"]
    assert "Avoids authoritative voice" in record["expected_response"]
    assert "Supports agency" in record["expected_response"]


def test_live_screenshot_provenance_and_verified_glossary_doorway_are_exact():
    fixture = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    provenance = fixture["provenance"]
    live = provenance["live_render_verification"]
    assert provenance["screenshot_sha256"] == "3b403cc998df56e73fc28ff7b7929485bd97014ba50d277282e7154a1d63011a"
    assert live["visitor_question"] == fixture["query"]
    assert live["continuation_card_heading"] == "CONTINUE EXPLORING"
    assert live["linked_destination_title"] == "Living Glossary"
    assert live["linked_destination_url"] == "https://geralddaquila.com/glossary/"
    assert live["doorway_title"] == "Living Glossary"
    assert live["doorway_url"] == "https://geralddaquila.com/glossary/"
    assert live["doorway_verified_permalink"] == "https://geralddaquila.com/glossary/"
    assert live["status"] == "USER_SUPPLIED_PRE_ADMISSION_LIVE_VISITOR_SCREENSHOT_REVIEWED"
    assert live["linked_destination_verification"]["post_id"] == 5578
    assert live["linked_destination_verification"]["status"] == "publish"
    assert fixture["expected_doorway"] == {
        "title": "Living Glossary",
        "url": "https://geralddaquila.com/glossary/",
    }
    assert fixture["doorway_status"] == "VERIFIED_CANONICAL_DESTINATION"


def test_exemplar_is_standalone_without_runtime_exact_answer_fallback_or_serial_authority():
    fixture = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    capabilities = fixture["gold_star_capabilities"]
    assert fixture["runtime_transfer"] is False
    assert capabilities["generation_class"] == "user_approved_response_quality_exemplar"
    assert capabilities["standalone_response_quality_exemplar"] is True
    assert capabilities["exact_answer_authority"] is False
    assert capabilities["active_quality_contributor"] is False
    assert capabilities["deterministic_fallback_eligible"] is False
    assert fixture["numbering_status"] == "UNASSIGNED"
    assert fixture["numbering_unassigned_reason_code"] == "NO_SERIAL_ALLOCATION_REQUESTED"
    assert "gold_star_number" not in fixture


def test_question_family_identity_matches_normalized_exact_question():
    fixture = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    normalized = re.sub(r"\s+", " ", fixture["query"]).strip().casefold()
    normalized = re.sub(r"[?.!]+$", "", normalized).strip()
    expected = "qf-" + hashlib.sha256(normalized.encode("utf-8")).hexdigest()[:16]
    review = fixture["question_family_review"]
    assert review["family_id"] == expected == "qf-9f8cb6b33b0db44a"
    assert review["classification"] == "NEW_QUESTION_FAMILY"
    assert review["related_benchmark_ids"] == []


def test_registry_inventory_and_audit_reconcile_after_admission():
    registry = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    approved = [item for item in registry["records"] if item.get("status") == "USER_APPROVED_GOLD_STANDARD"]
    active = [item for item in approved if item.get("runtime_transfer") is True]
    quality = [item for item in approved if item.get("gold_star_capabilities", {}).get("generation_class") == "user_approved_response_quality_exemplar"]
    standalone = [item for item in approved if item.get("gold_star_capabilities", {}).get("standalone_response_quality_exemplar") is True]
    audit = registry["integrity_audit"]
    assert audit == registry["audit"]
    assert audit["registry_record_count"] == len(registry["records"])
    assert audit["approved_gold_star_count"] == len(approved)
    assert audit["active_quality_contributor_count"] == len(active)
    assert audit["approved_response_quality_exemplar_count"] == len(quality)
    assert audit["standalone_response_quality_exemplar_count"] == len(standalone)
    assert audit["numbered_gold_star_record_count"] == sum(x.get("numbering_status") == "ASSIGNED" for x in approved)
    assert audit["unassigned_approved_gold_star_count"] == sum(x.get("numbering_status") == "UNASSIGNED" for x in approved)
