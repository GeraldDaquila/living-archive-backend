"""ASGI body acquisition disposition regression for the visitor outer boundary."""
from __future__ import annotations

import asyncio

import pytest
import main


def test_body_reader_marks_complete_request():
    messages = iter([
        {"type": "http.request", "body": b'{"query":"safe"}', "more_body": False},
    ])
    body, outcome = asyncio.run(main._use_request_body_with_outcome(lambda: _next(messages)))
    assert body == b'{"query":"safe"}'
    assert outcome == "complete"


def test_body_reader_marks_disconnect_even_after_partial_body():
    messages = iter([
        {"type": "http.request", "body": b'{"query":', "more_body": True},
        {"type": "http.disconnect"},
    ])
    body, outcome = asyncio.run(main._use_request_body_with_outcome(lambda: _next(messages)))
    assert body == b'{"query":'
    assert outcome == "disconnect"


def test_body_reader_classifies_receive_exception_without_exception_text():
    async def broken_receive():
        raise RuntimeError("must not leak request content or exception message")
    body, outcome = asyncio.run(main._use_request_body_with_outcome(broken_receive))
    assert body == b""
    assert outcome == "error_RuntimeError"
    assert "must not leak" not in outcome


async def _next(messages):
    return next(messages)


def test_outer_boundary_rejects_disconnect_before_downstream_query(monkeypatch):
    sent = []
    messages = iter([
        {"type": "http.request", "body": b'{"query":"partial', "more_body": True},
        {"type": "http.disconnect"},
    ])
    async def receive():
        return next(messages)
    async def send(message):
        sent.append(message)
    async def downstream_must_not_run(scope, receive, send):
        raise AssertionError("incomplete visitor body reached downstream routing")
    monkeypatch.setattr(main, "_use_request_boundary", downstream_must_not_run)
    asyncio.run(main._guide_outer_visitor_response_boundary(
        {"type": "http", "method": "POST", "path": "/api/query"}, receive, send
    ))
    assert sent[0]["type"] == "http.response.start"
    assert sent[0]["status"] == 400
    assert sent[1]["type"] == "http.response.body"
    assert b"request_body_incomplete" in sent[1]["body"]


def test_incomplete_request_terminal_path_emits_receipt(monkeypatch):
    sent = []
    receipts = []
    messages = iter([
        {"type": "http.request", "body": b'{"query":"partial', "more_body": True},
        {"type": "http.disconnect"},
    ])
    async def receive(): return next(messages)
    async def send(message): sent.append(message)
    import guide_terminal_receipt_store
    monkeypatch.setattr(guide_terminal_receipt_store, "persist_terminal_receipt",
        lambda **kwargs: receipts.append(kwargs) or {"state":"persisted","durability":"postgres"})
    monkeypatch.setattr(main, "_use_request_boundary",
        lambda *args: (_ for _ in ()).throw(AssertionError("downstream invoked")))
    asyncio.run(main._guide_outer_visitor_response_boundary(
        {"type":"http","method":"POST","path":"/api/query"}, receive, send))
    assert len(receipts) == 1
    assert receipts[0]["body_read_outcome"] == "disconnect"
    assert receipts[0]["http_status"] == 400
    assert receipts[0]["response_completed"] is True
    assert receipts[0]["terminal_disposition"] == "request_body_incomplete"
    assert receipts[0]["response_sha256"] is not None
    assert "query" not in receipts[0]


def test_outer_boundary_rejects_malformed_json_with_receipt(monkeypatch):
    sent = []
    receipts = []
    async def receive():
        return {"type": "http.request", "body": b'{"query":', "more_body": False}
    async def send(message):
        sent.append(message)
    import guide_terminal_receipt_store
    monkeypatch.setattr(guide_terminal_receipt_store, "persist_terminal_receipt",
        lambda **kwargs: receipts.append(kwargs) or {"state":"persisted","durability":"postgres"})
    monkeypatch.setattr(main, "_use_request_boundary",
        lambda *args: (_ for _ in ()).throw(AssertionError("malformed body reached routing")))
    asyncio.run(main._guide_outer_visitor_response_boundary(
        {"type":"http","method":"POST","path":"/api/query"}, receive, send))
    assert sent[0]["status"] == 400
    assert b"malformed_request_json" in sent[1]["body"]
    assert len(receipts) == 1
    assert receipts[0]["terminal_disposition"] == "malformed_request_json"
    assert receipts[0]["response_completed"] is True
    assert receipts[0]["response_sha256"] is not None


