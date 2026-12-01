"""Question-scoped answer contract for sacred infrastructure and practical care.

This is a bounded explanatory frame, not a canonical Living Archive doctrine.
"""
import re
from typing import Any

_VERSION = "1.0.0"
_ACTION_TERMS = r"\b(?:care|protect|nurture|maintain|sustain|steward|support|preserve|tend)\w*\b"


def is_sacred_infrastructure_question(question: str) -> bool:
    text = str(question or "")
    return bool(
        re.search(r"\bsacred\s+infrastructure\b", text, re.I)
        and re.search(_ACTION_TERMS, text, re.I)
    )


def evaluate_sacred_infrastructure_response(question: str, response: str) -> dict[str, Any]:
    if not is_sacred_infrastructure_question(question):
        return {"applies": False, "passed": True, "version": _VERSION, "missing": []}
    text = str(response or "")
    required = {
        "relationships": r"\brelationships?\b",
        "places": r"\bplaces?\b",
        "practices": r"\bpractices?\b",
        "institutions": r"\binstitutions?\b",
        "care_actions": r"\b(?:listen|ask|participat|maintain|repair|protect|contribute|support|consent|reciproc|care|preserv|steward)\w*\b",
        "agency_and_consent": r"\b(?:consent|declin|agency|voluntar)\w*\b",
        "non_doctrine_boundary": r"\b(?:not a claim|not a canonical|not canonical|not a doctrine|not doctrine)\b",
    }
    missing = [name for name, pattern in required.items() if not re.search(pattern, text, re.I)]
    return {"applies": True, "passed": not missing, "version": _VERSION, "missing": missing}


def build_sacred_infrastructure_instruction(question: str) -> str:
    if not is_sacred_infrastructure_question(question):
        return ""
    return (
        "SACRED INFRASTRUCTURE AND PRACTICAL CARE: Treat relationships, places, practices, "
        "and institutions as a useful set of observation lenses, not as a canonical four-part "
        "Living Archive doctrine. Explain each lens with concrete examples, show how they overlap, "
        "and offer practical, consent-respecting ways to care for what is already present. "
        "Preserve local knowledge, agency, privacy, and the right to decline; do not imply ownership "
        "or authority over a community."
    )


def build_sacred_infrastructure_recovery() -> str:
    return (
        "You can begin by noticing four connected forms of shared life.\n\n"
        "**Relationships** are the ties of trust, reciprocity, mutual aid, and obligation "
        "between people. Look for who checks on whom, shares knowledge, resolves conflict, "
        "and shows up when help is needed.\n\n"
        "**Places** are the shared settings that support life: homes, streets, gardens, "
        "watersheds, gathering spaces, and other cared-for environments. Notice who can "
        "use them, who maintains them, and whether they remain welcoming and accessible.\n\n"
        "**Practices** are the repeated ways people care, cooperate, learn, celebrate, "
        "make decisions, and pass knowledge on. A practice becomes infrastructure when "
        "people can rely on it and others can learn to sustain it.\n\n"
        "**Institutions** are the formal and informal arrangements that hold responsibilities "
        "over time: associations, schools, cooperatives, local services, customary groups, "
        "and public bodies. Notice how they make decisions, account for their actions, "
        "and respond to the people affected.\n\n"
        "These forms overlap. A community garden, for example, is a place sustained by "
        "relationships, recurring practices, and some arrangement for shared responsibility.\n\n"
        "To care for what you find, start small: listen to the people already involved; "
        "ask what is needed before taking over; contribute reliably to an existing practice; "
        "help maintain or repair a shared place; make introductions or share skills where "
        "welcome; and support fair, transparent ways of making decisions. Respect consent, "
        "local knowledge, privacy, and the right of people to decline. Notice who is missing "
        "or carrying too much of the work, and avoid adding obligations without agreement. "
        "Care is sustained participation, not ownership or control.\n\n"
        "This is a practical way to observe social and communal life, not a claim that the "
        "Living Archive defines a canonical four-part doctrine of sacred infrastructure."
    )
