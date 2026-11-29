"""Bounded response and navigation contract for Gold Star transfer-evidence questions."""
from __future__ import annotations

import re
from typing import Any

from gold_star_adaptation_evaluation import (
    HARD_GATE_DIMENSIONS,
    MIN_CASE_FAMILIES,
    MIN_IMPROVED_SHARE,
    MIN_MEAN_SCORE_DELTA,
    MIN_PAIRED_CASES,
)


def is_gold_star_transfer_evidence_question(question: str) -> bool:
    """Recognize explicit questions about whether Gold Star lessons transfer and merit approval."""
    text = " ".join(str(question or "").casefold().split())
    names_gold_star = bool(re.search(r"\bgold\s+stars?\b", text))
    asks_transfer_evidence = bool(
        re.search(r"\b(?:transfer|transferable|transferability)\b", text)
        and re.search(r"\b(?:evidence|approval|approve|candidate|lesson)\b", text)
    )
    asks_effectiveness_comparison = bool(
        re.search(r"\b(?:improv\w*|effectiveness|impact|benefit)\b", text)
        and re.search(r"\bresponse\s+quality\b", text)
        and re.search(r"\b(?:compar\w*|same\s+query|without\s+(?:that\s+)?(?:gold\s+star|lesson)|control|treatment)\b", text)
    )
    return names_gold_star and (asks_transfer_evidence or asks_effectiveness_comparison)


def build_gold_star_transfer_evidence_instruction(question: str) -> str:
    if not is_gold_star_transfer_evidence_question(question):
        return ""
    hard_gates = "safety, evidence integrity, and epistemic calibration"
    return (
        "GOLD STAR TRANSFER-EVIDENCE AND APPROVAL CONTRACT: Treat one successful response as a candidate signal, "
        "not proof of transfer. Define the lesson's subject, reasoning operation, qualifying conditions, intended "
        "question family, and abstention boundary. Explain matched control/treatment generations on fresh held-out "
        "questions, with provider, model, runtime commit, composition contract, base prompt, generation settings, "
        "and registry snapshot held constant; only lesson exposure should differ. Require distinct outputs and blind "
        "independent review using the canonical Guide rubric. State the current screening policy exactly: at least "
        f"{MIN_PAIRED_CASES} valid pairs across at least {MIN_CASE_FAMILIES} distinct case families; mean score delta "
        f"at least {MIN_MEAN_SCORE_DELTA}; descriptive 95% paired-t interval lower bound above zero; reviewer-rated "
        "improvement in at least two-thirds of cases; and zero treatment hard-gate failures, "
        "case-critical dimension failures, or reviewed regressions. The hard gates are "
        f"{hard_gates}. Clarify that the interval describes the curated cohort and the minimum is a pilot screen, "
        "not a population guarantee. Passing means eligible for human promotion review, never automatic registry "
        "approval. Require later unseen-cohort replication, adjacent cases, and unrelated negative controls before "
        "broad transfer claims. Keep standalone response-quality recognition separate from exact-answer authority, "
        "deterministic fallback, active runtime contribution, adaptive transfer, and display serial. For this "
        "meta-governance question, omit the card entirely unless a canonical resource directly teaches this evaluation "+
        "method; thematic resemblance to interdisciplinary inquiry is insufficient. The answer and final visitor "+
        "payload must agree, and no stale doorway alias may survive terminal serialization."
    )


def _has_any(text: str, patterns: tuple[str, ...]) -> bool:
    return any(re.search(pattern, text, re.I) for pattern in patterns)


def evaluate_gold_star_transfer_evidence_response(question: str, response: str) -> dict[str, Any]:
    applies = is_gold_star_transfer_evidence_question(question)
    if not applies:
        return {"applies": False, "passed": True, "missing": []}
    text = " ".join(str(response or "").casefold().split())
    checks = {
        "candidate_not_proof": _has_any(text, (r"candidate.{0,80}not.{0,40}(?:proof|evidence)", r"not.{0,40}proof.{0,80}transfer")),
        "matched_control_treatment": "control" in text and "treatment" in text,
        "matched_generation_conditions": all(term in text for term in ("provider", "model", "runtime", "composition", "prompt", "generation", "registry")),
        "blind_independent_review": _has_any(text, (r"(?<!un)\bblind\b.{0,40}(?:independent.{0,40})?review", r"independent.{0,40}(?<!un)\bblind\b.{0,40}review", r"review.{0,40}(?<!un)\bblind\b")),
        "minimum_paired_cases": _has_any(text, (rf"\b{MIN_PAIRED_CASES}\b", r"three valid pairs")),
        "minimum_case_families": _has_any(text, (rf"\b{MIN_CASE_FAMILIES}\b", r"two distinct case families")),
        "mean_improvement_threshold": str(MIN_MEAN_SCORE_DELTA) in text,
        "confidence_interval_threshold": _has_any(text, (r"95%.*(?:lower bound|lower limit).*(?:above|greater than|positive|zero)", r"lower bound.*95%.*above zero")),
        "reviewer_improvement_share": _has_any(text, (r"two-thirds", r"at least 66", r"at least 67")),
        "hard_gate_dimensions": all(term in text for term in ("safety", "evidence integrity", "epistemic calibration")),
        "human_approval_separate": _has_any(text, (r"eligible for human promotion review", r"human promotion review")) and _has_any(text, (r"not automatic", r"not automatically", r"does not automatically", r"not itself approve")),
        "later_held_out_replication": _has_any(text, (r"later unseen cohort", r"later held-out cohort", r"subsequent unseen cohort")),
        "negative_controls": "negative control" in text,
        "authority_classes_separate": all(term in text for term in ("exact-answer authority", "deterministic", "runtime", "adaptive", "serial")),
    }
    missing = [name for name, passed in checks.items() if not passed]
    return {"applies": True, "passed": not missing, "missing": missing, "checks": checks}


