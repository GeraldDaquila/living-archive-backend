import json
from pathlib import Path

import general_guide_composition as guide
from realization_to_action_contract import (
    VERSION,
    build_realization_to_action_instruction,
    build_realization_to_action_recovery,
    evaluate_realization_to_action_response,
    is_realization_to_action_question,
)


QUESTION = (
    "If I received a profound realization today, how would my behavior toward "
    "people, money, time, and truth visibly change tomorrow?"
)

FIXTURE = (
    Path(__file__).resolve().parent
    / "fixtures"
    / "general-guide-realization-to-action-nearmiss-2026-11-30.json"
)


def test_exact_screenshot_is_preserved_as_immutable_nearmiss_and_fails_structural_contract():
    fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))
    assert fixture["disposition"] == "IMMUTABLE_NEAR_MISS"
    assert fixture["question"] == QUESTION
    report = evaluate_realization_to_action_response(QUESTION, fixture["response"])
    assert report["applies"] is True
    assert report["passed"] is False
    assert "integrating_principle" in report["missing"]
    assert "next_day_experiment" in report["missing"]
    assert "observable_review" in report["missing"]


def test_recovery_integrates_four_domains_and_passes_every_check():
    recovery = build_realization_to_action_recovery()
    report = evaluate_realization_to_action_response(QUESTION, recovery)
    assert report["version"] == VERSION
    assert report["applies"] is True
    assert report["passed"] is True
    assert report["missing"] == []
    for term in ("people", "money", "time", "truth", "one shared rule", "day's end"):
        assert term in recovery.lower()


def test_contract_does_not_capture_adjacent_general_questions():
    assert not is_realization_to_action_question("What is a profound realization?")
    assert not is_realization_to_action_question(
        "How should I manage my behavior toward people, money, time, and truth?"
    )
    assert not is_realization_to_action_question(
        "What is the relationship between humility and spiritual maturity?"
    )
    assert evaluate_realization_to_action_response(
        "What is a profound realization?", "A realization is a new understanding."
    )["applies"] is False


def test_instruction_is_question_scoped_and_explicit_about_source_boundaries():
    instruction = build_realization_to_action_instruction(QUESTION)
    assert "one explicit decision principle" in instruction
    assert "not a diagnostic test" in instruction
    assert build_realization_to_action_instruction("What is photosynthesis?") == ""


def test_shared_composition_boundary_recovers_the_exact_nearmiss():
    fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))
    recovered = guide.enforce_response_contracts(QUESTION, fixture["response"])
    assert evaluate_realization_to_action_response(QUESTION, recovered)["passed"] is True


def test_terminal_boundary_recovers_even_when_navigation_is_suppressed():
    fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))
    payload = {
        "response": fixture["response"],
        "answer": fixture["response"],
        "navigation_suppressed_by_task_contract": True,
        "doorway_decision": "omit",
    }
    finalized = guide.apply_terminal_response_contract(QUESTION, payload)
    assert finalized["response"] == finalized["answer"]
    assert evaluate_realization_to_action_response(QUESTION, finalized["response"])["passed"] is True
    assert finalized["realization_to_action_gate"]["status"] == "deterministic_recovery_applied"


def test_valid_provider_answer_is_preserved_without_unnecessary_rewrite():
    recovery = build_realization_to_action_recovery()
    finalized = guide.apply_terminal_response_contract(
        QUESTION,
        {"response": recovery, "answer": recovery, "navigation_suppressed_by_task_contract": True},
    )
    assert finalized["response"] == recovery
    assert finalized["answer"] == recovery


def test_provider_system_message_receives_only_the_matching_question_contract():
    scoped = guide._build_general_guide_system_message(QUESTION)
    ordinary = guide._build_general_guide_system_message("What is photosynthesis?")
    assert "REALIZATION-TO-ACTION DISCERNMENT (question-scoped)" in scoped
    assert "REALIZATION-TO-ACTION DISCERNMENT" not in ordinary


def test_humility_prompt_does_not_receive_realization_to_action_instruction():
    system_message = guide._build_general_guide_system_message(
        "What is the relationship between humility and spiritual maturity?"
    )
    assert "REALIZATION-TO-ACTION DISCERNMENT" not in system_message
