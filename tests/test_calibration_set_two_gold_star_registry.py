"""Registry integrity tests for the seven structurally repaired calibration exemplars."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / "docs/qa/gold_standard_registry.json"
FIXTURE = ROOT / "tests/fixtures/general-guide-calibration-set-two-gold-stars-2026-12-25.json"


def test_all_seven_calibration_set_two_records_are_approved_and_bounded():
    registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
    fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))
    by_id = {record["benchmark_id"]: record for record in registry["records"]}
    assert len(fixture["records"]) == 7
    for expected in fixture["records"]:
        record = by_id[expected["benchmark_id"]]
        assert record["status"] == "USER_APPROVED_GOLD_STANDARD"
        assert record["query"] == expected["query"]
        assert record["expected_response"] == expected["expected_response"]
        assert record["runtime_transfer"] is False
        caps = record["gold_star_capabilities"]
        assert caps["generation_class"] == "user_approved_response_quality_exemplar"
        assert caps["standalone_response_quality_exemplar"] is True
        assert caps["active_quality_contributor"] is False
        assert caps["exact_answer_authority"] is False
        assert caps["deterministic_fallback_eligible"] is False
        assert caps["verbatim_cross_question_transfer"] is False
        assert record["numbering_status"] == "UNASSIGNED"
        assert record["provenance"]["screenshot_sha256"] == expected["screenshot_sha256"]


def test_registry_audit_totals_reconcile_after_seven_admissions():
    registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
    approved = [r for r in registry["records"] if r["status"] == "USER_APPROVED_GOLD_STANDARD"]
    active = [r for r in approved if r.get("runtime_transfer") is True]
    assert len(registry["records"]) == 305
    assert len(approved) == 263
    assert len(active) == 148
    assert registry["record_count"] == len(registry["records"])
    for key in ("integrity", "integrity_audit", "audit"):
        summary = registry[key]
        assert summary["registry_record_count"] == len(registry["records"])
        assert summary["approved_gold_star_count"] == len(approved)
        assert summary["active_runtime_contributor_count"] == len(active)
        assert summary["unassigned_approved_gold_star_count"] == 223
