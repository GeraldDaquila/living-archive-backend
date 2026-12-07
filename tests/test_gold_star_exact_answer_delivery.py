from gold_star_exact_answer_delivery import enforce_exact_gold_star_delivery


def test_exact_gold_star_approved_no_doorway_clears_enriched_card():
    payload = {
        "response": "Canonical frozen answer",
        "recommendation": {"title": "Unrelated ARC II card", "url": "/arc-ii"},
        "canonical_doorway": {"title": "Unrelated ARC II card", "url": "/arc-ii"},
        "doorway_title": "Unrelated ARC II card",
        "doorway_url": "/arc-ii",
        "doorway_rationale": "Generic continuation",
        "continue_exploring": {"title": "Unrelated ARC II card"},
    }
    standard = {
        "expected_response": "Canonical frozen answer",
        "expected_doorway": None,
        "doorway_status": "INTENTIONALLY_NONE_APPROVED",
    }

    result = enforce_exact_gold_star_delivery(payload, standard)

    assert result["response"] == "Canonical frozen answer"
    assert result["doorway_decision"] == "INTENTIONALLY_NONE_APPROVED"
    assert result["doorway_selection_status"] == "exact_gold_star_approved_no_doorway"
    for field in ("recommendation", "canonical_doorway", "doorway_title", "doorway_url",
                  "doorway_rationale", "continue_exploring"):
        assert field not in result
    assert payload["recommendation"]  # input remains unchanged


def test_exact_gold_star_with_approved_doorway_is_unchanged():
    payload = {"response": "answer", "recommendation": {"title": "approved"}}
    standard = {"expected_doorway": {"title": "approved", "url": "/approved"}}
    assert enforce_exact_gold_star_delivery(payload, standard) == payload


def test_nonapproved_omission_state_does_not_clear_payload():
    payload = {"response": "answer", "recommendation": {"title": "card"}}
    standard = {"expected_doorway": None, "doorway_status": "NOT_EVALUATED"}
    assert enforce_exact_gold_star_delivery(payload, standard) == payload
