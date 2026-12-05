"""Candidate-only Stage A lifecycle schema for transport/body progress.

This module is an isolated deterministic contract prototype. It is not wired
into provider adapters or Provider Bank and does not authenticate physical
transport origin. Events are caller-submitted consistency records.
"""
from dataclasses import dataclass
from enum import Enum


class StageAEventType(str, Enum):
    TRANSPORT_ENTERED = "transport_entered"
    RESPONSE_HEADERS = "response_headers"
    BODY_PROGRESS = "body_progress"
    BODY_COMPLETE = "body_complete"
    BODY_FAILED = "body_failed"
    DECODE_COMPLETE = "decode_complete"
    DECODE_FAILED = "decode_failed"
    PARSE_COMPLETE = "parse_complete"
    PARSE_FAILED = "parse_failed"


@dataclass(frozen=True)
class StageAEvent:
    invocation_id: str
    provider: str
    model: str
    sequence: int
    event_type: StageAEventType
    http_status: int | None = None
    observed_body_bytes: int | None = None
    body_digest: str | None = None

    def __post_init__(self):
        if not all(isinstance(value, str) and value.strip()
                   for value in (self.invocation_id, self.provider, self.model)):
            raise ValueError("event requires non-empty attempt/provider/model identity")
        if isinstance(self.sequence, bool) or not isinstance(self.sequence, int) or self.sequence < 0:
            raise ValueError("sequence must be a nonnegative integer")
        if not isinstance(self.event_type, StageAEventType):
            raise TypeError("event_type must be StageAEventType")
        if self.http_status is not None:
            if isinstance(self.http_status, bool) or not isinstance(self.http_status, int) or not 100 <= self.http_status <= 599:
                raise ValueError("HTTP status must be 100..599")
        if self.observed_body_bytes is not None:
            if isinstance(self.observed_body_bytes, bool) or not isinstance(self.observed_body_bytes, int) or self.observed_body_bytes < 0:
                raise ValueError("body byte count must be nonnegative integer")
        if self.body_digest is not None and (not isinstance(self.body_digest, str) or not self.body_digest.strip()):
            raise ValueError("body digest, when present, must be non-empty text")
        if self.event_type is StageAEventType.TRANSPORT_ENTERED:
            if self.http_status is not None or self.observed_body_bytes is not None or self.body_digest is not None:
                raise ValueError("entry event cannot claim response/body data")
        if self.event_type is StageAEventType.RESPONSE_HEADERS:
            if self.http_status is None:
                raise ValueError("response headers milestone requires HTTP status")
            if self.observed_body_bytes is not None or self.body_digest is not None:
                raise ValueError("headers milestone cannot claim body evidence")
        if self.event_type is StageAEventType.BODY_PROGRESS:
            if self.http_status is None or self.observed_body_bytes is None or self.body_digest is not None:
                raise ValueError("body progress requires status and byte count, but no digest")
        if self.event_type is StageAEventType.BODY_FAILED:
            if self.http_status is None or self.observed_body_bytes is None or self.body_digest is not None:
                raise ValueError("body failure requires status and observed byte count, but no digest")
        if self.event_type is StageAEventType.BODY_COMPLETE:
            if self.http_status is None or self.observed_body_bytes is None or self.body_digest is None:
                raise ValueError("body complete requires status, exact byte count, and complete-body digest")
        if self.event_type in {StageAEventType.DECODE_COMPLETE, StageAEventType.DECODE_FAILED, StageAEventType.PARSE_COMPLETE, StageAEventType.PARSE_FAILED}:
            if self.body_digest is None or self.http_status is None or self.observed_body_bytes is None:
                raise ValueError("decode/parse milestones require status and input digest/length")


