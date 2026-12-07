import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REGISTRY_PATH = ROOT / "docs" / "qa" / "gold_standard_registry.json"
FIXTURE_PATH = ROOT / "tests" / "fixtures" / "general-guide-smallest-faithful-action-embodied-awareness-gold-star-2026-12-02.json"


def test_reviewed_smallest_faithful_action_response_is_frozen_verbatim():
    fixture = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    registry = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    matches = [item for item in registry["records"] if item["benchmark_id"] == fixture["benchmark_id"]]
    assert len(matches) == 1
    record = matches[0]
    assert record == fixture
    assert record["status"] == "USER_APPROVED_GOLD_STANDARD"
    assert record["user_reviewed_response"] is True
    assert record["explicit_user_elevation_approval"] is True
    assert record["freeze_policy"] == "immutable_user_approved_gold_standard"
    assert "single, mindful breath" in record["expected_response"]
    assert "**Why it works**" in record["expected_response"]
    assert "**How to practice it**" in record["expected_response"]


def test_screenshot_provenance_and_stewardship_card_do_not_create_doorway_authority():
    fixture = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    provenance = fixture["provenance"]
    assert provenance["screenshot_sha256"] == "4422a6bb5e2fdb99bfc6d6916aeb367e60e790bccff3d48b454465fe6c0dffad"
    assert provenance["live_render_verification"]["visitor_question"] == fixture["query"]
    assert provenance["live_render_verification"]["doorway_title"] == "Stewardship"
    assert provenance["live_render_verification"]["doorway_url"] == ""
    assert fixture["expected_doorway"] is None
    assert fixture["doorway_status"] == "OBSERVED_UNVERIFIED_NOT_APPROVED"
    assert fixture["observed_doorway_title"] == "Stewardship"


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
    assert review["family_id"] == expected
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
    assert audit["exact_query_only_successor_count"] == sum(1 for item in approved if item.get("runtime_transfer") is False and not item.get("superseded_by_benchmark_id") and item.get("gold_star_capabilities", {}).get("generation_class") != "user_approved_response_quality_exemplar" and item.get("gold_star_capabilities", {}).get("exact_answer_authority") is True and item.get("gold_star_capabilities", {}).get("active_quality_contributor") is False and bool(item.get("replaces_exact_query_runtime_authority_of")))
    assert audit["approved_response_quality_exemplar_count"] == len(quality)
    assert audit["standalone_response_quality_exemplar_count"] == len(standalone)
    assert audit["numbered_gold_star_record_count"] == sum(1 for item in approved if item.get("numbering_status") == "ASSIGNED") == 39
    assert audit["unassigned_approved_gold_star_count"] == sum(1 for item in approved if item.get("numbering_status") == "UNASSIGNED")

