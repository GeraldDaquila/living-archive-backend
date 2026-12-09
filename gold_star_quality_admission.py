"""Central fail-closed admission for Gold Star records across runtime consumers."""
from __future__ import annotations
import re
from typing import Any, Mapping

QUALITY_BLOCKING_STATES = frozenset({"FAIL_GOLD_STAR_QUALITY_REVIEW","QUALITY_REVOKED_PENDING_REBUILD","QUALITY_REVIEW_PENDING","NEEDS_REBUILD","NOT_ADMITTED"})
QUALITY_PASS = "PASS_GOLD_STAR_QUALITY_REVIEW"
RUBRIC = "GOLD_STAR_ADAPTIVE_INTELLIGENCE_STANDARD_V2"
DIMENSIONS = frozenset({"prose","structure","coherence","question_fit_and_competence","discernment_and_epistemic_integrity","resolution_and_practical_utility","continuity_and_developmental_value","adaptive_learning_integrity"})
REVIEWERS = frozenset({"independent_quality_review","user_and_independent_quality_review"})

def gold_star_quality_admitted(record: Mapping[str, Any]) -> bool:
    """Quality admission only; this never grants owner approval or runtime authority."""
    if not isinstance(record, Mapping) or str(record.get("status") or "").strip() in QUALITY_BLOCKING_STATES:
        return False
    adjudication = record.get("quality_adjudication")
    if adjudication is None:
        return record.get("status") == "USER_APPROVED_GOLD_STANDARD"  # legacy compatibility
    if not isinstance(adjudication, Mapping) or adjudication.get("status") != QUALITY_PASS:
        return False
    if adjudication.get("rubric_version") != RUBRIC or adjudication.get("reviewed_by") not in REVIEWERS:
        return False
    if not re.fullmatch(r"\\d{4}-\\d{2}-\\d{2}", str(adjudication.get("reviewed_at") or "")):
        return False
    if len(str(adjudication.get("criterion_level_rationale") or "").strip()) < 100:
        return False
    scores = adjudication.get("dimension_scores")
    if not isinstance(scores, Mapping) or set(scores) != DIMENSIONS:
        return False
    if any(type(v) not in (int,float) or v < 0 or v > 5 for v in scores.values()):
        return False
    return min(scores.values()) >= 3.5 and sum(scores.values()) / len(scores) >= 4.5
