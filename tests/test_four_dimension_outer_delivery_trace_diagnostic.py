"""Diagnostic wrapper for the four-dimension outer visitor-delivery QA."""
import asyncio
import json

import main
import gold_star_adjudication_trace
from four_dimension_integration_contract import four_dimension_integration_recovery_response

QUESTION = (
    "What does integration mean across cognitive, emotional, ethical, "
    "and spiritual dimensions?"
)


def test_outer_delivery_trace_validator_reports_failure_reason(monkeypatch):
    recovery = four_dimension_integration_recovery_response()
    candidate = {
        "ok": True, "query": QUESTION, "intent": "TOPICAL_INQUIRY",
        "response": recovery, "answer": recovery,
        "recommendation": None, "canonical_doorway": None,
        "answer_basis": {"kind": "general_knowledge", "label": "Four-dimension conceptual recovery",
                         "explanation": "Deterministic recovery; no canonical source attribution."},
        "response_provenance": {"class": "deterministic_recovery",
                                "provider": "four_dimension_integration_contract",
                                "model": None, "quality_adjusted_llm_eligible": False,
                                "llm_invoked": False},
        "visitor_transport_recovery": {"status": "recovered", "answer_recovered": True,
                                       "recovery_kind": "four_dimension_integration_answer"},
        "processing": "four_dimension_integration_recovery",
        "route_source": "qa_injected_inner_recovery",
    }
    reasons = []
    original_validate = gold_star_adjudication_trace.validate_trace

    def capture(trace):
        result = original_validate(trace)
        if not result.get("valid"):
            reasons.append(result)
        return result

    monkeypatch.setattr(gold_star_adjudication_trace, "validate_trace", capture)

    async def inner(scope, receive, send):
        body = json.dumps(candidate).encode()
        await send({"type": "http.response.start", "status": 200,
                    "headers": [(b"content-type", b"application/json"),
                               (b"content-length", str(len(body)).encode())]})
        await send({"type": "http.response.body", "body": body, "more_body": False})

    async def receive():
        return {"type": "http.request", "body": json.dumps({"query": QUESTION}).encode(),
                "more_body": False}

    async def send(message):
        pass

    original_begin_attempt = main._gold_star_ledger.begin_composition_attempt
    monkeypatch.setattr(main, "_use_request_boundary", inner)
    # Use the production ledger API to establish a request-local ordinal for
    # the synthetic inner recovery; do not fabricate trace fields.
    monkeypatch.setattr(
        main._gold_star_ledger,
        "begin_composition_attempt",
        lambda: original_begin_attempt(),
    )
    try:
        asyncio.run(main._guide_outer_visitor_response_boundary(
            {"type": "http", "method": "POST", "path": "/api/query",
             "headers": [(b"content-type", b"application/json")]},
            receive, send,
        ))
    except RuntimeError as exc:
        assert "final-delivery trace failed validation" in str(exc)
    assert reasons, "Expected validation failure reason to be captured"
    assert reasons[0].get("reason")
    raise AssertionError("OUTER_DELIVERY_TRACE_VALIDATION_DIAGNOSTIC=" + json.dumps(reasons[0], sort_keys=True))
