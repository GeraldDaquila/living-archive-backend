"""Final visitor-envelope regression for four-dimension integration recovery.

Exercises the registered /api/query ASGI route and outer runtime middleware,
not just the response-floor helper. The provider endpoint is isolated to a
reproducible failure envelope; the shared production recovery/floor remains real.
"""
import json

from fastapi.responses import JSONResponse
from fastapi.testclient import TestClient

from four_dimension_integration_contract import four_dimension_integration_recovery_response

QUESTION = (
    "What does integration mean across cognitive, emotional, ethical, "
    "and spiritual dimensions?"
)


def test_api_query_failure_envelope_recovers_to_visitor_success(monkeypatch):
    import guide_runtime
    import gold_star_response_floor
    import four_dimension_integration_contract

    app = guide_runtime.app
    composer_calls = []
    floor_inputs = []
    evaluator_inputs = []
    original_composer = gold_star_response_floor.four_dimension_integration_recovery_response
    original_evaluator = gold_star_response_floor.evaluate_response_floor
    original_floor_boundary = gold_star_response_floor.apply_response_floor_boundary

    def observed_composer():
        answer = original_composer()
        composer_calls.append(answer)
        return answer

    def observed_evaluator(query, payload, *, exact_standard=False):
        evaluator_inputs.append({
            "query": query,
            "payload": dict(payload) if isinstance(payload, dict) else payload,
            "exact_standard": exact_standard,
        })
        return original_evaluator(query, payload, exact_standard=exact_standard)

    def observed_floor_boundary(query, payload, status_code=200, *, exact_standard=False):
        floor_inputs.append({
            "query": query,
            "payload": dict(payload) if isinstance(payload, dict) else payload,
            "status_code": status_code,
            "exact_standard": exact_standard,
        })
        return original_floor_boundary(
            query, payload, status_code, exact_standard=exact_standard
        )

    monkeypatch.setattr(
        gold_star_response_floor,
        "four_dimension_integration_recovery_response",
        observed_composer,
    )
    monkeypatch.setattr(
        gold_star_response_floor, "evaluate_response_floor", observed_evaluator
    )
    monkeypatch.setattr(
        gold_star_response_floor,
        "apply_response_floor_boundary",
        observed_floor_boundary,
    )
    route = next(
        route for route in app.router.routes
        if getattr(route, "path", None) == "/api/query"
        and "POST" in getattr(route, "methods", set())
    )
    original_endpoint = route.endpoint
    original_dependant_call = route.dependant.call

    async def provider_exhaustion(request, payload=None):
        return JSONResponse(
            status_code=503,
            content={
                "ok": False,
                "query": QUESTION,
                "response": "",
                "error_type": "provider_exhaustion",
                "message": "provider candidates rejected",
            },
        )

    route.endpoint = provider_exhaustion
    route.dependant.call = provider_exhaustion
    try:
        response = TestClient(app).post("/api/query", json={"query": QUESTION})
    finally:
        route.endpoint = original_endpoint
        route.dependant.call = original_dependant_call

    assert response.status_code == 200
    payload = response.json()

    # The middleware passes the original provider-failure envelope to the
    # shared floor. The floor itself composes and revalidates the dedicated
    # four-dimension recovery; it is not handed a prior registered recovery.
    assert floor_inputs, "outer runtime never reached the shared response floor"
    initial_floor_payloads = [entry["payload"] for entry in floor_inputs]
    assert any(
        isinstance(entry, dict)
        and entry.get("ok") is False
        and entry.get("query") == QUESTION
        and entry.get("error_type") == "provider_exhaustion"
        and entry.get("response") == ""
        for entry in initial_floor_payloads
    ), "the shared floor did not observe the original provider-failure envelope"

    expected_recovery = four_dimension_integration_recovery_response()
    assert composer_calls, "shared floor never invoked the dedicated composer"
    assert all(answer == expected_recovery for answer in composer_calls)

    assert any(
        isinstance(entry["payload"], dict)
        and entry["payload"].get("response") == expected_recovery
        and entry["payload"].get("response_provenance", {}).get("provider")
        == "four_dimension_integration_contract"
        for entry in evaluator_inputs
    ), "dedicated recovery payload was not observed entering reevaluation"

    assert any(
        isinstance(entry["payload"], dict)
        and entry["payload"].get("response") == expected_recovery
        and entry["payload"].get("response_provenance", {}).get("provider")
        == "four_dimension_integration_contract"
        for entry in floor_inputs
    ), "dedicated recovery payload was not observed at the shared floor boundary"
    assert payload["ok"] is True
    assert payload["query"] == QUESTION
    assert payload["response"] == four_dimension_integration_recovery_response()
    assert "The Guide could not provide an answer that met its response standards" not in payload["response"]
    assert payload["visitor_transport_recovery"]["status"] == "recovered"
    assert payload["visitor_transport_recovery"]["answer_recovered"] is True
    assert payload["visitor_transport_recovery"]["recovery_kind"] == "four_dimension_integration_answer"
    assert payload["gold_star_v2_quality_floor"]["status"] == "pass"
    assert payload["gold_star_v2_quality_floor"]["semantic_certification"] is False
    # The response-floor composer owns answer provenance; the outer middleware
    # records the final transport-processing stage in the serialized envelope.
    assert payload["processing"] == "guide_runtime_outer_exception_recovery"
    assert payload["route_source"] == "guide_runtime_outer_failure_boundary"
    assert payload["response_provenance"] == {
        "class": "deterministic_recovery",
        "provider": "four_dimension_integration_contract",
        "model": "bounded-four-dimension-integration-recovery-v1",
        "llm_invoked": False,
        "llm_candidate_admitted": False,
        "quality_floor_policy": "gold-star-v2-four-dimension-integration-final-boundary",
    }