class StageALifecycleCollector:
    """Strict per-attempt sequence/state validator; not an origin authenticator."""
    _TERMINAL = {
        StageAEventType.BODY_FAILED, StageAEventType.DECODE_FAILED,
        StageAEventType.PARSE_FAILED, StageAEventType.PARSE_COMPLETE,
    }

    def __init__(self):
        self._events = []
        self._states = {}

    def record(self, event: StageAEvent):
        if not isinstance(event, StageAEvent):
            raise TypeError("collector accepts StageAEvent only")
        ident = event.invocation_id
        current = self._states.get(ident)
        if current is None:
            if event.event_type is not StageAEventType.TRANSPORT_ENTERED or event.sequence != 0:
                raise ValueError("first event must be entry at sequence zero")
            next_state = (event.provider, event.model, 0, "entered", None, 0)
        else:
            provider, model, last_seq, phase, status, bytes_seen = current
            if (event.provider, event.model) != (provider, model):
                raise ValueError("attempt identity mismatch")
            if event.sequence != last_seq + 1:
                raise ValueError("event sequence must increase exactly by one")
            if phase == "terminal":
                raise ValueError("event after terminal outcome")
            kind = event.event_type
            if kind is StageAEventType.RESPONSE_HEADERS:
                if phase != "entered":
                    raise ValueError("headers must follow entry")
                next_state = (provider, model, event.sequence, "headers", event.http_status, 0)
            elif kind is StageAEventType.BODY_PROGRESS:
                if phase not in {"headers", "reading"} or event.http_status != status or event.observed_body_bytes is None:
                    raise ValueError("body progress requires headers, matching status, and byte count")
                if event.observed_body_bytes < bytes_seen:
                    raise ValueError("body byte progress cannot decrease")
                next_state = (provider, model, event.sequence, "reading", status, event.observed_body_bytes)
            elif kind is StageAEventType.BODY_COMPLETE:
                if status is None or not 200 <= status <= 299:
                    raise ValueError("body complete requires successful 2xx response headers")
                if phase not in {"headers", "reading"} or event.http_status != status:
                    raise ValueError("body complete requires headers and matching status")
                if event.observed_body_bytes is None or event.observed_body_bytes < bytes_seen:
                    raise ValueError("body complete byte count must cover prior progress")
                next_state = (provider, model, event.sequence, "body", status, event.observed_body_bytes)
            elif kind is StageAEventType.BODY_FAILED:
                if phase not in {"headers", "reading"} or event.http_status != status:
                    raise ValueError("body failure requires headers and matching status")
                if event.observed_body_bytes is None:
                    raise ValueError("body failure requires observed partial byte count")
                if event.observed_body_bytes < bytes_seen:
                    raise ValueError("body failure count cannot precede observed progress")
                next_state = (provider, model, event.sequence, "terminal", status, event.observed_body_bytes)
            elif kind is StageAEventType.DECODE_COMPLETE:
                if status is None or not 200 <= status <= 299:
                    raise ValueError("decode complete requires successful 2xx response headers")
                if phase != "body" or event.http_status != status:
                    raise ValueError("decode requires complete body and matching status")
                body_event = next(item for item in reversed(self._events) if item.invocation_id == ident and item.event_type is StageAEventType.BODY_COMPLETE)
                if event.body_digest != body_event.body_digest or event.observed_body_bytes != body_event.observed_body_bytes:
                    raise ValueError("decode must bind completed-body digest and length")
                next_state = (provider, model, event.sequence, "decoded", status, bytes_seen)
            elif kind is StageAEventType.DECODE_FAILED:
                if phase != "body" or event.http_status != status:
                    raise ValueError("decode failure requires complete body and matching status")
                body_event = next(item for item in reversed(self._events) if item.invocation_id == ident and item.event_type is StageAEventType.BODY_COMPLETE)
                if event.body_digest != body_event.body_digest or event.observed_body_bytes != body_event.observed_body_bytes:
                    raise ValueError("decode failure must bind completed-body digest and length")
                next_state = (provider, model, event.sequence, "terminal", status, bytes_seen)
            elif kind is StageAEventType.PARSE_COMPLETE:
                if status is None or not 200 <= status <= 299:
                    raise ValueError("parse complete requires successful 2xx response headers")
                if phase != "decoded" or event.http_status != status:
                    raise ValueError("parse requires decode complete and matching status")
                decode_event = next(item for item in reversed(self._events) if item.invocation_id == ident and item.event_type is StageAEventType.DECODE_COMPLETE)
                if event.body_digest != decode_event.body_digest or event.observed_body_bytes != decode_event.observed_body_bytes:
                    raise ValueError("parse must preserve decode-input digest and length")
                next_state = (provider, model, event.sequence, "terminal", status, bytes_seen)
            elif kind is StageAEventType.PARSE_FAILED:
                if phase != "decoded" or event.http_status != status:
                    raise ValueError("parse failure requires decode and matching status")
                decode_event = next(item for item in reversed(self._events) if item.invocation_id == ident and item.event_type is StageAEventType.DECODE_COMPLETE)
                if event.body_digest != decode_event.body_digest or event.observed_body_bytes != decode_event.observed_body_bytes:
                    raise ValueError("parse failure must bind decode-input digest and length")
                next_state = (provider, model, event.sequence, "terminal", status, bytes_seen)
            else:
                raise ValueError("entry cannot recur within an attempt")
        # Only mutate after every validation has succeeded.
        self._events.append(event)
        self._states[ident] = next_state

    def snapshot(self):
        return tuple(self._events)

    def incomplete_invocations(self):
        return tuple(ident for ident, state in self._states.items() if state[3] != "terminal")

    def parse_completed_invocations(self):
        """Return parse-complete attempts; this is not adapter acceptance or bank success."""
        return tuple(
            ident for ident, state in self._states.items()
            if state[3] == "terminal"
            and any(event.invocation_id == ident
                    and event.event_type is StageAEventType.PARSE_COMPLETE
                    for event in self._events)
        )

