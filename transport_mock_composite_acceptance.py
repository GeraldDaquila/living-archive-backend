"""Composite mock adapter → consumer receipt → selected-output acceptance.

Candidate-only contract harness. It composes existing mock evidence checks and
does not authenticate physical transport or represent live Provider Bank.
"""
from __future__ import annotations

from dataclasses import dataclass

from transport_mock_adapter_acceptance import (
    MockAdapterResult, run_mock_adapter_acceptance,
)
from transport_mock_consumer_receipt import (
    MockConsumerReceipt, MockProviderBankConsumer,
)


@dataclass(frozen=True)
class CompositeMockAcceptance:
    adapter_result: MockAdapterResult
    consumer_receipt: MockConsumerReceipt

    def validate(self, consumer: MockProviderBankConsumer) -> bool:
        result = self.adapter_result
        receipt = self.consumer_receipt
        if not isinstance(result, MockAdapterResult):
            raise TypeError("composite requires a mock adapter result")
        if not isinstance(receipt, MockConsumerReceipt):
            raise TypeError("composite requires a mock consumer receipt")
        binding = result.adapter_binding
        selection = result.selection
        if (receipt.invocation_id, receipt.provider, receipt.model,
                receipt.transform_id) != (
                selection.invocation_id, selection.provider.strip().lower(),
                selection.model.strip(), binding.transform_id.strip()):
            raise ValueError("consumer receipt identity/transform differs from selected adapter")
        if receipt.output_sha256 != result.byte_evidence.output_sha256:
            raise ValueError("consumer receipt digest differs from selected extracted output")
        if receipt.output_length != result.byte_evidence.byte_length:
            raise ValueError("consumer receipt length differs from selected extracted output")
        return consumer.validate_issued_receipt(
            receipt, invocation_id=selection.invocation_id,
            provider=selection.provider, model=selection.model,
            transform_id=binding.transform_id,
            actual_input=result.extracted_bytes,
        )


def run_composite_mock_acceptance(
    provider: str, model: str, response_bytes: bytes, *,
    extracted_bytes: bytes | None = None,
    bank_bytes: bytes | None = None,
    transform_id: str = "mock-extract-v1",
    consumer: MockProviderBankConsumer | None = None,
) -> CompositeMockAcceptance:
    """Run adapter exact-byte gate then consumer-owned receipt validation."""
    issuer = MockProviderBankConsumer() if consumer is None else consumer
    result = run_mock_adapter_acceptance(
        provider, model, response_bytes, extracted_bytes=extracted_bytes,
        bank_bytes=bank_bytes, transform_id=transform_id,
    )
    receipt = issuer.accept(
        invocation_id=result.selection.invocation_id,
        provider=result.selection.provider,
        model=result.selection.model,
        transform_id=result.adapter_binding.transform_id,
        actual_input=result.extracted_bytes,
    )
    composite = CompositeMockAcceptance(result, receipt)
    composite.validate(issuer)
    return composite
