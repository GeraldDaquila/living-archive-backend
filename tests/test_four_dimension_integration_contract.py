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


def test_failed_recovery_floor_preserves_safe_diagnostic_and_remains_closed(monkeypatch):
    import gold_star_response_floor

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
    recovered, status = apply_response_floor_boundary(
        QUESTION, original_payload, 503
    )

    assert len(calls) == 1
    assert status == 503
    assert recovered["ok"] is False
    assert recovered["response"] == ""
    diagnostic = recovered["visitor_recovery_diagnostic"]
    assert diagnostic["status"] == "rejected"
    assert diagnostic["reason"] == "four_dimension_integration_task_fit_not_demonstrated"
    assert diagnostic["failed_checks"] == ["cross_dimension_relationship_explained"]
    assert diagnostic["failed_check_count"] == 1
    assert len(diagnostic["answer_sha256"]) == 64
    assert diagnostic["semantic_certification"] is False
    assert "answer_text_must_not_leak" not in diagnostic
    assert "must not leak" not in str(diagnostic)
    assert "The integration" not in str(diagnostic)
    assert recovered["gold_star_v2_quality_floor"]["status"] == "not_applicable"


def test_failed_recovery_floor_diagnostic_redacts_unrecognized_reason_and_limits_checks():
    from gold_star_response_floor import _safe_recovery_floor_diagnostic

    diagnostic = _safe_recovery_floor_diagnostic(
        {
            "version": "2.3",
            "status": "fail",
            "reason": "untrusted reason with internal content",
            "failed_checks": [f"check_{index}" for index in range(40)],
        },
        {"response": "private answer text"},
    )
    assert diagnostic["reason"] == "recovery_floor_not_passed"
    assert diagnostic["failed_check_count"] == 24
    assert len(diagnostic["failed_checks"]) == 24
    assert diagnostic["answer_sha256"]
    assert "private answer text" not in str(diagnostic)