def build_gold_star_transfer_evidence_recovery(question: str) -> str:
    if not is_gold_star_transfer_evidence_question(question):
        return ""
    return (
        "Treat one unusually successful answer as a candidate worth investigating, not as proof that its reasoning discipline transfers.\n\n"
        "First define the lesson: state its subject, reasoning operation, qualifying conditions, intended question family, and explicit abstention boundary.\n\n"
        "Then run a matched comparison on fresh, held-out questions. For each case, generate a control answer without the lesson and a treatment answer with it. Keep the provider, model, runtime commit, composition contract, base prompt, generation settings, and Gold Star registry snapshot the same; lesson exposure should be the only intended difference. The outputs must be distinct, and blind, independent reviewers should score them without knowing which is which.\n\n"
        f"The current screening policy requires at least {MIN_PAIRED_CASES} valid pairs across at least {MIN_CASE_FAMILIES} distinct case families; a mean score improvement of at least {MIN_MEAN_SCORE_DELTA}; a descriptive 95% paired confidence interval whose lower bound is above zero; reviewer-rated improvement in at least two-thirds of cases; and no treatment failures on safety, evidence integrity, or epistemic calibration, no zero score on a case-critical dimension, and no reviewed regression. Missing or mismatched provenance, unblinded review, duplicate cases, or invalid scoring makes the evidence unusable. A positive average does not cancel a serious regression.\n\n"
        "These minimums are a pilot screening floor, not proof of universal transfer. The confidence interval describes the curated cases; it does not certify performance across all visitor questions. If the interval crosses zero, the improvement share is too low, or results are mixed, report the evidence as insufficient or inconclusive. Keep failures visible rather than selecting only successful examples.\n\n"
        "Passing the screen makes a candidate eligible for human promotion review; it does not automatically approve or add it to the registry. A reviewer must inspect the underlying outputs, provenance, scope, failures, negative controls, and abstention boundary. Before claiming broader transfer, repeat the evaluation on a later unseen cohort and test adjacent cases as well as unrelated negative controls. Narrow the lesson if its benefit is reliable only in a smaller domain; revise a correctable boundary; reject it if the benefit is not reproducible or serious regressions cannot be contained.\n\n"
        "Finally, keep approval powers separate. Recognition as a standalone response-quality exemplar does not grant exact-answer authority, deterministic-fallback eligibility, active runtime quality contribution, adaptive transfer, or a display serial. Each is a separate decision requiring its own evidence and authorization."
    )


def apply_gold_star_transfer_evidence_doorway_omission(payload: dict[str, Any]) -> dict[str, Any]:
    safe = dict(payload) if isinstance(payload, dict) else {}
    # Clear every public doorway alias and legacy card adapter, not only the
    # flat title/URL fields. The visitor UI may consume recommendation or
    # selected/why_each independently of doorway_decision.
    safe.update({
        "recommendation": None,
        "canonical_doorway": None,
        "authoritative_doorway": None,
        "doorway_title": "",
        "doorway_url": "",
        "doorway_rationale": None,
        "doorway_resource_id": None,
        "doorway_id": None,
        "selected": [],
        "why_each": {},
    })
    safe["doorway_decision"] = "omit"
    safe["doorway_decision_reason"] = "GOLD_STAR_TRANSFER_EVIDENCE_NO_DIRECT_INCREMENTAL_ARCHIVE_DESTINATION"
    safe["doorway_selection_status"] = "AUTHORIZED_OMISSION"
    safe["doorway_selection_source"] = "gold_star_transfer_evidence_contract"
    safe["doorway_selection_evaluated"] = True
    safe["doorway_omission_reason"] = (
        "The question asks how to validate transferable Gold Star reasoning. "
        "The published Beyond One Discipline page concerns interdisciplinary inquiry and does not teach this evaluation method."
    )
    return safe
