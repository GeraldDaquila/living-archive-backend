"""Regression coverage for the four-dimension integration inquiry recovery."""
from four_dimension_integration_contract import (
    requires_four_dimension_integration_contract,
    evaluate_four_dimension_integration_response,
    four_dimension_integration_recovery_response,
)
from gold_star_response_floor import evaluate_response_floor, apply_response_floor_boundary

QUESTION = "What does integration mean across cognitive, emotional, ethical, and spiritual dimensions?"
SCREENSHOT_NEAR_MISS = (
    "I can't define Integration mean across cognitive, emotional, ethical, and spiritual dimensions "
    "reliably from the information available in this response alone. I don't want to invent a "
    "definition or imply that a guess is established knowledge. The meaning can depend on the field "
    "or institution using it. A reliable dictionary or subject reference can establish ordinary "
    "meaning, while published governing text is the authority for an institutional definition. "
    "Continue exploring: Pieces of the Self: Soul Fragmentation Across Psyche, Society, and Spirit."
)


def test_contract_recognizes_exact_four_dimension_inquiry_only():
    assert requires_four_dimension_integration_contract(QUESTION)
    assert not requires_four_dimension_integration_contract(
        "What does integration mean in software systems?"
    )
    assert not requires_four_dimension_integration_contract(
        "How do fear, identity, belonging, and status influence judgment?"
    )


def test_screenshot_disclaimer_and_resource_handoff_fail_task_fit():
    report = evaluate_four_dimension_integration_response(SCREENSHOT_NEAR_MISS)
    assert report["status"] == "fail"
    assert "integration_defined_directly" in report["failed_checks"]
    assert "cross_dimension_relationship_explained" in report["failed_checks"]
    assert "concrete_practice_or_example" in report["failed_checks"]


def test_substantive_recovery_covers_four_dimensions_and_relationship():
    answer = four_dimension_integration_recovery_response()
    report = evaluate_four_dimension_integration_response(answer)
    assert report["status"] == "review_required"
    assert report["failed_checks"] == []
    assert report["semantic_certification"] is False
    floor = evaluate_response_floor(QUESTION, {"ok": True, "query": QUESTION, "response": answer})
    assert floor["status"] == "pass"
    assert floor["semantic_certification"] is False


def test_compose_recovery_routes_integration_before_generic_disclaimer():
    from deterministic_answer_recovery import compose_recovery
    assert compose_recovery(QUESTION) == four_dimension_integration_recovery_response()


def test_final_boundary_recovers_generic_near_miss_and_provider_503():
    for payload, initial_status in (
        ({"ok": True, "query": QUESTION, "response": SCREENSHOT_NEAR_MISS}, 200),
        ({"ok": False, "query": QUESTION, "response": "", "error_type": "provider_exhaustion"}, 503),
    ):
        recovered, status = apply_response_floor_boundary(QUESTION, payload, initial_status)
        assert status == 200
        assert recovered["ok"] is True
        assert recovered["response"] == four_dimension_integration_recovery_response()
        assert recovered["visitor_transport_recovery"]["status"] == "recovered"
        assert recovered["visitor_transport_recovery"]["recovery_kind"] == "four_dimension_integration_answer"
        assert recovered["gold_star_v2_quality_floor"]["status"] == "pass"
        assert recovered["gold_star_v2_quality_floor"]["semantic_certification"] is False


def test_exact_standard_does_not_get_rewritten_by_integration_recovery():
    payload, status = apply_response_floor_boundary(
        QUESTION, {"ok": True, "query": QUESTION, "response": SCREENSHOT_NEAR_MISS}, 200,
        exact_standard=True,
    )
    assert status == 200
    assert payload["ok"] is True
    assert payload["response"] == SCREENSHOT_NEAR_MISS


def test_final_answer_first_gate_accepts_validated_integration_recovery():
    from general_guide_composition import _has_direct_answer_opening
    answer = four_dimension_integration_recovery_response()
    assert evaluate_four_dimension_integration_response(answer)["status"] == "review_required"
    assert _has_direct_answer_opening(QUESTION, answer) is True
    # A generic meta-opening remains rejected; the exception is query- and
    # contract-scoped, not a weakening of the general visitor answer gate.
    assert _has_direct_answer_opening(
        QUESTION,
        "I can explain what integration means across these dimensions, but first let me clarify the request.",
    ) is False
    for generic_opening in (
        "I can explain what integration means across these dimensions, but first let me clarify the request.",
        "I can clarify the request before answering what integration means across these dimensions.",
        "Let me clarify the request before answering.",
        "Before I answer, let me clarify what you mean.",
    ):
        assert _has_direct_answer_opening(QUESTION, generic_opening) is False