def test_outer_boundary_rejects_non_object_json_with_receipt(monkeypatch):
    sent = []
    receipts = []
    async def receive():
        return {"type": "http.request", "body": b'["query"]', "more_body": False}
    async def send(message):
        sent.append(message)
    import guide_terminal_receipt_store
    monkeypatch.setattr(guide_terminal_receipt_store, "persist_terminal_receipt",
        lambda **kwargs: receipts.append(kwargs) or {"state":"persisted","durability":"postgres"})
    monkeypatch.setattr(main, "_use_request_boundary",
        lambda *args: (_ for _ in ()).throw(AssertionError("non-object payload reached routing")))
    asyncio.run(main._guide_outer_visitor_response_boundary(
        {"type":"http","method":"POST","path":"/api/query"}, receive, send))
    assert sent[0]["status"] == 400
    assert b"request_payload_not_object" in sent[1]["body"]
    assert len(receipts) == 1
    assert receipts[0]["terminal_disposition"] == "request_payload_not_object"
    assert receipts[0]["response_completed"] is True
    assert receipts[0]["response_sha256"] is not None


def test_incomplete_body_send_failure_receipt_marks_not_completed(monkeypatch):
    receipts = []
    messages = iter([
        {"type": "http.request", "body": b'{"query":', "more_body": True},
        {"type": "http.disconnect"},
    ])
    async def receive():
        return next(messages)
    async def send(message):
        if message["type"] == "http.response.body":
            raise OSError("transport failed")
    import guide_terminal_receipt_store
    monkeypatch.setattr(guide_terminal_receipt_store, "persist_terminal_receipt",
        lambda **kwargs: receipts.append(kwargs) or {"state":"persisted","durability":"postgres"})
    monkeypatch.setattr(main, "_use_request_boundary",
        lambda *args: (_ for _ in ()).throw(AssertionError("downstream invoked")))
    try:
        asyncio.run(main._guide_outer_visitor_response_boundary(
            {"type":"http","method":"POST","path":"/api/query"}, receive, send))
    except OSError:
        pass
    else:
        raise AssertionError("transport send failure should propagate")
    assert len(receipts) == 1
    assert receipts[0]["response_completed"] is False
    assert receipts[0]["response_sha256"] is None
    assert receipts[0]["body_read_outcome"] == "disconnect"



def test_empty_request_body_is_rejected_with_receipt_before_downstream(monkeypatch):
    sent = []
    receipts = []
    async def receive():
        return {"type": "http.request", "body": b"", "more_body": False}
    async def send(message):
        sent.append(message)
    async def downstream_must_not_run(scope, receive, send):
        raise AssertionError("empty visitor body reached downstream routing")
    def receipt(**kwargs):
        receipts.append(kwargs)
        return {"state": "not_configured", "durability": "none"}
    monkeypatch.setattr(main, "_use_request_boundary", downstream_must_not_run)
    monkeypatch.setattr("guide_terminal_receipt_store.persist_terminal_receipt", receipt)
    asyncio.run(main._guide_outer_visitor_response_boundary(
        {"type": "http", "method": "POST", "path": "/api/query"}, receive, send
    ))
    assert sent[0]["status"] == 400
    assert b"empty_request_body" in sent[1]["body"]
    assert receipts[0]["terminal_disposition"] == "empty_request_body"



def test_normal_terminal_send_failure_does_not_digest_or_mask_send_error(monkeypatch):
    receipts = []
    calls = 0
    async def receive():
        return {"type": "http.request", "body": b'{"query":"x"}', "more_body": False}
    async def downstream(scope, receive, send):
        await send({"type":"http.response.start","status":200,"headers":[(b"content-type",b"application/json")]})
        await send({"type":"http.response.body","body":b'{"ok":true}',"more_body":False})
    async def failing_send(message):
        nonlocal calls
        calls += 1
        if calls >= 2:
            raise ConnectionError("client disconnected during response send")
    def receipt(**kwargs):
        receipts.append(kwargs)
        return {"state":"not_configured","durability":"none"}
    monkeypatch.setattr(main, "_use_request_boundary", downstream)
    monkeypatch.setattr("guide_terminal_receipt_store.persist_terminal_receipt", receipt)
    with pytest.raises(ConnectionError):
        asyncio.run(main._guide_outer_visitor_response_boundary(
            {"type":"http","method":"POST","path":"/api/query"},receive,failing_send
        ))
    assert receipts
    assert receipts[-1]["response_completed"] is False
    assert receipts[-1]["response_sha256"] is None


