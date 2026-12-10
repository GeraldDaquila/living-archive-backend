from gold_star_exact_answer_delivery import enforce_exact_gold_star_delivery


def test_exact_gold_star_replaces_generic_doorway_with_relevant_archive_path():
    payload = {
        "response": "Canonical frozen answer",
        "recommendation": {"title": "Unrelated ARC II card", "url": "/arc-ii"},
        "canonical_doorway": {"title": "Unrelated ARC II card", "url": "/arc-ii"},
        "doorway_title": "Unrelated ARC II card",
        "doorway_url": "/arc-ii",
        "doorway_rationale": "Generic continuation",
    }
    standard = {
        "expected_response": "Canonical frozen answer",
        "expected_doorway": {
            "title": "ARC XII — Complexity & Systems Thinking",
            "url": "https://geralddaquila.com/arc-xii-complexity-systems-thinking/",
            "rationale": "Explore partial visibility, hidden interactions, and system awareness.",
        },
        "doorway_status": "RELEVANT_DOORWAY_APPROVED",
    }

    result = enforce_exact_gold_star_delivery(payload, standard)

    assert result["response"] == "Canonical frozen answer"
    assert result["recommendation"]["title"] == "ARC XII — Complexity & Systems Thinking"
    assert result["recommendation"]["url"] == standard["expected_doorway"]["url"]
    assert result["canonical_doorway"] == result["recommendation"]
    assert result["doorway_decision"] == "selected"
    assert result["doorway_selection_status"] == "exact_gold_star_relevant_doorway_approved"
    assert payload["recommendation"]["title"] == "Unrelated ARC II card"


def test_exact_gold_star_without_doorway_keeps_explicit_omission():
    payload = {"response": "Canonical frozen answer", "recommendation": {"title": "generic"}}
    standard = {"expected_doorway": None, "doorway_status": "INTENTIONALLY_NONE_APPROVED"}
    result = enforce_exact_gold_star_delivery(payload, standard)
    assert result["response"] == "Canonical frozen answer"
    assert "recommendation" not in result
    assert result["doorway_decision"] == "INTENTIONALLY_NONE_APPROVED"


def test_unreviewed_doorway_record_does_not_override_payload():
    payload = {"response": "answer", "recommendation": {"title": "existing"}}
    standard = {"expected_doorway": None, "doorway_status": "NOT_EVALUATED"}
    assert enforce_exact_gold_star_delivery(payload, standard) == payload


def test_observed_unverified_doorway_is_suppressed_at_exact_delivery():
    payload = {
        "response": "Frozen canonical answer",
        "recommendation": {"title": "Observed link", "url": "https://example.invalid/"},
        "canonical_doorway": {"title": "Observed link", "url": "https://example.invalid/"},
        "doorway_title": "Observed link",
        "doorway_url": "https://example.invalid/",
        "continue_exploring": {"title": "Observed link"},
    }
    standard = {
        "expected_response": "Frozen canonical answer",
        "expected_doorway": None,
        "doorway_status": "OBSERVED_UNVERIFIED_NOT_APPROVED",
    }
    result = enforce_exact_gold_star_delivery(payload, standard)
    assert result["response"] == "Frozen canonical answer"
    assert "recommendation" not in result
    assert "canonical_doorway" not in result
    assert "doorway_url" not in result
    assert "continue_exploring" not in result
    assert result["doorway_selection_status"] == "exact_gold_star_unverified_doorway_suppressed"


def test_exact_gold_star_reasserts_frozen_answer_after_later_mutation():
    payload = {
        "response": "A weaker answer generated after the first finalization.",
        "answer": "A stale answer alias.",
    }
    standard = {
        "expected_response": "The immutable approved response.",
        "expected_doorway": None,
        "doorway_status": "INTENTIONALLY_NONE_APPROVED",
    }

    result = enforce_exact_gold_star_delivery(payload, standard)

    assert result["response"] == standard["expected_response"]
    assert result["answer"] == standard["expected_response"]
    assert result["doorway_decision"] == "INTENTIONALLY_NONE_APPROVED"
    assert payload["response"] != result["response"]


def test_exact_gold_star_approved_doorway_is_restored_with_immutable_answer():
    payload = {
        "response": "Provider paraphrase.",
        "recommendation": {"title": "Observed but unapproved", "url": "https://example.invalid/"},
        "doorway_url": "https://example.invalid/",
    }
    standard = {
        "expected_response": "The immutable approved response.",
        "expected_doorway": {
            "title": "The approved doorway",
            "url": "https://geralddaquila.com/approved/",
            "rationale": "A specific approved continuation.",
        },
        "doorway_status": "USER_APPROVED_GOLD_STANDARD",
    }

    result = enforce_exact_gold_star_delivery(payload, standard)

    assert result["response"] == standard["expected_response"]
    assert result["recommendation"] == standard["expected_doorway"]
    assert result["doorway_title"] == "The approved doorway"
    assert result["doorway_url"] == "https://geralddaquila.com/approved/"
    assert "https://example.invalid/" not in str(result)
