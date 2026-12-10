#!/usr/bin/env python3
"""Fail-closed validator for artifact-bound two-stage owner approval evidence."""
import json
import re
import sys
from pathlib import Path

SHA = re.compile(r"^[0-9a-f]{40,64}$")
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}T.*$")


def validate(packet):
    errors = []
    if packet.get("protocol_version") != "1.0":
        errors.append("protocol_version must be 1.0")
    if not str(packet.get("change_id") or "").strip():
        errors.append("change_id is required")
    s1 = packet.get("stage1_change_approval")
    if not isinstance(s1, dict):
        errors.append("stage1_change_approval object is required")
        s1 = {}
    if s1.get("decision") != "APPROVE_CHANGE":
        errors.append("Stage 1 decision must be APPROVE_CHANGE")
    if not str(s1.get("owner") or "").strip():
        errors.append("Stage 1 owner identity is required")
    if not DATE.match(str(s1.get("timestamp") or "")):
        errors.append("Stage 1 timestamp must be ISO-8601")
    approved_sha = str(s1.get("approved_artifact_sha") or "").lower()
    if not SHA.match(approved_sha):
        errors.append("Stage 1 approved_artifact_sha must be a full git SHA")

    bake = packet.get("bake")
    if not isinstance(bake, dict):
        errors.append("bake object is required")
        bake = {}
    baked_sha = str(bake.get("application_sha") or "").lower()
    if not SHA.match(baked_sha):
        errors.append("bake.application_sha must be a full git SHA")
    if baked_sha != approved_sha:
        errors.append("baked application SHA must equal Stage 1 approved artifact SHA")
    for key in ("build_id", "environment", "visitor_query", "visitor_route", "evidence_ref"):
        if not str(bake.get(key) or "").strip():
            errors.append("bake.%s is required" % key)
    for key in ("registry_source_sha", "projection_sha"):
        value = str(bake.get(key) or "").lower()
        if value and not SHA.match(value):
            errors.append("bake.%s must be a full git SHA when supplied" % key)

    s2 = packet.get("stage2_outcome_acceptance")
    if not isinstance(s2, dict):
        errors.append("stage2_outcome_acceptance object is required")
        s2 = {}
    if s2.get("decision") != "ACCEPT_OUTCOME":
        errors.append("Stage 2 decision must be ACCEPT_OUTCOME")
    if not str(s2.get("owner") or "").strip():
        errors.append("Stage 2 owner identity is required")
    if not DATE.match(str(s2.get("timestamp") or "")):
        errors.append("Stage 2 timestamp must be ISO-8601")
    if s2.get("accepted_application_sha") != baked_sha:
        errors.append("Stage 2 accepted application SHA must match baked SHA")
    if s2.get("accepted_build_id") != bake.get("build_id"):
        errors.append("Stage 2 accepted build ID must match baked build ID")
    if s2.get("accepted_evidence_ref") != bake.get("evidence_ref"):
        errors.append("Stage 2 accepted evidence must match baked evidence")
    if not str(s2.get("outcome_notes") or "").strip():
        errors.append("Stage 2 outcome_notes are required")
    return errors


def main():
    if len(sys.argv) != 2:
        print("Usage: python scripts/validate_two_stage_approval.py <approval-packet.json>")
        return 2
    try:
        packet = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print("TWO-STAGE APPROVAL HOLD: %s" % exc)
        return 1
    if not isinstance(packet, dict):
        print("TWO-STAGE APPROVAL HOLD: packet must be a JSON object")
        return 1
    errors = validate(packet)
    if errors:
        print("TWO-STAGE APPROVAL HOLD:")
        for error in errors:
            print("- %s" % error)
        return 1
    print("TWO-STAGE APPROVAL EVIDENCE PASS; independent review, CI, registry and release gates remain separate")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
