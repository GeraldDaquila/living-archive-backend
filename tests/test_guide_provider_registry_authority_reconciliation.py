"""Structural regressions for primary/secondary provider and registry authority."""
import asyncio
import json
from pathlib import Path

import main
import provider_registry_authority_contract as contract
from gold_star_route_capabilities import route_capability

QUESTION = contract.QUESTION


def test_exact_question_and_held_out_paraphrases_are_recognized():
    assert contract.is_provider_registry_authority_question(QUESTION)
    assert contract.is_provider_registry_authority_question(
        "How should the active and standby USE nodes handle a stale provider status "
        "and a different approved Gold Star registry hash without promoting a replica?"
    )
    assert contract.is_provider_registry_authority_question(
        "What is the safe reconciliation process when primary and replica disagree "
        "about provider availability and the canonical Gold Star version?"
    )


def test_adjacent_questions_are_not_captured():
    negatives = (
        "How many Gold Stars are approved?",
        "What is the current provider health right now?",
        "How should a database replica be configured?",
        "Explain canonical authority in constitutional governance.",
        "How do I add a new Gold Star?",
    )
    assert all(not contract.is_provider_registry_authority_question(q) for q in negatives)


def test_response_covers_authority_integrity_freshness_and_fail_safe():
    response = contract.provider_registry_authority_response()
    assert contract.has_provider_registry_authority_response(response)
    for required in (
        "operational position",
        "canonical GitHub",
        "cryptographic digest",
        "REPLICATION_LAG",
        "CANONICAL_MISMATCH",
        "STALE_HEALTH",
        "UNVERIFIABLE",
        "compare-and-swap",
        "anti-rollback",
        "last verified canonical state",
        "provider availability must never change a Gold Star's approval status",
    ):
        assert required.casefold() in response.casefold()


def test_basic_inquiry_routes_before_retrieval_and_provider(monkeypatch):
    def forbidden(*args, **kwargs):
        raise AssertionError("This method contract must not invoke retrieval or a provider.")
    monkeypatch.setattr(main.use_core, "fetch_canonical_context", forbidden)
    monkeypatch.setattr(main, "route_with_model_bank", forbidden)
    payload = main._basic_inquiry_response(QUESTION)
    assert contract.has_provider_registry_authority_response(payload["response"])
    assert payload["processing"] == "provider_registry_authority_deterministic"
    assert payload["route_source"] == "provider_registry_authority_early_boundary"
    assert payload["response_provenance"]["llm_invoked"] is False
    assert payload["recommendation"] is None
    assert payload["canonical_doorway"] is None


def test_terminal_doorway_contract_clears_every_stale_alias():
    stale = {
        "response": "incomplete",
        "recommendation": {"title": "Unrelated"},
        "recommendations": [{"title": "Unrelated"}],
        "canonical_doorway": {"title": "Unrelated"},
        "doorway": {"title": "Unrelated"},
        "doorway_title": "Unrelated",
        "doorway_url": "https://example.invalid/",
        "continue_exploring": {"title": "Unrelated"},
        "related_resource": {"title": "Unrelated"},
    }
    result = main._guide_enforce_terminal_doorway_policy(stale, QUESTION)
    assert contract.has_provider_registry_authority_response(result["response"])
    for key in (
        "recommendation", "recommendations", "canonical_doorway", "doorway",
        "doorway_title", "doorway_url", "continue_exploring", "related_resource",
    ):
        assert result.get(key) in (None, "")
    assert result["doorway_decision"] == "omit"
    assert result["doorway_selection_status"] == "AUTHORIZED_OMISSION"


async def _post_outer_boundary(query):
    body = json.dumps({"query": query, "history": []}).encode()
    sent = []
    consumed = False

    async def receive():
        nonlocal consumed
        if not consumed:
            consumed = True
            return {"type": "http.request", "body": body, "more_body": False}
        return {"type": "http.disconnect"}

    async def send(message):
        sent.append(message)

    scope = {
        "type": "http", "asgi": {"version": "3.0", "spec_version": "2.3"},
        "http_version": "1.1", "method": "POST", "scheme": "https",
        "path": "/api/query", "raw_path": b"/api/query", "query_string": b"",
        "root_path": "", "headers": [(b"content-type", b"application/json")],
        "client": ("127.0.0.1", 43123), "server": ("testserver", 443),
    }
    await main._guide_outer_visitor_response_boundary(scope, receive, send)
    start = next(m for m in sent if m["type"] == "http.response.start")
    raw = b"".join(
        m.get("body", b"") for m in sent if m["type"] == "http.response.body"
    )
    return start["status"], json.loads(raw.decode())


def test_exact_question_passes_outer_asgi_boundary_without_provider_or_retrieval(monkeypatch):
    def forbidden(*args, **kwargs):
        raise AssertionError("The outer visitor path must not invoke retrieval or provider.")
    monkeypatch.setenv("USE_REASONING_PROVIDER_MODE", "deterministic_only")
    monkeypatch.setattr(main.use_core, "fetch_canonical_context", forbidden)
    monkeypatch.setattr(main, "route_with_model_bank", forbidden)
    status, payload = asyncio.run(_post_outer_boundary(QUESTION))
    assert status == 200 and payload["ok"] is True
    assert contract.has_provider_registry_authority_response(payload["response"])
    assert payload["route_source"] == "provider_registry_authority_early_boundary"
    assert payload["response_provenance"]["llm_invoked"] is False
    assert payload.get("recommendation") is None
    assert payload.get("canonical_doorway") is None
    assert payload.get("doorway_decision") == "omit"


def test_route_capability_is_bounded_and_declared():
    capability = route_capability("provider_registry_authority_early_boundary")
    assert capability["declaration_status"] == "declared"
    assert capability["route_class"] == "answer_first_deterministic_method"
    assert "live_node_audit" in capability["unsupported_task_families"]
    assert capability["semantic_competence_certified"] is False


def test_original_screenshot_is_preserved_as_immutable_nearmiss():
    fixture_path = (
        Path(__file__).parent / "fixtures" /
        "general-guide-provider-registry-authority-reconciliation-nearmiss-2026-12-02.json"
    )
    fixture = json.loads(fixture_path.read_text(encoding="utf-8"))
    assert fixture["status"] == "IMMUTABLE_NEAR_MISS"
    assert fixture["screenshot_sha256"] == "10dd8432df5f18b83f06d75c6c89c460f0b8f13334fc04cff373fb7f06d23cf1"
    assert fixture["doorway"]["title"] == "Transparent Decision Systems"
    assert "primary server's state takes precedence" in fixture["response"]
