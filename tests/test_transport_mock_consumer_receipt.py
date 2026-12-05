"""Adversarial tests for mock consumer-owned exact-byte receipt."""
import unittest
from dataclasses import replace

from transport_mock_consumer_receipt import (
    MockProviderBankConsumer, validate_mock_consumer_receipt,
)


class MockConsumerReceiptTests(unittest.TestCase):
    def fixture(self):
        consumer = MockProviderBankConsumer()
        payload = b"selected canonical output"
        receipt = consumer.accept(
            invocation_id="attempt-7", provider="Gemini", model="model-x",
            transform_id="json-extract-v1", actual_input=payload,
        )
        return consumer, receipt, payload

    def test_receipt_binds_consumer_hashed_bytes_and_identity(self):
        _, receipt, payload = self.fixture()
        self.assertTrue(validate_mock_consumer_receipt(
            receipt, invocation_id="attempt-7", provider="gemini",
            model="model-x", transform_id="json-extract-v1",
            actual_input=payload,
        ))

    def test_consumer_rejects_receipt_not_issued_by_itself(self):
        consumer, receipt, payload = self.fixture()
        forged = replace(receipt, receipt_id="invented-receipt-id")
        with self.assertRaisesRegex(ValueError, "not issued"):
            consumer.validate_issued_receipt(
                forged, invocation_id="attempt-7", provider="gemini",
                model="model-x", transform_id="json-extract-v1",
                actual_input=payload,
            )
        other_consumer = MockProviderBankConsumer()
        with self.assertRaisesRegex(ValueError, "not issued"):
            other_consumer.validate_issued_receipt(
                receipt, invocation_id="attempt-7", provider="gemini",
                model="model-x", transform_id="json-extract-v1",
                actual_input=payload,
            )

    def test_receipt_cannot_be_validated_before_consumer_mints_it(self):
        consumer = MockProviderBankConsumer()
        receipt = MockProviderBankConsumer().accept(
            invocation_id="attempt-7", provider="gemini", model="model-x",
            transform_id="json-extract-v1", actual_input=b"selected canonical output",
        )
        with self.assertRaisesRegex(ValueError, "not issued"):
            consumer.validate_issued_receipt(
                receipt, invocation_id="attempt-7", provider="gemini",
                model="model-x", transform_id="json-extract-v1",
                actual_input=b"selected canonical output",
            )

    def test_duplicate_receipt_mint_for_same_invocation_transform_rejected(self):
        consumer, _, payload = self.fixture()
        with self.assertRaisesRegex(ValueError, "already minted"):
            consumer.accept(invocation_id="attempt-7", provider="gemini",
                           model="model-x", transform_id="json-extract-v1",
                           actual_input=payload)

    def test_issued_receipt_is_one_shot_and_replay_rejected(self):
        consumer, receipt, payload = self.fixture()
        kwargs = dict(invocation_id="attempt-7", provider="gemini",
                      model="model-x", transform_id="json-extract-v1",
                      actual_input=payload)
        self.assertTrue(consumer.validate_issued_receipt(receipt, **kwargs))
        with self.assertRaisesRegex(ValueError, "mock replay"):
            consumer.validate_issued_receipt(receipt, **kwargs)

    def test_changed_consumer_input_rejected(self):
        _, receipt, payload = self.fixture()
        with self.assertRaisesRegex(ValueError, "exact selected input"):
            validate_mock_consumer_receipt(
                receipt, invocation_id="attempt-7", provider="gemini",
                model="model-x", transform_id="json-extract-v1",
                actual_input=payload + b"changed",
            )

    def test_cross_attempt_or_transform_receipt_rejected(self):
        _, receipt, payload = self.fixture()
        for invocation, transform in (("attempt-other", "json-extract-v1"),
                                      ("attempt-7", "extract-v2")):
            with self.subTest(invocation=invocation, transform=transform):
                with self.assertRaises(ValueError):
                    validate_mock_consumer_receipt(
                        receipt, invocation_id=invocation, provider="gemini",
                        model="model-x", transform_id=transform,
                        actual_input=payload,
                    )

    def test_forged_digest_or_length_rejected(self):
        _, receipt, payload = self.fixture()
        for changed in (replace(receipt, output_sha256="0" * 64),
                        replace(receipt, output_length=len(payload) + 1)):
            with self.subTest(receipt=changed):
                with self.assertRaises(ValueError):
                    validate_mock_consumer_receipt(
                        changed, invocation_id="attempt-7", provider="gemini",
                        model="model-x", transform_id="json-extract-v1",
                        actual_input=payload,
                    )

    def test_receipt_is_payload_free_and_sequentially_unique_in_consumer(self):
        consumer = MockProviderBankConsumer()
        first = consumer.accept(invocation_id="a", provider="mock", model="m",
                                transform_id="t", actual_input=b"one")
        second = consumer.accept(invocation_id="b", provider="mock", model="m",
                                 transform_id="t", actual_input=b"two")
        self.assertNotEqual(first.receipt_id, second.receipt_id)
        self.assertEqual(len(consumer.receipts()), 2)
        self.assertFalse(hasattr(first, "payload"))
        self.assertNotIn("one", repr(first))
        self.assertNotIn("two", repr(second))

    def test_non_bytes_input_rejected(self):
        consumer = MockProviderBankConsumer()
        with self.assertRaises(TypeError):
            consumer.accept(invocation_id="a", provider="mock", model="m",
                            transform_id="t", actual_input="not bytes")


if __name__ == "__main__":
    unittest.main()
