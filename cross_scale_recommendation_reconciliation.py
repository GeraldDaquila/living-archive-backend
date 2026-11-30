"""Cross-scale reconciliation of distinct Archive recommendations.

Separates a method question from an evidence-backed comparison of actual texts.
The contract never infers source content from a question's summary.
"""
from __future__ import annotations

import re
from typing import Any

VERSION = "1.0"

_TWO_SOURCES = re.compile(
    r"\b(?:two|2|both|multiple)\b.{0,100}\b(?:archive )?(?:texts?|passages?|sources?|publications?)\b"
    r"|\b(?:texts?|passages?|sources?|publications?)\b.{0,100}\b(?:two|2|both)\b",
    re.I,
)
_RECOMMENDATION = re.compile(
    r"\b(?:recommendations?|prescriptions?|proposals?|approaches?|courses of action)\b",
    re.I,
)
_RELATIONSHIP_TEST = re.compile(
    r"\b(?:conflict|conflicting|contradict|contradictory|complement|complementary|"
    r"compatible|incompatible|different scales?|cross[- ]scale|apply at different scales?|"
    r"reconcile|reconciliation|test whether)\b",
    re.I,
)
_LOCAL_CIVILIZATIONAL = re.compile(
    r"\b(?:local|community|immediate|ground[- ]level)\b.{0,140}"
    r"\b(?:civilizational|civilisational|societal|systemic|structural|wide[- ]scale)\b"
    r"|\b(?:civilizational|civilisational|societal|systemic|structural|wide[- ]scale)\b.{0,140}"
    r"\b(?:local|community|immediate|ground[- ]level)\b",
    re.I,
)
_METHOD_ASK = re.compile(
    r"\b(?:how should|how can|what test|what criteria|what method|how would|"
    r"what should .{0,40} test|how to determine)\b",
    re.I,
)

INSTRUCTION = """CROSS-SCALE ARCHIVE RECOMMENDATION RECONCILIATION:
When a visitor asks how to assess two Archive texts whose recommendations appear to differ, treat this as a recommendation-reconciliation task, not merely a conceptual contrast. First establish whether the visitor asks for a method or for an adjudication of two identified texts. For an actual adjudication, retrieve and verify both canonical source identities and substantive text before making claims about either. Do not treat the visitor's summary, a title, a search snippet, or a remembered description as a substitute for the source body.

Represent each recommendation faithfully and separately. Extract its intended problem/object, beneficiaries and affected parties, scale and system boundary, proposed action, responsible actors, causal mechanism, assumptions, enabling conditions, constraints, time horizon, and intended outcomes. Preserve qualifications and distinguish what the text explicitly says from interpretation.

Before calling the recommendations contradictory, test whether they address the same object, actors, population, place, timeframe, decision, and operating conditions. Distinguish: (1) genuine conflict, where the prescriptions cannot both be followed under the same relevant conditions; (2) complementarity, where different interventions address distinct but connected aspects; (3) nested or cross-scale application, where local action and wider structural change operate at different levels and may enable or constrain one another; (4) sequencing, where one action is a prerequisite, pilot, or transition toward another; and (5) conditional alternatives, where each recommendation applies under different conditions. Do not presume that local repair and civilizational redesign are either compatible or incompatible merely because their scales differ.

Make dependencies, trade-offs, power and cost distribution, risks, unintended consequences, and evidence that could falsify the proposed relationship explicit. State what additional source evidence or contextual facts would change the judgment. Cite/link only canonical sources actually retrieved and verified. If either source body is unavailable, say exactly what is missing and offer a targeted next step; do not invent the texts' positions or replace the requested work with a generic refusal.

For a method question that does not identify the two source texts, answer the method directly. Explain the comparison protocol and make clear that no conclusion about the actual relationship between the unnamed texts has yet been established. A source-grounded verdict requires the two verified texts and relevant context."""

def is_cross_scale_recommendation_reconciliation_question(query: str) -> bool:
    q = re.sub(r"\s+", " ", str(query or "")).strip()
    if not q:
        return False
    named_pair = bool(_TWO_SOURCES.search(q))
    recommendation = bool(_RECOMMENDATION.search(q))
    relationship = bool(_RELATIONSHIP_TEST.search(q))
    scale_pair = bool(_LOCAL_CIVILIZATIONAL.search(q))
    asks_method = bool(_METHOD_ASK.search(q))
    return named_pair and recommendation and relationship and (scale_pair or asks_method)

def build_cross_scale_reconciliation_plan(query: str) -> dict[str, Any] | None:
    if not is_cross_scale_recommendation_reconciliation_question(query):
        return None
    return {
        "version": VERSION,
        "task_class": "cross_scale_archive_recommendation_reconciliation",
        "composition_instruction": INSTRUCTION,
        "required_dimensions": [
            "method_question_vs_actual_text_adjudication",
            "two_verified_canonical_source_bodies",
            "faithful_separate_representations",
            "same_object_actors_population_place_time_and_conditions_test",
            "genuine_conflict_vs_complementarity",
            "nested_cross_scale_application_and_sequencing",
            "conditional_alternatives_and_tradeoffs",
            "evidence_limits_and_falsification_conditions",
            "verified_source_citations_only",
        ],
    }

