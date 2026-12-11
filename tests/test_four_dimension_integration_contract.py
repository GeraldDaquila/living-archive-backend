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


def test_failed_integration_recovery_emits_safe_floor_diagnostic(monkeypatch):
    import gold_star_response_floor as floor_module

    calls = {"count": 0}

    def rejected_floor(query, payload, *, exact_standard=False):
        calls["count"] += 1
        if calls["count"] == 1:
            return {"version": "2.3", "status": "fail", "reason": "provider_candidate_rejected"}
        return {
            "version": "2.3",
            "status": "fail",
            "reason": "four_dimension_integration_task_fit_not_demonstrated",
            "four_dimension_integration_contract": {
                "failed_checks": ["cross_dimension_relationship_explained"]
            },
        }

    monkeypatch.setattr(floor_module, "evaluate_response_floor", rejected_floor)
    payload, status = floor_module.apply_response_floor_boundary(
        QUESTION, {"ok": False, "query": QUESTION, "response": "", "error_type": "provider_exhaustion"}, 503
    )
    diagnostic = payload["visitor_recovery_diagnostic"]
    assert status == 503
    assert diagnostic["status"] == "rejected_by_response_floor"
    assert diagnostic["reason"] == "four_dimension_integration_task_fit_not_demonstrated"
    assert diagnostic["failed_checks"] == ["cross_dimension_relationship_explained"]
    assert "response" not in diagnostic
    assert "answer" not in diagnostic
