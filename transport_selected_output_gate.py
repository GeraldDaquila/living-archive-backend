"""Combined candidate gate: explicit selected attempt plus its accepted output.

This validates record consistency, not authenticity of caller-supplied evidence.
Real adapter and Provider Bank instrumentation remain a separate integration gate.
"""
from __future__ import annotations

from dataclasses import dataclass
import re

from transport_attempt_selection import SelectedAttempt, validate_selected_attempt
from transport_output_acceptance import OutputAcceptance, validate_output_acceptance


@dataclass(frozen=True)
class SelectedOutput:
    invocation_id: str
    provider: str
    model: str
    output_sha256: str

    def __post_init__(self):
        for name, value in (("invocation_id", self.invocation_id),
                            ("provider", self.provider), ("model", self.model)):
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} must be non-empty text")
        if not isinstance(self.output_sha256, str) or not re.fullmatch(r"[0-9a-f]{64}", self.output_sha256):
            raise ValueError("output_sha256 must be lowercase SHA-256 hex")


def validate_selected_output(transport_events, selection: SelectedAttempt,
                             acceptance: OutputAcceptance,
                             output: SelectedOutput) -> bool:
    """Require all three records to bind to the same invocation and output digest."""
    if not isinstance(selection, SelectedAttempt):
        raise TypeError("selection must be SelectedAttempt")
    if not isinstance(acceptance, OutputAcceptance):
        raise TypeError("acceptance must be OutputAcceptance")
    if not isinstance(output, SelectedOutput):
        raise TypeError("output must be SelectedOutput")
    identity = (selection.invocation_id, selection.provider.strip().lower(),
                selection.model.strip())
    accepted_identity = (acceptance.invocation_id, acceptance.provider.strip().lower(),
                         acceptance.model.strip())
    output_identity = (output.invocation_id, output.provider.strip().lower(),
                       output.model.strip())
    if identity != accepted_identity or identity != output_identity:
        raise ValueError("selection, acceptance, and output identity must match")
    if acceptance.output_sha256 != output.output_sha256:
        raise ValueError("accepted digest does not match selected output digest")
    validate_selected_attempt(transport_events, selection)
    validate_output_acceptance(transport_events, acceptance)
    return True
