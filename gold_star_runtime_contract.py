"""Canonical registry-to-runtime candidate contract for Gold Star transfer.

This module is the shared enforcement seam between the approved registry and
visitor-facing structural guidance. It does not grant answer authority,
semantic application credit, or deterministic fallback permission.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Mapping, Sequence

from gold_star_quality_admission import gold_star_quality_admitted

REGISTRY_PATH = Path(__file__).resolve().parent / "docs" / "qa" / "gold_standard_registry.json"
REVIEW_PATH = Path(__file__).resolve().parent / "docs" / "qa" / "gold_star_qualitative_transfer_review.json"
MAX_RUNTIME_CANDIDATES = 4


class GoldStarRuntimeContractError(RuntimeError):
    """Raised when runtime candidate data diverges from canonical authority."""


def _load_authority() -> tuple[dict[str, Mapping[str, Any]], dict[str, Mapping[str, Any]]]:
    try:
        registry = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
        review = json.loads(REVIEW_PATH.read_text(encoding="utf-8"))
    except (OSError, ValueError, TypeError) as exc:
        raise GoldStarRuntimeContractError("Canonical Gold Star authority could not be loaded.") from exc
    records = registry.get("records") if isinstance(registry, Mapping) else None
    entries = review.get("entries") if isinstance(review, Mapping) else None
    if not isinstance(records, list) or not isinstance(entries, list):
        raise GoldStarRuntimeContractError("Canonical Gold Star authority has an invalid top-level schema.")
    record_index: dict[str, Mapping[str, Any]] = {}
    for record in records:
        if not isinstance(record, Mapping):
            continue
        benchmark_id = str(record.get("benchmark_id") or "").strip()
        if benchmark_id:
            if benchmark_id in record_index:
                raise GoldStarRuntimeContractError(f"Duplicate canonical benchmark identity: {benchmark_id}")
            record_index[benchmark_id] = record
    review_index: dict[str, Mapping[str, Any]] = {}
    for entry in entries:
        if not isinstance(entry, Mapping):
            raise GoldStarRuntimeContractError("Qualitative transfer review contains a non-object entry.")
        benchmark_id = str(entry.get("benchmark_id") or "").strip()
        if not benchmark_id or benchmark_id in review_index:
            raise GoldStarRuntimeContractError("Qualitative transfer review contains a missing or duplicate identity.")
        review_index[benchmark_id] = entry
    return record_index, review_index


def validate_runtime_candidate_set(candidates: Any) -> dict[str, Any]:
    """Validate a retrieved candidate set against canonical identity and permissions.

    All candidates must be unique, quality-admitted, explicitly runtime-transfer
    authorized, and carry the canonical family/theme/query/boundary identity.
    Candidate text remains structural guidance only; no answer or doorway
    authority is inferred from retrieval.
    """
    if not isinstance(candidates, Sequence) or isinstance(candidates, (str, bytes)):
        raise GoldStarRuntimeContractError("Runtime candidate set must be a sequence.")
    items = list(candidates)
    if not items:
        return {"status": "not_applicable", "candidate_ids": [], "candidate_count": 0}
    if len(items) > MAX_RUNTIME_CANDIDATES:
        raise GoldStarRuntimeContractError("Runtime candidate set exceeds the shared candidate limit.")
    records, reviews = _load_authority()
    canonical_index = {benchmark_id: [record] for benchmark_id, record in records.items()}
    seen: set[str] = set()
    accepted: list[str] = []
    for item in items:
        if not isinstance(item, Mapping):
            raise GoldStarRuntimeContractError("Runtime candidate is not an object.")
        benchmark_id = str(item.get("benchmark_id") or "").strip()
        if not benchmark_id or benchmark_id in seen:
            raise GoldStarRuntimeContractError("Runtime candidate identity is missing or duplicated.")
        seen.add(benchmark_id)
        record = records.get(benchmark_id)
        if record is None:
            raise GoldStarRuntimeContractError(f"Runtime candidate is absent from canonical registry: {benchmark_id}")
        if record.get("status") != "USER_APPROVED_GOLD_STANDARD" or not gold_star_quality_admitted(
            record, canonical_index
        ):
            raise GoldStarRuntimeContractError(f"Runtime candidate is not quality-admitted: {benchmark_id}")
        if record.get("runtime_transfer") is not True:
            raise GoldStarRuntimeContractError(f"Runtime candidate lacks cross-question transfer permission: {benchmark_id}")
        review = reviews.get(benchmark_id, {})
        capabilities = record.get("gold_star_capabilities") if isinstance(record.get("gold_star_capabilities"), Mapping) else {}
        family = str(review.get("reasoning_family") or capabilities.get("reasoning_family") or record.get("reasoning_family") or "").strip()
        boundary = str(review.get("abstention_boundary") or capabilities.get("abstention_boundary") or record.get("abstention_boundary") or "").strip()
        if boundary:
            legacy_boundary_parts = re.split(r"(?<=[.!?])\\s+", boundary)
            boundary = " ".join(
                part.strip() for part in legacy_boundary_parts
                if part.strip() and not re.search(
                    r"exact (?:normalized )?question only|no (?:cross-question )?runtime/adaptive transfer is "
                    r"(?:approved|authorized)|no active quality contribution|do not apply this answer or its reasoning to another question",
                    part, re.IGNORECASE,
                )
            ).strip()
        if not family or not boundary:
            raise GoldStarRuntimeContractError(f"Canonical transfer metadata is incomplete: {benchmark_id}")
        for field, expected in (
            ("query", str(record.get("query") or "").strip()),
            ("known_theme", str(record.get("known_theme") or "").strip()),
            ("reasoning_family", family),
            ("abstention_boundary", boundary),
        ):
            if not expected or str(item.get(field) or "").strip() != expected:
                raise GoldStarRuntimeContractError(
                    f"Runtime candidate {benchmark_id} diverges from canonical {field}."
                )
        if item.get("runtime_transfer") is not True:
            raise GoldStarRuntimeContractError(f"Runtime candidate {benchmark_id} does not carry its transfer permission.")
        if not str(item.get("transferable_discipline") or "").strip():
            raise GoldStarRuntimeContractError(f"Runtime candidate {benchmark_id} has no transferable discipline.")
        if not str(item.get("abstention_boundary") or "").strip():
            raise GoldStarRuntimeContractError(f"Runtime candidate {benchmark_id} has no abstention boundary.")
        accepted.append(benchmark_id)
    return {
        "status": "validated",
        "candidate_ids": accepted,
        "candidate_count": len(accepted),
        "authority_mode": "structural_guidance_only",
        "answer_authority_granted": False,
        "deterministic_fallback_authority_granted": False,
    }
