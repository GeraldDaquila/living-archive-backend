import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REGISTRY_PATH = ROOT / "docs" / "qa" / "gold_standard_registry.json"
FIXTURE_PATH = ROOT / "tests" / "fixtures" / "general-guide-stewardship-paternalism-safeguards-2026-12-03.json"


def test_stewardship_paternalism_response_is_frozen_as_standalone_gold_star():
    fixture = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    registry = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    matches = [item for item in registry["records"] if item["benchmark_id"] == fixture["benchmark_id"]]
    assert len(matches) == 1
    record = matches[0]
    assert record == fixture
    assert record["status"] == "USER_APPROVED_GOLD_STANDARD"
    assert record["query"] == "Can stewardship become paternalistic? What safeguards are needed?"
    assert record["user_reviewed_response"] is True
    assert record["explicit_user_elevation_approval"] is True
    assert record["freeze_policy"] == "immutable_user_approved_gold_standard"


def test_corrected_doorway_is_directly_relevant_and_independently_verified():
    fixture = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    doorway = fixture["expected_doorway"]
    verification = fixture["provenance"]["canonical_destination_verification"]
    assert doorway["title"] == "What Is Overflow? Reframing Abundance Beyond Wealth Accumulation"
    assert doorway["url"] == "https://geralddaquila.com/2026/05/31/what-is-overflow-reframing-abundance-beyond-wealth-accumulation/"
    assert verification["post_id"] == 56921
    assert verification["post_type"] == "post"
    assert verification["status"] == "publish"
    assert verification["permalink"] == doorway["url"]
    assert "care can become control" in verification["content_match"]
    assert "strengthens agency" in verification["content_match"]
    assert fixture["observed_doorway_title"] == "Standard Inventory — The “Sovereign Kit”"
    assert fixture["provenance"]["observed_doorway"]["disposition"] == "RETAINED_AS_OBSERVED_PROVENANCE_ONLY"


def test_standalone_exemplar_has_no_runtime_or_serial_authority():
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


def test_question_family_identity_matches_normalized_exact_question():
    fixture = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    normalized = re.sub(r"\\s+", " ", fixture["query"]).strip().casefold()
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
    assert audit["registry_record_count"] == len(registry["records"]) == 266
    assert audit["approved_gold_star_count"] == len(approved) == 225
    assert audit["active_quality_contributor_count"] == len(active) == 140
    assert audit["approved_response_quality_exemplar_count"] == len(quality) == 84
    assert audit["standalone_response_quality_exemplar_count"] == len(standalone) == 82
    assert audit["numbered_gold_star_record_count"] == sum(1 for item in approved if item.get("numbering_status") == "ASSIGNED") == 39
    assert audit["unassigned_approved_gold_star_count"] == sum(1 for item in approved if item.get("numbering_status") == "UNASSIGNED") == 186
