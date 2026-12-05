#!/usr/bin/env python3
"""Fail-closed structural validator for the USE offline suite manifest.

This validates inventory integrity and evidence-envelope shape/identity.
It does NOT authenticate GitHub Actions artifacts, prove commands ran, or
certify release readiness. PASS here means structural validation only.
"""
from __future__ import annotations

import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

VALID_STATES = {
    "PASS", "FAIL", "PENDING", "SKIPPED", "TIMEOUT", "MISSING_EVIDENCE",
    "NOT_RUN", "CONDITIONAL",
}


def validate_manifest(data: object) -> list[str]:
    errors: list[str] = []
    if not isinstance(data, dict):
        return ["manifest root must be an object"]
    if data.get("schema_version") != "1.0.0":
        errors.append("schema_version must be 1.0.0")
    suites = data.get("suites")
    if not isinstance(suites, list) or not suites:
        return errors + ["suites must be a non-empty array"]

    seen: set[str] = set()
    for i, suite in enumerate(suites):
        prefix = f"suites[{i}]"
        if not isinstance(suite, dict):
            errors.append(f"{prefix} must be an object")
            continue

        sid = suite.get("id")
        if not isinstance(sid, str) or not sid.strip():
            errors.append(f"{prefix}.id must be a non-empty string")
        elif sid in seen:
            errors.append(f"duplicate suite id: {sid}")
        else:
            seen.add(sid)

        for key in ("domain", "source_workflow", "scope", "evidence"):
            value = suite.get(key)
            if not isinstance(value, str) or not value.strip():
                errors.append(f"{prefix}.{key} must be a non-empty string")

        commands = suite.get("commands")
        if not isinstance(commands, list) or not commands or any(
            not isinstance(command, str) or not command.strip()
            for command in commands
        ):
            errors.append(f"{prefix}.commands must be a non-empty string array")
        else:
            placeholders = ("[workflow-listed", "[explicit test", "placeholder", "todo:", "tbd")
            if any(marker in command.lower() for command in commands for marker in placeholders):
                errors.append(f"{prefix}.commands must not contain placeholder instructions")
            if len(set(commands)) != len(commands):
                errors.append(f"{prefix}.commands must not contain duplicate command strings")

        timeout = suite.get("timeout_minutes")
        if isinstance(timeout, bool) or not isinstance(timeout, int) or timeout <= 0:
            errors.append(f"{prefix}.timeout_minutes must be a positive integer")

        scope_fields = ("mandatory_for_offline_pilot", "mandatory_for_full_offline_suite")
        declared_scope = False
        for field in scope_fields:
            if field not in suite:
                continue
            declared_scope = True
            if not isinstance(suite[field], bool):
                errors.append(f"{prefix}.{field} must be a boolean")
        if not declared_scope:
            errors.append(f"{prefix} must declare boolean mandatory scope")

        status = suite.get("status")
        if not isinstance(status, str) or not status.strip():
            errors.append(f"{prefix}.status must be explicit")

    rules = data.get("rules")
    if not isinstance(rules, dict) or rules.get("fail_closed") is not True:
        errors.append("rules.fail_closed must be literal true")
    return errors


def mandatory_suite_ids(data: object, scope: str = "offline_pilot") -> set[str]:
    """Return declared mandatory suite IDs for the requested gate scope."""
    if not isinstance(data, dict) or not isinstance(data.get("suites"), list):
        return set()
    fields = {
        "offline_pilot": "mandatory_for_offline_pilot",
        "full_offline_suite": "mandatory_for_full_offline_suite",
    }
    if scope not in fields:
        raise ValueError(f"unknown gate scope: {scope}")
    field = fields[scope]
    return {
        suite["id"]
        for suite in data["suites"]
        if isinstance(suite, dict)
        and suite.get(field) is True
        and isinstance(suite.get("id"), str)
    }


def aggregate(results: dict[str, str], mandatory_ids: set[str]) -> str:
    """Only PASS satisfies a mandatory suite; every other state fails closed."""
    for suite_id in mandatory_ids:
        if results.get(suite_id, "MISSING_EVIDENCE") != "PASS":
            return "FAIL_CLOSED"
    return "PASS"


