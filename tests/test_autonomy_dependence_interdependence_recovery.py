"""Regression tests for the Guide autonomy/dependence/interdependence recovery."""
from autonomy_dependence_interdependence_contract import (
    requires_autonomy_dependence_interdependence_recovery,
    autonomy_dependence_interdependence_recovery_response,
)
from gold_star_response_floor import apply_response_floor_boundary


QUERY = "What is the relationship between autonomy, dependence, and mature interdependence?"


def test_exact_live_query_is_bounded_recovery_candidate():
    assert requires_autonomy_dependence_interdependence_recovery(QUERY)
    answer = autonomy_dependence_interdependence_recovery_response()
    for term in ("autonomy", "dependence", "mature interdependence", "agency", "reciprocity", "responsibility"):
        assert term in answer.casefold()


def test_semantic_rephrase_is_recovered_but_unrelated_independence_question_is_not():
    assert requires_autonomy_dependence_interdependence_recovery(
        "Explain the connection between autonomy, dependence, and interdependence."
    )
    assert not requires_autonomy_dependence_interdependence_recovery(
        "How can I become more independent?"
    )
    assert not requires_autonomy_dependence_interdependence_recovery(
        "What is the relationship between trust and accountability?"
    )


def test_final_response_floor_recovers_generic_visitor_standards_rejection():
    payload = {
        "ok": True,
        "query": QUERY,
        "response": "The Guide could not provide an answer that met its response standards. Please try rephrasing your question.",
        "processing": "provider_answer",
    }
    recovered, status = apply_response_floor_boundary(QUERY, payload, 200)
    assert status == 200
    assert recovered["ok"] is True
    assert "mature interdependence" in recovered["response"].casefold()
    assert recovered["visitor_transport_recovery"]["status"] == "recovered"
    assert recovered["visitor_transport_recovery"]["recovery_kind"] == "autonomy_dependence_interdependence_answer"
    assert recovered["gold_star_v2_quality_floor"]["status"] == "pass"
    assert recovered["response_provenance"]["class"] == "deterministic_recovery"


def test_provider_exhaustion_recovers_through_same_floor():
    payload = {"ok": False, "query": QUERY, "response": "", "error_type": "provider_exhausted"}
    recovered, status = apply_response_floor_boundary(QUERY, payload, 503)
    assert status == 200
    assert recovered["ok"] is True
    assert recovered["gold_star_v2_quality_floor"]["status"] == "pass"


def test_exact_standard_is_not_rewritten():
    payload = {
        "ok": True,
        "query": QUERY,
        "response": "Frozen canonical response",
        "processing": "exact_standard",
    }
    recovered, status = apply_response_floor_boundary(QUERY, payload, 200, exact_standard=True)
    assert recovered["response"] == "Frozen canonical response"
    assert not recovered.get("visitor_transport_recovery")
