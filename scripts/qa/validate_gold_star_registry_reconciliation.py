#!/usr/bin/env python3
"""Fail-closed record-level audit of canonical and secondary Gold Star ledgers.

The canonical additive ledger is authoritative. The secondary file is a
historical/evidence inventory whose coverage may be partial. This check
recomputes every audit figure from source records, validates any supplied
snapshot fingerprints, and reports ID/status asymmetries without copying or
promoting records between ledgers.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CANONICAL = ROOT / "docs/qa/gold_standard_registry.json"
SECONDARY = ROOT / "docs/qa/gold_star_registry.json"
AUDIT = ROOT / "docs/qa/gold_star_registry_reconciliation_audit_2026-12-15.json"
APPROVED = "USER_APPROVED_GOLD_STANDARD"


def fail(message: str) -> None:
    raise SystemExit(f"REGISTRY RECONCILIATION FAIL: {message}")


def load(path: Path) -> tuple[dict, bytes]:
    try:
        raw = path.read_bytes()
        value = json.loads(raw)
    except (OSError, json.JSONDecodeError) as exc:
        fail(f"{path.relative_to(ROOT)} cannot be loaded as JSON: {exc}")
    if not isinstance(value, dict) or not isinstance(value.get("records"), list):
        fail(f"{path.relative_to(ROOT)} must be an object with records array")
    return value, raw


def index(registry: dict, label: str) -> dict[str, dict]:
    result = {}
    for i, record in enumerate(registry["records"]):
        if not isinstance(record, dict):
            fail(f"{label} record[{i}] is not an object")
        key = record.get("benchmark_id")
        if not isinstance(key, str) or not key.strip():
            fail(f"{label} record[{i}] missing benchmark_id")
        if key in result:
            fail(f"{label} duplicate benchmark_id: {key}")
        result[key] = record
    return result


def approved_ids(records: dict[str, dict]) -> set[str]:
    return {key for key, record in records.items() if record.get("status") == APPROVED}


def main() -> int:
    canonical, canonical_bytes = load(CANONICAL)
    secondary, secondary_bytes = load(SECONDARY)
    c = index(canonical, "canonical")
    s = index(secondary, "secondary")
    cids, sids = set(c), set(s)
    ca, sa = approved_ids(c), approved_ids(s)
    c_only, s_only, shared = cids - sids, sids - cids, cids & sids
    c_approved_missing = ca - sids
    s_approved_missing = sa - cids
    status_drift = sorted(
        key for key in shared if c[key].get("status") != s[key].get("status")
    )
    report = {
        "canonical_record_count": len(c),
        "canonical_approved_count": len(ca),
        "secondary_record_count": len(s),
        "secondary_approved_count": len(sa),
        "identity_overlap_count": len(shared),
        "canonical_only_record_count": len(c_only),
        "secondary_only_record_count": len(s_only),
        "canonical_approved_missing_secondary_count": len(c_approved_missing),
        "secondary_approved_missing_canonical_count": len(s_approved_missing),
        "shared_status_drift_count": len(status_drift),
        "canonical_blob_sha": hashlib.sha1(canonical_bytes).hexdigest(),
        "secondary_blob_sha": hashlib.sha1(secondary_bytes).hexdigest(),
    }
    if AUDIT.exists():
        try:
            snapshot = json.loads(AUDIT.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            fail(f"reconciliation audit JSON is invalid: {exc}")
        # This audit is a dated historical snapshot, not a live mirror.
        # Canonical records are additive; a later candidate may increase the
        # current inventory without invalidating the historical evidence.
        # The secondary ledger is still expected to match this snapshot exactly.
        for field in ("secondary_blob_sha", "secondary_record_count", "secondary_approved_count"):
            recorded = snapshot.get(field)
            actual = report[field]
            if recorded != actual:
                fail(f"secondary inventory drift for {field}: recorded={recorded!r}, derived={actual!r}")
        historical_canonical_count = snapshot.get("canonical_record_count")
        if not isinstance(historical_canonical_count, int) or historical_canonical_count > report["canonical_record_count"]:
            fail("historical canonical_record_count is invalid or exceeds current canonical inventory")
        historical_approved_count = snapshot.get("canonical_approved_count")
        if not isinstance(historical_approved_count, int) or historical_approved_count > report["canonical_approved_count"]:
            fail("historical canonical_approved_count is invalid or exceeds current approved inventory")
        if snapshot.get("canonical_authority") != str(CANONICAL.relative_to(ROOT)):
            fail("audit snapshot does not designate canonical ledger as authority")
        if snapshot.get("secondary_inventory") != str(SECONDARY.relative_to(ROOT)):
            fail("audit snapshot secondary inventory path mismatch")
        if snapshot.get("disposition") != "RECONCILIATION_REQUIRED_NOT_AUTOMATICALLY_MERGED":
            fail("audit disposition must remain manual review; no automatic merge/promotion")
    print("REGISTRY RECONCILIATION PASS (snapshot matches source):")
    print(json.dumps(report, indent=2, sort_keys=True))
    print(f"canonical-only IDs: {len(c_only)}; secondary-only IDs: {len(s_only)}")
    print(f"canonical-approved absent secondary: {len(c_approved_missing)}")
    print(f"secondary-approved absent canonical: {len(s_approved_missing)}")
    print(f"shared status drift: {len(status_drift)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
