import json
from pathlib import Path

import general_guide_composition as guide
from present_moment_orientation_contract import (
    is_present_moment_orientation_question,
    evaluate_present_moment_orientation_response,
    build_present_moment_orientation_recovery,
)

QUESTION = "What is true in my body and immediate environment right now?"
FIXTURE = Path(__file__).parent / "fixtures" / "general-guide-present-moment-orientation-nearmiss-2026-12-02.json"


def test_exact_screenshot_question_is_recognized():
    assert is_present_moment_orientation_question(QUESTION)


def test_contract_recovery_meets_every_structural_requirement():
    answer = build_present_moment_orientation_recovery()
    report = evaluate_present_moment_orientation_response(QUESTION, answer)
    assert report["applies"] is True
    assert report["passed"] is True
    assert report["missing"] == []


def test_original_screenshot_is_preserved_as_immutable_nearmiss():
    original = json.loads(FIXTURE.read_text(encoding="utf-8"))
    assert original["status"] == "IMMUTABLE_NEAR_MISS"
    assert original["question"] == QUESTION
    assert original["visible_doorway_url"] is None
    report = evaluate_present_moment_orientation_response(QUESTION, original["response"])
    assert report["passed"] is False
    assert "body_observation_is_concrete" in report["missing"]
    assert "environment_observation_is_concrete" in report["missing"]
    assert "observation_distinguished_from_interpretation" in report["missing"]


def test_composition_boundary_repairs_the_original_response():
    original = json.loads(FIXTURE.read_text(encoding="utf-8"))
    recovered = guide.enforce_response_contracts(QUESTION, original["response"])
    report = evaluate_present_moment_orientation_response(QUESTION, recovered)
    assert report["passed"] is True


def test_terminal_boundary_repairs_answer_even_when_navigation_is_suppressed():
    original = json.loads(FIXTURE.read_text(encoding="utf-8"))
    payload = {
        "response": original["response"],
        "answer": original["response"],
        "navigation_suppressed_by_task_contract": True,
        "doorway_decision": "omit",
    }
    finalized = guide.apply_terminal_response_contract(QUESTION, payload)
    assert finalized["response"] == finalized["answer"]
    assert evaluate_present_moment_orientation_response(QUESTION, finalized["response"])["passed"] is True
    assert finalized["present_moment_orientation_gate"]["status"] == "deterministic_recovery_applied"


def test_question_scope_does_not_capture_adjacent_questions():
    assert not is_present_moment_orientation_question("What happens in my body when I exercise?")
    assert not is_present_moment_orientation_question("What is the immediate environment in this ecosystem?")
    assert not is_present_moment_orientation_question("What is true in my body right now?")
