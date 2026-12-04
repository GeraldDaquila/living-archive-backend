"""Injected mock transport-to-acceptance pipeline for candidate-only integration tests.

All boundaries are explicit callbacks. This module never imports Provider Bank,
performs network I/O, or claims that callback receipts prove physical origin.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable
import hashlib

from transport_origin_attestation import TransportInvocation


VALID_TERMINALS = frozenset({"accepted", "callback_error"})


def _digest(data: object) -> str | None:
    return hashlib.sha256(data).hexdigest() if isinstance(data, bytes) else None


@dataclass(frozen=True)
class MockAttempt:
    """Payload-free per-attempt result; retain digest/length, not response bytes."""
    invocation_id: str
    provider: str
    model: str
    response_byte_length: int | None
    response_sha256: str | None
    extracted_byte_length: int | None
    extracted_sha256: str | None
    accepted: bool
    terminal: str

    def __post_init__(self) -> None:
        for name, value in (("invocation_id", self.invocation_id),
                            ("provider", self.provider), ("model", self.model)):
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} must be non-empty text")
        if not isinstance(self.accepted, bool):
            raise TypeError("accepted must be boolean")
        if not isinstance(self.terminal, str) or self.terminal not in VALID_TERMINALS:
            raise ValueError("terminal must be one of the closed mock dispositions")
        for name, value in (("response_byte_length", self.response_byte_length),
                            ("extracted_byte_length", self.extracted_byte_length)):
            if value is not None and (not isinstance(value, int) or isinstance(value, bool) or value < 0):
                raise ValueError(f"{name} must be a non-negative integer or None")
        for name, value in (("response_sha256", self.response_sha256),
                            ("extracted_sha256", self.extracted_sha256)):
            if value is not None and (not isinstance(value, str) or len(value) != 64
                                      or any(char not in "0123456789abcdef" for char in value)):
                raise ValueError(f"{name} must be a lowercase SHA-256 hex digest or None")
        if (self.response_byte_length is None) != (self.response_sha256 is None):
            raise ValueError("response length and digest evidence must be present together")
        if (self.extracted_byte_length is None) != (self.extracted_sha256 is None):
            raise ValueError("extracted length and digest evidence must be present together")
        if self.accepted:
            if self.terminal != "accepted" or self.extracted_sha256 is None:
                raise ValueError("accepted attempt requires accepted terminal and extracted-byte evidence")
        elif self.terminal != "callback_error":
            raise ValueError("rejected attempt requires callback_error terminal")


@dataclass(frozen=True)
class MockPipelineResult:
    attempts: tuple[MockAttempt, ...]
    selected_invocation_id: str
    accepted_bytes: bytes

    def __post_init__(self) -> None:
        if not isinstance(self.attempts, tuple) or not 1 <= len(self.attempts) <= 8:
            raise ValueError("attempts must be a tuple of 1 through 8 records")
        if not isinstance(self.selected_invocation_id, str) or not self.selected_invocation_id.strip():
            raise ValueError("selected_invocation_id must be non-empty text")
        if not isinstance(self.accepted_bytes, bytes):
            raise TypeError("accepted_bytes must be bytes")
        if any(not isinstance(attempt, MockAttempt) for attempt in self.attempts):
            raise TypeError("attempt history must contain only MockAttempt records")
        ids = [attempt.invocation_id for attempt in self.attempts]
        if len(ids) != len(set(ids)):
            raise ValueError("attempt history must have unique invocation identities")
        selected = [attempt for attempt in self.attempts
                    if attempt.invocation_id == self.selected_invocation_id]
        if len(selected) != 1 or not selected[0].accepted:
            raise ValueError("selected invocation must identify exactly one accepted attempt")
        accepted_attempts = [attempt for attempt in self.attempts if attempt.accepted]
        if len(accepted_attempts) != 1:
            raise ValueError("attempt history must contain exactly one accepted attempt")
        if selected[0] is not self.attempts[-1]:
            raise ValueError("selected acceptance must terminate the attempt history")
        if selected[0].extracted_byte_length != len(self.accepted_bytes):
            raise ValueError("accepted bytes length does not match selected attempt evidence")
        if selected[0].extracted_sha256 != _digest(self.accepted_bytes):
            raise ValueError("accepted bytes digest does not match selected attempt evidence")


@dataclass(frozen=True)
class MockAttemptDiagnostic:
    """Payload-free attempt summary retained only on pipeline exhaustion."""
    invocation_id: str
    provider: str
    model: str
    accepted: bool
    terminal: str

    def __post_init__(self) -> None:
        for name, value in (( "invocation_id", self.invocation_id),
                            ("provider", self.provider), ("model", self.model)):
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} must be non-empty text")
        if not isinstance(self.accepted, bool):
            raise TypeError("accepted must be boolean")
        if not isinstance(self.terminal, str) or self.terminal not in VALID_TERMINALS:
            raise ValueError("terminal must be one of the closed mock dispositions")
        if self.accepted and self.terminal != "accepted":
            raise ValueError("accepted diagnostic requires accepted terminal")
        if not self.accepted and self.terminal != "callback_error":
            raise ValueError("rejected diagnostic requires callback_error terminal")


class MockPipelineError(RuntimeError):
    """Exhausted mock run with bounded, content-free attempt diagnostics."""
    def __init__(self, attempts: tuple[MockAttemptDiagnostic, ...]):
        if not isinstance(attempts, tuple) or not 1 <= len(attempts) <= 8:
            raise ValueError("exhaustion diagnostics must be a tuple of 1 through 8 attempts")
        if any(not isinstance(item, MockAttemptDiagnostic) for item in attempts):
            raise TypeError("exhaustion diagnostics must contain only MockAttemptDiagnostic records")
        ids = [item.invocation_id for item in attempts]
        if len(ids) != len(set(ids)):
            raise ValueError("exhaustion diagnostics require unique invocation identities")
        if any(item.accepted for item in attempts):
            raise ValueError("exhaustion diagnostics cannot contain an accepted attempt")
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
    callback. Every retry gets a new invocation. This seam does not synthesize
    response/body/decode/parse phase receipts: its transport callback only
    supplies mock bytes. The exact extracted bytes are passed to acceptance,
    which must return literal True. Returned attempt summaries retain hashes and
    lengths only; raw response/extraction payloads are not copied into history.
    The selected accepted bytes are returned separately for the mock consumer.
    """
    for name, value in (("provider", provider), ("model", model)):
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{name} must be non-empty text")
    if not callable(transport) or not callable(extract) or not callable(accept):
        raise TypeError("transport, extract, and accept must be callable")
    if not isinstance(max_attempts, int) or isinstance(max_attempts, bool) or not 1 <= max_attempts <= 8:
        raise ValueError("max_attempts must be an integer from 1 through 8")
    attempts = []

    for _ in range(max_attempts):
        invocation = TransportInvocation(provider, model)
        invocation.enter()
        response = None
        extracted = None
        accepted = False
        terminal = "callback_error"
        try:
            response = transport()
            if not isinstance(response, bytes):
                raise TypeError("transport callback must return bytes")
            extracted = extract(response)
            if not isinstance(extracted, bytes):
                raise TypeError("extract callback must return explicit bytes")
            if accept(extracted) is not True:
                raise ValueError("accept callback must return literal True")
            accepted = True
            terminal = "accepted"
        except Exception:
            # Do not retain exception type, text, request content, or secrets.
            terminal = "callback_error"

        attempts.append(MockAttempt(
            invocation.invocation_id, invocation.provider, invocation.model,
            len(response) if isinstance(response, bytes) else None, _digest(response),
            len(extracted) if isinstance(extracted, bytes) else None, _digest(extracted),
            accepted, terminal,
        ))
        if accepted:
            ids = [item.invocation_id for item in attempts]
            if len(ids) != len(set(ids)):
                raise ValueError("retry attempts reused invocation identity")
            return MockPipelineResult(tuple(attempts), invocation.invocation_id,
                                      extracted)

    diagnostics = tuple(MockAttemptDiagnostic(item.invocation_id, item.provider,
        item.model, item.accepted, item.terminal) for item in attempts)
    raise MockPipelineError(diagnostics)
