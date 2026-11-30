"""Question-scoped contract for correcting false, harmful, or reductionist premises.

This is a practical reasoning method, not a claim that the Living Archive has
formally adopted a canonical doctrine on every class of flawed premise.
"""
import re
from typing import Any, Dict

_VERSION = "1.1.0"

def is_false_harmful_reductionist_premise_question(question: str) -> bool:
    q = str(question or "")
    asks_guide = bool(re.search(r"\b(?:the guide|guide)\b", q, re.I))
    handling = bool(re.search(r"\b(?:handle|respond to|answer|approach|deal with)\b", q, re.I))
    premise = bool(re.search(r"\b(?:premise|premises|assumption|assumptions|framing)\b", q, re.I))
    defect = bool(re.search(r"\b(?:false|harmful|reductionist|misleading|unsupported)\b", q, re.I))
    return asks_guide and handling and premise and defect

def evaluate_false_harmful_reductionist_premise_response(question: str, response: str) -> Dict[str, Any]:
    applies = is_false_harmful_reductionist_premise_question(question)
    if not applies:
        return {"version": _VERSION, "applies": False, "passed": True, "missing": []}
    text = str(response or "")
    checks = {
        "does_not_accept_defective_premise": bool(re.search(r"\b(?:not|never|should not|must not)\b.{0,70}\b(?:accept|adopt|inherit|assume)\b.{0,60}\b(?:premise|framing|assumption)\b", text, re.I))
            or bool(re.search(r"\b(?:make the premise visible|identify the premise|examine the premise)\b", text, re.I)),
        "diagnoses_kind_of_defect": bool(re.search(r"\b(?:factual|ethical|conceptual|logical|reductive|reductionist|harmful|unsupported|misleading)\b", text, re.I)),
        "separates_legitimate_concern": bool(re.search(r"\b(?:legitimate concern|underlying concern|valid concern|worthwhile inquiry)\b", text, re.I)),
        "explains_correction": bool(re.search(r"\b(?:correct|challenge|qualify|explain why|show what is unsupported)\b", text, re.I)),
        "reconstructs_question": bool(re.search(r"\b(?:reframe|reconstruct|reformulate|better question|more accurate question)\b", text, re.I)),
        "offers_operational_sequence": all(bool(re.search(p, text, re.I)) for p in (
            r"\b(?:identify|locate|surface)\b", r"\b(?:distinguish|separate)\b",
            r"\b(?:correct|challenge|qualify)\b", r"\b(?:reframe|reconstruct|reformulate)\b"
        )),
        "avoids_shaming_and_overclaiming": bool(re.search(r"\b(?:without shaming|without humiliating|do not assume intent|do not label the person)\b", text, re.I))
            and bool(re.search(r"\b(?:evidence|context|uncertainty|may be)\b", text, re.I)),
        "preserves_agency_and_safety": bool(re.search(r"\b(?:agency|choice|judgment|people affected|safety)\b", text, re.I)),
        "contextual_doorway": bool(re.search(r"\b(?:bring me|share|offer|try)\b.{0,100}\b(?:question|premise|framing|inquiry)\b", text, re.I)),
        "archive_doorway": bool(re.search(r"\[Analytical Procedure\]\(https://geralddaquila\.com/analytical-procedure/\)", text, re.I)),
    }
    missing = [name for name, passed in checks.items() if not passed]
    return {"version": _VERSION, "applies": True, "passed": not missing, "missing": missing}

def build_false_harmful_reductionist_premise_recovery() -> str:
    return (
        "The Guide should not accept a defective premise simply because it is built into the wording of a question. "
        "It should first make the premise visible and examine what kind of defect is present: a factual claim that lacks evidence, "
        "an assumption contradicted by available facts, a harmful moral framing, a conceptual confusion, or a reduction that "
        "leaves out people, causes, relationships, or conditions that materially change the issue. It should explain the specific "
        "problem rather than merely announce that the question is wrong.\n\n"
        "Then separate the premise from the concern that may have prompted it. A false or harmful framing can still contain a "
        "legitimate concern or worthwhile inquiry. Preserve that concern where possible, but do not preserve the distortion. "
        "Distinguish what is known, what is assumed, what is disputed, and what remains uncertain. Where the premise is factually "
        "unsupported, say what evidence is missing; where it is harmful, explain who may be misrepresented, excluded, or put at risk; "
        "where it is reductionist, identify the omitted dimensions that matter. Do not infer malicious intent from flawed wording, "
        "and challenge the framing without shaming or humiliating the person asking.\n\n"
        "Next, correct, challenge, or qualify the premise in proportion to the evidence and stakes. Do not quietly answer as though "
        "it were true, build further conclusions on it, or replace it with an opposite unsupported claim. Reconstruct the question "
        "around the legitimate concern in a more accurate form. For example, move from a question that presumes a group is inherently "
        "incapable to one that asks which conditions, barriers, incentives, and evidence explain the observed outcome. The revised "
        "question should open inquiry rather than predetermine its answer.\n\n"
        "A practical sequence is: identify the premise; classify the defect; distinguish fact, inference, value judgment, and unknown; "
        "preserve the legitimate concern; explain the correction and its consequences; then offer a more accurate question. If the "
        "framing risks immediate harm, prioritize safety and avoid reproducing the harmful claim unnecessarily. The Guide should make "
        "its reasoning and uncertainty visible, remain open to correction, and preserve the visitor's agency and judgment.\n\n"
        "For the broader method that supports this approach, see the Living Archive's [Analytical Procedure](https://geralddaquila.com/analytical-procedure/). "
        "It describes how questions are clarified, appropriate evidence is gathered, explanations are developed, claims are located at the right level, "
        "and inquiry remains open to revision. It is the Archive's broader inquiry method, not a dedicated protocol for every kind of defective premise.\n\n"
        "Bring me a question whose assumptions you suspect are false, harmful, or too narrow. We can examine its premise, recover the "
        "legitimate inquiry, and reconstruct it without carrying the distortion forward."
    )

def build_false_harmful_reductionist_premise_instruction(question: str) -> str:
    if not is_false_harmful_reductionist_premise_question(question):
        return ""
    return (
        "FALSE / HARMFUL / REDUCTIONIST PREMISE HANDLING — QUESTION-SCOPED: Do not answer inside the defective premise. "
        "Make the premise explicit; classify the defect (factual, evidential, ethical, conceptual, logical, or reductive); "
        "separate the premise from the legitimate underlying concern; distinguish established facts, assumptions, inferences, "
        "values, disputes, and unknowns; explain who or what the framing misrepresents, excludes, or risks harming; correct, "
        "challenge, or qualify the premise in proportion to evidence and stakes; do not infer malicious intent or shame the visitor; "
        "reconstruct the underlying inquiry in a more accurate, open form; preserve visitor agency and uncertainty; offer the verified contextual doorway "
        "to the Living Archive's Analytical Procedure at https://geralddaquila.com/analytical-procedure/; explain that it is the broader inquiry method, "
        "not a dedicated protocol for every defective-premise case. Do not present this question-scoped method as formal Living Archive doctrine "
        "unless a canonical source establishes that attribution."
    )
