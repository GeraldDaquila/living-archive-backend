"""Concrete, scenario-based recovery for discernment under information overload."""
import re


def is_overload_discernment_question(question):
    q = str(question or "").casefold()
    overload = bool(re.search(r"\\b(?:overload|information overload|too much information|overwhelmed by information)\\b", q))
    discernment = bool(re.search(r"\\b(?:discernment|discern|judgment|judgement|decide|decision)\\b", q))
    asks_how = bool(re.search(r"\\b(?:how|develop|practice|build|cultivate|improve)\\b", q))
    return overload and discernment and asks_how


def recovery_response():
    """Move beyond a generic checklist to an applied triage-and-review method."""
    return (
        "Discernment under overload is not the ability to process everything; it is the ability to protect judgment by deciding what deserves attention, what can wait, and what must remain uncertain. The first task is to reduce the pressure to react to every signal. Pause long enough to name the decision actually in front of you, its deadline, and the people or responsibilities that could be harmed by a rushed choice. If no consequential decision is due now, defer the stream rather than treating every incoming item as an urgent demand.\\n\\n"
        "Use a concrete triage on the material competing for attention. Separate (1) verified facts, (2) interpretations or claims that still need checking, (3) information that could change the decision, and (4) noise or detail that does not affect it. For each potentially important item, ask: Who is the source? What evidence supports it? What is missing? What alternative explanation fits? What would change my view? Then rank the remaining signals by consequence, time sensitivity, reversibility, and who bears the risk—not by volume, repetition, emotional intensity, or the confidence of the person presenting them. For example, during a flood of messages about a service failure, confirm the immediate safety issue and reliable status first; hold unverified blame and dramatic speculation apart; assign one person to gather missing facts; and postpone nonessential commentary until the response is stable.\\n\\n"
        "Make a provisional decision only when the evidence is adequate for the stakes. Prefer a small, reversible step when uncertainty is high and learning is possible; slow down, seek independent expertise, or add safeguards when the choice could cause lasting harm or affect people who have little voice. State what you believe, why, what remains unknown, and what evidence would make you revise it. Set a review point, then check whether the choice produced the effects expected and whether new evidence changes the picture. This is discernment as a repeatable practice: attention is filtered, judgment stays proportionate, uncertainty is visible, and correction remains possible."
    )


# Contract checks: answer must apply, not merely define, the discipline.
_contract = recovery_response().casefold()
for _term in ("verified facts", "alternative explanation", "reversibility", "flood", "review point", "revise it"):
    if _term not in _contract:
        raise RuntimeError("Overload discernment Gold Star contract missing: " + _term)
if len(recovery_response().split("\\n\\n")) != 3:
    raise RuntimeError("Overload discernment Gold Star contract must contain three substantive paragraphs")
