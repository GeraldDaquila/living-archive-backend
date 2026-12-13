"""Regression for traces built before any composer attempt exists."""
import gold_star_adjudication_trace as trace


def test_trace_omits_attempt_ordinal_for_deterministic_no_composer_recovery():
    tokens = trace.begin_request_context("0123456789abcdef0123456789abcdef")
    try:
        no_attempt = trace.build_adjudication_trace({})
        assert "attempt_ordinal" not in no_attempt
        assert trace.validate_trace(no_attempt)["valid"] is True

        trace.begin_composition_attempt()
        with_attempt = trace.build_adjudication_trace({})
        assert with_attempt["attempt_ordinal"] == 1
        assert trace.validate_trace(with_attempt)["valid"] is True
    finally:
        trace.end_request_context(tokens)
