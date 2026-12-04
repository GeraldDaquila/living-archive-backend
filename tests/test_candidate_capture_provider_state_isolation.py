"""Focused tests for candidate capture Provider Bank isolation."""
import asyncio
import copy
from types import SimpleNamespace

import pytest

from scripts.capture_stewardship_paternalism_candidate_pairs import (
    _make_isolated_request_arm,
)


def fake_bank():
    calls = []
    bank = SimpleNamespace(
        _STATE={"models": {"lane": {"failures": 2}}, "quality": {}, "provider_cursor": 4},
        _sync_shared_state=lambda *a, **k: calls.append(("sync-original", a, k)),
        _persist_shared_state=lambda *a, **k: calls.append(("persist-original", a, k)),
    )
    return bank, calls


def test_each_arm_starts_from_same_state_and_suppresses_shared_hooks():
    bank, calls = fake_bank()
    baseline = copy.deepcopy(bank._STATE)
    original_sync = bank._sync_shared_state
    original_persist = bank._persist_shared_state
    observed = []

    async def request_arm(*args):
        observed.append(copy.deepcopy(bank._STATE))
        assert bank._sync_shared_state() is None
        assert bank._persist_shared_state() is True
        bank._STATE["provider_cursor"] += 99
        return {"arm": args[-2]}

    wrapped = _make_isolated_request_arm(request_arm, bank)
    timeout_seconds = 10
    assert asyncio.run(wrapped(None, None, "p", "m", "q", "control", timeout_seconds)) == {"arm": "control"}
    assert asyncio.run(wrapped(None, None, "p", "m", "q", "treatment", timeout_seconds)) == {"arm": "treatment"}

    assert observed == [baseline, baseline]
    assert bank._STATE == baseline
    assert bank._sync_shared_state is original_sync
    assert bank._persist_shared_state is original_persist
    assert calls == []


def test_original_hooks_and_baseline_restore_after_arm_exception():
    bank, calls = fake_bank()
    original_sync = bank._sync_shared_state
    original_persist = bank._persist_shared_state

    async def failing_request(*args):
        bank._STATE["models"]["lane"]["failures"] = 999
        assert bank._sync_shared_state() is None
        assert bank._persist_shared_state() is True
        raise RuntimeError("simulated capture failure")

    wrapped = _make_isolated_request_arm(failing_request, bank)
    timeout_seconds = 10
    with pytest.raises(RuntimeError, match="simulated capture failure"):
        asyncio.run(wrapped(None, None, "p", "m", "q", "control", timeout_seconds))

    assert bank._STATE == {"models": {"lane": {"failures": 2}}, "quality": {}, "provider_cursor": 4}
    assert bank._sync_shared_state is original_sync
    assert bank._persist_shared_state is original_persist
    assert calls == []
