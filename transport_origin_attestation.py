"""Typed lifecycle evidence for one transport invocation.

This validates event ordering and identity consistency; it does not prove a
remote provider's physical origin without instrumentation at the real adapter.
"""
from dataclasses import dataclass
from enum import Enum
import uuid

class TransportDisposition(str, Enum):
    INVOCATION_ENTERED = "invocation_entered"
    RESPONSE_RECEIVED = "response_received"
    BODY_COMPLETE = "body_complete"
    DECODE_COMPLETE = "decode_complete"
    PARSE_COMPLETE = "parse_complete"

@dataclass(frozen=True)
class TransportEvent:
    invocation_id: str
    provider: str
    model: str
    phase: TransportDisposition
    response_received: bool = False
    http_status: int | None = None

@dataclass(frozen=True)
class TransportInvocation:
    provider: str
    model: str
    invocation_id: str = ""

    def __post_init__(self):
        if not self.provider.strip() or not self.model.strip():
            raise ValueError("provider and model are required")
        if not self.invocation_id:
            object.__setattr__(self, "invocation_id", uuid.uuid4().hex)

    def enter(self):
        return TransportEvent(self.invocation_id, self.provider, self.model,
                              TransportDisposition.INVOCATION_ENTERED)

    def observe(self, phase, *, response_received=False, http_status=None):
        phase = TransportDisposition(phase)
        if phase is TransportDisposition.INVOCATION_ENTERED:
            raise ValueError("invocation entry is emitted only by enter()")
        if http_status is not None and not 100 <= int(http_status) <= 599:
            raise ValueError("invalid HTTP status")
        return TransportEvent(self.invocation_id, self.provider, self.model,
                              phase, bool(response_received), http_status)

    def finish(self, phase, *, response_received=False, http_status=None):
        return self.observe(phase, response_received=response_received,
                            http_status=http_status)

class TransportPhaseCollector:
    def __init__(self):
        self._events = []

    def record(self, event):
        if not isinstance(event, TransportEvent):
            raise TypeError("collector accepts TransportEvent only")
        if self._events:
            prior = self._events[-1]
            if (event.invocation_id, event.provider, event.model) != (
                prior.invocation_id, prior.provider, prior.model):
                raise ValueError("transport invocation identity changed")
            order = list(TransportDisposition)
            if order.index(event.phase) <= order.index(prior.phase):
                raise ValueError("transport phases must be strictly ordered")
        elif event.phase is not TransportDisposition.INVOCATION_ENTERED:
            raise ValueError("transport trace must begin with invocation entry")
        self._events.append(event)

    def snapshot(self):
        return tuple(self._events)
