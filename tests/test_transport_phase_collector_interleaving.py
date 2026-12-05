"""Adversarial interleaving tests for the isolated transport phase collector.

These tests model caller-owned concurrent attempts without network or provider code.
They establish collector ordering/isolation only, not physical transport provenance.
"""
import unittest

from transport_origin_attestation import (
    TransportAttestation,
    TransportDisposition as D,
    TransportInvocation,
    TransportPhaseCollector,
)


class InterleavedPhaseCollectorTests(unittest.TestCase):
    def test_two_attempts_can_interleave_without_cross_binding(self):
        collector = TransportPhaseCollector()
        left = TransportInvocation("gemini", "model-left")
        right = TransportInvocation("groq", "model-right")

        collector.record(left.enter())
        collector.record(right.enter())
        collector.record(left.observe(D.RESPONSE_RECEIVED, response_received=True, http_status=200))
        collector.record(right.observe(D.RESPONSE_RECEIVED, response_received=True, http_status=201))
        collector.record(right.observe(D.BODY_COMPLETE, response_received=True, http_status=201))
        collector.record(left.observe(D.BODY_COMPLETE, response_received=True, http_status=200))
        collector.record(left.observe(D.DECODE_COMPLETE, response_received=True, http_status=200))
        collector.record(right.observe(D.DECODE_COMPLETE, response_received=True, http_status=201))
        collector.record(right.finish(D.PARSE_COMPLETE, response_received=True, http_status=201))
        collector.record(left.finish(D.PARSE_COMPLETE, response_received=True, http_status=200))

        events = collector.snapshot()
        self.assertEqual(len(events), 10)
        self.assertEqual(collector.incomplete_invocations(), ())
        self.assertEqual({e.invocation_id for e in events[:2]}, {left.invocation_id, right.invocation_id})
        for ident, provider, model, status in (
            (left.invocation_id, "gemini", "model-left", 200),
            (right.invocation_id, "groq", "model-right", 201),
        ):
            bound = [e for e in events if e.invocation_id == ident]
            self.assertEqual({e.provider for e in bound}, {provider})
            self.assertEqual({e.model for e in bound}, {model})
            self.assertEqual({e.http_status for e in bound if e.http_status is not None}, {status})

    def test_body_timeout_after_headers_is_terminal_not_success(self):
        collector = TransportPhaseCollector()
        call = TransportInvocation("gemini", "model-x")
        collector.record(call.enter())
        collector.record(call.observe(D.RESPONSE_RECEIVED, response_received=True, http_status=200))
        collector.record(call.finish(D.BODY_READ_ERROR, response_received=True, http_status=200))
        self.assertEqual(collector.incomplete_invocations(), ())
        dispositions = [e.disposition for e in collector.snapshot()]
        self.assertEqual(dispositions, [D.ENTERED, D.RESPONSE_RECEIVED, D.BODY_READ_ERROR])
        self.assertNotIn(D.PARSE_COMPLETE, dispositions)

    def test_decode_and_parse_failures_close_only_at_their_valid_stage(self):
        for failure, prior in (
            (D.DECODE_ERROR, (D.RESPONSE_RECEIVED, D.BODY_COMPLETE)),
            (D.PARSE_ERROR, (D.RESPONSE_RECEIVED, D.BODY_COMPLETE, D.DECODE_COMPLETE)),
        ):
            with self.subTest(failure=failure):
                collector = TransportPhaseCollector()
                call = TransportInvocation("workers_ai", "model-x")
                collector.record(call.enter())
                for phase in prior:
                    collector.record(call.observe(phase, response_received=True, http_status=200))
                collector.record(call.finish(failure, response_received=True, http_status=200))
                self.assertEqual(collector.incomplete_invocations(), ())
                self.assertEqual(collector.snapshot()[-1].disposition, failure)

    def test_rejected_cross_attempt_event_does_not_mutate_collector(self):
        collector = TransportPhaseCollector()
        first = TransportInvocation("gemini", "model-x")
        second = TransportInvocation("gemini", "model-x")
        collector.record(first.enter())
        collector.record(second.enter())
        before = collector.snapshot()
        forged_cross_event = second.observe(D.RESPONSE_RECEIVED, response_received=True, http_status=200)
        forged_cross_event = type(forged_cross_event)(
            first.invocation_id, forged_cross_event.provider, forged_cross_event.model,
            forged_cross_event.disposition, forged_cross_event.response_received,
            forged_cross_event.http_status, forged_cross_event._provenance_token,
        )
        with self.assertRaises(ValueError):
            collector.record(forged_cross_event)
        self.assertEqual(collector.snapshot(), before)
        self.assertEqual(set(collector.incomplete_invocations()), {first.invocation_id, second.invocation_id})



    def test_same_caller_token_can_be_reused_for_distinct_invocation_ids(self):
        """Token identity is per-ID correlation, not globally unique provenance."""
        collector = TransportPhaseCollector()
        shared_token = object()
        for ident in ("caller-attempt-a", "caller-attempt-b"):
            for disposition, received, status in (
                (D.ENTERED, False, None),
                (D.RESPONSE_RECEIVED, True, 200),
                (D.BODY_COMPLETE, True, 200),
                (D.DECODE_COMPLETE, True, 200),
                (D.PARSE_COMPLETE, True, 200),
            ):
                collector.record(TransportAttestation(
                    ident, "gemini", "model-x", disposition,
                    received, status, shared_token,
                ))
        self.assertEqual(collector.incomplete_invocations(), ())
        self.assertEqual(
            {event._provenance_token for event in collector.snapshot()},
            {shared_token},
        )
        # The collector accepts two internally consistent ledgers with one
        # caller-reused token; it does not establish trusted token uniqueness.

    def test_caller_forged_token_can_submit_complete_lifecycle(self):
        """The collector checks consistency, not trusted transport origin."""
        collector = TransportPhaseCollector()
        token = object()
        ident = "caller-invented-attempt"
        phases = ((D.ENTERED, False, None), (D.RESPONSE_RECEIVED, True, 200),
                  (D.BODY_COMPLETE, True, 200), (D.DECODE_COMPLETE, True, 200),
                  (D.PARSE_COMPLETE, True, 200))
        for disposition, received, status in phases:
            collector.record(TransportAttestation(
                ident, "gemini", "caller-selected-model", disposition,
                received, status, token))
        self.assertEqual(collector.incomplete_invocations(), ())
        self.assertEqual(len(collector.snapshot()), 5)
        # A pass is expected: caller-built records are internally consistent.

if __name__ == "__main__":
    unittest.main()
