"""Question-scoped contract for translating planetary anchoring into situated stewardship.

Preserves symbolic and literal readings while separating embodied meaning,
ecological participation, systems reasoning, and claims about physical science.
"""
from __future__ import annotations

import re
from typing import Any

QUESTION_PATTERN = re.compile(
    r"(?=.*\bplanetary\s+anchoring\b)"
    r"(?=.*\b(?:local|embodied|today|action|practice)\b).*",
    re.I | re.S,
)


def is_planetary_anchoring_action_question(question: str) -> bool:
    return bool(QUESTION_PATTERN.search(" ".join(str(question or "").split())))


def build_planetary_anchoring_action_instruction(question: str = "") -> str:
    if not is_planetary_anchoring_action_question(question):
        return ""
    return (
        "PLANETARY ANCHORING TO SITUATED STEWARDSHIP: Preserve symbolic and literal "
        "readings when the visitor raises both; do not collapse the idea into one "
        "ritual or force a choice. Distinguish personal grounding, ecological care, "
        "and collective/systemic stewardship. Offer a feasible action that adapts to "
        "the visitor's place, abilities, access, and local ecology; never assume bare "
        "feet, private land, soil, a garden, mobility, or access to a shoreline. Explain "
        "the connection between the action and the living systems it touches, but do "
        "not imply that one act measurably changes planetary conditions. Ground "
        "interconnectedness in ordinary ecological and social interdependence. Do not "
        "use quantum entanglement or quantum physics as proof of metaphysical unity or "
        "ecological interconnectedness; distinguish metaphor, systems reasoning, and "
        "empirical scientific claims. Give a coherent progression from orientation to "
        "situated action to its proper scale and limits. End with at most one optional, "
        "specific invitation to identify a locally meaningful action; the answer must "
        "be complete without personal disclosure or an Archive doorway."
    )


def evaluate_planetary_anchoring_action_response(question: str, response: str) -> dict[str, Any]:
    if not is_planetary_anchoring_action_question(question):
        return {"applies": False, "passed": True, "missing": []}
    text = " ".join(str(response or "").casefold().split())
    checks = {
        "symbolic_and_literal_distinction": bool(re.search(r"symbolic.{0,180}literal|literal.{0,180}symbolic", text)),
        "embodied_action_is_adaptable": any(term in text for term in ("wherever you are", "adapt", "if you have access", "without needing", "choose a form of contact")),
        "does_not_assume_barefoot_or_land_access": not bool(re.search(r"must (?:stand|walk) barefoot|begin by standing barefoot|you need (?:soil|a garden|private land)", text)),
        "ecological_mechanism": any(term in text for term in ("water", "soil", "habitat", "living systems", "local ecosystem", "waste", "native")),
        "scale_and_limits": bool(re.search(r"one action.{0,160}(?:does not|cannot).{0,100}(?:change|stabilize|solve|measure)", text)),
        "science_boundary": bool(re.search(r"quantum.{0,180}(?:does not|cannot|is not).{0,100}(?:prove|evidence|demonstrate)", text)) or "does not rely on quantum physics" in text),
        "stewardship_connection": any(term in text for term in ("stewardship", "care for", "responsibility to", "care of")),
        "specific_invitation_or_clean_close": bool(re.search(r"(?:tell me|share|describe).{0,100}(?:local|place|environment|community)", text)) or text.endswith(("today.", "there.", "together.")),
    }
    missing = [name for name, passed in checks.items() if not passed]
    return {"applies": True, "passed": not missing, "checks": checks, "missing": missing}


def build_planetary_anchoring_action_recovery() -> str:
    """Return a concise, adaptable answer that satisfies the visitor-facing contract."""
    return (
        "Planetary anchoring can be understood symbolically and literally, and the two "
        "readings can support each other. Symbolically, it is a way of remembering that "
        "your life is not separate from the living world that sustains it. Literally, it "
        "is the experience of being a body in a particular place, dependent on air, water, "
        "food, shelter, and other forms of life. You do not need to perform one prescribed "
        "ritual for either meaning to be real to you.\n\n"
        "Begin with attention to where you are. Pause for a moment and notice one immediate "
        "relationship: the air you breathe, the water you use, the ground beneath a building, "
        "a tree or bird nearby, or the people who care for the place. If direct contact with "
        "soil or grass is available and comfortable, you may choose it; if not, a moment of "
        "quiet attention from a doorway, window, pavement, or shared space is equally "
        "available. Adapt the practice to the place and access you actually have. The point is presence, not a test of access or purity.\n\n"
        "Then let that attention become one small act of stewardship suited to your actual "
        "surroundings: prevent food or water waste, care for a plant or habitat you are "
        "responsible for, dispose of litter properly, reduce a source of avoidable waste, "
        "or support a neighbor or local group caring for a shared place. Choose an action "
        "that is safe, welcome, and within your authority; care for shared places should "
        "respect the people and communities who live there.\n\n"
        "The connection is practical: human health and daily life depend on ecological "
        "systems, and repeated choices can support or burden those systems. Systems thinking "
        "helps us see these relationships; quantum entanglement does not prove metaphysical "
        "unity or serve as evidence for ecological interconnectedness. One action does not "
        "change or stabilize planetary conditions by itself. Its value is that it expresses "
        "a relationship of care, and can become part of sustained household, community, and "
        "institutional practice.\n\n"
        "A useful principle is: let awareness of belonging become care for the particular "
        "place and relationships within your reach. If you describe the kind of place you "
        "are in, I can help identify an action that fits its real conditions."
    )
