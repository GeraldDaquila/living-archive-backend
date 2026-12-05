"""Deterministic tests for transport-origin attestation primitives."""
import unittest

from transport_origin_attestation import (
    TransportAttestation,
    TransportDisposition,
    TransportInvocation,
    preflight_denial,
    TransportAttemptCollector,
    execute_mockable_transport,
    TransportPhaseCollector,
)


class TransportOriginAttestationTests(unittest.TestCase):
    def test_invocation_rejects_non_string_identity_instead_of_coercing(self):
        for provider, model in ((None, "model-x"), (123, "model-x"), ("gemini", None), ("gemini", 456)):
            with self.assertRaises(TypeError):
                TransportInvocation(provider, model)

    def test_identity_is_minted_only_at_transport_entry(self):
        call = TransportInvocation("Groq", "model-x")
        self.assertEqual(call.invocation_id, "")
        entered = call.enter()
        self.assertTrue(entered.invocation_id)
        self.assertEqual(entered.provider, "groq")
        self.assertEqual(entered.disposition, TransportDisposition.ENTERED)
        self.assertTrue(entered.has_invocation_identity)
        self.assertFalse(entered.terminal)

    def test_preflight_denial_does_not_mint_transport_identity(self):
        call = TransportInvocation("gemini", "model-y")
        with self.assertRaises(PermissionError):
            preflight_denial("gemini", "model-y")
        self.assertEqual(call.invocation_id, "")

    def test_terminal_event_must_follow_entry_and_preserve_identity(self):
        call = TransportInvocation("workers_ai", "model-z")
        with self.assertRaises(RuntimeError):
            call.finish(TransportDisposition.TIMEOUT)
        entered = call.enter()
        terminal = call.finish(TransportDisposition.HTTP_ERROR, response_received=True, http_status=429)
        self.assertEqual(terminal.invocation_id, entered.invocation_id)
        self.assertTrue(terminal.response_received)
        self.assertTrue(terminal.terminal)

    def test_timeout_has_identity_but_is_not_response_or_generation_success(self):
        call = TransportInvocation("openrouter", "router/free")
        entered = call.enter()
        terminal = call.finish(TransportDisposition.TIMEOUT)
        self.assertEqual(terminal.invocation_id, entered.invocation_id)
        self.assertFalse(terminal.response_received)
        self.assertTrue(terminal.has_invocation_identity)

    def test_intermediate_transport_phases_cannot_close_invocation(self):
        call = TransportInvocation("groq", "model-x")
        call.enter()
        for phase in (
            TransportDisposition.RESPONSE_RECEIVED,
            TransportDisposition.BODY_COMPLETE,
            TransportDisposition.DECODE_COMPLETE,
        ):
            with self.subTest(phase=phase):
                with self.assertRaises(ValueError):
                    call.finish(phase, response_received=True, http_status=200)
                self.assertFalse(call._terminal)
        call.observe(TransportDisposition.RESPONSE_RECEIVED,
                     response_received=True, http_status=200)
        call.observe(TransportDisposition.BODY_COMPLETE,
                     response_received=True, http_status=200)
        call.observe(TransportDisposition.DECODE_COMPLETE,
                     response_received=True, http_status=200)
        terminal = call.finish(TransportDisposition.PARSE_COMPLETE,
                               response_received=True, http_status=200)
        self.assertTrue(terminal.terminal)

    def test_terminal_record_has_identity_and_terminal_disposition(self):
        call = TransportInvocation("gemini", "model-x")
        call.enter()
        terminal = call.finish(TransportDisposition.TIMEOUT)
        self.assertTrue(terminal.has_invocation_identity)
        self.assertTrue(terminal.terminal)


    def test_identity_property_does_not_claim_transport_entry(self):
        # A public record with a fabricated ID is not lifecycle-validated proof.
        fabricated = TransportAttestation(
            "fabricated-id", "gemini", "model-x", TransportDisposition.TIMEOUT
        )
        self.assertTrue(fabricated.has_invocation_identity)
        self.assertFalse(hasattr(fabricated, "transport_entered"))

    def test_invocation_id_is_single_use(self):
        call = TransportInvocation("gemini", "model-x")
        call.enter()
        with self.assertRaises(RuntimeError):
            call.enter()

    def test_invalid_terminal_does_not_close_invocation(self):
        call = TransportInvocation("gemini", "model-x")
        call.enter()
        with self.assertRaises(ValueError):
            call.finish(TransportDisposition.HTTP_ERROR, http_status=429)
        valid = call.finish(TransportDisposition.TIMEOUT)
        self.assertEqual(valid.disposition, TransportDisposition.TIMEOUT)

    def test_terminal_disposition_is_single_use(self):
        call = TransportInvocation("gemini", "model-x")
        call.enter()
        call.finish(TransportDisposition.TIMEOUT)
        with self.assertRaises(RuntimeError):
            call.finish(TransportDisposition.RESPONSE_RECEIVED, response_received=True, http_status=200)

    def test_attestation_rejects_coerced_response_flag_and_boolean_status(self):
        with self.assertRaises(TypeError):
            TransportAttestation("id", "gemini", "model-x", TransportDisposition.TIMEOUT, response_received=1)
        with self.assertRaises(TypeError):
            TransportAttestation("id", "gemini", "model-x", TransportDisposition.HTTP_ERROR, http_status=True)

    def test_fabricated_empty_identity_is_rejected(self):
        with self.assertRaises(ValueError):
            TransportAttestation("", "gemini", "model-x", TransportDisposition.TIMEOUT)

    def test_entry_event_cannot_claim_response(self):
        with self.assertRaises(ValueError):
            TransportAttestation("id", "gemini", "model-x", TransportDisposition.ENTERED, response_received=True)

    def test_response_disposition_requires_success_status_and_response_flag(self):
        with self.assertRaises(ValueError):
            TransportAttestation("id", "gemini", "model-x", TransportDisposition.RESPONSE_RECEIVED)
        with self.assertRaises(ValueError):
            TransportAttestation("id", "gemini", "model-x", TransportDisposition.RESPONSE_RECEIVED, response_received=True, http_status=500)

    def test_http_error_disposition_requires_error_status(self):
        with self.assertRaises(ValueError):
            TransportAttestation("id", "gemini", "model-x", TransportDisposition.HTTP_ERROR, http_status=200)
        with self.assertRaises(ValueError):
            TransportAttestation("id", "gemini", "model-x", TransportDisposition.HTTP_ERROR, http_status=999)

    def test_http_error_requires_response_received_flag(self):
        with self.assertRaises(ValueError):
            TransportAttestation("id", "gemini", "model-x", TransportDisposition.HTTP_ERROR, http_status=429)
        valid = TransportAttestation("id", "gemini", "model-x", TransportDisposition.HTTP_ERROR, response_received=True, http_status=429)
        self.assertTrue(valid.response_received)

    def test_transport_failure_cannot_claim_response(self):
        for disposition in (TransportDisposition.TIMEOUT, TransportDisposition.NETWORK_ERROR):
            with self.assertRaises(ValueError):
                TransportAttestation("id", "gemini", "model-x", disposition, response_received=True)



    def test_post_response_failure_requires_response_status(self):
        for disposition in (
            TransportDisposition.BODY_READ_ERROR,
            TransportDisposition.DECODE_ERROR,
            TransportDisposition.PARSE_ERROR,
        ):
            with self.assertRaises(ValueError):
                TransportAttestation("id", "gemini", "model-x", disposition)
            valid = TransportAttestation(
                "id", "gemini", "model-x", disposition,
                response_received=True, http_status=200,
            )
            self.assertTrue(valid.response_received)

    def test_post_response_failures_require_2xx_and_response_flag(self):
        for disposition in (TransportDisposition.BODY_READ_ERROR, TransportDisposition.DECODE_ERROR, TransportDisposition.PARSE_ERROR):
            with self.assertRaises(ValueError):
                TransportAttestation("id", "gemini", "model-x", disposition)
            with self.assertRaises(ValueError):
                TransportAttestation("id", "gemini", "model-x", disposition, response_received=True, http_status=500)
            valid = TransportAttestation("id", "gemini", "model-x", disposition, response_received=True, http_status=200)
            self.assertTrue(valid.response_received)

    def test_network_timeout_cannot_claim_http_status(self):
        for disposition in (
            TransportDisposition.NETWORK_ERROR,
            TransportDisposition.TIMEOUT,
        ):
            with self.assertRaises(ValueError):
                TransportAttestation(
                    "id", "gemini", "model-x", disposition, http_status=504,
                )


    def test_phase_collector_rejected_event_does_not_mutate_state(self):
        c = TransportPhaseCollector()
        call = TransportInvocation("gemini", "model-x")
        entry = call.enter()
        c.record(entry)
        # Terminal closure must be emitted through finish(), not observe().
        bad = TransportAttestation(
            call.invocation_id, "gemini", "model-x",
            TransportDisposition.PARSE_COMPLETE,
            response_received=True, http_status=200,
            _provenance_token=call._provenance_token,
        )
        before = c.snapshot()
        with self.assertRaises(ValueError):
            c.record(bad)
        self.assertEqual(c.snapshot(), before)
        self.assertEqual(c.incomplete_invocations(), (call.invocation_id,))
        c.record(call.observe(TransportDisposition.RESPONSE_RECEIVED,
            response_received=True, http_status=200))
        self.assertEqual(len(c.snapshot()), 2)

    def test_phase_collector_keeps_concurrent_attempts_isolated(self):
        c = TransportPhaseCollector()
        first = TransportInvocation("gemini", "model-a")
        second = TransportInvocation("openrouter", "model-b")
        c.record(first.enter())
        c.record(second.enter())
        c.record(second.observe(TransportDisposition.RESPONSE_RECEIVED,
            response_received=True, http_status=200))
        c.record(second.observe(TransportDisposition.BODY_COMPLETE,
            response_received=True, http_status=200))
        c.record(second.observe(TransportDisposition.DECODE_COMPLETE,
            response_received=True, http_status=200))
        c.record(second.finish(TransportDisposition.PARSE_COMPLETE,
            response_received=True, http_status=200))
        c.record(first.finish(TransportDisposition.TIMEOUT))
        self.assertEqual(c.incomplete_invocations(), ())
        events = c.snapshot()
        self.assertEqual(events[0].invocation_id, events[-1].invocation_id)
        self.assertEqual(events[1].invocation_id, events[2].invocation_id)
        self.assertEqual(events[1].invocation_id, events[5].invocation_id)
        self.assertNotEqual(events[0].invocation_id, events[1].invocation_id)

    def test_characterizes_publicly_fabricated_phase_token_as_accepted(self):
        # The token is an ordinary caller-created object passed through the
        # public dataclass constructor. A coherent fabricated lifecycle can
        # therefore satisfy the collector without TransportInvocation.enter().
        collector = TransportPhaseCollector()
        token = object()
        ident = "synthetic-call-id"
        phases = [
            TransportDisposition.ENTERED,
            TransportDisposition.RESPONSE_RECEIVED,
            TransportDisposition.BODY_COMPLETE,
            TransportDisposition.DECODE_COMPLETE,
            TransportDisposition.PARSE_COMPLETE,
        ]
        for phase in phases:
            collector.record(TransportAttestation(
                ident, "gemini", "model-x", phase,
                response_received=phase is not TransportDisposition.ENTERED,
                http_status=None if phase is TransportDisposition.ENTERED else 200,
                _provenance_token=token,
            ))
        self.assertEqual(collector.incomplete_invocations(), ())
        self.assertEqual(len(collector.snapshot()), 5)

    def test_phase_collector_rejects_fabricated_entry_without_provenance(self):
        c = TransportPhaseCollector()
        fabricated = TransportAttestation("made-up", "gemini", "model-x",
            TransportDisposition.ENTERED)
        with self.assertRaises(ValueError):
            c.record(fabricated)

    def test_phase_collector_rejects_event_from_different_invocation_token(self):
        c = TransportPhaseCollector()
        first = TransportInvocation("gemini", "model-x")
        second = TransportInvocation("gemini", "model-x")
        c.record(first.enter())
        second.enter()
        with self.assertRaises(ValueError):
            c.record(second.observe(TransportDisposition.RESPONSE_RECEIVED,
                response_received=True, http_status=200))

    def test_phase_collector_accepts_complete_successful_lifecycle(self):
        c = TransportPhaseCollector()
        call = TransportInvocation("gemini", "model-x")
        c.record(call.enter())
        for phase in (
            TransportDisposition.RESPONSE_RECEIVED,
            TransportDisposition.BODY_COMPLETE,
            TransportDisposition.DECODE_COMPLETE,
        ):
            c.record(call.observe(phase, response_received=True, http_status=200))
        c.record(call.finish(TransportDisposition.PARSE_COMPLETE,
            response_received=True, http_status=200))
        self.assertEqual(c.incomplete_invocations(), ())
        self.assertEqual(len(c.snapshot()), 5)

    def test_phase_collector_rejects_parse_before_decode_and_body(self):
        c = TransportPhaseCollector()
        call = TransportInvocation("gemini", "model-x")
        c.record(call.enter())
        c.record(call.observe(TransportDisposition.RESPONSE_RECEIVED, response_received=True, http_status=200))
        with self.assertRaises(ValueError):
            c.record(call.observe(TransportDisposition.PARSE_COMPLETE, response_received=True, http_status=200))

    def test_phase_collector_rejects_duplicate_entry_and_post_terminal_event(self):
        c = TransportPhaseCollector()
        call = TransportInvocation("gemini", "model-x")
        entry = call.enter()
        c.record(entry)
        with self.assertRaises(ValueError):
            c.record(entry)
        c.record(call.finish(TransportDisposition.TIMEOUT))
        late = TransportAttestation(call.invocation_id, "gemini", "model-x",
            TransportDisposition.RESPONSE_RECEIVED, response_received=True, http_status=200,
            _provenance_token=call._provenance_token)
        with self.assertRaises(ValueError):
            c.record(late)

    def test_phase_collector_rejects_provider_model_cross_binding(self):
        c = TransportPhaseCollector()
        call = TransportInvocation("gemini", "model-x")
        c.record(call.enter())
        with self.assertRaises(ValueError):
            c.record(TransportAttestation(call.invocation_id, "openai", "other-model",
                TransportDisposition.RESPONSE_RECEIVED, response_received=True, http_status=200,
                _provenance_token=call._provenance_token))

    def test_phase_events_distinguish_headers_body_decode_and_parse(self):
        common = dict(invocation_id="phase-id", provider="gemini", model="model-x",
                      response_received=True, http_status=200)
        for phase in (
            TransportDisposition.BODY_COMPLETE,
            TransportDisposition.DECODE_COMPLETE,
            TransportDisposition.PARSE_COMPLETE,
        ):
            event = TransportAttestation(disposition=phase, **common)
            self.assertTrue(event.response_received)
            self.assertEqual(event.http_status, 200)

    def test_phase_events_reject_missing_response_or_non_2xx_status(self):
        for phase in (
            TransportDisposition.BODY_COMPLETE,
            TransportDisposition.DECODE_COMPLETE,
            TransportDisposition.PARSE_COMPLETE,
            TransportDisposition.BODY_READ_ERROR,
            TransportDisposition.DECODE_ERROR,
            TransportDisposition.PARSE_ERROR,
        ):
            with self.assertRaises(ValueError):
                TransportAttestation("phase-id", "gemini", "model-x", phase)
            with self.assertRaises(ValueError):
                TransportAttestation("phase-id", "gemini", "model-x", phase,
                                    response_received=True, http_status=500)

    def test_collector_keeps_retry_attempts_distinct_in_order(self):
        collector = TransportAttemptCollector()
        first = TransportInvocation("openrouter", "router/free")
        second = TransportInvocation("openrouter", "router/free")
        collector.record(first.enter())
        collector.record(first.finish(TransportDisposition.PARSE_COMPLETE, response_received=True, http_status=200))
        collector.record(second.enter())
        collector.record(second.finish(TransportDisposition.NETWORK_ERROR))
        records = collector.snapshot()
        self.assertEqual(len(records), 4)
        self.assertNotEqual(records[0].invocation_id, records[2].invocation_id)
        self.assertEqual(records[0].invocation_id, records[1].invocation_id)
        self.assertEqual(records[2].invocation_id, records[3].invocation_id)

    def test_phase_collector_terminal_http_failure_closes_without_parse_phases(self):
        collector = TransportPhaseCollector()
        call = TransportInvocation("gemini", "model-x")
        collector.record(call.enter())
        collector.record(call.finish(
            TransportDisposition.HTTP_ERROR,
            response_received=True, http_status=429,
        ))
        self.assertEqual(collector.incomplete_invocations(), ())
        self.assertEqual(
            [event.disposition for event in collector.snapshot()],
            [TransportDisposition.ENTERED, TransportDisposition.HTTP_ERROR],
        )
        # HTTP rejection closes the attempt at headers; body/decode/parse
        # are neither claimed nor required for a closed failed attempt.

    def test_characterizes_closed_failure_as_not_incomplete_but_not_success(self):
        collector = TransportPhaseCollector()
        timed_out = TransportInvocation("gemini", "model-timeout")
        collector.record(timed_out.enter())
        collector.record(timed_out.finish(TransportDisposition.TIMEOUT))
        http_failed = TransportInvocation("gemini", "model-http-error")
        collector.record(http_failed.enter())
        collector.record(http_failed.finish(
            TransportDisposition.HTTP_ERROR,
            response_received=True, http_status=503,
        ))
        self.assertEqual(collector.incomplete_invocations(), ())
        self.assertEqual(
            [event.disposition for event in collector.snapshot() if event.terminal],
            [TransportDisposition.TIMEOUT, TransportDisposition.HTTP_ERROR],
        )
        # Empty incomplete set means all observed attempts closed, not that
        # any attempt parsed successfully or was accepted downstream.

    def test_characterizes_provenance_token_reuse_across_invocations(self):
        # The collector stores tokens per ID but does not require a token to
        # be unique to one lifecycle. A caller can reuse one token for two
        # fully declared invocation histories; token equality is correlation,
        # not a unique minting/authenticity guarantee.
        collector = TransportPhaseCollector()
        shared_token = object()
        for ident in ("synthetic-attempt-A", "synthetic-attempt-B"):
            for phase in (
                TransportDisposition.ENTERED,
                TransportDisposition.RESPONSE_RECEIVED,
                TransportDisposition.BODY_COMPLETE,
                TransportDisposition.DECODE_COMPLETE,
                TransportDisposition.PARSE_COMPLETE,
            ):
                collector.record(TransportAttestation(
                    ident, "gemini", "model-x", phase,
                    response_received=phase is not TransportDisposition.ENTERED,
                    http_status=None if phase is TransportDisposition.ENTERED else 200,
                    _provenance_token=shared_token,
                ))
        self.assertEqual(collector.incomplete_invocations(), ())
        self.assertEqual(
            {event._provenance_token for event in collector.snapshot()},
            {shared_token},
        )

    def test_characterizes_phase_ledger_as_claims_without_body_byte_binding(self):
        # Phase events only assert that each milestone was declared. The
        # TransportAttestation schema carries no response/body bytes or digest,
        # so the strict phase collector cannot independently verify the bytes
        # that were actually read, decoded, or parsed.
        collector = TransportPhaseCollector()
        token = object()
        ident = "phase-only-byte-unbound"
        for phase in (
            TransportDisposition.ENTERED,
            TransportDisposition.RESPONSE_RECEIVED,
            TransportDisposition.BODY_COMPLETE,
            TransportDisposition.DECODE_COMPLETE,
            TransportDisposition.PARSE_COMPLETE,
        ):
            collector.record(TransportAttestation(
                ident, "gemini", "model-x", phase,
                response_received=phase is not TransportDisposition.ENTERED,
                http_status=None if phase is TransportDisposition.ENTERED else 200,
                _provenance_token=token,
            ))
        self.assertEqual(collector.incomplete_invocations(), ())
        self.assertFalse(hasattr(collector.snapshot()[-1], "body_sha256"))
        self.assertFalse(hasattr(collector.snapshot()[-1], "parsed_output_digest"))

    def test_characterizes_attempt_collector_accepting_parse_terminal_without_phases(self):
        # The lightweight attempt collector checks entry/terminal closure,
        # not response-body-decode-parse ordering. Strict phase validation is
        # a separate collector and consumers must select the right contract.
        collector = TransportAttemptCollector()
        ident = "minimal-fabricated-lifecycle"
        collector.record(TransportAttestation(
            ident, "gemini", "model-x", TransportDisposition.ENTERED))
        collector.record(TransportAttestation(
            ident, "gemini", "model-x", TransportDisposition.PARSE_COMPLETE,
            response_received=True, http_status=200))
        self.assertEqual(collector.incomplete_invocations(), ())
        self.assertEqual(len(collector.snapshot()), 2)

    def test_collector_rejects_duplicate_entry_and_terminal_events(self):
        collector = TransportAttemptCollector()
        call = TransportInvocation("gemini", "model-x")
        entered = call.enter()
        terminal = call.finish(TransportDisposition.TIMEOUT)
        collector.record(entered)
        with self.assertRaises(ValueError):
            collector.record(entered)
        collector.record(terminal)
        with self.assertRaises(ValueError):
            collector.record(terminal)

    def test_collector_rejects_terminal_before_entry(self):
        collector = TransportAttemptCollector()
        terminal = TransportInvocation("gemini", "model-x").finish
        call = TransportInvocation("gemini", "model-x")
        with self.assertRaises(RuntimeError):
            terminal(TransportDisposition.TIMEOUT)
        with self.assertRaises(ValueError):
            collector.record(TransportAttestation(
                "orphan-id", "gemini", "model-x", TransportDisposition.TIMEOUT
            ))


    def test_collector_rejects_terminal_provider_or_model_mismatch(self):
        collector = TransportAttemptCollector()
        entry = TransportAttestation(
            "shared-id", "gemini", "model-x", TransportDisposition.ENTERED
        )
        collector.record(entry)
        mismatched_provider = TransportAttestation(
            "shared-id", "groq", "model-x", TransportDisposition.TIMEOUT
        )
        with self.assertRaises(ValueError):
            collector.record(mismatched_provider)
        mismatched_model = TransportAttestation(
            "shared-id", "gemini", "model-other", TransportDisposition.TIMEOUT
        )
        with self.assertRaises(ValueError):
            collector.record(mismatched_model)
        self.assertEqual(collector.incomplete_invocations(), ("shared-id",))


    def test_collector_rejects_any_event_after_terminal(self):
        collector = TransportAttemptCollector()
        call = TransportInvocation("gemini", "model-x")
        entered = call.enter()
        terminal = call.finish(TransportDisposition.TIMEOUT)
        collector.record(entered)
        collector.record(terminal)
        late_terminal = TransportAttestation(
            entered.invocation_id, "gemini", "model-x", TransportDisposition.TIMEOUT
        )
        with self.assertRaises(ValueError):
            collector.record(late_terminal)
        self.assertEqual(len(collector.snapshot()), 2)

    def test_collector_rejected_record_does_not_mutate_snapshot_or_state(self):
        collector = TransportAttemptCollector()
        call = TransportInvocation("gemini", "model-x")
        entered = call.enter()
        collector.record(entered)
        bad = TransportAttestation(entered.invocation_id, "groq", "model-x", TransportDisposition.TIMEOUT)
        with self.assertRaises(ValueError):
            collector.record(bad)
        self.assertEqual(collector.snapshot(), (entered,))
        self.assertEqual(collector.incomplete_invocations(), (entered.invocation_id,))
        terminal = call.finish(TransportDisposition.TIMEOUT)
        collector.record(terminal)
        self.assertEqual(collector.incomplete_invocations(), ())

    def test_collector_reports_unfinished_attempts(self):
        collector = TransportAttemptCollector()
        call = TransportInvocation("gemini", "model-x")
        collector.record(call.enter())
        self.assertEqual(collector.incomplete_invocations(), (call.invocation_id,))
        collector.record(call.finish(TransportDisposition.TIMEOUT))
        self.assertEqual(collector.incomplete_invocations(), ())

    def test_attempt_collector_keeps_response_phase_open_until_parse_complete(self):
        collector = TransportAttemptCollector()
        call = TransportInvocation("gemini", "model-x")
        entered = call.enter()
        response = call.observe(
            TransportDisposition.RESPONSE_RECEIVED,
            response_received=True, http_status=200,
        )
        body = call.observe(
            TransportDisposition.BODY_COMPLETE,
            response_received=True, http_status=200,
        )
        decoded = call.observe(
            TransportDisposition.DECODE_COMPLETE,
            response_received=True, http_status=200,
        )
        parsed = call.finish(
            TransportDisposition.PARSE_COMPLETE,
            response_received=True, http_status=200,
        )

        collector.record(entered)
        collector.record(response)
        self.assertEqual(collector.incomplete_invocations(), (call.invocation_id,))
        collector.record(body)
        collector.record(decoded)
        self.assertEqual(collector.incomplete_invocations(), (call.invocation_id,))
        collector.record(parsed)
        self.assertEqual(collector.incomplete_invocations(), ())
        self.assertEqual(
            [event.disposition for event in collector.snapshot()],
            [
                TransportDisposition.ENTERED,
                TransportDisposition.RESPONSE_RECEIVED,
                TransportDisposition.BODY_COMPLETE,
                TransportDisposition.DECODE_COMPLETE,
                TransportDisposition.PARSE_COMPLETE,
            ],
        )

    def test_mockable_transport_records_entry_and_response_without_changing_return(self):
        collector = TransportAttemptCollector()
        call = TransportInvocation("gemini", "model-x")
        payload = {"choices": [{"text": "fixture"}]}
        result = execute_mockable_transport(call, collector, lambda: (payload, 200))
        self.assertEqual(result, (payload, 200))
        events = collector.snapshot()
        self.assertEqual([event.disposition for event in events], [TransportDisposition.ENTERED, TransportDisposition.RESPONSE_RECEIVED])
        self.assertEqual(events[0].invocation_id, events[1].invocation_id)

    def test_mockable_transport_out_of_range_status_closes_attempt_without_claiming_status(self):
        collector = TransportAttemptCollector()
        call = TransportInvocation("gemini", "model-x")
        with self.assertRaises(ValueError):
            execute_mockable_transport(call, collector, lambda: (object(), 600))
        events = collector.snapshot()
        self.assertEqual(events[-1].disposition, TransportDisposition.RESPONSE_METADATA_ERROR)
        self.assertIsNone(events[-1].http_status)
        self.assertEqual(collector.incomplete_invocations(), ())

    def test_mockable_transport_classifies_redirect_as_unexpected_status(self):
        collector = TransportAttemptCollector()
        call = TransportInvocation("gemini", "model-x")
        execute_mockable_transport(call, collector, lambda: (object(), 302))
        terminal = collector.snapshot()[-1]
        self.assertEqual(terminal.disposition, TransportDisposition.UNEXPECTED_HTTP_STATUS)
        self.assertEqual(terminal.http_status, 302)

    def test_mockable_transport_records_timeout_without_exception_text(self):
        collector = TransportAttemptCollector()
        call = TransportInvocation("gemini", "model-x")
        def timeout_call():
            raise TimeoutError("sensitive provider detail must not enter receipt")
        with self.assertRaises(TimeoutError):
            execute_mockable_transport(call, collector, timeout_call)
        events = collector.snapshot()
        self.assertEqual(events[-1].disposition, TransportDisposition.TIMEOUT)
        self.assertNotIn("sensitive provider detail", repr(events))

    def test_mockable_transport_does_not_fabricate_status_when_metadata_invalid(self):
        collector = TransportAttemptCollector()
        call = TransportInvocation("gemini", "model-x")
        with self.assertRaises(TypeError):
            execute_mockable_transport(call, collector, lambda: (object(), True))
        terminal = collector.snapshot()[-1]
        self.assertEqual(terminal.disposition, TransportDisposition.RESPONSE_METADATA_ERROR)
        self.assertTrue(terminal.response_received)
        self.assertIsNone(terminal.http_status)

    def test_collector_failure_does_not_prevent_transport_or_replace_return(self):
        class BrokenCollector:
            def record(self, event):
                raise RuntimeError("observer detail must not escape")

        call = TransportInvocation("gemini", "model-x")
        expected = ({"fixture": "response"}, 200)
        actual = execute_mockable_transport(call, BrokenCollector(), lambda: expected)
        self.assertEqual(actual, expected)

    def test_collector_failure_does_not_replace_original_transport_exception(self):
        class BrokenCollector:
            def record(self, event):
                raise RuntimeError("observer detail must not escape")

        call = TransportInvocation("gemini", "model-x")
        original = TimeoutError("original transport exception")
        def transport():
            raise original
        with self.assertRaises(TimeoutError) as caught:
            execute_mockable_transport(call, BrokenCollector(), transport)
        self.assertIs(caught.exception, original)

    def test_snapshot_is_point_in_time_immutable(self):
        collector = TransportAttemptCollector()
        call = TransportInvocation("gemini", "model-x")
        collector.record(call.enter())
        earlier = collector.snapshot()
        collector.record(call.finish(TransportDisposition.TIMEOUT))
        self.assertEqual(len(earlier), 1)
        self.assertEqual(len(collector.snapshot()), 2)
        self.assertIsInstance(earlier, tuple)

    def test_callers_have_independent_collectors(self):
        first = TransportAttemptCollector()
        second = TransportAttemptCollector()
        first.record(TransportInvocation("gemini", "model-x").enter())
        self.assertEqual(len(first.snapshot()), 1)
        self.assertEqual(len(second.snapshot()), 0)


    def test_phase_collector_rejects_body_decode_parse_failure_before_headers(self):
        for disposition in (
            TransportDisposition.BODY_READ_ERROR,
            TransportDisposition.DECODE_ERROR,
            TransportDisposition.PARSE_ERROR,
        ):
            collector = TransportPhaseCollector()
            call = TransportInvocation("gemini", "model-x")
            collector.record(call.enter())
            event = call.finish(disposition, response_received=True, http_status=200)
            with self.assertRaises(ValueError):
                collector.record(event)
            self.assertEqual(len(collector.snapshot()), 1)
            self.assertEqual(collector.incomplete_invocations(), (call.invocation_id,))

    def test_phase_collector_requires_matching_status_after_headers(self):
        collector = TransportPhaseCollector()
        call = TransportInvocation("gemini", "model-x")
        collector.record(call.enter())
        collector.record(call.observe(TransportDisposition.RESPONSE_RECEIVED,
            response_received=True, http_status=200))
        mismatched = call.observe(TransportDisposition.BODY_COMPLETE,
            response_received=True, http_status=201)
        with self.assertRaises(ValueError):
            collector.record(mismatched)
        self.assertEqual(len(collector.snapshot()), 2)
        collector.record(call.observe(TransportDisposition.BODY_COMPLETE,
            response_received=True, http_status=200))
        collector.record(call.observe(TransportDisposition.DECODE_COMPLETE,
            response_received=True, http_status=200))
        collector.record(call.finish(TransportDisposition.PARSE_ERROR,
            response_received=True, http_status=200))
        self.assertEqual(collector.incomplete_invocations(), ())

    def test_observe_rejects_terminal_dispositions_and_finish_owns_closure(self):
        call = TransportInvocation("gemini", "model-x")
        call.enter()
        for disposition in (
            TransportDisposition.PARSE_COMPLETE,
            TransportDisposition.TIMEOUT,
            TransportDisposition.PARSE_ERROR,
        ):
            with self.assertRaises(ValueError):
                call.observe(disposition, response_received=True, http_status=200)
        terminal = call.finish(TransportDisposition.TIMEOUT)
        self.assertTrue(terminal.terminal)
        with self.assertRaises(RuntimeError):
            call.observe(TransportDisposition.BODY_COMPLETE,
                response_received=True, http_status=200)

    def test_terminal_property_tracks_lifecycle_end_not_every_phase(self):
        call = TransportInvocation("gemini", "model-x")
        self.assertFalse(call.enter().terminal)
        self.assertFalse(call.observe(
            TransportDisposition.RESPONSE_RECEIVED,
            response_received=True, http_status=200,
        ).terminal)
        self.assertFalse(call.observe(
            TransportDisposition.BODY_COMPLETE,
            response_received=True, http_status=200,
        ).terminal)
        self.assertFalse(call.observe(
            TransportDisposition.DECODE_COMPLETE,
            response_received=True, http_status=200,
        ).terminal)
        self.assertTrue(call.finish(
            TransportDisposition.PARSE_COMPLETE,
            response_received=True, http_status=200,
        ).terminal)

    def test_phase_collector_rejects_duplicate_id_from_second_lifecycle(self):
        collector = TransportPhaseCollector()
        first = TransportInvocation("gemini", "model-x")
        second = TransportInvocation("gemini", "model-x")
        first_entry = first.enter()
        collector.record(first_entry)
        second_entry = second.enter()
        forged_same_id = TransportAttestation(
            first_entry.invocation_id, second_entry.provider, second_entry.model,
            second_entry.disposition, _provenance_token=second_entry._provenance_token)
        before = collector.snapshot()
        with self.assertRaises(ValueError):
            collector.record(forged_same_id)
        self.assertEqual(collector.snapshot(), before)
        self.assertEqual(collector.incomplete_invocations(), (first.invocation_id,))

if __name__ == "__main__":
    unittest.main()
