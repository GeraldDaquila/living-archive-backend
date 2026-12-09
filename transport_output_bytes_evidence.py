"""Digest evidence binding accepted output bytes to one invocation."""
from dataclasses import dataclass
import hashlib

@dataclass(frozen=True)
class OutputBytesEvidence:
    invocation_id: str
    provider: str
    model: str
    byte_length: int
    output_sha256: str

def attest_output_bytes(invocation_id, provider, model, output_bytes):
    if not invocation_id or not provider or not model:
        raise ValueError("invocation, provider, and model are required")
    if not isinstance(output_bytes, bytes):
        raise TypeError("output evidence must be bytes")
    return OutputBytesEvidence(invocation_id, provider, model, len(output_bytes),
                               hashlib.sha256(output_bytes).hexdigest())
