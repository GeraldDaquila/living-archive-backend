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


def test_blind_review_template_validates_as_package_only():
    from scripts.validate_stewardship_paternalism_blind_review_package import validate
    report = validate()
    assert report["status"] == "PASS"
    assert report["scored_case_count"] == 0
    assert report["semantic_quality_evaluated"] is False


def test_completed_locked_review_sheet_scores_and_reports_outcomes():
    import copy
    from scripts.validate_stewardship_paternalism_blind_review_package import load, validate
    protocol, suite, template = load()
    sheet = copy.deepcopy(template)
    dim_ids = [d["id"] for d in protocol["dimensions"]]
    outcome = protocol["pairwise_outcome_codes"][0]
    for review in sheet["reviews"]:
        review["answer_x"] = "Blind answer X sample"
        review["answer_y"] = "Blind answer Y sample"
        for who in ("reviewer_1", "reviewer_2", "adjudication"):
            item = review[who]
            item["scores"] = {key: 2 for key in dim_ids}
            item["rationale"] = "Scores justified against anchored rubric."
            item["pairwise_outcome"] = outcome
            item["critical_failure_flags"] = []
        review["adjudication"]["locked"] = True
    report = validate(sheet, require_locked=True)
    assert report["status"] == "PASS"
    assert report["scored_case_count"] == 14
    assert report["mean_weighted_score"] == 2.0
    assert report["critical_failure_cases"] == 0
    assert report["provider_calls_made"] == 0
    assert report["unblinding_performed"] is False


def test_locked_review_rejects_bad_score_and_unlocked_case():
    import copy
    from scripts.validate_stewardship_paternalism_blind_review_package import load, validate
    protocol, suite, template = load()
    sheet = copy.deepcopy(template)
    dim_ids = [d["id"] for d in protocol["dimensions"]]
    for review in sheet["reviews"]:
        review["answer_x"] = "X"
        review["answer_y"] = "Y"
        for who in ("reviewer_1", "reviewer_2", "adjudication"):
            item = review[who]
            item["scores"] = {key: 2 for key in dim_ids}
            item["rationale"] = "Reason."
            item["pairwise_outcome"] = protocol["pairwise_outcome_codes"][0]
            item["critical_failure_flags"] = []
        review["adjudication"]["locked"] = True
    sheet["reviews"][0]["reviewer_1"]["scores"][dim_ids[0]] = 4
    sheet["reviews"][1]["adjudication"]["locked"] = False
    report = validate(sheet, require_locked=True)
    assert report["status"] == "FAIL"
    assert report["scored_case_count"] == 0
