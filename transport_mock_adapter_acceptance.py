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

    def __post_init__(self) -> None:
        """Fail closed when callers construct a result outside the harness."""
        if not isinstance(self.events, tuple):
            raise TypeError("events must be an immutable tuple")
        if not isinstance(self.selection, SelectedAttempt):
            raise TypeError("selection must be SelectedAttempt")
        if not isinstance(self.acceptance, OutputAcceptance):
            raise TypeError("acceptance must be OutputAcceptance")
        if not isinstance(self.output, SelectedOutput):
            raise TypeError("output must be SelectedOutput")
        if not isinstance(self.byte_evidence, OutputBytesEvidence):
            raise TypeError("byte_evidence must be OutputBytesEvidence")
        if not isinstance(self.adapter_binding, AdapterByteBinding):
            raise TypeError("adapter_binding must be AdapterByteBinding")
        if not isinstance(self.extracted_bytes, bytes):
            raise TypeError("extracted_bytes must be bytes")
        validate_selected_output_bytes(
            self.events, self.selection, self.acceptance, self.output,
            self.byte_evidence, self.extracted_bytes)
        if (self.adapter_binding.invocation_id,
                self.adapter_binding.provider, self.adapter_binding.model,
                self.adapter_binding.extracted_sha256) != (
                self.selection.invocation_id, self.selection.provider.strip().lower(),
                self.selection.model.strip(), self.byte_evidence.output_sha256):
            raise ValueError("adapter binding must match selected invocation and extracted output")
        import re
        for name, digest in (("response_sha256", self.adapter_binding.response_sha256),
                            ("extracted_sha256", self.adapter_binding.extracted_sha256)):
            if not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest):
                raise ValueError(f"adapter binding {name} must be lowercase SHA-256 hex")
        if not isinstance(self.adapter_binding.transform_id, str) or not self.adapter_binding.transform_id.strip():
            raise ValueError("adapter binding requires declared transform identity")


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
                               output, evidence, binding, extracted)
    if result.selection.invocation_id != result.acceptance.invocation_id:
        raise ValueError("returned selection and acceptance invocation mismatch")
    if result.byte_evidence.output_sha256 != result.adapter_binding.extracted_sha256:
        raise ValueError("returned byte evidence and adapter extraction digest mismatch")
    if result.byte_evidence.output_sha256 != result.output.output_sha256:
        raise ValueError("returned byte evidence and selected output digest mismatch")
    if result.extracted_bytes != accepted:
        raise ValueError("Provider Bank accepted bytes differ from returned extraction")
    return result
