"""Question-scoped conceptual contract for narrative as a sensemaking mechanism.

This contract improves the shared Guide composition path for narrative/sensemaking
questions without providing a canned answer or transferring Gold Star content.
"""
from __future__ import annotations

import re


def is_narrative_sensemaking_question(question: str) -> bool:
    """Identify conceptual questions about narrative's role in interpreting events."""
    q = str(question or "").casefold()
    narrative = bool(re.search(r"\b(?:narrative|story|stories)\b", q))
    sensemaking = bool(re.search(
        r"\b(?:sensemaking|sense making|meaning[- ]making|interpret(?:ation|ing)|"
        r"understand(?:ing)? events|making sense of)\b", q
    ))
    asks_role = bool(re.search(
        r"\b(?:role|how|help|shape|influence|function|use|contribute|matter)\b", q
    ))
    return narrative and sensemaking and asks_role


def build_narrative_sensemaking_instruction(question: str) -> str:
    """Return a bounded reasoning instruction only for this conceptual family."""
    if not is_narrative_sensemaking_question(question):
        return ""
    return (
        "NARRATIVE AS A SENSEMAKING MECHANISM:\n"
        "For a question about narrative's role in sensemaking, explain the mechanism rather "
        "than merely praising stories or listing their benefits. Show how narrative connects "
        "observations across time, gives events context and possible causal relations, makes "
        "stakes and actors legible, and helps a person or group form a provisional account "
        "that guides attention and action. Distinguish individual interpretation from shared "
        "narratives that coordinate expectations and collective response.\n"
        "Make the account concrete with one concise, clearly illustrative example (not a "
        "claimed real case or fabricated research finding). Explain that a narrative is a "
        "working map, not evidence by itself: selection and omission can hide alternatives, "
        "assign blame prematurely, overstate causal certainty, or create a tidy story that "
        "resists correction. State how to test it: identify what evidence supports it, what "
        "is omitted or still unknown, whose perspective is missing, what plausible alternative "
        "account fits the facts, and what observation would change the interpretation. "
        "Keep cognitive-science claims calibrated; do not invoke unnamed research as proof. "
        "Answer in natural, proportionate prose, not a mandatory checklist or specialist "
        "framework. Do not invent Living Archive doctrine, citations, or a doorway; canonical "
        "navigation remains independently verified and optional."
    )
