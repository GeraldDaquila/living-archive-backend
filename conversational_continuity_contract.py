"""Conversational continuity without evidentiary carry-over.

Recent visitor history may resolve references and preserve the thread. It is
not, by itself, evidence for factual or Archive-specific claims.
"""
import re


_FOLLOWUP_REFERENCE_PATTERNS = (
    r"\b(?:follow[ -]?up|continue(?:\s+from)?|carry\s+on|as\s+(?:you|we)\s+(?:said|noted|discussed|mentioned))\b",
    r"\b(?:that|this|those|these|same|previous|earlier)\s+(?:source|claim|point|idea|distinction|doorway|framework|answer|premise|argument|resource|page|approach|topic|discussion)\b",
    r"\b(?:the|your|our)\s+(?:previous|earlier|last|suggested)\s+(?:answer|claim|source|doorway|resource|point|discussion)\b",
    r"\b(?:cited|mentioned|linked|suggested)\s+(?:archive\s+)?(?:source|passage|page|resource)\b",
    r"\b(?:what|why|how)\s+(?:did|does|do|was|were|is|are)\s+(?:you|that|this|it)\b",
    r"\b(?:elaborate|expand|go\s+deeper|explain\s+more)\b",
)


def is_context_dependent_followup(question: str, history_text: str) -> bool:
    """Recognize explicit references to prior turns without treating all later turns as follow-ups."""
    question = str(question or "").strip()
    history = str(history_text or "").strip()
    return bool(
        question
        and history
        and any(re.search(pattern, question, re.I) for pattern in _FOLLOWUP_REFERENCE_PATTERNS)
    )



def build_conversational_continuity_instruction(question: str, history_text: str) -> str:
    """Return a bounded instruction for a context-dependent follow-up."""
    question = str(question or "").strip()
    history = str(history_text or "").strip()
    if not is_context_dependent_followup(question, history):
        return ""

    return (
        "CONVERSATIONAL CONTINUITY AND FRESH SOURCE REVIEW — apply to this turn only:\n"
        "Use the supplied recent conversation to resolve references, identify the topic "
        "and doorway already discussed, preserve visitor-stated context, and carry forward "
        "definitions or distinctions that remain relevant. Do not make the visitor repeat "
        "context that is actually present in the supplied history. Do not infer or claim "
        "access to turns that are not supplied.\n"
        "Keep a clear epistemic separation between (a) facts or preferences stated by the "
        "visitor, (b) claims previously introduced by the Guide, (c) claims directly "
        "supported by an identified Archive source, and (d) interpretations or unresolved "
        "inferences. Repetition in an earlier Guide answer does not turn a claim into "
        "verified evidence. Treat an earlier doorway as a navigation lead, not as proof "
        "for the current answer.\n"
        "Answer the new question on its own terms. Carry forward stable premises only "
        "where they are needed; do not re-prove them from first principles. Check whether "
        "the new question changes the claim, scope, domain, time frame, interpretive lens, "
        "or evidentiary standard. Correct, qualify, or set aside a prior premise when the "
        "visitor challenges it, new evidence conflicts with it, or its scope no longer fits.\n"
        "Re-evaluate Archive evidence for the current question using the sources retrieved "
        "and available for this turn. Attribute only what those sources actually support. "
        "Distinguish direct source statements from cross-source synthesis and interpretation. "
        "A previously discussed source may be relied on again only when its identity and "
        "relevant content are available and it still supports the present claim; otherwise "
        "retrieve and verify it again. Do not invent titles, quotations, URLs, or source "
        "support.\n"
        "Evaluate any Continue Exploring doorway separately from the answer: it must be a "
        "verified public Archive destination whose actual subject materially advances this "
        "follow-up. Do not repeat the previous doorway merely because it appeared earlier. "
        "Omit it when no relevant verified destination is established or when it would "
        "distract from the answer.\n"
        "Use only the conversation context supplied with this request. Do not claim "
        "persistent memory across sessions. If an essential referent or premise is absent, "
        "ask one focused clarification rather than fabricating continuity."
    )
