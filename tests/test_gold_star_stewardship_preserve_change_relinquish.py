import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / "docs" / "qa" / "gold_standard_registry.json"
FIXTURE = ROOT / "tests" / "fixtures" / "general-guide-stewardship-preserve-change-relinquish-2026-12-05.json"
BENCHMARK_ID = "general-guide-stewardship-preserve-change-relinquish-2026-12-05"


def test_user_approved_stewardship_decision_gold_star_is_frozen_and_bounded():
    registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
    fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))
    matches = [item for item in registry["records"] if item["benchmark_id"] == BENCHMARK_ID]
    assert len(matches) == 1
    record = matches[0]

    assert record["status"] == "USER_APPROVED_GOLD_STANDARD"
    assert record["query"] == "How should a steward decide what must be preserved, changed, or relinquished?"
    assert record["expected_response"] == fixture["expected_response"]
    assert record["query"] == fixture["query"]
    assert record["user_reviewed_response"] is True
    assert record["explicit_user_elevation_approval"] is True
    assert record["user_approved_at"] == "2026-12-05"
    assert record["assistant_assessment_out_of_10"] == 9.2
    assert record["rating_out_of_10"] is None
    assert record["freeze_policy"] == "immutable_user_approved_gold_standard"
    assert record["runtime_transfer"] is False
    assert record["gold_star_capabilities"]["standalone_response_quality_exemplar"] is True
    assert record["gold_star_capabilities"]["exact_answer_authority"] is False
    assert record["gold_star_capabilities"]["active_quality_contributor"] is False
    assert record["gold_star_capabilities"]["deterministic_fallback_eligible"] is False
    assert record["expected_doorway"] is None
    assert record["doorway_status"] == "OBSERVED_UNVERIFIED_NOT_APPROVED"
    assert record["observed_doorway_title"] == "Glyph of Soul Exchange: Overflow vs. Extraction"
    assert record["provenance"]["doorway_verification"]["url"] is None
    assert record["numbering_status"] == "UNASSIGNED"
    assert record["numbering_unassigned_reason_code"] == "NO_SERIAL_ALLOCATION_REQUESTED"
    assert fixture["expected_response"].startswith("A steward can decide what to preserve, change, or relinquish")
    assert "Am I overflowing or extracting?" in fixture["expected_response"]
    assert "gradual phase-out or an immediate cessation" in fixture["expected_response"]

    approved = [item for item in registry["records"] if item["status"] == "USER_APPROVED_GOLD_STANDARD"]
    assert registry["integrity_audit"]["approved_gold_star_count"] == len(approved)
    assert registry["integrity_audit"]["registry_record_count"] == len(registry["records"])
    assert registry["integrity_audit"]["approved_gold_star_count"] == len(approved)
    assert registry["integrity_audit"]["registry_record_count"] == len(registry["records"])
