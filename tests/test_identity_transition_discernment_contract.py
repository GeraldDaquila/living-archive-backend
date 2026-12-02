"""Regression tests for identity-transition and belief-revision discernment."""
import json
from pathlib import Path

import general_guide_composition as guide
from identity_transition_discernment_contract import (
    is_identity_transition_question,
    evaluate_identity_transition_response,
    build_identity_transition_recovery,
)
from belief_revision_discernment_contract import (
    is_belief_revision_question,
    evaluate_belief_revision_response,
    build_belief_revision_recovery,
    build_belief_revision_instruction,
)

QUESTION = "What threshold am I standing at, and what part of my former identity is ready to be released?"
BELIEF_QUESTION = "What would change my mind, and am I willing to let it?"
FIXTURE = Path(__file__).parent / "fixtures" / "general-guide-identity-transition-nearmiss-2026-11-30.json"
BELIEF_FIXTURE = Path(__file__).parent / "fixtures" / "general-guide-belief-revision-nearmiss-2026-11-30.json"


def test_screenshot_question_is_recognized_as_identity_transition_not_soul_direction():
    assert is_identity_transition_question(QUESTION)


def test_identity_transition_recovery_preserves_existing_contract():
    evaluate_identity_transition_response(QUESTION, "")
    answer = build_identity_transition_recovery()
    report = evaluate_identity_transition_response(QUESTION, answer)
    assert report["applies"] is True
    assert report["passed"] is True
    assert report["missing"] == []


def test_original_identity_transition_screenshot_remains_immutable_nearmiss():
    original = json.loads(FIXTURE.read_text(encoding="utf-8"))
    assert set(original) == {"response"}
    report = evaluate_identity_transition_response(QUESTION, original["response"])
    assert report["passed"] is False
    assert "release_not_confused_with_exhaustion" in report["missing"]
    assert "bounded_reversible_experiment" in report["missing"]


def test_belief_revision_question_is_recognized_and_original_screenshot_is_preserved():
    original = json.loads(BELIEF_FIXTURE.read_text(encoding="utf-8"))
    assert original["disposition"] == "IMMUTABLE_NEAR_MISS"
    assert original["question"] == BELIEF_QUESTION
    assert is_belief_revision_question(BELIEF_QUESTION)
    report = evaluate_belief_revision_response(BELIEF_QUESTION, original["response"])
    assert report["applies"] is True
    assert report["passed"] is False
    assert "disconfirming_evidence_defined" in report["missing"]
    assert "willingness_is_not_binary" in report["missing"]


def test_belief_revision_recovery_meets_all_structural_requirements():
    answer = build_belief_revision_recovery()
    report = evaluate_belief_revision_response(BELIEF_QUESTION, answer)
    assert report["passed"] is True
    assert report["missing"] == []


def test_belief_revision_instruction_is_question_scoped():
    instruction = build_belief_revision_instruction(BELIEF_QUESTION)
    assert "define in advance" in instruction
    assert "confirmation bias" in instruction
    assert build_belief_revision_instruction("What is photosynthesis?") == ""


def test_belief_revision_composition_boundary_recovers_original_nearmiss():
    original = json.loads(BELIEF_FIXTURE.read_text(encoding="utf-8"))
    recovered = guide.enforce_response_contracts(BELIEF_QUESTION, original["response"])
    assert evaluate_belief_revision_response(BELIEF_QUESTION, recovered)["passed"] is True


def test_belief_revision_terminal_boundary_recovers_even_when_navigation_is_suppressed():
    original = json.loads(BELIEF_FIXTURE.read_text(encoding="utf-8"))
    payload = {
        "response": original["response"],
        "answer": original["response"],
        "navigation_suppressed_by_task_contract": True,
        "doorway_decision": "omit",
    }
    finalized = guide.apply_terminal_response_contract(BELIEF_QUESTION, payload)
    assert finalized["response"] == finalized["answer"]
    assert evaluate_belief_revision_response(BELIEF_QUESTION, finalized["response"])["passed"] is True
    assert finalized["identity_transition_discernment_gate"]["status"] == "deterministic_recovery_applied"


