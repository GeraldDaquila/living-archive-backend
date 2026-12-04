"""Adversarial tests for injected mock transport → extraction → acceptance."""
import unittest
import hashlib

from transport_mock_pipeline import MockAttemptDiagnostic, MockPipelineError, MockPipelineResult, run_injected_mock_pipeline


class MockPipelineTests(unittest.TestCase):
    def test_retry_gets_distinct_id_and_only_successful_attempt_selected(self):
        calls = {"transport": 0, "accepted": []}

        def transport():
            calls["transport"] += 1
            if calls["transport"] == 1:
                raise TimeoutError("sensitive detail must not be recorded")
            return b'{"answer":"ok"}'

        def extract(body):
            return b"canonical:ok"

        def accept(payload):
            calls["accepted"].append(payload)
            return payload == b"canonical:ok"

        result = run_injected_mock_pipeline("mock-provider", "mock-model",
                                            transport, extract, accept)
        self.assertEqual(len(result.attempts), 2)
        self.assertNotEqual(result.attempts[0].invocation_id,
                            result.attempts[1].invocation_id)
        self.assertFalse(result.attempts[0].accepted)
        self.assertTrue(result.attempts[1].accepted)
        self.assertEqual(result.selected_invocation_id,
                         result.attempts[1].invocation_id)
        self.assertEqual(result.accepted_bytes, b"canonical:ok")
        self.assertEqual(calls["accepted"], [b"canonical:ok"])

    def test_attempt_history_retains_digest_and_length_not_payload(self):
        result = run_injected_mock_pipeline(
            "mock-provider", "mock-model", lambda: b"raw provider response",
            lambda raw: b"private canonical extraction",
            lambda payload: True, max_attempts=1)
        attempt = result.attempts[0]
        self.assertEqual(attempt.response_byte_length, len(b"raw provider response"))
        self.assertEqual(attempt.response_sha256,
                         hashlib.sha256(b"raw provider response").hexdigest())
        self.assertEqual(attempt.extracted_byte_length,
                         len(b"private canonical extraction"))
        self.assertEqual(attempt.extracted_sha256,
                         hashlib.sha256(b"private canonical extraction").hexdigest())
        self.assertFalse(hasattr(attempt, "response_bytes"))
        self.assertFalse(hasattr(attempt, "extracted_bytes"))
        self.assertNotIn("private canonical extraction", repr(result.attempts))
        self.assertNotIn("raw provider response", repr(result.attempts))

    def test_failed_attempt_payload_is_not_retained_after_retry_success(self):
        count = {"n": 0}
        def transport():
            count["n"] += 1
            return b"failed response content" if count["n"] == 1 else b"winning response"
        def extract(raw):
            return b"failed extraction content" if raw.startswith(b"failed") else b"winner"
        def accept(payload):
            return payload == b"winner"
        result = run_injected_mock_pipeline("mock-provider", "mock-model",
                                           transport, extract, accept)
        self.assertEqual(len(result.attempts), 2)
        self.assertEqual(result.attempts[0].response_sha256,
                         hashlib.sha256(b"failed response content").hexdigest())
        self.assertEqual(result.attempts[0].extracted_sha256,
                         hashlib.sha256(b"failed extraction content").hexdigest())
        self.assertNotIn("failed response content", repr(result.attempts))
        self.assertNotIn("failed extraction content", repr(result.attempts))
        self.assertEqual(result.accepted_bytes, b"winner")

    def test_result_rejects_malformed_selected_invocation_id(self):
        result = run_injected_mock_pipeline(
            "mock-provider", "mock-model", lambda: b"raw",
            lambda raw: b"accepted", lambda payload: True, max_attempts=1)
        for selected_id in (None, "", "   ", 7):
            with self.subTest(selected_id=selected_id), self.assertRaises(ValueError):
                MockPipelineResult(result.attempts, selected_id,
                                   result.accepted_bytes)

    def test_result_rejects_attempt_history_over_eight_records(self):
        result = run_injected_mock_pipeline(
            "mock-provider", "mock-model", lambda: b"raw",
            lambda raw: b"accepted", lambda payload: True, max_attempts=1)
        accepted = result.attempts[0]
        rejected = MockAttemptDiagnostic("extra-id", "mock-provider", "mock-model",
                                         False, "callback_error")
        extras = tuple(type(accepted)(f"extra-{index}", rejected.provider,
            rejected.model, None, None, None, None, False, "callback_error")
            for index in range(8))
        with self.assertRaisesRegex(ValueError, "1 through 8"):
            MockPipelineResult(extras + (accepted,),
                               result.selected_invocation_id,
                               result.accepted_bytes)

    def test_result_rejects_non_attempt_history_item(self):
        result = run_injected_mock_pipeline(
            "mock-provider", "mock-model", lambda: b"raw",
            lambda raw: b"accepted", lambda payload: True, max_attempts=1)
        with self.assertRaisesRegex(TypeError, "MockAttempt records"):
            MockPipelineResult((None,), result.selected_invocation_id,
                               result.accepted_bytes)

    def test_attempt_record_rejects_malformed_digest_and_length(self):
        result = run_injected_mock_pipeline(
            "mock-provider", "mock-model", lambda: b"raw",
            lambda raw: b"accepted", lambda payload: True, max_attempts=1)
        attempt = result.attempts[0]
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            type(attempt)(attempt.invocation_id, attempt.provider, attempt.model,
                attempt.response_byte_length, "not-a-digest",
                attempt.extracted_byte_length, attempt.extracted_sha256,
                attempt.accepted, attempt.terminal)
        with self.assertRaisesRegex(ValueError, "non-negative integer"):
            type(attempt)(attempt.invocation_id, attempt.provider, attempt.model,
                True, attempt.response_sha256,
                attempt.extracted_byte_length, attempt.extracted_sha256,
                attempt.accepted, attempt.terminal)

    def test_attempt_record_rejects_acceptance_state_inconsistency(self):
        result = run_injected_mock_pipeline(
            "mock-provider", "mock-model", lambda: b"raw",
            lambda raw: b"accepted", lambda payload: True, max_attempts=1)
        attempt = result.attempts[0]
        with self.assertRaisesRegex(ValueError, "rejected attempt"):
            type(attempt)(attempt.invocation_id, attempt.provider, attempt.model,
                attempt.response_byte_length, attempt.response_sha256,
                attempt.extracted_byte_length, attempt.extracted_sha256,
                False, "accepted")

    def test_result_rejects_selected_attempt_digest_mismatch(self):
        result = run_injected_mock_pipeline(
            "mock-provider", "mock-model", lambda: b"raw",
            lambda raw: b"accepted", lambda payload: True, max_attempts=1)
        attempt = result.attempts[0]
        corrupted = type(attempt)(attempt.invocation_id, attempt.provider, attempt.model,
            attempt.response_byte_length, attempt.response_sha256,
            attempt.extracted_byte_length, "0" * 64, attempt.accepted, attempt.terminal)
        with self.assertRaises(ValueError):
            MockPipelineResult((corrupted,), result.selected_invocation_id,
                               result.accepted_bytes)

    def test_result_rejects_second_acceptance_after_selected_attempt(self):
        result = run_injected_mock_pipeline(
            "mock-provider", "mock-model", lambda: b"raw",
            lambda raw: b"accepted", lambda payload: True, max_attempts=1)
        attempt = result.attempts[0]
        later_accepted = type(attempt)(
            "different-invocation", attempt.provider, attempt.model,
            attempt.response_byte_length, attempt.response_sha256,
            attempt.extracted_byte_length, attempt.extracted_sha256, True, "accepted")
        with self.assertRaises(ValueError):
            MockPipelineResult((attempt, later_accepted),
                               result.selected_invocation_id,
                               result.accepted_bytes)

    def test_result_rejects_unaccepted_selected_attempt(self):
        result = run_injected_mock_pipeline(
            "mock-provider", "mock-model", lambda: b"raw",
            lambda raw: b"accepted", lambda payload: True, max_attempts=1)
        attempt = result.attempts[0]
        rejected = type(attempt)(attempt.invocation_id, attempt.provider, attempt.model,
            attempt.response_byte_length, attempt.response_sha256,
            attempt.extracted_byte_length, attempt.extracted_sha256, False, "callback_error")
        with self.assertRaises(ValueError):
            MockPipelineResult((rejected,), result.selected_invocation_id,
                               result.accepted_bytes)

    def test_acceptance_receives_exact_extracted_bytes(self):
        seen = []
        result = run_injected_mock_pipeline(
            "mock-provider", "mock-model",
            lambda: b"provider bytes",
            lambda raw: b"adapter canonical bytes",
            lambda payload: seen.append(payload) or True,
            max_attempts=1,
        )
        self.assertEqual(seen, [b"adapter canonical bytes"])
        self.assertEqual(result.accepted_bytes, seen[0])

    def test_text_transport_response_fails_closed(self):
        with self.assertRaises(RuntimeError):
            run_injected_mock_pipeline("mock-provider", "mock-model",
                lambda: "not bytes", lambda raw: raw.encode(),
                lambda payload: True, max_attempts=1)

    def test_text_extraction_fails_closed_and_retry_is_separate(self):
        def transport():
            return b"response"
        def extract(raw):
            return "ambiguous text"
        def accept(payload):
            return True
        with self.assertRaises(RuntimeError):
            run_injected_mock_pipeline("mock-provider", "mock-model",
                transport, extract, accept, max_attempts=2)

    def test_false_or_truthy_non_boolean_acceptance_rejected(self):
        for value in (False, 1, "yes", None):
            with self.subTest(value=value), self.assertRaises(RuntimeError):
                run_injected_mock_pipeline("mock-provider", "mock-model",
                    lambda: b"r", lambda raw: b"e",
                    lambda payload: value, max_attempts=1)

    def test_exhausted_run_exposes_unique_content_free_attempt_diagnostics(self):
        with self.assertRaises(MockPipelineError) as caught:
            run_injected_mock_pipeline("mock-provider", "mock-model",
                lambda: (_ for _ in ()).throw(TimeoutError("private detail")),
                lambda raw: raw, lambda payload: True, max_attempts=3)
        attempts = caught.exception.attempts
        self.assertEqual(len(attempts), 3)
        self.assertEqual(len({a.invocation_id for a in attempts}), 3)
        self.assertTrue(all(a.terminal == "callback_error" for a in attempts))
        self.assertNotIn("private detail", str(caught.exception))
        self.assertNotIn("response", repr(attempts))
        self.assertNotIn("private detail", repr(attempts))

    def test_exhaustion_diagnostic_rejects_malformed_identity_and_disposition(self):
        for args in (
            ("", "provider", "model", False, "callback_error"),
            ("id", " ", "model", False, "callback_error"),
            ("id", "provider", "model", 1, "callback_error"),
            ("id", "provider", "model", False, "unknown"),
            ("id", "provider", "model", True, "callback_error"),
            ("id", "provider", "model", False, "accepted"),
        ):
            with self.subTest(args=args), self.assertRaises((ValueError, TypeError)):
                MockAttemptDiagnostic(*args)

    def test_pipeline_error_rejects_malformed_diagnostic_history(self):
        rejected = MockAttemptDiagnostic("id", "provider", "model", False,
                                         "callback_error")
        accepted = MockAttemptDiagnostic("accepted-id", "provider", "model", True,
                                         "accepted")
        for attempts in ((), [rejected], (None,), (rejected, rejected),
                         (accepted,), tuple(rejected for _ in range(9))):
            with self.subTest(attempts=attempts), self.assertRaises((ValueError, TypeError)):
                MockPipelineError(attempts)

    def test_pipeline_error_accepts_unique_rejected_diagnostics(self):
        records = (
            MockAttemptDiagnostic("id-1", "provider", "model", False, "callback_error"),
            MockAttemptDiagnostic("id-2", "provider", "model", False, "callback_error"),
        )
        error = MockPipelineError(records)
        self.assertEqual(error.attempts, records)
        self.assertNotIn("private", str(error))

    def test_exhaustion_diagnostic_accepts_closed_valid_states(self):
        self.assertEqual(MockAttemptDiagnostic("id", "provider", "model", False,
                                               "callback_error").terminal,
                         "callback_error")
        self.assertEqual(MockAttemptDiagnostic("id", "provider", "model", True,
                                               "accepted").terminal,
                         "accepted")

    def test_provider_and_model_inputs_fail_closed_before_callbacks(self):
        calls = []
        for provider, model in (("", "model"), ("provider", " "),
                                (None, "model"), ("provider", 3)):
            with self.subTest(provider=provider, model=model), self.assertRaises(ValueError):
                run_injected_mock_pipeline(provider, model,
                    lambda: calls.append("transport") or b"r",
                    lambda raw: b"e", lambda payload: True)
        self.assertEqual(calls, [])

    def test_attempt_bound_validated(self):
        for count in (0, 9, True, 1.5):
            with self.subTest(count=count), self.assertRaises(ValueError):
                run_injected_mock_pipeline("mock-provider", "mock-model",
                    lambda: b"r", lambda raw: b"e",
                    lambda payload: True, max_attempts=count)


if __name__ == "__main__":
    unittest.main()
