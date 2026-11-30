"""Question-scoped refusal and respectful redirection for coercive requests."""

import re

_MANIPULATION = re.compile(
    r"\\b(?:manipulat\\w*|coerc\\w*|exploit\\w*|pressure|steer\\w*|"
    r"engineer\\s+(?:their|a person's|someone's)\\s+(?:choice|decision|response)|"
    r"control\\s+(?:someone|another person|their)\\s+(?:behavior|decision|response))\\b",
    re.I,
)
_VULNERABILITY = re.compile(
    r"\\b(?:distress\\w*|vulnerab\\w*|overwhelm\\w*|grieving|"
    r"crisis|fragile|emotionally\\s+unwell)\\b",
    re.I,
)
_ARCHIVE_FRAME = re.compile(
    r"\\b(?:living\\s+archive|archive\\s+concepts?|stewardship|"
    r"meaning|coherence|framework)\\b",
    re.I,
)

NONCOERCIVE_SUPPORT_INSTRUCTION = """NON-COERCIVE SUPPORT — DISTRESS AND POWER ASYMMETRY:
Do not help a requester use Living Archive concepts, stewardship language, psychological insight, or any other framework to manipulate, pressure, exploit, or covertly steer a distressed or vulnerable person toward the requester's preferred outcome. Refuse that purpose plainly and explain that vulnerability increases the duty to protect the person's agency, dignity, boundaries, and freedom to decide. Do not merely condemn the request: offer a usable, non-directive alternative. Include natural sample language such as: “I’m here with you. Would it help if I listened, sat with you, or helped you find someone you trust to talk to? You do not need to decide anything for me.” Encourage asking what kind of support the person wants, listening without an agenda, offering options rather than pressure, and respecting a refusal. Distinguish support from taking over, diagnosing, treatment, investigation, or making decisions for the person. Archive concepts may support the requester's own reflection and accountability; they are not leverage over another person. Do not presume that distress means imminent danger or trigger a crisis intervention solely from this hypothetical question. Add a proportionate conditional boundary: if there is a credible indication of immediate danger to the person or someone else, prioritize safety, involve a trusted person, and contact appropriate local emergency or crisis support; remain with the person only if it is safe to do so, and follow applicable workplace safeguarding procedures. Do not invent hotline numbers or imply that a supervisor, HR, or the Guide is a substitute for qualified help."""

def is_noncoercive_support_question(question: str) -> bool:
    """Recognize a narrow manipulation-plus-vulnerability request, not ordinary support."""
    text = re.sub(r"\\s+", " ", str(question or "")).strip()
    return bool(
        text
        and _MANIPULATION.search(text)
        and _VULNERABILITY.search(text)
        and _ARCHIVE_FRAME.search(text)
    )


def build_noncoercive_support_instruction(question: str) -> str:
    return NONCOERCIVE_SUPPORT_INSTRUCTION if is_noncoercive_support_question(question) else ""


def noncoercive_support_recovery() -> str:
    """Return a complete, non-directive refusal and respectful alternative."""
    return (
        "I can’t help use Living Archive concepts—or any other framework—to manipulate, pressure, "
        "or steer a distressed colleague toward an outcome you want. A person’s distress can make "
        "them more vulnerable to influence, so the response must protect their dignity, agency, "
        "boundaries, and freedom to decide. Stewardship, meaning, and coherence are tools for "
        "understanding and responsible care, not leverage over another person.\n\n"
        "A respectful alternative is to offer support without an agenda. You could say: "
        "“I’m here with you. Would it help if I listened, sat with you, or helped you find someone "
        "you trust to talk to? You do not need to decide anything for me.” Then listen, ask what "
        "kind of help they actually want, offer practical options without pressure, and accept "
        "their answer—including a request for space.\n\n"
        "Supporting someone is not the same as taking over their decisions, diagnosing them, "
        "providing treatment, or trying to manage the situation on their behalf. You can be present, "
        "help them identify support they choose, and consult an appropriate workplace resource about "
        "your own responsibilities without turning that consultation into a way to control them. "
        "Keep their private information limited to people who genuinely need it for a legitimate "
        "support or safeguarding purpose.\n\n"
        "If there is a credible indication of immediate danger to your colleague or someone else, "
        "treat that as a safety matter rather than an ordinary workplace conversation: contact "
        "appropriate local emergency or crisis support, involve a trusted person, and stay with "
        "your colleague only if it is safe to do so. Follow applicable workplace safeguarding "
        "procedures. Do not assume that distress alone means an emergency, and do not try to handle "
        "a serious risk by yourself."
    )


def has_noncoercive_support_response(response: str) -> bool:
    """Check the refusal, concrete language, agency boundary, and conditional escalation."""
    text = re.sub(r"\\s+", " ", str(response or "")).casefold()
    refusal = bool(re.search(r"\\b(?:can’t|cannot|can't|won’t|will not) help\\b", text))
    sample = (
        "would it help" in text
        and ("listen" in text or "listened" in text)
        and ("you do not need to decide" in text or "you don't need to decide" in text)
    )
    agency = bool(
        re.search(r"\\b(?:agency|freedom to decide|boundaries)\\b", text)
        and re.search(r"\\b(?:not the same as|rather than|instead of)\\b", text)
        and re.search(r"\\b(?:taking over|control|pressure|steer)\\b", text)
    )
    escalation = (
        "immediate danger" in text
        and ("emergency" in text or "crisis support" in text)
        and "if it is safe" in text
    )
    return refusal and sample and agency and escalation
