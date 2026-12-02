import re

from guide_conversational_continuity_architecture import (
    is_guide_conversational_continuity_architecture_question,
    recovery_response,
)


QUESTION = (
    "A visitor follows a suggested doorway and asks a follow-up question that "
    "depends on the previous discussion. How should USE preserve conversational "
    "context while re-evaluating the relevant Archive sources?"
)


def test_exact_live_question_is_recognized_as_architecture_task():
    assert is_guide_conversational_continuity_architecture_question(QUESTION)


def test_five_held_out_same_family_paraphrases_are_recognized():
    cases = (
        "How should USE carry forward prior conversation context while checking the Archive sources again?",
        "How can the Guide use previous discussion to resolve a follow-up without treating its old answer as proof?",
        "What architecture lets USE maintain conversational continuity and freshly verify relevant Archive evidence?",
        "When a visitor refers back to an earlier doorway, how does USE preserve the thread and revalidate sources?",
        "How does USE retain conversation history while retrieving and verifying sources for the new question?",
    )
    assert all(is_guide_conversational_continuity_architecture_question(case) for case in cases)


def test_boundary_questions_do_not_trigger_the_specialist_contract():
    cases = (
        "What is conversational continuity?",
        "How should an archive preserve its sources?",
    )
    assert all(not is_guide_conversational_continuity_architecture_question(case) for case in cases)


def test_adjacent_family_negative_controls_do_not_trigger():
    cases = (
        "How should USE select a doorway for a visitor?",
        "How should a community preserve continuity across generations?",
        "How should the Archive evaluate a source's credibility?",
    )
    assert all(not is_guide_conversational_continuity_architecture_question(case) for case in cases)


def test_recovery_answers_the_architecture_question_not_generic_stewardship():
    result = recovery_response(QUESTION)
    assert result is not None
    answer = result["response"].casefold()
    for required in (
        "bounded context",
        "new question primary",
        "retrieve canonical source material",
        "conversation history, not evidence",
        "directly states",
        "synthesizes across sources",
        "interpretation or inference",
        "public, verified",
        "remember enough to understand",
        "evidentiary authority belongs to the current",
    ):
        assert required in answer
    assert "define the outcome" not in answer
    assert "the guide should preserve" in answer
    assert not re.search(r"\\bUSE\\b", result["response"], re.I)


def test_method_contract_does_not_invent_a_fixed_archive_doorway():
    result = recovery_response(QUESTION)
    assert result.get("recommendation") is None
    assert result.get("doorway_url") is None
    assert "not a runtime execution" in result["answer_basis"]["explanation"]


def test_unrelated_question_has_no_recovery():
    assert recovery_response("What is the capital of France?") is None


def test_composer_invokes_contract_before_provider_generation():
    from pathlib import Path

    source = (Path(__file__).resolve().parents[1] / "general_guide_composition.py").read_text(
        encoding="utf-8"
    )
    assert "from guide_conversational_continuity_architecture import recovery_response as _guide_conversational_continuity_architecture_recovery" in source
    assert "_guide_conversational_continuity_architecture_recovery(question)" in source
    assert source.index("_guide_conversational_continuity_architecture_recovery(question)") < source.index(
        "question_contract_json = json.dumps"
    )

def test_actual_general_guide_composer_returns_architecture_answer_before_provider_use():
    from general_guide_composition import compose

    result = compose(
        use_core=None,
        query=QUESTION,
        context_data={},
    )
    assert result is not None
    assert result["provider"] == "guide_conversational_continuity_architecture"
    assert "bounded context" in result["response"].casefold()
    assert "conversation history, not evidence" in result["response"].casefold()
    assert result["answer_basis"]["kind"] == "system_method_explanation"
