"""Regression tests for deadline-bounded canonical retrieval."""
from guide_request_budget import (
    RETRIEVAL_RESERVE_SECONDS,
    bounded_retrieval_timeout,
)


def test_retrieval_timeout_preserves_composition_and_repair_reserve():
    deadline = 124.0
    assert RETRIEVAL_RESERVE_SECONDS == 12.0
    assert bounded_retrieval_timeout(5.0, deadline, now=100.0) == 5.0
    assert bounded_retrieval_timeout(5.0, deadline, now=108.0) == 4.0


def test_retrieval_is_skipped_when_only_reserved_window_remains():
    deadline = 124.0
    assert bounded_retrieval_timeout(2.0, deadline, now=112.0) == 0.0
    assert bounded_retrieval_timeout(2.0, deadline, now=123.1) == 0.0


def test_retrieval_without_request_deadline_preserves_legacy_timeout():
    assert bounded_retrieval_timeout(2.0, None, now=100.0) == 2.0


def test_unbounded_retrieval_uses_only_time_outside_reserved_window():
    deadline = 124.0
    assert bounded_retrieval_timeout(None, deadline, now=100.0) == 12.0
