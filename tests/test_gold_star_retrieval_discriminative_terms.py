"""Regression tests for discriminative Gold Star subject matching."""

import gold_star_lessons


def test_generic_quantifier_does_not_establish_subject_identity():
    assert not ({"one", "rather", "than"} & gold_star_lessons._concept_terms("one master cause rather than one cause"))


def test_heldout_multicausal_query_prefers_societal_breakdown_gold_star():
    query = (
        "How can we explain societal breakdown through interacting causes "
        "rather than one master cause?"
    )
    selected = gold_star_lessons.select_lesson(query)
    assert selected is not None
    assert selected["benchmark_id"] == (
        "general-guide-systems-intelligibility-without-monocausal-reduction-gold-star-2026-11-13"
    )
    assert selected["exact"] is False


def test_reasoning_family_cannot_substitute_for_a_visitor_subject_anchor():
    lesson = {
        "query": "How should Gold Star candidates be adjudicated?",
        "known_theme": "Gold Star candidate adjudication and scope governance",
        "reasoning_family": "ethical_tradeoff_decision_governance",
        "variants": [],
    }
    query_terms = gold_star_lessons._concept_terms(
        "How should I decide whether to move to another city?"
    )
    assert not (
        query_terms & gold_star_lessons._lesson_subject_signature(lesson)
    )


def test_unrelated_personal_relocation_query_abstains_from_gold_star_transfer():
    assert gold_star_lessons.select_lesson_candidates(
        "How should I decide whether to move to another city?"
    ) == []
