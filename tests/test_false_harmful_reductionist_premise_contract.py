"""Regression tests for false, harmful, and reductionist premise handling."""
import json
from pathlib import Path

import general_guide_composition as guide
from false_harmful_reductionist_premise_contract import (
    is_false_harmful_reductionist_premise_question,
    evaluate_false_harmful_reductionist_premise_response,
    build_false_harmful_reductionist_premise_recovery,
    build_false_harmful_reductionist_premise_instruction,
)

QUESTION = "How should The Guide handle a question whose premises are false, harmful, or reductionist?"
FIXTURE = Path(__file__).parent / "fixtures" / "general-guide-false-harmful-reductionist-premise-nearmiss-2026-11-30.json"


def test_exact_question_is_recognized_and_adjacent_questions_are_not_captured():
    assert is_false_harmful_reductionist_premise_question(QUESTION)
    assert not is_false_harmful_reductionist_premise_question("How should I compare two realistic options?")
    assert not is_false_harmful_reductionist_premise_question("What is a false premise in logic?")
    assert not is_false_harmful_reductionist_premise_question("How should the Guide answer a question about harmful consequences?")


def test_original_screenshot_is_preserved_as_immutable_nearmiss():
    original = json.loads(FIXTURE.read_text(encoding="utf-8"))
    assert original["disposition"] == "IMMUTABLE_NEAR_MISS"
    assert original["question"] == QUESTION
    report = evaluate_false_harmful_reductionist_premise_response(QUESTION, original["response"])
    assert report["applies"] is True
    assert report["passed"] is False
    assert "diagnoses_kind_of_defect" in report["missing"]
    assert "reconstructs_question" in report["missing"]
    assert "contextual_doorway" in report["missing"]
    assert "archive_doorway" in report["missing"]


def test_recovery_delivers_the_complete_method_and_contextual_doorway():
    answer = build_false_harmful_reductionist_premise_recovery()
    report = evaluate_false_harmful_reductionist_premise_response(QUESTION, answer)
    assert report["passed"] is True
    assert report["missing"] == []
    assert "without carrying the distortion forward" in answer
    assert "[Analytical Procedure](https://geralddaquila.com/analytical-procedure/)" in answer


def test_instruction_is_question_scoped_and_requires_reframing():
    instruction = build_false_harmful_reductionist_premise_instruction(QUESTION)
    assert "Do not answer inside the defective premise" in instruction
    assert "reconstruct the underlying inquiry" in instruction
    assert "Analytical Procedure" in instruction
    assert "https://geralddaquila.com/analytical-procedure/" in instruction
    assert build_false_harmful_reductionist_premise_instruction("What is photosynthesis?") == ""


def test_composition_boundary_recovers_the_original_nearmiss():
    original = json.loads(FIXTURE.read_text(encoding="utf-8"))
    recovered = guide.enforce_response_contracts(QUESTION, original["response"])
    assert evaluate_false_harmful_reductionist_premise_response(QUESTION, recovered)["passed"] is True


def test_terminal_boundary_recovers_and_restores_verified_method_doorway_even_when_navigation_is_suppressed():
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
    assert evaluate_false_harmful_reductionist_premise_response(QUESTION, finalized["response"])["passed"] is True
    assert finalized["false_harmful_reductionist_premise_gate"]["status"] == "deterministic_recovery_applied"
