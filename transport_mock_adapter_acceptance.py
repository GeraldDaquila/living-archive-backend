"""Mock-only adapter extraction/acceptance harness for candidate attestation.

This models the trusted sequence: transport lifecycle completes, adapter
extracts exact output bytes, then Provider Bank acceptance validates those
same bytes. It performs no provider/network calls and is not runtime-wired.
"""
from __future__ import annotations

from dataclasses import dataclass

from transport_origin_attestation import (
    TransportDisposition, TransportInvocation, TransportPhaseCollector,
)
from transport_output_bytes_evidence import attest_output_bytes
from transport_output_acceptance import OutputAcceptance
from transport_attempt_selection import SelectedAttempt
from transport_selected_output_gate import SelectedOutput
from transport_selected_output_bytes_gate import validate_selected_output_bytes


@dataclass(frozen=True)
class MockAdapterResult:
    events: tuple
    selection: SelectedAttempt
    acceptance: OutputAcceptance
    output: SelectedOutput
    byte_evidence: object
    extracted_bytes: bytes


def run_mock_adapter_acceptance(provider: str, model: str, response_bytes: bytes,
                                *, extracted_bytes: bytes | None = None,
                                bank_bytes: bytes | None = None) -> MockAdapterResult:
    """Produce local mock evidence and validate accepted output byte identity."""
    if not isinstance(response_bytes, bytes):
        raise TypeError("mock response must be bytes")
    extracted = response_bytes if extracted_bytes is None else extracted_bytes
    accepted = extracted if bank_bytes is None else bank_bytes
    if not isinstance(extracted, bytes) or not isinstance(accepted, bytes):
        raise TypeError("adapter extraction and Provider Bank input must be bytes")

    collector = TransportPhaseCollector()
    invocation = TransportInvocation(provider, model)
    collector.record(invocation.enter())
    for phase in (TransportDisposition.RESPONSE_RECEIVED,
                  TransportDisposition.BODY_COMPLETE,
                  TransportDisposition.DECODE_COMPLETE):
        collector.record(invocation.observe(
            phase, response_received=True, http_status=200))
    # Parse completion closes the attempt; terminal events use finish().
    collector.record(invocation.finish(
        TransportDisposition.PARSE_COMPLETE,
        response_received=True, http_status=200))

    # In this mock seam the adapter extraction boundary is explicit.
    evidence = attest_output_bytes(invocation.invocation_id, invocation.provider,
                                  invocation.model, extracted)
    selection = SelectedAttempt(invocation.invocation_id, invocation.provider,
                                invocation.model, "mock_adapter_selected")
    acceptance = OutputAcceptance(invocation.invocation_id, invocation.provider,
                                  invocation.model, evidence.output_sha256, True, True)
    output = SelectedOutput(invocation.invocation_id, invocation.provider,
                            invocation.model, evidence.output_sha256)
    validate_selected_output_bytes(
        collector.snapshot(), selection, acceptance, output, evidence, accepted)
    return MockAdapterResult(collector.snapshot(), selection, acceptance, output,
                             evidence, extracted)
