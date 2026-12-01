#!/usr/bin/env python3
"""Read-only, ID-first lookup for canonical Gold Star visitor evidence.

The canonical registry remains authoritative. This utility creates no authority,
does not infer live acceptance, and never upgrades reconstruction or fixture
evidence into a historical live observation.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import unicodedata
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_REGISTRY = ROOT / "docs" / "qa" / "gold_standard_registry.json"
DEFAULT_MANIFEST = ROOT / "docs" / "qa" / "gold_star_visitor_evidence_manifest.json"
VALID_STATES = {"VERIFIED", "PARTIAL", "MISSING", "NOT_APPLICABLE"}
DIMENSIONS = (
    "live_api_replay",
    "deployed_primary_path",
    "browser_ui_observation",
)


def sha256_text(value: str | None) -> str | None:
    if value is None:
        return None
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def normalize_question(value: str) -> str:
    """Normalize for discovery only; never use this value as the stored query."""
    text = unicodedata.normalize("NFKC", value)
    text = text.translate(str.maketrans({
        "‐": "-", "‑": "-", "‒": "-", "–": "-", "—": "-", "−": "-",
        "‘": "'", "’": "'", "ʼ": "'", "＇": "'",
        "“": '"', "”": '"',
    }))
    return re.sub(r"\s+", " ", text).strip().casefold()


def _load_json(path: Path, label: str) -> dict:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"cannot read {label} at {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise ValueError(f"{label} must be a JSON object")
    return value


def _manifest_entries(manifest: dict) -> dict[str, dict]:
    entries = manifest.get("entries", [])
    if not isinstance(entries, list):
        raise ValueError("manifest entries must be an array")
    indexed: dict[str, dict] = {}
    for entry in entries:
        if not isinstance(entry, dict):
            raise ValueError("every manifest entry must be an object")
        benchmark_id = str(entry.get("benchmark_id") or "").strip()
        if not benchmark_id:
            raise ValueError("manifest entry is missing benchmark_id")
        if benchmark_id in indexed:
            raise ValueError(f"duplicate evidence manifest benchmark_id: {benchmark_id}")
        for dimension in DIMENSIONS:
            item = entry.get(dimension)
            if item is None:
                continue
            if not isinstance(item, dict):
                raise ValueError(f"{benchmark_id}.{dimension} must be an object")
            state = item.get("status")
            if state not in VALID_STATES:
                raise ValueError(f"{benchmark_id}.{dimension} has invalid status {state!r}")
            refs = item.get("evidence_refs", [])
            if not isinstance(refs, list) or any(not isinstance(ref, str) or not ref.strip() for ref in refs):
                raise ValueError(f"{benchmark_id}.{dimension}.evidence_refs must be non-empty strings")
            if state == "VERIFIED" and not refs:
                raise ValueError(f"{benchmark_id}.{dimension}: VERIFIED requires evidence_refs")
            if state == "VERIFIED" and dimension == "live_api_replay":
                required = ("captured_at_utc", "request_id", "application_commit", "deployment_id", "response_sha256")
                missing = [key for key in required if not str(item.get(key) or "").strip()]
                if missing:
                    raise ValueError(f"{benchmark_id}.live_api_replay missing {', '.join(missing)}")
            if state == "VERIFIED" and dimension == "deployed_primary_path":
                required = ("application_commit", "deployment_id")
                missing = [key for key in required if not str(item.get(key) or "").strip()]
                if missing:
                    raise ValueError(f"{benchmark_id}.deployed_primary_path missing {', '.join(missing)}")
            if state == "VERIFIED" and dimension == "browser_ui_observation":
                required = ("observed_at_utc", "screenshot_sha256")
                missing = [key for key in required if not str(item.get(key) or "").strip()]
                if missing:
                    raise ValueError(f"{benchmark_id}.browser_ui_observation missing {', '.join(missing)}")
        indexed[benchmark_id] = entry
    return indexed


def build_index(registry: dict, registry_bytes: bytes, manifest: dict | None = None,
                registry_revision: str | None = None) -> dict:
    records = registry.get("records")
    if not isinstance(records, list):
        raise ValueError("canonical registry records must be an array")
    by_id: dict[str, dict] = {}
    for record in records:
        if not isinstance(record, dict):
            raise ValueError("every canonical registry record must be an object")
        benchmark_id = str(record.get("benchmark_id") or "").strip()
        if not benchmark_id:
            raise ValueError("canonical registry contains a record without benchmark_id")
        if benchmark_id in by_id:
            raise ValueError(f"duplicate canonical benchmark_id: {benchmark_id}")
        by_id[benchmark_id] = record

    evidence = _manifest_entries(manifest or {"entries": []})
    unknown = sorted(set(evidence) - set(by_id))
    if unknown:
        raise ValueError("evidence manifest references unknown benchmark_id(s): " + ", ".join(unknown))

    items = []
    for benchmark_id in sorted(by_id):
        record = by_id[benchmark_id]
        provenance = record.get("provenance") if isinstance(record.get("provenance"), dict) else {}
        entry = evidence.get(benchmark_id, {})
        query = record.get("query") if isinstance(record.get("query"), str) else None
        answer = record.get("expected_response") if isinstance(record.get("expected_response"), str) else None
        approved = record.get("status") == "USER_APPROVED_GOLD_STANDARD"
        explicit_approval = (
            record.get("explicit_user_elevation_approval") is True
            and bool(str(record.get("elevation_approval_evidence") or "").strip())
        )
        approval_state = "VERIFIED" if explicit_approval else (
            "PARTIAL" if approved else "MISSING"
        )
        registry_state = "VERIFIED" if approved else "PARTIAL" if record.get("status") else "MISSING"

        dimensions = {}
        for dimension in DIMENSIONS:
            supplied = entry.get(dimension)
            if supplied is None:
                dimensions[dimension] = {"status": "MISSING", "evidence_refs": []}
            else:
                dimensions[dimension] = {
                    key: value for key, value in supplied.items()
                }
        dimensions["user_approval"] = {
            "status": approval_state,
            "evidence_refs": (
                [str(record.get("elevation_approval_evidence"))]
                if explicit_approval else []
            ),
        }
        dimensions["registry_admission"] = {
            "status": registry_state,
            "registry_status": record.get("status"),
        }
        items.append({
            "benchmark_id": benchmark_id,
            "gold_star_number": record.get("gold_star_number"),
            "numbering_status": record.get("numbering_status"),
            "registry_status": record.get("status"),
            "subsystem": record.get("subsystem"),
            "reasoning_family": record.get("reasoning_family"),
            "query": query,
            "query_sha256": sha256_text(query),
            "expected_response": answer,
            "expected_response_sha256": sha256_text(answer),
            "canonical_answer_status": "APPROVED" if approved and answer else "NOT_APPROVED" if record.get("expected_response") else "MISSING",
            "provenance": provenance,
            "acceptance": dimensions,
            "freeze_policy": record.get("freeze_policy"),
        })

    return {
        "index_schema_version": "1.0.0",
        "registry_id": registry.get("registry_id"),
        "registry_schema_version": registry.get("schema_version"),
        "registry_status": registry.get("registry_status"),
        "registry_path": "docs/qa/gold_standard_registry.json",
        "registry_revision": registry_revision,
        "registry_sha256": hashlib.sha256(registry_bytes).hexdigest(),
        "record_count": len(items),
        "duplicate_ids": [],
        "records": items,
        "authority_note": (
            "Read-only discovery index. Registry admission, user approval, live API replay, "
            "deployed-primary-path verification, and browser/UI observation are separate "
            "evidence dimensions. Missing evidence remains missing; no dimension grants "
            "runtime authority or Gold Star promotion."
        ),
    }


def list_approved(index: dict) -> list[dict]:
    """Return every approved Gold Star with its exact question and immutable ID."""
    return [item for item in index["records"]
            if item["registry_status"] == "USER_APPROVED_GOLD_STANDARD"]


def lookup(index: dict, benchmark_id: str | None = None,
           query: str | None = None, contains: str | None = None) -> list[dict]:
    records = index["records"]
    if benchmark_id:
        matches = [item for item in records if item["benchmark_id"] == benchmark_id]
        if len(matches) > 1:
            raise ValueError(f"ambiguous benchmark_id: {benchmark_id}")
        return matches
    if query is not None:
        needle = normalize_question(query)
        return [item for item in records if item["query"] is not None
                and normalize_question(item["query"]) == needle]
    if contains is not None:
        needle = normalize_question(contains)
        if not needle:
            raise ValueError("--contains must not be empty")
        return [item for item in records if item["query"] is not None
                and needle in normalize_question(item["query"])]
    raise ValueError("provide --benchmark-id, --query, or --contains")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--registry", type=Path, default=DEFAULT_REGISTRY)
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--registry-revision", default=None)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--benchmark-id")
    group.add_argument("--query", help="Exact normalized query lookup; stored text is returned unchanged")
    group.add_argument("--contains", help="Substring discovery; may return multiple records")
    group.add_argument("--list-summary", action="store_true", help="Report inventory and evidence gaps")
    group.add_argument("--list-approved", action="store_true", help="List every approved Gold Star ID and exact question")
    parser.add_argument("--json", action="store_true", help="Emit full machine-readable records")
    args = parser.parse_args()

    try:
        registry_bytes = args.registry.read_bytes()
        registry = json.loads(registry_bytes.decode("utf-8"))
        manifest = _load_json(args.manifest, "evidence manifest") if args.manifest.exists() else {"entries": []}
        index = build_index(registry, registry_bytes, manifest, args.registry_revision)
        if args.list_approved:
            records = list_approved(index)
            if args.json:
                print(json.dumps({\n                    "registry_revision": index["registry_revision"],\n                    "registry_sha256": index["registry_sha256"],\n                    "approved_count": len(records),\n                    "records": records,\n                }, ensure_ascii=False, indent=2))
            else:
                for item in records:
                    print(json.dumps({
                        "benchmark_id": item["benchmark_id"],
                        "gold_star_number": item["gold_star_number"],
                        "reasoning_family": item["reasoning_family"],
                        "query": item["query"],
                        "query_sha256": item["query_sha256"],
                    }, ensure_ascii=False))
            return 0
        if args.list_summary:
            records = index["records"]
            summary = {
                "registry_revision": index["registry_revision"],
                "registry_sha256": index["registry_sha256"],
                "record_count": index["record_count"],
                "approved_count": sum(r["registry_status"] == "USER_APPROVED_GOLD_STANDARD" for r in records),
                "missing_live_api_replay": sum(r["acceptance"]["live_api_replay"]["status"] == "MISSING" for r in records),
                "missing_primary_path_verification": sum(r["acceptance"]["deployed_primary_path"]["status"] == "MISSING" for r in records),
                "missing_browser_ui_observation": sum(r["acceptance"]["browser_ui_observation"]["status"] == "MISSING" for r in records),
                "missing_explicit_user_approval_evidence": sum(r["acceptance"]["user_approval"]["status"] != "VERIFIED" for r in records if r["registry_status"] == "USER_APPROVED_GOLD_STANDARD"),
            }
            print(json.dumps(summary, ensure_ascii=False, indent=2))
            return 0
        matches = lookup(index, args.benchmark_id, args.query, args.contains)
        if not matches:
            print(json.dumps({"match_count": 0, "status": "NOT_FOUND"}, indent=2))
            return 1
        if args.json:
            print(json.dumps({"match_count": len(matches), "records": matches}, ensure_ascii=False, indent=2))
        else:
            for item in matches:
                compact = {
                    key: item.get(key) for key in (
                        "benchmark_id", "gold_star_number", "registry_status", "query", "expected_response",
                        "query_sha256", "expected_response_sha256", "canonical_answer_status",
                        "provenance", "acceptance",
                    )
                }
                print(json.dumps(compact, ensure_ascii=False, indent=2))
            if len(matches) > 1:
                print(f"AMBIGUOUS_DISCOVERY: {len(matches)} records matched; select an exact benchmark_id.", file=sys.stderr)
        return 0
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
        print(f"GOLD STAR EVIDENCE LOOKUP FAILED: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
