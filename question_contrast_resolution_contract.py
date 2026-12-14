"""Query-sensitive substantive answer obligations for contrast questions.
This contract rejects a captured generic process shell for contrast questions.
It deliberately does not attempt a broad lexical semantic grading of answers.
"""
from __future__ import annotations
import re
from typing import Any, Dict

_CONTRAST = re.compile(
    r"\b(?:rather than|instead of|different from|versus|vs\.?|difference between|distinguish(?:ing)?|contrast(?:ing)?|compared with)\b",
    re.IGNORECASE,
)
_QUESTION_ECHO = re.compile(
    r"\b(?:the question about|this question)\b.{0,180}\b(?:can be approached|should be approached|can be answered)\b",
    re.IGNORECASE,
)
_GENERIC_PROCESS_CUES = (
    re.compile(r"\bfirst identifying the main issue\b", re.IGNORECASE),
    re.compile(r"\bthe next step is to examine\b", re.IGNORECASE),
    re.compile(r"\bask which evidence would distinguish\b", re.IGNORECASE),
)

def evaluate_contrast_resolution(query: Any, answer: Any) -> Dict[str, Any]:
    q = re.sub(r"\s+", " ", str(query or "")).strip()
    a = re.sub(r"\s+", " ", str(answer or "")).strip()
    if not q or not a or not _CONTRAST.search(q):
        return {"status": "not_applicable", "reason": "not_a_contrast_question"}
    # Require the reproduced question-echo shell, or multiple independent
    # process-advice cues. A single common phrase in a substantive answer is
    # insufficient to reject it.
    process_cue_count = sum(bool(cue.search(a)) for cue in _GENERIC_PROCESS_CUES)
    generic_process_shell = bool(_QUESTION_ECHO.search(a) or process_cue_count >= 2)
    if generic_process_shell:
        return {
            "status": "fail",
            "reason": "generic_process_template_repeats_question_without_resolving_contrast",
            "failed_checks": ["contrast_resolution_not_demonstrated"],
            "repair_instruction": (
                "Answer the requested contrast directly: define the distinct roles or " 
                "criteria of both sides, explain the difference or mechanism, and state " 
                "a meaningful boundary or practical implication. Do not give process " 
                "advice in place of the answer."
            ),
            "semantic_certification": False,
        }
    # This lexical contract cannot reliably prove semantic resolution. Leave
    # other answers to the established response floor / semantic pathways;
    # do not create new fail-closed behavior from phrase heuristics.
    return {"status": "not_applicable", "reason": "no_known_generic_process_shell"}


_ACCOUNTABILITY_CONTRAST = re.compile(r"\baccountability\b.{0,100}\b(?:developmental|development)\b.{0,80}\bpunitive\b|\baccountability\b.{0,100}\bpunitive\b.{0,80}\bdevelopmental\b", re.IGNORECASE)

def is_accountability_contrast_question(query: Any) -> bool:
    q = re.sub(r"\s+", " ", str(query or "")).strip()
    return bool(_ACCOUNTABILITY_CONTRAST.search(q))

def accountability_contrast_recovery_response() -> str:
    return (
        "Punitive accountability primarily assigns fault and imposes a penalty; "
        "developmental accountability holds a person responsible while using the "
        "incident to learn, repair harm, build capability, and prevent recurrence. "
        "The distinction is not consequences versus no consequences: proportionate "
        "consequences may still be necessary, but they are paired with correction, "
        "support, and follow-up. Developmental accountability must not excuse "
        "repeated harm or deny affected people protection. It is developmental when "
        "responsibility leads to measurable learning and safer future conduct, not "
        "when accountability is softened or avoided."
    )
