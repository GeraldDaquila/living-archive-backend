import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REGISTRY_PATH = ROOT / "docs" / "qa" / "gold_standard_registry.json"
FIXTURE_PATH = ROOT / "tests" / "fixtures" / "general-guide-stewardship-participation-not-domination-2026-12-05.json"


def test_stewardship_participation_gold_star_is_frozen_standalone_exemplar():
    fixture = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    registry = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    record = next(x for x in registry["records"] if x["benchmark_id"] == fixture["benchmark_id"])
    assert record["status"] == "USER_APPROVED_GOLD_STANDARD"
    assert record["expected_response"] == fixture["expected_response"]
    assert record["expected_doorway"] == fixture["expected_doorway"]
    assert record["freeze_policy"] == "immutable_user_approved_gold_standard"
    assert record["gold_star_capabilities"]["standalone_response_quality_exemplar"] is True
    assert record["gold_star_capabilities"]["exact_answer_authority"] is False
    assert record["gold_star_capabilities"]["active_quality_contributor"] is False
    assert record["gold_star_capabilities"]["deterministic_fallback_eligible"] is False
    assert record["runtime_transfer"] is False
    assert record["numbering_status"] == "UNASSIGNED"


def test_registry_inventory_and_approval_provenance_reconcile():
    registry = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    approved = [x for x in registry["records"] if x.get("status") == "USER_APPROVED_GOLD_STANDARD"]
    quality = [x for x in approved if x.get("gold_star_capabilities", {}).get("generation_class") == "user_approved_response_quality_exemplar"]
    standalone = [x for x in approved if x.get("gold_star_capabilities", {}).get("standalone_response_quality_exemplar") is True]
    audit = registry["audit"]
    assert audit["registry_record_count"] == len(registry["records"])
    assert audit["approved_gold_star_count"] == len(approved)
    assert audit["approved_response_quality_exemplar_count"] == len(quality)
    assert audit["standalone_response_quality_exemplar_count"] == len(standalone)
    assert audit["unassigned_approved_gold_star_count"] == sum(x.get("numbering_status") == "UNASSIGNED" for x in approved)
    record = next(x for x in approved if x["benchmark_id"] == "general-guide-stewardship-participation-not-domination-2026-12-05")
    assert record["explicit_user_elevation_approval"] is True
    assert record["provenance"]["source_date"] == "2026-12-05"
    assert record["doorway_status"] == "OBSERVED_TITLE_DESTINATION_UNVERIFIED"
