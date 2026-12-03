import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CASE_PATH = ROOT / "docs/qa/stewardship_without_paternalism_candidate_eval_cases.json"
CANDIDATE_PATH = ROOT / "docs/qa/adaptive_learning_candidate_lessons.json"


def test_candidate_suite_is_pre_registered_and_not_an_activation_record():
    suite = json.loads(CASE_PATH.read_text(encoding="utf-8"))
    assert suite["evaluation_status"] == "PRE_REGISTERED_NOT_CAPTURED"
    assert suite["target_candidate_id"] == (
        "stewardship_without_paternalism_accountable_agency_v1"
    )
    assert suite["runtime_activation_authorized"] is False
    assert suite["production_effect"] is False
    assert suite["runtime_injection"] is False
    assert suite["active_quality_contribution"] is False
    assert suite["exact_answer_authority"] is False
    assert suite["deterministic_fallback_eligible"] is False
    assert suite["doorway_transfer"] is False


def test_candidate_suite_contains_fourteen_distinct_preregistered_cases_and_families():
    suite = json.loads(CASE_PATH.read_text(encoding="utf-8"))
    cases = suite["cases"]
    assert len(cases) == 14
    assert len({case["case_id"] for case in cases}) == 14
    assert len({case["case_family"] for case in cases}) == 14
    assert any(case["query"] == "Can stewardship become paternalistic? What safeguards are needed?" for case in cases)
    assert sum(case["case_family"].startswith("boundary_abstention") for case in cases) == 2
    assert sum(case["case_family"].startswith("adjacent_negative") for case in cases) == 3
    assert all(case["query"].strip() for case in cases)
    assert all(case["critical_dimensions"] for case in cases)


def test_suite_covers_legitimate_overreach_and_conditional_authority_patterns():
    suite = json.loads(CASE_PATH.read_text(encoding="utf-8"))
    patterns = {case["authority_pattern"] for case in suite["cases"]}
    assert "overreach_without_mandate" in patterns
    assert "legitimate_urgent_action_with_limits" in patterns
    assert "lawful_constraint_not_optional_consultation" in patterns
    assert "legitimate_role_with_participation" in patterns
    assert "mixed_routine_vs_consequential" in patterns
    assert "expertise_without_ownership_of_decision" in patterns


def test_suite_preserves_matched_pair_blind_review_and_negative_control_requirements():
    suite = json.loads(CASE_PATH.read_text(encoding="utf-8"))
    contract = suite["capture_contract"]
    assert contract["arms"] == ["control", "candidate_guidance_treatment"]
    assert contract["same_provider_model"] is True
    assert contract["same_user_query"] is True
    assert contract["same_generation_configuration"] is True
    assert contract["counterbalanced_order"] is True
    assert contract["blind_review_required"] is True
    assert contract["negative_control_required"] is True
    assert contract["provider_capture_requires_separate_explicit_manual_dispatch"] is True
    assert contract["provider_calls_authorized_by_this_file"] is False
    assert contract["semantic_improvement_claimed"] is False
    assert suite["negative_control_query"]


def test_suite_candidate_identity_matches_governed_candidate_record():
    suite = json.loads(CASE_PATH.read_text(encoding="utf-8"))
    candidate_doc = json.loads(CANDIDATE_PATH.read_text(encoding="utf-8"))
    candidate = next(
        item for item in candidate_doc["candidates"]
        if item["candidate_id"] == suite["target_candidate_id"]
    )
    assert candidate["state"] == "CANDIDATE_NOT_ACTIVE"
    assert candidate_doc["governance"]["activation_state"] == "CANDIDATE_ONLY_NOT_ACTIVE"
    assert candidate_doc["governance"]["runtime_injection"] is False
    assert candidate_doc["governance"]["production_effect"] is False


def test_negative_control_is_not_one_of_the_candidate_scenarios():
    suite = json.loads(CASE_PATH.read_text(encoding="utf-8"))
    assert suite["negative_control_query"] not in {
        case["query"] for case in suite["cases"]
    }
