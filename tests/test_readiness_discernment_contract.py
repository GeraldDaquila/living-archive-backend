"""Regression tests for question-fit when acting before feeling fully ready."""
import deterministic_answer_recovery as recovery
from readiness_discernment_contract import (
    evaluate_readiness_before_ready_response,
    has_readiness_before_ready_reasoning,
    is_readiness_before_ready_question,
    readiness_before_ready_recovery,
)
import general_guide_composition as composition


QUESTION = "How can a person act wisely before they feel fully ready?"


def test_readiness_question_is_routed_before_generic_how_template():
    assert is_readiness_before_ready_question(QUESTION)
    answer = recovery.compose_recovery(QUESTION)
    assert has_readiness_before_ready_reasoning(answer)
    assert "Start by defining the outcome" not in answer
    assert "confidence is a feeling" in answer.casefold()


def test_readiness_contract_rejects_generic_decision_template():
    generic = (
        "Start by defining the outcome the change must achieve and compare options. "
        "Examine what each option makes possible, what it may damage, and who bears "
        "the costs. Choose deliberately, make the reasoning visible, and remain "
        "accountable for what follows."
    )
    report = evaluate_readiness_before_ready_response(QUESTION, generic)
    assert report == {"applies": True, "passed": False}


def test_final_composition_boundary_repairs_wrong_reasoning_path():
    candidate = {
        "response": "A generic response about comparing options and acting deliberately.",
        "response_shape": "explanatory",
    }
    result = composition.enforce_final_response_quality_floor(QUESTION, candidate)
    assert result["quality_recovery"] == "readiness_before_subjective_confidence"
    assert has_readiness_before_ready_reasoning(result["response"])
    assert result["final_response_quality_floor"] == "PASS"


def test_non_readiness_questions_are_not_rewritten():
    question = "How can an organization make a consequential change responsibly?"
    assert not is_readiness_before_ready_question(question)
    answer = recovery.compose_recovery(question)
    assert answer.startswith("Start by defining the outcome")
