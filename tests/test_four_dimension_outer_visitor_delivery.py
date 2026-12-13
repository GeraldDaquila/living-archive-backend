"""Actual outer /api/query delivery regression for non-exact four-dimension recovery.

Uses a query variant so frozen exact Gold Star authority is not invoked. Injects a
validated recovery at the inner request seam, then runs the real outer visitor
response boundary through composition, response-floor checks, metadata
reconciliation, and JSON serialization. No provider or production call.
"""
import asyncio
import json
import difflib

import main
import general_guide_composition
from four_dimension_integration_contract import (
    four_dimension_integration_recovery_response,
)

QUESTION = (
    "What does integration mean across cognitive, emotional, ethical, "
    "and spiritual dimensions in practical life?"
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
    original_finalizer_inner = main._guide_finalize_visitor_payload_inner
    original_restore_doorway = main._guide_restore_verified_doorway
    original_enforce_contracts = general_guide_composition.enforce_response_contracts
    finalizer_observation = {}

    def observe_inner_finalizer(payload, query):
        before = str(payload.get("response") or payload.get("answer") or "") if isinstance(payload, dict) else ""
        result = original_finalizer_inner(payload, query)
        after = str(result.get("response") or result.get("answer") or "") if isinstance(result, dict) else ""
        matcher = difflib.SequenceMatcher(a=before, b=after, autojunk=False)
        edits = [
            {"tag": tag, "before": before[i1:i2], "after": after[j1:j2]}
            for tag, i1, i2, j1, j2 in matcher.get_opcodes()
            if tag != "equal"
        ]
        finalizer_observation.update({"before_chars": len(before), "after_chars": len(after), "edits": edits[:8], "processing": result.get("processing") if isinstance(result, dict) else None})
        return result

    def observe_restore_doorway(payload, query):
        before = str(payload.get("response") or payload.get("answer") or "") if isinstance(payload, dict) else ""
        result = original_restore_doorway(payload, query)
        after = str(result.get("response") or result.get("answer") or "") if isinstance(result, dict) else ""
        matcher = difflib.SequenceMatcher(a=before, b=after, autojunk=False)
        edits = [
            {"tag": tag, "before": before[i1:i2], "after": after[j1:j2]}
            for tag, i1, i2, j1, j2 in matcher.get_opcodes()
            if tag != "equal"
        ]
        finalizer_observation["doorway_restore"] = {"before_chars": len(before), "after_chars": len(after), "edits": edits[:8]}
        return result

    def observe_enforce_contracts(query, response):
        result = original_enforce_contracts(query, response)
        finalizer_observation["enforce_response_contracts"] = {
            "input_chars": len(str(response or "")),
            "output_chars": len(str(result or "")),
            "input_has_real_paragraphs": "\n\n" in str(response or ""),
            "output_has_real_paragraphs": "\n\n" in str(result or ""),
            "output_has_literal_backslash_n": r"\n" in str(result or ""),
        }
        return result

    try:
        general_guide_composition.enforce_response_contracts = observe_enforce_contracts
        main._use_request_boundary = inner
        main._guide_finalize_visitor_payload_inner = observe_inner_finalizer
        main._guide_restore_verified_doorway = observe_restore_doorway
        await main._guide_outer_visitor_response_boundary(
            {"type": "http", "method": "POST", "path": "/api/query",
             "headers": [(b"content-type", b"application/json")]},
            receive, send,
        )
    finally:
        main._use_request_boundary = original_inner
        main._guide_finalize_visitor_payload_inner = original_finalizer_inner
        main._guide_restore_verified_doorway = original_restore_doorway
        general_guide_composition.enforce_response_contracts = original_enforce_contracts

    start = next(item for item in sent if item.get("type") == "http.response.start")
    body = b"".join(
        item.get("body", b"") for item in sent
        if item.get("type") == "http.response.body"
    )
    return start["status"], json.loads(body), recovery, finalizer_observation


def test_four_dimension_recovery_survives_real_outer_serialization_and_floor():
    status, delivered, recovery, finalizer_observation = asyncio.run(_deliver_four_dimension_recovery())
    print("FOUR_DIMENSION_INNER_FINALIZER_DIFF=" + json.dumps(finalizer_observation, ensure_ascii=False, sort_keys=True))

    assert status == 200
    assert delivered["ok"] is True
    assert delivered["query"] == QUESTION
    assert delivered["response"] == recovery
    assert delivered["answer"] == recovery
    assert delivered["visitor_transport_recovery"]["status"] == "recovered"
    assert delivered["visitor_transport_recovery"]["answer_recovered"] is True
    assert delivered["visitor_transport_recovery"]["recovery_kind"] == "four_dimension_integration_answer"
    assert delivered["gold_star_v2_quality_floor"]["status"] == "pass"
    assert delivered["gold_star_v2_quality_floor"]["semantic_certification"] is False
    assert delivered["response_provenance"]["class"] == "deterministic_recovery"
    assert delivered["response_provenance"]["llm_invoked"] is False
    assert delivered["answer_basis"]["kind"] == "general_knowledge"
    assert delivered["answer_basis"]["label"] == "Four-dimension conceptual recovery"
    assert "canonical T4 source quotation" in delivered["answer_basis"]["explanation"]
