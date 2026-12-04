"""Byte-level output digest helper for future adapter-bound evidence.

Candidate-only utility. Caller must supply the exact canonical bytes passed to
Provider Bank; this module cannot prove where those bytes originated.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib


@dataclass(frozen=True)
class OutputBytesEvidence:
    invocation_id: str
    provider: str
    model: str
    byte_length: int
    output_sha256: str


def attest_output_bytes(invocation_id: str, provider: str, model: str,
                        output_bytes: bytes) -> OutputBytesEvidence:
    """Compute digest from exact supplied bytes; reject text/coercion ambiguity."""
    for name, value in (("invocation_id", invocation_id), ("provider", provider),
                        ("model", model)):
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{name} must be non-empty text")
    if not isinstance(output_bytes, bytes):
        raise TypeError("output_bytes must be bytes; encode explicitly at boundary")
    return OutputBytesEvidence(
        invocation_id=invocation_id,
        provider=provider.strip().lower(),
        model=model.strip(),
        byte_length=len(output_bytes),
        output_sha256=hashlib.sha256(output_bytes).hexdigest(),
    )


def validate_output_bytes_evidence(evidence: OutputBytesEvidence,
                                  *, invocation_id: str, provider: str,
                                  model: str, output_bytes: bytes) -> bool:
    """Recompute digest and identity against the exact bytes at acceptance."""
    if not isinstance(evidence, OutputBytesEvidence):
        raise TypeError("evidence must be OutputBytesEvidence")
    actual = attest_output_bytes(invocation_id, provider, model, output_bytes)
    if evidence != actual:
        raise ValueError("output bytes evidence does not match acceptance boundary")
    return True
