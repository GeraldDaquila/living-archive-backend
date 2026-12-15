"""Governed exact/semantic retrieval for approved canonical Gold Star answers.

Similarity is a retrieval signal, never approval authority. Only registry records
already approved for exact-answer delivery may enter this index. High-confidence
semantic matches return the record's frozen response verbatim; uncertain matches
abstain to ordinary composition. Structural lesson transfer remains a separate
pipeline and is not used as a source of canonical answer text.
"""
from __future__ import annotations

from functools import lru_cache
from typing import Any, Dict, List, Optional, Tuple

# Conservative initial operating thresholds. Tune only with reviewed, labeled
# query/near-miss pairs; do not lower merely to increase coverage.
SEMANTIC_MATCH_THRESHOLD = 0.88
SEMANTIC_MATCH_MARGIN = 0.06

# Quality adjudication is independent of owner approval and engineering admission.
# A failed, revoked, pending, or malformed disposition must never be promoted
# into current Gold Star answer authority by exact or semantic retrieval.
QUALITY_BLOCKING_STATES = {
    "FAIL_GOLD_STAR_QUALITY_REVIEW",
    "QUALITY_REVOKED_PENDING_REBUILD",
    "QUALITY_REVIEW_PENDING",
    "NEEDS_REBUILD",
    "NOT_ADMITTED",
}


def _current_quality_admitted(record: Dict[str, Any]) -> bool:
    if record.get("status") in QUALITY_BLOCKING_STATES:
        return False
    adjudication = record.get("quality_adjudication")
    if adjudication is None:
        # Preserve pre-v2 canonical records during migration; they are not
        # candidates for new admission. New approvals are independently gated
        # by audit_gold_star_question_families.py.
        return record.get("status") == "USER_APPROVED_GOLD_STANDARD"
    if not isinstance(adjudication, dict):
        return False
    if adjudication.get("status") != "PASS_GOLD_STAR_QUALITY_REVIEW":
        return False
    if adjudication.get("rubric_version") != "GOLD_STAR_ADAPTIVE_INTELLIGENCE_STANDARD_V2":
        return False
    if adjudication.get("reviewed_by") not in {
        "independent_quality_review",
        "user_and_independent_quality_review",
    }:
        return False
    if not __import__("re").fullmatch(r"\d{4}-\d{2}-\d{2}", str(adjudication.get("reviewed_at") or "")):
        return False
    if len(str(adjudication.get("criterion_level_rationale") or "").strip()) < 100:
        return False
    dimensions = {
        "prose", "structure", "coherence", "question_fit_and_competence",
        "discernment_and_epistemic_integrity", "resolution_and_practical_utility",
        "continuity_and_developmental_value", "adaptive_learning_integrity",
    }
    scores = adjudication.get("dimension_scores")
    if not isinstance(scores, dict) or set(scores) != dimensions:
        return False
    if any(type(score) not in (int, float) or score < 0 or score > 5 for score in scores.values()):
        return False
    return min(scores.values()) >= 3.5 and sum(scores.values()) / len(scores) >= 4.5


def _eligible(record: Dict[str, Any]) -> bool:
    capabilities = record.get("gold_star_capabilities") or {}
    return bool(
        record.get("status") == "USER_APPROVED_GOLD_STANDARD"
        and _current_quality_admitted(record)
        and capabilities.get("exact_answer_authority") is True
        and str(record.get("query") or "").strip()
        and str(record.get("expected_response") or "").strip()
    )


def resolve_canonical_gold_star_answer(
    question: str,
    standards: Dict[str, Dict[str, Any]],
    semantic_ranker=None,
    threshold: float = SEMANTIC_MATCH_THRESHOLD,
    margin: float = SEMANTIC_MATCH_MARGIN,
) -> Optional[Dict[str, Any]]:
    """Return frozen approved answer for exact/strong semantic match, else None.

    standards is the exact resolver's approved standards map. A record must
    explicitly carry Gold Star exact-answer capability and current quality
    admission. Exact normalized resolution remains first and retains its
    established normalization rules.
    """
    if not str(question or "").strip() or not isinstance(standards, dict):
        return None

    exact_resolver = None
    try:
        from general_guide_gold_standards import resolve_exact_gold_standard
        exact_resolver = resolve_exact_gold_standard
    except Exception:
        pass
    if exact_resolver is not None:
        exact = exact_resolver(question)
        if exact and _eligible(exact):
            return _delivery(exact, "exact")

    # Records explicitly scoped to exact-query-only serving must not enter
    # semantic retrieval. Their exact normalized question can still resolve
    # above, but no similarity score may broaden their approved answer scope.
    candidates = [
        record for record in standards.values()
        if isinstance(record, dict)
        and _eligible(record)
        and (record.get("gold_star_capabilities") or {}).get(
            "exact_question_only_serving"
        ) is not True
    ]
    if not candidates or semantic_ranker is None:
        return None

    try:
        scores = semantic_ranker(question, candidates)
    except Exception:
        return None
    ranked: List[Tuple[float, Dict[str, Any]]] = []
    for record in candidates:
        score = scores.get(str(record.get("benchmark_id") or ""))
        if isinstance(score, (int, float)):
            ranked.append((float(score), record))
    ranked.sort(key=lambda item: item[0], reverse=True)
    if not ranked or ranked[0][0] < threshold:
        return None
    if len(ranked) > 1 and ranked[0][0] - ranked[1][0] < margin:
        return None
    return _delivery(ranked[0][1], "semantic")


@lru_cache(maxsize=4)
def _canonical_question_vectors(candidate_signature: Tuple[Tuple[str, str], ...]):
    """Cache approved canonical question vectors per registry signature."""
    from gold_star_semantic_retrieval import _model, _unit
    model = _model()
    texts = [
        "Represent this sentence for searching relevant passages: " + question
        for _benchmark_id, question in candidate_signature
    ]
    vectors = list(model.embed(texts, batch_size=32))
    return {
        benchmark_id: _unit(vector)
        for (benchmark_id, _question), vector in zip(candidate_signature, vectors)
    }


def rank_canonical_gold_star_questions(query: str, candidates: List[Dict[str, Any]]) -> Dict[str, float]:
    """Rank approved exact-answer-authority canonical questions with shared BGE."""
    if not candidates:
        return {}
    from gold_star_semantic_retrieval import _model, _unit
    model = _model()
    query_vector = _unit(next(iter(model.embed([
        "Represent this sentence for searching relevant passages: " + str(query)
    ], batch_size=1))))
    signature = tuple(sorted(
        (
            str(item.get("benchmark_id") or ""),
            str(item.get("query") or ""),
        )
        for item in candidates
    ))
    vectors = _canonical_question_vectors(signature)
    return {
        str(item.get("benchmark_id") or ""): sum(
            left * right for left, right in zip(query_vector, vectors[str(item.get("benchmark_id") or "")])
        )
        for item in candidates
        if str(item.get("benchmark_id") or "") in vectors
    }


def _delivery(record: Dict[str, Any], match_type: str) -> Dict[str, Any]:
    """Build an explicit immutable-answer delivery envelope."""
    return {
        "matched": True,
        "match_type": match_type,
        "benchmark_id": str(record.get("benchmark_id") or ""),
        "canonical_question": str(record.get("query") or ""),
        "canonical_response": str(record.get("expected_response") or ""),
        "answer_authority": "USER_APPROVED_GOLD_STAR_EXACT_ANSWER_AUTHORITY",
        "verbatim_required": True,
        "semantic_similarity_is_not_authority": True,
    }
