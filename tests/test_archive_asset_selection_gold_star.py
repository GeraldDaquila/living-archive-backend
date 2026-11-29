import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / "docs/qa/gold_standard_registry.json"
FIXTURE = ROOT / "tests/fixtures/general-guide-archive-asset-selection-method-gold-star-2026-11-29.json"
NEAR_MISS = ROOT / "tests/fixtures/archive-asset-selection-nearmiss-2026-11-29.json"
REVIEW = ROOT / "docs/qa/gold_star_qualitative_transfer_review.json"
BENCHMARK_ID = "general-guide-archive-asset-selection-method-2026-11-29"


def test_live_archive_asset_selection_response_is_registered_as_standalone_gold_star():
    registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
    fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))
    near_miss = json.loads(NEAR_MISS.read_text(encoding="utf-8"))
    records = registry["records"]
    approved = [r for r in records if r.get("status") == "USER_APPROVED_GOLD_STANDARD"]
    active = [r for r in approved if r.get("runtime_transfer") is True]
    quality = [r for r in approved if r.get("gold_star_capabilities", {}).get("generation_class") == "user_approved_response_quality_exemplar"]
    standalone = [r for r in quality if r.get("gold_star_capabilities", {}).get("standalone_response_quality_exemplar") is True]
    numbered = [r for r in approved if isinstance(r.get("gold_star_number"), int)]
    unassigned = [r for r in approved if r.get("numbering_status") == "UNASSIGNED"]
    audit = registry["integrity_audit"]
    assert registry["audit"] == audit
    assert len({r["benchmark_id"] for r in records}) == len(records)
    assert len(records) == audit["registry_record_count"] == 217
    assert len(approved) == audit["approved_gold_star_count"] == 176
    assert len(active) == audit["active_quality_contributor_count"] == 139
    assert len(quality) == audit["approved_response_quality_exemplar_count"] == 35
    assert len(standalone) == 34
    assert len(numbered) == audit["numbered_gold_star_record_count"] == 39
    assert len(unassigned) == audit["unassigned_approved_gold_star_count"] == 137

    record = next(r for r in approved if r["benchmark_id"] == BENCHMARK_ID)
    assert record["query"] == fixture["question"]
    assert record["expected_response"] == fixture["expected_response"]
    assert record["expected_doorway"] is None
    assert record["doorway_status"] == "INTENTIONALLY_NONE_APPROVED"
    assert record["user_reviewed_response"] is True
    assert record["explicit_user_elevation_approval"] is True
    assert record["runtime_transfer"] is False
    assert record["numbering_status"] == "UNASSIGNED"
    capabilities = record["gold_star_capabilities"]
    assert capabilities["standalone_response_quality_exemplar"] is True
    assert capabilities["exact_answer_authority"] is False
    assert capabilities["deterministic_fallback_eligible"] is False
    assert capabilities["active_quality_contributor"] is False
    assert fixture["gold_star"]["approved"] is True
    assert fixture["gold_star"]["runtime_transfer"] is False

    # The original remains an immutable near-miss, not a superseded approval.
    assert near_miss["status"] == "immutable_near_miss"
    assert near_miss["gold_star"] is False
    assert near_miss["assessment"]["disposition"] == "near_miss"

    # Standalone exemplar approval must not silently enroll it in adaptive transfer.
    review = json.loads(REVIEW.read_text(encoding="utf-8"))
    assert not any(entry.get("benchmark_id") == BENCHMARK_ID for entry in review["entries"])
