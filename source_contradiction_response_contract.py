"""Output-level contract for the Guide's source-contradiction method task.

This is a bounded general critical-reading method, not Archive doctrine. It is
kept separate from prompt construction and doorway selection so a retrieved
resource miss cannot replace an answerable method request with an Archive-only
limitation.
"""
from __future__ import annotations

import re
from typing import Any, Dict, Optional


def is_source_contradiction_method_question(question: str) -> bool:
    """Recognize requests for checks before concluding that a source conflicts."""
    text = re.sub(r"\s+", " ", str(question or "")).strip().casefold()
    return bool(
        re.search(r"\b(?:sources?|passages?|documents?|texts?|claims?|statements?)\b", text)
        and re.search(
            r"\b(?:contradict(?:ion|ory|s)?|inconsistent|inconsistency|conflict)\b",
            text,
        )
        and re.search(r"\b(?:check|test|before|how|what|when|call(?:ing)?|decid)\b", text)
    )


def _has_response_requirements(response: str) -> bool:
    text = re.sub(r"\s+", " ", str(response or "")).strip().casefold()
    if len(text) < 450:
        return False

    # Reject the observed paraphrase/retrieval-only non-answer, even when a
    # retrieval message is attached to some otherwise plausible prose.
    nonanswer_markers = (
        r"\byour question asks\b",
        r"\bi did not identify a directly relevant archive resource\b",
        r"\bno (?:directly )?relevant archive resource\b",
        r"\bthat gives you a starting point\b",
        r"\bplease try rephrasing your question\b",
        r"\bcould not provide an answer that met",
    )
    if any(re.search(pattern, text) for pattern in nonanswer_markers):
        return False

    requirements = (
        r"\b(?:meaning|sense|referent)\b",
        r"\bprovenance\b",
        r"\bcounterevidence\b",
        r"\balternative explanations?\b",
        r"\b(?:time|temporal)\b.{0,180}\b(?:scope|context|condition|population)\b|\b(?:scope|context|condition|population)\b.{0,180}\b(?:time|temporal)\b",
        r"\b(?:qualif(?:y|ies|ication)|limit(?:s|ation)?|exception|condition)\b",
        r"\b(?:within the source|internal(?:ly)?|external expectation|outside expectation|external standard)\b",
        r"\b(?:reconcil|fair reading|surrounding context|contextual reading)\b",
        r"\b(?:established contradiction|contradiction is established|genuine contradiction)\b",
        r"\b(?:apparent conflict|apparent contradiction|resolvable conflict|resolvable contradiction)\b",
        r"\b(?:unresolved|insufficient evidence|evidence is insufficient)\b",
    )
    return all(re.search(pattern, text) for pattern in requirements)


def build_source_contradiction_method_answer() -> str:
    """Return a complete general method without asserting Archive-specific doctrine."""
    return (
        "Before calling a source contradictory, compare the claims themselves—not "
        "just the words that make them sound inconsistent. You need the relevant "
        "passages and enough surrounding context to test whether they make "
        "incompatible claims under the same conditions.\n\n"
        "1. **Check meaning and referents.** Establish what each key term refers to "
        "and how each claim uses it. The same word can carry different meanings, "
        "levels, or reference points in different passages.\n\n"
        "2. **Match the conditions.** Compare the time period, scope, population, "
        "context, and conditions of each claim. A statement about one period, group, "
        "scale, or circumstance does not automatically conflict with a broader or "
        "differently bounded statement.\n\n"
        "3. **Look for qualifications and exceptions.** Check whether one passage "
        "limits, qualifies, narrows, or makes an exception to the other. An apparent "
        "opposition may disappear once those conditions are included.\n\n"
        "4. **Locate the conflict.** Ask whether the claims conflict with each other "
        "inside the source, or whether one claim merely conflicts with an external "
        "expectation, interpretation, or standard. Those are different judgments.\n\n"
        "5. **Preserve provenance and test the evidence.** Keep each claim attached to "
        "its exact source, author or issuing body, date, location in the source, "
        "and the context in which it was made. Record what was directly stated, "
        "what was inferred, and what remains unverified. Then look for counterevidence "
        "that could weaken either interpretation, and consider alternative explanations "
        "such as changed definitions, different populations, revised policy, or "
        "different reporting conditions. Do not select only the evidence that supports "
        "the preferred account. Ask explicitly what evidence supports each claim, what evidence challenges it, and what additional evidence would resolve the disagreement.\n\n"
        "6. **Attempt a fair reconciliation.** Read both passages in their original "
        "surrounding context. Test whether a reasonable interpretation preserves "
        "their wording and context while allowing both claims to be true. Do not "
        "invent qualifications that the source does not support.\n\n"
        "**Decision rule.** Call it an established contradiction only when the "
        "claims have the same meaning and referent, apply under the same conditions, "
        "and still cannot both be true. Call it an apparent or resolvable conflict "
        "when a difference in meaning, scope, timing, qualification, or context "
        "explains the tension. Leave it unresolved when the necessary passages or "
        "evidence are incomplete or the conflict cannot yet be settled.\n\n"
        "**Grounding note.** These are general critical-reading checks. They do not, "
        "by themselves, establish that the Living Archive has a formally adopted "
        "source-contradiction procedure. Any Archive-specific claim would need to "
        "be tied to a verified canonical source that actually sets out that method."
    )


def enforce_source_contradiction_response_contract(
    question: str,
    response: Any,
) -> Optional[Dict[str, str]]:
    """Replace only a failed source-contradiction method response with a bounded one."""
    if not is_source_contradiction_method_question(question):
        return None
    text = str(response or "")
    if _has_response_requirements(text):
        return None
    answer = build_source_contradiction_method_answer()
    if not _has_response_requirements(answer):
        raise RuntimeError("Built-in source-contradiction method answer failed its output contract.")
    return {
        "response": answer,
        "provider": "bounded_source_contradiction_method_contract",
        "model": "deterministic-output-contract",
        "reason": "provider_composition_failed_source_contradiction_output_contract",
    }


__all__ = [
    "is_source_contradiction_method_question",
    "build_source_contradiction_method_answer",
    "enforce_source_contradiction_response_contract",
]
