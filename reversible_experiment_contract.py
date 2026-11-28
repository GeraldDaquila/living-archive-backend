"""Reusable visitor contract for small, reversible insight experiments."""
from __future__ import annotations
import re
from typing import Any

_VERSION = "1.1"
_TERMS = re.compile(r"\b(?:small|low[- ]risk|reversible)(?:[\s,/-]+(?:small|low[- ]risk|reversible))*[\s,/-]+experiment\b|\bexperiment\b.{0,100}\b(?:insight|idea|assumption|belief)\b|\b(?:test|try|put)\b.{0,80}\b(?:insight|idea)\b.{0,60}\b(?:practice|action|experiment)\b", re.I | re.S)

def is_reversible_experiment_question(question: str) -> bool:
    text = str(question or "").strip()
    return bool(text and _TERMS.search(text) and re.search(r"\b(?:next step|next action|reflect|broad insight|working insight|test an insight)\b", text, re.I))

def build_reversible_experiment_response() -> str:
    return (
        "Treat the insight as a working proposition, not a conclusion that one small trial must prove. Put it in a testable form: “If I try X in this situation, I may notice Y.” Choose one low-risk action within your control that you can stop or undo—for example, change how you open one conversation, not how you communicate everywhere.\n\n"
        "Before acting, note what usually happens in that situation. Decide what observable change would count as an encouraging signal, what would count as no improvement, and what adverse effect would make you stop early. Keep the observation window short: one conversation, one meeting, or a few days may be enough. If other people may be affected, choose an approach that respects their agency and does not expose them to avoidable pressure, risk, or unwanted consequences.\n\n"
        "Afterward, compare what happened with your usual baseline and your expectation. Ask: What changed, if anything? What surprised me? Who was affected, including unintentionally? Could timing, context, or another change explain the result? Then decide whether to repeat the same action, adjust one element, gather another observation, or stop.\n\n"
        "One trial tests an action in a particular situation; it rarely proves or disproves the broader insight. Keep your conclusion proportionate to the evidence, and broaden the change only after repeated, consistent signals with no meaningful adverse effects."
    )

def apply_reversible_experiment_boundary(question: str, payload: Any) -> Any:
    if not is_reversible_experiment_question(question) or not isinstance(payload, dict):
        return payload
    result = dict(payload)
    response = build_reversible_experiment_response()
    result["response"] = response
    if "answer" in result:
        result["answer"] = response
    result.update({
        "recommendation": None, "canonical_doorway": None, "authoritative_doorway": None,
        "doorway_title": None, "doorway_url": None, "doorway_rationale": None,
        "doorway_decision": "omit", "doorway_selection_status": "NO_VERIFIED_INCREMENTAL_DESTINATION",
        "doorway_selection_evaluated": True, "doorway_selection_source": "reversible_experiment_contract",
        "doorway_omission_reason": "NO_DISTINCT_VERIFIED_INCREMENTAL_CONTINUATION",
        # Omission is terminal across both canonical and legacy visitor adapters.
        "selected": [], "why_each": {},
        "reversible_experiment_contract_version": _VERSION,
    })
    return result
