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

_VERSION = "1.1.0"
_CURRENT_QUESTION = ContextVar("identity_transition_current_question", default="")


def is_identity_transition_question(question: str) -> bool:
    q = str(question or "")
    threshold = bool(re.search(r"\b(?:threshold|crossroads|transition|turning point|next chapter|what am i standing at)\b", q, re.I))
    identity = bool(re.search(r"\b(?:identity|former self|former identity|old self|who i have been|version of me|part of me)\b", q, re.I))
    release = bool(re.search(r"\b(?:releas(?:e|ed|ing)|let go|leave behind|outgrow|shed|lay down|no longer carry|ready to change)\b", q, re.I))
    grief_transition = _is_grief_transition_question(q)
    return (threshold and identity and release) or grief_transition


def _is_grief_transition_question(question: str) -> bool:
    q = str(question or "")
    return bool(
        re.search(r"\\b(?:grief|grieve|grieving|mourn|mourning|loss)\\b", q, re.I)
        and re.search(r"\\b(?:new|next|another)\\s+phase|\\benter(?:ing)?\\s+(?:a\\s+)?new\\s+phase|\\btransition\\b", q, re.I)
        and re.search(r"\\b(?:integrity|honest(?:ly)?|move\\s+forward)\\b", q, re.I)
    )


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
    if _is_grief_transition_question(question):
        checks = {
            "losses_are_named_as_possibilities_not_assumptions": bool(re.search(r"\\b(?:may|might|can|sometimes)\\b", text, re.I)) and bool(re.search(r"\\b(?:relationship|person|future|possibilit|role|identity|aspiration)\\b", text, re.I)),
            "grief_is_distinguished_from_release": bool(re.search(r"\\bgrief\\b", text, re.I)) and bool(re.search(r"\\breleas(?:e|ing)\\b", text, re.I)) and bool(re.search(r"\\b(?:distinct|different|by contrast|not the same)\\b", text, re.I)),
            "grief_and_forward_movement_can_coexist": bool(re.search(r"\\b(?:coexist|alongside|while|at the same time)\\b", text, re.I)) and bool(re.search(r"\\b(?:move forward|moving forward|rebuilding|future)\\b", text, re.I)),
            "no_completion_prerequisite_or_linear_timeline": bool(re.search(r"\\b(?:not|does not|need not|cannot)\\b.{0,80}\\b(?:complete|finish|completed|finished)\\b", text, re.I)) and bool(re.search(r"\\b(?:nonlinear|not a straight line|return|revisit)\\b", text, re.I)),
            "meaningful_past_and_continuity_are_preserved": bool(re.search(r"\\b(?:mattered|meaning|honou?r|honest|value)\\b", text, re.I)) and bool(re.search(r"\\b(?:carry forward|remain meaningful|not reject|not erase)\\b", text, re.I)),
            "integrity_is_framed_as_truth_not_denial": bool(re.search(r"\\b(?:acknowledge|acknowledging|truth|denial|falsify)\\b", text, re.I)),
            "no_private_knowledge_or_diagnostic_claim": bool(re.search(r"\\b(?:cannot know|can't know|not enough to know|may be|might be|possibilities)\\b", text, re.I)) and bool(re.search(r"\\b(?:not a diagnosis|your judgment|you decide|your circumstances)\\b", text, re.I)),
        }
        missing = [name for name, passed in checks.items() if not passed]
        return {"version": _VERSION, "applies": True, "passed": not missing, "missing": missing}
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
    if _is_grief_transition_question(_CURRENT_QUESTION.get()):
        return (
            "Before entering a new phase, it may be necessary to grieve whatever the transition has made impossible to carry forward in its former form. This is not necessarily a person, relationship, or external circumstance. It may be an anticipated future that will never materialize, a possibility that has closed, a role that has ended, an identity that no longer expresses who we are becoming, or something genuinely loved that cannot accompany us into what comes next. These are possibilities, not assumptions about your life.\\n\\n"
            "There is an important distinction between grieving a loss and releasing an attachment. Grief acknowledges the significance of what was: what mattered, what was hoped for, what was shared, and what can no longer be recovered in the same way. Release, by contrast, concerns what we choose not to continue carrying. Sometimes something must be mourned without being rejected. A relationship may end while its meaning remains. An earlier identity may be honored without being resumed. A cherished aspiration may deserve grief even when another direction becomes necessary.\\n\\n"
            "Grief does not have to reach completion before life can move forward. It is not an examination that must be passed before the next chapter becomes legitimate. We may mourn while rebuilding, remember while discovering, and experience sadness alongside genuine anticipation. Sometimes we move forward, then return to what remains unresolved, and move forward again. Integration is not a straight line.\\n\\n"
            "The deeper question is not simply what must be left behind, but what must be honestly acknowledged so that the future is not built upon denial. What has ended, changed, or become unavailable? What did it mean to you? What remains valuable and can be carried forward in a different form? What are you choosing to release, and what deserves to be mourned without being rejected?\\n\\n"
            "You do not have to force a final answer or make an irreversible decision to prove that you are ready. Grief, uncertainty, and forward movement can coexist. Give the loss honest recognition, allow its meaning to become clearer over time, and take the next proportionate step that your actual circumstances permit. If grief is overwhelming or making daily life difficult, support from someone you trust or a qualified professional may help; seeking support does not mean you have failed to integrate the loss.\\n\\n"
            "A new phase is entered with integrity not when we have stopped grieving, but when we no longer need to falsify the past in order to participate honestly in the future. This is a general reflection, not a diagnosis or a claim that the Living Archive prescribes a universal sequence for grief. Your circumstances and judgment matter."
        )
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
    if _is_grief_transition_question(question):
        return (
            "GRIEF AND PHASE-TRANSITION DISCERNMENT — QUESTION-SCOPED: Do not assume that every transition requires the same grief or that the visitor must finish grieving before moving forward. Name possible losses conditionally (person/relationship, hoped-for future, closed possibility, role, identity, aspiration) without claiming private knowledge. Distinguish mourning what mattered from releasing an attachment or pattern; something can be mourned without being rejected. Explicitly allow grief and forward movement to coexist and avoid a linear completion model. Preserve meaningful continuity and avoid framing the past as false or defective. Ground integrity in honest acknowledgment rather than denial. Do not diagnose or prescribe irreversible action; preserve visitor agency and state that this is general reflection, not universal Living Archive doctrine."
        )
    return (
        "IDENTITY-TRANSITION DISCERNMENT — QUESTION-SCOPED: Answer the visitor's threshold and former-identity question directly without claiming private knowledge of which identity is ready to be released. Distinguish exhaustion/depletion from a genuine change in fit; distinguish a once-useful survival or protective adaptation from a pattern that has become costly or obsolete; preserve valuable capacities and continuity rather than framing release as self-rejection. Offer concrete self-inquiry questions and one small, reversible experiment with observation and review. Do not prescribe dramatic or irreversible action. State that the Living Archive does not determine the visitor's identity transition; label the method as general reflection, not Archive doctrine or diagnosis. Preserve visitor agency and invite concrete context."
    )
