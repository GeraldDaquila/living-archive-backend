from scripts.capture_stewardship_paternalism_candidate_pairs import (
    CANDIDATE_ID,
    _load_candidate_and_cases,
    candidate_contribution_for_query,
)


def test_candidate_runner_loads_exact_inactive_candidate_and_fourteen_families():
    suite, candidate, cases = _load_candidate_and_cases()
    assert candidate["candidate_id"] == CANDIDATE_ID
    assert candidate["state"] == "CANDIDATE_NOT_ACTIVE"
    assert suite["runtime_activation_authorized"] is False
    assert len(cases) == 14
    assert len({case["case_family"] for case in cases}) == 14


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



def test_candidate_capture_observer_uses_original_harness_installer(monkeypatch):
    from types import SimpleNamespace
    import scripts.capture_stewardship_paternalism_candidate_pairs as runner

    called = []
    def base_installer(composition, main_module):
        called.append((composition, main_module))
        return lambda: called.append("restored")

    monkeypatch.setattr(runner, "_BASE_INSTALL_OBSERVERS", base_installer)
    composition = SimpleNamespace(route_with_model_bank=lambda **kwargs: kwargs)
    main_module = SimpleNamespace()
    _suite, candidate, cases = _load_candidate_and_cases()
    restore = runner._install_candidate_observers(
        composition, main_module, candidate, cases
    )
    assert called == [(composition, main_module)]
    assert callable(composition._gold_star_active_quality_contribution)
    restore()
    assert called[-1] == "restored"


def test_capture_evidence_projection_preserves_candidate_case_identity():
    _suite, candidate, cases = _load_candidate_and_cases()
    case = cases[0]
    contribution = candidate_contribution_for_query(
        candidate, cases, query=case["query"], arm="treatment"
    )
    item = contribution["candidates"][0]
    assert item["benchmark_id"] == CANDIDATE_ID
    assert item["evaluation_case_id"] == case["case_id"]
    assert contribution["evaluation_only"] is True


def test_adjacent_family_negative_controls_receive_no_candidate_contribution():
    _suite, candidate, cases = _load_candidate_and_cases()
    negatives = [case for case in cases if case["case_family"].startswith("adjacent_negative_")]
    assert len(negatives) == 3
    for case in negatives:
        assert candidate_contribution_for_query(
            candidate, cases, query=case["query"], arm="treatment"
        ) is None
