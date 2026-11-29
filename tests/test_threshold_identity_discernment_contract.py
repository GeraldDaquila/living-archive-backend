"""Regression tests for threshold and former-identity discernment."""
import json
from pathlib import Path

from threshold_identity_discernment_contract import (
    is_threshold_identity_question,
    evaluate_threshold_identity_response,
    build_threshold_identity_recovery,
)

FIXTURES = Path(__file__).parent / "fixtures"
NEARMISS = json.loads((FIXTURES / "general-guide-threshold-former-identity-nearmiss-2026-11-30.json").read_text(encoding="utf-8"))
CANDIDATE = json.loads((FIXTURES / "general-guide-threshold-former-identity-2026-11-30-candidate.json").read_text(encoding="utf-8"))


def test_exact_question_is_recognized_narrowly():
    assert is_threshold_identity_question(NEARMISS["question"])
    assert not is_threshold_identity_question("What threshold should our organization use for a release?")
    assert not is_threshold_identity_question("How do I change my habits without discussing identity?")


def test_original_response_is_preserved_and_fails_required_distinctions():
    assert NEARMISS["disposition"] == "IMMUTABLE_NEAR_MISS"
    report = evaluate_threshold_identity_response(NEARMISS["question"], NEARMISS["observed_response"])
    assert report["applies"] is True
    assert report["passed"] is False
    assert "alternative_explanations_included" in report["missing"]
    assert "discernment_framework_delivered" in report["missing"]
    assert "reversible_observation_process" in report["missing"]


def test_candidate_response_passes_all_structural_gates():
    report = evaluate_threshold_identity_response(CANDIDATE["query"], CANDIDATE["expected_response"])
    assert report["applies"] is True
    assert report["passed"] is True, report["missing"]
    assert report["missing"] == []
    assert CANDIDATE["status"] == "CANDIDATE"
    assert CANDIDATE["expected_doorway"] is None


def test_overconfident_identity_assignment_fails():
    bad = "Your threshold is obvious: you must release your former self because your survival identity is over."
    report = evaluate_threshold_identity_response(NEARMISS["question"], bad)
    assert report["passed"] is False
    assert "uncertainty_and_no_private_claim" in report["missing"]
    assert "alternative_explanations_included" in report["missing"]
    assert "no_false_urgency_or_coercion" in report["missing"]


def test_fatigue_and_grief_are_not_mistaken_for_proof_of_transformation():
    bad = "You are exhausted and grieving, so your old identity is finished. You must release it now."
    report = evaluate_threshold_identity_response(NEARMISS["question"], bad)
    assert report["passed"] is False
    assert "uncertainty_and_no_private_claim" in report["missing"]
    assert "discernment_framework_delivered" in report["missing"]


def test_question_family_does_not_capture_generic_transition_queries():
    assert not is_threshold_identity_question("What threshold is our team approaching?")
    assert not is_threshold_identity_question("How do I grieve a former colleague?")
