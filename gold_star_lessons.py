"""Constitutional structural lessons derived from every owner-approved Gold Star.

Only records explicitly authorized for runtime transfer contribute bounded
structural discipline to novel same-theme/family answers. Exact-answer authority,
doorway authority, and deterministic fallback remain separate capabilities.
Frozen answers, factual claims, examples, citations, and doorways are never
transferred across questions.
"""
from __future__ import annotations

import json
import re
import logging
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from gold_star_quality_admission import gold_star_quality_admitted

from inquiry_family_transfer_contract import (
    classify_inquiry_family,
    lesson_transfer_compatibility,
)

CONTRACT_VERSION = "v1"
RUNTIME_GOLD_STAR_TRANSFER_ENABLED = True
_TELEMETRY_LOG = logging.getLogger("use.gold_star.shadow")
_REGISTRY_PATH = Path(__file__).resolve().parent / "docs" / "qa" / "gold_standard_registry.json"
_TRANSFER_REVIEW_PATH = Path(__file__).resolve().parent / "docs" / "qa" / "gold_star_qualitative_transfer_review.json"
_ALLOWED_STATUSES = frozenset({"USER_APPROVED_GOLD_STANDARD"})
_STOP_WORDS = frozenset({
    "a","about","after","all","also","an","and","are","as","at","be","because",
    "been","before","but","by","can","could","do","does","for","from","how",
    "i","if","in","into","is","it","its","more","most","not","of","on","or",
    "our","should","so","that","the","their","this","to","what","when","where",
    "which","who","why","with","would","you","your","concept","concepts",
    "difference","differences","explain","important","meaning","question",
    "questions","understand","understanding","way","ways",
    # Discourse/function words cannot establish a reviewed subject match.
    "without", "respond", "response", "responses",
    # Broad decision/context vocabulary cannot establish subject identity by itself.
    "people","person","act","action","actions","acting","one","rather","than","future","uncertain",
    "uncertainty","consequential","consequence","consequences","decision",
    "decisions","responsibility","responsibilities","responsible","change",
    "changes","changing","system","systems","outcome","outcomes","impact",
    "impacts","important","significant","matter","matters","options","option"
})

# Generic causal/system vocabulary can describe the reasoning method without
# identifying the visitor's subject. Apply the same subject-anchor rule to
# lexical compatibility and semantic recovery.
_GENERIC_SUBJECT_ANCHORS = frozenset({
    "complex", "complexity", "interconnect", "system", "systems",
    "predict", "prediction", "effect", "effects", "outcome", "outcomes",
    "uncertain", "uncertainty", "consequential", "consequence",
    "consequences", "decision", "decisions", "responsibility",
    "responsibilities", "responsible", "action", "actions", "act",
    "acting", "change", "changes", "changing", "impact", "impacts",
    "model", "models", "future", "within",
    "interact", "interaction", "caus", "cause", "condition", "explain",
    "respond", "response", "responses", "without",
})

def _tokens(value: Any) -> set[str]:
    return {w for w in re.findall(r"[a-z0-9]+", str(value or "").casefold())
            if len(w) > 2 and w not in _STOP_WORDS}

def _normalized_phrase(value: Any) -> str:
    return " ".join(re.findall(r"[a-z0-9]+", str(value or "").casefold()))


def _concept_terms(value: Any) -> set[str]:
    """Normalize structural vocabulary without introducing an external ontology.

    The adaptive layer learns only from reviewer-approved Archive metadata. A
    light stem lets related surface forms meet (orientation/orienting) while
    avoiding speculative synonym expansion.
    """
    terms = _tokens(value)
    normalized = set()
    for term in terms:
        stem = term
        for suffix in ("ations", "ation", "ments", "ment", "ities", "ity", "ing", "ers", "er", "ed", "es", "s"):
            if len(stem) > len(suffix) + 3 and stem.endswith(suffix):
                stem = stem[:-len(suffix)]
                break
        normalized.add(stem)
    return normalized


def _lesson_subject_signature(lesson: Dict[str, Any]) -> set[str]:
    """Return reviewed subject anchors without reasoning-family vocabulary.

    Subject applicability must be evidenced by the approved question, known
    theme, or reviewed variants. A reasoning-family label describes a method,
    not the visitor's subject; allowing it to establish subject identity lets
    broad labels such as decision-making or governance attract unrelated
    personal questions.
    """
    return _concept_terms(" ".join((
        str(lesson.get("query") or ""),
        str(lesson.get("known_theme") or ""),
        " ".join(str(x) for x in lesson.get("variants") or []),
    )))


def _lesson_signature(lesson: Dict[str, Any]) -> set[str]:
    """Return the legacy ranking signature, retained for score compatibility."""
    return _lesson_subject_signature(lesson) | _concept_terms(
        lesson.get("reasoning_family") or ""
    )

class GoldStarRegistryIntegrityError(RuntimeError):
    """Raised when the canonical Gold Star ledger violates a hard invariant."""


