"""Regression tests for the Guide-local provider latency budget."""

import provider_bank


def test_guide_provider_call_timeout_is_bounded():
    assert provider_bank._provider_call_timeout(
        "general_guide_composition",
        {"provider": "groq", "model": "openai/gpt-oss-120b"},
    ) == provider_bank.GENERAL_GUIDE_MIN_CALL_TIMEOUT_SECONDS


def test_guide_fast_failure_budget_is_narrow_and_bounded():
    # The 24-second request deadline caps provider arbitration at 12 seconds,
    # preserving time for deterministic recovery, integrity repair, and final delivery.
    assert provider_bank.GENERAL_GUIDE_FAST_FAILURE_WINDOW_SECONDS == 12.0
    assert provider_bank.GENERAL_GUIDE_FAST_FALLBACK_MAX_CANDIDATES == 6


def test_guide_timeout_does_not_change_hrn_provider_timeout():
    assert provider_bank._provider_call_timeout(
        "hrn_relational",
        {"provider": "groq", "model": "openai/gpt-oss-120b"},
    ) == provider_bank.HRN_PROVIDER_CALL_TIMEOUT_SECONDS


def test_generic_operations_keep_existing_timeout_policy():
    assert provider_bank._provider_call_timeout(
        "generic",
        {"provider": "groq", "model": "openai/gpt-oss-120b"},
    ) is None