def test_failed_recovery_floor_preserves_internal_diagnostic_and_remains_closed(monkeypatch, caplog):
    import gold_star_response_floor
    import logging

    real_evaluator = gold_star_response_floor.evaluate_response_floor
    calls = []

    def reject_only_recovery(query, payload, *, exact_standard=False):
        result = real_evaluator(query, payload, exact_standard=exact_standard)
        if (
            isinstance(payload, dict)
            and payload.get("processing") == "four_dimension_integration_deterministic_recovery"
        ):
            calls.append(payload)
            return {
                "version": gold_star_response_floor.VERSION,
                "status": "fail",
                "reason": "four_dimension_integration_task_fit_not_demonstrated",
                "four_dimension_integration_contract": {
                    "status": "fail",
                    "failed_checks": ["cross_dimension_relationship_explained"],
                },
                "answer_text_must_not_leak": payload.get("response"),
            }
        return result

    monkeypatch.setattr(
        gold_star_response_floor, "evaluate_response_floor", reject_only_recovery
    )
    original_payload = {
        "ok": False,
        "query": QUESTION,
        "response": "",
        "error_type": "provider_exhaustion",
        "provider_body": "must not leak",
    }
    caplog.set_level(logging.WARNING, logger="gold_star_response_floor")
    recovered, status = apply_response_floor_boundary(
        QUESTION, original_payload, 503
    )

    assert len(calls) == 1
    assert status == 503
    assert recovered["ok"] is False
    assert recovered["response"] == ""
    assert "visitor_recovery_diagnostic" not in recovered
    events = [
        record.getMessage()
        for record in caplog.records
        if "four_dimension_recovery_rejected_internal=" in record.getMessage()
    ]
    assert len(events) == 1
    diagnostic_event = events[0]
    assert "rejected" in diagnostic_event
    assert "four_dimension_integration_task_fit_not_demonstrated" in diagnostic_event
    assert "cross_dimension_relationship_explained" in diagnostic_event
    assert "answer_sha256" in diagnostic_event
    assert "answer_text_must_not_leak" not in diagnostic_event
    assert "must not leak" not in diagnostic_event
    assert "The integration" not in diagnostic_event
    assert recovered["gold_star_v2_quality_floor"]["status"] == "not_applicable"


def test_failed_recovery_floor_diagnostic_redacts_unrecognized_reason_and_limits_checks():
    from gold_star_response_floor import _safe_recovery_floor_diagnostic

    diagnostic = _safe_recovery_floor_diagnostic(
        {
            "version": "2.3",
            "status": "fail",
            "reason": "untrusted reason with internal content",
            "failed_checks": [
                "cross_dimension_relationship_explained",
                "private answer text that must not be logged",
                "provider credential: secret-value",
                *[f"check_{index}" for index in range(40)],
            ],
        },
        {"response": "private answer text"},
    )
    assert diagnostic["reason"] == "recovery_floor_not_passed"
    assert diagnostic["failed_check_count"] == 1
    assert diagnostic["failed_checks"] == ["cross_dimension_relationship_explained"]
    assert diagnostic["answer_sha256"]
    assert "private answer text" not in str(diagnostic)
    assert "secret-value" not in str(diagnostic)
    assert "check_0" not in str(diagnostic)


def test_rejected_recovery_diagnostic_is_internal_and_absent_from_serialized_visitor_response(monkeypatch, caplog):
    import asyncio
    import json
    import logging
    import main
    import gold_star_response_floor

    real_evaluator = gold_star_response_floor.evaluate_response_floor

    def reject_only_recovery(query, payload, *, exact_standard=False):
        result = real_evaluator(query, payload, exact_standard=exact_standard)
        if (
            isinstance(payload, dict)
            and payload.get("processing") == "four_dimension_integration_deterministic_recovery"
        ):
            return {
                "version": gold_star_response_floor.VERSION,
                "status": "fail",
                "reason": "four_dimension_integration_task_fit_not_demonstrated",
                "four_dimension_integration_contract": {
                    "status": "fail",
                    "failed_checks": ["cross_dimension_relationship_explained"],
                },
            }
        return result

    monkeypatch.setattr(
        gold_star_response_floor, "evaluate_response_floor", reject_only_recovery
    )
    monkeypatch.setattr(main, "_apply_exact_gold_standard_authority_to_payload", lambda value: value)
    monkeypatch.setattr(main, "_resolve_exact_guide_gold_standard", lambda query: None)
    monkeypatch.setattr(main, "_apply_registered_personal_decision_agency_contract", lambda value, query: value)
    monkeypatch.setattr(main, "is_ai_workforce_restructuring_question", lambda query: False)
    monkeypatch.setattr(main, "_gold_star_doorway_omission_is_justified", lambda standard: False)

    payload = {
        "ok": False,
        "query": QUESTION,
        "response": "",
        "error_type": "provider_exhaustion",
        "provider_body": "provider secret must not reach visitor",
    }
    sent = []

    async def send(message):
        sent.append(message)

    caplog.set_level(logging.WARNING, logger="gold_star_response_floor")
    asyncio.run(main._use_send_json(send, payload, status_code=503))

    body_bytes = next(
        item["body"] for item in sent if item["type"] == "http.response.body"
    )
    visitor_body = json.loads(body_bytes)
    status = next(
        item["status"] for item in sent if item["type"] == "http.response.start"
    )
    internal_events = [
        record.getMessage()
        for record in caplog.records
        if "four_dimension_recovery_rejected_internal=" in record.getMessage()
    ]

    assert status == 503
    assert visitor_body["ok"] is False
    assert visitor_body["response"] == ""
    assert "visitor_recovery_diagnostic" not in visitor_body
    assert "provider_body" not in visitor_body
    assert "provider secret must not reach visitor" not in body_bytes.decode("utf-8")
    assert len(internal_events) == 1
    assert "four_dimension_integration_task_fit_not_demonstrated" in internal_events[0]
    assert "cross_dimension_relationship_explained" in internal_events[0]
    assert "answer_sha256" in internal_events[0]
    assert "The integration" not in internal_events[0]
    assert "provider secret must not reach visitor" not in internal_events[0]


