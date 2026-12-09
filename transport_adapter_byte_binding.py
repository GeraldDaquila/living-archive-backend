"""Explicit adapter transformation binding between response and extracted bytes."""
from dataclasses import dataclass
import hashlib

@dataclass(frozen=True)
class AdapterByteBinding:
    invocation_id: str
    provider: str
    model: str
    response_sha256: str
    extracted_sha256: str
    response_length: int
    extracted_length: int
    transform_id: str

def _digest(value):
    if not isinstance(value, bytes):
        raise TypeError("adapter binding payloads must be bytes")
    return hashlib.sha256(value).hexdigest()

def bind_adapter_bytes(invocation_id, provider, model, response_bytes,
                       extracted_bytes, *, transform_id):
    if not all((invocation_id, provider, model, transform_id)):
        raise ValueError("adapter binding identity and transform are required")
    return AdapterByteBinding(invocation_id, provider, model, _digest(response_bytes),
                              _digest(extracted_bytes), len(response_bytes),
                              len(extracted_bytes), transform_id)

def validate_adapter_byte_binding(binding, *, invocation_id, provider, model,
                                  response_bytes, extracted_bytes, transform_id):
    expected = bind_adapter_bytes(invocation_id, provider, model, response_bytes,
                                  extracted_bytes, transform_id=transform_id)
    if binding != expected:
        raise ValueError("adapter byte binding does not match declared transformation")
    return True
