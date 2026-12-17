"""ASGI behavioral regressions for bounded visitor JSON response capture."""
from __future__ import annotations

import asyncio
import hashlib
import json

import main


def test_outer_boundary_replaces_multichunk_oversize_json_and_receipts_exact_error(monkeypatch):
    sent = []
    receipts = []
    query_body = b'{"query":"test overflow path"}'
    chunks = [
        b'{"response":"' + b"x" * (main._GUIDE_MAX_VISITOR_RESPONSE_CAPTURE_BYTES // 2),
        b"x" * (main._GUIDE_MAX_VISITOR_RESPONSE_CAPTURE_BYTES // 2) + b'"}',
    ]

    async def receive():
        return {"type": "http.request", "body": query_body, "more_body": False}

    async def send(message):
        sent.append(message)

    async def downstream(scope, receive, wrapped_send):
        await wrapped_send({
            "type": "http.response.start",
            "status": 200,
            "headers": [(b"content-type", b"application/json"),
                        (b"content-length", b"999999999")],
        })
        for chunk in chunks:
            await wrapped_send({"type": "http.response.body", "body": chunk, "more_body": True})
        await wrapped_send({"type": "http.response.body", "body": b"", "more_body": False})

    def receipt(**kwargs):
        receipts.append(kwargs)
        return {"state": "not_configured", "durability": "none"}

    monkeypatch.setattr(main, "_use_request_boundary", downstream)
    monkeypatch.setattr(
        "guide_terminal_receipt_store.persist_terminal_receipt", receipt
    )
    asyncio.run(main._guide_outer_visitor_response_boundary(
        {"type": "http", "method": "POST", "path": "/api/query"},
        receive, send,
    ))

    starts = [m for m in sent if m["type"] == "http.response.start"]
    bodies = [m for m in sent if m["type"] == "http.response.body"]
    assert len(starts) == 1
    assert starts[0]["status"] == 502
    assert dict(starts[0]["headers"])[b"content-length"] == str(len(bodies[0]["body"])).encode()
    assert len(bodies) == 1
    payload = json.loads(bodies[0]["body"])
    assert payload["error"] == "visitor_response_too_large"
    assert receipts
    assert receipts[-1]["http_status"] == 502
    assert receipts[-1]["response_completed"] is True
    assert receipts[-1]["response_sha256"] == hashlib.sha256(bodies[0]["body"]).hexdigest()
    # The request ledger classifies this transport/finalization failure as
    # request_error; the visitor payload itself remains the specific 502.
    assert receipts[-1]["terminal_disposition"] == "request_error"


def test_outer_boundary_overflow_send_failure_does_not_claim_completion_or_digest(monkeypatch):
    receipts = []
    calls = 0
    query_body = b'{"query":"test overflow send failure"}'

    async def receive():
        return {"type": "http.request", "body": query_body, "more_body": False}

    async def downstream(scope, receive, wrapped_send):
        await wrapped_send({
            "type": "http.response.start", "status": 200,
            "headers": [(b"content-type", b"application/json")],
        })
        await wrapped_send({
            "type": "http.response.body",
            "body": b"x" * (main._GUIDE_MAX_VISITOR_RESPONSE_CAPTURE_BYTES + 1),
            "more_body": False,
        })

    async def failing_send(message):
        nonlocal calls
        calls += 1
        if calls == 2:
            raise ConnectionError("test client disconnect")

    def receipt(**kwargs):
        receipts.append(kwargs)
        return {"state": "not_configured", "durability": "none"}

    monkeypatch.setattr(main, "_use_request_boundary", downstream)
    monkeypatch.setattr(
        "guide_terminal_receipt_store.persist_terminal_receipt", receipt
    )
    try:
        asyncio.run(main._guide_outer_visitor_response_boundary(
            {"type": "http", "method": "POST", "path": "/api/query"},
            receive, failing_send,
        ))
    except ConnectionError:
        pass
    else:
        raise AssertionError("overflow error send failure must propagate")
    assert receipts
    assert receipts[-1]["http_status"] == 502
    assert receipts[-1]["response_completed"] is False
    assert receipts[-1]["response_sha256"] is None
