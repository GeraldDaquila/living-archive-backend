from gold_star_response_integrity_contract import (
    authority_mode,
    classify_response_variation,
    evaluate_repeat_response,
)


def test_approval_does_not_implicitly_grant_exact_answer_authority():
    capabilities = {
        "generation_class": "user_approved_response_quality_exemplar",
        "exact_answer_authority": False,
        "deterministic_fallback": False,
    }
    assert authority_mode(capabilities) == "EXEMPLAR_ONLY"


def test_exact_authority_rejects_any_response_drift_for_exact_question():
    result = evaluate_repeat_response(
        capabilities={"exact_answer_authority": True},
        approved_response="The approved answer.",
        observed_response="A slightly different answer.",
        exact_question_match=True,
    )
    assert result["status"] == "authority_violation"
    assert result["original_artifact_mutable"] is False


def test_exemplar_allows_generation_but_requires_review_for_substantive_drift():
    result = evaluate_repeat_response(
        capabilities={"generation_class": "user_approved_response_quality_exemplar"},
        approved_response="First answer with a grounded explanation.",
        observed_response="Second answer with a different interpretation.",
        exact_question_match=True,
    )
    assert result["status"] == "blind_quality_review_required"
    assert result["automatic_semantic_certification"] is False


def test_presentation_only_drift_is_separated_from_wording_drift():
    result = classify_response_variation(
        "A clear answer.\n\nA second paragraph.",
        "<p>A clear answer.</p><p>A second paragraph.</p>",
    )
    assert result["variation"] == "presentation_only"


def test_deterministic_fallback_authority_only_applies_when_fallback_condition_met():
    capabilities = {"deterministic_fallback": True}
    not_triggered = evaluate_repeat_response(
        capabilities=capabilities,
        approved_response="Approved fallback.",
        observed_response="New generated response.",
        exact_question_match=False,
        fallback_condition_met=False,
    )
    triggered = evaluate_repeat_response(
        capabilities=capabilities,
        approved_response="Approved fallback.",
        observed_response="New generated response.",
        exact_question_match=False,
        fallback_condition_met=True,
    )
    assert not_triggered["status"] == "blind_quality_review_required"
    assert triggered["status"] == "fallback_authority_violation"


def test_undeclared_authority_fails_closed():
    result = evaluate_repeat_response(
        capabilities={},
        approved_response="Approved.",
        observed_response="Approved.",
        exact_question_match=True,
    )
    assert result["status"] == "authority_undeclared"
