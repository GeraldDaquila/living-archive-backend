"""Fail-closed contract for binding one parsed transport attempt to accepted output.

This remains candidate-only. It is a decision contract, not runtime provider
instrumentation, a cryptographic provider receipt, or a capture verifier.
"""
from __future__ import annotations

from dataclasses import dataclass
import re


_SHA256 = re.compile(r"^[0-9a-f]{64}$")


@dataclass(frozen=True)
class OutputAcceptance:
    invocation_id: str
    provider: str
    model: str
    output_sha256: str
    adapter_extraction_complete: bool
    provider_bank_accepted: bool

    def __post_init__(self) -> None:
        for name, value in (("invocation_id", self.invocation_id),
                            ("provider", self.provider), ("model", self.model)):
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} must be a non-empty string")
        if not isinstance(self.output_sha256, str) or not _SHA256.fullmatch(self.output_sha256):
            raise ValueError("output_sha256 must be lowercase SHA-256 hex")
        if not isinstance(self.adapter_extraction_complete, bool):
            raise TypeError("adapter_extraction_complete must be boolean")
        if not isinstance(self.provider_bank_accepted, bool):
            raise TypeError("provider_bank_accepted must be boolean")


def validate_output_acceptance(transport_events, acceptance: OutputAcceptance) -> bool:
    """Accept only a single complete matching attempt and its downstream outcome.

    Events are expected from TransportPhaseCollector.snapshot(). Digest meaning
    is caller-defined and must be documented by the integration adapter as
    SHA-256 over the exact canonical output bytes it hands to Provider Bank.
    This function does not infer semantic equivalence or digest payload bytes.
    """
    from transport_origin_attestation import TransportDisposition

    if not isinstance(acceptance, OutputAcceptance):
        raise TypeError("acceptance must be OutputAcceptance")
    matching = [event for event in transport_events
                if event.invocation_id == acceptance.invocation_id]
    if not matching:
        raise ValueError("acceptance has no matching transport attempt")
    if any((event.provider, event.model) !=
           (acceptance.provider.strip().lower(), acceptance.model.strip())
           for event in matching):
        raise ValueError("acceptance provider/model mismatch")
    if matching[0].disposition is not TransportDisposition.ENTERED:
        raise ValueError("matching attempt lacks entry-first lifecycle")
    phases = [event.disposition for event in matching]
    expected = [TransportDisposition.ENTERED,
                TransportDisposition.RESPONSE_RECEIVED,
                TransportDisposition.BODY_COMPLETE,
                TransportDisposition.DECODE_COMPLETE,
                TransportDisposition.PARSE_COMPLETE]
    if phases != expected:
        raise ValueError("acceptance requires one complete successful parse lifecycle")
    if not acceptance.adapter_extraction_complete:
        raise ValueError("adapter output extraction is incomplete")
    if not acceptance.provider_bank_accepted:
        raise ValueError("Provider Bank did not accept this output")
    return True
