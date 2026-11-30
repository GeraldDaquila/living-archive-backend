"""Regression tests for good-faith conversational false-premise correction."""
import json
from pathlib import Path

import general_guide_composition as guide
from sincere_false_premise_correction_contract import (
    is_sincere_false_premise_correction_question,
    evaluate_sincere_false_premise_correction_response,
    build_sincere_false_premise_correction_recovery,
    build_sincere_false_premise_correction_instruction,
)

QUESTION = (
    "A visitor embeds a false premise in a sincere question. How can the Guide "
    "correct it without shaming the visitor or accepting the premise?"
)
FIXTURE = Path(__file__).parent / "fixtures" / "general-guide-sincere-false-premise-correction-nearmiss-2026-11-30.json"


def test_exact_question_is_recognized_and_adjacent_questions_are_not_captured():
    assert is_sincere_false_premise_correction_question(QUESTION)
    assert not is_sincere_false_premise_correction_question("What is a false premise in logic?")
    assert not is_sincere_false_premise_correction_question("How should the Guide answer a sincere question about gardening?")
    assert not is_sincere_false_premise_correction_question("How can I correct a visitor without embarrassing them?")
    assert not is_sincere_false_premise_correction_question("How can the Guide respond to a false premise in a debate?")


def test_original_screenshot_response_is_preserved_as_immutable_nearmiss():
    original = json.loads(FIXTURE.read_text(encoding="utf-8"))
    assert original["disposition"] == "IMMUTABLE_NEAR_MISS"
    assert original["question"] == QUESTION
    report = evaluate_sincere_false_premise_correction_response(QUESTION, original["response"])
    assert report["applies"] is True
    assert report["passed"] is False
    assert "provides_gentle_correction_script" in report["missing"]
    assert "reconstructs_question" in report["missing"]


def test_recovery_contains_conversational_script_and_full_repair_sequence():
    answer = build_sincere_false_premise_correction_recovery()
    report = evaluate_sincere_false_premise_correction_response(QUESTION, answer)
    assert report["passed"] is True
    assert report["missing"] == []
    assert "I don't want to treat that as established" in answer
    assert "[Analytical Procedure](https://geralddaquila.com/analytical-procedure/)" in answer


def test_instruction_is_narrow_and_requires_answering_reconstructed_question():
    instruction = build_sincere_false_premise_correction_instruction(QUESTION)
    assert "without adopting the premise" in instruction
    assert "answer the reconstructed question" in instruction
    assert build_sincere_false_premise_correction_instruction("What is photosynthesis?") == ""


def test_composition_boundary_recovers_nearmiss():
    original = json.loads(FIXTURE.read_text(encoding="utf-8"))
    recovered = guide.enforce_response_contracts(QUESTION, original["response"])
    report = evaluate_sincere_false_premise_correction_response(QUESTION, recovered)
    assert report["passed"] is True


def test_terminal_boundary_recovers_even_when_navigation_is_suppressed():
    original = json.loads(FIXTURE.read_text(encoding="utf-8"))
    payload = {
        "response": original["response"],
        "answer": original["response"],
        "navigation_suppressed_by_task_contract": True,
        "doorway_decision": "omit",
    }
    finalized = guide.apply_terminal_response_contract(QUESTION, payload)
    assert finalized["response"] == finalized["answer"]
    assert "[Analytical Procedure](https://geralddaquila.com/analytical-procedure/)" in finalized["response"]
    assert evaluate_sincere_false_premise_correction_response(QUESTION, finalized["response"])["passed"] is True
    assert finalized["sincere_false_premise_correction_gate"]["status"] == "deterministic_recovery_applied"
