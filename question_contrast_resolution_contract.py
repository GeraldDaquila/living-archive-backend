"""Query-sensitive substantive answer obligations for contrast questions.

This contract checks whether an answer resolves the distinction the visitor
actually asked about. It does not prescribe universal sections, length, or
paragraph count, and it is not Gold Star approval or semantic certification.
"""
from __future__ import annotations

import re
from typing import Any, Dict

_CONTRAST = re.compile(
    r"\b(?:rather than|instead of|different from|versus|vs\.?|difference between|distinguish(?:ing)?|contrast(?:ing)?|compared with)\b",
    re.IGNORECASE,
)
_RELATIONAL_EXPLANATION = re.compile(
    r"\b(?:whereas|while|by contrast|the difference|differ(?:s|ent|ence)?|unlike|because|means that|"
    r"rather than|instead|when .* but|not simply|not just)\b",
    re.IGNORECASE,
)


def evaluate_contrast_resolution(query: Any, answer: Any) -> Dict[str, Any]:
    """Fail only contrast-form questions whose two sides and relation are absent."""
    q = re.sub(r"\s+", " ", str(query or "")).strip()
    a = re.sub(r"\s+", " ", str(answer or "")).strip()
    if not q or not a or not _CONTRAST.search(q):
        return {"status": "not_applicable", "reason": "not_a_contrast_question"}

    # Preserve each side as the question phrased it. Require the answer to
    # address both sides, allowing concise paraphrases for common contrasts.
    match = re.search(
        r"(.+?)\s+(?:rather than|instead of|versus|vs\.?|compared with)\s+(.+?)(?:[?.!]|$)",
        q,
        re.IGNORECASE,
    )
    if not match:
        match = re.search(r"(.+?)\s+between\s+(.+?)\s+and\s+(.+?)(?:[?.!]|$)", q, re.IGNORECASE)
        if match:
            sides = (match.group(2), match.group(3))
        else:
            return {"status": "not_applicable", "reason": "contrast_sides_not_parseable"}
    else:
        sides = (match.group(1), match.group(2))

    def meaningful_terms(side: str) -> list[str]:
        words = re.findall(r"[a-z][a-z-]{3,}", side.casefold())
        stop = {"what", "makes", "does", "mean", "when", "with", "from", "into", "that", "this", "rather", "instead", "than", "versus", "compared"}
        return [word for word in words if word not in stop][-3:]

    terms = [meaningful_terms(side) for side in sides]
    folded = a.casefold()

    # A visitor answer that simply quotes the contrast in a framing sentence
    # and then gives generic research-process advice has not resolved it.
    # Detect the known generic shell by its process-only language, independent
    # of the fact that it repeats both contrast terms from the question.
    generic_process_shell = bool(re.search(
        r"\b(?:the question about|this question)\b.{0,180}\b(?:can be approached|should be approached|can be answered)\b"
        r"|\b(?:first identifying the main issue|the next step is to examine|ask which evidence would distinguish)\b",
        folded,
    ))
    if generic_process_shell:
        return {
            "status": "fail",
            "reason": "generic_process_template_repeats_question_without_resolving_contrast",
            "side_term_coverage": [False, False],
            "relational_explanation": False,
            "semantic_certification": False,
        }
    addressed = [bool(side_terms) and any(term in folded for term in side_terms) for side_terms in terms]
    relation = bool(_RELATIONAL_EXPLANATION.search(folded))
    if all(addressed) and relation:
        return {
            "status": "pass",
            "reason": "both_contrast_sides_and_relation_addressed",
            "side_term_coverage": addressed,
            "relational_explanation": True,
        }
    return {
        "status": "fail",
        "reason": "contrast_answer_missing_requested_distinction",
        "side_term_coverage": addressed,
        "relational_explanation": relation,
        "semantic_certification": False,
    }
