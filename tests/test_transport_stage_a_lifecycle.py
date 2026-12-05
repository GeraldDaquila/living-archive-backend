import unittest

from transport_stage_a_lifecycle import StageAEvent, StageAEventType as E, StageALifecycleCollector


def ev(ident, seq, kind, status=None, count=None, digest=None):
    return StageAEvent(ident, "mock-provider", "fixture-model", seq, kind, status, count, digest)


class StageALifecycleTests(unittest.TestCase):
    def test_partial_body_then_failure_never_becomes_complete(self):
        c = StageALifecycleCollector()
        c.record(ev("a", 0, E.TRANSPORT_ENTERED))
        c.record(ev("a", 1, E.RESPONSE_HEADERS, 200))
        c.record(ev("a", 2, E.BODY_PROGRESS, 200, 12))
        c.record(ev("a", 3, E.BODY_PROGRESS, 200, 31))
        c.record(ev("a", 4, E.BODY_FAILED, 200, 31))
        self.assertEqual(c.incomplete_invocations(), ())
        kinds = [x.event_type for x in c.snapshot()]
        self.assertNotIn(E.BODY_COMPLETE, kinds)
        self.assertNotIn(E.DECODE_COMPLETE, kinds)
        self.assertNotIn(E.PARSE_COMPLETE, kinds)

    def test_progress_must_be_monotonic_and_rejection_is_atomic(self):
        c = StageALifecycleCollector()
        c.record(ev("a", 0, E.TRANSPORT_ENTERED))
        c.record(ev("a", 1, E.RESPONSE_HEADERS, 200))
        c.record(ev("a", 2, E.BODY_PROGRESS, 200, 20))
        before = c.snapshot()
        with self.assertRaises(ValueError):
            c.record(ev("a", 3, E.BODY_PROGRESS, 200, 19))
        self.assertEqual(c.snapshot(), before)
        self.assertEqual(c.incomplete_invocations(), ("a",))

    def test_body_complete_digest_required_before_decode_parse(self):
        c = StageALifecycleCollector()
        c.record(ev("a", 0, E.TRANSPORT_ENTERED))
        c.record(ev("a", 1, E.RESPONSE_HEADERS, 200))
        c.record(ev("a", 2, E.BODY_PROGRESS, 200, 30))
        c.record(ev("a", 3, E.BODY_COMPLETE, 200, 30, "sha256:full-body"))
        c.record(ev("a", 4, E.DECODE_COMPLETE, 200, 30, "sha256:full-body"))
        c.record(ev("a", 5, E.PARSE_COMPLETE, 200, 30, "sha256:full-body"))
        self.assertEqual(c.incomplete_invocations(), ())
        self.assertEqual(len(c.snapshot()), 6)

    def test_decode_cannot_follow_body_failure(self):
        c = StageALifecycleCollector()
        c.record(ev("a", 0, E.TRANSPORT_ENTERED))
        c.record(ev("a", 1, E.RESPONSE_HEADERS, 200))
        c.record(ev("a", 2, E.BODY_PROGRESS, 200, 9))
        c.record(ev("a", 3, E.BODY_FAILED, 200, 9))
        before = c.snapshot()
        with self.assertRaises(ValueError):
            c.record(ev("a", 4, E.DECODE_COMPLETE, 200, 9, "sha256:partial"))
        self.assertEqual(c.snapshot(), before)

    def test_sequence_and_identity_are_per_attempt_and_interleaving_safe(self):
        c = StageALifecycleCollector()
        c.record(ev("a", 0, E.TRANSPORT_ENTERED))
        c.record(ev("b", 0, E.TRANSPORT_ENTERED))
        c.record(ev("a", 1, E.RESPONSE_HEADERS, 200))
        c.record(ev("b", 1, E.RESPONSE_HEADERS, 201))
        c.record(ev("b", 2, E.BODY_COMPLETE, 201, 4, "sha256:b"))
        c.record(ev("a", 2, E.BODY_FAILED, 200, 0))
        self.assertEqual(c.incomplete_invocations(), ("b",))
        # BODY_COMPLETE records byte receipt only; decode/parse still remain.
        before = c.snapshot()
        with self.assertRaises(ValueError):
            c.record(ev("b", 4, E.DECODE_COMPLETE, 201, 4, "sha256:b"))
        self.assertEqual(c.snapshot(), before)

    def test_event_cannot_claim_successful_body_without_digest(self):
        with self.assertRaises(ValueError):
            ev("a", 1, E.BODY_COMPLETE, 200, 10)

    def test_post_terminal_events_rejected(self):
        c = StageALifecycleCollector()
        c.record(ev("a", 0, E.TRANSPORT_ENTERED))
        c.record(ev("a", 1, E.RESPONSE_HEADERS, 200))
        c.record(ev("a", 2, E.BODY_FAILED, 200, 0))
        before = c.snapshot()
        with self.assertRaises(ValueError):
            c.record(ev("a", 3, E.BODY_PROGRESS, 200, 1))
        self.assertEqual(c.snapshot(), before)

    def test_decode_rejects_changed_body_digest_or_length_atomically(self):
        for digest, count in (("sha256:wrong", 30), ("sha256:full-body", 29)):
            c = StageALifecycleCollector()
            c.record(ev("a", 0, E.TRANSPORT_ENTERED))
            c.record(ev("a", 1, E.RESPONSE_HEADERS, 200))
            c.record(ev("a", 2, E.BODY_COMPLETE, 200, 30, "sha256:full-body"))
            before = c.snapshot()
            with self.assertRaises(ValueError):
                c.record(ev("a", 3, E.DECODE_COMPLETE, 200, count, digest))
            self.assertEqual(c.snapshot(), before)

    def test_parse_rejects_changed_decode_digest_or_length_atomically(self):
        for digest, count in (("sha256:wrong", 30), ("sha256:full-body", 29)):
            c = StageALifecycleCollector()
            c.record(ev("a", 0, E.TRANSPORT_ENTERED))
            c.record(ev("a", 1, E.RESPONSE_HEADERS, 200))
            c.record(ev("a", 2, E.BODY_COMPLETE, 200, 30, "sha256:full-body"))
            c.record(ev("a", 3, E.DECODE_COMPLETE, 200, 30, "sha256:full-body"))
            before = c.snapshot()
            with self.assertRaises(ValueError):
                c.record(ev("a", 4, E.PARSE_COMPLETE, 200, count, digest))
            self.assertEqual(c.snapshot(), before)


    def test_decode_failure_rejects_changed_body_digest_or_length_atomically(self):
        for digest, count in (("sha256:wrong", 30), ("sha256:full-body", 29)):
            c = StageALifecycleCollector()
            c.record(ev("a", 0, E.TRANSPORT_ENTERED))
            c.record(ev("a", 1, E.RESPONSE_HEADERS, 200))
            c.record(ev("a", 2, E.BODY_COMPLETE, 200, 30, "sha256:full-body"))
            before = c.snapshot()
            with self.assertRaises(ValueError):
                c.record(ev("a", 3, E.DECODE_FAILED, 200, count, digest))
            self.assertEqual(c.snapshot(), before)

    def test_parse_failure_rejects_changed_decode_digest_or_length_atomically(self):
        for digest, count in (("sha256:wrong", 30), ("sha256:full-body", 29)):
            c = StageALifecycleCollector()
            c.record(ev("a", 0, E.TRANSPORT_ENTERED))
            c.record(ev("a", 1, E.RESPONSE_HEADERS, 200))
            c.record(ev("a", 2, E.BODY_COMPLETE, 200, 30, "sha256:full-body"))
            c.record(ev("a", 3, E.DECODE_COMPLETE, 200, 30, "sha256:full-body"))
            before = c.snapshot()
            with self.assertRaises(ValueError):
                c.record(ev("a", 4, E.PARSE_FAILED, 200, count, digest))
            self.assertEqual(c.snapshot(), before)


    def test_non_2xx_cannot_enter_successful_body_decode_parse_chain(self):
        for status in (301, 400, 503):
            c = StageALifecycleCollector()
            c.record(ev("a", 0, E.TRANSPORT_ENTERED))
            c.record(ev("a", 1, E.RESPONSE_HEADERS, status))
            before = c.snapshot()
            with self.subTest(status=status), self.assertRaises(ValueError):
                c.record(ev("a", 2, E.BODY_COMPLETE, status, 5, "sha256:error-body"))
            self.assertEqual(c.snapshot(), before)
            self.assertEqual(c.incomplete_invocations(), ("a",))

    def test_non_2xx_response_headers_are_transport_evidence_not_success(self):
        for status in (400, 503):
            c = StageALifecycleCollector()
            c.record(ev("a", 0, E.TRANSPORT_ENTERED))
            c.record(ev("a", 1, E.RESPONSE_HEADERS, status))
            c.record(ev("a", 2, E.BODY_FAILED, status, 0))
            self.assertEqual(c.incomplete_invocations(), ())
            kinds = [x.event_type for x in c.snapshot()]
            self.assertNotIn(E.BODY_COMPLETE, kinds)
            self.assertNotIn(E.DECODE_COMPLETE, kinds)
            self.assertNotIn(E.PARSE_COMPLETE, kinds)



    def test_body_failure_requires_and_preserves_observed_partial_byte_count(self):
        c = StageALifecycleCollector()
        c.record(ev("a", 0, E.TRANSPORT_ENTERED))
        c.record(ev("a", 1, E.RESPONSE_HEADERS, 200))
        c.record(ev("a", 2, E.BODY_PROGRESS, 200, 14))
        before = c.snapshot()
        with self.assertRaises(ValueError):
            c.record(ev("a", 3, E.BODY_FAILED, 200))
        self.assertEqual(c.snapshot(), before)
        c.record(ev("a", 3, E.BODY_FAILED, 200, 17))
        self.assertEqual(c.incomplete_invocations(), ())


    def test_event_schema_rejects_body_claims_at_headers_and_ambiguous_digest_progress(self):
        invalid = (
            (E.RESPONSE_HEADERS, 200, 1, "sha256:premature"),
            (E.RESPONSE_HEADERS, 200, 1, None),
            (E.BODY_PROGRESS, 200, 3, "sha256:partial"),
            (E.BODY_FAILED, 200, 3, "sha256:partial"),
            (E.BODY_COMPLETE, 200, None, "sha256:missing-length"),
            (E.DECODE_COMPLETE, 200, None, "sha256:missing-length"),
        )
        for kind, status, count, digest in invalid:
            with self.subTest(kind=kind, count=count, digest=digest):
                with self.assertRaises(ValueError):
                    ev("a", 1, kind, status, count, digest)

    def test_event_schema_requires_digest_and_length_for_decode_parse_failures_too(self):
        for kind in (E.DECODE_FAILED, E.PARSE_FAILED):
            with self.subTest(kind=kind):
                with self.assertRaises(ValueError):
                    ev("a", 1, kind, 200, None, "sha256:missing-length")
                with self.assertRaises(ValueError):
                    ev("a", 1, kind, 200, 8, None)


    def test_terminal_body_decode_parse_failures_are_not_successful_invocations(self):
        for terminal_kind, setup in (
            (E.BODY_FAILED, ()),
            (E.DECODE_FAILED, (E.BODY_COMPLETE,)),
            (E.PARSE_FAILED, (E.BODY_COMPLETE, E.DECODE_COMPLETE)),
        ):
            c = StageALifecycleCollector()
            c.record(ev("a", 0, E.TRANSPORT_ENTERED))
            c.record(ev("a", 1, E.RESPONSE_HEADERS, 200))
            seq = 2
            for prior in setup:
                if prior is E.BODY_COMPLETE:
                    c.record(ev("a", seq, prior, 200, 5, "sha256:body"))
                elif prior is E.DECODE_COMPLETE:
                    c.record(ev("a", seq, prior, 200, 5, "sha256:body"))
                seq += 1
            count = 5 if setup else 0
            digest = "sha256:body" if setup else None
            c.record(ev("a", seq, terminal_kind, 200, count, digest))
            self.assertEqual(c.parse_completed_invocations(), ())
        c = StageALifecycleCollector()
        c.record(ev("a", 0, E.TRANSPORT_ENTERED))
        c.record(ev("a", 1, E.RESPONSE_HEADERS, 200))
        c.record(ev("a", 2, E.BODY_COMPLETE, 200, 5, "sha256:body"))
        c.record(ev("a", 3, E.DECODE_COMPLETE, 200, 5, "sha256:body"))
        c.record(ev("a", 4, E.PARSE_COMPLETE, 200, 5, "sha256:body"))
        self.assertEqual(c.parse_completed_invocations(), ("a",))


    def test_parse_completion_is_not_named_or_implied_as_provider_bank_acceptance(self):
        c = StageALifecycleCollector()
        c.record(ev("a", 0, E.TRANSPORT_ENTERED))
        c.record(ev("a", 1, E.RESPONSE_HEADERS, 200))
        c.record(ev("a", 2, E.BODY_COMPLETE, 200, 5, "sha256:body"))
        c.record(ev("a", 3, E.DECODE_COMPLETE, 200, 5, "sha256:body"))
        c.record(ev("a", 4, E.PARSE_COMPLETE, 200, 5, "sha256:body"))
        self.assertEqual(c.parse_completed_invocations(), ("a",))
        self.assertFalse(hasattr(c, "successful_invocations"))
        self.assertFalse(hasattr(c, "accepted_invocations"))


    def test_caller_constructed_complete_chain_is_consistency_only_not_origin_proof(self):
        # StageAEvent is publicly constructible: this chain demonstrates the
        # collector validates submitted records, not actual network origin.
        c = StageALifecycleCollector()
        c.record(ev("caller-made", 0, E.TRANSPORT_ENTERED))
        c.record(ev("caller-made", 1, E.RESPONSE_HEADERS, 200))
        c.record(ev("caller-made", 2, E.BODY_COMPLETE, 200, 5, "sha256:fixture"))
        c.record(ev("caller-made", 3, E.DECODE_COMPLETE, 200, 5, "sha256:fixture"))
        c.record(ev("caller-made", 4, E.PARSE_COMPLETE, 200, 5, "sha256:fixture"))
        self.assertEqual(c.parse_completed_invocations(), ("caller-made",))
        self.assertFalse(hasattr(c, "authenticate_transport_origin"))
        self.assertFalse(hasattr(c, "verified_provider_receipts"))


if __name__ == "__main__":
    unittest.main()
