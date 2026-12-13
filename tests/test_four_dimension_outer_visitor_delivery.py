"""Actual outer /api/query delivery regression for four-dimension deterministic recovery.

Injects a validated recovery at the inner request seam, then runs the real outer
visitor response boundary through final composition, response-floor checks,
metadata reconciliation, and JSON serialization. No provider or production call.
"""
import asyncio
import json

import main
from four_dimension_integration_contract import (
    four_dimension_integration_recovery_response,
)

QUESTION = (
    "What does integration mean across cognitive, emotional, ethical, "
    "and spiritual dimensions?"
)


async def _deliver_four_dimension_recovery():
    recovery = four_dimension_integration_recovery_response()
    candidate = {
        "ok": True,
        "query": QUESTION,
        "intent": "TOPICAL_INQUIRY",
        "response": recovery,
        "answer": recovery,
        "recommendation": None,
        "canonical_doorway": None,
        "answer_basis": {
            "kind": "general_knowledge",
            "label": "Four-dimension conceptual recovery",
            "explanation": (
                "Validated deterministic conceptual recovery. This is not a "
                "canonical T4 source quotation or Gold Star answer."
            ),
        },
        "response_provenance": {
            "class": "deterministic_recovery",
            "provider": "four_dimension_integration_contract",
            "model": None,
            "quality_adjusted_llm_eligible": False,
            "llm_invoked": False,
        },
        "visitor_transport_recovery": {
            "status": "recovered",
            "answer_recovered": True,
            "recovery_kind": "four_dimension_integration_answer",
            "recovery_source": "registered_deterministic_recovery",
        },
        "processing": "four_dimension_integration_recovery",
        "route_source": "qa_injected_inner_recovery",
    }

    async def inner(scope, receive, send):
        # The outer boundary has already created the real request-local ledger.
        # The normal composer would increment its attempt counter here.
        main._gold_star_ledger.begin_composition_attempt()
        body = json.dumps(candidate).encode("utf-8")
        await send({
            "type": "http.response.start",
            "status": 200,
            "headers": [(b"content-type", b"application/json"),
                        (b"content-length", str(len(body)).encode())],
        })
        await send({"type": "http.response.body", "body": body, "more_body": False})

    sent = []

    async def receive():
        body = json.dumps({"query": QUESTION}).encode("utf-8")
        return {"type": "http.request", "body": body, "more_body": False}

    async def send(message):
        sent.append(message)

    original_inner = main._use_request_boundary
    try:
        main._use_request_boundary = inner
        await main._guide_outer_visitor_response_boundary(
            {"type": "http", "method": "POST", "path": "/api/query",
             "headers": [(b"content-type", b"application/json")]},
            receive, send,
        )
    finally:
        main._use_request_boundary = original_inner

    start = next(item for item in sent if item.get("type") == "http.response.start")
    body = b"".join(
        item.get("body", b"") for item in sent
        if item.get("type") == "http.response.body"
    )
    return start["status"], json.loads(body), recovery


def test_four_dimension_recovery_survives_real_outer_serialization_and_floor():
    status, delivered, recovery = asyncio.run(_deliver_four_dimension_recovery())

    assert status == 200
    assert delivered["ok"] is True
    assert delivered["query"] == QUESTION
    # The real outer boundary applies its visitor-language normalization and
    # may perform canonical doorway discovery. Assert substantive answer
    # preservation rather than byte-for-byte identity with the injected seam.
    delivered_response = delivered["response"]
    assert isinstance(delivered_response, str) and len(delivered_response) >= len(recovery) - 32
    for concept in ("cognitive integration", "emotional integration", "ethical integration", "spiritual integration", "mutual influence", "not a canonical Living Archive definition"):
        assert concept.casefold() in delivered_response.casefold()
    assert delivered["answer"] == delivered_response
    assert delivered["visitor_transport_recovery"]["status"] == "recovered"
    assert delivered["visitor_transport_recovery"]["answer_recovered"] is True
    assert delivered["visitor_transport_recovery"]["recovery_kind"] == "four_dimension_integration_answer"
    assert delivered["gold_star_v2_quality_floor"]["status"] == "pass"
    assert delivered["gold_star_v2_quality_floor"]["semantic_certification"] is False
    assert delivered["response_provenance"]["class"] == "deterministic_recovery"
    assert delivered["response_provenance"]["llm_invoked"] is False
    assert delivered["answer_basis"]["kind"] == "general_knowledge"
    assert delivered["answer_basis"]["label"] == "Deterministic recovery"
    explanation = delivered["answer_basis"]["explanation"].casefold()
    assert "not attributed to retrieved archive evidence" in explanation
    assert "related continuation" in explanation
    assert "not proof for every claim" in explanation
