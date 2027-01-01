"""Central fail-closed admission for Gold Star records across runtime consumers."""
from __future__ import annotations
import re
import math
import hashlib
from datetime import date
from pathlib import Path
import json
from typing import Any, Mapping

QUALITY_ADMITTING_STATES = frozenset({"USER_APPROVED_GOLD_STANDARD"})
QUALITY_BLOCKING_STATES = frozenset({"FAIL_GOLD_STAR_QUALITY_REVIEW","QUALITY_REVOKED_PENDING_REBUILD","QUALITY_REVIEW_PENDING","NEEDS_REBUILD","NOT_ADMITTED"})
QUALITY_PASS = "PASS_GOLD_STAR_QUALITY_REVIEW"
RUBRIC_V2 = "GOLD_STAR_ADAPTIVE_INTELLIGENCE_STANDARD_V2"
RUBRIC_V3 = "GOLD_STAR_QUALITY_ADMISSION_RUBRIC_V3"
RUBRIC = RUBRIC_V2  # Existing v2 adjudications remain governed by their original contract.
DIMENSIONS = frozenset({"prose","structure","coherence","question_fit_and_competence","discernment_and_epistemic_integrity","resolution_and_practical_utility","continuity_and_developmental_value","adaptive_learning_integrity"})
CRITICAL_DIMENSIONS = frozenset({"question_fit_and_competence","discernment_and_epistemic_integrity","resolution_and_practical_utility"})
LEGACY_V2_REVIEWERS = frozenset({"independent_quality_review","user_and_independent_quality_review"})
OWNER_FINAL_ADJUDICATOR = "Gerald Daquila"
CANONICAL_REGISTRY_PATH = Path(__file__).resolve().parent / "docs" / "qa" / "gold_standard_registry.json"
OWNER_APPROVAL_PACKET_DIR = Path(__file__).resolve().parent / "docs" / "qa" / "owner_approval_packets"

def _index_canonical_records(records: Any) -> dict[str, list[Mapping[str, Any]]]:
    """Index one already-loaded canonical registry snapshot without losing duplicates."""
    indexed: dict[str, list[Mapping[str, Any]]] = {}
    if not isinstance(records, list):
        return indexed
    for record in records:
        if isinstance(record, Mapping):
            benchmark_id = str(record.get("benchmark_id") or "")
            if benchmark_id:
                indexed.setdefault(benchmark_id, []).append(record)
    return indexed


def _canonical_record_for(
    benchmark_id: str,
    canonical_records_by_id: Mapping[str, list[Mapping[str, Any]]] | None = None,
) -> Mapping[str, Any] | None:
    if not benchmark_id:
        return None
    try:
        if canonical_records_by_id is None:
            payload = json.loads(CANONICAL_REGISTRY_PATH.read_text(encoding="utf-8"))
            records = payload.get("records")
            if not isinstance(records, list):
                return None
            indexed = _index_canonical_records(records)
        else:
            indexed = canonical_records_by_id
        matches = indexed.get(benchmark_id, [])
        return matches[0] if len(matches) == 1 else None
    except (OSError, ValueError, TypeError, AttributeError):
        return None


def _canonical_quality_blocks(
    benchmark_id: str,
    canonical_records_by_id: Mapping[str, list[Mapping[str, Any]]] | None = None,
) -> bool:
    """Canonical revocation is authoritative over any stale legacy projection."""
    try:
        if canonical_records_by_id is None:
            payload = json.loads(CANONICAL_REGISTRY_PATH.read_text(encoding="utf-8"))
            records = payload.get("records")
            if not isinstance(records, list):
                return True
            indexed = _index_canonical_records(records)
        else:
            indexed = canonical_records_by_id
        matches = indexed.get(benchmark_id, [])
        if len(matches) != 1:
            return True
        canonical = matches[0]
        canonical_status = str(canonical.get("status") or "").strip()
        if canonical_status in QUALITY_BLOCKING_STATES or canonical_status not in QUALITY_ADMITTING_STATES:
            return True
        adjudication = canonical.get("quality_adjudication")
        if isinstance(adjudication, Mapping) and adjudication.get("status") != QUALITY_PASS:
            return True
        return False
    except (OSError, ValueError, TypeError, AttributeError):
        return True

