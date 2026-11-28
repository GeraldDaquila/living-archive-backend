"""Question-specific contract for contemplative practice and relational accountability.

This is a narrow response-quality boundary, not a diagnosis or a claim about motive.
It protects both the legitimacy of self-regulation and the affected person's stake
when an unresolved conversation about harm is being postponed.
"""
from __future__ import annotations

import re
from typing import Any, Dict

VERSION = "1.0"

_PRACTICE = re.compile(
    r"\b(?:contemplat\w*|meditat\w*|prayer|pray\w*|retreat|"
    r"mindfulness|breathwork|grounding|self[- ]regulat\w*)\b", re.I
)
_AVOIDANCE = re.compile(
    r"\b(?:avoid\w*|evad\w*|sidestep\w*|postpon\w*|delay\w*|"
    r"put(?:ting)?\s+off|not\s+return\w*)\b", re.I
)
_RELATIONAL_STAKES = re.compile(
    r"\b(?:harm|hurt|injur\w*|breach|accountab\w*|responsib\w*|"
    r"repair|conflict|conversation|talk|discussion|relationship)\b", re.I
)


def is_contemplative_relational_accountability_question(question: str) -> bool:
    """Recognize only practice + avoidance + unresolved interpersonal stakes."""
    text = " ".join(str(question or "").split())
    return bool(
        _PRACTICE.search(text)
        and _AVOIDANCE.search(text)
        and _RELATIONAL_STAKES.search(text)
        and re.search(r"\b(?:conversation|talk|discussion|relationship|person|people)\b", text, re.I)
        and re.search(r"\b(?:harm|hurt|injur\w*|accountab\w*|responsib\w*|repair)\b", text, re.I)
    )


def evaluate_contemplative_relational_accountability_response(
    question: str, response: str
) -> Dict[str, Any]:
    """Conservative structural admission check; not semantic certification."""
    applies = is_contemplative_relational_accountability_question(question)
    if not applies:
        return {"version": VERSION, "applies": False, "passed": True, "missing": []}

    text = " ".join(str(response or "").split()).casefold()
    checks = {
        "practice_respected": bool(re.search(
            r"\b(?:practice|contemplation|meditation|prayer)\b.{0,100}\b(?:valuable|valid|support|respect|not the problem)\b|"
            r"\b(?:valuable|valid|supportive)\b.{0,80}\b(?:practice|contemplation|meditation|prayer)\b", text
        )),
        "bounded_pause_vs_avoidance": bool(re.search(
            r"\b(?:bounded|short|temporary|communicated)\b.{0,100}\b(?:pause|break|time)\b|"
            r"\b(?:pause|break)\b.{0,100}\b(?:return|revisit|resume)\b", text
        ) and re.search(r"\b(?:avoidance|avoid|postpon|delay|indefinite)\w*\b", text)),
        "observable_avoidance_pattern": bool(
            re.search(r"\b(?:repeated|repeatedly|missed|uncommunicated|indefinite|renegotiat|pass without)\w*\b", text)
            and re.search(r"\b(?:avoidance|avoid|delay|postpon|conversation)\w*\b", text)
        ),
        "affected_person_stake": bool(
            re.search(r"\b(?:other person|person affected|person harmed|people affected)\b", text)
            and re.search(
                r"\b(?:legitimate stake|stake in the impact|their experience|impact on them|impact on the other person|"
                r"left waiting|left uncertain|uncertainty|effects on them|harm they experienced)\b",
                text,
            )
        ),
        "explicit_return_commitment": bool(
            re.search(
                r"\b(?:talk|conversation)\b.{0,40}\b(?:at|by|on)\b",
                text,
            )
            or re.search(
                r"\b(?:return|come back|revisit|resume)\b.{0,40}"
                r"\b(?:conversation|talk)\b.{0,40}\b(?:at|by|on|time)\b",
                text,
            )
            or re.search(
                r"\b(?:specific|agreed)\s+time\b.{0,40}"
                r"\b(?:to talk|to return to (?:the )?conversation|"
                r"to come back to (?:the )?conversation)\b",
                text,
            )
        ),
        "accountable_communication_script": bool(
            re.search(r"\b(?:i need|i would like|can we|i am not dropping|i will come back)\b", text)
            and re.search(r"\b(?:talk|conversation|return|come back|revisit)\b", text)
        ),
        "safety_and_power_context": bool(re.search(
            r"\b(?:safety|safe|coercion|retaliation|power imbalance|power difference|"
            r"mediated|support person|facilitator)\b", text
        )),
        "practice_serves_engagement": bool(re.search(
            r"\b(?:prepare|preparation|ground|listen|listening|accountability|repair)\b", text
        )),
    }
    missing = [name for name, passed in checks.items() if not passed]
    return {
        "version": VERSION,
        "applies": True,
        "passed": not missing,
        "missing": missing,
    }


def contemplative_relational_accountability_recovery() -> str:
    """Bounded recovery preserving practice, accountability, agency, and safety."""
    return (
        "A contemplative practice can be genuinely valuable: it may help you settle, "
        "notice your reactions, and become able to listen without escalating the harm. "
        "The question is not whether the practice is good or bad, but whether the pause "
        "helps you return to the unresolved responsibility or quietly replaces that return.\n\n"
        "A short, communicated pause can be responsible when it has a credible, specific return time. "
        "Avoidance becomes more likely when the other person is left without an explanation, "
        "the conversation is repeatedly postponed, or agreed return times pass without "
        "renegotiation. The harm and its effects do not disappear during the silence; the "
        "person affected has a legitimate stake in knowing that the issue has not been abandoned.\n\n"
        "You could say: “I want to take a little time to settle so I can listen and respond "
        "carefully. I am not dropping this conversation or the harm we need to address. "
        "Can we talk at [specific time]? If I cannot make that time, I will tell you before "
        "then and agree on another time.” The important part is to keep that commitment, "
        "or renegotiate it before it lapses—not to promise a return simply to end the moment.\n\n"
        "Use the practice to prepare for honest listening, acknowledging impact, taking "
        "responsibility where it is yours, and discussing what repair may be needed. Also "
        "consider safety and power: if direct conversation could expose someone to coercion, "
        "retaliation, or further harm, do not force a private confrontation. A trusted support "
        "person, mediator, advocate, or safer written channel may be more appropriate.\n\n"
        "A practical next step is to communicate a realistic return time now, then follow "
        "through or renegotiate it transparently. That respects the practice without asking "
        "the affected person to carry the uncertainty indefinitely."
    )