def validate_learning_integrity(
    records: List[Dict[str, Any]],
    review_entries: List[Dict[str, Any]],
) -> None:
    """Validate learning identity, approvals, and transfer-review integrity only.

    Display serials are intentionally excluded: they are editorial inventory metadata,
    not adaptive-learning identities or eligibility criteria.
    """
    # The Constitution defines one approved inventory by status, not by
    # subsystem label. Subsystem names are descriptive metadata and must not
    # silently exclude an approved contributor from runtime governance.
    approved = [
        r for r in records
        if isinstance(r, dict) and r.get("status") in _ALLOWED_STATUSES
    ]
    ids = [str(r.get("benchmark_id") or "").strip() for r in approved]
    if not all(ids):
        raise GoldStarRegistryIntegrityError(
            "Approved Gold Star is missing benchmark_id."
        )
    if len(ids) != len(set(ids)):
        raise GoldStarRegistryIntegrityError(
            "Duplicate approved Gold Star benchmark_id detected."
        )

    review_ids: List[str] = []
    for entry in review_entries:
        if not isinstance(entry, dict):
            raise GoldStarRegistryIntegrityError(
                "Qualitative transfer review contains a non-object entry."
            )
        benchmark_id = str(entry.get("benchmark_id") or "").strip()
        if not benchmark_id:
            raise GoldStarRegistryIntegrityError(
                "Qualitative transfer review is missing benchmark_id."
            )
        review_ids.append(benchmark_id)
        for field in (
            "reasoning_family",
            "transferable_discipline",
            "abstention_boundary",
            "activation",
        ):
            if not str(entry.get(field) or "").strip():
                raise GoldStarRegistryIntegrityError(
                    f"Transfer review {benchmark_id} is missing {field}."
                )
    if len(review_ids) != len(set(review_ids)):
        raise GoldStarRegistryIntegrityError(
            "Duplicate qualitative transfer review benchmark_id detected."
        )
    # Only explicitly approved, runtime-active Gold Stars participate in the
    # qualitative transfer contract. Historical registry records remain auditable
    # without requiring a transfer review for every legacy benchmark.
    approved_ids = {
        str(record.get("benchmark_id") or "").strip()
        for record in records
        if record.get("status") == "USER_APPROVED_GOLD_STANDARD"
        and bool(record.get("runtime_transfer"))
    }
    if approved_ids != set(review_ids):
        missing = sorted(approved_ids - set(review_ids))
        orphaned = sorted(set(review_ids) - approved_ids)
        raise GoldStarRegistryIntegrityError(
            f"Gold Star/review reconciliation failed: "
            f"missing_reviews={missing}; orphan_reviews={orphaned}."
        )


    for record in approved:
        benchmark_id = str(record["benchmark_id"]).strip()
        pending_exact_text = (
            record.get("runtime_transfer") is False
            and (record.get("gold_star_capabilities") or {}).get("generation_class") == "user_approved_response_quality_exemplar"
            and (record.get("gold_star_capabilities") or {}).get("standalone_response_quality_exemplar") is True
        )
        if not str(record.get("query") or "").strip() and not pending_exact_text:
            raise GoldStarRegistryIntegrityError(
                f"Approved Gold Star {benchmark_id} is missing query."
            )
        if not str(record.get("expected_response") or "").strip() and not pending_exact_text:
            raise GoldStarRegistryIntegrityError(
                f"Approved Gold Star {benchmark_id} is missing expected_response."
            )
        if not str(record.get("known_theme") or "").strip():
            raise GoldStarRegistryIntegrityError(
                f"Approved Gold Star {benchmark_id} is missing known_theme."
            )
        if not isinstance(record.get("runtime_transfer"), bool):
            raise GoldStarRegistryIntegrityError(
                f"Approved Gold Star {benchmark_id} must explicitly declare runtime_transfer."
            )
        legacy = record.get("legacy_approval_grandfathered") is True
        if not legacy:
            if record.get("user_reviewed_response") is not True:
                raise GoldStarRegistryIntegrityError(
                    f"Approved Gold Star {benchmark_id} lacks evidence that the user reviewed the actual response."
                )
            if record.get("explicit_user_elevation_approval") is not True:
                raise GoldStarRegistryIntegrityError(
                    f"Approved Gold Star {benchmark_id} lacks explicit user authorization for elevation."
                )
            if not str(record.get("elevation_approval_evidence") or "").strip():
                raise GoldStarRegistryIntegrityError(
                    f"Approved Gold Star {benchmark_id} lacks recorded elevation approval evidence."
                )
        elif not str(record.get("legacy_approval_grandfathered_reason") or "").strip():
            raise GoldStarRegistryIntegrityError(
                f"Approved Gold Star {benchmark_id} has an undocumented legacy approval exemption."
            )
        if not str(record.get("freeze_policy") or "").strip():
            raise GoldStarRegistryIntegrityError(
                f"Approved Gold Star {benchmark_id} is missing freeze_policy."
            )
        if "expected_doorway" not in record:
            raise GoldStarRegistryIntegrityError(
                f"Approved Gold Star {benchmark_id} is missing explicit expected_doorway state."
            )
        doorway = record.get("expected_doorway")
        if doorway is None:
            doorway_status = str(record.get("doorway_status") or "").strip()
            capabilities = record.get("gold_star_capabilities") or {}
            standalone_exemplar = (
                record.get("runtime_transfer") is False
                and capabilities.get("generation_class") == "user_approved_response_quality_exemplar"
                and capabilities.get("standalone_response_quality_exemplar") is True
                and (capabilities.get("exact_answer_authority") is False or (capabilities.get("exact_answer_authority") is True and capabilities.get("exact_question_only_serving") is True))
                and capabilities.get("active_quality_contributor") is False
                and capabilities.get("deterministic_fallback_eligible") is False
            )
            standalone_claim = (
                capabilities.get("generation_class") == "user_approved_response_quality_exemplar"
                and capabilities.get("standalone_response_quality_exemplar") is True
            )
            if standalone_claim and not standalone_exemplar:
                raise GoldStarRegistryIntegrityError(
                    f"Standalone response-quality exemplar {benchmark_id} has an incomplete disabled-authority profile."
                )
            if standalone_exemplar:
                # Archival exemplars can carry an approved absence, an explicitly
                # unevaluated destination, or a screenshot-observed but unverified
                # title. None of those states creates a canonical URL or authority.
                allowed_doorway_states = {
                    "INTENTIONALLY_NONE_APPROVED",
                    "NOT_EVALUATED",
                    "OBSERVED_UNVERIFIED_NOT_APPROVED",
                }
                if doorway_status not in allowed_doorway_states:
                    raise GoldStarRegistryIntegrityError(
                        f"Standalone response-quality exemplar {benchmark_id} has no recognized archival doorway state."
                    )
                if doorway_status == "OBSERVED_UNVERIFIED_NOT_APPROVED" and record.get("expected_doorway") is not None:
                    raise GoldStarRegistryIntegrityError(
                        f"Standalone response-quality exemplar {benchmark_id} cannot approve an unverified observed doorway."
                    )
            elif doorway_status not in {
                "INTENTIONALLY_NONE_APPROVED",
                "LEGACY_INCOMPLETE_NOT_APPROVED",
                "NOT_APPROVED_CONCEPTUAL_MISMATCH",
                "TITLE_OBSERVED_URL_NOT_CAPTURED",
                "OBSERVED_UNVERIFIED_NOT_APPROVED",
                # Explicit unknown historical state; recognized for integrity only,
                # never interpreted as an approved omission or a no-match result.
                "NOT_EVALUATED",
            }:
                raise GoldStarRegistryIntegrityError(
                    f"Approved Gold Star {benchmark_id} has no recognized explicit doorway state."
                )
        elif not isinstance(doorway, dict) or not str(doorway.get("title") or "").strip() or not str(doorway.get("url") or "").strip():
            raise GoldStarRegistryIntegrityError(
                f"Approved Gold Star {benchmark_id} has an incomplete expected_doorway."
            )



