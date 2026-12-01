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
    description = " ".join(
        str(transfer_map.get(key, "")) for key in ("title", "purpose", "description", "authority")
    ).casefold()
    serialized = json.dumps(transfer_map, ensure_ascii=False).casefold()

    assert "not an authorization" in serialized or "observational" in description
