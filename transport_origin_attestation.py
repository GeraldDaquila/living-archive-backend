"""Transport-origin attestation primitives for the Provider Bank candidate.

This module is deliberately not imported by provider_bank.py yet. It is an
isolated, deterministic implementation/test seam for review before wiring
real provider adapters. It makes no network calls and emits no logs.

Records prove only that a local adapter declared its transport boundary.
They are not cryptographic provider receipts, nor proof of valid model output
or Provider Bank acceptance.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional
import uuid


class TransportDisposition(str, Enum):
    ENTERED = "entered"
    RESPONSE_RECEIVED = "response_received"
    HTTP_ERROR = "http_error"
    NETWORK_ERROR = "network_error"
    TIMEOUT = "timeout"
    BODY_COMPLETE = "body_complete"
    BODY_READ_ERROR = "body_read_error"
    DECODE_COMPLETE = "decode_complete"
    DECODE_ERROR = "decode_error"
    PARSE_COMPLETE = "parse_complete"
    PARSE_ERROR = "parse_error"
    RESPONSE_METADATA_ERROR = "response_metadata_error"
    UNEXPECTED_HTTP_STATUS = "unexpected_http_status"


@dataclass(frozen=True)
class TransportAttestation:
    invocation_id: str
    provider: str
    model: str
    disposition: TransportDisposition
    response_received: bool = False
    http_status: Optional[int] = None
    _provenance_token: object = field(default=None, repr=False, compare=False)

    def __post_init__(self) -> None:
        if not isinstance(self.invocation_id, str) or not self.invocation_id.strip():
            raise ValueError("attestation requires invocation identity")
        if not isinstance(self.provider, str) or not self.provider.strip():
            raise ValueError("attestation requires provider")
        if not isinstance(self.model, str) or not self.model.strip():
            raise ValueError("attestation requires model")
        if not isinstance(self.response_received, bool):
            raise TypeError("response_received must be boolean")
        if self.http_status is not None and (not isinstance(self.http_status, int) or isinstance(self.http_status, bool)):
            raise TypeError("HTTP status must be an integer")
        if not isinstance(self.disposition, TransportDisposition):
            raise TypeError("disposition must be a TransportDisposition")
        if self.disposition is TransportDisposition.ENTERED:
            if self.response_received or self.http_status is not None:
                raise ValueError("entry event cannot contain response data")
        if self.disposition is TransportDisposition.NETWORK_ERROR or self.disposition is TransportDisposition.TIMEOUT:
            if self.response_received or self.http_status is not None:
                raise ValueError("pre-response failure cannot claim response data")
        if self.disposition is TransportDisposition.RESPONSE_RECEIVED:
            if not self.response_received or self.http_status is None:
                raise ValueError("response disposition requires response and status")
            if not 200 <= self.http_status <= 299:
                raise ValueError("response disposition requires successful HTTP status")
        if self.disposition is TransportDisposition.HTTP_ERROR:
            if not self.response_received or self.http_status is None or not 400 <= self.http_status <= 599:
                raise ValueError("HTTP error disposition requires response and error status")
        if self.disposition is TransportDisposition.RESPONSE_METADATA_ERROR:
            if not self.response_received or self.http_status is not None:
                raise ValueError("response metadata failure requires response and unknown status")
        if self.disposition is TransportDisposition.UNEXPECTED_HTTP_STATUS:
            if not self.response_received or self.http_status is None:
                raise ValueError("unexpected status requires response and status")
            if 200 <= self.http_status <= 299 or 400 <= self.http_status <= 599:
                raise ValueError("unexpected status disposition excludes 2xx and 4xx/5xx")
        post_response = {
            TransportDisposition.BODY_COMPLETE,
            TransportDisposition.BODY_READ_ERROR,
            TransportDisposition.DECODE_COMPLETE,
            TransportDisposition.DECODE_ERROR,
            TransportDisposition.PARSE_COMPLETE,
            TransportDisposition.PARSE_ERROR,
        }
        if self.disposition in post_response:
            if not self.response_received or self.http_status is None:
                raise ValueError("post-response event requires response and status")
            if not 200 <= self.http_status <= 299:
                raise ValueError("post-response event requires successful HTTP status")
        if self.http_status is not None and not 100 <= self.http_status <= 599:
            raise ValueError("HTTP status must be between 100 and 599")
        if self.disposition in {TransportDisposition.NETWORK_ERROR, TransportDisposition.TIMEOUT}:
            if self.response_received or self.http_status is not None:
                raise ValueError("pre-response transport failure cannot claim response")

    @property
    def has_invocation_identity(self) -> bool:
        """Report only that this record carries an ID; not proof of entry."""
        return bool(self.invocation_id)

    @property
    def terminal(self) -> bool:
        """Whether this event closes the invocation lifecycle.

        Intermediate response/body/decode milestones are not terminal. The
        successful terminal milestone is PARSE_COMPLETE; failure dispositions
        close the attempt at whichever stage they occur.
        """
        return self.disposition in {
            TransportDisposition.PARSE_COMPLETE,
            TransportDisposition.HTTP_ERROR,
            TransportDisposition.NETWORK_ERROR,
            TransportDisposition.TIMEOUT,
            TransportDisposition.BODY_READ_ERROR,
            TransportDisposition.DECODE_ERROR,
            TransportDisposition.PARSE_ERROR,
            TransportDisposition.RESPONSE_METADATA_ERROR,
            TransportDisposition.UNEXPECTED_HTTP_STATUS,
        }


class TransportInvocation:
    """One opaque ID per actual adapter transport entry; never for preflight."""

    def __init__(self, provider: str, model: str) -> None:
        if not isinstance(provider, str) or not provider.strip():
            raise TypeError("provider must be a non-empty string")
        if not isinstance(model, str) or not model.strip():
            raise TypeError("model must be a non-empty string")
        self.provider = provider.strip().lower()
        self.model = model.strip()
        self.invocation_id = ""
        self._terminal = False
        self._provenance_token = object()

    def enter(self) -> TransportAttestation:
        if self.invocation_id:
            raise RuntimeError("transport invocation identity already minted")
        self.invocation_id = uuid.uuid4().hex
        return TransportAttestation(
            self.invocation_id, self.provider, self.model,
            TransportDisposition.ENTERED,
            _provenance_token=self._provenance_token,
        )

    def observe(self, disposition: TransportDisposition, *, response_received: bool, http_status: Optional[int]):
        """Create a phase event bound to this invocation's private provenance."""
        if not self.invocation_id:
            raise RuntimeError("phase event before transport entry")
        if self._terminal:
            raise RuntimeError("phase event after invocation terminal")
        if disposition in {
            TransportDisposition.PARSE_COMPLETE,
            TransportDisposition.HTTP_ERROR,
            TransportDisposition.NETWORK_ERROR,
            TransportDisposition.TIMEOUT,
            TransportDisposition.BODY_READ_ERROR,
            TransportDisposition.DECODE_ERROR,
            TransportDisposition.PARSE_ERROR,
            TransportDisposition.RESPONSE_METADATA_ERROR,
            TransportDisposition.UNEXPECTED_HTTP_STATUS,
        }:
            raise ValueError("terminal dispositions must be emitted through finish()")
        return TransportAttestation(
            self.invocation_id, self.provider, self.model, disposition,
            response_received, http_status, self._provenance_token,
        )

    def finish(
        self,
        disposition: TransportDisposition,
        *,
        response_received: bool = False,
        http_status: Optional[int] = None,
    ) -> TransportAttestation:
        if not self.invocation_id:
            raise RuntimeError("terminal transport event before transport entry")
        if self._terminal:
            raise RuntimeError("transport invocation already has terminal disposition")
        if not isinstance(disposition, TransportDisposition):
            raise TypeError("disposition must be a TransportDisposition")
        if disposition not in {
            TransportDisposition.PARSE_COMPLETE,
            TransportDisposition.HTTP_ERROR,
            TransportDisposition.NETWORK_ERROR,
            TransportDisposition.TIMEOUT,
            TransportDisposition.BODY_READ_ERROR,
            TransportDisposition.DECODE_ERROR,
            TransportDisposition.PARSE_ERROR,
            TransportDisposition.RESPONSE_METADATA_ERROR,
            TransportDisposition.UNEXPECTED_HTTP_STATUS,
        }:
            raise ValueError("finish() requires a terminal disposition; use observe() for intermediate phases")
        result = TransportAttestation(
            self.invocation_id, self.provider, self.model, disposition,
            response_received, http_status, self._provenance_token,
        )
        self._terminal = True
        return result


