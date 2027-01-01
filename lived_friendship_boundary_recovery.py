"""Bounded native recovery for lived friendship-boundary inquiries.

General conversational guidance only; not a diagnosis or Living Archive doctrine.
"""
import re


def is_lived_friendship_boundary_question(question):
    q = re.sub(r"\s+", " ", str(question or "")).strip().casefold()
    if not q:
        return False
    first_person = bool(re.search(r"\b(?:i|i'm|im|me|my|we|our|us)\b", q))
    explicit_friendship = bool(re.search(r"\b(?:friend|friendship|friends)\b", q))
    implicit_shared_conflict = bool(
        re.search(r"\b(?:we|our|us|both|each other)\b", q)
        and re.search(r"\b(?:same argument|arguing|conversation)\b", q)
        and re.search(r"\b(?:hurt|understood|heard|feel|feeling)\b", q)
    )
    lived_tension = bool(re.search(
        r"\b(?:boundary|boundaries|understood|heard|hurt|afraid|fear|"
        r"putting off|avoid|avoiding|same argument|conversation|change|"
        r"explain|feel|feeling|struggling|worried)\b", q
    ))
    return first_person and (explicit_friendship or implicit_shared_conflict) and lived_tension



def is_lived_friendship_boundary_response_complete(response):
    """Require the practical, relational, and uncertainty boundaries of this answer."""
    text = re.sub(r"\\s+", " ", str(response or "")).strip().casefold()
    if not text:
        return False

    required_groups = (
        ("boundary", "boundaries", "limit"),
        ("one concrete moment", "specific moment", "specific situation", "specific example"),
        ("what you will do", "action you can take", "what you can do"),
        (
            "you do not have to decide the future",
            "you don't have to decide the future",
            "you need not decide the future",
        ),
        (
            "cannot be predicted",
            "can't be predicted",
            "cannot know in advance",
            "can't know in advance",
        ),
    )
    return all(any(phrase in text for phrase in group) for group in required_groups)


def build_lived_friendship_boundary_recovery(question):
    """Return a careful, non-prescriptive answer for a recognized lived question."""
    if not is_lived_friendship_boundary_question(question):
        return None
    return (
        "It sounds as though you want the friendship to remain meaningful while also "
        "making room for your own needs. Those aims do not have to cancel each other "
        "out, but the right boundary depends on what has been happening and what you "
        "need to feel respected. Wanting to be understood does not require you to "
        "keep explaining yourself indefinitely, and setting a limit does not by "
        "itself mean you are rejecting the other person.\n\n"
        "If it feels safe and worthwhile to talk, choose one concrete moment rather "
        "than trying to settle the whole history of the friendship. You might say: "
        "\"When this happens, I feel ____. I would like us to ____. Could you tell "
        "me how you see it?\" Then listen for whether both of you can describe the "
        "impact, ask questions, and consider a change. You can also state what you "
        "will do if the pattern continues; a boundary is about the action you can "
        "take, not a demand that the other person must agree with your account.\n\n"
        "You do not have to decide the future of the friendship before having one "
        "honest conversation, and you do not have to have that conversation before "
        "you feel ready. Your friend's response may give you useful information, "
        "but it cannot be predicted from your fear alone. What is the recurring "
        "moment you most want them to understand, and what would you need to be "
        "different afterward?"
    )