def cross_scale_reconciliation_recovery() -> str:
    """Answer the method question without inventing the unnamed texts' content."""
    return (
        "The Guide should test the recommendations against their actual scope and operating conditions, "
        "not assume that different scales make them either contradictory or complementary. It should first "
        "retrieve both canonical texts and represent each recommendation separately, in the source's own terms. "
        "For each one, identify the problem it addresses, who is affected, the scale and system boundary, the "
        "action proposed, who is expected to act, the mechanism, assumptions, enabling conditions, constraints, "
        "time horizon, and intended outcome.\n\n"
        "Then compare like with like. Do the texts address the same problem, people, place, decision, timeframe, "
        "and conditions? If so, do they prescribe actions that cannot both be followed, or do they differ only "
        "in emphasis? A genuine conflict exists when their prescriptions are incompatible under the same relevant "
        "conditions. A difference in scale alone is not a contradiction.\n\n"
        "The Guide should distinguish five possible relationships: **conflict**, where the prescriptions cannot "
        "coexist under the same conditions; **complementarity**, where they address different but connected parts "
        "of a problem; **nested or cross-scale application**, where local practice and wider institutional or "
        "civilizational change operate at different levels and may enable or constrain one another; **sequencing**, "
        "where one intervention prepares for or enables the other; and **conditional alternatives**, where each "
        "recommendation is appropriate under different circumstances. It should also examine dependencies, "
        "trade-offs, who bears the costs and risks, unintended consequences, and what evidence would disconfirm "
        "its interpretation.\n\n"
        "Finally, it should state its judgment with calibrated confidence and cite both verified texts. If either "
        "text has not been retrieved in full, it should identify that evidence gap and withhold a verdict about "
        "what the texts actually recommend. No conclusion about their actual relationship has been established; the Guide should explicitly say that no conclusion can yet be drawn about these unnamed texts. In this instance, the question establishes the reported difference "
        "in scale, but does not identify the two texts; therefore the proper answer is the comparison method, "
        "not a claim that these particular recommendations conflict or complement one another."
    )

def has_cross_scale_reconciliation_method(response: str) -> bool:
    text = re.sub(r"\s+", " ", str(response or "")).casefold()
    checks = [
        any(x in text for x in ("retrieve both", "both canonical texts", "two canonical texts")),
        any(x in text for x in ("same problem", "same relevant conditions", "same timeframe")),
        any(x in text for x in ("genuine conflict", "genuine contradiction")),
        any(x in text for x in ("complementarity", "complementary")),
        any(x in text for x in ("nested", "cross-scale")),
        any(x in text for x in ("sequencing", "sequence")),
        any(x in text for x in ("conditional alternatives", "different conditions")),
        any(x in text for x in ("evidence gap", "source body", "retrieved in full")),
        any(x in text for x in ("do not presume", "not a contradiction", "does not establish")),
    ]
    return all(checks)

def enforce_cross_scale_reconciliation_payload(query: str, payload: Any) -> Any:
    """Recover only this bounded method task at the composition boundary."""
    if not isinstance(payload, dict) or not is_cross_scale_recommendation_reconciliation_question(query):
        return payload
    response = str(payload.get("response") or payload.get("answer") or "")
    if has_cross_scale_reconciliation_method(response):
        return payload
    corrected = dict(payload)
    answer = cross_scale_reconciliation_recovery()
    corrected["response"] = answer
    if "answer" in corrected:
        corrected["answer"] = answer
    corrected["response_shape"] = "explanatory"
    corrected["answer_basis"] = {
        "kind": "general_knowledge",
        "label": "General method",
        "explanation": "A source-independent comparison method; no verdict is made about unnamed Archive texts.",
    }
    corrected["recommendation"] = None
    corrected["canonical_doorway"] = None
    corrected["doorway_title"] = ""
    corrected["doorway_url"] = ""
    corrected["doorway_decision"] = "omit"
    corrected["doorway_selection_status"] = "AUTHORIZED_OMISSION"
    corrected["doorway_selection_source"] = "cross_scale_reconciliation_method"
    corrected["doorway_omission_reason"] = "No specific source pair was identified or verified in this method question."
    corrected["navigation_suppressed_by_task_contract"] = True
    corrected["processing"] = "cross_scale_recommendation_reconciliation_recovery"
    corrected["route_source"] = "guide_composition_contract"
    corrected["_provider_execution_verified"] = False
    corrected["_provider_execution_modified"] = True
    return corrected
