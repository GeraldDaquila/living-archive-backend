"""Visitor-facing JSON trace redaction contract.

Pure helper: remove internal adjudication/provider traces while preserving
visitor-safe correlation, provenance, and build identity fields.
"""
from __future__ import annotations

import json
from typing import Any

INTERNAL_VISITOR_TRACE_FIELDS = (
    "_gold_star_adjudication_trace",
    "_gold_star_provider_candidate_matches_payload",
    "_gold_star_baseline_state",
    "_gold_star_baseline_version",
    "_gold_star_baseline_integrity_floor",
    "_gold_star_enrichment_integrity_floor",
    "_gold_star_baseline_preservation",
    "_gold_star_enrichment_admission",
    "_gold_star_final_candidate_floor",
    "provider_route_trace",
)


def sanitize_visitor_payload(payload: Any) -> Any:
    """Return a shallow copy of dict payload with internal trace keys removed."""
    if not isinstance(payload, dict):
        return payload
    safe = dict(payload)
    for field in INTERNAL_VISITOR_TRACE_FIELDS:
        safe.pop(field, None)
    return safe


def encode_visitor_json(payload: Any) -> bytes:
    """Serialize only the sanitized visitor payload to UTF-8 JSON bytes."""
    return json.dumps(
        sanitize_visitor_payload(payload),
        ensure_ascii=False,
        separators=(",", ":"),
    ).encode("utf-8")
