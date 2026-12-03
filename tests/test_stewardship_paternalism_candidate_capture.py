from scripts.capture_stewardship_paternalism_candidate_pairs import (
    CANDIDATE_ID,
    _load_candidate_and_cases,
    candidate_contribution_for_query,
)


def test_candidate_runner_loads_exact_inactive_candidate_and_eight_families():
    suite, candidate, cases = _load_candidate_and_cases()
    assert candidate["candidate_id"] == CANDIDATE_ID
    assert candidate["state"] == "CANDIDATE_NOT_ACTIVE"
    assert suite["runtime_activation_authorized"] is False
    assert len(cases) == 8
    assert len({case["case_family"] for case in cases}) == 8


def test_candidate_runner_injects_only_exact_treatment_case():
    _suite, candidate, cases = _load_candidate_and_cases()
    case = cases[0]
    result = candidate_contribution_for_query(
        candidate, cases, query=case["query"], arm="treatment"
    )
    assert result["evaluation_only"] is True
    assert result["benchmark_id"] == CANDIDATE_ID
    assert result["candidates"][0]["evaluation_case_id"] == case["case_id"]


def test_candidate_runner_never_injects_control_or_unregistered_query():
    _suite, candidate, cases = _load_candidate_and_cases()
    case = cases[0]
    assert candidate_contribution_for_query(
        candidate, cases, query=case["query"], arm="control"
    ) is None
    assert candidate_contribution_for_query(
        candidate, cases, query="Why is the sky blue?", arm="treatment"
    ) is None


def test_candidate_runner_negative_control_is_not_a_treatment_case():
    suite, candidate, cases = _load_candidate_and_cases()
    negative = suite["negative_control_query"]
    assert negative not in {case["query"] for case in cases}
    assert candidate_contribution_for_query(
        candidate, cases, query=negative, arm="treatment"
    ) is None
