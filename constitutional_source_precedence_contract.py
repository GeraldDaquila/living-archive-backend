"""Bounded answer contract for T4 Codex / public Living Archive divergence questions.

The T4 Codex is the constitutional source; the public Living Archive explanation
is its translation layer. This contract explains that hierarchy while requiring
the exact texts to be retrieved before adjudicating a particular discrepancy.
"""
from __future__ import annotations

import re
from typing import Any, Dict, Optional

VERSION = "1.0.0"


def is_t4_source_precedence_question(question: str) -> bool:
    text = re.sub(r"\s+", " ", str(question or "")).strip().casefold()
    return bool(
        re.search(r"\bt4\b", text)
        and re.search(r"\b(?:codex|codices)\b", text)
        and re.search(r"\b(?:public explanation|living archive|translation)\b", text)
        and re.search(r"\b(?:differ|discrepancy|conflict|which source governs|governs)\b", text)
    )


def build_t4_source_precedence_answer() -> str:
    return (
        "The original T4 Codex governs. It is the constitutional source text; the public "
        "Living Archive explanation is a translation for readers, not a replacement source "
        "with authority to amend or override the Codex. A public explanation may clarify or "
        "make the source more accessible, but it cannot silently change the source's meaning.\n\n"
        "This hierarchy is grounded in two published method references. The Constitutional "
        "Retrieval Protocol identifies dedicated constitutional codices as primary constitutional "
        "sources and places public translation after constitutional recovery. The Living Archive "
        "Constitutional Register states that it does not replace the originating source writings; "
        "it recovers and presents their enduring architecture in a stable public vocabulary. "
        "See the [Constitutional Retrieval Protocol](https://geralddaquila.com/constitutional-retrieval-protocol/) "
        "and the [Living Archive Constitutional Register](https://geralddaquila.com/living-archive-constitutional-register/). "
        "These references establish the hierarchy and translation method, not the content of an "
        "unspecified Codex passage.\n\n"
        "First, retrieve the exact T4 passage and the exact public explanation, including "
        "their titles, versions, and surrounding context. Compare the claims rather than "
        "relying on a remembered summary. Determine whether the difference is a matter of "
        "plain-language simplification, omitted qualification, interpretive expansion, or "
        "a substantive contradiction. Keep the Codex's wording intact throughout.\n\n"
        "If the public explanation is incomplete or inaccurate, correct the translation "
        "layer and record the change with links to the source passage, the previous wording, "
        "the corrected wording, and the reason for the correction. Do not revise the Codex "
        "through an editorial update to the public explanation. If the source passage itself "
        "is ambiguous, preserve that ambiguity and refer the question to the appropriate "
        "constitutional review process rather than inventing a resolution.\n\n"
        "The governing rule is therefore: source first, translation second, application "
        "third. A discrepancy should be made visible and traceable, not harmonized silently. "
        "This answer states the source hierarchy; deciding what a particular discrepancy "
        "means still requires retrieval and comparison of the exact texts."
    )


def _complete_answer(response: str) -> bool:
    text = re.sub(r"\s+", " ", str(response or "")).strip().casefold()
    requirements = (
        r"\bt4 codex\b",
        r"\b(?:constitutional source|source text)\b",
        r"\btranslation layer\b",
        r"\bexact (?:t4 )?passage\b",
        r"\b(?:simplification|omitted qualification|interpretive expansion|substantive contradiction)\b",
        r"\b(?:correct|correction)\b.{0,180}\b(?:translation|public explanation)\b|\b(?:translation|public explanation)\b.{0,180}\b(?:correct|correction)\b",
        r"\b(?:traceable|record the change|recorded)\b",
        r"\b(?:do not|cannot|cannot silently)\b.{0,100}\b(?:change|override|revise)\b",
        r"\b(?:ambiguous|ambiguity)\b.{0,180}\b(?:preserve|review|resolve)\b|\b(?:preserve|review)\b.{0,180}\b(?:ambiguous|ambiguity)\b",
        r"\b(?:title|version|surrounding context)\b",
        r"\b(?:source first|translation second|application third)\b",
    )
    return len(text) >= 500 and all(re.search(pattern, text) for pattern in requirements)


def enforce_t4_source_precedence_response(
    question: str, response: Any
) -> Optional[Dict[str, str]]:
    if not is_t4_source_precedence_question(question):
        return None
    if _complete_answer(str(response or "")):
        return None
    answer = build_t4_source_precedence_answer()
    if not _complete_answer(answer):
        raise RuntimeError("Built-in T4 source-precedence answer failed its output contract.")
    return {
        "response": answer,
        "provider": "bounded_t4_source_precedence_contract",
        "model": "deterministic-output-contract",
        "reason": "provider_composition_failed_t4_source_precedence_contract",
    }


__all__ = [
    "is_t4_source_precedence_question",
    "build_t4_source_precedence_answer",
    "enforce_t4_source_precedence_response",
]
