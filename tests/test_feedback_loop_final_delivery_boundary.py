"""Executed ASGI final-delivery regression tests for feedback-loop question fit.

The tests exercise the outermost visitor response boundary and final JSON
serialization with provider, fallback, cache, and downstream-mutated candidates.
"""
import asyncio
import json
from unittest.mock import patch

import main

QUESTION = (
    "How can the Guide distinguish a reinforcing feedback loop from a balancing one "
    "in a short Archive example, and what evidence would support the distinction?"
)
SOURCE_URL = "https://geralddaquila.com/2026/04/07/how-systems-shape-behavior/"
DOORWAY = {
    "title": "How Systems Shape Behavior (And Why It Feels Personal)",
    "url": SOURCE_URL,
    "rationale": "This Archive article contains the reinforcing- and balancing-loop examples discussed in the answer.",
}
BAD_ANSWER = (
    "The Guide separates direct Archive claims, Guide synthesis, and orientation. "
    "These layers help keep interpretation clear."
)
GOOD_ANSWER = (
    "A reinforcing loop amplifies an initial increase: adoption increases visibility, "
    "visibility attracts users, and more users further increase adoption; the causal cycle feeds back. "
    "A balancing loop counteracts a deviation: pressure triggers corrective action that reduces the deviation "
    "and returns the system toward its target; as the deviation falls, corrective pressure eases. "
    "Evidence includes repeated observations over time and the direction and timing of changes. "
    "Correlation does not establish causal direction. The Archive source passage is direct Archive evidence "
    "for the conceptual example, but it does not establish empirical causation."
)


def _run_boundary(candidate, *, mutate_floor=False):
    sent = []
    body = json.dumps({"query": QUESTION}).encode()

    async def receive():
        return {"type": "http.request", "body": body, "more_body": False}

    async def send(message):
        sent.append(message)

    async def inner(scope, replay_receive, inner_send):
        payload = dict(candidate)
        await inner_send({
            "type": "http.response.start",
            "status": 200,
            "headers": [(b"content-type", b"application/json")],
        })
        await inner_send({
            "type": "http.response.body",
            "body": json.dumps(payload).encode(),
            "more_body": False,
        })

    def floor(query, payload, status, exact_standard=False):
        safe = dict(payload)
        if mutate_floor:
            safe["response"] = BAD_ANSWER
        return safe, status

    import gold_star_response_floor
    import general_guide_composition

    with (
        patch.object(main, "_use_request_boundary", side_effect=inner),
        patch.object(main, "_guide_finalize_visitor_payload", side_effect=lambda payload, query: payload),
        patch.object(main, "_gold_star_attach_route_context", side_effect=lambda payload, query, source: payload),
        patch.object(main, "_guide_enforce_terminal_doorway_policy", side_effect=lambda payload, query: payload),
        patch.object(main, "_guide_sync_power_responsibility_final_metadata", side_effect=lambda payload: payload),
        patch.object(main, "_guide_reconcile_verified_doorway_recovery", side_effect=lambda payload: payload),
        patch.object(gold_star_response_floor, "apply_response_floor_boundary", side_effect=floor),
        patch.object(general_guide_composition, "apply_terminal_response_contract", side_effect=lambda query, payload: payload),
        patch.object(main, "apply_reversible_experiment_boundary", side_effect=lambda query, payload: payload),
    ):
        asyncio.run(main._guide_outer_visitor_response_boundary(
            {"type": "http", "method": "POST", "path": "/api/query", "headers": []},
            receive,
            send,
        ))

    start = next(item for item in sent if item["type"] == "http.response.start")
    response_body = b"".join(
        item.get("body", b"") for item in sent if item["type"] == "http.response.body"
    )
    return start["status"], json.loads(response_body)


def _candidate(response, provenance):
    return {
        "ok": True,
        "query": QUESTION,
        "intent": "TOPICAL_INQUIRY",
        "response": response,
        "recommendation": DOORWAY,
        "canonical_doorway": DOORWAY,
        "doorway_title": DOORWAY["title"],
        "doorway_url": DOORWAY["url"],
        "response_provenance": provenance,
    }


def test_final_delivery_repairs_provider_success_when_semantics_are_wrong():
    status, payload = _run_boundary(_candidate(
        BAD_ANSWER,
        {"class": "llm", "provider": "groq", "model": "test-model", "llm_invoked": True},
    ))
    assert status == 200
    assert "reinforcing loop" in payload["response"].lower()
    assert "balancing loop" in payload["response"].lower()
    assert "repeated observations over time" in payload["response"].lower()
    assert payload["recommendation"]["url"] == SOURCE_URL
    assert payload["response_provenance"]["provider"] == "verified_archive_feedback_loop_recovery"


def test_final_delivery_repairs_provider_exhaustion_answer():
    status, payload = _run_boundary(_candidate(
        BAD_ANSWER,
        {"class": "deterministic_recovery", "provider": "bounded_provider_exhaustion_recovery", "llm_invoked": False},
    ))
    assert status == 200
    assert "success → more opportunity → more success" in payload["response"]
    assert payload["recommendation"]["url"] == SOURCE_URL


def test_final_delivery_repairs_cached_answer_after_cache_reuse():
    status, payload = _run_boundary(_candidate(
        BAD_ANSWER,
        {"class": "cached_provider_composition", "provider": "cache", "llm_invoked": False},
    ))
    assert status == 200
    assert "rising cost → reduced demand → stabilization" in payload["response"]
    assert payload["recommendation"]["url"] == SOURCE_URL


def test_final_delivery_catches_response_floor_mutation_after_prior_valid_answer():
    status, payload = _run_boundary(_candidate(
        GOOD_ANSWER,
        {"class": "llm", "provider": "groq", "model": "test-model", "llm_invoked": True},
    ), mutate_floor=True)
    assert status == 200
    assert "direct Archive evidence" in payload["response"]
    assert "correlation does not establish causal direction" in payload["response"].lower()
    assert payload["recommendation"]["url"] == SOURCE_URL


def test_failed_bounded_recovery_returns_honest_failure_instead_of_neighboring_answer():
    import general_guide_composition

    with patch.object(
        general_guide_composition,
        "feedback_loop_distinction_recovery",
        return_value={"response": BAD_ANSWER},
    ):
        status, payload = _run_boundary(_candidate(
            BAD_ANSWER,
            {"class": "deterministic_recovery", "provider": "fallback", "llm_invoked": False},
        ))
    assert status == 503
    assert payload["ok"] is False
    assert payload["error_type"] == "feedback_loop_semantic_integrity_failure"
    assert payload["recommendation"] is None
    assert "couldn’t produce a reliable answer" in payload["response"].lower()
