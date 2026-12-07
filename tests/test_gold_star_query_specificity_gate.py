import gold_star_query_specificity_gate as gate


def _packet(verdict="pass"):
    return {
        "question_subject": "decentralization and stewardship accountability",
        "requested_operation_or_comparison": "compare conditions where decentralization helps or harms",
        "material_constraints": "politically neutral, context-sensitive, evidence-bounded",
        "answer_specific_contribution": "identifies authority, capacity, oversight, and answerability conditions",
        "counterfactual_difference": "replacement question about unrelated policy yields materially different answer",
        "recurrence_audit_ref": "ci-artifact://recurrence-review/1",
        "viewpoint_symmetry": "same criteria applied across opposing positions",
        "factuality_and_uncertainty": "facts separated from values; uncertainty stated",
        "reviewer_disposition": verdict,
    }


def test_missing_review_fails_closed():
    result = gate.validate_query_specificity_review(None)
    assert result["disposition"] == gate.REVIEW_REQUIRED
    assert result["promotion_eligible"] is not True


def test_incomplete_packet_cannot_pass():
    packet = _packet()
    del packet["counterfactual_difference"]
    result = gate.validate_query_specificity_review(packet)
    assert result["disposition"] == gate.REVIEW_REQUIRED
    assert "counterfactual_difference" in result["missing_fields"]


def test_human_semantic_pass_still_requires_other_gates():
    packet = _packet()
    assert gate.promotion_allowed(specificity_review=packet, existing_quality_gates_pass=True)
    assert not gate.promotion_allowed(specificity_review=packet, existing_quality_gates_pass=False)


def test_generic_interchangeable_answer_is_rejected_with_reason_code():
    packet = _packet("fail")
    packet["failure_reason_codes"] = ["counterfactual_interchangeability", "generic_template_recurrence"]
    result = gate.validate_query_specificity_review(packet)
    assert result["disposition"] == gate.NEGATIVE
    assert result["promotion_eligible"] is False
    assert "counterfactual_interchangeability" in result["reason_codes"]


def test_inconclusive_semantic_review_never_promotes():
    result = gate.validate_query_specificity_review(_packet("inconclusive"))
    assert result["disposition"] == gate.REVIEW_REQUIRED
    assert result["promotion_eligible"] is False


def test_provider_claim_or_registry_label_cannot_replace_review_packet():
    result = gate.validate_query_specificity_review({
        "provider_says_semantic_fit": True,
        "registry_status": "USER_APPROVED_GOLD_STANDARD",
    })
    assert result["disposition"] == gate.REVIEW_REQUIRED
    assert result["promotion_eligible"] is not True


def test_unknown_failure_codes_fail_closed():
    packet = _packet("fail")
    packet["failure_reason_codes"] = ["looks_good"]
    result = gate.validate_query_specificity_review(packet)
    assert result["disposition"] == gate.REVIEW_REQUIRED
    assert "failure_reason_code_missing_or_invalid" in result["reason_codes"]