def preflight_denial(provider: str, model: str) -> None:
    """Represent quota/config/credential denial without minting transport ID."""
    raise PermissionError("provider preflight denied")


class TransportAttemptCollector:
    """Caller-owned ordered event collection with per-attempt lifecycle checks.

    Each invocation contributes one ENTERED record followed by exactly one
    terminal record. Multiple attempts (e.g. recovery retry) have different
    IDs. This collector is not a capture verifier: response/output digest
    association and Provider Bank acceptance remain later stages.
    """

    def __init__(self) -> None:
        self._attempts: list[TransportAttestation] = []
        self._states: dict[str, tuple[str, str, str]] = {}

    def record(self, attestation: TransportAttestation) -> None:
        if not isinstance(attestation, TransportAttestation):
            raise TypeError("collector accepts TransportAttestation records only")
        invocation_id = attestation.invocation_id
        state = self._states.get(invocation_id)
        if state is not None and state[0] == "terminal":
            raise ValueError("invocation already has terminal disposition")
        if attestation.disposition is TransportDisposition.ENTERED:
            if state is not None:
                raise ValueError("duplicate transport invocation entry")
            next_state = ("entered", attestation.provider, attestation.model)
        else:
            if state is None or state[0] != "entered":
                raise ValueError("phase event requires one prior entry")
            if (attestation.provider, attestation.model) != (state[1], state[2]):
                raise ValueError("phase provider/model must match entry")
            # Intermediate milestones remain open; only an explicit terminal
            # disposition closes the attempt. RESPONSE_RECEIVED is not terminal.
            next_state = (
                "terminal" if attestation.terminal else "entered",
                state[1], state[2],
            )
        # Commit collector state only after all validation above succeeds.
        self._attempts.append(attestation)
        self._states[invocation_id] = next_state

    def snapshot(self) -> tuple[TransportAttestation, ...]:
        """Return an immutable point-in-time view in physical attempt order."""
        return tuple(self._attempts)

    def incomplete_invocations(self) -> tuple[str, ...]:
        """List IDs without terminal disposition; caller decides fail-closed use."""
        return tuple(
            invocation_id for invocation_id, state in self._states.items()
            if state[0] != "terminal"
        )


