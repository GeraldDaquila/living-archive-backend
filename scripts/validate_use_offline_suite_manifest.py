#!/usr/bin/env python3
"""Fail-closed structural validator for the USE offline suite manifest.

This validates inventory integrity and result-state semantics; it does not run
suites, authenticate workflow artifacts, or certify release readiness.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

VALID_STATES = {
    "PASS", "FAIL", "PENDING", "SKIPPED", "TIMEOUT", "MISSING_EVIDENCE",
    "NOT_RUN", "CONDITIONAL",
}
BLOCKING_STATES = {
    "FAIL", "PENDING", "SKIPPED", "TIMEOUT", "MISSING_EVIDENCE", "NOT_RUN",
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
            if not isinstance(suite.get(key), str) or not suite[key].strip():
                errors.append(f"{prefix}.{key} must be a non-empty string")
        commands = suite.get("commands")
        if not isinstance(commands, list) or not commands or any(
            not isinstance(c, str) or not c.strip() for c in commands
        ):
            errors.append(f"{prefix}.commands must be a non-empty string array")
        timeout = suite.get("timeout_minutes")
        if not isinstance(timeout, int) or timeout <= 0:
            errors.append(f"{prefix}.timeout_minutes must be a positive integer")
        if not any(k in suite for k in ("mandatory_for_offline_pilot", "mandatory_for_full_offline_suite")):
            errors.append(f"{prefix} must declare mandatory scope")
        status = suite.get("status")
        if not isinstance(status, str) or not status.strip():
            errors.append(f"{prefix}.status must be explicit")
    rules = data.get("rules")
    if not isinstance(rules, dict) or not rules.get("fail_closed"):
        errors.append("rules.fail_closed must be defined")
    return errors


def aggregate(results: dict[str, str], mandatory_ids: set[str]) -> str:
    """Only PASS satisfies a mandatory suite; absent and unknown states fail closed."""
    for suite_id in mandatory_ids:
        state = results.get(suite_id, "MISSING_EVIDENCE")
        if state not in VALID_STATES or state != "PASS":
            return "FAIL_CLOSED"
    return "PASS"


def main() -> int:
    path = Path(sys.argv[1] if len(sys.argv) > 1 else
                "docs/engineering/use-offline-candidate-suite-manifest.v1.json")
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
    print("NOTE: structural validation only; not execution or release certification")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
