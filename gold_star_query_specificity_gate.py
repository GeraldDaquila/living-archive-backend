"""Fail-closed query-specificity gate for response-quality admission.

Deterministic lexical/recurrence screen, not a semantic judge. It can reject
generic answers and require human review; a pass is never Gold Star approval.
"""
from __future__ import annotations
import re
from collections.abc import Mapping, Sequence
from typing import Any

VERSION = "1.0"
GENERIC_TERMS = frozenset({
    "guide", "answer", "respond", "response", "question", "questions",
    "people", "person", "decision", "decisions", "responsibility",
    "responsibilities", "accountability", "consequence", "consequences",
    "outcome", "outcomes", "system", "systems", "change", "changes",
    "option", "options", "evidence", "context", "approach", "framework",
    "consider", "compare", "evaluate", "important", "should", "could",
    "would", "make", "made", "help", "use", "used", "ensure", "remain",
    "visible", "clear", "deliberately", "aware", "knowledge", "affected",
    "cost", "costs", "tradeoff", "tradeoffs", "authority", "human", "ai",
    "ethical", "ethics", "stewardship", "steward",
})
STOP = frozenset({
    "the", "and", "for", "with", "that", "this", "from", "into", "when",
    "where", "what", "how", "why", "who", "which", "can", "does", "not",
    "without", "rather", "than", "its", "their", "they", "them", "you",
    "your", "are", "was", "were", "has", "have", "had", "will", "about",
    "should", "would", "could", "must", "may", "might", "a", "an", "to",
    "of", "in", "on", "at", "by", "as", "is", "be", "it", "or", "if",
    "do", "did", "does", "all", "any", "each", "both", "against",
})
POLITICAL_CUES = frozenset({
    "political", "politics", "partisan", "partisanship", "neutrality",
    "ideology", "ideological", "faction", "polarized", "polarization",
    "policy", "rights", "constitutional", "government", "election",
    "false", "capture", "charged", "disputed", "viewpoint", "perspective",
})

def _tokens(text: Any) -> set[str]:
    return {t for t in re.findall(r"[a-z][a-z0-9-]*", str(text or "").casefold())
            if len(t) >= 3 and t not in STOP}

def _anchors(query: str) -> set[str]:
    return _tokens(query) - GENERIC_TERMS

def _overlap_ratio(left: set[str], right: set[str]) -> float:
    return len(left & right) / len(left) if left else 0.0

def evaluate_query_specificity(query: str, response: str, *,
        other_query_response_pairs: Sequence[Mapping[str, Any]] = ()) -> dict[str, Any]:
    """Screen answer specificity and recurrence; never self-certify quality."""
    q, a = str(query or "").strip(), str(response or "").strip()
    if not q or not a:
        return {"version": VERSION, "status": "fail_closed",
                "reason_codes": ["missing_query_or_response"],
                "query_anchor_count": 0, "answer_anchor_coverage": 0.0,
                "counterfactual_interchangeability": None, "gold_star_approval": False}
    anchors, answer_terms = _anchors(q), _tokens(a)
    political = anchors & POLITICAL_CUES
    covered = anchors & answer_terms
    coverage = _overlap_ratio(anchors, answer_terms)
    recurrence = []
    for pair in other_query_response_pairs:
        oq, oa = str(pair.get("query") or "").strip(), str(pair.get("response") or "").strip()
        if not oq or not oa or oq.casefold() == q.casefold():
            continue
        other_anchors = _anchors(oq)
        recurrence.append(max(_overlap_ratio(anchors, other_anchors),
                              _overlap_ratio(other_anchors, answer_terms)))
    max_recurrence = max(recurrence) if recurrence else None
    reasons = []
    if len(anchors) < 2: reasons.append("insufficient_distinct_query_anchors")
    if coverage < 0.25: reasons.append("query_specificity_failure")
    if political and not (political & answer_terms): reasons.append("political_subject_not_addressed")
    if max_recurrence is not None and max_recurrence >= 0.72:
        reasons.append("counterfactual_interchangeability")
    status = "fail" if reasons else "review_required"
    if not reasons: reasons.append("lexical_screen_pass_requires_semantic_human_review")
    return {
        "version": VERSION, "status": status, "reason_codes": reasons,
        "query_anchor_count": len(anchors), "covered_query_anchors": sorted(covered),
        "answer_anchor_coverage": round(coverage, 4),
        "political_query_anchor_count": len(political),
        "political_query_anchors_covered": sorted(political & answer_terms),
        "counterfactual_interchangeability": round(max_recurrence, 4) if max_recurrence is not None else None,
        "gold_star_approval": False,
        "interpretation": "Lexical pass is not semantic proof, human approval, held-out transfer, or live runtime quality certification.",
    }
