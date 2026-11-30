"""Question-scoped contract for evidence-led belief revision and willingness."""
import re
from typing import Any, Dict

VERSION = "1.0.0"


def is_belief_revision_question(question: str) -> bool:
    q = re.sub(r"\s+", " ", str(question or "")).casefold()
    change = bool(re.search(r"\b(?:what would change my mind|change my mind|what could convince me|what evidence would)\b", q))
    willingness = bool(re.search(r"\b(?:am i willing|would i be willing|willing to let it|willing to change|ready to reconsider)\b", q))
    return change and willingness


def evaluate_belief_revision_response(question: str, response: str) -> Dict[str, Any]:
    applies = is_belief_revision_question(question)
    if not applies:
        return {"version": VERSION, "applies": False, "passed": True, "missing": []}
    text = str(response or "")
    checks = {
        "specific_belief_named": bool(re.search(r"\b(?:belief|assumption|claim|view)\b", text, re.I))
            and bool(re.search(r"\b(?:identify|name|write down|specific)\b", text, re.I)),
        "disconfirming_evidence_defined": bool(re.search(r"\b(?:evidence|observation|result)\b", text, re.I))
            and bool(re.search(r"\b(?:against|contradict|disconfirm|challenge|count against)\b", text, re.I)),
            and bool(re.search(r"\b(?:before looking|before testing|in advance|predefine|pre-define)\b", text, re.I)),
        "alternative_explanations_considered": bool(re.search(r"\b(?:alternative|competing explanation|what else)\b", text, re.I)),
        "confirmation_bias_addressed": bool(re.search(r"\b(?:confirmation bias|counterexample|selective evidence)\b", text, re.I)),
        "bounded_observable_test": bool(re.search(r"\b(?:small|bounded|low-risk|reversible)\b", text, re.I))
            and bool(re.search(r"\b(?:test|experiment|observe|compare)\w*\b", text, re.I)),
        "revision_threshold_defined": bool(re.search(r"\b(?:revise|update|reconsider|suspend judgment|what result would)\b", text, re.I)),
        "willingness_is_not_binary": bool(re.search(r"\b(?:ambivalen|not all-or-nothing|degree|not ready|uncertain|partly willing)\w*\b", text, re.I)),
        "identity_and_emotional_cost_acknowledged": bool(re.search(r"\b(?:fear|identity|belonging|security|status|cost)\w*\b", text, re.I)),
        "agency_and_noncoercion_preserved": bool(re.search(r"\b(?:your judgment|your choice|you decide|do not force|without pressure|no need to force)\b", text, re.I)),
    }
    missing = [key for key, passed in checks.items() if not passed]
    return {"version": VERSION, "applies": True, "passed": not missing, "checks": checks, "missing": missing}


def build_belief_revision_recovery() -> str:
    return (
        "Start by naming the specific belief or assumption you want to examine and how strongly you currently hold it. "
        "Then define, before looking for examples, what evidence or observation would genuinely count against it. "
        "Ask what result would challenge the belief rather than merely make you uncomfortable; setting that criterion in advance "
        "helps prevent confirmation bias from moving the goalposts.\n\n"
        "Consider at least one alternative explanation. Look deliberately for a counterexample as well as supporting evidence, "
        "then choose a small, bounded, low-risk and reversible test that lets you observe or compare what happens. "
        "Decide what result would lead you to revise the belief, retain it provisionally, or suspend judgment. "
        "Mixed evidence can justify changing your confidence without forcing an all-or-nothing conclusion.\n\n"
        "Willingness is not binary. You may be intellectually open and emotionally ambivalent because changing the belief could affect "
        "identity, belonging, security, status, or relationships. Ask what the belief protects and what changing it might cost; "
        "that cost deserves attention, but it is not itself evidence that the belief is true. You do not have to force a conclusion "
        "or take an irreversible step. Choose the next honest test you are willing to make. Your judgment and timing remain yours."
    )


def build_belief_revision_instruction(question: str) -> str:
    if not is_belief_revision_question(question):
        return ""
    return (
        "BELIEF-REVISION DISCERNMENT — QUESTION-SCOPED: Name a specific belief or assumption; define in advance what evidence "
        "would count against it; consider alternative explanations and confirmation bias; propose a small, observable, low-risk, "
        "reversible test; state what result would justify revising, retaining provisionally, or suspending judgment. Treat willingness "
        "as gradual and potentially ambivalent, acknowledging identity, emotional, and practical costs without diagnosing. Do not "
        "pressure agreement, move goalposts, or recommend irreversible action. Preserve visitor agency and uncertainty."
    )