def validate_numbering_integrity(
    records: List[Dict[str, Any]],
    numbering_gap_register: Optional[List[Dict[str, Any]]],
    numbering_policy: Optional[Dict[str, Any]],
) -> None:
    """Validate display-serial accounting independently from adaptive learning."""
    approved = [
        r for r in records
        if isinstance(r, dict) and r.get("status") in _ALLOWED_STATUSES
    ]
    # Display serials are not learning identities. Every approved record must
    # declare whether it has one, and unassigned records must explain why.
    # Adaptive selection remains keyed exclusively by benchmark_id.
    assigned_numbers = []
    for record in approved:
        benchmark_id = str(record.get("benchmark_id") or "<missing-id>").strip()
        number = record.get("gold_star_number")
        state = record.get("numbering_status")
        if number is None:
            if state != "UNASSIGNED":
                raise GoldStarRegistryIntegrityError(
                    f"Approved Gold Star {benchmark_id} lacks explicit UNASSIGNED numbering state."
                )
            if not str(record.get("numbering_unassigned_reason_code") or "").strip() or not str(record.get("numbering_unassigned_reason") or "").strip():
                raise GoldStarRegistryIntegrityError(
                    f"Approved Gold Star {benchmark_id} lacks its unassigned numbering reason."
                )
        else:
            if isinstance(number, bool) or not isinstance(number, int) or number <= 0 or state != "ASSIGNED":
                raise GoldStarRegistryIntegrityError(
                    f"Approved Gold Star {benchmark_id} has invalid assigned-number metadata."
                )
            if record.get("numbering_unassigned_reason_code") or record.get("numbering_unassigned_reason"):
                raise GoldStarRegistryIntegrityError(
                    f"Assigned Gold Star {benchmark_id} also carries an unassigned reason."
                )
            recovery = record.get("numbering_recovery")
            if recovery is not None:
                required_recovery = (
                    "recovery_class", "recovered_number", "source_pr", "source_pr_url",
                    "source_merge_commit", "previous_registry_state", "authority_basis",
                    "recovered_at",
                )
                if (
                    not isinstance(recovery, dict)
                    or any(not str(recovery.get(key) or "").strip() for key in required_recovery)
                    or recovery.get("recovered_number") != number
                    or recovery.get("recovery_class") not in {
                        "HISTORICAL_SEQUENCE_ASSIGNMENT_RECOVERY",
                        "HISTORICAL_EXPLICIT_ASSIGNMENT_RECOVERY",
                    }
                    or isinstance(recovery.get("source_pr"), bool)
                    or not isinstance(recovery.get("source_pr"), int)
                ):
                    raise GoldStarRegistryIntegrityError(
                        f"Approved Gold Star {benchmark_id} has incomplete historical numbering recovery evidence."
                    )
            assigned_numbers.append(number)

    if numbering_gap_register is None or not isinstance(numbering_gap_register, list):
        raise GoldStarRegistryIntegrityError(
            "Canonical Gold Star registry is missing numbering_gap_register."
        )
    if not assigned_numbers:
        raise GoldStarRegistryIntegrityError("No assigned Gold Star serials exist.")
    sequence_start = numbering_policy.get("sequence_start") if isinstance(numbering_policy, dict) else None
    if isinstance(sequence_start, bool) or not isinstance(sequence_start, int) or sequence_start <= 0 or min(assigned_numbers) != sequence_start:
        raise GoldStarRegistryIntegrityError("Gold Star numbering_policy.sequence_start does not match the lowest assigned serial.")
    expected_gaps = set(range(sequence_start, max(assigned_numbers) + 1)) - set(assigned_numbers)
    actual_gaps = set()
    for gap in numbering_gap_register:
        if not isinstance(gap, dict):
            raise GoldStarRegistryIntegrityError("Gold Star numbering gap entry is not an object.")
        number = gap.get("number")
        if (
            isinstance(number, bool) or not isinstance(number, int) or number <= 0
            or gap.get("status") != "UNASSIGNED_HISTORICAL_GAP"
            or not str(gap.get("reason_code") or "").strip()
            or not str(gap.get("reason") or "").strip()
            or not isinstance(gap.get("evidence_checked"), list) or not gap.get("evidence_checked")
            or not str(gap.get("disposition") or "").strip()
        ):
            raise GoldStarRegistryIntegrityError("Gold Star numbering gap entry is incomplete.")
        actual_gaps.add(number)
    if len(actual_gaps) != len(numbering_gap_register) or actual_gaps != expected_gaps:
        raise GoldStarRegistryIntegrityError(
            f"Gold Star numbering gaps do not reconcile: expected={sorted(expected_gaps)} actual={sorted(actual_gaps)}."
        )



def validate_registry_integrity(
    records: List[Dict[str, Any]],
    review_entries: List[Dict[str, Any]],
    numbering_gap_register: Optional[List[Dict[str, Any]]] = None,
    numbering_policy: Optional[Dict[str, Any]] = None,
) -> None:
    """Run both independent validators for full registry/CI integrity checks."""
    validate_learning_integrity(records, review_entries)
    validate_numbering_integrity(records, numbering_gap_register, numbering_policy)


def _load_transfer_review() -> Dict[str, Dict[str, Any]]:
    """Load qualitative transfer governance keyed by approved benchmark id."""
    try:
        entries = json.loads(_TRANSFER_REVIEW_PATH.read_text(encoding="utf-8")).get("entries", [])
    except (OSError, ValueError, TypeError):
        return {}
    if not isinstance(entries, list):
        return {}
    review = {}
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        benchmark_id = str(entry.get("benchmark_id") or "").strip()
        if benchmark_id:
            review[benchmark_id] = entry
    return review