def execute_mockable_transport(
    invocation: TransportInvocation,
    collector: TransportAttemptCollector,
    transport_call,
):
    """Run an injected transport boundary and record only bounded metadata.

    This is a deterministic integration seam, not wired to provider_bank.py.
    The callable returns ``(response_object, integer_http_status)``. It may
    raise TimeoutError or another exception; the original exception is
    re-raised unchanged and its text is never copied into the attestation.
    """
    if not callable(transport_call):
        raise TypeError("transport_call must be callable")
    # Attestation is observational here: collector failure must not prevent
    # the transport call or replace its original return/exception. A missing
    # record means downstream attestation acceptance must fail closed.
    def record_best_effort(event):
        try:
            collector.record(event)
        except Exception:
            pass

    record_best_effort(invocation.enter())
    try:
        response, status = transport_call()
    except TimeoutError:
        record_best_effort(invocation.finish(TransportDisposition.TIMEOUT))
        raise
    except Exception:
        record_best_effort(invocation.finish(TransportDisposition.NETWORK_ERROR))
        raise
    if not isinstance(status, int) or isinstance(status, bool):
        # A response object was returned, but the adapter cannot safely
        # attest status; record a bounded post-response failure.
        record_best_effort(invocation.finish(
            TransportDisposition.RESPONSE_METADATA_ERROR, response_received=True
        ))
        raise TypeError("transport returned invalid HTTP status metadata")
    if not 100 <= status <= 599:
        record_best_effort(invocation.finish(
            TransportDisposition.RESPONSE_METADATA_ERROR, response_received=True
        ))
        raise ValueError("transport returned out-of-range HTTP status metadata")
    if 200 <= status <= 299:
        # A successful HTTP response is an intermediate milestone, not a
        # terminal invocation: body read, decode, parse, and acceptance are
        # downstream phases owned by the adapter/consumer.
        record_best_effort(invocation.observe(
            TransportDisposition.RESPONSE_RECEIVED,
            response_received=True, http_status=status
        ))
    elif 400 <= status <= 599:
        record_best_effort(invocation.finish(
            TransportDisposition.HTTP_ERROR,
            response_received=True, http_status=status
        ))
    else:
        record_best_effort(invocation.finish(
            TransportDisposition.UNEXPECTED_HTTP_STATUS,
            response_received=True, http_status=status
        ))
    return response, status

