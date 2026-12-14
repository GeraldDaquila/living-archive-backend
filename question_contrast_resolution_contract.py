"""Query-sensitive substantive answer obligations for contrast questions.

This contract rejects a captured generic process shell for contrast questions.
It deliberately does not attempt a broad lexical semantic grading of answers.
"""
from __future__ import annotations

import re
from typing import Any, Dict

_CONTRAST = re.compile(
    r"\\b(?:rather than|instead of|different from|versus|vs\\.?|difference between|distinguish(?:ing)?|contrast(?:ing)?|compared with)\\b",
    re.IGNORECASE,
)


def evaluate_contrast_resolution(query: Any, answer: Any) -> Dict[str, Any]:
    q = re.sub(r"\\s+", " ", str(query or "")).strip()
    a = re.sub(r"\\s+", " ", str(answer or "")).strip()
    if not q or not a or not _CONTRAST.search(q):
        return {"status": "not_applicable", "reason": "not_a_contrast_question"}

    # Narrowly target the known screenshot failure: a question-echo followed
    # by generic evidence/process advice, rather than a substantive distinction.
    generic_process_shell = bool(re.search(
        r"\\b(?:the question about|this question)\\b.{0,180}\\b(?:can be approached|should be approached|can be answered)\\b"
        r"|\\b(?:first identifying the main issue|the next step is to examine|ask which evidence would distinguish)\\b",
        a.casefold(),
    ))
    if generic_process_shell:
        return {
            "status": "fail",
            "reason": "generic_process_template_repeats_question_without_resolving_contrast",
            "semantic_certification": False,
        }

    # This lexical contract cannot reliably prove semantic resolution. Leave
    # other answers to the established response floor / semantic pathways;
    # do not create new fail-closed behavior from phrase heuristics.
    return {"status": "not_applicable", "reason": "no_known_generic_process_shell"}