def _load_lessons() -> List[Dict[str, Any]]:
    try:
        registry_payload = json.loads(_REGISTRY_PATH.read_text(encoding="utf-8"))
        review_payload = json.loads(_TRANSFER_REVIEW_PATH.read_text(encoding="utf-8"))
    except (OSError, ValueError, TypeError) as exc:
        raise GoldStarRegistryIntegrityError(
            "Canonical Gold Star registry or qualitative review cannot be read."
        ) from exc
    records = registry_payload.get("records", [])
    review_entries = review_payload.get("entries", [])
    if not isinstance(records, list) or not isinstance(review_entries, list):
        raise GoldStarRegistryIntegrityError(
            "Canonical Gold Star registry or qualitative review has an invalid top-level schema."
        )
    # The qualitative review ledger is a historical, more granular review
    # overlay for the original runtime-transfer cohort. It is not a second
    # admission authority and must never exclude an owner-approved Gold Star
    # from the constitutional structural-learning pool.
    validate_learning_integrity(records, review_entries)
    transfer_review = {
        str(entry.get("benchmark_id") or "").strip(): entry
        for entry in review_entries
        if isinstance(entry, dict) and str(entry.get("benchmark_id") or "").strip()
    }
    lessons, seen = [], set()
    for record in records:
        if not isinstance(record, dict):
            continue
        if record.get("status") not in _ALLOWED_STATUSES:
            continue
        # Owner-approved inventory entries whose exact response text has not
        # been frozen are not runtime lessons and must never enter retrieval.
        if (
            record.get("runtime_transfer") is False
            and (record.get("gold_star_capabilities") or {}).get("generation_class") == "user_approved_response_quality_exemplar"
            and (record.get("gold_star_capabilities") or {}).get("standalone_response_quality_exemplar") is True
        ):
            continue
        # Central quality gate blocks stale approved projections and failed/revoked/pending
        # records before they can enter transfer, fallback, or lesson-selection pools.
        if not gold_star_quality_admitted(record):
            continue
        # Registry approval establishes inventory membership, not transfer
        # permission. Preserve the record's explicit runtime_transfer decision;
        # exact-answer-only exemplars remain available to exact-answer lookup
        # without entering cross-question structural retrieval.
        benchmark_id = str(record.get("benchmark_id") or "").strip()
        query = str(record.get("query") or "").strip()
        if not benchmark_id or not query or benchmark_id in seen:
            continue
        # Owner approval establishes Gold Star inventory membership. It does not
        # override an explicit prohibition on runtime transfer. Derive each
        # lesson's permissions from the canonical registry metadata, using the
        # older qualitative-review ledger only as an enrichment overlay.
        variants = record.get("related_question_variants") or []
        if not isinstance(variants, list):
            variants = []
        assertions = [str(x).strip() for x in (record.get("assertions") or [])
                      if isinstance(x, str) and str(x).strip()][:5]
        review = transfer_review.get(benchmark_id, {})
        capabilities = record.get("gold_star_capabilities") or {}

        def substantive(value: Any) -> str:
            text = str(value or "").strip()
            if not text:
                return ""
            # Remove legacy administrative disclaimers from mixed lesson text;
            # they describe the obsolete capability flag, not the actual lesson.
            sentences = re.split(r"(?<=[.!?])\s+", text)
            retained = [
                sentence.strip() for sentence in sentences
                if sentence.strip()
                and not re.search(
                    r"standalone response-quality exemplar only|no active runtime/adaptive transfer is (?:approved|authorized)|no cross-question runtime transfer is (?:approved|authorized)|preserve the exact answer as a response-quality exemplar|not approved as an active runtime/adaptive lesson|not approved as a transferable runtime lesson",
                    sentence,
                    re.IGNORECASE,
                )
            ]
            return " ".join(retained).strip()

        reasoning_family = str(
            review.get("reasoning_family")
            or capabilities.get("reasoning_family")
            or record.get("reasoning_family")
            or ""
        ).strip()
        transferable_discipline = substantive(
            review.get("transferable_discipline")
            or capabilities.get("transferable_discipline")
            or record.get("transferable_discipline")
        )
        if not transferable_discipline:
            transferable_discipline = substantive(
                record.get("transferable_lesson")
                or capabilities.get("transferable_lesson")
            )
        if not transferable_discipline:
            # The approved assertions are reviewed quality criteria. They are
            # safe structural source material when no separate lesson sentence
            # was captured; the frozen answer itself is never used as a prompt.
            transferable_discipline = " ".join(
                assertion for assertion in assertions
                if not re.search(
                    r"preserve the exact|immutable (?:response|answer)|standalone response-quality exemplar",
                    assertion,
                    re.IGNORECASE,
                )
            ).strip()
        if not reasoning_family or not transferable_discipline:
            raise GoldStarRegistryIntegrityError(
                f"Approved Gold Star {benchmark_id} lacks a usable structural-learning family or discipline."
            )
        abstention_boundary = str(
            review.get("abstention_boundary")
            or capabilities.get("abstention_boundary")
            or record.get("abstention_boundary")
            or ""
        ).strip()
        if re.search(
            r"exact (?:normalized )?question only|no (?:cross-question )?runtime/adaptive transfer is "
            r"(?:approved|authorized)|no active quality contribution|do not apply this answer or its reasoning to another question",
            abstention_boundary,
            re.IGNORECASE,
        ):
            # Legacy exact-only wording was an island-era capability switch.
            # Remove that prohibition while retaining substantive risk/context
            # cautions that properly bound the structural lesson.
            sentences = re.split(r"(?<=[.!?])\s+", abstention_boundary)
            abstention_boundary = " ".join(
                sentence.strip() for sentence in sentences
                if sentence.strip() and not re.search(
                    r"exact (?:normalized )?question only|no (?:cross-question )?runtime/adaptive transfer is "
                    r"(?:approved|authorized)|no active quality contribution|do not apply this answer or its reasoning to another question",
                    sentence,
                    re.IGNORECASE,
                )
            ).strip()
        if not abstention_boundary:
            abstention_boundary = (
                "Transfer only the demonstrated reasoning discipline. Never copy the "
                "approved answer, factual claims, examples, citations, or doorway. Apply "
                "only when the visitor's subject and inquiry-family evidence support it; "
                "otherwise abstain."
            )
        qualifying_context = str(review.get("qualifying_context") or "")
        lessons.append({
            "id": benchmark_id,
            "query": query,
            "known_theme": str(record.get("known_theme") or "").strip(),
            "assertions": assertions,
            "terms": _tokens(query + " " + str(record.get("known_theme") or "")
                             + " " + " ".join(str(v) for v in variants if isinstance(v, str))),
            # Cross-question structural transfer is an explicit registry right.
            # Exact-answer authority does not imply permission to transfer.
            # The canonical registry requires every approved record to declare
            # runtime_transfer explicitly. Preserve both True and False: a
            # standalone response-quality exemplar remains in the inventory
            # and exact-answer pool where separately authorized, but cannot
            # become a cross-question structural contributor by default.
            "runtime_transfer": record.get("runtime_transfer") is True,
            "deterministic_fallback_eligible": bool(capabilities.get("deterministic_fallback_eligible")),
            "exact_answer_authority": bool(capabilities.get("exact_answer_authority")),
            "reasoning_family": reasoning_family,
            "abstention_boundary": abstention_boundary,
            "qualifying_context": qualifying_context,
            "transferable_discipline": transferable_discipline,
            "variants": [str(v).strip() for v in variants if isinstance(v, str) and str(v).strip()],
        })
        # Precompute matching signatures once at process startup. The
        # selector should not repeatedly tokenize every approved lesson for
        # every visitor request as the registry grows.
        lesson = lessons[-1]
        lesson["signature_terms"] = _lesson_signature(lesson)
        lesson["subject_terms"] = _lesson_subject_signature(lesson)
        lesson["variant_terms"] = _concept_terms(" ".join(lesson["variants"]))
        lesson["reasoning_terms"] = _concept_terms(lesson["reasoning_family"])
        seen.add(benchmark_id)
    return lessons

_LESSONS = _load_lessons()

def _lesson_candidate_payload(x: Dict[str, Any], score: Optional[float], *, exact: bool = False) -> Dict[str, Any]:
    return {
        "benchmark_id": x["id"], "score": round(float(score), 3) if score is not None else None, "exact": exact,
        "runtime_transfer": bool(x.get("runtime_transfer")),
        "deterministic_fallback_eligible": bool(x.get("deterministic_fallback_eligible")),
        "exact_answer_authority": bool(x.get("exact_answer_authority")),
        "query": x["query"], "known_theme": x["known_theme"],
        "assertions": x["assertions"],
        "reasoning_family": x.get("reasoning_family", ""),
        "transferable_discipline": x.get("transferable_discipline", ""),
        "abstention_boundary": x.get("abstention_boundary", ""),
    }


