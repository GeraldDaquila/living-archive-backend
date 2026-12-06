import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REGISTRY_PATH = ROOT / "docs" / "qa" / "gold_standard_registry.json"
FIXTURE_PATH = ROOT / "tests" / "fixtures" / "general-guide-grief-new-phase-integrity-2026-12-02.json"


def test_reviewed_grief_transition_response_is_frozen_as_standalone_gold_star():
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


def test_live_screenshot_and_deployment_provenance_are_bound_without_overclaiming_doorway():
    fixture = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    provenance = fixture["provenance"]
    assert provenance["screenshot_sha256"] == "c5ee5b645f165468d6b5cbec64ca2028052b28a8d2c2b01a54cabfa2509cc02f"
    assert provenance["live_review"]["deployment_identity"].endswith("bdc387cabc51157244334a978bd9e5e7533e0979.")
    assert fixture["expected_doorway"] is None
    assert fixture["doorway_status"] == "OBSERVED_UNVERIFIED_NOT_APPROVED"
    assert fixture["numbering_status"] == "UNASSIGNED"


def test_grief_transition_exemplar_has_no_runtime_or_exact_answer_authority():
    fixture = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    capabilities = fixture["gold_star_capabilities"]
    assert fixture["runtime_transfer"] is False
    assert capabilities["generation_class"] == "user_approved_response_quality_exemplar"
    assert capabilities["standalone_response_quality_exemplar"] is True
    assert capabilities["exact_answer_authority"] is False
    assert capabilities["active_quality_contributor"] is False
    assert capabilities["deterministic_fallback_eligible"] is False
    assert fixture["numbering_status"] == "UNASSIGNED"
    assert "gold_star_number" not in fixture


def test_registry_audit_reconciles_after_grief_transition_admission():
    registry = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    approved = [item for item in registry["records"] if item.get("status") == "USER_APPROVED_GOLD_STANDARD"]
    quality = [item for item in approved if item.get("gold_star_capabilities", {}).get("generation_class") == "user_approved_response_quality_exemplar"]
    standalone = [item for item in approved if item.get("gold_star_capabilities", {}).get("standalone_response_quality_exemplar") is True]
    audit = registry["integrity_audit"]
    assert audit["registry_record_count"] == len(registry["records"])
    assert audit["approved_gold_star_count"] == len(approved)
    assert audit["approved_response_quality_exemplar_count"] == len(quality)
    assert audit["standalone_response_quality_exemplar_count"] == len(standalone)
    assert audit == registry["audit"]
    assert audit["registry_record_count"] == len(registry["records"])
    assert audit["approved_gold_star_count"] == len(approved)
    assert audit["approved_response_quality_exemplar_count"] == len(quality)
    assert audit["standalone_response_quality_exemplar_count"] == len(standalone)
    assert audit["numbered_gold_star_record_count"] == sum(1 for item in approved if item.get("numbering_status") == "ASSIGNED")
    assert audit["unassigned_approved_gold_star_count"] == sum(1 for item in approved if item.get("numbering_status") == "UNASSIGNED")

