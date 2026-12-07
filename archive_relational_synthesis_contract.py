"""Structural answer contract for explaining Archive relational synthesis.

This is shared conceptual-answer guidance, not a question-specific answer,
source claim, retrieval rule, or Gold Star runtime authority.
"""

import re


_ARCHIVE_RELATIONAL_SYNTHESIS_QUESTION = re.compile(
    r"\b(?:archive|living archive|knowledge|sources?|fragments?|fragmentation|"
    r"essays?|perspectives?|evidence|material)\b",
    re.I,
)
_COHERENCE_OR_COMPLEXITY_QUESTION = re.compile(
    r"\b(?:coheren(?:t|ce)|synthesi[sz](?:e|ing|s)|understanding|"
    r"connect(?:ion|ing|ions)|relat(?:e|ion|ionship|ionships)|"
    r"fragmentation|fragmented|complexity|without erasing|"
    r"without flattening|weav(?:e|ing) together)\b",
    re.I,
)


def is_archive_relational_synthesis_question(question: str) -> bool:
    """Return true for Archive/source-fragment relational synthesis questions."""
    text = str(question or "").strip()
    if not text:
        return False
    return bool(
        _ARCHIVE_RELATIONAL_SYNTHESIS_QUESTION.search(text)
        and _COHERENCE_OR_COMPLEXITY_QUESTION.search(text)
    )


def build_archive_relational_synthesis_instruction(question: str) -> str:
    """Return bounded method guidance only for the matching conceptual task."""
    if not is_archive_relational_synthesis_question(question):
        return ""
    return """ARCHIVE RELATIONAL SYNTHESIS — COHERENCE WITHOUT ERASURE:
When a visitor asks how the Archive makes fragmented material coherent without flattening its complexity, explain a traceable relationship method rather than relying on metaphors such as weaving or conversation alone. Coherence is a navigable map of relationships, not a single master narrative. Keep each fragment anchored to its source, context, claim, evidence, scope, and voice. Explain that material may be connected through shared questions, recurring patterns, complementary insights, tensions, or direct contradictions; do not treat these relationship types as interchangeable. Convergence is not proof, complementarity is not agreement, and contradiction must remain visible unless evidence genuinely resolves it. A synthesis should state what a connection supports and what it does not, preserve counter-views and uncertainty, and let readers return to source material to assess the interpretation. Give a concise reader-facing audit test when useful: trace each conclusion to its sources, check that context and scope remain intact, inspect counter-evidence and tensions, and ask whether uncertainty or dissent was hidden. Do not claim the Archive automatically preserves context, invent corpus examples or citations, or assert automated capabilities unsupported by the retrieved material. Distinguish a general explanation of sound synthesis practice from claims specifically established by Archive sources. Answer directly and proportionately; include a verified doorway only if it adds a distinct, relevant next step beyond the answer.""".strip()
