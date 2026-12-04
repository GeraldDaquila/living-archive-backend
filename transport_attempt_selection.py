"""Explicit retry winner binding for candidate transport acceptance.

This selector records a declared orchestration decision. It does not infer
winner status from whichever attempt happened to succeed last.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class SelectedAttempt:
    invocation_id: str
    provider: str
    model: str
    selection_reason_code: str

    def __post_init__(self):
        for name, value in (("invocation_id", self.invocation_id),
                            ("provider", self.provider), ("model", self.model),
                            ("selection_reason_code", self.selection_reason_code)):
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} must be non-empty text")


def validate_selected_attempt(events, selection: SelectedAttempt) -> bool:
    """Require one declared winner with a complete successful parse lifecycle."""
    from transport_origin_attestation import TransportDisposition

    if not isinstance(selection, SelectedAttempt):
        raise TypeError("selection must be SelectedAttempt")
    attempts = {}
    for event in events:
        attempts.setdefault(event.invocation_id, []).append(event)
    selected = attempts.get(selection.invocation_id)
    if not selected:
        raise ValueError("selected invocation is absent from recorded attempts")
    if any((event.provider, event.model) !=
           (selection.provider.strip().lower(), selection.model.strip())
           for event in selected):
        raise ValueError("selected provider/model does not match invocation")
    expected = [TransportDisposition.ENTERED,
                TransportDisposition.RESPONSE_RECEIVED,
                TransportDisposition.BODY_COMPLETE,
                TransportDisposition.DECODE_COMPLETE,
                TransportDisposition.PARSE_COMPLETE]
    if [event.disposition for event in selected] != expected:
        raise ValueError("selected attempt lacks complete successful parse history")
    return True