def test_main_app_api_query_outer_asgi_boundary_redacts_rejected_recovery_and_provider_envelope(monkeypatch, caplog):
    """Drive the real app's outer /api/query ASGI boundary with a controlled provider-failure response."""
    import asyncio
    import json
    import logging
    import main
    import gold_star_response_floor

    real_evaluator = gold_star_response_floor.evaluate_response_floor

    def reject_only_recovery(query, payload, *, exact_standard=False):
        result = real_evaluator(query, payload, exact_standard=exact_standard)
        if (
            isinstance(payload, dict)
            and payload.get("processing") == "four_dimension_integration_deterministic_recovery"
        ):
            return {
                "version": gold_star_response_floor.VERSION,
                "status": "fail",
                "reason": "four_dimension_integration_task_fit_not_demonstrated",
                "four_dimension_integration_contract": {
                    "status": "fail",
                    "failed_checks": ["cross_dimension_relationship_explained"],
                },
            }
        return result

    monkeypatch.setattr(gold_star_response_floor, "evaluate_response_floor", reject_only_recovery)
    monkeypatch.setattr(main, "_resolve_exact_guide_gold_standard", lambda query: None)
    monkeypatch.setattr(main, "_final_exact_gold_standard_authority", lambda query: None)

    async def controlled_provider_failure(scope, receive, send):
        body = json.dumps({
            "ok": False,
            "query": QUESTION,
            "response": "",
            "error_type": "provider_exhaustion",
            "provider_body": "provider credential-like secret must not reach visitor",
            "debug_trace": {"raw_model_output": "private provider content"},
        }).encode("utf-8")
        await send({"type": "http.response.start", "status": 503, "headers": [
            (b"content-type", b"application/json"),
        ]})
        await send({"type": "http.response.body", "body": body, "more_body": False})

    monkeypatch.setattr(main, "_use_request_boundary", controlled_provider_failure)
    scope = {
        "type": "http",
        "asgi": {"version": "3.0", "spec_version": "2.3"},
        "http_version": "1.1",
        "method": "POST",
        "scheme": "http",
        "path": "/api/query",
        "raw_path": b"/api/query",
        "query_string": b"",
        "headers": [(b"content-type", b"application/json")],
        "server": ("testserver", 80),
        "client": ("127.0.0.1", 12345),
    }
    request_bytes = json.dumps({"query": QUESTION}).encode("utf-8")
    request_sent = False
    messages = []

    async def receive():
        nonlocal request_sent
        if not request_sent:
            request_sent = True
            return {"type": "http.request", "body": request_bytes, "more_body": False}
        return {"type": "http.request", "body": b"", "more_body": False}

    async def send(message):
        messages.append(message)

    caplog.set_level(logging.WARNING, logger="gold_star_response_floor")
    asyncio.run(main.app(scope, receive, send))

    response_start = next(item for item in messages if item["type"] == "http.response.start")
    response_body = b"".join(
        item.get("body", b"") for item in messages if item["type"] == "http.response.body"
    )
    visitor_payload = json.loads(response_body.decode("utf-8"))
    internal_events = [
        record.getMessage()
        for record in caplog.records
        if "four_dimension_recovery_rejected_internal=" in record.getMessage()
    ]

    assert response_start["status"] == 503
    assert visitor_payload["ok"] is False
    assert visitor_payload.get("response", "") == ""
    assert "visitor_recovery_diagnostic" not in visitor_payload
    assert "provider_body" not in visitor_payload
    assert "debug_trace" not in visitor_payload
    assert "provider credential-like secret must not reach visitor" not in response_body.decode("utf-8")
    assert "private provider content" not in response_body.decode("utf-8")
    assert len(internal_events) == 1
    assert "four_dimension_integration_task_fit_not_demonstrated" in internal_events[0]
    assert "cross_dimension_relationship_explained" in internal_events[0]
    assert "provider credential-like secret" not in internal_events[0]
