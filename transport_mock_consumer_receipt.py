"""Mock-only consumer-owned acceptance receipt experiment.

The consumer hashes the exact bytes it receives and returns a receipt binding
that digest to the selected attempt and adapter transform. This is a test seam,
not runtime Provider Bank evidence or physical transport-origin authentication.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib


@dataclass(frozen=True)
class MockConsumerReceipt:
    receipt_id: str
    invocation_id: str
    provider: str
    model: str
    transform_id: str
    output_length: int
    output_sha256: str


class MockProviderBankConsumer:
    """Deterministic mock consumer; receipt IDs are local test labels."""

    def __init__(self) -> None:
        self._counter = 0
        self._receipts: list[MockConsumerReceipt] = []
        self._validated_receipt_ids: set[str] = set()

    def accept(self, *, invocation_id: str, provider: str, model: str,
               transform_id: str, actual_input: bytes) -> MockConsumerReceipt:
        for name, value in (("invocation_id", invocation_id), ("provider", provider),
                            ("model", model), ("transform_id", transform_id)):
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} must be non-empty text")
        if not isinstance(actual_input, bytes):
            raise TypeError("consumer input must be exact bytes")
        if any(existing.invocation_id == invocation_id
               and existing.provider == provider.strip().lower()
               and existing.model == model.strip()
               and existing.transform_id == transform_id.strip()
               for existing in self._receipts):
            raise ValueError("receipt already minted for this mock invocation/transform")
        digest = hashlib.sha256(actual_input).hexdigest()
        self._counter += 1
        receipt = MockConsumerReceipt(
            receipt_id=f"mock-bank-receipt-{self._counter}",
            invocation_id=invocation_id,
            provider=provider.strip().lower(),
            model=model.strip(),
            transform_id=transform_id.strip(),
            output_length=len(actual_input),
            output_sha256=digest,
        )
        self._receipts.append(receipt)
        return receipt

    def receipts(self) -> tuple[MockConsumerReceipt, ...]:
        return tuple(self._receipts)

    def validate_issued_receipt(self, receipt: MockConsumerReceipt, *,
                                invocation_id: str, provider: str, model: str,
                                transform_id: str, actual_input: bytes) -> bool:
        """Validate and consume one receipt from this in-memory issuer.

        Object-identity membership and the replay set model a test-only
        in-process lifecycle. They are not tamper-proof, durable, or a
        substitute for authenticated runtime Provider Bank evidence.
        """
        if not any(issued is receipt for issued in self._receipts):
            raise ValueError("receipt was not issued by this consumer instance")
        if receipt.receipt_id in self._validated_receipt_ids:
            raise ValueError("receipt has already been validated (mock replay)")
        validate_mock_consumer_receipt(
            receipt, invocation_id=invocation_id, provider=provider, model=model,
            transform_id=transform_id, actual_input=actual_input,
        )
        self._validated_receipt_ids.add(receipt.receipt_id)
        return True


def validate_mock_consumer_receipt(receipt: MockConsumerReceipt, *,
                                  invocation_id: str, provider: str, model: str,
                                  transform_id: str, actual_input: bytes) -> bool:
    """Recompute digest over consumer bytes and verify all identity fields."""
    if not isinstance(receipt, MockConsumerReceipt):
        raise TypeError("receipt must be MockConsumerReceipt")
    if not isinstance(actual_input, bytes):
        raise TypeError("consumer input must be exact bytes")
    expected = (
        invocation_id, provider.strip().lower(), model.strip(), transform_id.strip(),
        len(actual_input), hashlib.sha256(actual_input).hexdigest(),
    )
    actual = (
        receipt.invocation_id, receipt.provider, receipt.model, receipt.transform_id,
        receipt.output_length, receipt.output_sha256,
    )
    if actual != expected:
        raise ValueError("consumer receipt does not bind the exact selected input")
    if not isinstance(receipt.receipt_id, str) or not receipt.receipt_id.strip():
        raise ValueError("receipt ID must be non-empty")
    return True