def _valid_scores(scores: Any) -> bool:
    return isinstance(scores, Mapping) and set(scores) == DIMENSIONS and all(
        type(value) in (int, float) and math.isfinite(value) and 0 <= value <= 5
        for value in scores.values()
    )

def _v3_stage2_packet_passes(record: Mapping[str, Any], adjudication: Mapping[str, Any]) -> bool:
    """Require the canonical, artifact-bound Stage 2 owner decision at runtime."""
    benchmark_id = str(record.get("benchmark_id") or "").strip()
    if not benchmark_id:
        return False
    packet_path = OWNER_APPROVAL_PACKET_DIR / f"{benchmark_id}.json"
    try:
        packet = json.loads(packet_path.read_text(encoding="utf-8"))
        from scripts.validate_two_stage_approval import validate as validate_two_stage_packet
        if validate_two_stage_packet(packet):
            return False
    except (OSError, ValueError, TypeError, ImportError):
        return False
    if not isinstance(packet, Mapping) or packet.get("change_id") != benchmark_id:
        return False
    stage1 = packet.get("stage1_change_approval")
    bake = packet.get("bake")
    stage2 = packet.get("stage2_outcome_acceptance")
    if not all(isinstance(item, Mapping) for item in (stage1, bake, stage2)):
        return False
    if stage2.get("decision") != "ELEVATE_TO_GOLD_STAR" or stage2.get("owner") != OWNER_FINAL_ADJUDICATOR:
        return False
    if bake.get("visitor_query") != record.get("query"):
        return False
    if stage2.get("accepted_application_sha") != stage1.get("approved_artifact_sha"):
        return False
    if stage2.get("accepted_build_id") != bake.get("build_id"):
        return False
    if stage2.get("accepted_evidence_ref") != bake.get("evidence_ref"):
        return False
    if record.get("explicit_user_elevation_approval") is not True:
        return False
    if not str(record.get("elevation_approval_evidence") or "").strip():
        return False
    expected_question_hash = hashlib.sha256(str(record.get("query") or "").encode("utf-8")).hexdigest()
    expected_response_hash = hashlib.sha256(str(record.get("expected_response") or "").encode("utf-8")).hexdigest()
    return (
        adjudication.get("question_sha256") == expected_question_hash
        and adjudication.get("response_sha256") == expected_response_hash
    )


def _v3_adjudication_passes(
    record: Mapping[str, Any],
    adjudication: Mapping[str, Any],
    canonical_records_by_id: Mapping[str, list[Mapping[str, Any]]] | None = None,
) -> bool:
    if adjudication.get("rubric_version") != RUBRIC_V3:
        return False
    benchmark_id = str(record.get("benchmark_id") or "").strip()
    # V3 admission is tied to one canonical ledger identity; an unkeyed record
    # must never bypass the registry check merely because no ID was supplied.
    if not benchmark_id:
        return False
    canonical = _canonical_record_for(benchmark_id, canonical_records_by_id)
    if canonical is None:
        return False
    if canonical is not None:
        canonical_adjudication = canonical.get("quality_adjudication")
        if not isinstance(canonical_adjudication, Mapping):
            return False
        if canonical_adjudication.get("rubric_version") != RUBRIC_V3 or canonical_adjudication.get("status") != QUALITY_PASS:
            return False
        # Canonical adjudication is the single reviewed authority record. Matching
        # hashes alone are insufficient: consumers must not admit altered scores,
        # reviewer metadata, evidence, or rationales for the same answer/question.
        if dict(canonical_adjudication) != dict(adjudication):
            return False
        if canonical.get("explicit_user_elevation_approval") is not True or not str(canonical.get("elevation_approval_evidence") or "").strip():
            return False
    approval_record = _canonical_record_for(benchmark_id, canonical_records_by_id) or record
    if approval_record.get("explicit_user_elevation_approval") is not True or not str(
        approval_record.get("elevation_approval_evidence") or "").strip():
        return False
    for field in ("response_sha256", "question_sha256"):
        if not re.fullmatch(r"[0-9a-f]{64}", str(adjudication.get(field) or "")):
            return False
    for field in ("evidence_basis", "question_fit_summary"):
        if len(str(adjudication.get(field) or "").strip()) < 40:
            return False
    rationales = adjudication.get("dimension_rationales")
    if not isinstance(rationales, Mapping) or set(rationales) != DIMENSIONS:
        return False
    if any(len(str(rationales.get(d) or "").strip()) < 40 for d in DIMENSIONS):
        return False
    if not _valid_scores(adjudication.get("dimension_scores")):
        return False
    scores = adjudication["dimension_scores"]
    if min(scores.values()) < 4.0 or sum(scores.values()) / len(scores) < 4.6:
        return False
    return all(scores[d] >= 4.5 for d in CRITICAL_DIMENSIONS)

