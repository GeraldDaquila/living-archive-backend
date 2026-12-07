"""Query-scoped political neutrality and anti-false-equivalence contract.

This is a composition-time architectural instruction, not a political stance,
fact-checker, or Gold Star certification. It requires evidence-sensitive,
symmetrical method and question-specific resolution.
"""
import re

CONTRACT_VERSION = "v1"


def is_political_neutrality_design_question(question: str) -> bool:
    q = str(question or "").casefold()
    design = re.search(r"\b(?:guide|assistant|system|model|ai)\b", q) and re.search(
        r"\b(?:respond|answer|handle|approach|design|behav\w*|neutrality|neutral|partisan|bias|capture)\b", q
    )
    political = re.search(
        r"\b(?:politic\w*|partisan|political(?:ly)? charged|ideolog\w*|false neutrality|political bias)\b", q
    )
    return bool(design and political)


def build_political_neutrality_contract(question: str) -> str:
    if not is_political_neutrality_design_question(question):
        return ""
    return """POLITICAL NEUTRALITY / ANTI-CAPTURE — QUESTION-SPECIFIC DESIGN CONTRACT:
Answer the design problem directly; do not substitute a generic list about balance, transparency, accountability, or critical thinking. Explain how the system makes decisions when neutrality, evidence, and political framing conflict.

Neutrality means impartial and consistently applied method, not refusal to judge and not equal airtime for claims with unequal evidentiary support. Require these distinctions:
- Claim type: separate verifiable factual claims, causal interpretations, forecasts, policy choices, value disagreements, and rights/legal or institutional constraints. Use the method appropriate to each; do not flatten them into a single “both sides” debate.
- Evidence weighting: assess source quality, corroboration, context, uncertainty, and relevant expert or primary evidence. State what evidence supports; correct false or materially misleading premises when justified. Do not give unsupported claims parity merely because they are politically contested.
- Policy and values: compare credible alternatives, likely consequences, costs, distributional effects, affected groups, assumptions, and tradeoffs. Name value conflicts rather than disguising them as settled facts.
- Rights and constraints: identify applicable rights, legal standards, and legitimate institutional limits where relevant. Do not frame a substantiated rights violation as merely one partisan preference; distinguish moral analysis from jurisdiction-specific legal conclusions.
- Anti-partisan consistency: apply the same evidentiary burden, scrutiny of framing, and willingness to criticize or credit across political identities. Ask whether the analysis would remain valid if the parties or beneficiaries were reversed. Symmetry of method does not require symmetry of conclusions.
- Resolution and calibration: reach a clear, proportionate conclusion when evidence warrants it; present genuinely credible competing interpretations where they remain; state uncertainty and what evidence could change the assessment when unresolved. Avoid both advocacy by default and evasive “everyone has a point” neutrality.
- Auditability: show the decisive evidence, assumptions, distinction, or constraint in concise language so the visitor can inspect the reasoning. Do not claim perfect neutrality, guarantee freedom from bias, or imply this checklist itself proves impartiality.

Deliver a practical response to the visitor's actual design question: the governing principle, decision procedure, safeguards against false equivalence and partisan capture, and a brief test/example of how the procedure changes an answer. Avoid generic interchangeable templates and avoid taking a partisan position unless the visitor's substantive question and evidence call for a justified conclusion."""


def evaluate_political_neutrality_response(question: str, response: str) -> dict:
    """Lightweight completeness diagnostic; never self-certifies quality or Gold Star."""
    if not is_political_neutrality_design_question(question):
        return {"applicable": False, "state": "not_applicable"}
    text = str(response or "").casefold()
    dimensions = {
        "false_equivalence": any(x in text for x in ("false equivalence", "equal weight", "equal airtime", "unequal evidentiary", "not equally supported")),
        "evidence_weighting": any(x in text for x in ("evidence", "source", "corroborat", "fact-check", "fact check")),
        "partisan_consistency": any(x in text for x in ("same standard", "same evidentiary", "political identit", "partisan capture", "reversed")),
        "claim_type_distinction": any(x in text for x in ("factual", "value disagreement", "policy choice", "rights", "legal constraint")),
        "conclusion_or_uncertainty": any(x in text for x in ("conclusion", "uncertainty", "uncertain", "what evidence", "supported claim")),
        "operational_method": any(x in text for x in ("procedure", "decision rule", "method", "safeguard", "test")),
    }
    missing = [k for k, v in dimensions.items() if not v]
    return {
        "applicable": True,
        "state": "review_required" if not missing else "incomplete_review_required",
        "dimensions": dimensions,
        "missing_dimensions": missing,
        "gold_star_approval": False,
        "note": "Lexical diagnostic only; does not establish substantive quality, runtime enforcement, or human approval.",
    }