def test_terminal_receipt_attempt_is_independent_of_classification_failure():
    from pathlib import Path
    source = Path(main.__file__).read_text(encoding="utf-8")
    boundary = source[source.index("async def _guide_outer_visitor_response_boundary"):
                       source.index("app = streaming_entry")]
    classify = boundary.index("_gold_star_ledger.classify_request_disposition(")
    classify_failure = boundary.index("except Exception as _classification_exc:", classify)
    receipt_attempt = boundary.index("_persist_guide_terminal_receipt_off_loop(", classify_failure)
    telemetry = boundary.index("_emit_guide_outcome(", classify_failure)
    assert classify < classify_failure < receipt_attempt
    # The off-loop receipt writer is invoked after classification recovery.
    assert telemetry < receipt_attempt
    assert "classification_error_" in boundary[classify_failure:receipt_attempt]



def test_receipt_request_id_survives_ledger_context_read_failure():
    from pathlib import Path
    source = Path(main.__file__).read_text(encoding="utf-8")
    boundary = source[source.index("async def _guide_outer_visitor_response_boundary"):
                       source.index("app = streaming_entry")]
    assert "_gold_star_request_id = secrets.token_hex(16)" in boundary
    assert "begin_request_context(_gold_star_request_id)" in boundary
    assert 'request_id=str(_ledger_state.get("request_id") or _gold_star_request_id)' in boundary


def test_body_reader_rejects_over_limit_before_buffering_complete_body():
    messages = iter([
        {"type": "http.request", "body": b"x" * (main._GUIDE_MAX_QUERY_BODY_BYTES + 1), "more_body": True},
    ])
    body, outcome = asyncio.run(main._use_request_body_with_outcome(lambda: _next(messages)))
    assert body == b""
    assert outcome == "too_large"


def test_outer_boundary_rejects_oversized_body_with_413_and_receipt(monkeypatch):
    sent = []
    receipts = []
    async def receive():
        return {"type": "http.request", "body": b"x" * (main._GUIDE_MAX_QUERY_BODY_BYTES + 1), "more_body": True}
    async def send(message): sent.append(message)
    monkeypatch.setattr(main, "_use_request_boundary",
        lambda *args: (_ for _ in ()).throw(AssertionError("oversized body reached routing")))
    import guide_terminal_receipt_store
    monkeypatch.setattr(guide_terminal_receipt_store, "persist_terminal_receipt",
        lambda **kwargs: receipts.append(kwargs) or {"state":"not_configured","durability":"none"})
    asyncio.run(main._guide_outer_visitor_response_boundary(
        {"type":"http","method":"POST","path":"/api/query"}, receive, send))
    assert sent[0]["status"] == 413
    assert b"request_body_too_large" in sent[1]["body"]
    assert receipts[0]["body_read_outcome"] == "too_large"
    assert receipts[0]["terminal_disposition"] == "request_body_too_large"
    assert receipts[0]["response_completed"] is True



def test_classification_and_counter_evidence_states_reach_receipt_writer():
    from pathlib import Path
    source = Path(main.__file__).read_text(encoding="utf-8")
    boundary = source[source.index("async def _guide_outer_visitor_response_boundary"):
                       source.index("app = streaming_entry")]
    receipt_call = boundary[boundary.index("_receipt_result = await _persist_guide_terminal_receipt_off_loop("):
                            boundary.index("_receipt_result = await _persist_guide_terminal_receipt_off_loop(")+900]
    assert "classification_evidence_state=_classification_evidence_state" in receipt_call
    assert "counter_evidence_state=_counter_evidence_state" in receipt_call
    assert '_classification_evidence_state = "unavailable"' in boundary
    assert '_counter_evidence_state = "unavailable"' in boundary
