"""Regression tests for the bounded off-loop terminal receipt worker."""
from __future__ import annotations

import asyncio
import threading

import main


def test_cancelled_visitor_does_not_release_slot_while_receipt_worker_runs(monkeypatch):
    started = threading.Event()
    release_worker = threading.Event()
    worker_finished = threading.Event()

    def blocked_receipt(**kwargs):
        started.set()
        release_worker.wait(timeout=3)
        worker_finished.set()
        return {"state": "persisted", "durability": "postgres"}

    monkeypatch.setattr(
        "guide_terminal_receipt_store.persist_terminal_receipt", blocked_receipt
    )

    async def exercise():
        first = asyncio.create_task(
            main._persist_guide_terminal_receipt_off_loop(request_id="a" * 32)
        )
        assert await asyncio.to_thread(started.wait, 1), "worker did not start"
        first.cancel()
        try:
            await first
        except asyncio.CancelledError:
            pass

        # The worker thread remains active after visitor cancellation. Its
        # capacity slot must remain occupied until its actual completion.
        second = await main._persist_guide_terminal_receipt_off_loop(
            request_id="b" * 32
        )
        assert second == {"state": "skipped_capacity", "durability": "none"}
        release_worker.set()
        assert await asyncio.to_thread(worker_finished.wait, 1)

    try:
        asyncio.run(exercise())
    finally:
        release_worker.set()


def test_receipt_worker_runs_outside_event_loop(monkeypatch):
    worker_thread = []

    def receipt(**kwargs):
        worker_thread.append(threading.current_thread().name)
        return {"state": "persisted", "durability": "postgres"}

    monkeypatch.setattr(
        "guide_terminal_receipt_store.persist_terminal_receipt", receipt
    )

    async def exercise():
        loop_thread = threading.current_thread().name
        result = await main._persist_guide_terminal_receipt_off_loop(
            request_id="c" * 32
        )
        assert result == {"state": "persisted", "durability": "postgres"}
        assert worker_thread
        assert worker_thread[0] != loop_thread
        assert worker_thread[0].startswith("guide-terminal-receipt")

    asyncio.run(exercise())
