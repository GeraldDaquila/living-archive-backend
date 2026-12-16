"""Executable guardrails for the owner-controlled two-stage Gold Star process.

Stage 1 is an engineering/retest lane: repair -> preflight -> merge -> deploy
and verify -> owner retest. Stage 2 is the owner's explicit final adjudication
plus evidence-based admission checks. There is no separate independent-review
authority or approval hop.
"""
from __future__ import annotations

OWNER = "Gerald Daquila"

STAGE1_SEQUENCE = (
    "CANDIDATE_READY",
    "STAGE1_VALIDATED",
    "STAGE1_MERGED",
    "STAGE1_DEPLOYED",
    "OWNER_RETEST_PENDING",
)

_ALLOWED = {
    ("CANDIDATE_READY", "STAGE1_VALIDATED"),
    ("STAGE1_VALIDATED", "STAGE1_MERGED"),
    ("STAGE1_MERGED", "STAGE1_DEPLOYED"),
    ("STAGE1_DEPLOYED", "OWNER_RETEST_PENDING"),
    ("OWNER_RETEST_PENDING", "STAGE2_AUTHORIZED"),
    ("STAGE2_AUTHORIZED", "GOLD_STAR_ELEVATED"),
}


def validate_transition(current: str, target: str, evidence: dict) -> list[str]:
    """Return fail-closed errors for one proposed process transition."""
    errors: list[str] = []
    if (current, target) not in _ALLOWED:
        return [f"forbidden process transition: {current} -> {target}"]

    evidence = evidence if isinstance(evidence, dict) else {}
    if target == "STAGE1_VALIDATED":
        if evidence.get("structural_repair_complete") is not True:
            errors.append("Stage 1 requires structural_repair_complete=true")
        if evidence.get("preflight_passed") is not True:
            errors.append("Stage 1 requires preflight_passed=true")

    elif target == "STAGE1_MERGED":
        if evidence.get("preflight_passed") is not True:
            errors.append("Stage 1 merge requires preflight_passed=true")
        if not evidence.get("merge_commit_sha"):
            errors.append("Stage 1 merge requires merge_commit_sha")
        # Deliberately no Stage 2 authorization requirement here.

    elif target == "STAGE1_DEPLOYED":
        sha = str(evidence.get("merge_commit_sha") or "")
        if not sha:
            errors.append("deployment verification requires merge_commit_sha")
        for service in ("primary", "mirror"):
            deployment = evidence.get(service)
            if not isinstance(deployment, dict):
                errors.append(f"{service} deployment evidence required")
                continue
            if deployment.get("status") != "live":
                errors.append(f"{service} deployment must be live")
            if deployment.get("commit_sha") != sha:
                errors.append(f"{service} deployment SHA must match merge_commit_sha")

    elif target == "OWNER_RETEST_PENDING":
        if evidence.get("primary_verified") is not True:
            errors.append("owner retest requires verified primary deployment")
        if evidence.get("mirror_verified") is not True:
            errors.append("owner retest requires verified mirror deployment")

    elif target == "STAGE2_AUTHORIZED":
        approval = evidence.get("owner_approval")
        if not isinstance(approval, dict):
            errors.append("Stage 2 requires explicit owner_approval evidence")
        else:
            if approval.get("decision") != "ELEVATE_TO_GOLD_STAR":
                errors.append("Stage 2 requires decision ELEVATE_TO_GOLD_STAR")
            if approval.get("owner") != OWNER:
                errors.append(f"Stage 2 approval owner must be {OWNER}")
            tested_sha = str(evidence.get("tested_commit_sha") or "")
            if not tested_sha or approval.get("tested_commit_sha") != tested_sha:
                errors.append("Stage 2 approval must bind the exact owner-retested commit")
            if not str(approval.get("timestamp") or "").strip():
                errors.append("Stage 2 approval timestamp required")
            if not str(approval.get("evidence_ref") or "").strip():
                errors.append("Stage 2 approval must reference owner retest evidence")

    elif target == "GOLD_STAR_ELEVATED":
        if evidence.get("stage2_authorized") is not True:
            errors.append("Gold Star elevation requires completed Stage 2 owner authorization")
        if evidence.get("registry_admission_passed") is not True:
            errors.append("Gold Star elevation requires registry admission pass")
        if evidence.get("owner_quality_adjudication_passed") is not True:
            errors.append("Gold Star elevation requires the owner's final quality adjudication")
        if evidence.get("runtime_authority_checks_passed") is not True:
            errors.append("Gold Star elevation requires runtime authority checks")

    return errors


def stage1_merge_is_independent_of_stage2() -> bool:
    """Contract assertion used by tests and workflow checks."""
    return ("STAGE1_VALIDATED", "STAGE1_MERGED") in _ALLOWED
