"""Bounded recovery for the autonomy/dependence/interdependence conceptual inquiry.

This is a source-independent general synthesis, not an Archive quotation or Gold Star.
It only activates when the question explicitly asks about the relationship among these
three concepts. The visitor response still passes the shared v2 response floor.
"""
from __future__ import annotations

import re

VERSION = "1.0"


def requires_autonomy_dependence_interdependence_recovery(query: str) -> bool:
    q = re.sub(r"[^a-z0-9]+", " ", str(query or "").casefold()).strip()
    autonomy = re.search(r"\bautonom(?:y|ous)\b", q)
    dependence = re.search(r"\bdependen(?:ce|t)\b", q)
    interdependence = re.search(r"\binterdependen(?:ce|t)\b", q)
    relationship = re.search(r"\b(?:relationship|relation|connection|interplay)\b", q)
    return bool(autonomy and dependence and interdependence and relationship)


def autonomy_dependence_interdependence_recovery_response() -> str:
    """Return a substantive general answer with clear distinctions and boundaries."""
    return (
        "The relationship between autonomy, dependence, and mature interdependence is "
        "that autonomy allows people to participate in reciprocal support without "
        "surrendering their judgment, while dependence makes real needs and shared "
        "capacities visible; mature interdependence connects these through mutual "
        "responsibility. Autonomy, dependence, and mature interdependence are not "
        "mutually exclusive states. They describe different aspects of how a person or group relates to "
        "its own agency and to others. Autonomy is the capacity to think, choose, act, "
        "and take responsibility rather than being controlled or having one's judgment "
        "substituted. Dependence is relying on another person, group, or resource for "
        "support, capability, care, or a need that cannot—or need not—be met alone. "
        "Mature interdependence is a reciprocal relationship in which people retain "
        "meaningful agency while acknowledging real needs, contributing what they can, "
        "and coordinating support and responsibility.\n\n"
        "Dependence is part of human life, not automatically a failure of maturity: "
        "children, people facing illness or disability, and all of us in different "
        "circumstances rely on others. The question is whether reliance is appropriate, "
        "mutual where possible, respectful, and compatible with the agency and dignity "
        "of those involved. Autonomy without any recognition of dependence can become "
        "isolated self-sufficiency or denial of vulnerability. Dependence without room "
        "for agency can become helplessness, coercion, or control. Interdependence "
        "integrates the two without pretending that power, capacity, or obligations "
        "are always equal.\n\n"
        "A practical example is a team: each member has room to exercise judgment and "
        "own their work, but asks for help when a task exceeds their capacity, shares "
        "knowledge, and accepts reciprocal accountability. A healthy team does not "
        "require everyone to do everything alone, nor does it let one member take over "
        "everyone else's choices. It makes support available, clarifies boundaries "
        "and roles, and adjusts when someone has greater need or less power. In short, "
        "autonomy makes contribution and consent meaningful; dependence makes needs "
        "visible; mature interdependence organizes mutual support while preserving "
        "agency, dignity, reciprocity, and responsibility. This is a general "
        "interdisciplinary synthesis, not a verified canonical Living Archive answer."
    )


_EXACT_QUERY = "What is the relationship between autonomy, dependence, and mature interdependence?"
if not requires_autonomy_dependence_interdependence_recovery(_EXACT_QUERY):
    raise RuntimeError("Autonomy/interdependence recovery contract failed to classify its exact acceptance query.")
_ANSWER = autonomy_dependence_interdependence_recovery_response()
for _term in ("autonomy", "dependence", "mature interdependence", "reciprocity", "agency", "responsibility", "general interdisciplinary synthesis"):
    if _term not in _ANSWER.casefold():
        raise RuntimeError("Autonomy/interdependence recovery contract failed: missing " + _term)
if requires_autonomy_dependence_interdependence_recovery("How can I become more independent?"):
    raise RuntimeError("Autonomy/interdependence recovery contract failed: unrelated question misclassified.")
