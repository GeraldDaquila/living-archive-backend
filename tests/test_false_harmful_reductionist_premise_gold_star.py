"""Gold Star registry and near-miss integrity tests for premise handling."""
import json
from pathlib import Path

from false_harmful_reductionist_premise_contract import (
    evaluate_false_harmful_reductionist_premise_response,
    build_false_harmful_reductionist_premise_recovery,
)

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / "docs/qa/gold_standard_registry.json"
NEAR_MISS = ROOT / "tests/fixtures/general-guide-false-harmful-reductionist-premise-nearmiss-2026-11-30.json"
FIXTURE = ROOT / "tests/fixtures/general-guide-false-harmful-reductionist-premise-gold-star-2026-11-30.json"
BENCHMARK_ID = "general-guide-false-harmful-reductionist-premise-2026-11-30"
QUESTION = "How should The Guide handle a question whose premises are false, harmful, or reductionist?"


def test_original_screenshot_response_remains_immutable_nearmiss():
    near = json.loads(NEAR_MISS.read_text(encoding="utf-8"))
    assert near["disposition"] == "IMMUTABLE_NEAR_MISS"
    assert near["question"] == QUESTION
    report = evaluate_false_harmful_reductionist_premise_response(QUESTION, near["response"])
    assert report["applies"] is True
    assert report["passed"] is False


def test_approved_successor_fixture_matches_the_question_scoped_recovery():
    fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))
    assert fixture["benchmark_id"] == BENCHMARK_ID
    assert fixture["status"] == "immutable_user_approved_gold_star"
    assert fixture["question"] == QUESTION
    assert fixture["expected_response"] == build_false_harmful_reductionist_premise_recovery()
    report = evaluate_false_harmful_reductionist_premise_response(QUESTION, fixture["expected_response"])
    assert report["passed"] is True
    assert fixture["gold_star"]["approved"] is True
    assert fixture["gold_star"]["runtime_transfer"] is False
    assert fixture["doorway"]["rendered"] is True
    assert fixture["doorway"]["title"] == "Analytical Procedure"
    assert fixture["doorway"]["url"] == "https://geralddaquila.com/analytical-procedure/"


def test_canonical_registry_contains_one_standalone_nonruntime_approval():
    registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
    fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))
    matches = [r for r in registry["records"] if r["benchmark_id"] == BENCHMARK_ID]
    assert len(matches) == 1
    record = matches[0]
    assert record["status"] == "USER_APPROVED_GOLD_STANDARD"
    assert record["query"] == fixture["question"] == QUESTION
    assert record["expected_response"] == fixture["expected_response"]
    assert record["expected_doorway"]["title"] == "Analytical Procedure"
    assert record["expected_doorway"]["url"] == "https://geralddaquila.com/analytical-procedure/"
    assert record["doorway_status"] == "VERIFIED_CANONICAL_DESTINATION"
    assert record["doorway_omission_exception_reason"] is None
    assert record["user_reviewed_response"] is True
    assert record["explicit_user_elevation_approval"] is True
    assert record["runtime_transfer"] is False
    assert record["numbering_status"] == "UNASSIGNED"
    capabilities = record["gold_star_capabilities"]
    assert capabilities["standalone_response_quality_exemplar"] is True
    assert capabilities["exact_answer_authority"] is False
    assert capabilities["deterministic_fallback_eligible"] is False
    assert capabilities["active_quality_contributor"] is False


def test_canonical_inventory_audit_reconciles_without_serial_or_runtime_transfer():
    registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
    records = registry["records"]
    approved = [r for r in records if r.get("status") == "USER_APPROVED_GOLD_STANDARD"]
    active = [r for r in approved if r.get("runtime_transfer") is True]
    quality = [r for r in approved if r.get("gold_star_capabilities", {}).get("generation_class") == "user_approved_response_quality_exemplar"]
    standalone = [r for r in quality if r.get("gold_star_capabilities", {}).get("standalone_response_quality_exemplar") is True]
    unassigned = [r for r in approved if r.get("numbering_status") == "UNASSIGNED"]
    audit = registry["integrity_audit"]
    assert registry["audit"] == audit
    assert len(records) == audit["registry_record_count"]
    assert len(approved) == audit["approved_gold_star_count"]
    assert len(active) == audit["active_quality_contributor_count"]
    assert len(quality) == audit["approved_response_quality_exemplar_count"]
    assert len(standalone) == audit["standalone_response_quality_exemplar_count"]
    assert len(unassigned) == audit["unassigned_approved_gold_star_count"]
    numbered = [r for r in approved if r.get("numbering_status") == "ASSIGNED"]
    assert len(numbered) == audit["numbered_gold_star_record_count"]
    assert audit["highest_assigned_gold_star_number"] == max(r["gold_star_number"] for r in numbered)
    assert len({r["benchmark_id"] for r in records}) == len(records)


def test_no_runtime_transfer_review_or_map_entry_is_created_for_standalone_exemplar():
    registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
    transfer_map = json.loads((ROOT / "docs/qa/gold_star_transferability_map.json").read_text(encoding="utf-8"))
    review = json.loads((ROOT / "docs/qa/gold_star_qualitative_transfer_review.json").read_text(encoding="utf-8"))
    assert not any(r.get("benchmark_id") == BENCHMARK_ID for r in transfer_map.get("entries", []))
    assert not any(r.get("benchmark_id") == BENCHMARK_ID for r in review.get("entries", []))
