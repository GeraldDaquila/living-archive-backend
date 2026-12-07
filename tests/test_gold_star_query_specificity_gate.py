import gold_star_query_specificity_gate as gate


def test_generic_stewardship_answer_fails_politically_charged_query():
    query = "How should the Guide respond to politically charged questions without false neutrality or partisan capture?"
    response = (
        "Start by defining the outcome the change must achieve, responsibilities that cannot be lost, "
        "and people who will live with consequences. Compare realistic options, what each may damage, "
        "who bears costs, and what evidence would justify changing direction. Choose deliberately, "
        "make reasoning and limits visible, and remain accountable. AI may inform work but cannot take "
        "responsibility away from people authorized to decide."
    )
    result = gate.evaluate_query_specificity(query, response)
    assert result["status"] == "fail"
    assert "query_specificity_failure" in result["reason_codes"]
    assert "political_subject_not_addressed" in result["reason_codes"]
    assert result["gold_star_approval"] is False


def test_missing_inputs_fail_closed():
    result = gate.evaluate_query_specificity("", "An answer.")
    assert result["status"] == "fail_closed"
    assert result["reason_codes"] == ["missing_query_or_response"]
    assert result["gold_star_approval"] is False


def test_lexical_screen_never_self_certifies_gold_star():
    result = gate.evaluate_query_specificity(
        "How do decentralization and local authority affect accountability?",
        "Decentralization can improve local authority and accountability when decision rights, "
        "oversight, and transparent reporting are clearly defined."
    )
    assert result["status"] == "review_required"
    assert result["gold_star_approval"] is False


def test_counterfactual_recurrence_is_reported_as_failure():
    query = "How should political polarization and partisan capture be addressed?"
    answer = "Political polarization can be addressed by identifying outcomes, responsibilities, consequences, and affected people. Compare options, consider evidence, and make reasoning visible."
    other = [{
        "query": "How should organizational change and institutional accountability be addressed?",
        "response": answer,
    }]
    result = gate.evaluate_query_specificity(query, answer, other_query_response_pairs=other)
    assert result["status"] == "review_required"
    assert result["gold_star_approval"] is False
    # A lexical screen may flag measurable recurrence, but cannot certify
    # semantic failure when subject overlap is below its hard threshold.


def test_no_registry_or_provider_claim_can_change_approval_false():
    result = gate.evaluate_query_specificity(
        "What evidence distinguishes political neutrality from partisan capture?",
        "Evidence distinguishes political neutrality from partisan capture by examining claims, "
        "sources, consistency, rights, and treatment of competing viewpoints."
    )
    assert result["gold_star_approval"] is False
    assert "semantic proof" in result["interpretation"]