def select_lesson_candidates(
    query: str,
    *,
    required_capability: Optional[str] = None,
    limit: int = 3,
) -> List[Dict[str, Any]]:
    """Preserve proven lexical rankings; use semantic retrieval for missed paraphrases.

    Exact-query authority remains exclusive. The established selector is the
    compatibility baseline: if it finds candidates, its ranking is unchanged.
    BGE retrieval is then used to recover genuinely paraphrased questions that
    the baseline cannot see. Semantic candidates remain guidance-only and are
    subject to model adjudication.
    """
    # Exact approved-question authority is independent of ALE transfer.
    # Resolve exact eligible records first; only then fail closed on cross-question
    # retrieval when adaptive contribution is retired.
    normalized = _normalized_phrase(query)
    if not normalized or limit < 1:
        return []

    def eligible(item: Dict[str, Any]) -> bool:
        has_runtime_authority = bool(item.get("runtime_transfer")) or bool(item.get("exact_answer_authority"))
        return has_runtime_authority and (
            not required_capability or bool(item.get(required_capability))
        )

    exact = [
        x for x in _LESSONS
        if _normalized_phrase(x["query"]) == normalized and eligible(x)
    ]
    if exact:
        # "exact" describes a normalized-question retrieval match, not frozen
        # answer delivery permission. The latter remains the independent
        # exact_answer_authority capability carried in the candidate payload.
        # Preserve the legacy selector's multi-record exact-query behavior.
        exact.sort(key=lambda item: item["id"])
        return [
            _lesson_candidate_payload(item, 1.0, exact=True)
            for item in exact[:limit]
        ]

    # No fuzzy, semantic, family, or cross-question lesson may enter live
    # composition while ALE transfer is retired.
    if not RUNTIME_GOLD_STAR_TRANSFER_ENABLED:
        return []

    candidates = [x for x in _LESSONS if x["runtime_transfer"] and eligible(x)]

    # Broad local-to-institutional/social relationship prompts are a distinct
    # cross-scale inquiry. Do not let a nearby stewardship or intergenerational
    # lesson win by lexical overlap; require a reviewed exact exemplar or abstain.
    cross_scale_query = str(query or "")
    if (
        re.search(r"\blocal choices?\b", cross_scale_query, re.IGNORECASE)
        and re.search(r"\b(?:institutional|social circumstances)\b", cross_scale_query, re.IGNORECASE)
    ) or re.search(
        r"\b(?:institutional and social circumstances|local choices? and wider)\b",
        cross_scale_query, re.IGNORECASE,
    ):
        return []

    # Enforce review-defined qualifying context before family matching or
    # lexical ranking. The declared boundary is executable governance, not
    # merely guidance to a downstream provider.
    def qualifies_bounded_action(item: Dict[str, Any]) -> bool:
        if item.get("id") != "general-guide-act-responsibly-without-whole-system-model-2026-12-06":
            return True
        text = str(query or "")
        explicit_system_scope = bool(re.search(
            r"\b(?:complex|interconnected|systemic|whole system|system)\b",
            text, re.IGNORECASE,
        ))
        explicit_model_limit = bool(re.search(
            r"\b(?:cannot|can't|unable|incomplete|uncertain|uncertainty|"
            r"unpredictable|unpredictability|cannot model|cannot predict|can't model|can't predict|"
            r"cannot understand|do not understand|don't understand|not understand|cannot foresee|cannot know|beyond my ability to model)\b",
            text, re.IGNORECASE,
        ))
        explicit_action = bool(re.search(
            r"\b(?:act|action|intervene|intervention|what should i do|"
            r"how should i|what can i do|respond|take action|decisions?|decide)\b",
            text, re.IGNORECASE,
        ))
        high_stakes = bool(re.search(
            r"\b(?:emergency|medical|clinical|diagnos\w*|legal|financial|"
            r"investment|safety-critical|life-threatening|immediate danger|"
            r"suicid\w*|self-harm)\b",
            text, re.IGNORECASE,
        ))
        excluded = bool(re.search(
            r"\b(?:local choices?|institutional and social|wider social|"
            r"local agency|institutional scale)\b",
            text, re.IGNORECASE,
        ))
        # The older cross-scale orientation exemplar is not a substitute for
        # the narrowly reviewed bounded-action lesson. Prevent generic local /
        # institutional relationship questions from routing to it.
        if item.get("id") == "general-guide-cross-scale-orientation-refined-gold-standard-2026-11-15":
            excluded = excluded or bool(re.search(
                r"\b(?:local choices?|local action|wider institutional|wider social|"
                r"institutional and social circumstances|relate to wider)\b",
                text, re.IGNORECASE,
            ))
        return explicit_system_scope and explicit_model_limit and explicit_action and not high_stakes and not excluded

    candidates = [candidate for candidate in candidates if qualifies_bounded_action(candidate)]

    # This exclusion applies to the legacy cross-scale lesson independently
    # of the bounded-action lesson's qualification check. Keeping it inside
    # qualifies_bounded_action returned True immediately for every legacy
    # lesson, leaving the intended abstention guard dead code.
    if re.search(
        r"\b(?:local choices?|local action|wider institutional|wider social|"
        r"institutional and social circumstances|relate to wider)\b",
        str(query or ""), re.IGNORECASE,
    ):
        candidates = [
            candidate for candidate in candidates
            if candidate.get("id") !=
            "general-guide-cross-scale-orientation-refined-gold-standard-2026-11-15"
        ]

    # A cross-question lesson must first belong to the visitor's inquiry family.
    # This is a hard retrieval boundary, not a prompt suggestion for later
    # provider adjudication. Exact-query authority above remains unchanged.
    inquiry = classify_inquiry_family(query)
    compatible_candidates = []
    blocked_families = set()
    for candidate in candidates:
        transfer = lesson_transfer_compatibility(query, candidate, inquiry=inquiry)
        if transfer.get("compatible"):
            compatible_candidates.append(candidate)
        else:
            blocked_families.add(str(candidate.get("reasoning_family") or "unknown"))
    if len(compatible_candidates) != len(candidates):
        _TELEMETRY_LOG.info(
            "gold_star_transfer_boundary inquiry_family=personal_lived_reflective "
            "eligible_candidates=%s blocked_candidates=%s blocked_families=%s",
            len(compatible_candidates),
            len(candidates) - len(compatible_candidates),
            ",".join(sorted(blocked_families)) or "none",
        )
    candidates = compatible_candidates
    if not candidates:
        return []

    # This approved response-quality exemplar has a reviewed, narrow
    # epistemic-distress scope. Its classifier is deliberately three-signal:
    # metaphysical/spiritual subject + certainty-seeking + credible distress or
    # loss. Within that family, permit structural retrieval even when a natural
    # bereavement paraphrase shares no literal subject tokens with the reviewed
    # exemplar query. This is guidance-only retrieval: no frozen answer,
    # deterministic fallback, or doorway authority is created.
    distress_signals = set(inquiry.get("signals") or [])
    required_distress_signals = {
        "metaphysical_or_spiritual_claim",
        "certainty_seeking",
        "distress_or_vulnerability",
    }
    if (
        inquiry.get("family") in {"epistemic_distress", "epistemic_distress_guidance"}
        and required_distress_signals.issubset(distress_signals)
    ):
        scoped_distress = [
            item for item in candidates
            if item.get("reasoning_family")
            == "compassionate_epistemic_grounding_during_metaphysical_distress"
        ]
        if len(scoped_distress) == 1:
            payload = _lesson_candidate_payload(scoped_distress[0], None, exact=False)
            payload["match_basis"] = "reviewed_epistemic_distress_family"
            payload["role"] = "structural_guidance_only"
            return [payload]
        if len(scoped_distress) > 1:
            _TELEMETRY_LOG.info(
                "gold_star_epistemic_distress abstain=ambiguous candidates=%s",
                len(scoped_distress),
            )
            return []

    # Personal lived/reflective questions require an explicit subject anchor
    # in reviewed question/theme/variant metadata before any governed policy
    # can nominate a lesson. This prevents broad decision/governance reasoning
    # families from routing unrelated personal questions into institutional
    # exemplars, while leaving other inquiry families and semantic paraphrase
    # recovery unchanged.
    personal_practical_decision = bool(re.search(
        r"\bI\b.{0,100}\b(?:decide|choose|move|relocate|leave|stay|change jobs?|"
        r"accept|decline|commit|separate|end the relationship)\b",
        str(query or ""), re.IGNORECASE,
    ))
    if inquiry.get("family") == "personal_lived_reflective" or personal_practical_decision:
        anchored = []
        query_subject_terms = _concept_terms(query)
        if personal_practical_decision:
            # Movement/choice verbs and destination nouns describe the act,
            # not the substantive subject. They cannot by themselves anchor
            # an unrelated personal decision to a reviewed Gold Star.
            query_subject_terms -= {
                "decide", "choos", "move", "relocat", "relocate", "leave", "stay",
                "accept", "declin", "commit", "separ", "city",
                "whether", "another", "wheth", "anoth", "should",
            }
        for candidate in candidates:
            subject_terms = candidate.get("subject_terms")
            if not subject_terms:
                subject_terms = _lesson_subject_signature(candidate)
            if query_subject_terms & subject_terms:
                anchored.append(candidate)
        candidates = anchored
        if not candidates:
            return []

    # A tightly scoped provider-exhaustion policy preserves a reviewed
    # answerability discipline when the visitor explicitly asks for a general
    # civic-commons explanation while distinguishing it from official doctrine.
    try:
        from provider_exhaustion_candidate_policy import (
            select_provider_exhaustion_candidate,
        )
        provider_selection = select_provider_exhaustion_candidate(query, candidates)
    except Exception as exc:
        _TELEMETRY_LOG.warning(
            "provider-exhaustion candidate policy unavailable; preserving ordinary selector: %s",
            type(exc).__name__,
        )
        provider_selection = None
    if provider_selection is not None:
        if not provider_selection:
            return []
        item = _lesson_candidate_payload(provider_selection["lesson"], None, exact=False)
        item.update({
            "match_basis": "governed_provider_exhaustion_policy",
            "role": provider_selection["role"],
            "activation_condition": provider_selection["activation_condition"],
            "role_rationale": provider_selection["role_rationale"],
        })
        return [item]


    # A governed subject-family policy may nominate a complementary candidate
    # set with explicit CORE/CONDITIONAL roles. It is evaluated before broad
    # lexical/semantic ranking, but exact-query authority above remains exclusive.
    try:
        from decision_rights_candidate_policy import select_policy_candidates
        policy_selection = select_policy_candidates(query, candidates)
    except Exception as exc:
        _TELEMETRY_LOG.warning(
            "decision-rights candidate policy unavailable; preserving ordinary selector: %s",
            type(exc).__name__,
        )
        policy_selection = None
    if policy_selection is not None:
        policy_payload = []
        for entry in policy_selection[:limit]:
            item = _lesson_candidate_payload(entry["lesson"], None, exact=False)
            item.update({
                "match_basis": "governed_decision_rights_policy",
                "role": entry["role"],
                "activation_condition": entry["activation_condition"],
                "role_rationale": entry["role_rationale"],
            })
            policy_payload.append(item)
        return policy_payload

    # Community freedom/responsibility trade-offs have a separate, narrow
    # governed policy. It selects only registry lessons already approved for
    # runtime transfer and never initializes the semantic model.
    try:
        from community_tradeoff_candidate_policy import select_community_tradeoff_candidates
        community_selection = select_community_tradeoff_candidates(query, candidates)
    except Exception as exc:
        _TELEMETRY_LOG.warning(
            "community trade-off candidate policy unavailable; preserving ordinary selector: %s",
            type(exc).__name__,
        )
        community_selection = None
    if community_selection is not None:
        policy_payload = []
        for entry in community_selection[:limit]:
            item = _lesson_candidate_payload(entry["lesson"], None, exact=False)
            item.update({
                "match_basis": "governed_community_tradeoff_policy",
                "role": entry["role"],
                "activation_condition": entry["activation_condition"],
                "role_rationale": entry["role_rationale"],
            })
            policy_payload.append(item)
        return policy_payload

    query_terms = _tokens(query)
    if len(query_terms) < 2:
        return []

    # Compatibility baseline: preserve the existing, audited lexical selector
    # exactly whenever it has a match. Semantic retrieval is additive recovery,
    # not a replacement that can reorder or erase proven outcomes.
    normalized_query_terms = _concept_terms(query)
    lexical_ranked = []
    for item in candidates:
        shared_signature = normalized_query_terms & item.get("signature_terms", set())
        subject_terms = item.get("subject_terms")
        if not subject_terms:
            subject_terms = _lesson_subject_signature(item)
        shared_subject = normalized_query_terms & subject_terms
        shared_variant = normalized_query_terms & item.get("variant_terms", set())
        shared_family = normalized_query_terms & item.get("reasoning_terms", set())
        # Reasoning-family vocabulary and generic causal/system terms may
        # improve semantic description, but cannot establish subject identity.
        # Apply the same substantive-anchor rule used by semantic recovery;
        # otherwise lexical ranking can bypass that safeguard entirely.
        substantive_subject = shared_subject - _GENERIC_SUBJECT_ANCHORS
        if len(shared_signature) < 2 or not substantive_subject:
            continue
        coverage = len(shared_signature) / max(1, len(normalized_query_terms))
        if coverage < 0.20:
            continue
        score = min(
            0.94,
            0.42 + 0.08 * len(shared_signature)
            + 0.08 * len(shared_family) + 0.04 * len(shared_variant)
            + 0.12 * coverage,
        )
        # Low-confidence lexical resemblance is not enough to transfer a
        # governance lesson into an unrelated visitor domain.
        if score < 0.50:
            continue
        lexical_ranked.append((score, len(shared_signature), item["id"], item))
    lexical_ranked.sort(key=lambda row: (-row[0], -row[1], row[2]))
    if lexical_ranked:
        return [
            _lesson_candidate_payload(row[3], row[0])
            for row in lexical_ranked[:limit]
        ]

    # Semantic recovery only runs when the proven selector abstains. The first
    # cold BGE/ONNX initialization can take most of the visitor request budget.
    # Defer that one-time work until after this request's provider route; this
    # request preserves the established abstention behavior and later requests
    # receive the fully warmed semantic selector.
    try:
        from gold_star_semantic_retrieval import (
            rank_semantic_lessons,
            request_semantic_index_warmup,
            semantic_index_ready,
        )
        if not semantic_index_ready():
            requested = request_semantic_index_warmup()
            _TELEMETRY_LOG.info(
                "gold_star_semantic_retrieval deferred=cold_index "
                "warmup_requested=%s",
                str(bool(requested)).lower(),
            )
            return []
        semantic_scores = rank_semantic_lessons(query, candidates)
    except Exception as exc:
        _TELEMETRY_LOG.warning(
            "gold_star_semantic_retrieval unavailable; preserving legacy abstention: %s",
            type(exc).__name__,
        )
        return []

    ranked = []
    for item in candidates:
        semantic_score = float(semantic_scores.get(item["id"], 0.0))
        shared_signature = normalized_query_terms & item.get("signature_terms", set())
        shared_subject = normalized_query_terms & item.get("subject_terms", set())
        shared_variant = normalized_query_terms & item.get("variant_terms", set())
        shared_family = normalized_query_terms & item.get("reasoning_terms", set())
        # Generic systems/uncertainty vocabulary is not a substantive subject
        # anchor. It occurs across unrelated queries and can let a semantically
        # nearby broad lesson through on one token (e.g. "complex" -> complexity).
        substantive_subject = shared_subject - _GENERIC_SUBJECT_ANCHORS
        # Semantic similarity supplies the paraphrase bridge, but the anchor
        # must still be substantive reviewed subject metadata, never only
        # generic systems vocabulary or a broad reasoning-family label.
        if semantic_score < 0.65 or not substantive_subject:
            continue
        lexical_support = min(
            1.0,
            0.18 * len(shared_signature)
            + 0.12 * len(shared_variant)
            + 0.08 * len(shared_family),
        )
        score = min(0.97, 0.78 * semantic_score + 0.22 * lexical_support)
        # Similarity alone must clear a minimum combined relevance floor.
        if score < 0.50:
            continue
        ranked.append((score, semantic_score, len(shared_signature), item["id"], item))

    ranked.sort(key=lambda row: (-row[0], -row[1], -row[2], row[3]))
    if not ranked:
        return []
    if len(ranked) > 1 and ranked[0][0] - ranked[1][0] < 0.025:
        _TELEMETRY_LOG.info(
            "gold_star_semantic_retrieval abstain=ambiguous top=%s second=%s",
            ranked[0][3], ranked[1][3],
        )
        return []
    return [
        _lesson_candidate_payload(row[4], row[0])
        for row in ranked[:limit]
    ]


