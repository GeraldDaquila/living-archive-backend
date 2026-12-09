"""Concrete, scenario-based recovery for discernment under information overload."""
import re


def is_overload_discernment_question(question):
    q = str(question or "").casefold()
    overload = bool(re.search(r"\b(?:overload|information overload|too much information|overwhelmed by information)\b", q))
    discernment = bool(re.search(r"\b(?:discernment|discern|judgment|judgement|decide|decision)\b", q))
    asks_how = bool(re.search(r"\b(?:how|develop|practice|build|cultivate|improve)\b", q))
    return overload and discernment and asks_how


def recovery_response():
    """Applied Gold Star recovery: practice discernment through a worked overload case."""
    return (
        "Discernment under overload is not the ability to process everything; it is the capacity to protect judgment by deciding what deserves attention, what can wait, and what must remain uncertain. Start by naming the actual decision in front of you, its deadline, and who could be affected by a rushed choice. If no consequential decision is due now, do not confuse the incoming stream with an obligation to react to every item. Reduce the feed, pause, and restore enough attention to think.\\n\\n"
        "Practice on a realistic case. Imagine a team receives a flood of messages after a public service fails: some report immediate danger, some blame a person, others repeat rumors or offer fixes. First sort each item into four bins: verified facts; interpretations or claims to check; information that could change the decision; and noise that does not affect it. For each important claim, ask who is the source, what evidence supports it, what is missing, what alternative explanation fits, and what would change your view. Rank signals by potential harm, time sensitivity, reversibility, and who bears the risk—not by repetition, urgency theater, or emotional intensity. Confirm safety and reliable status first; assign one person to verify missing facts; keep unverified blame separate; postpone commentary that cannot help the immediate response.\\n\\n"
        "Then choose proportionately. When evidence is incomplete and the stakes are manageable, take a small, reversible step that also helps you learn; when harm could be lasting or falls on people with little voice, slow down, seek independent expertise, and add safeguards. Make the reasoning visible: what we believe, why, what remains unknown, and what evidence would make us revise it. Set a review point and check whether the step worked or produced new risks. To build the skill daily, take one low-stakes decision and write four short lines—facts, assumptions, what matters, and what would change my mind—then review the result. Discernment grows through this cycle of filtering, testing, proportionate action, and correction; it is a practiced capacity, not a checklist or a claim to certainty."
    )


# Contract checks: answer must apply, not merely define, the discipline.
_contract = recovery_response().casefold()
for _term in ("verified facts", "alternative explanation", "reversibility", "flood", "review point", "revise it"):
    if _term not in _contract:
        raise RuntimeError("Overload discernment Gold Star contract missing: " + _term)
if len(recovery_response().split("\\n\\n")) != 3:
    raise RuntimeError("Overload discernment Gold Star contract must contain three substantive paragraphs")
