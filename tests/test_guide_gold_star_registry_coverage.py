"""Visitor-boundary contract for Gold Star registry coverage questions."""

import asyncio
import json

import deterministic_answer_recovery as recovery
import main


QUESTION = (
    "How should USE determine whether its Gold Star registry adequately covers "
    "the reasoning challenges represented across the Living Archive's 2,000-plus "
    "canonical assets?"
)


def test_exact_registry_coverage_question_and_paraphrases_are_recognized():
    assert recovery.is_guide_gold_star_registry_coverage_question(QUESTION)
    assert recovery.is_guide_gold_star_registry_coverage_question(
        "How can we audit whether approved Gold Stars represent the reasoning work "
        "required across the canonical asset collection?"
    )
    assert recovery.is_guide_gold_star_registry_coverage_question(
        "What is the right method for finding gaps between Gold Star exemplars and "
        "the reasoning challenges in our canonical assets?"
    )


def test_registry_coverage_method_is_substantive_and_does_not_claim_audit_completion():
    answer = recovery._guide_gold_star_registry_coverage_recovery()
    assert recovery.has_guide_gold_star_registry_coverage_explanation(answer)
    for required in (
        "canonical asset inventory",
        "reasoning-challenge taxonomy",
        "asset-to-challenge-to-exemplar matrix",
        "coverage denominator",
        "held-out assets",
        "coverage gap",
        "not a claim that",
        "unassessed, incomplete, or not yet verified",
    ):
        assert required in answer


def test_unrelated_archive_discovery_and_gap_policy_questions_are_not_captured():
    negatives = (
        "Where can I find resources about governance?",
        "Does the Archive address institutional responsibility directly?",
        "When should the Guide say the Archive does not yet address a question directly?",
        "How many Gold Stars are currently approved?",
        "What is a reasoning challenge?",
    )
    assert all(
        not recovery.is_guide_gold_star_registry_coverage_question(q)
        for q in negatives
    )


def test_basic_inquiry_routes_exact_question_before_retrieval_and_provider(monkeypatch):
    def forbidden(*args, **kwargs):
        raise AssertionError("The bounded method route must not invoke retrieval or a provider.")

    monkeypatch.setattr(main.use_core, "fetch_canonical_context", forbidden)
    monkeypatch.setattr(main, "route_with_model_bank", forbidden)

    payload = main._basic_inquiry_response(QUESTION)

    assert recovery.has_guide_gold_star_registry_coverage_explanation(payload["response"])
    assert payload["processing"] == "guide_gold_star_registry_coverage_deterministic"
    assert payload["route_source"] == "guide_gold_star_registry_coverage_early_boundary"
    assert payload["response_provenance"]["llm_invoked"] is False
    assert payload["recommendation"] is None
    assert payload["canonical_doorway"] is None
    assert payload["doorway_decision"] == "omit"


def test_terminal_visitor_boundary_repairs_bad_answer_and_clears_every_doorway_alias():
    stale = {
        "response": "Start by defining the outcome and compare realistic options.",
        "recommendation": {"title": "Wrong Navigator", "url": "https://geralddaquila.com/wrong/"},
        "canonical_doorway": {"title": "Wrong Navigator", "url": "https://geralddaquila.com/wrong/"},
        "authoritative_doorway": {"title": "Wrong Navigator", "url": "https://geralddaquila.com/wrong/"},
        "doorway": {"title": "Wrong Navigator", "url": "https://geralddaquila.com/wrong/"},
        "doorway_title": "Wrong Navigator",
        "doorway_url": "https://geralddaquila.com/wrong/",
        "doorway_rationale": "Stale recommendation",
        "recommendation_title": "Wrong Navigator",
        "recommendation_url": "https://geralddaquila.com/wrong/",
        "continue_exploring": {"title": "Wrong Navigator"},
        "related_resource": {"title": "Wrong Navigator"},
    }

    result = main._guide_enforce_terminal_doorway_policy(stale, QUESTION)

    assert recovery.has_guide_gold_star_registry_coverage_explanation(result["response"])
    for key in (
        "recommendation", "canonical_doorway", "authoritative_doorway", "doorway",
        "doorway_rationale", "recommendation_title", "recommendation_url",
        "continue_exploring", "related_resource",
    ):
        assert result[key] is None
    assert result["doorway_title"] == ""
    assert result["doorway_url"] == ""
    assert result["doorway_decision"] == "omit"
    assert result["doorway_selection_status"] == "AUTHORIZED_OMISSION"
    assert result["navigation_suppressed_by_task_contract"] is True



async def _post_exact_question_through_outer_visitor_boundary(query):
    body = json.dumps({"query": query, "history": []}).encode("utf-8")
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
        "type": "http",
        "asgi": {"version": "3.0", "spec_version": "2.3"},
        "http_version": "1.1",
        "method": "POST",
        "scheme": "https",
        "path": "/api/query",
        "raw_path": b"/api/query",
        "query_string": b"",
        "root_path": "",
        "headers": [(b"content-type", b"application/json")],
        "client": ("127.0.0.1", 43123),
        "server": ("testserver", 443),
    }
    await main._guide_outer_visitor_response_boundary(scope, receive, send)
    start = next(message for message in sent if message["type"] == "http.response.start")
    response_body = b"".join(
        message.get("body", b"")
        for message in sent
        if message["type"] == "http.response.body"
    )
    return start["status"], json.loads(response_body.decode("utf-8"))


def test_exact_screenshot_question_survives_outer_asgi_boundary_in_deterministic_only_mode(monkeypatch):
    def forbidden(*args, **kwargs):
        raise AssertionError("The exact method question must not invoke retrieval or a provider.")

    monkeypatch.setenv("USE_REASONING_PROVIDER_MODE", "deterministic_only")
    monkeypatch.setattr(main.use_core, "fetch_canonical_context", forbidden)
    monkeypatch.setattr(main, "route_with_model_bank", forbidden)

    status, payload = asyncio.run(_post_exact_question_through_outer_visitor_boundary(QUESTION))

    assert status == 200
    assert payload["ok"] is True
    assert recovery.has_guide_gold_star_registry_coverage_explanation(payload["response"])
    assert "start by defining the outcome" not in payload["response"].casefold()
    assert payload["route_source"] == "guide_gold_star_registry_coverage_early_boundary"
    assert payload["response_provenance"]["llm_invoked"] is False
    assert payload.get("recommendation") is None
    assert payload.get("canonical_doorway") is None
    assert payload.get("doorway_decision") == "omit"
