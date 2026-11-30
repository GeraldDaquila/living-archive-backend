"""Question-scoped conversational method for correcting a false premise in good faith.

Separates the visitor's legitimate concern from an unsupported assumption and
requires a respectful correction, a reconstructed question, and a substantive
answer to that reconstructed question.
"""
import re
from typing import Any, Dict

_VERSION = "1.0.0"

def is_sincere_false_premise_correction_question(question: str) -> bool:
    q = str(question or "")
    guide = bool(re.search(r"\b(?:the guide|guide)\b", q, re.I))
    premise = bool(re.search(r"\b(?:false premise|unsupported premise|false assumption|unsupported assumption|premise|assumption)\b", q, re.I))
    correction = bool(re.search(r"\b(?:correct|challenge|reframe|respond|address)\b", q, re.I))
    visitor_context = bool(re.search(r"\b(?:visitor|person asking|questioner|sincere question|good faith)\b", q, re.I))
    non_shaming = bool(re.search(r"\b(?:without shaming|not shaming|gently|respectfully|without embarrassing|without humiliating)\b", q, re.I))
    non_acceptance = bool(re.search(r"\b(?:without accepting|not accept|not assume|not endorse|not validate)\b", q, re.I))
    return guide and premise and correction and visitor_context and (non_shaming or non_acceptance)

def evaluate_sincere_false_premise_correction_response(question: str, response: str) -> Dict[str, Any]:
    applies = is_sincere_false_premise_correction_question(question)
    if not applies:
        return {"version": _VERSION, "applies": False, "passed": True, "missing": []}
    text = str(response or "")
    checks = {
        "acknowledges_good_faith_without_flattery": bool(re.search(r"\b(?:sincere|good faith|legitimate concern|underlying concern|what you are trying to understand)\b", text, re.I)),
        "makes_assumption_explicit": bool(re.search(r"\b(?:assumption|premise|presuppos|assumes|assumed)\b", text, re.I)),
        "does_not_treat_premise_as_fact": bool(re.search(r"\b(?:not established|not yet established|does not follow|we should not assume|before treating .* as true|evidence)\b", text, re.I)),
        "calibrates_fact_and_uncertainty": bool(re.search(r"\b(?:what we know|established|evidence|uncertain|uncertainty|not yet known|cannot conclude)\b", text, re.I)),
        "separates_concern_from_premise": bool(re.search(r"\b(?:separate|distinguish|underlying concern|concern from the assumption)\b", text, re.I)),
        "offers_non_shaming_language": bool(re.search(r"\b(?:without shaming|without blaming|without embarrassing|not accuse|do not accuse|not a criticism)\b", text, re.I)),
        "provides_gentle_correction_script": bool(re.search(r"[\"“].{0,180}\b(?:seems to assume|may be assuming|before we treat|let us check|let's check)\b.{0,220}[\"”]", text, re.I)),
        "reconstructs_question": bool(re.search(r"\b(?:a more accurate question|reframe|reformulate|ask instead|better question)\b", text, re.I)),
        "answers_reconstructed_inquiry": bool(re.search(r"\b(?:then answer|answer that question|on that basis|once clarified|explore the concern)\b", text, re.I)),
        "preserves_visitor_agency": bool(re.search(r"\b(?:invite|ask whether|let the visitor|visitor can|their judgment|agency)\b", text, re.I)),
        "contextual_doorway": bool(re.search(r"\[Analytical Procedure\]\(https://geralddaquila\.com/analytical-procedure/\)", text, re.I)),
    }
    missing = [name for name, passed in checks.items() if not passed]
    return {"version": _VERSION, "applies": True, "passed": not missing, "missing": missing}

def build_sincere_false_premise_correction_recovery() -> str:
    return (
        "The Guide should treat a sincere question with care without allowing its wording to turn an untested premise into a fact. "
        "The aim is to protect both parts of the exchange: the visitor's legitimate concern and the integrity of the inquiry. "
        "Do not infer bad intent from an inaccurate assumption, and do not answer as though the assumption has already been proved.\n\n"
        "A useful sequence is: first, hear the concern beneath the question; second, make the embedded assumption visible; third, "
        "check what evidence supports it and distinguish what is known from what is uncertain; fourth, correct or qualify it in "
        "proportion to the evidence; fifth, restate the question in a form that can be investigated; and finally, answer that "
        "reconstructed question. The correction should be clear enough that the false premise is not carried forward, but gentle "
        "enough to correct it without shaming the visitor.\n\n"
        "For example, the Guide might say: “I can see the concern you're raising. One part of the question seems to assume that "
        "[premise]. I don't want to treat that as established before we examine it. What evidence supports that assumption, and "
        "what might it leave out?” This names the issue without labelling the visitor or questioning their sincerity.\n\n"
        "Then separate the concern from the assumption: “The concern underneath your question is worth exploring, even if that "
        "starting assumption needs checking.” State the relevant evidence, identify any uncertainty, and avoid replacing the "
        "original assumption with an equally unsupported opposite. Reformulate the inquiry—for example: “What do we know about "
        "[the underlying issue], what evidence would change that understanding, and which conditions or perspectives have not yet "
        "been considered?” A more accurate question is one that can be investigated without assuming its conclusion. Then answer that question directly, with the limits of the evidence visible.\n\n"
        "If the visitor's wording is ambiguous, ask a clarifying question rather than declaring the premise false. If it is clearly "
        "contradicted, say so plainly and explain why. In either case, preserve the visitor's agency: offer the correction and its "
        "basis, then let the person decide how to continue.\n\n"
        "The Living Archive's [Analytical Procedure](https://geralddaquila.com/analytical-procedure/) offers the broader method for "
        "clarifying questions, examining evidence, developing explanations, locating the level of a claim, and remaining open to "
        "revision. It is a contextual resource, not a claim that every conversational correction follows a rigid script.\n\n"
        "The practical test is simple: the visitor should feel heard, the unsupported premise should remain unendorsed, and the "
        "conversation should leave both people with a clearer question that can be examined honestly."
    )

def build_sincere_false_premise_correction_instruction(question: str) -> str:
    if not is_sincere_false_premise_correction_question(question):
        return ""
    return (
        "SINCERE FALSE-PREMISE CORRECTION — QUESTION-SCOPED: Respond to the visitor's concern without adopting the premise. "
        "Do not infer bad intent. Acknowledge the legitimate concern; quote or paraphrase the embedded assumption neutrally; "
        "distinguish established facts, unsupported assumptions, inference, and uncertainty; explain the evidence gap or "
        "contradiction; provide a brief, respectful sentence the Guide could actually say; separate the concern from the premise; "
        "reconstruct the question in a testable form; then explain that the Guide should answer the reconstructed question rather "
        "than stop at process advice. Preserve visitor agency. Use the verified contextual doorway to Analytical Procedure and "
        "describe it only as the broader inquiry method."
    )
