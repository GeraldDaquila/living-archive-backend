"""Derived inventory contract tests for the canonical Gold Star corpus."""
import json
from pathlib import Path

from gold_star_inventory import derive_gold_star_inventory

ROOT = Path(__file__).resolve().parents[1]
QA = ROOT / "docs" / "qa"


def _load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def test_gold_star_inventory_is_derived_from_canonical_records():
    registry = _load(QA / "gold_standard_registry.json")
    review = _load(QA / "gold_star_qualitative_transfer_review.json")
    transfer_map = _load(QA / "gold_star_transferability_map.json")

    inventory = derive_gold_star_inventory(registry, review, transfer_map)
    records = registry["records"]
    approved = [r for r in records if r.get("status") == "USER_APPROVED_GOLD_STANDARD"]

    assert inventory["benchmark_count"] == len(records)
    assert inventory["approved_gold_star_count"] == len(approved)
    assert inventory["active_runtime_gold_star_count"] == sum(
        r.get("runtime_transfer") is True for r in approved
    )
    assert inventory["approved_response_quality_exemplar_count"] == sum(
        (r.get("gold_star_capabilities") or {}).get("generation_class")
        == "user_approved_response_quality_exemplar"
        for r in approved
    )
    assert inventory["pending_approval_evidence_count"] == sum(
        r.get("status") == "RECOVERED_HISTORICAL_RESPONSE_PENDING_APPROVAL_EVIDENCE"
        for r in records
    )
    assert inventory["numbered_gold_star_count"] + inventory[
        "unassigned_approved_gold_star_count"
    ] == inventory["approved_gold_star_count"]


def test_canonical_inventory_has_unique_nonempty_record_ids():
    registry = _load(QA / "gold_standard_registry.json")
    inventory = derive_gold_star_inventory(registry)

    assert inventory["duplicate_or_missing_benchmark_ids"] == []


def test_every_active_structural_lesson_has_exactly_one_qualitative_review():
    registry = _load(QA / "gold_standard_registry.json")
    review = _load(QA / "gold_star_qualitative_transfer_review.json")
    inventory = derive_gold_star_inventory(registry, review)

    assert inventory["qualitative_review_missing_ids"] == []
    assert inventory["qualitative_review_orphan_ids"] == []
    assert inventory["qualitative_review_duplicate_ids"] == []


def test_transferability_map_is_observational_and_never_authorizes_lessons():
    transfer_map = _load(QA / "gold_star_transferability_map.json")
    purpose = str(transfer_map.get("purpose", "")).casefold()

    assert "observational" in purpose
    assert "does not authorize visitor-facing reuse" in purpose


def test_canonical_runtime_authority_and_qualitative_review_reconcile_exactly():
    registry = _load(QA / "gold_standard_registry.json")
    review = _load(QA / "gold_star_qualitative_transfer_review.json")
    approved_active = {
        record["benchmark_id"] for record in registry["records"]
        if record.get("status") == "USER_APPROVED_GOLD_STANDARD"
        and record.get("runtime_transfer") is True
    }
    review_ids = [entry["benchmark_id"] for entry in review["entries"]]
    assert len(review_ids) == len(approved_active)
    assert len(set(review_ids)) == len(approved_active)
    assert set(review_ids) == approved_active
    for entry in review["entries"]:
        record = next(item for item in registry["records"] if item["benchmark_id"] == entry["benchmark_id"])
        assert record["runtime_transfer"] is True
        assert record["gold_star_capabilities"]["active_quality_contributor"] is True
        assert record["status"] == "USER_APPROVED_GOLD_STANDARD"


def test_legacy_audit_drift_report_includes_all_three_registry_snapshots():
    registry = _load(QA / "gold_standard_registry.json")
    inventory = derive_gold_star_inventory(registry)
    drift = inventory["legacy_audit_metadata_drift"]

    for snapshot_name in ("integrity_audit", "audit", "integrity"):
        snapshot = registry[snapshot_name]
        assert f"{snapshot_name}.registry_record_count" in drift
        assert drift[f"{snapshot_name}.registry_record_count"] == {
            "stored": snapshot.get("registry_record_count"),
            "derived": len(registry["records"]),
        }
        assert f"{snapshot_name}.approved_gold_star_count" in drift
        assert drift[f"{snapshot_name}.approved_gold_star_count"]["derived"] == sum(
            record.get("status") == "USER_APPROVED_GOLD_STANDARD"
            for record in registry["records"]
        )
