#!/usr/bin/env python3
"""Read-only coverage summary for canonical Gold Star visitor evidence.

Reports evidence status only; never infers acceptance from another dimension,
copies approved answers, or changes registry/runtime authority.
"""
from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REGISTRY = ROOT / "docs" / "qa" / "gold_standard_registry.json"
MANIFEST = ROOT / "docs" / "qa" / "gold_star_visitor_evidence_manifest.json"
DIMENSIONS = ("live_api_replay", "deployed_primary_path", "browser_ui_observation")


def load(path: Path) -> dict:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"{path} must contain a JSON object")
    return value


def summarize(registry: dict, manifest: dict) -> dict:
    records = registry.get("records")
    entries = manifest.get("entries", [])
    if not isinstance(records, list) or not isinstance(entries, list):
        raise ValueError("registry.records and manifest.entries must be arrays")
    approved = [r for r in records if isinstance(r, dict)
                and r.get("status") == "USER_APPROVED_GOLD_STANDARD"]
    ids = [r.get("benchmark_id") for r in records if isinstance(r, dict)]
    if any(not isinstance(i, str) or not i.strip() for i in ids):
        raise ValueError("canonical records require benchmark_id")
    if len(ids) != len(set(ids)):
        raise ValueError("duplicate canonical benchmark_id")
    evidence = {}
    for entry in entries:
        if not isinstance(entry, dict) or not isinstance(entry.get("benchmark_id"), str):
            raise ValueError("manifest entries require benchmark_id")
        bid = entry["benchmark_id"]
        if bid in evidence:
            raise ValueError(f"duplicate evidence manifest benchmark_id: {bid}")
        if bid not in set(ids):
            raise ValueError(f"manifest references unknown benchmark_id: {bid}")
        evidence[bid] = entry

    def dimension_status(record: dict, dimension: str) -> str:
        item = evidence.get(record["benchmark_id"], {}).get(dimension)
        if item is None:
            return "MISSING"
        if not isinstance(item, dict) or item.get("status") not in {
            "VERIFIED", "PARTIAL", "MISSING", "NOT_APPLICABLE"
        }:
            raise ValueError(f"invalid {record['benchmark_id']}.{dimension} status")
        return item["status"]

    dimensions = {}
    for dim in DIMENSIONS:
        counts = Counter(dimension_status(r, dim) for r in approved)
        dimensions[dim] = {s: counts.get(s, 0) for s in
                           ("VERIFIED", "PARTIAL", "MISSING", "NOT_APPLICABLE")}
    approval = Counter(
        "VERIFIED" if r.get("explicit_user_elevation_approval") is True
        and str(r.get("elevation_approval_evidence") or "").strip()
        else "PARTIAL" if r.get("status") == "USER_APPROVED_GOLD_STANDARD"
        else "MISSING" for r in approved
    )
    registry_admission = Counter(r.get("status") for r in approved)
    groups = defaultdict(list)
    for r in approved:
        groups[str(r.get("subsystem") or "UNSPECIFIED")].append(r)
        groups["reasoning_family:" + str(r.get("reasoning_family") or "UNSPECIFIED")].append(r)
    grouped = {}
    for key, subset in sorted(groups.items()):
        grouped[key] = {
            "approved_records": len(subset),
            "dimensions": {
                dim: {status: sum(dimension_status(r, dim) == status for r in subset)
                      for status in ("VERIFIED", "PARTIAL", "MISSING", "NOT_APPLICABLE")}
                for dim in DIMENSIONS
            },
            "user_approval_verified": sum(
                r.get("explicit_user_elevation_approval") is True
                and bool(str(r.get("elevation_approval_evidence") or "").strip())
                for r in subset
            ),
        }
    return {
        "report_schema_version": "1.0.0",
        "report_type": "READ_ONLY_EVIDENCE_COVERAGE_NO_RUNTIME_AUTHORITY",
        "registry_status": registry.get("registry_status"),
        "canonical_record_count": len(records),
        "approved_gold_star_count": len(approved),
        "manifest_entry_count": len(entries),
        "dimensions": dimensions,
        "user_approval": {s: approval.get(s, 0) for s in ("VERIFIED", "PARTIAL", "MISSING")},
        "registry_admission": {"VERIFIED": registry_admission.get("USER_APPROVED_GOLD_STANDARD", 0)},
        "grouped_coverage": grouped,
        "authority_note": "Counts only explicitly recorded evidence states. Missing is not inferred, and one evidence dimension does not prove another. This report grants no runtime authority or Gold Star promotion.",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--registry", type=Path, default=REGISTRY)
    parser.add_argument("--manifest", type=Path, default=MANIFEST)
    parser.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    args = parser.parse_args()
    report = summarize(load(args.registry), load(args.manifest))
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        print(f"Approved Gold Stars: {report['approved_gold_star_count']} / {report['canonical_record_count']}")
        print(f"Manifest entries: {report['manifest_entry_count']}")
        for dim, counts in report["dimensions"].items():
            print(dim + ": " + ", ".join(f"{k}={v}" for k, v in counts.items()))
        print("Grouped coverage is available with --json.")
        print(report["authority_note"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
