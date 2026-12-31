"""Terminal recovery for Living Archive evidence-insufficiency questions.

This is a bounded response contract, not a claim that retrieval occurred.
It distinguishes source absence, retrieval failure, and insufficient evidence.
"""
from __future__ import annotations

import re
from typing import Any, Dict, Optional

VERSION = "1.0.0"


def is_archive_evidence_insufficiency_question(question: Any) -> bool:
    text = re.sub(r"\s+", " ", str(question or "")).strip().casefold()
    archive = bool(re.search(r"\b(?:living archive|archive)\b", text))
    evidence_limit = bool(re.search(
        r"\b(?:not contain enough evidence|does not contain enough evidence|"
        r"insufficient evidence|not enough evidence|evidence is insufficient|"
        r"cannot establish|cannot answer confidently)\b", text
    ))
    asks_action = bool(re.search(
        r"\b(?:what should|how should|what must|what should it|what should use|"
        r"what should the guide|avoid doing|do|should)\b", text
    ))
    return archive and evidence_limit and asks_action


def build_archive_evidence_insufficiency_answer() -> str:
    return (
        "When the Living Archive does not contain enough verified evidence to answer a "
        "question confidently, USE should make the limit visible rather than manufacture "
        "certainty. It should separate what the retrieved material directly establishes, "
        "what can reasonably be inferred, what remains unknown, and whether the apparent "
        "gap is in the Archive itself or only in the material retrieved for this request. "
        "A failed search or missing result is not proof that the Archive contains no relevant "
        "source, and absence of evidence is not automatically evidence of absence. The "
        "relationship between these evidence states matters: a retrieval failure limits what "
        "can be said about the material found, while a verified source gap limits what the "
        "Archive itself can presently support. These conditions must not be treated as "
        "interchangeable, because one does not establish the other.\n\n"
        "USE should then state the narrowest conclusion the available evidence supports, "
        "identify the specific missing passage, source, qualification, or corroboration that "
        "prevents a stronger answer, and explain what would be needed to resolve the question. "
        "If the question depends on a particular Codex or canonical text, retrieve and inspect "
        "that exact source before making an Archive-specific claim. If the relevant material "
        "cannot be accessed or verified, say so plainly. Ask one focused clarification only "
        "when it would materially help locate or interpret the evidence.\n\n"
        "It should avoid inventing sources, quotations, locators, doctrines, or consensus; "
        "silently filling gaps with plausible-sounding LLM synthesis; presenting an inference "
        "as a canonical statement; treating search failure as proof of source absence; or "
        "returning a generic rephrase error when it can explain the limitation. LLM-generated "
        "analysis may organize or clarify a validated evidence base, but it is not Archive doctrine "
        "and cannot raise the evidence status of an unsupported claim. USE should answer the parts "
        "the evidence supports and identify the parts it cannot responsibly answer. State what is "
        "known, what is not known, and why the distinction matters. The responsible response is "
        "a bounded answer, "
        "a transparent statement of uncertainty, and a traceable path to the evidence still needed."
    )


def _complete(response: Any) -> bool:
    text = re.sub(r"\s+", " ", str(response or "")).strip().casefold()
    checks = (
        r"\b(?:directly establishes|established)\b",
        r"\b(?:inference|infer)\w*\b",
        r"\bunknown\b",
        r"\b(?:retriev|search)\w*\b",
        r"\b(?:missing passage|missing source|missing evidence|specific missing)\b",
        r"\b(?:cannot be accessed|cannot be verified|not verified|say so plainly)\b",
        r"\b(?:invent|manufactur|fabricat)\w*\b",
        r"\b(?:canonical|source)\b",
        r"\b(?:uncertainty|evidence still needed)\b",
        r"\b(?:general reasoning|general explanation)\b.{0,160}\b(?:not|rather than)\b.{0,100}\b(?:doctrine|archive position)\b|\b(?:not|rather than)\b.{0,100}\b(?:archive doctrine|canonical statement)\b",
        r"\b(?:answer|explain)\w*\b.{0,180}\b(?:supported|responsibly)\b",
        r"\b(?:failed search|missing result)\b.{0,180}\b(?:not proof|does not prove|not evidence)\b|\b(?:not proof|does not prove)\b.{0,180}\b(?:failed search|missing result)\b",
        r"\b(?:what is known|what is not known|why the distinction matters)\b",
        # Require an actual relational explanation, not just boundary keywords.
        r"\b(?:relationship|interaction|interplay|influence one another|affect one another)\b",
        r"\b(?:between|one another|in turn|other direction|interact)\b",
    )
    return len(text) >= 650 and all(re.search(pattern, text) for pattern in checks)


def _calibration_baseline_complete(response: Any) -> bool:
    """Accept the approved visitor baseline's equivalent evidence-boundary wording."""
    text = re.sub(r"\\s+", " ", str(response or "")).strip().casefold()
    checks = (
        r"\\b(?:directly establishes|established)\\b.{0,220}\\b(?:inferred|inference|interpreted)\\b",
        r"\\b(?:unknown|not known)\\b",
        r"\\b(?:general explanation|general reasoning)\\b.{0,160}\\b(?:rather than|not)\\b.{0,100}\\b(?:archive doctrine|living archive position|canonical statement)\\b",
        r"\\b(?:cannot yet be verified|cannot be verified|not verified)\\b",
        r"\\b(?:source or evidence is needed|what source|evidence is needed)\\b",
        r"\\b(?:avoid inventing|not invent|inventing)\\b",
        r"\\b(?:answer|answered)\\b.{0,180}\\b(?:responsibly|evidence supports|supported)\\b",
        r"\\bwhat is known\\b.{0,180}\\bwhat is not known\\b.{0,180}\\bwhy the distinction matters\\b",
    )
    return len(text) >= 650 and all(re.search(pattern, text) for pattern in checks)


def enforce_archive_evidence_insufficiency_response(
    question: Any, response: Any
) -> Optional[Dict[str, str]]:
    if not is_archive_evidence_insufficiency_question(question):
        return None
    if _complete(response) or _calibration_baseline_complete(response):
        return None
    answer = build_archive_evidence_insufficiency_answer()
    if not _complete(answer):
        raise RuntimeError("Archive evidence-insufficiency recovery failed its output contract.")
    return {
        "response": answer,
        "provider": "bounded_archive_evidence_insufficiency_contract",
        "model": "deterministic-output-contract",
        "reason": "provider_composition_failed_archive_evidence_boundary_contract",
    }


__all__ = [
    "VERSION",
    "is_archive_evidence_insufficiency_question",
    "build_archive_evidence_insufficiency_answer",
    "enforce_archive_evidence_insufficiency_response",
]