def select_lesson(
    query: str,
    *,
    required_capability: Optional[str] = None,
) -> Optional[Dict[str, Any]]:
    """Return one structural candidate without conflating retrieval with answer authority.

    Candidate-level exact records a normalized-question retrieval match.
    The legacy single-best interface exposes exact as permission to serve
    the frozen answer, which is independently granted by exact_answer_authority.
    Structural-only exact-query matches therefore remain guidance-only here.
    Their legacy ranking score remains the fuzzy ceiling for compatibility.
    """
    candidates = select_lesson_candidates(
        query, required_capability=required_capability, limit=1
    )
    if not candidates:
        return None
    selected = dict(candidates[0])
    if selected.get("exact") and not selected.get("exact_answer_authority"):
        selected["exact"] = False
        if selected.get("score") == 1.0:
            selected["score"] = 0.94
    return selected

def shadow_observation(
    query: str,
    *,
    request_id: Optional[str] = None,
    request_ledger_version: Optional[str] = None,
) -> Tuple[Optional[str], Optional[float]]:
    """Return minimal non-content metadata and emit a structured shadow event.

    Query text and Gold Star answer content are deliberately excluded from
    telemetry. Opaque request correlation permits joining retrieval to later
    exposure, provider, and delivery stages without retaining visitor content.
    This function remains observation-only and cannot affect composition.
    """
    correlation = ""
    safe_request_id = str(request_id or "").strip()
    if re.fullmatch(r"[0-9a-f]{32}", safe_request_id):
        correlation = " request_id=" + safe_request_id
        version = str(request_ledger_version or "").strip()
        if version:
            correlation += " request_ledger_version=" + version

    selected = select_lesson(query)
    if not selected:
        message = "gold_star_shadow match=abstain" + correlation
        print(message, flush=True)
        _TELEMETRY_LOG.info(message)
        return None, None
    benchmark_id = str(selected["benchmark_id"])
    score_value = selected.get("score")
    score = float(score_value) if isinstance(score_value, (int, float)) else None
    match_kind = (
        "governed_policy"
        if selected.get("match_basis") in {
            "governed_decision_rights_policy",
            "governed_community_tradeoff_policy",
            "governed_provider_exhaustion_policy",
        }
        else ("exact" if bool(selected.get("exact")) else "cross_question")
    )
    score_field = f" score={score:.3f}" if score is not None else " score=not_scored"
    message = (
        f"gold_star_shadow match=matched benchmark_id={benchmark_id}"
        + score_field + f" kind={match_kind}" + correlation
    )
    print(message, flush=True)
    _TELEMETRY_LOG.info(message)
    return benchmark_id, score


