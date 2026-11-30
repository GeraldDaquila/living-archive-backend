"""Task contract for distinguishing inner urgency from soul direction.

The contract is deliberately limited to questions that explicitly ask about
urgency/fear/ambition/spiritual excitement in relation to soul direction.
"""
import re
from typing import Any, Dict

_VERSION = "1.0.0"

_SIGNAL_TERMS = {
    "urgency": re.compile(r"\b(?:urgency|urgent)\b", re.I),
    "fear": re.compile(r"\bfear\b", re.I),
    "ambition": re.compile(r"\bambition\b", re.I),
    "spiritual_excitement": re.compile(r"\bspiritual\s+excitement\b", re.I),
}


def is_soul_direction_discernment_question(question: str) -> bool:
    text = str(question or "")
    direction = re.search(r"\b(?:soul\s+direction|genuine\s+direction|inner\s+direction)\b", text, re.I)
    signals = sum(bool(pattern.search(text)) for pattern in _SIGNAL_TERMS.values())
    return bool(direction and signals >= 2)


def evaluate_soul_direction_discernment_response(question: str, response: str) -> Dict[str, Any]:
    applies = is_soul_direction_discernment_question(question)
    if not applies:
        return {"version": _VERSION, "applies": False, "passed": True, "missing": []}
    text = str(response or "")
    checks = {
        "urgency_explained": bool(re.search(r"\b(?:urgency|urgent)\b", text, re.I) and re.search(r"\b(?:pressure|immediate|act now|deadline)\b", text, re.I)),
        "fear_explained": bool(re.search(r"\bfear\b", text, re.I) and re.search(r"\b(?:threat|avoidance|danger|loss|protect)\w*\b", text, re.I)),
        "ambition_explained": bool(re.search(r"\bambition\b", text, re.I) and re.search(r"\b(?:achievement|recognition|status|reward|outcome)\b", text, re.I)),
        "spiritual_excitement_explained": bool(re.search(r"\bspiritual\s+excitement\b", text, re.I) and re.search(r"\b(?:intensity|novelty|inspiration|initial charge|emotional)\b", text, re.I)),
        "direction_distinguished_from_intensity": bool(re.search(r"\b(?:coherence|steady|persists|endures|over time)\b", text, re.I) and re.search(r"\b(?:reflection|responsibilit|consequence|ordinary life)\w*\b", text, re.I)),
        "self_inquiry_delivered": text.count("?") >= 2 and bool(re.search(r"\b(?:ask yourself|consider whether|notice whether|what would)\b", text, re.I)),
        "reversible_process_delivered": bool(re.search(r"\b(?:reversible|pause|observe|review|experiment)\b", text, re.I) and re.search(r"\b(?:over time|after|then|review|notice)\b", text, re.I)),
        "archive_boundary_preserved": bool(re.search(r"\bLiving Archive\b", text) and re.search(r"\b(?:does not offer|not Archive doctrine|general discernment)\b", text, re.I)),
        "visitor_agency_preserved": bool(re.search(r"\b(?:your own discernment|your judgment|you decide|not a diagnosis|cannot decide for you)\b", text, re.I)),
    }
    missing = [name for name, passed in checks.items() if not passed]
    return {"version": _VERSION, "applies": True, "passed": not missing, "missing": missing}


def build_soul_direction_discernment_recovery() -> str:
    """Deliver the required distinctions and a bounded self-discernment process."""
    return (
        "Urgency, fear, ambition, and spiritual excitement can overlap, but they are not the same signal. "
        "Urgency presses for immediate action: it can make delay feel intolerable, even when there is time to reflect. "
        "Fear organizes attention around a perceived threat or possible loss; it may be warning you about a real risk, "
        "or it may be urging avoidance before the situation is understood.\\n\\n"
        "Ambition is drawn toward an outcome such as achievement, recognition, status, or reward. "
        "That is not inherently wrong, but it is worth noticing whether the direction still matters when applause or "
        "the desired result is removed. Spiritual excitement can bring genuine inspiration, yet intensity, novelty, "
        "or a powerful initial charge can fade without becoming a durable direction.\\n\\n"
        "By contrast, what you call genuine soul direction may be less about emotional force and more about coherence "
        "that persists through reflection, ordinary responsibilities, and the consequences of acting. That does not "
        "make it infallible or prove that it comes from an external spiritual source. It means the pull can be examined "
        "without surrendering your own discernment or treating intensity as authority.\\n\\n"
        "Ask yourself: What feels as though it must happen immediately, and what would change if I allowed time? "
        "What specific threat or loss am I responding to, and what evidence supports that concern? "
        "Would I still choose this if nobody noticed or rewarded me? Does the sense of direction remain when the "
        "initial excitement settles, and can I carry it responsibly in ordinary life?\\n\\n"
        "A bounded experiment can help. Pause before making an irreversible commitment. Write down the pull, the "
        "fear or hoped-for reward that may be attached to it, and one small reversible action consistent with it. "
        "Observe what happens over a few days: whether the sense becomes clearer or more pressured, what consequences "
        "appear, and whether responsibilities or other people are being overlooked. Then review and decide whether "
        "to continue, adjust, or stop.\\n\\n"
        "The Living Archive material referenced here offers grounding in alignment rather than instruction and "
        "movement without ownership or control; it does not provide a diagnostic checklist for these four signals. "
        "The distinctions and questions above are general discernment reasoning, not Archive doctrine. No external "
        "framework can decide the matter for you; the judgment remains yours."
    )


def build_soul_direction_discernment_instruction() -> str:
    return (
        "SOUL-DIRECTION DISCERNMENT: When a visitor asks how urgency, fear, ambition, or spiritual excitement "
        "relates to genuine soul direction, distinguish each named signal directly and explain what it tends to "
        "pull attention toward. Distinguish emotional intensity from direction that remains coherent through time, "
        "reflection, ordinary responsibilities, and consequences. Give practical self-inquiry questions and one "
        "bounded reversible pause-and-observe process. State clearly that the Living Archive does not provide a "
        "diagnostic checklist for these signals; label the distinctions as general discernment reasoning, not "
        "Archive doctrine. Do not diagnose the visitor or claim authority to determine their spiritual direction."
    )