class TransportPhaseCollector:
    """Strict multi-phase validator for one physical HTTP attempt.

    Failure stages are terminal and must match the stage reached: pre-response
    transport errors follow entry; body/decode/parse errors require 2xx headers.
    A response status is retained on every downstream event. No payload or
    exception text is recorded.
    """
    _FAILURE = {
        TransportDisposition.NETWORK_ERROR,
        TransportDisposition.TIMEOUT,
        TransportDisposition.HTTP_ERROR,
        TransportDisposition.UNEXPECTED_HTTP_STATUS,
        TransportDisposition.RESPONSE_METADATA_ERROR,
        TransportDisposition.BODY_READ_ERROR,
        TransportDisposition.DECODE_ERROR,
        TransportDisposition.PARSE_ERROR,
    }

    def __init__(self):
        self._events = []
        self._state = {}
        self._tokens = {}

    def record(self, event: TransportAttestation):
        if not isinstance(event, TransportAttestation):
            raise TypeError("phase collector accepts TransportAttestation only")
        ident = event.invocation_id
        state = self._state.get(ident)
        if state is None:
            if event.disposition is not TransportDisposition.ENTERED:
                raise ValueError("first phase must be transport entry")
            if event._provenance_token is None:
                raise ValueError("entry lacks invocation provenance token")
            if ident in self._tokens:
                raise ValueError("invocation ID already reserved by another lifecycle")
            next_state = (event.provider, event.model, "entered", None)
        else:
            provider, model, phase, status = state
            if event._provenance_token is not self._tokens.get(ident):
                raise ValueError("phase lacks matching invocation provenance")
            if (event.provider, event.model) != (provider, model):
                raise ValueError("phase provider/model mismatch")
            if event.disposition is TransportDisposition.ENTERED:
                raise ValueError("duplicate transport entry")
            if phase == "terminal":
                raise ValueError("event after terminal phase")

            disposition = event.disposition
            if disposition in {TransportDisposition.NETWORK_ERROR, TransportDisposition.TIMEOUT}:
                if phase != "entered" or event.response_received or event.http_status is not None:
                    raise ValueError("pre-response failure must follow entry and claim no response")
                next_state = (provider, model, "terminal", None)
            elif disposition in {TransportDisposition.HTTP_ERROR, TransportDisposition.UNEXPECTED_HTTP_STATUS}:
                if phase != "entered" or not event.response_received or event.http_status is None:
                    raise ValueError("HTTP terminal must follow entry and include response status")
                next_state = (provider, model, "terminal", event.http_status)
            elif disposition is TransportDisposition.RESPONSE_METADATA_ERROR:
                if phase != "entered" or not event.response_received or event.http_status is not None:
                    raise ValueError("response metadata failure requires response with unknown status")
                next_state = (provider, model, "terminal", None)
            elif disposition is TransportDisposition.RESPONSE_RECEIVED:
                if phase != "entered" or not event.response_received or event.http_status is None or not 200 <= event.http_status <= 299:
                    raise ValueError("response headers must follow entry with 2xx status")
                next_state = (provider, model, "headers", event.http_status)
            elif disposition is TransportDisposition.BODY_COMPLETE:
                if phase != "headers" or not event.response_received or event.http_status != status:
                    raise ValueError("body complete must follow headers with matching status")
                next_state = (provider, model, "body", status)
            elif disposition is TransportDisposition.BODY_READ_ERROR:
                if phase != "headers" or not event.response_received or event.http_status != status:
                    raise ValueError("body read failure requires prior headers and matching status")
                next_state = (provider, model, "terminal", status)
            elif disposition is TransportDisposition.DECODE_COMPLETE:
                if phase != "body" or not event.response_received or event.http_status != status:
                    raise ValueError("decode complete must follow body with matching status")
                next_state = (provider, model, "decoded", status)
            elif disposition is TransportDisposition.DECODE_ERROR:
                if phase != "body" or not event.response_received or event.http_status != status:
                    raise ValueError("decode failure requires complete body and matching status")
                next_state = (provider, model, "terminal", status)
            elif disposition is TransportDisposition.PARSE_COMPLETE:
                if phase != "decoded" or not event.response_received or event.http_status != status:
                    raise ValueError("parse complete must follow decode with matching status")
                next_state = (provider, model, "terminal", status)
            elif disposition is TransportDisposition.PARSE_ERROR:
                if phase != "decoded" or not event.response_received or event.http_status != status:
                    raise ValueError("parse failure requires decode and matching status")
                next_state = (provider, model, "terminal", status)
            else:
                raise ValueError("unsupported phase transition")

        # Commit state and event only after all transition checks pass.
        self._state[ident] = next_state
        if state is None:
            self._tokens[ident] = event._provenance_token
        self._events.append(event)

    def snapshot(self):
        return tuple(self._events)

    def incomplete_invocations(self):
        return tuple(ident for ident, state in self._state.items()
                     if state[2] != "terminal")
