"""ASGI body acquisition disposition regression for the visitor outer boundary."""
from __future__ import annotations

import asyncio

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