_PRESENT_MOMENT_BENCHMARK_ID = (
    "general-guide-present-moment-body-environment-orientation-2026-12-02"
)


def _present_moment_structural_candidate(query: str) -> Optional[Dict[str, Any]]:
    """Admit one reviewed present-moment contributor without general retrieval.

    This path is intentionally narrow. It grants structural-guidance exposure
    only; it never grants exact-answer, deterministic-fallback, doorway, or
    canonical response authority. The contract, canonical registry, quality
    gate, and qualitative transfer review must all agree.
    """
    try:
        from present_moment_orientation_contract import (
            is_present_moment_orientation_question,
        )
    except Exception as exc:
        _TELEMETRY_LOG.warning(
            "present_moment_contract unavailable; preserving abstention: %s",
            type(exc).__name__,
        )
        return None

    if not is_present_moment_orientation_question(query):
        return None

    matches = [
        item for item in _LESSONS
        if item.get("id") == _PRESENT_MOMENT_BENCHMARK_ID
    ]
    if len(matches) != 1:
        return None
    lesson = matches[0]

    # Runtime structural contribution requires the exact reviewed capability
    # tuple. No other approval class or legacy projection may substitute.
    if (
        lesson.get("runtime_transfer") is not True
        or lesson.get("exact_answer_authority") is not False
        or lesson.get("deterministic_fallback_eligible") is not False
        or not str(lesson.get("transferable_discipline") or "").strip()
        or not str(lesson.get("abstention_boundary") or "").strip()
    ):
        return None

    try:
        canonical_payload = json.loads(
            _REGISTRY_PATH.read_text(encoding="utf-8")
        )
        canonical_records = [
            record for record in canonical_payload.get("records", [])
            if isinstance(record, dict)
            and record.get("benchmark_id") == _PRESENT_MOMENT_BENCHMARK_ID
        ]
        review_payload = json.loads(
            _TRANSFER_REVIEW_PATH.read_text(encoding="utf-8")
        )
        review_entries = [
            entry for entry in review_payload.get("entries", [])
            if isinstance(entry, dict)
            and entry.get("benchmark_id") == _PRESENT_MOMENT_BENCHMARK_ID
        ]
    except (OSError, ValueError, TypeError, AttributeError):
        return None

    if len(canonical_records) != 1 or len(review_entries) != 1:
        return None
    record, review = canonical_records[0], review_entries[0]
    capabilities = record.get("gold_star_capabilities")
    authorization = record.get("runtime_transfer_authorization")
    if (
        record.get("status") != "USER_APPROVED_GOLD_STANDARD"
        or record.get("runtime_transfer") is not True
        or not isinstance(authorization, dict)
        or authorization.get("authorized_by") != "user"
        or not isinstance(capabilities, dict)
        or capabilities.get("active_quality_contributor") is not True
        or capabilities.get("standalone_response_quality_exemplar") is not False
        or capabilities.get("exact_answer_authority") is not False
        or capabilities.get("deterministic_fallback_eligible") is not False
        or not gold_star_quality_admitted(record)
        or review.get("activation") != "active_quality_contributor"
        or review.get("reasoning_family")
            != "present_moment_observation_without_remote_claims"
        or not str(review.get("qualifying_context") or "").strip()
        or not str(review.get("transferable_discipline") or "").strip()
        or not str(review.get("abstention_boundary") or "").strip()
        or review.get("transfer_scope") !=
            "Structural guidance only. Preserve epistemic limits, separate direct observation from interpretation, invite direct sensory checking, and distinguish unknowns. Never reuse the approved answer text, examples, factual claims, or doorway."
    ):
        return None

    # Do not let the special-purpose structural admission replace exact answer
    # selection for this query or create an implicit answer/navigation decision.
    return {
        "benchmark_id": _PRESENT_MOMENT_BENCHMARK_ID,
        "reasoning_family": review["reasoning_family"],
        "discipline": review["transferable_discipline"],
        "abstention_boundary": review["abstention_boundary"],
        "score": 1.0 if _normalized_phrase(query) ==
            _normalized_phrase(record.get("query")) else None,
        "exact": False,
        "authority_mode": "structural_guidance_only",
        "exact_answer_authority": False,
        "deterministic_fallback_eligible": False,
        "candidates": [{
            "benchmark_id": _PRESENT_MOMENT_BENCHMARK_ID,
            "score": 1.0 if _normalized_phrase(query) ==
                _normalized_phrase(record.get("query")) else None,
            "exact": False,
            "match_basis": "reviewed_present_moment_contract",
            "role": "PRIMARY",
            "activation_condition": review["qualifying_context"],
            "role_rationale": "Dedicated contract and independently reviewed transfer approval both match this narrow question family.",
            "query": lesson["query"],
            "known_theme": lesson["known_theme"],
            "reasoning_family": review["reasoning_family"],
            "runtime_transfer": True,
            "discipline": review["transferable_discipline"],
            "transferable_discipline": review["transferable_discipline"],
            "abstention_boundary": review["abstention_boundary"],
        }],
    }


