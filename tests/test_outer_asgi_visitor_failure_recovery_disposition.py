"""Outer ASGI terminal disposition integration for visitor failure recovery.

Synthetic JSON is passed through the real outer request boundary; no provider
or retrieval calls are made. This validates telemetry classification at delivery.
"""
import json

import pytest

import gold_star_response_floor
import main


@pytest.mark.asyncio
async def test_outer_asgi_delivered_failure_recovery_gets_terminal_recovery_disposition(monkeypatch):
    events = []

    async def synthetic_inner(scope, receive, send):
        payload = {
            "ok": True,
            "query": "synthetic provider exhaustion",
            "response": (
                "This is a service-limited recovery message, not a substantive answer."
            ),
            "answer_basis": {
                "kind": "general_knowledge",
                "label": "Bounded recovery orientation",
                "explanation": "No provider answer or canonical source was verified.",
            },
            "response_provenance": {
                "class": "visitor_failure_recovery",
                "provider": "provider_independent_visitor_recovery",
                "model": None,
                "llm_invoked": False,
            },
            "processing": "visitor_failure_containment",
        }
        body = json.dumps(payload).encode("utf-8")
        await send({
            "type": "http.response.start",
            "status": 200,
            "headers": [(b"content-type", b"application/json"),
                        (b"content-length", str(len(body)).encode())],
        })
        await send({"type": "http.response.body", "body": body, "more_body": False})

    monkeypatch.setattr(main, "_use_request_boundary", synthetic_inner)
    monkeypatch.setattr(main, "_guide_finalize_visitor_payload", lambda payload, _query: payload)
    monkeypatch.setattr(main, "_gold_star_attach_route_context", lambda payload, *_args: payload)
    monkeypatch.setattr(main, "_guide_enforce_terminal_doorway_policy", lambda payload, _query: payload)
    monkeypatch.setattr(main, "_guide_sync_power_responsibility_final_metadata", lambda payload: payload)
    monkeypatch.setattr(main, "_guide_reconcile_verified_doorway_recovery", lambda payload: payload)
    monkeypatch.setattr(main, "_final_exact_gold_standard_authority", lambda _query: None)
    monkeypatch.setattr(main.general_guide_composition, "_requires_substantive_answer_contract", lambda _query: False)
    monkeypatch.setattr(
        gold_star_response_floor,
        "apply_response_floor_boundary",
        lambda _query, payload, status, **_kwargs: (payload, status),
    )
    monkeypatch.setattr(main, "_emit_guide_outcome", lambda event, **fields: events.append((event, fields)))

    sent = []

    async def receive():
        return {"type": "http.request", "body": b'{"query":"synthetic provider exhaustion"}', "more_body": False}

    async def send(message):
        sent.append(message)

    await main._guide_outer_visitor_response_boundary(
        {"type": "http", "method": "POST", "path": "/api/query",
         "headers": [(b"content-type", b"application/json")]},
        receive, send,
    )

    body = b"".join(m.get("body", b"") for m in sent if m.get("type") == "http.response.body")
    delivered = json.loads(body)
    assert delivered["ok"] is True
    assert delivered["response_provenance"]["class"] == "visitor_failure_recovery"
    assert delivered["response_provenance"]["llm_invoked"] is False
    assert "not a substantive answer" in delivered["response"]

    terminal = [fields for event, fields in events if event == "gold_star_request_terminal"]
    assert len(terminal) == 1
    assert terminal[0]["eligibility_disposition"] == "visitor_failure_recovery"
    assert terminal[0]["terminal_state"] == "no_composition_attempt"
    assert terminal[0]["gold_star_seam_reached"] is False
    assert terminal[0]["request_id"] == delivered["request_correlation_id"]
