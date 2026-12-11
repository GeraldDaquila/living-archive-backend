#!/usr/bin/env python3
"""Fail-closed admission check for newly approved Gold Star registry records."""
import json
import subprocess
import sys
from pathlib import Path

APPROVED = "USER_APPROVED_GOLD_STANDARD"

def record_map(registry):
    records = registry.get("records", registry) if isinstance(registry, dict) else registry
    if not isinstance(records, list):
        raise ValueError("registry records must be a list")
    mapped = {}
    for record in records:
        if not isinstance(record, dict) or not record.get("benchmark_id"):
            raise ValueError("every registry record must be an object with benchmark_id")
        key = str(record["benchmark_id"])
        if key in mapped:
            raise ValueError(f"duplicate benchmark_id: {key}")
        mapped[key] = record
    return mapped

def candidates(base, head):
    old, new = record_map(base), record_map(head)
    return sorted(key for key, item in new.items()
                  if item.get("status") == APPROVED
                  and old.get(key, {}).get("status") != APPROVED)

def check(base, head, packet_dir):
    admitted = candidates(base, head)
    for candidate in admitted:
        packet = Path(packet_dir) / (candidate + ".json")
        if not packet.is_file():
            raise ValueError(f"APPROVAL HOLD: newly approved candidate {candidate} requires {packet}")
        data = json.loads(packet.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise ValueError(f"APPROVAL HOLD: packet for {candidate} must be a JSON object")
        if data.get("change_id") != candidate:
            raise ValueError(f"APPROVAL HOLD: packet change_id must equal benchmark_id {candidate}")
        bake = data.get("bake")
        if not isinstance(bake, dict):
            raise ValueError(f"APPROVAL HOLD: packet bake section for {candidate} must be an object")
        expected_query = str(record_map(head)[candidate].get("query") or "").strip()
        packet_query = str(bake.get("visitor_query") or "").strip()
        if not expected_query or packet_query != expected_query:
            raise ValueError(f"APPROVAL HOLD: packet bake.visitor_query must exactly match registry query for {candidate}")
        result = subprocess.run([sys.executable, "scripts/validate_two_stage_approval.py", str(packet)])
        if result.returncode:
            raise ValueError(f"APPROVAL HOLD: invalid two-stage packet for {candidate}")
    return admitted

def main():
    if len(sys.argv) != 4:
        print("Usage: check_gold_star_candidate_packets.py BASE_REGISTRY HEAD_REGISTRY PACKET_DIR")
        return 2
    try:
        base = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
        head = json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))
        admitted = check(base, head, sys.argv[3])
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        print(str(exc), file=sys.stderr)
        return 1
    if not admitted:
        print("No newly approved records detected; existing approval and other gates still apply.")
    else:
        print("Two-stage owner approval packets PASS for: " + ", ".join(admitted))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
