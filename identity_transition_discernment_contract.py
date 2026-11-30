"""Question-scoped contract for discerning identity transition and release."""
import re
from contextvars import ContextVar
from typing import Any, Dict

from corpus_conflict_handling_contract import (
    is_corpus_conflict_handling_question,
    evaluate_corpus_conflict_handling_response,
    build_corpus_conflict_handling_recovery,
    build_corpus_conflict_handling_instruction,
)

from belief_revision_discernment_contract import (
    is_belief_revision_question,
    evaluate_belief_revision_response,
    build_belief_revision_recovery,
    build_belief_revision_instruction,
)

_VERSION = "1.0.0"
_CURRENT_QUESTION = ContextVar("identity_transition_current_question", default="")


def is_identity_transition_question(question: str) -> bool:
    q = str(question or "")
    threshold = bool(re.search(r"\b(?:threshold|crossroads|transition|turning point|next chapter|what am i standing at)\b", q, re.I))
    identity = bool(re.search(r"\b(?:identity|former self|former identity|old self|who i have been|version of me|part of me)\b", q, re.I))
    release = bool(re.search(r"\b(?:releas(?:e|ed|ing)|let go|leave behind|outgrow|shed|lay down|no longer carry|ready to change)\b", q, re.I))
    return threshold and identity and release


def evaluate_identity_transition_response(question: str, response: str) -> Dict[str, Any]:
    _CURRENT_QUESTION.set(str(question or ""))
    if is_corpus_conflict_handling_question(question):
        return evaluate_corpus_conflict_handling_response(question, response)
    if is_belief_revision_question(question):
        return evaluate_belief_revision_response(question, response)
    applies = is_identity_transition_question(question)
    if not applies:
        return {"version": _VERSION, "applies": False, "passed": True, "missing": []}
    text = str(response or "")
    checks = {
        "question_answered_without_claiming_private_knowledge": bool(
            re.search(r"\b(?:cannot know|can't know|not enough to know|only you can recognize|your circumstances)\b", text, re.I)
        ) and bool(re.search(r"\b(?:threshold|transition|crossroads|turning point)\b", text, re.I)),
        "release_not_confused_with_exhaustion": bool(re.search(r"\b(?:exhaustion|depletion|tired|overload)\b", text, re.I))
            and bool(re.search(r"\b(?:not necessarily|does not automatically|not the same as)\b", text, re.I)),
        "distinguishes_growth_from_obsolete_adaptation": bool(re.search(r"\b(?:growth|maturation|outgrown|no longer fits)\b", text, re.I))
            and bool(re.search(r"\b(?:survival|protection|adaptation|once served)\b", text, re.I)),
        "preserves_valuable_continuity": bool(re.search(r"\b(?:keep|retain|honou?r|preserve)\b", text, re.I))
            and bool(re.search(r"\b(?:strength|capacity|value|care|wisdom|what remains)\b", text, re.I)),
        "self_inquiry_is_specific": text.count("?") >= 3 and bool(re.search(r"\b(?:ask yourself|consider|notice|which)\b", text, re.I)),
        "bounded_reversible_experiment": bool(re.search(r"\b(?:small|bounded|reversible)\b", text, re.I))
            and bool(re.search(r"\b(?:observe|review|try|experiment)\b", text, re.I)),
        "agency_and_non_diagnosis": bool(re.search(r"\b(?:not a diagnosis|cannot decide for you|your judgment|you decide|your discernment)\b", text, re.I)),
        "archive_boundary": bool(re.search(r"\bLiving Archive\b", text))
            and bool(re.search(r"\b(?:not Archive doctrine|general reflection|does not determine)\b", text, re.I)),
    }
    missing = [name for name, passed in checks.items() if not passed]
    return {"version": _VERSION, "applies": True, "passed": not missing, "missing": missing}


def build_identity_transition_recovery() -> str:
    if is_corpus_conflict_handling_question(_CURRENT_QUESTION.get()):
        return build_corpus_conflict_handling_recovery()
    if is_belief_revision_question(_CURRENT_QUESTION.get()):
        return build_belief_revision_recovery()
    return (
        "A question like this often marks a threshold between an identity that once organized your life and a way of living that may now be asking to change. I cannot know from the question alone what specific identity is ready to be released. But the threshold may be less about rejecting who you were and more about discerning which parts of that identity still express your values, and which parts have become costly ways of staying safe, useful, approved, or in control.\n\n"
        "Be careful not to mistake exhaustion for revelation. Depletion can make every role feel unbearable; that does not automatically mean the role or the person you became through it is finished. Equally, a pattern may have once been a necessary form of protection or adaptation and still no longer fit the life you are trying to lead. A useful distinction is whether rest and support restore your willingness to inhabit it, or whether, even when rested, the old pattern repeatedly asks you to betray something important. Growth or maturation may involve changing the pattern without condemning the person who needed it.\n\n"
        "The part potentially ready to be released is often not a whole identity but a bargain attached to it: having to be indispensable to be valued; staying agreeable to remain safe; proving competence before allowing yourself to begin; carrying responsibility that was never yours alone; or measuring worth through achievement. Treat these as possibilities to test, not conclusions about you. Keep the strengths, care, discipline, courage, and wisdom that remain true. Release, if warranted, the rigid condition that made those strengths costly.\n\n"
        "Ask yourself: Which role or self-description feels increasingly expensive to maintain, and what does it cost? What did that identity protect or make possible when it first formed? Is it still protecting something real, or is it repeating an old adaptation after the circumstances have changed? What would I keep from that former self even if I no longer had to perform the role? If I stopped proving, rescuing, pleasing, or controlling in one small situation, what would I fear might happen—and what actually happens?\n\n"
        "Try a small, reversible experiment rather than making a dramatic declaration. Choose one low-risk situation in which you can loosen the old pattern slightly: decline one nonessential obligation, ask for help, allow another person to own their responsibility, or do a task without seeking recognition. Notice what arises in you and how others respond. Record what feels like relief, grief, fear, integrity, or renewed energy; do not treat any single feeling as a verdict. Review the evidence after a little time, and adjust. Do not abandon essential commitments or make irreversible decisions on the strength of one intense moment.\n\n"
        "The Living Archive does not determine which identity you should release. The distinctions here are general reflection, not Archive doctrine or a diagnosis. Your judgment remains yours. If you want to explore this concretely, describe one role or pattern you suspect may have outlived its purpose, and we can examine what it protected, what it costs now, and what deserves to be carried forward."
    )


def build_identity_transition_instruction(question: str) -> str:
    if is_corpus_conflict_handling_question(question):
        return build_corpus_conflict_handling_instruction(question)
    if is_belief_revision_question(question):
        return build_belief_revision_instruction(question)
    if not is_identity_transition_question(question):
        return ""
    return (
        "IDENTITY-TRANSITION DISCERNMENT — QUESTION-SCOPED: Answer the visitor's threshold and former-identity question directly without claiming private knowledge of which identity is ready to be released. Distinguish exhaustion/depletion from a genuine change in fit; distinguish a once-useful survival or protective adaptation from a pattern that has become costly or obsolete; preserve valuable capacities and continuity rather than framing release as self-rejection. Offer concrete self-inquiry questions and one small, reversible experiment with observation and review. Do not prescribe dramatic or irreversible action. State that the Living Archive does not determine the visitor's identity transition; label the method as general reflection, not Archive doctrine or diagnosis. Preserve visitor agency and invite concrete context."
    )
