#!/usr/bin/env python3
"""Validate exact-answer authority in the canonical Gold Star registry."""
import hashlib
import json
import re
from pathlib import Path

REGISTRY = Path(__file__).resolve().parents[1] / "docs/qa/gold_standard_registry.json"


def normalize_query(value):
    text = str(value or "").strip().casefold()
    return re.sub(r"\s+", " ", text).rstrip(" .?!").strip()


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
        if caps.get("exact_answer_authority") is True:
            # Superseded historical records are not current serving authorities.
            if record.get("status") != "SUPERSEDED_GOLD_STANDARD" and query and (
                caps.get("active_quality_contributor") is True
                or caps.get("exact_question_only_serving") is True
            ):
                exact_by_query.setdefault(query, []).append(record)
            if record.get("status") == "SUPERSEDED_GOLD_STANDARD" and caps.get("exact_question_only_serving") is True:
                errors.append(f"{rid}: superseded record must not enable exact-question-only serving")
            if caps.get("exact_question_only_serving") is True:
                answer = str(record.get("expected_response") or "")
                expected_hash = str(record.get("expected_response_hash") or "")
                # Strict owner-evidence and immutable-text checks apply to
                # records that declare a frozen response hash. This preserves
                # pre-existing legacy exact-only records while enforcing the
                # new seven owner-approved artifacts.
                if expected_hash:
                    if record.get("status") != "USER_APPROVED_GOLD_STANDARD":
                        errors.append(f"{rid}: exact-answer authority requires owner-approved Gold Star status")
                    if record.get("explicit_user_elevation_approval") is not True or not str(record.get("elevation_approval_evidence") or "").strip():
                        errors.append(f"{rid}: exact-answer authority requires explicit owner approval evidence")
                    if not query or not answer.strip():
                        errors.append(f"{rid}: exact-answer authority requires a non-empty exact query and response")
                    if (
                        not re.fullmatch(r"[0-9a-f]{64}", expected_hash)
                        or hashlib.sha256(answer.encode("utf-8")).hexdigest() != expected_hash
                    ):
                        errors.append(f"{rid}: exact response hash does not match frozen response text")
                if (
                    caps.get("active_quality_contributor") is True
                    or caps.get("deterministic_fallback_eligible") is True
                    or caps.get("bounded_same_theme_family_transfer") is True
                ):
                    errors.append(f"{rid}: exact-question-only authority cannot also grant transfer/fallback capabilities")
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
            elif normalize_query(record.get("query")) != normalize_query(successor.get("query")):
                errors.append(f"{record.get('benchmark_id')}: exact supersession query does not match successor")
    if errors:
        raise ValueError("\n".join(errors))
    return {"records": len(records), "unique_ids": len(by_id), "exact_authority_queries": len(exact_by_query)}


if __name__ == "__main__":
    data = json.loads(REGISTRY.read_text(encoding="utf-8"))
    report = validate_registry(data)
    print("GOLD STAR AUTHORITY INTEGRITY PASS", json.dumps(report, sort_keys=True))
