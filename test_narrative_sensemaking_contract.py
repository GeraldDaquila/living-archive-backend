"""Regression coverage for narrative-as-sensemaking composition guidance."""
from narrative_sensemaking_contract import (
    is_narrative_sensemaking_question,
    build_narrative_sensemaking_instruction,
)
from general_guide_composition import _build_general_guide_system_prompt


QUESTION = "What role does narrative play in sensemaking?"


def test_exact_question_receives_narrative_sensemaking_mechanism_contract():
    prompt = _build_general_guide_system_prompt(QUESTION)
    assert "NARRATIVE AS A SENSEMAKING MECHANISM" in prompt
    assert "working map, not evidence by itself" in prompt
    assert "plausible alternative account" in prompt
    assert "what observation would change the interpretation" in prompt


def test_contract_requires_narrative_and_sensemaking_conceptual_scope():
    assert is_narrative_sensemaking_question(QUESTION)
    assert is_narrative_sensemaking_question(
        "How do shared stories shape meaning-making during a crisis?"
    )
    assert not is_narrative_sensemaking_question(
        "How do I write a compelling narrative for my novel?"
    )
    assert not is_narrative_sensemaking_question(
        "What is sensemaking in a team?"
    )


def test_unrelated_questions_do_not_receive_specialist_contract():
    prompt = _build_general_guide_system_prompt(
        "How can a team improve communication during a project?"
    )
    assert "NARRATIVE AS A SENSEMAKING MECHANISM" not in prompt
    assert build_narrative_sensemaking_instruction(
        "How can a team improve communication during a project?"
    ) == ""


def test_instruction_preserves_epistemic_boundary_and_no_fake_research():
    instruction = build_narrative_sensemaking_instruction(QUESTION)
    assert "selection and omission" in instruction
    assert "do not invoke unnamed research as proof" in instruction
    assert "not a claimed real case or fabricated research finding" in instruction
    assert "canonical navigation remains independently verified and optional" in instruction
