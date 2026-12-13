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
    validations = []
    original_validate = gold_star_adjudication_trace.validate_trace

    def capture(trace):
        result = original_validate(trace)
        validations.append(result)
        return result

    monkeypatch.setattr(gold_star_adjudication_trace, "validate_trace", capture)

    async def inner(scope, receive, send):
        # Enter after the outer boundary establishes its request-local context.
        main._gold_star_ledger.begin_composition_attempt()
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

    monkeypatch.setattr(main, "_use_request_boundary", inner)
    try:
        asyncio.run(main._guide_outer_visitor_response_boundary(
            {"type": "http", "method": "POST", "path": "/api/query",
             "headers": [(b"content-type", b"application/json")]},
            receive, send,
        ))
    except RuntimeError as exc:
        # The request-local attempt is now initialized correctly. Any later
        # RuntimeError must be investigated separately, not called trace failure.
        assert "final-delivery trace failed validation" not in str(exc)
    assert validations, "Expected final-delivery trace validation to execute"
    assert validations[-1].get("valid") is True, (
        "OUTER_DELIVERY_TRACE_VALIDATION=" + json.dumps(validations[-1], sort_keys=True)
    )
