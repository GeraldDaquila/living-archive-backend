import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REGISTRY_PATH = ROOT / "docs" / "qa" / "gold_standard_registry.json"
FIXTURE_PATH = ROOT / "tests" / "fixtures" / "general-guide-spiritual-language-harm-grief-responsibility-gold-star-2026-12-02.json"


def test_user_approved_spiritual_language_response_is_frozen_in_registry():
    fixture = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    registry = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    record = next(item for item in registry["records"] if item["benchmark_id"] == fixture["benchmark_id"])
    assert record["status"] == "USER_APPROVED_GOLD_STANDARD"
    assert record["query"] == fixture["query"]
    assert record["expected_response"] == fixture["expected_response"]
    assert record["freeze_policy"] == "immutable_user_approved_gold_standard"
    assert record["user_reviewed_response"] is True
    assert record["explicit_user_elevation_approval"] is True


def test_screenshot_provenance_and_unverified_continuation_are_kept_distinct():
    fixture = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    provenance = fixture["provenance"]
    assert provenance["screenshot_sha256"] == "137aa842d66cb21ffc77dff84f35b8e3e11b86ea7e07d7a0f8273ab03487986f"
    assert provenance["live_render_verification"]["visitor_question"] == fixture["query"]
    assert provenance["live_render_verification"]["doorway_decision"] == "OBSERVED_UNVERIFIED_NOT_APPROVED"
    assert provenance["live_render_verification"]["doorway_url"] == ""
    assert fixture["doorway_status"] == "OBSERVED_UNVERIFIED_NOT_APPROVED"
    assert fixture["expected_doorway"] is None
    assert fixture["observed_doorway_title"].startswith("Healing the Soul's Layers:")


def test_admission_is_standalone_without_runtime_or_serial_authority():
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
    assert fixture["question_family_review"]["family_id"] == "qf-54921690dd69998f"
    assert fixture["question_family_review"]["classification"] == "NEW_QUESTION_FAMILY"
    assert "gold_star_number" not in fixture


def test_registry_audit_counts_reconcile_after_admission():
    registry = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    approved = [item for item in registry["records"] if item.get("status") == "USER_APPROVED_GOLD_STANDARD"]
    standalone = [
        item for item in approved
        if item.get("gold_star_capabilities", {}).get("standalone_response_quality_exemplar") is True
    ]
    assert registry["integrity_audit"]["registry_record_count"] == len(registry["records"])
    assert registry["integrity_audit"]["approved_gold_star_count"] == len(approved)
    assert registry["integrity_audit"]["standalone_response_quality_exemplar_count"] == len(standalone)
    for audit_key in ("integrity_audit", "audit"):
        audit = registry[audit_key]
        assert audit["registry_record_count"] == len(registry["records"])
        assert audit["approved_gold_star_count"] == len(approved)
        assert audit["standalone_response_quality_exemplar_count"] == len(standalone)

