from discernment_under_overload_contract import (
    evaluate_discernment_under_overload_response,
    is_discernment_under_overload_question,
)
from gold_star_semantic_contract import classify_question, evaluate_semantic_contract


QUESTION = "How can a person develop discernment under conditions of overload?"


def test_discernment_under_overload_is_a_specific_question_family():
    assert is_discernment_under_overload_question(QUESTION)
    assert classify_question(QUESTION)["type"] == "discernment_under_overload"
    assert not is_discernment_under_overload_question(
        "How should a civic commons compare competing governance options?"
    )


def test_generic_governance_checklist_fails_overload_task_fit():
    screenshot_style_answer = (
        "Start by defining the outcome the change must achieve, the responsibilities "
        "that cannot be lost, and the people who will live with its consequences. "
        "Then compare realistic options against those requirements. Examine what each "
        "option makes possible, what it may damage, who bears the costs, and what evidence "
        "would justify changing direction. Choose deliberately, make the reasoning visible, "
        "and remain accountable for what follows."
    )
    result = evaluate_discernment_under_overload_response(QUESTION, screenshot_style_answer)
    assert result["status"] == "fail"
    assert "explains_overload_effect" in result["hard_failures"]
    assert "directly_addresses_overload" in result["hard_failures"]
    assert evaluate_semantic_contract(
        QUESTION, {"ok": True, "response": screenshot_style_answer}
    )["status"] == "fail"


def test_response_that_explains_overload_and_builds_practice_passes_observable_floor():
    answer = (
        "Overload scatters attention across competing signals, so discernment begins "
        "by restoring enough mental space to notice rather than react. Reduce incoming "
        "noise, pause when urgency is manufactured, and ask which signal is relevant, "
        "supported by evidence, and aligned with the values and people at stake. "
        "Practice this small filter repeatedly: observe, name what is known and assumed, "
        "choose one proportionate next action, then review what changed. Rest and quiet "
        "are not avoidance; they help rebuild attention so judgment can distinguish "
        "importance from intensity."
    )
    result = evaluate_discernment_under_overload_response(QUESTION, answer)
    assert result["status"] == "pass"
    assert evaluate_semantic_contract(QUESTION, {"ok": True, "response": answer})["status"] == "pass"
