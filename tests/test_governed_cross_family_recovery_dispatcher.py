"""End-to-end contract tests for governed cross-family recovery admission."""
from governed_cross_family_recovery_dispatcher import classify_recovery_query, dispatch_recovery
from gold_star_response_floor import apply_response_floor_boundary

QUERY = "How does personal healing relate to institutional and cultural change?"


def test_live_healing_institutional_cultural_query_matches_explicit_contract():
    assert classify_recovery_query(QUERY) == "personal_healing_institutional_cultural_change"


def test_unrelated_or_incomplete_queries_do_not_trigger_recovery():
    assert classify_recovery_query("How do institutions change?") is None
    assert classify_recovery_query("How does personal healing affect family relationships?") is None


def test_dispatcher_replaces_generic_standards_rejection_with_general_synthesis():
    payload = {
        "ok": True,
        "response": "The Guide could not provide an answer that met its response standards. Please try rephrasing your question.",
    }
    candidate = dispatch_recovery(QUERY, payload, {"status": "not_applicable"}, 200)
    assert candidate is not None
    assert "reciprocal" in candidate["response"].casefold()
    assert candidate["response_provenance"]["class"] == "deterministic_recovery"
    assert "not a claim" in candidate["response"].casefold()


def test_dispatcher_never_rewrites_exact_gold_star():
    payload = {"ok": True, "response": "Frozen canonical answer"}
    assert dispatch_recovery(QUERY, payload, {"status": "fail"}, 503, exact_standard=True) is None


def test_outer_final_response_boundary_recovers_live_question():
    payload = {
        "ok": True,
        "query": QUERY,
        "response": "The Guide could not provide an answer that met its response standards. Please try rephrasing your question.",
        "processing": "provider_answer",
    }
    recovered, status = apply_response_floor_boundary(QUERY, payload, 200)
    assert status == 200
    assert recovered["ok"] is True
    assert "personal healing" in recovered["response"].casefold()
    assert recovered["gold_star_v2_quality_floor"]["status"] == "pass"
    assert recovered["visitor_transport_recovery"]["recovery_kind"] == "personal_healing_institutional_cultural_change_relationship"


AUTONOMY_QUERY = "What is the relationship between autonomy, dependence, and mature interdependence?"


def test_autonomy_interdependence_query_matches_explicit_bounded_contract():
    assert classify_recovery_query(AUTONOMY_QUERY) == "autonomy_dependence_interdependence"
    assert classify_recovery_query("How can I become more independent?") is None


def test_dispatcher_recovers_autonomy_interdependence_generic_failure():
    payload = {
        "ok": True,
        "response": "The Guide could not provide an answer that met its response standards. Please try rephrasing your question.",
    }
    candidate = dispatch_recovery(AUTONOMY_QUERY, payload, {"status": "not_applicable"}, 200)
    assert candidate is not None
    assert "autonomy" in candidate["response"].casefold()
    assert "mature interdependence" in candidate["response"].casefold()
    assert "general interdisciplinary synthesis" in candidate["response"].casefold()
    assert candidate["response_provenance"]["class"] == "deterministic_recovery"


def test_outer_final_boundary_recovers_autonomy_interdependence_generic_failure():
    payload = {
        "ok": True,
        "query": AUTONOMY_QUERY,
        "response": "The Guide could not provide an answer that met its response standards. Please try rephrasing your question.",
        "processing": "provider_answer",
    }
    recovered, status = apply_response_floor_boundary(AUTONOMY_QUERY, payload, 200)
    assert status == 200
    assert recovered["ok"] is True
    assert "autonomy" in recovered["response"].casefold()
    assert recovered["gold_star_v2_quality_floor"]["status"] == "pass"
    assert recovered["visitor_transport_recovery"]["recovery_kind"] == "autonomy_dependence_interdependence_answer"
