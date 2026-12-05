"""Characterize selected-winner gate scope with malformed nonwinner history.

This is a test-only audit probe. It documents that the current selector validates
its selected attempt, not the completeness/integrity of the full retry ledger.
"""
import unittest

from transport_origin_attestation import (
    TransportDisposition, TransportInvocation, TransportPhaseCollector,
)
from transport_attempt_selection import SelectedAttempt, validate_selected_attempt


def successful_history():
    collector = TransportPhaseCollector()
    call = TransportInvocation("gemini", "model-x")
    collector.record(call.enter())
    for phase in (
        TransportDisposition.RESPONSE_RECEIVED,
        TransportDisposition.BODY_COMPLETE,
        TransportDisposition.DECODE_COMPLETE,
    ):
        collector.record(call.observe(phase, response_received=True, http_status=200))
    collector.record(call.finish(
        TransportDisposition.PARSE_COMPLETE,
        response_received=True, http_status=200,
    ))
    return call, collector.snapshot()


class RetryHistoryIntegrityCharacterization(unittest.TestCase):
    def test_valid_winner_passes_despite_incomplete_orphan_nonwinner(self):
        winner, winner_events = successful_history()
        orphan = TransportInvocation("groq", "other-model")
        malformed_nonwinner = (
            orphan.enter(),
            orphan.observe(
                TransportDisposition.BODY_COMPLETE,
                response_received=True, http_status=200,
            ),
        )
        # Expected current behavior: the selector filters by selected ID and
        # ignores the orphan/nonwinner's invalid phase progression.
        self.assertTrue(validate_selected_attempt(
            winner_events + malformed_nonwinner,
            SelectedAttempt(
                winner.invocation_id, winner.provider, winner.model,
                "route_policy_selected",
            ),
        ))

    def test_valid_winner_passes_with_incomplete_prior_retry(self):
        winner, winner_events = successful_history()
        prior = TransportInvocation("groq", "other-model")
        incomplete_prior = (
            prior.enter(),
            prior.observe(
                TransportDisposition.RESPONSE_RECEIVED,
                response_received=True, http_status=200,
            ),
        )
        # No body/decode/terminal phase exists for this prior invocation.
        # This characterizes winner-only validation, not whole-history closure.
        self.assertTrue(validate_selected_attempt(
            incomplete_prior + winner_events,
            SelectedAttempt(
                winner.invocation_id, winner.provider, winner.model,
                "route_policy_selected",
            ),
        ))


    def test_winner_gate_accepts_fabricated_records_without_collector_token(self):
        # TransportAttestation is a public dataclass. Raw records can be
        # constructed with a chosen invocation ID and no private token, then
        # passed directly to the winner gate without using the strict collector.
        from transport_origin_attestation import TransportAttestation

        invocation_id = "caller-invented-invocation"
        provider = "gemini"
        model = "model-x"
        events = tuple(
            TransportAttestation(
                invocation_id, provider, model, disposition,
                response_received=received, http_status=status,
                _provenance_token=None,
            )
            for disposition, received, status in (
                (TransportDisposition.ENTERED, False, None),
                (TransportDisposition.RESPONSE_RECEIVED, True, 200),
                (TransportDisposition.BODY_COMPLETE, True, 200),
                (TransportDisposition.DECODE_COMPLETE, True, 200),
                (TransportDisposition.PARSE_COMPLETE, True, 200),
            )
        )
        # This is a test seam limitation: selected-phase sequence is accepted,
        # but no TransportPhaseCollector token provenance was verified.
        self.assertTrue(validate_selected_attempt(
            events, SelectedAttempt(
                invocation_id, provider, model, "route_policy_selected",
            ),
        ))



if __name__ == "__main__":
    unittest.main()
