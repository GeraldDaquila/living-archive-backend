"""Tests for candidate-scoped Gold Star live acceptance selection and boundaries."""
import importlib.util
from pathlib import Path

MODULE = Path(__file__).parents[1] / "scripts" / "live_gold_star_candidate_smoke.py"
spec = importlib.util.spec_from_file_location("candidate_smoke", MODULE)
smoke = importlib.util.module_from_spec(spec)
spec.loader.exec_module(smoke)


def record(benchmark_id, status, **extra):
    return {"benchmark_id": benchmark_id, "status": status, **extra}


def registry(records=(), stage1=()):
    return {"records": list(records), "exact_query_release_candidates": list(stage1)}


def test_selects_only_newly_approved_gold_star_records():
    base = registry(records=[record("old", smoke.APPROVED)])
    current = registry(records=[
        record("old", smoke.APPROVED),
        record("new", smoke.APPROVED),
        record("pending", "PENDING_GOLD_STAR_QUALITY_REVIEW"),
    ])
    assert smoke.newly_eligible_candidates(base, current) == ["new"]


def test_selects_new_stage1_retest_authorization():
    base = registry(stage1=[record("existing", smoke.STAGE1)])
    current = registry(stage1=[
        record("existing", smoke.STAGE1),
        record("new-stage1", smoke.STAGE1),
        record("not-ready", "PENDING"),
    ])
    assert smoke.newly_eligible_candidates(base, current) == ["new-stage1"]


def test_does_not_reselect_existing_approved_records():
    current = registry(records=[record("already-approved", smoke.APPROVED)])
    assert smoke.newly_eligible_candidates(current, current) == []


def test_candidate_lookup_rejects_nonapproved_gold_star():
    current = registry(records=[record("pending", "PENDING_GOLD_STAR_QUALITY_REVIEW")])
    try:
        smoke.candidate_for(current, "pending")
    except ValueError as exc:
        assert "status must be" in str(exc)
    else:
        raise AssertionError("pending candidate must not pass live acceptance selection")


def test_candidate_lookup_rejects_duplicate_ids_across_registry_collections():
    current = registry(
        records=[record("duplicate", smoke.APPROVED)],
        stage1=[record("duplicate", smoke.STAGE1)],
    )
    try:
        smoke.candidate_for(current, "duplicate")
    except ValueError as exc:
        assert "duplicate candidate" in str(exc)
    else:
        raise AssertionError("duplicate candidate identity must fail closed")


def test_non_runtime_gold_star_remains_a_valid_but_non_live_candidate():
    current = registry(records=[record(
        "standalone",
        smoke.APPROVED,
        query="A question",
        expected_response="A frozen response",
        gold_star_capabilities={"exact_answer_authority": False},
    )])
    kind, candidate = smoke.candidate_for(current, "standalone")
    assert kind == "gold_star"
    assert candidate["gold_star_capabilities"]["exact_answer_authority"] is False
