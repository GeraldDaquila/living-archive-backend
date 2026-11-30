from guide_answerability import (
    build_answerability_plan,
    is_interdisciplinary_domain_selection_question,
    interdisciplinary_domain_selection_recovery,
)
from deterministic_answer_recovery import compose_recovery


QUERY = (
    "A question touches psychology, ethics, and governance. "
    "What signals should determine its primary domain and secondary connections?"
)


def test_exact_interdisciplinary_domain_selection_question_is_recognized():
    assert is_interdisciplinary_domain_selection_question(QUERY)


def test_domain_selection_plan_instructs_composition_before_generation():
    plan = build_answerability_plan(QUERY)
    assert plan is not None
    assert plan["task_class"] == "interdisciplinary_domain_selection"
    instruction = plan["composition_instruction"].casefold()
    assert "central object of inquiry" in instruction
    assert "not by counting disciplinary keywords" in instruction
    assert "do not force a single-domain label" in instruction


def test_recovery_distinguishes_psychology_ethics_and_governance():
    answer = interdisciplinary_domain_selection_recovery().casefold()
    assert "psychology is primary" in answer
    assert "ethics is primary" in answer
    assert "governance is primary" in answer
    assert "removal test" in answer
    assert "interdisciplinary" in answer


def test_exact_question_has_provider_independent_recovery():
    answer = compose_recovery(QUERY)
    assert "primary domain" in answer.casefold()
    assert "secondary connections" in answer.casefold()
    assert "removal test" in answer.casefold()


def test_classifier_does_not_capture_ordinary_concept_pair_questions():
    assert not is_interdisciplinary_domain_selection_question(
        "What is the relationship between psychology and ethics?"
    )
    assert not is_interdisciplinary_domain_selection_question(
        "How does governance influence community trust?"
    )