def test_api_query_floor_rejection_remains_fail_closed(monkeypatch):
    import guide_runtime
    import gold_star_response_floor

    app = guide_runtime.app
    route = next(
        route for route in app.router.routes
        if getattr(route, "path", None) == "/api/query"
        and "POST" in getattr(route, "methods", set())
    )
    original_endpoint = route.endpoint
    original_dependant_call = route.dependant.call
    original_floor = gold_star_response_floor.apply_response_floor_boundary

    async def provider_exhaustion(request, payload=None):
        return JSONResponse(
            status_code=503,
            content={
                "ok": False,
                "query": QUESTION,
                "response": "",
                "error_type": "provider_exhaustion",
                "message": "provider candidates rejected",
            },
        )

    def reject_recovery(query, payload, initial_status, *, exact_standard=False):
        return (
            {
                "ok": False,
                "query": query,
                "response": "",
                "visitor_recovery_diagnostic": {
                    "status": "rejected_by_response_floor",
                    "reason": "task_fit_not_demonstrated",
                    "failed_checks": ["cross_dimension_relationship_explained"],
                },
            },
            503,
        )

    route.endpoint = provider_exhaustion
    route.dependant.call = provider_exhaustion
    gold_star_response_floor.apply_response_floor_boundary = reject_recovery
    try:
        response = TestClient(app).post("/api/query", json={"query": QUESTION})
    finally:
        route.endpoint = original_endpoint
        route.dependant.call = original_dependant_call
        gold_star_response_floor.apply_response_floor_boundary = original_floor

    assert response.status_code == 503
    payload = response.json()
    assert payload["ok"] is False
    assert payload["response"] == ""
    assert payload["visitor_recovery_diagnostic"]["status"] == "rejected_by_response_floor"
    assert payload["visitor_recovery_diagnostic"]["reason"] == "task_fit_not_demonstrated"
    assert payload["visitor_recovery_diagnostic"]["failed_checks"] == [
        "cross_dimension_relationship_explained"
    ]
