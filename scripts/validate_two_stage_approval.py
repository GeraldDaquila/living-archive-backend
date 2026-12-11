#!/usr/bin/env python3
"""Fail-closed validator for artifact-bound two-stage owner approval packets."""
import json
import re
import sys
from datetime import datetime
from pathlib import Path

SHA = re.compile(r"^[0-9a-f]{40,64}$")
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}T.*$")


def valid_timestamp(value):
    if not DATE.match(str(value or "")):
        return False
    try:
        datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        return True
    except ValueError:
        return False


def validate(p):
    errors = []
    if not isinstance(p, dict):
        return ["packet must be object"]
    for field in ("stage1_change_approval", "bake", "stage2_outcome_acceptance"):
        if not isinstance(p.get(field), dict):
            errors.append(f"{field} must be object")
    if errors:
        return errors
    if p.get("protocol_version") != "1.0":
        errors.append("protocol_version must be 1.0")
    if not str(p.get("change_id") or "").strip():
        errors.append("change_id required")
    s1 = p.get("stage1_change_approval") or {}
    bake = p.get("bake") or {}
    s2 = p.get("stage2_outcome_acceptance") or {}
    if s1.get("decision") != "APPROVE_CHANGE":
        errors.append("Stage 1 decision must APPROVE_CHANGE")
    if not s1.get("owner"):
        errors.append("Stage 1 owner required")
    if not valid_timestamp(s1.get("timestamp")):
        errors.append("Stage 1 timestamp must be valid ISO-8601")
    approved_sha = str(s1.get("approved_artifact_sha") or "").lower()
    if not SHA.fullmatch(approved_sha):
        errors.append("Stage 1 approved artifact SHA must be full git SHA")
    application_sha = str(bake.get("application_sha") or "").lower()
    if not SHA.fullmatch(application_sha):
        errors.append("bake application SHA must be full git SHA")
    if application_sha != approved_sha:
        errors.append("baked SHA must equal Stage 1 approved SHA")
    for field in ("build_id", "environment", "visitor_query", "visitor_route", "evidence_ref"):
        if not str(bake.get(field) or "").strip():
            errors.append(f"bake.{field} required")
    # Registry and runtime projection identity are mandatory: Stage 2 cannot
    # approve an unpinned or ambiguously identified candidate.
    for field in ("registry_source_sha", "projection_sha"):
        value = str(bake.get(field) or "").lower()
        if not SHA.fullmatch(value):
            errors.append(f"bake.{field} must be present and a full git SHA")
    if s2.get("decision") != "ACCEPT_OUTCOME":
        errors.append("Stage 2 decision must ACCEPT_OUTCOME")
    if not s2.get("owner"):
        errors.append("Stage 2 owner required")
    elif s2.get("owner") != s1.get("owner"):
        errors.append("Stage 2 owner must match Stage 1 approving owner")
    if not valid_timestamp(s2.get("timestamp")):
        errors.append("Stage 2 timestamp must be valid ISO-8601")
    if s2.get("accepted_application_sha") != application_sha:
        errors.append("Stage 2 SHA must match baked SHA")
    if s2.get("accepted_build_id") != bake.get("build_id"):
        errors.append("Stage 2 build ID must match bake")
    if s2.get("accepted_evidence_ref") != bake.get("evidence_ref"):
        errors.append("Stage 2 evidence must match bake")
    for packet_field, bake_field in (
        ("accepted_environment", "environment"),
        ("accepted_visitor_query", "visitor_query"),
        ("accepted_visitor_route", "visitor_route"),
        ("accepted_registry_source_sha", "registry_source_sha"),
        ("accepted_projection_sha", "projection_sha"),
    ):
        if s2.get(packet_field) != bake.get(bake_field):
            errors.append(f"Stage 2 {packet_field} must match bake.{bake_field}")
    if not str(s2.get("outcome_notes") or "").strip():
        errors.append("Stage 2 outcome notes required")
    return errors


def main():
    if len(sys.argv) != 2:
        print("Usage: validate_two_stage_approval.py packet.json")
        return 2
    try:
        packet = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"APPROVAL HOLD: {exc}")
        return 1
    if not isinstance(packet, dict):
        print("APPROVAL HOLD: packet must be object")
        return 1
    errors = validate(packet)
    if errors:
        print("TWO-STAGE APPROVAL HOLD:\\n- " + "\\n- ".join(errors))
        return 1
    print("TWO-STAGE APPROVAL EVIDENCE PASS; independent review, CI, registry and release gates remain separate")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
