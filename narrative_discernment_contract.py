"""Question-scoped integrity contract for narratives that offer hope, agency, and meaning.

The contract protects critical thought: a useful narrative must remain open to
questions, evidence, disagreement, and revision. It is not a universal prose
template and does not grant exact-answer or runtime-learning authority.
"""
import re
from typing import Any, Dict, List

_VERSION = "1.0.0"
_DANGLING_END = re.compile(
    r"\b(?:that|which|because|although|while|and|or|but|to|of|for|with|between|from|as|than|the|a|an|in|on|by|if|when|where)\s*[.!?,;:…—-]*$",
    re.I,
)
_MIXED_SCRIPT_TOKEN = re.compile(
    r"(?<!\S)[A-Za-z][A-Za-z’'-]*[\u3400-\u9fff]+[^\s]*|"
    r"(?<!\S)[\u3400-\u9fff]+[A-Za-z][A-Za-z’'-]*[^\s]*"
)


def is_narrative_discernment_question(question: str) -> bool:
    q = str(question or "").casefold()
    has_narrative = bool(re.search(r"\b(?:narrative|narratives|story|stories|worldview|frameworks?)\b", q))
    has_hope_agency_meaning = all(
        re.search(pattern, q)
        for pattern in (
            r"\bhope\b",
            r"\bagency\b",
            r"\bmeaning\b",
        )
    )
    has_critical_thought = bool(
        re.search(r"\b(?:critical\s+thought|critical\s+thinking|question(?:ing)?|skepticism|doubt)\b", q)
    )
    return has_narrative and has_hope_agency_meaning and has_critical_thought


def evaluate_narrative_discernment_response(question: str, response: str) -> Dict[str, Any]:
    applies = is_narrative_discernment_question(question)
    if not applies:
        return {"version": _VERSION, "applies": False, "passed": True, "missing": []}

    text = str(response or "").strip()
    folded = text.casefold()
    missing: List[str] = []
    if not re.search(r"\bhope\b", folded):
        missing.append("hope_explained")
    if not re.search(r"\bagency\b|\bchoices?\b|\bcapacity\s+to\s+act\b", folded):
        missing.append("agency_explained")
    if not re.search(r"\bmeaning\b", folded):
        missing.append("meaning_explained")
    if not re.search(r"\b(?:critical\s+thought|critical\s+thinking|questions?|evidence|doubt|scrutiny)\b", folded):
        missing.append("critical_inquiry_preserved")
    if not re.search(r"\b(?:invite|welcome|withstand|allow|permit)\w*\b.{0,180}\b(?:question|doubt|evidence|disagreement|revision|revise|scrutiny)\w*\b", folded):
        missing.append("inquiry_welcomed")
    if not re.search(r"\b(?:demand|require|surrender|submit|unquestioning|disloyalty)\w*\b", folded):
        missing.append("belief_demand_distinguished")
    mixed_script_match = _MIXED_SCRIPT_TOKEN.search(text)
    if mixed_script_match:
        missing.append("language_integrity")
        mixed_token = mixed_script_match.group(0)
        latin_prefix = re.match(r"[A-Za-z][A-Za-z’'-]*", mixed_token)
        if latin_prefix and _DANGLING_END.search(latin_prefix.group(0)):
            missing.append("complete_terminal_clause")
    elif _DANGLING_END.search(text):
        missing.append("complete_terminal_clause")

    return {
        "version": _VERSION,
        "applies": True,
        "passed": not missing,
        "missing": missing,
    }


def build_narrative_discernment_recovery() -> str:
    """Return a complete, bounded answer that preserves the visitor's discernment."""
    return (
        "Some narratives offer hope without requiring you to suspend critical thought. "
        "They present hope as a possibility worth working toward, not as a certainty that must be believed. "
        "They preserve agency by pointing to choices, relationships, and collective actions that can be examined "
        "and revised. They create meaning by helping people interpret experience and take responsibility, "
        "not by supplying unquestionable answers.\n\n"
        "A useful distinction is whether a narrative welcomes questions, evidence, disagreement, and revision—or "
        "treats doubt as disloyalty. A trustworthy narrative can withstand scrutiny: it acknowledges uncertainty "
        "and trade-offs, allows you to change your mind, and does not excuse harm in the name of a promised future. "
        "It should leave you more capable of understanding and acting, not more dependent on its authority."
    )
