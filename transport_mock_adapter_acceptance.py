"""Mock adapter-to-acceptance harness with explicit response/extraction binding.

No network or provider code is invoked. The response and extracted payloads are
caller-supplied mock bytes; this models the future boundary but cannot authenticate
their physical origin.
"""
from __future__ import annotations

from dataclasses import dataclass

from transport_origin_attestation import (
    TransportDisposition, TransportInvocation, TransportPhaseCollector,
)
from transport_output_bytes_evidence import OutputBytesEvidence, attest_output_bytes
from transport_adapter_byte_binding import (
    AdapterByteBinding, bind_adapter_bytes, validate_adapter_byte_binding,
)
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
    byte_evidence: OutputBytesEvidence
    adapter_binding: AdapterByteBinding
    extracted_bytes: bytes
    response_bytes: bytes
    transform_id: str

    def __post_init__(self):
        # Dataclass construction/replacement is also a public acceptance edge.
        # Revalidate exact returned bytes and the complete selected-attempt trace.
        validate_selected_output_bytes(
            self.events, self.selection, self.acceptance, self.output,
            self.byte_evidence, self.extracted_bytes,
        )
        validate_adapter_byte_binding(
            self.adapter_binding,
            invocation_id=self.selection.invocation_id,
            provider=self.selection.provider,
            model=self.selection.model,
            response_bytes=self.response_bytes,
            extracted_bytes=self.extracted_bytes,
            transform_id=self.transform_id,
        )
        if (self.selection.invocation_id, self.selection.provider, self.selection.model) != (
            self.adapter_binding.invocation_id, self.adapter_binding.provider,
            self.adapter_binding.model
        ):
            raise ValueError("adapter binding identity mismatch")

def run_mock_adapter_acceptance(provider: str, model: str, response_bytes: bytes,
                                *, extracted_bytes: bytes | None = None,
                                bank_bytes: bytes | None = None,
                                transform_id: str = "mock-extract-v1") -> MockAdapterResult:
    """Model response → extraction → Provider Bank exact-byte acceptance."""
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
    collector.record(invocation.finish(
        TransportDisposition.PARSE_COMPLETE,
        response_received=True, http_status=200))

    # Simulate a trusted adapter producing a declared transform binding.
    binding = bind_adapter_bytes(invocation.invocation_id, invocation.provider,
                                 invocation.model, response_bytes, extracted,
                                 transform_id=transform_id)
    validate_adapter_byte_binding(
        binding, invocation_id=invocation.invocation_id,
        provider=invocation.provider, model=invocation.model,
        response_bytes=response_bytes, extracted_bytes=extracted,
        transform_id=transform_id)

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
    # Revalidate the complete result object at its public return boundary. This
    # guards accidental field swaps or mutation by a future harness extension.
    validate_adapter_byte_binding(
        binding, invocation_id=selection.invocation_id,
        provider=selection.provider, model=selection.model,
        response_bytes=response_bytes, extracted_bytes=extracted,
        transform_id=transform_id)
    validate_selected_output_bytes(
        collector.snapshot(), selection, acceptance, output, evidence, accepted)
    result = MockAdapterResult(collector.snapshot(), selection, acceptance,
                               output, evidence, binding, extracted,
                               response_bytes, transform_id)
    if result.selection.invocation_id != result.acceptance.invocation_id:
        raise ValueError("returned selection and acceptance invocation mismatch")
    if result.byte_evidence.output_sha256 != result.adapter_binding.extracted_sha256:
        raise ValueError("returned byte evidence and adapter extraction digest mismatch")
    if result.byte_evidence.output_sha256 != result.output.output_sha256:
        raise ValueError("returned byte evidence and selected output digest mismatch")
    if result.extracted_bytes != accepted:
        raise ValueError("Provider Bank accepted bytes differ from returned extraction")
    return result
