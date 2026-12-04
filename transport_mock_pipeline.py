"""Injected mock transport-to-acceptance pipeline for candidate-only integration tests.

All boundaries are explicit callbacks. This module never imports Provider Bank,
performs network I/O, or claims that callback receipts prove physical origin.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from transport_origin_attestation import TransportDisposition, TransportInvocation


@dataclass(frozen=True)
class MockAttempt:
    invocation_id: str
    provider: str
    model: str
    response_bytes: bytes | None
    extracted_bytes: bytes | None
    accepted: bool
    terminal: str


@dataclass(frozen=True)
class MockPipelineResult:
    attempts: tuple[MockAttempt, ...]
    selected_invocation_id: str
    accepted_bytes: bytes


@dataclass(frozen=True)
class MockAttemptDiagnostic:
    """Payload-free attempt summary retained only on pipeline exhaustion."""

    invocation_id: str
    provider: str
    model: str
    accepted: bool
    terminal: str


class MockPipelineError(RuntimeError):
    """Exhausted mock run with bounded, content-free attempt diagnostics."""

    def __init__(self, attempts: tuple[MockAttemptDiagnostic, ...]):
        super().__init__("no mock attempt reached exact-byte acceptance")
        self.attempts = attempts


def run_injected_mock_pipeline(
    provider: str,
    model: str,
    transport: Callable[[], bytes],
    extract: Callable[[bytes], bytes],
    accept: Callable[[bytes], bool],
    *,
    max_attempts: int = 2,
) -> MockPipelineResult:
    """Run distinct mock attempts, select first accepted output, fail closed.

    Invocation identity is minted immediately before each injected transport
    callback. Every retry gets a new invocation. The exact extracted bytes are
    passed to the acceptance callback; acceptance must return literal True.
    """
    if not callable(transport) or not callable(extract) or not callable(accept):
        raise TypeError("transport, extract, and accept must be callable")
    if not isinstance(max_attempts, int) or isinstance(max_attempts, bool) or not 1 <= max_attempts <= 8:
        raise ValueError("max_attempts must be an integer from 1 through 8")
    attempts = []

    for _ in range(max_attempts):
        invocation = TransportInvocation(provider, model)
        invocation.enter()  # identity created before transport callback
        response = None
        extracted = None
        accepted = False
        terminal = "transport_error"
        try:
            response = transport()
            if not isinstance(response, bytes):
                raise TypeError("transport callback must return bytes")
            invocation.observe(TransportDisposition.RESPONSE_RECEIVED,
                               response_received=True, http_status=200)
            invocation.observe(TransportDisposition.BODY_COMPLETE,
                               response_received=True, http_status=200)
            invocation.observe(TransportDisposition.DECODE_COMPLETE,
                               response_received=True, http_status=200)
            invocation.finish(TransportDisposition.PARSE_COMPLETE,
                              response_received=True, http_status=200)
            extracted = extract(response)
            if not isinstance(extracted, bytes):
                raise TypeError("extract callback must return explicit bytes")
            accepted_result = accept(extracted)
            if accepted_result is not True:
                raise ValueError("accept callback must return literal True")
            accepted = True
            terminal = "accepted"
        except Exception as exc:
            # Do not retain exception text, request content, or secrets.
            terminal = "callback_error:" + type(exc).__name__

        attempts.append(MockAttempt(invocation.invocation_id, invocation.provider,
                                   invocation.model, response, extracted, accepted,
                                   terminal))
        if accepted:
            ids = [item.invocation_id for item in attempts]
            if len(ids) != len(set(ids)):
                raise ValueError("retry attempts reused invocation identity")
            return MockPipelineResult(tuple(attempts), invocation.invocation_id,
                                      extracted)

    diagnostics = tuple(MockAttemptDiagnostic(item.invocation_id, item.provider,
        item.model, item.accepted, item.terminal) for item in attempts)
    raise MockPipelineError(diagnostics)
