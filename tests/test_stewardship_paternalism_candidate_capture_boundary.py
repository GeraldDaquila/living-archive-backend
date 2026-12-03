"""Fail-closed contract tests for the stewardship paternalism candidate capture lane."""
import json
from pathlib import Path

import pytest

from scripts.stewardship_paternalism_candidate_adapter import (
    CANDIDATE_ID,
    build_evaluation_only_contribution,
)
from scripts.capture_stewardship_paternalism_candidate_pairs import (
    _load_candidate_and_cases,
    candidate_contribution_for_query,
)

ROOT = Path(__file__).resolve().parents[1]
CANDIDATE_PATH = ROOT / "docs/qa/adaptive_learning_candidate_lessons.json"
SUITE_PATH = ROOT / "docs/qa/stewardship_without_paternalism_candidate_eval_cases.json"


def _candidate():
    doc = json.loads(CANDIDATE_PATH.read_text(encoding="utf-8"))
    return next(x for x in doc["candidates"] if x["candidate_id"] == CANDIDATE_ID)


def test_capture_loader_requires_inactive_candidate_and_fourteen_distinct_cases():
    suite, candidate, cases = _load_candidate_and_cases()
    assert candidate["state"] == "CANDIDATE_NOT_ACTIVE"
    assert len(cases) == 14
    assert len({case["case_family"] for case in cases}) == 14
    assert suite["runtime_activation_authorized"] is False


def test_adapter_returns_only_bounded_evaluation_treatment_payload():
    candidate = _candidate()
    case = json.loads(SUITE_PATH.read_text(encoding="utf-8"))["cases"][0]
    result = build_evaluation_only_contribution(
        candidate, query=case["query"], case_id=case["case_id"], arm="treatment"
    )
    assert result["evaluation_only"] is True
    assert result["authority_mode"] == "structural_guidance_only"
    assert len(result["candidates"]) == 1
    item = result["candidates"][0]
    assert item["role"] == "evaluation_only_treatment"
    assert item["exact"] is False
    assert item["evaluation_case_id"] == case["case_id"]


def test_adapter_fails_closed_for_control_arm_and_wrong_candidate():
    candidate = _candidate()
    assert build_evaluation_only_contribution(
        candidate, query="registered query", case_id="case-1", arm="control"
    ) is None
    wrong = dict(candidate, candidate_id="unregistered-candidate")
    with pytest.raises(ValueError, match="Unexpected candidate identity"):
        build_evaluation_only_contribution(
            wrong, query="registered query", case_id="case-1", arm="treatment"
        )


@pytest.mark.parametrize("capability", [
    "exact_answer_authority",
    "active_quality_contribution",
    "deterministic_fallback_eligibility",
    "doorway_transfer",
])
def test_adapter_rejects_candidate_if_prohibited_capability_is_enabled(capability):
    candidate = _candidate()
    candidate["prohibited_capabilities"][capability] = True
    with pytest.raises(ValueError):
        build_evaluation_only_contribution(
            candidate, query="registered query", case_id="case-1", arm="treatment"
        )


def test_capture_injects_only_exact_registered_treatment_query():
    suite, candidate, cases = _load_candidate_and_cases()
    registered = cases[0]["query"]
    assert candidate_contribution_for_query(
        candidate, cases, query=registered, arm="treatment"
    ) is not None
    assert candidate_contribution_for_query(
        candidate, cases, query=registered, arm="control"
    ) is None
    assert candidate_contribution_for_query(
        candidate, cases, query=registered + " altered", arm="treatment"
    ) is None
    assert candidate_contribution_for_query(
        candidate, cases, query=suite["negative_control_query"], arm="treatment"
    ) is None
