"""Admission and source-boundary regression for the Dec 25 accountability Gold Stars."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import gold_star_lessons as lessons


BATCH_IDS = (
    "general-guide-nonprofit-accountability-protocol-20-person-2026-12-25",
    "general-guide-leadership-disagreement-affected-people-final-authority-2026-12-25",
    "general-guide-repeated-accountability-noncompliance-enforcement-2026-12-25",
    "general-guide-protecting-dissent-from-leadership-retaliation-2026-12-25",
    "general-guide-measuring-accountability-effectiveness-2026-12-25",
    "general-guide-living-archive-accountability-source-grounding-2026-12-25",
    "general-guide-30-day-accountability-framework-small-organization-2026-12-25",
)


def _canonical_packets():
    root = Path(__file__).resolve().parents[1] / "docs" / "qa"
    registry = json.loads((root / "gold_standard_registry.json").read_text(encoding="utf-8"))
    review = json.loads((root / "gold_star_qualitative_transfer_review.json").read_text(encoding="utf-8"))
    return registry, review


def test_dec25_accountability_batch_has_seven_distinct_reviewed_admissions():
    registry, review = _canonical_packets()
    records = {item["benchmark_id"]: item for item in registry["records"]}
    reviews = {item["benchmark_id"]: item for item in review["entries"]}

    assert len(BATCH_IDS) == 7
    assert len(set(BATCH_IDS)) == 7
    for benchmark_id in BATCH_IDS:
        record = records[benchmark_id]
        lesson = reviews[benchmark_id]
        assert record["status"] == "USER_APPROVED_GOLD_STANDARD"
        assert record["user_reviewed_response"] is True
        assert record["explicit_user_elevation_approval"] is True
        assert record["elevation_approval_evidence"]
        assert record["quality_adjudication"]["status"] == "PASS_GOLD_STAR_QUALITY_REVIEW"
        assert record["runtime_transfer"] is True
        assert record["gold_star_capabilities"]["active_quality_contributor"] is True
        assert record["gold_star_capabilities"]["exact_answer_authority"] is False
        assert record["gold_star_capabilities"]["deterministic_fallback_eligible"] is False
        assert record["gold_star_capabilities"]["bounded_same_theme_family_transfer"] is True
        assert record["expected_response"]
        assert record["expected_doorway"] is None
        assert record["doorway_status"] == "OBSERVED_UNVERIFIED_NOT_APPROVED"
        assert lesson["activation"] == "active_quality_contributor"
        assert lesson["transfer_mode"] == "STRUCTURAL_DISCIPLINE_AND_QUALITY_FLOOR_ONLY"
        assert lesson["transferable_discipline"]
        assert lesson["abstention_boundary"]
        assert record["quality_adjudication"]["question_sha256"] == hashlib.sha256(
            record["query"].encode("utf-8")
        ).hexdigest()
        assert record["quality_adjudication"]["response_sha256"] == hashlib.sha256(
            record["expected_response"].encode("utf-8")
        ).hexdigest()


def test_all_seven_are_loaded_as_structural_guidance_and_never_as_deterministic_fallback():
    registry, _ = _canonical_packets()
    records = {
        item["benchmark_id"]: item
        for item in registry["records"]
        if item["benchmark_id"] in BATCH_IDS
    }
    loaded_ids = {item["id"] for item in lessons._LESSONS}
    assert set(BATCH_IDS).issubset(loaded_ids)
    for benchmark_id in BATCH_IDS:
        record = records[benchmark_id]
        contribution = lessons.active_quality_contribution(record["query"])
        assert contribution is not None
        assert contribution["benchmark_id"] == benchmark_id
        assert contribution["authority_mode"] == "structural_guidance_only"
        assert "expected_response" not in contribution
        assert "doorway" not in contribution
        assert lessons.deterministic_fallback_contribution(record["query"]) is None


def test_living_archive_source_grounding_is_verified_at_article_level_not_promoted_to_t4_authority():
    registry, _ = _canonical_packets()
    record = next(
        item for item in registry["records"]
        if item["benchmark_id"] == BATCH_IDS[5]
    )
    source = record["provenance"]["source_verification"]
    assert source["status"] == "VERIFIED_PUBLISHED_LIVING_ARCHIVE_ARTICLE"
    assert source["title"] == "Community Accountability Systems"
    assert source["canonical_url"] == (
        "https://geralddaquila.com/2026/12/14/community-accountability-systems/"
    )
    assert source["wordpress_post_id"] == 52630
    assert "not a T4 Codex" in source["authority_boundary"]
    assert "No T4 constitutional first-principle claim" in source["authority_boundary"]


def test_canonical_registry_and_transfer_review_reconcile_after_batch_admission():
    registry, review = _canonical_packets()
    lessons.validate_learning_integrity(registry["records"], review["entries"])
    lessons.validate_numbering_integrity(
        registry["records"],
        registry.get("numbering_gap_register"),
        registry.get("numbering_policy"),
    )
    approved = [
        item for item in registry["records"]
        if item.get("status") == "USER_APPROVED_GOLD_STANDARD"
    ]
    runtime = [item for item in approved if item.get("runtime_transfer") is True]
    assert registry["integrity"]["approved_gold_star_count"] == len(approved)
    assert registry["integrity"]["active_runtime_contributor_count"] == len(runtime)
    assert registry["integrity"]["registry_record_count"] == len(registry["records"])
