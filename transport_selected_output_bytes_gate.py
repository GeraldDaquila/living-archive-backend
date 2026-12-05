"""Strict additive gate requiring digest evidence recomputed from exact output bytes.

This does not replace the older consistency-only gate. It is a candidate contract
for the future acceptance consumer to use when it has the exact bytes.
"""
from __future__ import annotations

from transport_output_bytes_evidence import (
    OutputBytesEvidence, validate_output_bytes_evidence,
)
from transport_selected_output_gate import (
    SelectedOutput, validate_selected_output,
)


def validate_selected_output_bytes(transport_events, selection, acceptance,
                                   output: SelectedOutput,
                                   byte_evidence: OutputBytesEvidence,
                                   output_bytes: bytes) -> bool:
    """Require attempt/output consistency plus digest recomputation over bytes."""
    validate_selected_output(transport_events, selection, acceptance, output)
    if not isinstance(byte_evidence, OutputBytesEvidence):
        raise TypeError("byte_evidence must be OutputBytesEvidence")
    if (byte_evidence.invocation_id, byte_evidence.provider, byte_evidence.model,
            byte_evidence.output_sha256) != (
            output.invocation_id, output.provider.strip().lower(), output.model.strip(),
            output.output_sha256):
        raise ValueError("byte evidence does not bind to selected output record")
    validate_output_bytes_evidence(
        byte_evidence, invocation_id=selection.invocation_id,
        provider=selection.provider, model=selection.model,
        output_bytes=output_bytes,
    )
    return True