def test_belief_revision_does_not_capture_adjacent_questions():
    assert not is_belief_revision_question("What would change my mind about photosynthesis?")
    assert not is_belief_revision_question("Am I willing to change my career?")
    assert not is_belief_revision_question("What is the relationship between evidence and belief?")


def test_adjacent_identity_questions_do_not_trigger_specialist_contract():
    assert not is_identity_transition_question("How does identity change during adolescence?")
    assert not is_identity_transition_question("What part of my former identity should I release?")
    assert not is_identity_transition_question("What threshold am I standing at in this project?")


def test_identity_transition_recovery_preserves_agency_and_non_diagnosis():
    evaluate_identity_transition_response(QUESTION, "")
    answer = build_identity_transition_recovery()
    assert "I cannot know" in answer
    assert "Your judgment remains yours" in answer
    assert "not Archive doctrine" in answer


GRIEF_TRANSITION_QUESTION = "What must be grieved before a new phase can be entered with integrity?"
GRIEF_NEARMISS_FIXTURE = Path(__file__).parent / "fixtures" / "general-guide-grief-new-phase-integrity-nearmiss-2026-12-02.json"


def test_grief_transition_question_is_recognized_without_identity_transition_false_positive():
    assert is_identity_transition_question(GRIEF_TRANSITION_QUESTION)
    assert not is_identity_transition_question("What must be grieved after a bereavement?")
    assert not is_identity_transition_question("How do people enter a new phase with integrity?")


def test_original_grief_response_is_preserved_as_nearmiss_and_fails_structural_gate():
    original = json.loads(GRIEF_NEARMISS_FIXTURE.read_text(encoding="utf-8"))
    assert original["disposition"] == "IMMUTABLE_NEAR_MISS"
    assert original["question"] == GRIEF_TRANSITION_QUESTION
    report = evaluate_identity_transition_response(GRIEF_TRANSITION_QUESTION, original["response"])
    assert report["applies"] is True
    assert report["passed"] is False
    assert "losses_are_named_as_possibilities_not_assumptions" in report["missing"]
    assert "grief_is_distinguished_from_release" in report["missing"]
    assert "grief_and_forward_movement_can_coexist" in report["missing"]
    assert "no_completion_prerequisite_or_linear_timeline" in report["missing"]


def test_grief_transition_recovery_passes_all_structural_requirements():
    evaluate_identity_transition_response(GRIEF_TRANSITION_QUESTION, "")
    answer = build_identity_transition_recovery()
    report = evaluate_identity_transition_response(GRIEF_TRANSITION_QUESTION, answer)
    assert report["applies"] is True
    assert report["passed"] is True
    assert report["missing"] == []


def test_grief_transition_composition_boundary_replaces_nearmiss_with_valid_recovery():
    original = json.loads(GRIEF_NEARMISS_FIXTURE.read_text(encoding="utf-8"))
    recovered = guide.enforce_response_contracts(GRIEF_TRANSITION_QUESTION, original["response"])
    assert evaluate_identity_transition_response(GRIEF_TRANSITION_QUESTION, recovered)["passed"] is True
    assert "grief and forward movement can coexist" in recovered.casefold()


def test_grief_transition_terminal_boundary_replaces_deficient_answer_and_preserves_payload():
    original = json.loads(GRIEF_NEARMISS_FIXTURE.read_text(encoding="utf-8"))
    payload = {
        "response": original["response"],
        "answer": original["response"],
        "navigation_suppressed_by_task_contract": True,
        "doorway_decision": "omit",
    }
    finalized = guide.apply_terminal_response_contract(GRIEF_TRANSITION_QUESTION, payload)
    assert finalized["response"] == finalized["answer"]
    assert evaluate_identity_transition_response(GRIEF_TRANSITION_QUESTION, finalized["response"])["passed"] is True
    assert finalized["identity_transition_discernment_gate"]["status"] == "deterministic_recovery_applied"
