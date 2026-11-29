"""Reusable visitor contract for small, reversible insight experiments."""
from __future__ import annotations
import re
from typing import Any

_VERSION = "1.3"
_TERMS = re.compile(r"\\b(?:small|low[- ]risk|reversible)(?:[\\s,/-]+(?:small|low[- ]risk|reversible))*[\\s,/-]+experiment\\b|\\bexperiment\\b.{0,100}\\b(?:insight|idea|assumption|belief)\\b|\\b(?:test|try|put)\\b.{0,80}\\b(?:insight|idea)\\b.{0,60}\\b(?:practice|action|experiment)\\b", re.I | re.S)


def is_reversible_experiment_question(question: str) -> bool:
    text = str(question or "").strip()
    return bool(text and _TERMS.search(text) and re.search(
        r"\\b(?:next step|next action|reflect|broad insight|working insight|test an insight)\\b",
        text,
        re.I,
    ))


def build_reversible_experiment_response() -> str:
    """Return a complete answer with block-level reflection headings safe for renderers."""
    return (
        "Treat the broad insight as a **working proposition**, not a truth that one trial must prove. "
        "Make it testable in this form: *If I try X in this situation, I may notice Y.* "
        "Choose one action you control that is low-risk, limited in scope, and easy to stop or undo.\\n\\n"
        "**Worked example:** Suppose your insight is that asking before advising leads to better conversations. "
        "In one low-stakes conversation, ask one open question before offering your view. Your baseline is how "
        "that conversation usually unfolds; the signal is whether the other person has more room to explain "
        "their concern. Stop if the change feels pressuring or unwelcome. This tests one small practice, not "
        "whether the insight is universally true.\\n\\n"
        "### 1. Define the small experiment\\n\\n"
        "- **Action:** State exactly what you will do, and where or with whom.\\n"
        "- **Boundary:** Limit it to one conversation, one meeting, or a few days. Do not make the trial larger "
        "or harder to reverse than the question requires.\\n\\n"
        "### 2. Decide what would count before you begin\\n\\n"
        "- **Baseline:** Note what usually happens in this situation, so you have something real to compare.\\n"
        "- **Observable signal:** Name one change you could actually notice that would support the proposition; "
        "also recognize what would count as no improvement. Avoid measuring more than the decision needs.\\n"
        "- **Stop condition:** Decide what adverse effect, unwanted pressure, or meaningful cost would make you "
        "stop early. If other people may be affected, respect their agency and do not expose them to avoidable "
        "risk or unwanted consequences.\\n\\n"
        "### 3. Reflect after the trial\\n\\n"
        "Compare what happened with your baseline and expectation. Use these questions as a separate check, "
        "not as a scorecard. Each question is set as its own heading so it remains a distinct reflection step "
        "even in renderers that collapse single line breaks.\\n\\n"
        "#### 1. What happened?\\n\\n"
        "What changed, if anything, and what was unexpected?\\n\\n"
        "#### 2. Who was affected?\\n\\n"
        "Include yourself and anyone affected unintentionally. What costs or tensions appeared?\\n\\n"
        "#### 3. What else could explain it?\\n\\n"
        "Could timing, context, or another change explain the result? What is the smallest sensible next move?\\n\\n"
        "**Then decide:** repeat the same trial, adjust one element, gather one more observation, or stop.\\n\\n"
        "One trial tells you about one action in one context; a single trial rarely proves or disproves the "
        "broader insight. Keep the conclusion proportionate to the evidence. Broaden the change only after "
        "repeated, consistent signals and no meaningful adverse effects."
    )


def apply_reversible_experiment_boundary(question: str, payload: Any) -> Any:
    if not is_reversible_experiment_question(question) or not isinstance(payload, dict):
        return payload
    result = dict(payload)
    response = build_reversible_experiment_response()
    result["response"] = response
    if "answer" in result:
        result["answer"] = response
    # Terminal omission must clear every compatibility alias consumed by
    # current and legacy visitor renderers, not only the canonical card fields.
    for key in (
        "recommendation", "recommendations", "canonical_doorway", "doorway",
        "authoritative_doorway", "canonical_recommendation", "archive_doorway",
        "recommendation_canonical_primary", "recommendation_canonical_secondary",
        "recommendation_canonical", "recommended_resource", "recommended_resources",
        "recommendation_title", "recommendation_url", "doorway_title", "doorway_url",
        "doorway_rationale", "doorway_resource_id", "doorway_id",
    ):
        result[key] = None
    result.update({
        "doorway_decision": "omit",
        "doorway_selection_status": "NO_VERIFIED_INCREMENTAL_DESTINATION",
        "doorway_selection_evaluated": True,
        "doorway_selection_source": "reversible_experiment_contract",
        "doorway_omission_reason": "NO_DISTINCT_VERIFIED_INCREMENTAL_CONTINUATION",
        "selected": [], "why_each": {},
        "reversible_experiment_contract_version": _VERSION,
    })
    return result