def validate_evidence(
    data: object,
    evidence: object,
    expected_sha: str,
    scope: str = "offline_pilot",
) -> list[str]:
    """Validate envelope shape and candidate identity, not execution or origin."""
    errors: list[str] = []
    if (
        not isinstance(expected_sha, str)
        or len(expected_sha) != 40
        or any(char not in "0123456789abcdefABCDEF" for char in expected_sha)
    ):
        errors.append("expected_sha must be a full 40-character hexadecimal commit SHA")

    if not isinstance(evidence, dict):
        return errors + ["evidence root must be an object"]
    if evidence.get("candidate_sha") != expected_sha:
        errors.append("evidence candidate_sha does not match expected SHA")

    results = evidence.get("results")
    if not isinstance(results, dict):
        return errors + ["evidence.results must be an object keyed by suite ID"]
    if not isinstance(data, dict) or not isinstance(data.get("suites"), list):
        return errors + ["manifest must contain a suites array"]

    known = {
        suite.get("id")
        for suite in data["suites"]
        if isinstance(suite, dict) and isinstance(suite.get("id"), str)
    }
    unknown = set(results) - known
    if unknown:
        errors.append("evidence contains unknown suite IDs: " + ", ".join(sorted(unknown)))

    try:
        mandatory = mandatory_suite_ids(data, scope)
    except ValueError as exc:
        return errors + [str(exc)]

    if set(results) != mandatory:
        errors.append("evidence results inventory must exactly match mandatory suite inventory")

    for suite_id in sorted(mandatory):
        record: Any = results.get(suite_id)
        if not isinstance(record, dict):
            errors.append(f"{suite_id}: missing evidence record")
            continue
        if record.get("status") != "PASS":
            errors.append(f"{suite_id}: mandatory status is not PASS")
        if record.get("candidate_sha") != expected_sha:
            errors.append(f"{suite_id}: candidate SHA mismatch")
        manifest_suite = next(
            (suite for suite in data["suites"]
             if isinstance(suite, dict) and suite.get("id") == suite_id),
            None,
        )
        expected_commands = manifest_suite.get("commands") if isinstance(manifest_suite, dict) else None
        command_records = record.get("commands")
        if not isinstance(expected_commands, list) or not expected_commands:
            errors.append(f"{suite_id}: manifest command inventory missing")
        elif not isinstance(command_records, list) or len(command_records) != len(expected_commands):
            errors.append(f"{suite_id}: command evidence count does not match manifest")
        else:
            for index, (expected_command, command_record) in enumerate(zip(expected_commands, command_records)):
                if not isinstance(command_record, dict):
                    errors.append(f"{suite_id}: command evidence[{index}] must be an object")
                    continue
                if command_record.get("command") != expected_command:
                    errors.append(f"{suite_id}: command evidence[{index}] does not match manifest command")
                if command_record.get("status") != "PASS":
                    errors.append(f"{suite_id}: command evidence[{index}] status must be PASS")
                exit_code = command_record.get("exit_code")
                if isinstance(exit_code, bool) or not isinstance(exit_code, int) or exit_code != 0:
                    errors.append(f"{suite_id}: command evidence[{index}] exit code must be integer zero")
        run_id = record.get("run_id")
        if isinstance(run_id, bool) or not isinstance(run_id, (str, int)) or not str(run_id).strip():
            errors.append(f"{suite_id}: run_id missing or invalid")
        completed_at = record.get("completed_at")
        if not isinstance(completed_at, str) or not completed_at.strip():
            errors.append(f"{suite_id}: completed_at missing")
        else:
            try:
                parsed_completed_at = datetime.fromisoformat(
                    completed_at.replace("Z", "+00:00")
                )
                if parsed_completed_at.tzinfo is None:
                    errors.append(f"{suite_id}: completed_at must include timezone")
            except ValueError:
                errors.append(f"{suite_id}: completed_at must be ISO 8601")

    return errors


def main() -> int:
    path = Path(
        sys.argv[1] if len(sys.argv) > 1
        else "docs/engineering/use-offline-candidate-suite-manifest.v1.json"
    )
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"FAIL: cannot read valid manifest: {exc}")
        return 2

    errors = validate_manifest(data)
    if errors:
        for error in errors:
            print(f"FAIL: {error}")
        return 1

    print(f"PASS: manifest structure valid; {len(data['suites'])} suite records")
    print("LIMIT: this check does not authenticate workflow execution or artifact provenance")
    print("LIMIT: this check does not certify live release readiness")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
