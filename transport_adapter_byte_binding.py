"""Mock-only response-to-extraction provenance binding contract.

This record explicitly separates provider response bytes from canonical bytes
extracted for Provider Bank. A transform is caller-declared, not inferred.
The utility cannot prove the caller's response bytes came from a live provider.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib


@dataclass(frozen=True)
class AdapterByteBinding:
    invocation_id: str
    provider: str
    model: str
    response_sha256: str
    extracted_sha256: str
    transform_id: str


def bind_adapter_bytes(invocation_id: str, provider: str, model: str,
                       response_bytes: bytes, extracted_bytes: bytes,
                       *, transform_id: str) -> AdapterByteBinding:
    for name, value in (("invocation_id", invocation_id), ("provider", provider),
                        ("model", model), ("transform_id", transform_id)):
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{name} must be non-empty text")
    if not isinstance(response_bytes, bytes) or not isinstance(extracted_bytes, bytes):
        raise TypeError("response and extracted payloads must be explicit bytes")
    return AdapterByteBinding(
        invocation_id=invocation_id,
        provider=provider.strip().lower(),
        model=model.strip(),
        response_sha256=hashlib.sha256(response_bytes).hexdigest(),
        extracted_sha256=hashlib.sha256(extracted_bytes).hexdigest(),
        transform_id=transform_id.strip(),
    )


def validate_adapter_byte_binding(binding: AdapterByteBinding, *,
                                 invocation_id: str, provider: str, model: str,
                                 response_bytes: bytes, extracted_bytes: bytes,
                                 transform_id: str) -> bool:
    if not isinstance(binding, AdapterByteBinding):
        raise TypeError("binding must be AdapterByteBinding")
    actual = bind_adapter_bytes(invocation_id, provider, model, response_bytes,
                                extracted_bytes, transform_id=transform_id)
    if binding != actual:
        raise ValueError("response-to-extraction binding mismatch")
    return True
