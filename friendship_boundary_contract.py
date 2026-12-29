"""Single source of truth for the bounded native friendship-boundary answer contract."""

import re

_BOUNDARY_SIGNAL = re.compile(
    r"\b(?:boundar(?:y|ies)|putting off|afraid .*conversation|difficult conversation|"
    r"same argument|keep trying to explain|arguing about|feel heard|be understood)\b",
    re.IGNORECASE,
)
_RELATIONSHIP_SIGNAL = re.compile(
    r"\b(?:friendship|friend|friends)\b|\bwe\s+(?:end up|keep|both)\b",
    re.IGNORECASE,
)
_REQUIRED_PHRASES = (
    "boundary",
    "one specific request",
    "pause it",
    "guessing your friend's intentions",
    "do not have to settle the whole friendship",
)


def friendship_boundary_matches(query):
    text = str(query or "")
    return bool(_BOUNDARY_SIGNAL.search(text) and _RELATIONSHIP_SIGNAL.search(text))


def native_friendship_response_text():
    return (
        "It makes sense to want both understanding and room to protect your own limits. "
        "Those needs do not cancel each other out. A boundary is not a way to control your friend; "
        "it is a clear statement of what you can participate in, what you cannot continue, and what "
        "you will do if the situation does not change.\n\n"
        "If you decide to talk, try keeping the conversation to one concrete moment and its effect on you: "
        "When this happens, I feel ____. I want to understand how you see it, and I also need ____ "
        "to be different going forward. Then make one specific request and listen for whether your "
        "friend can engage with it. You do not have to settle the whole friendship in that conversation.\n\n"
        "If the discussion repeatedly turns into an argument about whether you are allowed to feel hurt, "
        "you can pause it and return only when both of you can discuss the impact without debating the "
        "legitimacy of your feelings. What matters next is not guessing your friend's intentions, but "
        "noticing whether the two of you can make room for each other's experience and respect a clear limit."
    )


def friendship_response_is_complete(response):
    normalized = str(response or "").casefold()
    return all(phrase in normalized for phrase in _REQUIRED_PHRASES)


def native_friendship_recovery(query):
    if not friendship_boundary_matches(query):
        return None
    return {
        "response": native_friendship_response_text(),
        "doorway_title": "",
        "provider": "bounded_native_friendship_boundary_recovery",
        "model": "deterministic-contract-recovery",
    }
