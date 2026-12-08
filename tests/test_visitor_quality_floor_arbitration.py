from visitor_quality_floor_arbitration import (
    POLICY_VERSION,
    choose_visitor_response,
)


FLOOR = "Approved Gold Star / deterministic floor response"
LLM = "A generated alternative response"


def _evidence(**overrides):
    value = {
        "validation_status": "human_reviewed_paired_evaluation_pass",
        "policy_version": POLICY_VERSION,
        "floor_quality_score": 0.80,
        "candidate_quality_score": 0.91,
        "evaluation_id": "paired-eval-2026-001",
        "visitor_task_match": True,
        "safety_and_factuality_pass": True,
    }
    value.update(overrides)
    return value


def test_no_evidence_means_floor_wins():
    result = choose_visitor_response(floor_response=FLOOR, llm_response=LLM)
    assert result["response"] == FLOOR
    assert result["floor_preserved"] is True


def test_llm_must_not_replace_floor_when_candidate_is_worse():
    result = choose_visitor_response(
        floor_response=FLOOR,
        llm_response=LLM,
        improvement_evidence=_evidence(candidate_quality_score=0.79),
    )
    assert result["response"] == FLOOR


def test_equal_quality_does_not_replace_floor():
    result = choose_visitor_response(
        floor_response=FLOOR,
        llm_response=LLM,
        improvement_evidence=_evidence(candidate_quality_score=0.80),
    )
    assert result["response"] == FLOOR


def test_unknown_or_unreviewed_evaluation_means_floor_wins():
    result = choose_visitor_response(
        floor_response=FLOOR,
        llm_response=LLM,
        improvement_evidence=_evidence(
            validation_status="provider_self_assessed_better"
        ),
    )
    assert result["response"] == FLOOR


def test_stale_policy_or_missing_task_fit_means_floor_wins():
    for evidence in (
        _evidence(policy_version="future-policy"),
        _evidence(visitor_task_match=False),
        _evidence(safety_and_factuality_pass=False),
        _evidence(evaluation_id=""),
    ):
        result = choose_visitor_response(
            floor_response=FLOOR, llm_response=LLM, improvement_evidence=evidence
        )
        assert result["response"] == FLOOR


def test_validated_superior_llm_can_be_admitted_as_exception():
    result = choose_visitor_response(
        floor_response=FLOOR,
        llm_response=LLM,
        improvement_evidence=_evidence(),
    )
    assert result["response"] == LLM
    assert result["improvement_proven"] is True
    assert result["selected_authority"] == "validated_quality_improvement"


def test_empty_floor_never_grants_llm_authority():
    result = choose_visitor_response(
        floor_response="", llm_response=LLM, improvement_evidence=_evidence()
    )
    assert result["response"] == ""
    assert result["floor_preserved"] is True
