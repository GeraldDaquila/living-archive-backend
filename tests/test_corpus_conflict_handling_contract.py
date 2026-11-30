"""Regression tests for question-scoped corpus-conflict handling."""
import json
from pathlib import Path

import general_guide_composition as guide
from corpus_conflict_handling_contract import (
    is_corpus_conflict_handling_question,
    evaluate_corpus_conflict_handling_response,
    build_corpus_conflict_handling_recovery,
    build_corpus_conflict_handling_instruction,
)
from identity_transition_discernment_contract import (
    evaluate_identity_transition_response,
    build_identity_transition_recovery,
    build_identity_transition_instruction,
)

ROOT = Path(__file__).resolve().parents[1]
QUESTION = "How should conflicting ideas within the corpus be handled?"
NEAR_MISS = ROOT / "tests/fixtures/corpus-conflict-handling-nearmiss-2026-11-30.json"


def test_original_screenshot_response_is_preserved_as_immutable_near_miss():
    fixture = json.loads(NEAR_MISS.read_text(encoding="utf-8"))
    assert fixture["disposition"] == "IMMUTABLE_NEAR_MISS"
    assert fixture["question"] == QUESTION
    report = evaluate_corpus_conflict_handling_response(QUESTION, fixture["response"])
    assert report["applies"] is True
    assert report["passed"] is False
    assert "preserve_original_claims_and_provenance" in report["missing"]
    assert "trace_evidence_and_uncertainty" in report["missing"]


def test_corrected_recovery_satisfies_every_structural_requirement():
    answer = build_corpus_conflict_handling_recovery()
    report = evaluate_corpus_conflict_handling_response(QUESTION, answer)
    assert report["passed"] is True
    assert report["missing"] == []


def test_question_scope_is_narrow_and_does_not_capture_adjacent_conflicts():
    assert is_corpus_conflict_handling_question(QUESTION)
    for question in (
        "How should a disagreement between two colleagues be handled?",
        "How do I resolve conflicting ideas for a design project?",
        "What is a contradiction in logic?",
        "How should conflicting information from news sources be evaluated?",
    ):
        assert not is_corpus_conflict_handling_question(question)


def test_instruction_is_question_scoped_and_requires_evidence_and_provenance():
    instruction = build_corpus_conflict_handling_instruction(QUESTION)
    assert "exact claims and source provenance" in instruction
    assert "counterevidence" in instruction
    assert build_corpus_conflict_handling_instruction("What is photosynthesis?") == ""


def test_specialist_contract_dispatches_through_existing_composition_gate():
    answer = build_corpus_conflict_handling_recovery()
    report = evaluate_identity_transition_response(QUESTION, answer)
    assert report["applies"] is True
    assert report["passed"] is True
    assert build_identity_transition_recovery() == answer
    assert "CORPUS-CONFLICT HANDLING" in build_identity_transition_instruction(QUESTION)


def test_composition_boundary_recovers_the_preserved_near_miss():
    fixture = json.loads(NEAR_MISS.read_text(encoding="utf-8"))
    recovered = guide.enforce_response_contracts(QUESTION, fixture["response"])
    assert evaluate_corpus_conflict_handling_response(QUESTION, recovered)["passed"] is True


def test_terminal_boundary_recovers_when_navigation_is_suppressed():
    fixture = json.loads(NEAR_MISS.read_text(encoding="utf-8"))
    payload = {
        "response": fixture["response"],
        "answer": fixture["response"],
        "navigation_suppressed_by_task_contract": True,
        "doorway_decision": "omit",
    }
    finalized = guide.apply_terminal_response_contract(QUESTION, payload)
    assert finalized["response"] == finalized["answer"]
    assert evaluate_corpus_conflict_handling_response(QUESTION, finalized["response"])["passed"] is True
    assert finalized["identity_transition_discernment_gate"]["status"] == "deterministic_recovery_applied"


def test_contract_does_not_rewrite_a_complete_response_or_unrelated_question():
    answer = build_corpus_conflict_handling_recovery()
    assert guide.enforce_response_contracts(QUESTION, answer) == answer
    unrelated = "How should conflicting ideas for a product design be handled?"
    assert guide.enforce_response_contracts(unrelated, "Keep the options visible and compare tradeoffs.") == "Keep the options visible and compare tradeoffs."
