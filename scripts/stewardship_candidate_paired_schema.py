"""Common output-schema policy for isolated candidate matched-pair captures.

The treatment may request an auxiliary structured adjudication schema that the
control does not. For answer-quality comparison, both arms must use the same
visitor-answer output mode. Keep the requested schema fingerprint as diagnostic
metadata, but pass the shared text-mode setting to the provider in both arms.
This policy is evaluation-only and is never imported by production composition.
"""
from __future__ import annotations

from typing import Any


def apply_common_pair_schema(kwargs: dict[str, Any]) -> tuple[dict[str, Any], str | None]:
    """Return provider kwargs using the shared text-mode schema and requested fingerprint."""
    adjusted = dict(kwargs)
    requested_schema = adjusted.get("schema")
    adjusted["schema"] = None
    return adjusted, _schema_fingerprint(requested_schema)


def _schema_fingerprint(schema: Any) -> str | None:
    import hashlib
    import json

    if not isinstance(schema, dict):
        return None
    canonical = json.dumps(schema, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()
