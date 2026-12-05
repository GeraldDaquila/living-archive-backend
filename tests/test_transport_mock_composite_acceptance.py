"""Adversarial tests for composed mock adapter→consumer→selected-output acceptance."""
import unittest
from dataclasses import replace

from transport_mock_composite_acceptance import (
    CompositeMockAcceptance, run_composite_mock_acceptance,
)
from transport_mock_consumer_receipt import MockProviderBankConsumer


class CompositeMockAcceptanceTests(unittest.TestCase):
    def fixture(self):
        consumer = MockProviderBankConsumer()
        composite = run_composite_mock_acceptance(
            "Gemini", "model-a", b'{"result":"raw"}',
            extracted_bytes=b"canonical extracted bytes",
            bank_bytes=b"canonical extracted bytes",
            transform_id="json-extract-v1", consumer=consumer,
        )
        return consumer, composite

    def test_composes_adapter_output_with_consumer_owned_receipt(self):
        consumer, composite = self.fixture()
        self.assertTrue(composite.validate(consumer))
        # Validation is one-shot; a repeated use must be rejected.
        with self.assertRaisesRegex(ValueError, "replay"):
            composite.validate(consumer)

    def test_consumer_receives_exact_extracted_canonical_bytes(self):
        consumer, composite = self.fixture()
        result = composite.adapter_result
        receipt = composite.consumer_receipt
        self.assertEqual(receipt.output_sha256, result.byte_evidence.output_sha256)
        self.assertEqual(receipt.output_length, len(result.extracted_bytes))
        self.assertEqual(len(consumer.receipts()), 1)

    def test_receipt_from_other_attempt_rejected(self):
        consumer, composite = self.fixture()
        forged = replace(composite.consumer_receipt, invocation_id="other-attempt")
        changed = replace(composite, consumer_receipt=forged)
        with self.assertRaisesRegex(ValueError, "identity/transform"):
            changed.validate(consumer)

    def test_receipt_from_other_transform_rejected(self):
        consumer, composite = self.fixture()
        forged = replace(composite.consumer_receipt, transform_id="other-transform")
        with self.assertRaisesRegex(ValueError, "identity/transform"):
            replace(composite, consumer_receipt=forged).validate(consumer)

    def test_receipt_digest_mismatch_rejected_before_issuer_validation(self):
        consumer, composite = self.fixture()
        forged = replace(composite.consumer_receipt, output_sha256="0" * 64)
        with self.assertRaisesRegex(ValueError, "digest differs"):
            replace(composite, consumer_receipt=forged).validate(consumer)

    def test_receipt_length_mismatch_rejected(self):
        consumer, composite = self.fixture()
        forged = replace(composite.consumer_receipt,
                         output_length=composite.consumer_receipt.output_length + 1)
        with self.assertRaisesRegex(ValueError, "length differs"):
            replace(composite, consumer_receipt=forged).validate(consumer)

    def test_receipt_issued_by_different_consumer_rejected(self):
        _, composite = self.fixture()
        with self.assertRaisesRegex(ValueError, "not issued"):
            composite.validate(MockProviderBankConsumer())

    def test_adapter_rejects_bank_byte_swap_before_receipt_mint(self):
        consumer = MockProviderBankConsumer()
        with self.assertRaises(ValueError):
            run_composite_mock_acceptance(
                "Gemini", "model-a", b"response",
                extracted_bytes=b"canonical", bank_bytes=b"swapped",
                consumer=consumer,
            )
        self.assertEqual(consumer.receipts(), ())

    def test_adapter_result_byte_swap_breaks_composite_validation(self):
        consumer, composite = self.fixture()
        changed_result = replace(
            composite.adapter_result, extracted_bytes=b"swapped bytes",
        )
        changed = replace(composite, adapter_result=changed_result)
        with self.assertRaises(ValueError):
            changed.validate(consumer)


if __name__ == "__main__":
    unittest.main()
