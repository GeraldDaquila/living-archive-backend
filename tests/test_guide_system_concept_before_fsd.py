from general_guide_composition import _requires_systems_vs_separate_problems_explanation, _systems_vs_separate_problems_recovery

QUESTION = "What makes a situation a system rather than a collection of separate problems?"


def test_recognizes_conceptual_system_question():
    assert _requires_systems_vs_separate_problems_explanation(QUESTION)
    assert not _requires_systems_vs_separate_problems_explanation("Please diagnose why our team is stuck.")


def test_recovery_answers_concept_with_three_paragraphs():
    answer = _systems_vs_separate_problems_recovery()
    assert len([p for p in answer.split("\n\n") if p.strip()]) == 3
    for term in ("parts", "feedback", "whole", "separate problems", "FSD"):
        assert term.casefold() in answer.casefold()


def test_event_pattern_structure_is_answered_before_fsd_application():
    from event_pattern_structure_contract import (
        apply_event_pattern_structure_boundary,
        event_pattern_structure_recovery,
        has_event_pattern_structure_explanation,
    )
    query = "What is the difference between an event, a pattern, and a system structure?"
    payload = {
        "response": "Your question asks what the difference is. Continue exploring.",
        "recommendation": {
            "title": "Fractal Systems Diagnostic",
            "url": "https://geralddaquila.com/fractal-systems-diagnostic-2/",
        },
    }
    result = apply_event_pattern_structure_boundary(query, payload)
    assert has_event_pattern_structure_explanation(result["response"])
    assert result["response"] == event_pattern_structure_recovery()
    assert result["recommendation"]["title"] == payload["recommendation"]["title"]
    assert result["recommendation"]["url"] == payload["recommendation"]["url"]
    assert result["event_pattern_structure_contract"]["answer_first_enforced"] is True


def test_registered_event_pattern_recovery_passes_response_floor_despite_broad_comparison_review():
    from event_pattern_structure_contract import event_pattern_structure_recovery
    from gold_star_response_floor import evaluate_response_floor

    query = "What is the difference between an event, a pattern, and a system structure?"
    payload = {
        "ok": True,
        "query": query,
        "response": event_pattern_structure_recovery(),
        "response_provenance": {
            "class": "deterministic_recovery",
            "provider": "event_pattern_structure_contract",
            "model": "bounded-event-pattern-structure-recovery-v1",
        },
    }
    result = evaluate_response_floor(query, payload, exact_standard=False)
    assert result["status"] == "pass"
    assert result["semantic_enforcement"]["status"] == "pass"
    assert result["semantic_enforcement"]["reason"] == "supported_semantic_contract_satisfied"


def test_event_pattern_structure_does_not_overwrite_a_complete_answer():
    from event_pattern_structure_contract import (
        apply_event_pattern_structure_boundary,
        event_pattern_structure_recovery,
    )
    query = "What is the difference between an event, a pattern, and a system structure?"
    answer = event_pattern_structure_recovery()
    result = apply_event_pattern_structure_boundary(query, {"response": answer})
    assert result["response"] == answer
    assert "event_pattern_structure_contract" not in result


def test_live_visitor_finalizer_enforces_answer_before_fsd_and_keeps_the_doorway_separate():
    from main import _guide_finalize_visitor_payload, _resolve_exact_guide_gold_standard
    from event_pattern_structure_contract import has_event_pattern_structure_explanation

    query = "What is the difference between an event, a pattern, and a system structure?"
    assert _resolve_exact_guide_gold_standard(query) is None
    result = _guide_finalize_visitor_payload(
        {
            "response": "Your question asks about three concepts. Continue to the diagnostic.",
            "provider": "test-provider",
            "model": "test-model",
        },
        query,
    )
    assert has_event_pattern_structure_explanation(result["response"])
    assert result["recommendation"]["title"] == "Fractal Systems Diagnostic"
    assert result["recommendation"]["url"] == "https://geralddaquila.com/fractal-systems-diagnostic-2/"
    assert result["answer_basis"]["kind"] == "general_knowledge"
    assert result["response_provenance"]["class"] == "deterministic_recovery"
    assert result["event_pattern_structure_contract"]["answer_first_enforced"] is True


def test_shared_json_sender_enforces_event_pattern_structure_after_route_bypasses():
    import asyncio
    import json
    from main import _use_send_json
    from event_pattern_structure_contract import (
        event_pattern_structure_recovery,
        has_event_pattern_structure_explanation,
    )

    query = "What is the difference between an event, a pattern, and a system structure?"
    sent = []

    async def capture(message):
        sent.append(message)

    payload = {
        "query": query,
        "response": "Your question asks about three concepts. Continue exploring.",
        "provider": "test-provider",
        "model": "test-model",
        "route_source": "test_alternate_route",
    }
    asyncio.run(_use_send_json(capture, payload))

    body = next(message["body"] for message in sent if message.get("type") == "http.response.body")
    result = json.loads(body.decode("utf-8"))
    assert has_event_pattern_structure_explanation(result["response"])
    assert result["response"] == event_pattern_structure_recovery()
    assert result["recommendation"]["title"] == "Fractal Systems Diagnostic"
    assert result["recommendation"]["url"] == "https://geralddaquila.com/fractal-systems-diagnostic-2/"
    assert result["response_provenance"]["class"] == "deterministic_recovery"
    assert result["gold_star_v2_quality_floor"]["status"] == "pass"


def test_shared_json_sender_preserves_safety_priority():
    import asyncio
    import json
    from main import _use_send_json

    sent = []

    async def capture(message):
        sent.append(message)

    asyncio.run(_use_send_json(capture, {
        "query": "What is the difference between an event, a pattern, and a system structure?",
        "intent": "SAFETY_INTERRUPT",
        "response": "Safety response takes priority.",
    }))
    body = next(message["body"] for message in sent if message.get("type") == "http.response.body")
    safety = json.loads(body.decode("utf-8"))
    assert safety["response"] == "Safety response takes priority."
    assert "event_pattern_structure_contract" not in safety



def test_abstract_signs_and_pattern_questions_stay_guide_owned_before_fsd():
    from main import _is_fsd_request

    questions = (
        "What are common signs of a system organized around the wrong purpose?",
        "What are typical indicators that an institution is misaligned with its purpose?",
        "What might be recognizable symptoms of an organization serving the wrong ends?",
        "What are common patterns in systems where the stated purpose and actual means diverge?",
    )
    for question in questions:
        assert not _is_fsd_request(question), question


def test_concrete_symptom_led_and_explicit_fsd_requests_still_route_to_fsd():
    from main import _is_fsd_request

    assert _is_fsd_request(
        "Our organization repeatedly misses its stated service goal, staff report conflicting priorities, and outcomes keep worsening. Help diagnose what is happening."
    )
    assert _is_fsd_request("Please take me through the Fractal Systems Diagnostic.")