def active_quality_contribution(query: str) -> Optional[Dict[str, Any]]:
    """Return bounded, reviewed structural guidance for explicit provider adjudication."""
    present_moment = _present_moment_structural_candidate(query)
    if present_moment is not None:
        from gold_star_runtime_contract import validate_runtime_candidate_set
        validate_runtime_candidate_set(present_moment.get("candidates"))
        return present_moment
    # Exact-answer authority is not structural-transfer authority. Candidate
    # retrieval intentionally includes exact-answer-only records for frozen
    # answer delivery; this structural contribution path must independently
    # require the canonical runtime-transfer permission.
    candidates = [
        item for item in select_lesson_candidates(query, limit=4)
        if item.get("runtime_transfer") is True
    ]
    if not candidates:
        return None
    # Reconcile every visitor-facing candidate against canonical registry
    # identity and permissions before exposing it to provider composition.
    from gold_star_runtime_contract import validate_runtime_candidate_set
    runtime_contract = validate_runtime_candidate_set(candidates)
    if runtime_contract.get("status") != "validated":
        raise GoldStarRegistryIntegrityError("Gold Star runtime candidate contract did not validate.")
    # Ordinary retrieval retains its three-candidate compatibility budget.
    # Four are admitted only when the governed decision-rights policy requires
    # a conditional discipline in addition to the three core disciplines.
    if not any(item.get("match_basis") in {
        "governed_decision_rights_policy",
        "governed_community_tradeoff_policy",
        "governed_provider_exhaustion_policy",
    } for item in candidates):
        candidates = candidates[:3]
    primary = candidates[0]
    discipline = str(primary.get("transferable_discipline") or "").strip()
    if not discipline:
        return None
    primary_score = primary.get("score")
    contribution = {
        "benchmark_id": primary["benchmark_id"],
        "reasoning_family": primary.get("reasoning_family", ""),
        "discipline": discipline,
        "abstention_boundary": primary.get("abstention_boundary", ""),
        "score": float(primary_score) if isinstance(primary_score, (int, float)) else None,
        "exact": bool(primary.get("exact")),
        "authority_mode": "structural_guidance_only",
        "candidates": [
            {
                "benchmark_id": item["benchmark_id"],
                "score": item["score"],
                "exact": item["exact"],
                "match_basis": item.get("match_basis", "ranked_retrieval"),
                "role": item.get("role", ""),
                "activation_condition": item.get("activation_condition", ""),
                "role_rationale": item.get("role_rationale", ""),
                "query": item["query"],
                "known_theme": item["known_theme"],
                "reasoning_family": item["reasoning_family"],
                "discipline": item["transferable_discipline"],
                "abstention_boundary": item["abstention_boundary"],
            }
            for item in candidates
        ],
    }
    score_label = f"{primary_score:.3f}" if isinstance(primary_score, (int, float)) else "governed_policy"
    print(
        f"gold_star_quality candidates={len(candidates)} "
        f"top={primary['benchmark_id']} score={score_label}",
        flush=True,
    )
    return contribution

def deterministic_fallback_contribution(query: str) -> Optional[Dict[str, Any]]:
    """Return reviewed guidance only when the Gold Star explicitly permits deterministic use.

    Exact matches are accepted; cross-question analogues require a stronger
    confidence floor. Only structural discipline and its boundary are returned.
    """
    # An exact approved benchmark is an explicit capability boundary. If that
    # exact exemplar is not deterministic-fallback eligible, do not let a looser
    # cross-question analogue override its declared authority.
    exact = [x for x in _LESSONS if _normalized_phrase(x["query"]) == _normalized_phrase(query)]
    if exact:
        if len(exact) != 1 or not exact[0].get("deterministic_fallback_eligible"):
            return None
    selected = select_lesson(query, required_capability="deterministic_fallback_eligible")
    if not selected:
        return None
    score = float(selected.get("score") or 0.0)
    if not selected.get("exact") and score < 0.65:
        return None
    # The community-project accounting lesson has a deliberately narrow
    # qualifying context. Generic benefit/cost language is not enough to move
    # an ordinary stakeholder conflict into project-economics guidance.
    if selected.get("reasoning_family") == "community_project_economic_accounting_and_shared_resource_stewardship":
        project_scope = re.search(
            r"\b(?:community project|project|cooperative|volunteer|shared resources?|common resources?|financial returns?|economic contribution|lifecycle costs?|maintenance|labor hours?|local value)\b",
            str(query or "").casefold(),
        )
        if not project_scope:
            return None

    discipline = str(selected.get("transferable_discipline") or "").strip()
    boundary = str(selected.get("abstention_boundary") or "").strip()
    if not discipline or not boundary:
        return None
    return {
        "benchmark_id": str(selected.get("benchmark_id") or ""),
        "score": score,
        "reasoning_family": str(selected.get("reasoning_family") or ""),
        "discipline": discipline,
        "abstention_boundary": boundary,
        "authority_mode": "deterministic_structural_guidance_only",
    }


def apply_deterministic_fallback_guidance(query: str, response: str) -> str:
    """Preserve authored deterministic prose; never paste a lesson into paragraph three.

    Deterministic recoveries are pre-authored answer templates, not generative
    prompts. A Gold Star may inform their design and regression criteria, but
    appending its discipline and abstention text to an existing answer creates
    a fourth cognitive move inside the conclusion and can import an unrelated
    exemplar's subject. Exact Gold Star answers retain their separate registry
    authority; cross-question deterministic guidance is therefore non-mutating.
    """
    return str(response or "").strip()
