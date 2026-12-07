"""Contract tests for canonical Gold Star runtime contribution authority."""
import json
from pathlib import Path

from gold_star_inventory import derive_gold_star_inventory

ROOT = Path(__file__).resolve().parents[1]
QA = ROOT / "docs" / "qa"
ACTIVE_AUTHORIZATION = "OWNER_AUTHORIZED_BOUNDED_STRUCTURAL_CONTRIBUTION"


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


def test_response_quality_exemplars_use_record_level_bounded_runtime_authority():
    registry = _load(QA / "gold_standard_registry.json")
    review = _load(QA / "gold_star_qualitative_transfer_review.json")
    reviews = {item["benchmark_id"]: item for item in review["entries"]}
    exemplars = [
        record for record in registry["records"]
        if record.get("status") == "USER_APPROVED_GOLD_STANDARD"
        and (record.get("gold_star_capabilities") or {}).get("generation_class")
        == "user_approved_response_quality_exemplar"
    ]

    assert len(exemplars) == 100
    activated = [
        record for record in exemplars
        if record.get("runtime_contribution_authorization", {}).get("status")
        == ACTIVE_AUTHORIZATION
    ]
    assert len(activated) == 59
    assert sum(record["runtime_transfer"] is True for record in exemplars) == 60

    for record in exemplars:
        authorization = record.get("runtime_contribution_authorization")
        review_entry = reviews.get(record["benchmark_id"])
        if authorization:
            assert authorization["status"] == ACTIVE_AUTHORIZATION
            assert record["runtime_transfer"] is True
            assert record["gold_star_capabilities"]["active_quality_contributor"] is True
            assert review_entry["activation"] == "active_quality_contributor"
            assert review_entry["transfer_mode"] == "bounded_structural_guidance_only"
            assert review_entry["answer_content_transfer"] is False
            assert review_entry["doorway_transfer"] is False
            assert review_entry["deterministic_fallback_eligible"] is False
            assert authorization["answer_content_transfer"] is False
            assert authorization["doorway_transfer"] is False
            assert authorization["deterministic_fallback_eligible"] is False
            assert record["gold_star_capabilities"]["deterministic_fallback_eligible"] is False
        elif record["runtime_transfer"] is True:
            assert review_entry is not None
            assert record["gold_star_capabilities"]["active_quality_contributor"] is True
        else:
            assert record["gold_star_capabilities"]["active_quality_contributor"] is False
            assert review_entry is None


def test_newly_activated_cohort_has_source_backed_user_approval_and_complete_review():
    registry = _load(QA / "gold_standard_registry.json")
    review = _load(QA / "gold_star_qualitative_transfer_review.json")
    reviews = {item["benchmark_id"]: item for item in review["entries"]}
    activated = [
        record for record in registry["records"]
        if record.get("runtime_contribution_authorization", {}).get("status")
        == ACTIVE_AUTHORIZATION
    ]

    assert len(activated) == 59
    for record in activated:
        assert record["status"] == "USER_APPROVED_GOLD_STANDARD"
        assert record["explicit_user_elevation_approval"] is True
        assert record["runtime_contribution_authorization"]["authorized_at"] == "2026-12-07"
        entry = reviews[record["benchmark_id"]]
        assert entry["reasoning_family"]
        assert entry["transferable_discipline"]
        assert entry["qualifying_context"]
        assert entry["abstention_boundary"]


def test_non_cohort_exact_only_and_superseded_records_keep_prior_runtime_boundary():
    registry = _load(QA / "gold_standard_registry.json")
    records = {record["benchmark_id"]: record for record in registry["records"]}
    exact_only = records["general-guide-public-predictive-systems-constitutional-human-stewardship-gold-star-successor-2026-11-17"]
    superseded = records["gs-2026-11-13-04-migrated-canonical-ledger"]
    assert exact_only["runtime_transfer"] is False
    assert exact_only["gold_star_capabilities"]["active_quality_contributor"] is False
    assert "runtime_contribution_authorization" not in exact_only
    assert superseded["runtime_transfer"] is False
    assert superseded["gold_star_capabilities"]["active_quality_contributor"] is False
    assert "runtime_contribution_authorization" not in superseded
