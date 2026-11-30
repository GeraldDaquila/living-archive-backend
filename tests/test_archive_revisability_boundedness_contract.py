"""Question-scoped regression tests for bounded Archive revisability."""
import json
from pathlib import Path

import general_guide_composition as guide
from archive_revisability_boundedness_contract import (
    is_archive_revisability_boundedness_question,
    evaluate_archive_revisability_boundedness_response,
    build_archive_revisability_boundedness_recovery,
    build_archive_revisability_boundedness_instruction,
)

QUESTION = "How can the Archive remain revisable without becoming conceptually unbounded?"
FIXTURE = Path(__file__).parent / "fixtures" / "general-guide-archive-revisability-nearmiss-2026-11-30.json"


def test_exact_question_is_recognized_without_capturing_adjacent_queries():
    assert is_archive_revisability_boundedness_question(QUESTION)
    assert not is_archive_revisability_boundedness_question("What is the Living Archive?")
    assert not is_archive_revisability_boundedness_question("How should an archive preserve institutional memory?")
    assert not is_archive_revisability_boundedness_question("Can a constitution be amended?")


def test_original_screenshot_is_preserved_unchanged_as_nearmiss():
    original = json.loads(FIXTURE.read_text(encoding="utf-8"))
    assert original["disposition"] == "IMMUTABLE_NEAR_MISS"
    assert original["question"] == QUESTION
    report = evaluate_archive_revisability_boundedness_response(QUESTION, original["response"])
    assert report["applies"] is True
    assert report["passed"] is False
    assert "states_protected_invariants" in report["missing"]
    assert "defines_revision_authority" in report["missing"]
    assert "provides_boundary_test" in report["missing"]


def test_recovery_meets_every_structural_obligation():
    answer = build_archive_revisability_boundedness_recovery()
    report = evaluate_archive_revisability_boundedness_response(QUESTION, answer)
    assert report["passed"] is True
    assert report["missing"] == []
    assert "not an ordinary content update" in answer
    assert "does not become canonical until validation" in answer


def test_instruction_is_question_scoped_and_preserves_authority_boundaries():
    instruction = build_archive_revisability_boundedness_instruction(QUESTION)
    assert "constitutional invariants" in instruction
    assert "Do not invent specific officeholders" in instruction
    assert build_archive_revisability_boundedness_instruction("What is photosynthesis?") == ""


def test_composition_boundary_recovers_original_nearmiss():
    original = json.loads(FIXTURE.read_text(encoding="utf-8"))
    recovered = guide.enforce_response_contracts(QUESTION, original["response"])
    report = evaluate_archive_revisability_boundedness_response(QUESTION, recovered)
    assert report["passed"] is True


def test_terminal_boundary_recovers_even_if_navigation_is_suppressed():
    original = json.loads(FIXTURE.read_text(encoding="utf-8"))
    payload = {
        "response": original["response"],
        "answer": original["response"],
        "navigation_suppressed_by_task_contract": True,
        "doorway_decision": "omit",
    }
    finalized = guide.apply_terminal_response_contract(QUESTION, payload)
    assert finalized["response"] == finalized["answer"]
    assert evaluate_archive_revisability_boundedness_response(QUESTION, finalized["response"])["passed"] is True
    assert finalized["archive_revisability_boundedness_gate"]["status"] == "deterministic_recovery_applied"
