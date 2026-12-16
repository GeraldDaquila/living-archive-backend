"""Question-fit contract for acting before subjective readiness arrives.

This is a bounded provider-independent recovery and a final-boundary quality
check. It distinguishes confidence from practical readiness without treating
either discomfort or urgency as sufficient evidence.
"""
import re


def is_readiness_before_ready_question(question: str) -> bool:
    q = re.sub(r"\\s+", " ", str(question or "")).strip().casefold()
    readiness = bool(re.search(
        r"\\b(?:ready|readiness|prepared|preparation)\\b", q
    ))
    timing_or_feeling = bool(re.search(
        r"\\b(?:before|until|even when|although|despite|feel|feeling|fully)\\b", q
    ))
    action_or_decision = bool(re.search(
        r"\\b(?:act|acting|move forward|begin|start|take the step|decide|decision|"
        r"proceed|wisely|responsibly)\\b", q
    ))
    return readiness and timing_or_feeling and action_or_decision


def readiness_before_ready_recovery() -> str:
    return (
        "A person can act wisely before feeling fully ready when the decision is "
        "grounded in sufficient preparation, a clear purpose, and an honest view "
        "of what remains uncertain. Confidence is a feeling, not a reliable test "
        "of competence: its absence does not automatically mean someone should "
        "wait, just as enthusiasm does not prove that they are prepared. The "
        "important distinction is between discomfort that accompanies growth and "
        "a real gap that makes the action unsafe, unfair, or beyond one's capacity.\n\n"
        "Before proceeding, identify what the action actually requires. Check "
        "whether you have the necessary knowledge or skill, legitimate authority "
        "and consent where others are affected, adequate support and resources, "
        "and a way to recognize foreseeable harm. Separate gaps that can be "
        "addressed through advice, practice, or a small test from gaps involving "
        "safety, rights, essential competence, or irreversible consequences. "
        "Those serious gaps call for preparation or a different course, not a "
        "leap of faith.\n\n"
        "When the remaining uncertainty is manageable, choose the smallest "
        "responsible step that can teach you something without exposing others "
        "to disproportionate risk. State what you are not yet qualified or "
        "authorized to do, decide in advance what evidence would make you pause "
        "or change course, and set a point to review the effects with the people "
        "who will experience them. Readiness, in this sense, is not the feeling "
        "that nothing can go wrong; it is the capacity to act within your limits, "
        "remain accountable, and respond honestly to what happens."
    )


def has_readiness_before_ready_reasoning(response: str) -> bool:
    text = re.sub(r"\\s+", " ", str(response or "")).casefold()
    if len(text.split()) < 100:
        return False
    required_groups = (
        (r"\\bconfidence\\b", r"\\bfeel(?:ing)?\\b"),
        (r"\\bcompetence\\b", r"\\bpreparation\\b", r"\\bcapacity\\b"),
        (r"\\b(?:authority|consent)\\b", r"\\b(?:safety|harm|risk)\\b"),
        (r"\\b(?:smallest|small|limited|reversible)\\b", r"\\breview\\b"),
        (r"\\b(?:accountab|correct|change course|pause)\\w*\\b",),
    )
    return all(any(re.search(pattern, text) for pattern in group) for group in required_groups)


def evaluate_readiness_before_ready_response(question: str, response: str) -> dict:
    applies = is_readiness_before_ready_question(question)
    passed = (not applies) or has_readiness_before_ready_reasoning(response)
    return {"applies": applies, "passed": passed}
