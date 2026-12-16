"""Regression tests that freeze the owner-controlled two-stage process."""
import importlib.util
from pathlib import Path

MODULE = Path(__file__).parents[1] / "scripts" / "owner_controlled_process_contract.py"
spec = importlib.util.spec_from_file_location("process_contract", MODULE)
contract = importlib.util.module_from_spec(spec)
spec.loader.exec_module(contract)


def test_stage1_merge_does_not_require_stage2_approval():
    assert contract.validate_transition(
        "STAGE1_VALIDATED",
        "STAGE1_MERGED",
        {"preflight_passed": True, "merge_commit_sha": "a" * 40},
    ) == []


def test_stage1_cannot_merge_without_preflight():
    errors = contract.validate_transition(
        "STAGE1_VALIDATED",
        "STAGE1_MERGED",
        {"preflight_passed": False, "merge_commit_sha": "a" * 40},
    )
    assert any("preflight_passed" in error for error in errors)


def test_stage1_deployment_requires_both_services_on_exact_merge_sha():
    sha = "a" * 40
    evidence = {
        "merge_commit_sha": sha,
        "primary": {"status": "live", "commit_sha": sha},
        "mirror": {"status": "live", "commit_sha": "b" * 40},
    }
    errors = contract.validate_transition("STAGE1_MERGED", "STAGE1_DEPLOYED", evidence)
    assert any("mirror deployment SHA" in error for error in errors)


def test_stage1_retest_pending_requires_primary_and_mirror_verification():
    errors = contract.validate_transition(
        "STAGE1_DEPLOYED", "OWNER_RETEST_PENDING",
        {"primary_verified": True, "mirror_verified": False},
    )
    assert any("mirror deployment" in error for error in errors)


def test_stage2_is_blocked_without_explicit_owner_approval():
    errors = contract.validate_transition(
        "OWNER_RETEST_PENDING", "STAGE2_AUTHORIZED", {}
    )
    assert any("explicit owner_approval" in error for error in errors)


def test_stage2_requires_geralds_explicit_decision_and_exact_retested_sha():
    evidence = {
        "tested_commit_sha": "a" * 40,
        "owner_approval": {
            "decision": "ELEVATE_TO_GOLD_STAR",
            "owner": "Gerald Daquila",
            "tested_commit_sha": "b" * 40,
            "timestamp": "2026-12-16T09:00:00+08:00",
            "evidence_ref": "owner-retest://capture/1",
        },
    }
    errors = contract.validate_transition(
        "OWNER_RETEST_PENDING", "STAGE2_AUTHORIZED", evidence
    )
    assert any("exact owner-retested commit" in error for error in errors)


def test_stage2_accepts_explicit_owner_approval_bound_to_retested_commit():
    sha = "a" * 40
    evidence = {
        "tested_commit_sha": sha,
        "owner_approval": {
            "decision": "ELEVATE_TO_GOLD_STAR",
            "owner": "Gerald Daquila",
            "tested_commit_sha": sha,
            "timestamp": "2026-12-16T09:00:00+08:00",
            "evidence_ref": "owner-retest://capture/1",
        },
    }
    assert contract.validate_transition(
        "OWNER_RETEST_PENDING", "STAGE2_AUTHORIZED", evidence
    ) == []


def test_gold_star_elevation_requires_owner_adjudication_and_runtime_gates():
    errors = contract.validate_transition(
        "STAGE2_AUTHORIZED", "GOLD_STAR_ELEVATED",
        {"stage2_authorized": True},
    )
    assert any("registry admission" in error for error in errors)
    assert any("owner's final quality adjudication" in error for error in errors)
    assert any("runtime authority" in error for error in errors)


def test_gold_star_elevation_passes_when_owner_adjudication_and_gates_pass():
    assert contract.validate_transition(
        "STAGE2_AUTHORIZED", "GOLD_STAR_ELEVATED",
        {
            "stage2_authorized": True,
            "registry_admission_passed": True,
            "owner_quality_adjudication_passed": True,
            "runtime_authority_checks_passed": True,
        },
    ) == []


def test_skipping_owner_retest_or_stage2_is_forbidden():
    assert contract.validate_transition("STAGE1_MERGED", "STAGE2_AUTHORIZED", {})
    assert contract.validate_transition("OWNER_RETEST_PENDING", "GOLD_STAR_ELEVATED", {})


def test_stage1_sequence_is_fixed_and_ordered():
    assert contract.STAGE1_SEQUENCE == (
        "CANDIDATE_READY", "STAGE1_VALIDATED", "STAGE1_MERGED",
        "STAGE1_DEPLOYED", "OWNER_RETEST_PENDING",
    )
    assert contract.stage1_merge_is_independent_of_stage2()