def gold_star_quality_admitted(
    record: Mapping[str, Any],
    canonical_records_by_id: Mapping[str, list[Mapping[str, Any]]] | None = None,
) -> bool:
    """Quality admission only; this never grants owner approval or runtime authority."""
    if not isinstance(record, Mapping) or str(record.get("status") or "").strip() in QUALITY_BLOCKING_STATES:
        return False
    benchmark_id = str(record.get("benchmark_id") or "").strip()
    if benchmark_id and _canonical_quality_blocks(benchmark_id, canonical_records_by_id):
        return False
    adjudication = record.get("quality_adjudication")
    if adjudication is None:
        return record.get("status") == "USER_APPROVED_GOLD_STANDARD"  # Legacy compatibility only.
    if not isinstance(adjudication, Mapping) or adjudication.get("status") != QUALITY_PASS:
        return False
    if adjudication.get("rubric_version") == RUBRIC_V3:
        if adjudication.get("adjudicated_by") != OWNER_FINAL_ADJUDICATOR:
            return False
        try:
            date.fromisoformat(str(adjudication.get("adjudicated_at") or ""))
        except ValueError:
            return False
    else:
        if adjudication.get("reviewed_by") not in LEGACY_V2_REVIEWERS:
            return False
        try:
            date.fromisoformat(str(adjudication.get("reviewed_at") or ""))
        except ValueError:
            return False
    if len(str(adjudication.get("criterion_level_rationale") or "").strip()) < 100:
        return False
    scores = adjudication.get("dimension_scores")
    if adjudication.get("rubric_version") == RUBRIC_V3:
        return _v3_adjudication_passes(record, adjudication, canonical_records_by_id)
    if adjudication.get("rubric_version") != RUBRIC_V2 or not _valid_scores(scores):
        return False
    return min(scores.values()) >= 3.5 and sum(scores.values()) / len(scores) >= 4.5


def gold_star_runtime_admitted(
    record: Mapping[str, Any],
    canonical_records_by_id: Mapping[str, list[Mapping[str, Any]]] | None = None,
) -> bool:
    """Runtime promotion gate, separate from owner-approved quality admission.

    A recorded owner elevation establishes the quality exemplar. Production/runtime
    capabilities additionally require the artifact-bound visitor bake and Stage 2
    acceptance packet. Runtime evidence is not a second owner-approval ceremony.
    """
    if not gold_star_quality_admitted(record, canonical_records_by_id):
        return False
    adjudication = record.get("quality_adjudication")
    # V2 and legacy records retain their pre-existing runtime contract. The
    # artifact-bound two-stage elevation packet is an additional V3 requirement;
    # do not retroactively impose V3 identity/packet requirements on older records.
    if not isinstance(adjudication, Mapping) or adjudication.get("rubric_version") != RUBRIC_V3:
        return True
    benchmark_id = str(record.get("benchmark_id") or "").strip()
    if not benchmark_id:
        return False
    canonical = _canonical_record_for(benchmark_id, canonical_records_by_id)
    if canonical is None:
        return False
    canonical_adjudication = canonical.get("quality_adjudication")
    if not isinstance(canonical_adjudication, Mapping) or dict(canonical_adjudication) != dict(adjudication):
        return False
    return _v3_stage2_packet_passes(canonical, canonical_adjudication)
