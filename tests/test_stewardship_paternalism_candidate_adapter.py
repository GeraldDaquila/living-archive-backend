import json
from pathlib import Path

import pytest

from scripts.stewardship_paternalism_candidate_adapter import (
    AUTHORITY_MODE,
    CANDIDATE_ID,
    build_evaluation_only_contribution,
)

ROOT = Path(__file__).resolve().parents[1]
CASE_PATH = ROOT / "docs/qa/stewardship_without_paternalism_candidate_eval_cases.json"
CANDIDATE_PATH = ROOT / "docs/qa/adaptive_learning_candidate_lessons.json"


@pytest.fixture
def candidate():
    doc = json.loads(CANDIDATE_PATH.read_text(encoding="utf-8"))
    return next(item for item in doc["candidates"] if item["candidate_id"] == CANDIDATE_ID)


def test_control_arm_never_receives_candidate(candidate):
    assert build_evaluation_only_contribution(
        candidate, query="example", case_id="case-1", arm="control"
    ) is None


def test_treatment_projection_is_structural_only_and_case_scoped(candidate):
    result = build_evaluation_only_contribution(
        candidate, query="A pre-registered scenario.", case_id="heldout-agency-emergency-004",
        arm="treatment",
    )
    assert result["authority_mode"] == AUTHORITY_MODE
    assert result["evaluation_only"] is True
    assert result["benchmark_id"] == CANDIDATE_ID
    assert len(result["candidates"]) == 1
    item = result["candidates"][0]
    assert item["benchmark_id"] == CANDIDATE_ID
    assert item["evaluation_case_id"] == "heldout-agency-emergency-004"
    assert item["score"] is None
    assert item["exact"] is False
    assert item["match_basis"] == "explicit_pre_registered_evaluation_case"
    assert "proposed_transferable_discipline" not in item
    assert item["discipline"] == candidate["proposed_transferable_discipline"]


@pytest.mark.parametrize("arm", ["", "shadow", "production", "CONTROL"])
def test_non_treatment_arms_do_not_receive_candidate(candidate, arm):
    assert build_evaluation_only_contribution(
        candidate, query="example", case_id="case-1", arm=arm
    ) is None


def test_adapter_fails_closed_if_candidate_is_not_inactive(candidate):
    changed = dict(candidate)
    changed["state"] = "ACTIVE"
    with pytest.raises(ValueError, match="inactive candidate"):
        build_evaluation_only_contribution(
            changed, query="example", case_id="case-1", arm="treatment"
        )


@pytest.mark.parametrize("capability", [
    "exact_answer_authority", "active_quality_contribution",
    "deterministic_fallback_eligibility", "doorway_transfer",
])
def test_adapter_rejects_any_candidate_authority_capability(candidate, capability):
    changed = dict(candidate)
    changed["prohibited_capabilities"] = dict(candidate["prohibited_capabilities"])
    changed["prohibited_capabilities"][capability] = True
    with pytest.raises(ValueError):
        build_evaluation_only_contribution(
            changed, query="example", case_id="case-1", arm="treatment"
        )


def test_adapter_does_not_mutate_candidate_record(candidate):
    before = json.dumps(candidate, sort_keys=True)
    build_evaluation_only_contribution(
        candidate, query="example", case_id="heldout-agency-care-003", arm="treatment"
    )
    assert json.dumps(candidate, sort_keys=True) == before


def test_treatment_projection_is_never_an_exact_or_fallback_record(candidate):
    result = build_evaluation_only_contribution(
        candidate, query="example", case_id="heldout-agency-care-003", arm="treatment"
    )
    assert result["exact"] is False
    assert result["candidates"][0]["exact"] is False
    assert "expected_response" not in result
    assert "doorway_title" not in result
    assert "doorway_url" not in result
