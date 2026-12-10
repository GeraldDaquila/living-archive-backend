#!/usr/bin/env python3
"""Deterministically project the canonical Gold Star registry into runtime QA data.

The canonical registry is the only editable authority. The runtime registry is
an exact JSON projection; this script never reconciles or edits source records.
"""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "docs/qa/gold_standard_registry.json"
PROJECTION = ROOT / "docs/qa/gold_star_registry.json"


def serialized(payload):
    return json.dumps(payload, ensure_ascii=False, indent=2) + "\\n"


def project(check=False):
    payload = json.loads(SOURCE.read_text(encoding="utf-8"))
    if not isinstance(payload, dict) or not isinstance(payload.get("records"), list):
        raise SystemExit("Canonical registry must be an object with a records array.")
    output = serialized(payload)
    if check:
        if not PROJECTION.exists() or PROJECTION.read_text(encoding="utf-8") != output:
            raise SystemExit(
                "Runtime Gold Star registry drift: regenerate with "
                "python scripts/generate_gold_star_runtime_projection.py"
            )
        print("Gold Star runtime projection is in sync.")
        return
    PROJECTION.write_text(output, encoding="utf-8")
    print(f"Projected {len(payload['records'])} canonical records to {PROJECTION.relative_to(ROOT)}.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true", help="Fail if generated projection differs.")
    project(parser.parse_args().check)
