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


if __name__ == "__main__":
    unittest.main()
