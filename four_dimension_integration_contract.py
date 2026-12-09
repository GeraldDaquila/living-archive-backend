"""Bounded response contract for integration across four human-development dimensions.

This rejects disclaimer-first or adjacent-resource-only answers and requires a
substantive synthesis. A contract PASS is task-fit evidence, never Gold Star
semantic certification or attribution to Living Archive canon.
"""
from __future__ import annotations
import re

VERSION = "1.0"


def requires_four_dimension_integration_contract(question: str) -> bool:
    q = re.sub(r"[^a-z0-9]+", " ", str(question or "").casefold()).strip()
    return bool(
        re.search(r"\bintegration\b", q)
        and all(re.search(r"\b" + term + r"\b", q) for term in (
            "cognitive", "emotional", "ethical", "spiritual"
        ))
        and re.search(r"\b(?:what does|what is|meaning|mean|across)\b", q)
    )


def evaluate_four_dimension_integration_response(response: str) -> dict:
    text = re.sub(r"\s+", " ", str(response or "")).casefold()
    checks = {
        "integration_defined_directly": bool(re.search(
            r"\bintegration\b.{0,180}\b(?:coheren|align|relationship|bring together|work together|whole|connect)\b"
            r"|\b(?:coheren|align|relationship|bring together|work together|whole|connect)\b.{0,180}\bintegration\b", text)),
        "cognitive_dimension_explained": bool(re.search(
            r"\bcognitive\b.{0,180}\b(?:understand|knowledge|reason|think|meaning|evidence|reflect)\b"
            r"|\b(?:understand|knowledge|reason|think|meaning|evidence|reflect)\b.{0,180}\bcognitive\b", text)),
        "emotional_dimension_explained": bool(re.search(
            r"\bemotional\b.{0,180}\b(?:feel|emotion|experience|recognize|regulate|empathy|aware)\b"
            r"|\b(?:feel|emotion|experience|recognize|regulate|empathy|aware)\b.{0,180}\bemotional\b", text)),
        "ethical_dimension_explained": bool(re.search(
            r"\bethical\b.{0,180}\b(?:value|principle|responsib|right|fair|just|conduct|choice)\b"
            r"|\b(?:value|principle|responsib|right|fair|just|conduct|choice)\b.{0,180}\bethical\b", text)),
        "spiritual_dimension_explained": bool(re.search(
            r"\bspiritual\b.{0,180}\b(?:meaning|purpose|connection|belong|transcend|faith|larger|being)\b"
            r"|\b(?:meaning|purpose|connection|belong|transcend|faith|larger|being)\b.{0,180}\bspiritual\b", text)),
        "cross_dimension_relationship_explained": bool(re.search(
            r"\b(?:interact|interaction|reinforce|inform one another|shape one another|in relationship|together|coherent whole|alignment|mutual influence|affect one another|affect each other|influence one another|integrat(?:e|ion|ed|ing))\b", text)\n            or re.search(r\"\\\\b(?:cognitive|emotional|ethical|spiritual)\\\\b.{0,100}\\\\b(?:influence|affect|shape|inform|guide|sustain|challenge|reshape)\\\\b\", text)
            and all(re.search(r"\b" + term + r"\b", text) for term in (
                "cognitive", "emotional", "ethical", "spiritual"
            ))),
        "concrete_practice_or_example": bool(re.search(
            r"\b(?:for example|in practice|consider a|a person|a difficult decision|decision asks|asks what|one practical)\b", text)),
        "non_perfection_or_non_equivalence_boundary": bool(re.search(
            r"\b(?:does not mean|not mean|not identical|not the same|does not require|not perfect|does not eliminate|can remain in tension|not a fixed sequence)\b", text)),
        "canonical_attribution_bounded": bool(re.search(
            r"\b(?:general concept|general synthesis|general interdisciplinary synthesis|not a canonical definition|without source verification|not claim.*archive|not attribute.*archive|does not claim.*archive)\b", text)),
    }
    failed = [name for name, passed in checks.items() if not passed]
    return {
        "version": VERSION,
        "status": "fail" if failed else "review_required",
        "checks": checks,
        "failed_checks": failed,
        "semantic_certification": False,
        "note": "A syntactic task-fit pass still requires human quality review and source verification before canonical or Gold Star attribution."
    }


def four_dimension_integration_recovery_response() -> str:
    """Substantive general synthesis; not an official Living Archive definition."""
    return (
        "Integration across cognitive, emotional, ethical, and spiritual dimensions means bringing "
        "understanding, feeling, values, and a sense of meaning into a coherent relationship, so they "
        "can inform how a person sees a situation and how they respond. It is not simply having all "
        "four capacities, but allowing each to contribute to the others without reducing one to another.\n\n"
        "Cognitive integration concerns understanding: connecting knowledge, reasoning, reflection, "
        "and experience into a clearer account of what is happening. Emotional integration concerns "
        "feeling: recognizing and making room for emotions, needs, and empathy, then using that "
        "information thoughtfully rather than suppressing it or letting it automatically dictate action. "
        "Ethical integration concerns choice and conduct: bringing considered principles, fairness, "
        "and responsibility into decisions, so values are practiced rather than merely professed. "
        "Spiritual integration concerns meaning and being: relating one's life to purpose, connection, "
        "belonging, or a larger horizon of meaning, whether understood religiously or nonreligiously.\n\n"
        "The dimensions affect one another. Understanding can help someone name an emotion accurately; "
        "emotional awareness can reveal who is being harmed or overlooked; ethical reflection can "
        "guide what should be done with that knowledge; and a deeper sense of purpose can sustain "
        "responsibility when the right action is difficult. In turn, values and lived experience can "
        "challenge assumptions, while reflection on meaning can reshape what a person considers important. "
        "Integration therefore involves mutual influence, not a rigid four-step sequence.\n\n"
        "For example, facing a difficult decision, a person can ask: What do the facts and reasoning "
        "show? What am I and others feeling, and what needs are those feelings signaling? What choice "
        "is fair and responsible? What purpose or deeper commitment should this action serve? Bringing "
        "the answers into conversation can produce a more considered response than relying on analysis, "
        "emotion, rules, or purpose alone.\n\n"
        "Integration does not mean perfect consistency, the absence of inner conflict, or that these "
        "dimensions are identical. They can remain in tension, and the work is to notice that tension, "
        "reflect, and make a responsible choice with humility. This is a general interdisciplinary "
        "synthesis, not a canonical Living Archive definition; any formal Archive-specific formulation "
        "requires verification against its published source texts."
    )
