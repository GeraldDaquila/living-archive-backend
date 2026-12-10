#!/usr/bin/env python3
"""Fail-closed authority metadata integrity for the runtime Gold Star registry."""
import json
from pathlib import Path

try:
    from scripts.gold_star_exact_query_contract import normalize_exact_query
except ModuleNotFoundError:
    from gold_star_exact_query_contract import normalize_exact_query

REGISTRY = Path(__file__).resolve().parents[1] / "docs/qa/gold_star_registry.json"


def normalize_query(value):
    return normalize_exact_query(value)


def validate_registry(registry):
    records = registry.get("records")
    if not isinstance(records, list):
        raise ValueError("records must be an array")
    by_id = {}
    exact_by_query = {}
    errors = []
    for record in records:
        rid = record.get("benchmark_id")
        if not rid or rid in by_id:
            errors.append(f"missing or duplicate benchmark_id: {rid!r}")
            continue
        by_id[rid] = record
        caps = record.get("gold_star_capabilities")
        if not isinstance(caps, dict):
            continue
        query = normalize_query(record.get("query"))
        if caps.get("exact_answer_authority") is True and caps.get("active_quality_contributor") is True and query:
            exact_by_query.setdefault(query, []).append(record)
        if record.get("status") == "SUPERSEDED_GOLD_STANDARD":
            for flag in ("exact_answer_authority", "active_quality_contributor", "deterministic_fallback_eligible"):
                if caps.get(flag) is not False:
                    errors.append(f"{rid}: superseded record must set {flag}=false")
    for query, authorities in exact_by_query.items():
        if len(authorities) > 1:
            ids = ", ".join(r["benchmark_id"] for r in authorities)
            errors.append(f"query has multiple exact-answer authorities: {query!r} -> {ids}")
    for record in records:
        successor_id = record.get("superseded_by")
        if successor_id:
            successor = by_id.get(successor_id)
            if not successor:
                errors.append(f"{record.get('benchmark_id')}: missing superseded_by record {successor_id}")
            elif record.get("superseded_by") and normalize_query(record.get("query")) != normalize_query(successor.get("query")):
                errors.append(f"{record.get('benchmark_id')}: exact supersession query does not match successor")
    if errors:
        raise ValueError("\n".join(errors))
    return {"records": len(records), "unique_ids": len(by_id), "exact_authority_queries": len(exact_by_query)}


if __name__ == "__main__":
    data = json.loads(REGISTRY.read_text(encoding="utf-8"))
    report = validate_registry(data)
    print("GOLD STAR AUTHORITY INTEGRITY PASS", json.dumps(report, sort_keys=True))
