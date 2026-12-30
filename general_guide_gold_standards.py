"""Exact-match runtime enforcement for approved General Guide standards.

Only records explicitly approved by the user are eligible. Historical
references, recovered responses, candidates, and diagnostic fixtures remain
evaluation or provenance material, not production answer authority.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Dict, Optional

_REGISTRY_PATH = Path(__file__).resolve().parent / "docs" / "qa" / "gold_standard_registry.json"
_CANONICAL_GOLD_STAR_REGISTRY_PATH = _REGISTRY_PATH  # Preserve the established runtime-admission snapshot. The separate Gold Star registry supplies alias metadata only.
_GOLD_STAR_ALIAS_REGISTRY_PATH = Path(__file__).resolve().parent / "docs" / "qa" / "gold_star_registry.json"
class _ApprovedStandards(dict):
    """Approved answer map carrying the canonical snapshot used to validate it."""

    def __init__(self, *args, canonical_records_by_id=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.canonical_records_by_id = canonical_records_by_id


_ELIGIBLE_STATUSES = {
    "USER_APPROVED_GOLD_STANDARD",
    # Explicit release candidates may be served only for exact-query live review.
    # They are deliberately excluded from Gold Star learning and count authority.
    "USER_APPROVED_RELEASE_CANDIDATE",
    "OWNER_AUTHORIZED_STAGE_1_RETEST",
}


def _normalize_question(value: Any) -> str:
    # Browsers, keyboards, and text pipelines can change typographic apostrophes
    # without changing the visitor's question. Canonicalize those variants so
    # exact approved standards still apply, while keeping matching non-fuzzy.
    text = str(value or "").translate(str.maketrans({
        # Normalize browser/editor dash variants so an exact visitor question
        # cannot bypass an approved release review merely because typography
        # changed in transit.
        "\u2010": "-",  # hyphen
        "\u2011": "-",  # non-breaking hyphen
        "\u2012": "-",  # figure dash
        "\u2013": "-",  # en dash
        "\u2014": "-",  # em dash
        "\u2212": "-",  # minus sign
        "\u2018": "'",
        "\u2019": "'",
        "\u02bc": "'",
        "\uff07": "'",
    }))
    normalized = re.sub(r"\s+", " ", text).strip().casefold()
    # Some browser and transport paths retain harmless terminal whitespace or
    # punctuation variants. Remove terminal punctuation and collapse any
    # whitespace exposed by that removal before exact registry lookup.
    normalized = re.sub(r"[?.!]+$", "", normalized).strip()
    return normalized


def load_approved_standards() -> Dict[str, Dict[str, Any]]:
    """Load exact approved answers and explicitly authorized exact-query release candidates."""
    payload = json.loads(_REGISTRY_PATH.read_text(encoding="utf-8"))
    records = payload.get("records")
    release_candidates = payload.get("exact_query_release_candidates") or []
    # Import only canonical Gold Star records explicitly granted exact-answer authority.
    # Standalone exemplars are never promoted implicitly; matching remains exact only.
    # Keep runtime admission and revocation tied to the established canonical
    # snapshot. The separate Gold Star registry is consulted only to recover
    # exact aliases for already-admitted legacy records; it must never expand
    # the runtime candidate set by importing historical secondary records.
    canonical_payload = (
        payload
        if _CANONICAL_GOLD_STAR_REGISTRY_PATH == _REGISTRY_PATH
        else json.loads(
            _CANONICAL_GOLD_STAR_REGISTRY_PATH.read_text(encoding="utf-8")
        )
    )
    canonical_records = canonical_payload.get("records")
    alias_payload = json.loads(
        _GOLD_STAR_ALIAS_REGISTRY_PATH.read_text(encoding="utf-8")
    )
    alias_records = alias_payload.get("records")
    if not isinstance(alias_records, list):
        raise ValueError("Gold Star alias registry records must be a list.")
    if not isinstance(canonical_records, list):
        raise ValueError("Canonical Gold Star registry records must be a list.")
    from gold_star_quality_admission import (
        _index_canonical_records,
        gold_star_quality_admitted,
    )
    canonical_records_by_id = _index_canonical_records(canonical_records)
    # A current canonical quality revocation supersedes stale approval copies
    # in the legacy General Guide registry. Otherwise that reduced legacy record
    # could keep exact-answer delivery alive after its Gold Star was revoked.
    revoked_canonical_queries = {
        _normalize_question(canonical_record.get("query"))
        for canonical_record in canonical_records
        if isinstance(canonical_record, dict)
        and canonical_record.get("status") in {
            "FAIL_GOLD_STAR_QUALITY_REVIEW",
            "QUALITY_REVOKED_PENDING_REBUILD",
            "QUALITY_REVIEW_PENDING",
            "NEEDS_REBUILD",
            "NOT_ADMITTED",
        }
        and _normalize_question(canonical_record.get("query"))
    }
    records = [
        record for record in records
        if not isinstance(record, dict)
        or _normalize_question(record.get("query")) not in revoked_canonical_queries
    ]
    # Exact aliases live on the canonical Gold Star record, while the
    # legacy approved-answer projection may carry the same benchmark without
    # those aliases. Preserve only aliases from one matching, currently
    # owner-approved canonical record whose frozen query and answer agree with
    # the legacy projection and whose capability explicitly grants exact
    # answer authority. This does not independently admit the canonical record
    # or broaden matching beyond the explicitly registered exact strings.
    alias_records_by_id = _index_canonical_records(alias_records)
    for legacy_record in records:
        if not isinstance(legacy_record, dict):
            continue
        benchmark_id = str(legacy_record.get("benchmark_id") or "").strip()
        matches = alias_records_by_id.get(benchmark_id, [])
        if len(matches) != 1:
            continue
        canonical_record = matches[0]
        canonical_capabilities = canonical_record.get("gold_star_capabilities") or {}
        if not (
            canonical_record.get("status") == "USER_APPROVED_GOLD_STANDARD"
            and canonical_capabilities.get("exact_answer_authority") is True
            and _normalize_question(canonical_record.get("query"))
                == _normalize_question(legacy_record.get("query"))
            and canonical_record.get("expected_response")
                == legacy_record.get("expected_response")
        ):
            continue
        aliases = list(legacy_record.get("exact_query_aliases") or [])
        alias_norms = {_normalize_question(alias) for alias in aliases}
        for alias in canonical_record.get("exact_query_aliases") or []:
            alias_text = str(alias or "").strip()
            alias_norm = _normalize_question(alias_text)
            if alias_text and alias_norm and alias_norm not in alias_norms:
                aliases.append(alias_text)
                alias_norms.add(alias_norm)
        legacy_record["exact_query_aliases"] = aliases

    canonical_runtime_records = []
    for canonical_record in canonical_records:
        if not isinstance(canonical_record, dict):
            continue
        capabilities = canonical_record.get("gold_star_capabilities") or {}
        # Standalone response-quality exemplars have a deliberately narrower
        # authority contract: owner-approved exact-answer delivery only. They
        # are not active quality contributors, deterministic fallbacks, or
        # cross-question transfer sources, so they must not be blocked merely
        # because their canonical exemplar record has no separate learning
        # adjudication in the legacy quality-admission ledger.
        standalone_exact_exemplar = bool(
            capabilities.get("standalone_response_quality_exemplar") is True
            and capabilities.get("exact_answer_authority") is True
            and capabilities.get("active_quality_contributor") is False
            and capabilities.get("deterministic_fallback_eligible") is False
            and canonical_record.get("explicit_user_elevation_approval") is True
            and str(canonical_record.get("elevation_approval_evidence") or "").strip()
        )
        if (
            canonical_record.get("status") == "USER_APPROVED_GOLD_STANDARD"
            and (
                gold_star_quality_admitted(canonical_record, canonical_records_by_id)
                or standalone_exact_exemplar
            )
            and capabilities.get("exact_answer_authority") is True
            # Gold Star approval and exact-answer capability are the authority.
            # runtime_exact_query_authority was a second manually maintained
            # switch that let approved answers disappear when registry edits
            # omitted it. Treat it as legacy metadata, never a serving gate.
            and str(canonical_record.get("query") or "").strip()
            and str(canonical_record.get("expected_response") or "").strip()
        ):
            canonical_runtime_records.append({
                **canonical_record,
                "expected_response": canonical_record["expected_response"],
                "_canonical_gold_star_authority": True,
            })
    records = records + canonical_runtime_records
    if not isinstance(records, list):
        raise ValueError("Gold-standard registry records must be a list.")
    if not isinstance(release_candidates, list):
        raise ValueError("Gold-standard exact-query release candidates must be a list.")
    all_records = records + release_candidates

    records_by_id = {
        str(record.get("benchmark_id") or ""): record
        for record in all_records
        if isinstance(record, dict)
    }
    standards: Dict[str, Dict[str, str]] = _ApprovedStandards(
        canonical_records_by_id=canonical_records_by_id
    )
    for record in all_records:
        if not isinstance(record, dict) or record.get("status") not in _ELIGIBLE_STATUSES:
            continue
        # A Gold Star may remain an approved structural-learning exemplar while
        # a governed exact-query release candidate temporarily owns its runtime
        # answer. Validate both sides of that explicit relationship and exclude
        # only the predecessor from exact-answer lookup; never demote the Gold Star.
        successor_id = str(record.get("runtime_exact_query_successor") or "").strip()
        if successor_id:
            successor = records_by_id.get(successor_id)
            successor_capabilities = (
                successor.get("gold_star_capabilities") or {}
                if isinstance(successor, dict)
                else {}
            )
            valid_successor = bool(
                isinstance(successor, dict)
                and successor.get("replaces_exact_query_runtime_authority_of")
                    == record.get("benchmark_id")
                and _normalize_question(successor.get("query"))
                    == _normalize_question(record.get("query"))
                and successor.get("status") in _ELIGIBLE_STATUSES
                and successor_capabilities.get("exact_answer_authority") is True
            )
            if not valid_successor:
                raise ValueError(
                    "Gold Star runtime exact-query successor linkage is invalid: "
                    + str(record.get("benchmark_id") or "")
                )
            continue
        capabilities = record.get("gold_star_capabilities") or {}
        if capabilities and not bool(capabilities.get("exact_answer_authority")):
            continue
        question = _normalize_question(record.get("query"))
        answer = str(record.get("expected_response") or "").strip()
        if not question or not answer:
            continue
        raw_doorway = record.get("expected_doorway")
        doorway_status = str(record.get("doorway_status") or "").strip()
        intentionally_none = doorway_status == "INTENTIONALLY_NONE_APPROVED"
        if intentionally_none and raw_doorway is not None:
            raise ValueError(
                "An intentionally-none Gold Standard cannot also declare an expected doorway."
            )
        doorway = raw_doorway or {}
        assertions = record.get("assertions") or []
        legacy_no_doorway_assertion = any(
            (
                "do not attach an unrelated archive doorway or recommendation"
                in str(assertion).casefold()
                and "self-contained factual question" in str(assertion).casefold()
            )
            for assertion in assertions
        )
        explicit_no_canonical_doorway_assertion = any(
            (
                "no canonical doorway url is inferred or invented"
                in str(assertion).casefold()
                and "legacy doorway metadata remains non-authoritative"
                in str(assertion).casefold()
            )
            for assertion in assertions
        )
        legacy_doorway_not_authorized = bool(
            doorway_status == "LEGACY_INCOMPLETE_NOT_APPROVED"
            and raw_doorway is None
            and str(record.get("doorway_note") or "").strip()
            and legacy_no_doorway_assertion
        )
        no_handoff = bool(record.get("forbids_doorway")) or intentionally_none or legacy_doorway_not_authorized or explicit_no_canonical_doorway_assertion or any(
            "forbids direct page handoff" in str(assertion).casefold()
            for assertion in assertions
        ) or bool(re.search(r"\bdo not send me to another page\b", question))
        doorway_title = "" if no_handoff else str(doorway.get("title") or "")
        doorway_url = None if no_handoff else doorway.get("url")
        doorway_rationale = "" if no_handoff else str(doorway.get("rationale") or "").strip()
        doorway_omission_reason = str(
            record.get("doorway_omission_exception_reason")
            or (record.get("doorway_note") if legacy_doorway_not_authorized else "")
            or (
                "The approved Gold Standard explicitly states that no canonical doorway may be inferred or invented."
                if explicit_no_canonical_doorway_assertion else ""
            )
            or ""
        ).strip()
        if question in standards:
            previous = standards[question]
            if previous["expected_response"] != answer:
                raise ValueError(
                    "Conflicting approved gold-standard answers share an exact question."
                )
            doorway_conflict = (
                previous.get("doorway_title", "") != doorway_title
                or previous.get("doorway_url", "") != (str(doorway_url) if doorway_url else "")
                or previous.get("doorway_rationale", "") != doorway_rationale
                or bool(previous.get("forbids_doorway")) != no_handoff
                or previous.get("doorway_omission_exception_reason", "")
                    != (str(record.get("doorway_omission_exception_reason") or "").strip() if no_handoff else "")
            )
            # The canonical Gold Star registry owns adjudicated answer and
            # doorway metadata. The legacy registry is a compatibility copy:
            # if its doorway is stale, do not let that duplicate veto serving.
            # Answer conflicts remain fatal, as they indicate competing frozen
            # answers for the same exact normalized question.
            previous_is_canonical = bool(previous.get("_canonical_gold_star_authority"))
            current_is_canonical = bool(record.get("_canonical_gold_star_authority"))
            if doorway_conflict and not (previous_is_canonical or current_is_canonical):
                raise ValueError(
                    "Conflicting approved gold-standard doorways share an exact question."
                )
            if doorway_conflict and current_is_canonical and not previous_is_canonical:
                previous.update({
                    "doorway_title": doorway_title,
                    "doorway_url": str(doorway_url) if doorway_url else "",
                    "doorway_rationale": doorway_rationale,
                    "expected_doorway": dict(doorway) if doorway and not no_handoff else None,
                    "forbids_doorway": no_handoff,
                    "doorway_omission_exception_reason": doorway_omission_reason if no_handoff else "",
                    "_canonical_gold_star_authority": True,
                })
            # Duplicate normalized questions may be present in both the legacy
            # approved-answer registry and the canonical Gold Star registry.
            # The earlier record already owns the same frozen answer, but must
            # not silently discard aliases carried by the canonical Gold Star
            # record. Merge only exact aliases after answer/doorway conflict
            # checks above; never widen to fuzzy or semantic matching.
            merged_aliases = list(previous.get("exact_query_aliases") or [])
            merged_alias_norms = {_normalize_question(alias) for alias in merged_aliases}
            for alias in record.get("exact_query_aliases") or []:
                alias_text = str(alias or "").strip()
                alias_norm = _normalize_question(alias_text)
                if alias_text and alias_norm and alias_norm not in merged_alias_norms:
                    merged_aliases.append(alias_text)
                    merged_alias_norms.add(alias_norm)
            previous["exact_query_aliases"] = merged_aliases
            continue
        standards[question] = {
            # Preserve the canonical question for semantic answer-authority retrieval.
            "query": str(record.get("query") or question),
            "exact_query_aliases": [
                str(alias).strip()
                for alias in (record.get("exact_query_aliases") or [])
                if str(alias).strip()
            ],
            "expected_response": answer,
            "benchmark_id": str(record.get("benchmark_id") or ""),
            "status": str(record.get("status") or ""),
            "reasoning_family": str(capabilities.get("reasoning_family") or ""),
            "gold_star_capabilities": dict(capabilities),
            # Preserve canonical adjudication in the exact-query projection.
            # The resolver must not mistake a revoked v2 record for legacy.
            "quality_adjudication": record.get("quality_adjudication"),
            "doorway_status": doorway_status,
            "doorway_title": doorway_title,
            "doorway_url": str(doorway_url) if doorway_url else "",
            "doorway_rationale": doorway_rationale,
            "expected_doorway": dict(doorway) if doorway and not no_handoff else None,
            "forbids_doorway": no_handoff,
            "doorway_omission_exception_reason": (
                doorway_omission_reason if no_handoff else ""
            ),
        }
    return standards


def resolve_exact_gold_standard(question: str) -> Optional[Dict[str, Any]]:
    """Resolve only an exact normalized question; never fuzzy-match a benchmark."""
    normalized = _normalize_question(question)
    if not normalized:
        return None
    standards = load_approved_standards()
    exact = standards.get(normalized)
    if exact is not None:
        return exact
    # Explicitly registered exact aliases are approved query variants, not fuzzy
    # semantic transfer. They inherit the frozen answer and same authority scope.
    for record in standards.values():
        aliases = record.get("exact_query_aliases") or []
        if any(_normalize_question(alias) == normalized for alias in aliases):
            return record
    return None


def find_cross_question_standard_response(question: str, response: str) -> Optional[Dict[str, Any]]:
    """Find an approved answer reused for a different question.

    This is a final-boundary integrity check, not a fuzzy answer matcher. It
    only flags exact approved answer text and only when the incoming question
    is not that record's exact normalized question.
    """
    normalized_question = _normalize_question(question)
    normalized_response = str(response or "").strip()
    if not normalized_question or not normalized_response:
        return None
    for standard_question, record in load_approved_standards().items():
        # Frozen reference-only answers are reusable as deliberate exact-query
        # fixtures, but are not all formally approved as universal cross-query
        # sentinels. Only explicitly user-approved Gold Standards participate
        # in this leakage detector.
        if record.get("status") != "USER_APPROVED_GOLD_STANDARD":
            continue
        if standard_question == normalized_question:
            continue
        if record["expected_response"].strip() == normalized_response:
            return {**record, "standard_question": standard_question}
    return None
