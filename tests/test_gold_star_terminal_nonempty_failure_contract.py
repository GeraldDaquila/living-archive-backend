"""Terminal visitor response must never serialize an empty or opaque failure."""

from gold_star_response_floor import apply_response_floor_boundary


QUERY = "What is the capital of Japan?"
NOTICE = "The Guide could not complete a reliable answer to this question just now."


def test_empty_provider_exhaustion_returns_nonempty_retryable_notice():
    payload, status = apply_response_floor_boundary(
        QUERY,
        {
            "ok": False,
            "query": QUERY,
            "response": "",
            "error_type": "provider_exhausted",
        },
        503,
    )

    assert status == 503
    assert payload["ok"] is False
    assert payload["error_type"] == "visitor_answer_unavailable"
    assert payload["retryable"] is True
    assert NOTICE in payload["response"]
    assert payload["answer_basis"]["kind"] == "unavailable"


def test_quality_floor_rejection_does_not_erase_response_into_empty_503():
    payload, status = apply_response_floor_boundary(
        QUERY,
        {
            "ok": True,
            "query": QUERY,
            "response": "I cannot provide a reliable answer.",
        },
        200,
    )

    assert status == 503
    assert payload["ok"] is False
    assert payload["error_type"] == "visitor_answer_unavailable"
    assert payload["response"].strip()
    assert payload["retryable"] is True


def test_upstream_5xx_with_nonanswer_body_is_replaced_by_explicit_notice():
    payload, status = apply_response_floor_boundary(
        QUERY,
        {
            "ok": False,
            "query": QUERY,
            "response": "upstream provider exhausted",
            "error_type": "provider_exhausted",
        },
        503,
    )

    assert status == 503
    assert payload["error_type"] == "visitor_answer_unavailable"
    assert NOTICE in payload["response"]
    assert "upstream provider exhausted" not in payload["response"]


def test_valid_passed_substantive_recovery_is_not_replaced_by_notice():
    answer = (
        "Tokyo is the capital of Japan. It is the seat of Japan's national government, "
        "including the National Diet, the Prime Minister's Office, and the Supreme Court. "
        "The city became the imperial capital in the nineteenth century, and it remains "
        "the country's principal political and administrative centre."
    )
    payload, status = apply_response_floor_boundary(
        QUERY,
        {
            "ok": True,
            "query": QUERY,
            "response": answer,
            "response_provenance": {
                "class": "deterministic_recovery",
                "provider": "test",
                "model": "test-valid-answer",
            },
            "visitor_transport_recovery": {
                "status": "recovered",
                "answer_recovered": True,
            },
        },
        200,
    )

    assert status == 200
    assert payload["ok"] is True
    assert payload["response"] == answer


def test_explicit_structured_handoff_is_not_replaced_by_failure_notice():
    payload, status = apply_response_floor_boundary(
        QUERY,
        {
            "ok": True,
            "query": QUERY,
            "intent": "GLOSSARY_HANDOFF",
            "handoff_pending": True,
            "response": "",
            "handoff": {"term": "stewardship"},
        },
        200,
    )

    assert status == 200
    assert payload["ok"] is True
    assert payload["handoff_pending"] is True
    assert payload["response"] == ""
