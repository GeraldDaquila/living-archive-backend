"""Tests for the zero-cost candidate structural audit (not answer-quality tests)."""
from scripts.evaluate_stewardship_paternalism_candidate_offline import evaluate, evaluation_contribution, load_inputs


def test_offline_structural_audit_passes_without_provider_or_runtime():
    report = evaluate()
    assert report["status"] == "PASS"
    assert report["checks_passed"] == report["checks_total"]
    assert report["case_count"] == 14
    assert report["provider_calls_made"] == 0
    assert report["production_effect"] is False
    assert report["runtime_activation"] is False
    assert report["semantic_quality_evaluated"] is False
    assert report["semantic_improvement_claimed"] is False
    assert report["verdict"] == "STRUCTURAL_READINESS_ONLY_NOT_ADAPTIVE_LEARNING_EVIDENCE"


def test_adjacent_negative_cases_do_not_receive_candidate_contribution():
    report = evaluate()
    negative = [case for case in report["case_results"] if case["case_family"].startswith("adjacent_negative_")]
    assert len(negative) == 3
    assert all(case["observed_candidate_contribution"] is False for case in negative)
    assert all(case["pass"] for case in negative)


def test_boundary_cases_are_included_only_as_guidance_with_abstention_rules():
    report = evaluate()
    boundary = [case for case in report["case_results"] if case["case_family"].startswith("boundary_abstention_")]
    assert len(boundary) == 2
    assert all(case["observed_candidate_contribution"] is True for case in boundary)
    assert all(case["pass"] for case in boundary)


def test_unknown_or_mismatched_query_and_case_fail_closed():
    _, _, candidate, cases = load_inputs()
    assert evaluation_contribution(candidate, cases, query="unknown", case_id=cases[0]["case_id"], arm="treatment") is None
    assert evaluation_contribution(candidate, cases, query=cases[0]["query"], case_id="wrong-id", arm="treatment") is None
    assert evaluation_contribution(candidate, cases, query=cases[0]["query"], case_id=cases[0]["case_id"], arm="control") is None
