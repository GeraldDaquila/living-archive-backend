import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / "docs" / "qa" / "gold_standard_registry.json"
FIXTURE = ROOT / "tests" / "fixtures" / "general-guide-coordination-versus-coercion-2026-12-07.json"
BENCHMARK_ID = "general-guide-coordination-versus-coercion-2026-12-07"


def test_coordination_coercion_gold_star_is_frozen_and_standalone():
    registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
    fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))
    matches = [item for item in registry["records"] if item["benchmark_id"] == BENCHMARK_ID]
    assert len(matches) == 1
    record = matches[0]
    assert record["status"] == "USER_APPROVED_GOLD_STANDARD"
    assert record["query"] == fixture["query"]
    assert record["expected_response"] == fixture["expected_response"]
    assert record["user_reviewed_response"] is True
    assert record["explicit_user_elevation_approval"] is True
    assert record["user_approved_at"] == "2026-12-07"
    assert record["assistant_assessment_out_of_10"] == 9.0
    assert record["rating_out_of_10"] is None
    assert record["freeze_policy"] == "immutable_user_approved_gold_standard"
    assert record["runtime_transfer"] is False
    caps = record["gold_star_capabilities"]
    assert caps["standalone_response_quality_exemplar"] is True
    assert caps["exact_answer_authority"] is False
    assert caps["active_quality_contributor"] is False
    assert caps["deterministic_fallback_eligible"] is False
    assert record["expected_doorway"] is None
    assert record["doorway_status"] == "OBSERVED_UNVERIFIED_NOT_APPROVED"
    assert record["observed_doorway_title"] == fixture["observed_doorway_title"]
    assert record["numbering_status"] == "UNASSIGNED"
    assert record["numbering_unassigned_reason_code"] == "NO_SERIAL_ALLOCATION_REQUESTED"
    assert "proportionality" in caps["abstention_boundary"]
    approved = [item for item in registry["records"] if item["status"] == "USER_APPROVED_GOLD_STANDARD"]
    assert registry["integrity_audit"]["approved_gold_star_count"] == len(approved)
    assert registry["integrity_audit"]["registry_record_count"] == len(registry["records"])
    assert registry["integrity_audit"]["approved_gold_star_count"] == len(approved)
    assert registry["integrity_audit"]["registry_record_count"] == len(registry["records"])
    standalone = [item for item in approved if item.get("gold_star_capabilities", {}).get("standalone_response_quality_exemplar") is True]
    assert registry["integrity_audit"]["standalone_response_quality_exemplar_count"] == len(standalone)
