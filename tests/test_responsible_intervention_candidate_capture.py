from scripts.capture_responsible_intervention_candidate_pairs import (
    CANDIDATE_ID,
    EXPECTED_BENCHMARK_ID,
    EXPECTED_SUITE_ID,
    load_suite_and_candidate,
)


def test_december_3_suite_is_exactly_13_unique_preregistered_cases():
    suite, candidate, cases = load_suite_and_candidate()
    assert suite["suite_id"] == EXPECTED_SUITE_ID
    assert suite["candidate_benchmark_id"] == EXPECTED_BENCHMARK_ID
    assert suite["status"] == "PROPOSED_HELDOUTS_NOT_YET_EXECUTED"
    assert candidate["candidate_id"] == CANDIDATE_ID
    assert candidate["state"] == "CANDIDATE_NOT_ACTIVE"
    assert len(cases) == 13
    assert len({case["case_id"] for case in cases}) == 13
    assert len({case["query"] for case in cases}) == 13


def test_suite_normalization_preserves_query_and_case_identity():
    suite, _candidate, cases = load_suite_and_candidate()
    original = {item["id"]: item["query"] for item in suite["cases"]}
    assert all(case["case_id"] in original for case in cases)
    assert all(case["query"] == original[case["case_id"]] for case in cases)
    assert all(case["case_family"] == case["class"] for case in cases)


def test_suite_contains_qualifying_and_boundary_controls():
    _suite, _candidate, cases = load_suite_and_candidate()
    classes = {case["class"] for case in cases}
    assert "qualifying" in classes
    assert "qualifying_adversarial" in classes
    assert "negative_control" in classes
    assert "abstention_control" in classes
    assert "adversarial_control" in classes
