"""Reusable visitor contract for small, reversible insight experiments."""
from __future__ import annotations
import re
from typing import Any

_VERSION = "1.0"
_TERMS = re.compile(r"\b(?:small|low[- ]risk|reversible)(?:[\s,/-]+(?:small|low[- ]risk|reversible))*[\s,/-]+experiment\b|\bexperiment\b.{0,100}\b(?:insight|idea|assumption|belief)\b|\b(?:test|try|put)\b.{0,80}\b(?:insight|idea)\b.{0,60}\b(?:practice|action|experiment)\b", re.I | re.S)

def is_reversible_experiment_question(question: str) -> bool:
    text = str(question or "").strip()
    return bool(text and _TERMS.search(text) and re.search(r"\b(?:next step|next action|reflect|broad insight|working insight|test an insight)\b", text, re.I))

def build_reversible_experiment_response() -> str:
    return (
        "Treat the insight as a working proposition to explore, not a conclusion that one experiment must prove. Choose one small action you can safely undo and carry it out in one clearly bounded situation—for example, try a different way of opening one conversation rather than changing how you communicate everywhere.\\n\\n"
        "Before you act, note what usually happens and what you expect this small change might affect. Name one observable sign that would suggest the change helped, one that would suggest it did not, and what would make you stop early. Decide when you will review it: one meeting, one conversation, or a few days may be enough. Keep the action within your control, and consider who else may be affected; do not use an experiment that exposes someone to avoidable risk, pressure, or unwanted consequences.\\n\\n"
        "Afterward, ask: What actually happened? What matched or differed from my expectation? What surprised me? Who was affected, including in ways I did not intend? What other explanation could account for the result? Then decide whether to repeat the action, adjust it, gather one more observation, or stop.\\n\\n"
        "A single trial tells you something about that action in that situation; it rarely settles a broad insight. Keep the conclusion proportionate to what you observed, and change only what the evidence gives you reason to change."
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
        "reversible_experiment_contract_version": _VERSION,
    })
    return result
