"""Output-level regression tests for source-contradiction method responses."""
from source_contradiction_response_contract import (
    build_source_contradiction_method_answer,
    enforce_source_contradiction_response_contract,
    is_source_contradiction_method_question,
)


EXACT_QUESTION = (
    "A source appears internally inconsistent. What checks should the Guide "
    "perform before calling it a contradiction?"
)


def test_exact_source_contradiction_method_question_is_recognized():
    assert is_source_contradiction_method_question(EXACT_QUESTION)


def test_observed_paraphrase_and_retrieval_nonanswer_is_replaced():
    observed = (
        "Your question asks: a source appears internally inconsistent. what "
        "checks should the guide perform before calling it a contradiction. "
        "That gives you a starting point; I did not identify a directly relevant "
        "Archive resource to recommend for this question."
    )
    repaired = enforce_source_contradiction_response_contract(EXACT_QUESTION, observed)
    assert repaired is not None
    assert repaired["provider"] == "bounded_source_contradiction_method_contract"
    answer = repaired["response"].casefold()
    for required in (
        "meaning and referents",
        "time period, scope, population, context, and conditions",
        "qualifications and exceptions",
        "inside the source",
        "fair reconciliation",
        "established contradiction",
        "apparent or resolvable conflict",
        "unresolved",
        "general critical-reading checks",
    ):
        assert required in answer


def test_substantive_response_meeting_all_method_requirements_is_preserved():
    answer = build_source_contradiction_method_answer()
    assert enforce_source_contradiction_response_contract(EXACT_QUESTION, answer) is None


def test_apparent_conflict_variant_uses_the_same_method_contract():
    question = (
        "Two passages seem to conflict, but one may be a qualification. "
        "What should I compare before deciding whether the source contradicts itself?"
    )
    repaired = enforce_source_contradiction_response_contract(
        question,
        "Your question asks whether two passages conflict. I found no relevant Archive resource.",
    )
    assert repaired is not None
    assert "apparent or resolvable conflict" in repaired["response"].casefold()


def test_unresolved_evidence_variant_does_not_force_a_false_conclusion():
    question = (
        "When the evidence is incomplete, how should I decide whether a source is "
        "internally inconsistent or leave the question unresolved?"
    )
    repaired = enforce_source_contradiction_response_contract(
        question,
        "The Guide could not provide an answer that met its response standards. Please try rephrasing your question.",
    )
    assert repaired is not None
    answer = repaired["response"].casefold()
    assert "leave it unresolved" in answer
    assert "evidence are incomplete" in answer


def test_unrelated_questions_are_not_rewritten_by_this_contract():
    unrelated = "How should I evaluate a disagreement between two colleagues?"
    assert not is_source_contradiction_method_question(unrelated)
    assert enforce_source_contradiction_response_contract(
        unrelated,
        "Your question asks about a disagreement between colleagues.",
    ) is None


def test_an_answer_that_omits_any_core_check_fails_closed_to_bounded_method():
    incomplete = (
        "Check meaning, scope, time, context, qualifications, and exceptions. "
        "Then decide whether the contradiction is established, apparent, or unresolved."
    )
    repaired = enforce_source_contradiction_response_contract(EXACT_QUESTION, incomplete)
    assert repaired is not None
    assert "fair reconciliation" in repaired["response"].casefold()
