"""Question-scoped response and navigation contracts for Gold Star evidence questions."""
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


def classify_gold_star_transfer_evidence_intent(question: str) -> str | None:
    """Separate candidate-governance questions from causal-effectiveness questions."""
    text = " ".join(str(question or "").casefold().split())
    names_gold_star = bool(re.search(r"\bgold\s+stars?\b", text))
    if not names_gold_star:
        return None

    asks_effectiveness = (
        bool(re.search(r"\b(?:improv\w*|better|effectiveness|impact|benefit)\b", text))
        and bool(re.search(r"\b(?:response\s+quality|answers?)\b", text))
        and bool(re.search(
            r"\b(?:compar\w*|same\s+(?:query|prompt|prompts)|without|withheld|control|treatment)\b",
            text,
        ))
    )
    if asks_effectiveness:
        return "causal_effectiveness"

    asks_candidate_governance = (
        bool(re.search(r"\b(?:transfer|transferable|transferability)\b", text))
        and bool(re.search(r"\b(?:evidence|approval|approve|candidate|lesson)\b", text))
    )
    if asks_candidate_governance:
        return "candidate_approval"
    return None


def is_gold_star_transfer_evidence_question(question: str) -> bool:
    """Compatibility predicate for the two supported, distinct question intents."""
    return classify_gold_star_transfer_evidence_intent(question) is not None


def build_gold_star_transfer_evidence_instruction(question: str) -> str:
    intent = classify_gold_star_transfer_evidence_intent(question)
    if intent == "candidate_approval":
        hard_gates = "safety, evidence integrity, and epistemic calibration"
        return (
            "GOLD STAR CANDIDATE TRANSFER AND APPROVAL CONTRACT: Answer how a candidate lesson earns "
            "transferability and approval eligibility. Define the lesson's subject, reasoning operation, "
            "qualifying conditions, intended question family, and abstention boundary. Explain matched "
            "control/treatment generations on fresh held-out questions, with provider, model, runtime commit, "
            "composition contract, base prompt, generation settings, and registry snapshot held constant; "
            "only lesson exposure should differ. Require distinct outputs and blind independent review using "
            "the canonical Guide rubric. State the screening policy exactly: at least "
            f"{MIN_PAIRED_CASES} valid pairs across at least {MIN_CASE_FAMILIES} distinct case families; "
            f"mean score delta at least {MIN_MEAN_SCORE_DELTA}; descriptive 95% paired-t interval lower "
            "bound above zero; reviewer-rated improvement in at least two-thirds of cases; and zero "
            "treatment hard-gate failures, case-critical dimension failures, or reviewed regressions. "
            f"The hard gates are {hard_gates}. Passing makes a candidate eligible for human promotion "
            "review, never automatic registry approval. Require later unseen-cohort replication, adjacent "
            "cases, and unrelated negative controls before broader transfer claims. Keep response-quality recognition separate from exact-answer authority, deterministic fallback, active runtime contribution, adaptive transfer, and display serial. omit the card entirely unless a canonical resource directly teaches this method; the answer and final visitor payload must agree, and no stale doorway alias may survive terminal serialization. This is a candidate-governance question: explain the eligibility "
            "and approval sequence, not a causal estimate of one applied lesson's effect. Omit a doorway "
            "unless a canonical resource directly teaches this evaluation method."
        )
    if intent == "causal_effectiveness":
        return (
            "GOLD STAR CAUSAL EFFECTIVENESS CONTRACT: Answer how to determine whether applying the lesson "
            "improves the answer to the same query. Define the paired estimand as the treatment score minus "
            "the control score for each identical query/case. Generate two distinct outputs for every case: "
            "a control with the Gold Star lesson withheld and a treatment with only that lesson exposed. "
            "Hold the exact query, provider, model, runtime commit, composition contract, base prompt, "
            "generation settings, retrieval context, and registry snapshot constant; document any unavoidable "
            "deviation. Randomize or counterbalance run order, use fresh held-out cases, and prevent cache "
            "reuse or cross-arm contamination. Have blind independent reviewers score both outputs with a "
            "predeclared rubric; compare paired score differences, report the mean paired effect and its uncertainty "
            "(including a paired confidence interval), and inspect each case for regressions. Apply safety, "
            "evidence-integrity, epistemic-calibration, and case-critical hard gates that a positive mean "
            "cannot offset. Replicate on another unseen cohort and use unrelated negative controls before "
            "claiming general effectiveness. Distinguish observed association from a causal claim if lesson "
            "exposure was not isolated or assignment was not controlled. This question asks for the design "
            "and interpretation of a causal comparison, not candidate registry-approval criteria. Do not "
            "claim that a proposed test has already shown improvement. Omit a doorway unless a canonical "
            "resource directly teaches this causal evaluation method."
        )
    return ""


def _has_any(text: str, patterns: tuple[str, ...]) -> bool:
    return any(re.search(pattern, text, re.I) for pattern in patterns)


def _evaluate_candidate_approval_response(response: str) -> dict[str, Any]:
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
    return {"applies": True, "passed": not missing, "missing": missing, "checks": checks, "intent": "candidate_approval"}


def _evaluate_causal_effectiveness_response(response: str) -> dict[str, Any]:
    text = " ".join(str(response or "").casefold().split())
    checks = {
        "same_query_paired_case": _has_any(text, (r"same query", r"identical query", r"exact query")),
        "control_without_lesson": _has_any(text, (r"control.{0,100}(?:without|withheld|no) (?:the )?(?:gold star|lesson)", r"(?:without|withheld) (?:the )?(?:gold star|lesson).{0,100}control")),
        "treatment_with_lesson": _has_any(text, (r"treatment.{0,100}(?:with|exposed to) (?:the )?(?:gold star|lesson)", r"(?:with|exposed to) (?:the )?(?:gold star|lesson).{0,100}treatment")),
        "lesson_exposure_isolated": _has_any(text, (r"only (?:that )?lesson", r"only difference.{0,60}lesson", r"lesson exposure.{0,60}only")),
        "matched_generation_conditions": all(term in text for term in ("provider", "model", "runtime", "prompt", "generation")),
        "run_order_and_cache_control": _has_any(text, (r"randomi[sz].{0,40}order", r"counterbalanc.{0,40}order")) and _has_any(text, (r"cache", r"cross-arm contamination")),
        "blind_independent_scoring": _has_any(text, (r"blind.{0,50}independent reviewers", r"independent reviewers.{0,50}blind")),
        "paired_effect_estimate": _has_any(text, (r"paired (?:score )?difference", r"treatment score.{0,80}control score", r"score difference.{0,80}each case")),
        "aggregate_and_uncertainty": _has_any(text, (r"mean effect", r"average effect", r"mean paired effect", r"mean (?:paired )?(?:score )?difference")) and _has_any(text, (r"confidence interval", r"uncertainty")),
        "regression_and_hard_gates": all(term in text for term in ("regression", "safety", "evidence", "epistemic")) and _has_any(text, (r"cannot offset", r"cannot cancel", r"not offset")),
        "replication_and_negative_controls": _has_any(text, (r"unseen cohort", r"held-out cohort")) and "negative control" in text,
        "causal_claim_calibrated": _has_any(text, (r"causal claim", r"causal attribution", r"causal conclusion")) and _has_any(text, (r"not isolated", r"not controlled", r"association")),
    }
    missing = [name for name, passed in checks.items() if not passed]
    return {"applies": True, "passed": not missing, "missing": missing, "checks": checks, "intent": "causal_effectiveness"}


def evaluate_gold_star_transfer_evidence_response(question: str, response: str) -> dict[str, Any]:
    intent = classify_gold_star_transfer_evidence_intent(question)
    if intent is None:
        return {"applies": False, "passed": True, "missing": [], "intent": None}
    report = (
        _evaluate_candidate_approval_response(response)
        if intent == "candidate_approval"
        else _evaluate_causal_effectiveness_response(response)
    )
    return report


def _build_candidate_approval_recovery() -> str:
    return (
        "Treat one unusually successful answer as a candidate worth investigating, not as proof that its reasoning discipline transfers.\n\n"
        "First define the lesson: state its subject, reasoning operation, qualifying conditions, intended question family, and explicit abstention boundary.\n\n"
        "Then run a matched comparison on fresh, held-out questions. For each case, generate a control answer without the lesson and a treatment answer with it. Keep the provider, model, runtime commit, composition contract, base prompt, generation settings, and Gold Star registry snapshot the same; lesson exposure should be the only intended difference. The outputs must be distinct, and blind, independent reviewers should score them without knowing which is which.\n\n"
        f"The current screening policy requires at least {MIN_PAIRED_CASES} valid pairs across at least {MIN_CASE_FAMILIES} distinct case families; a mean score improvement of at least {MIN_MEAN_SCORE_DELTA}; a descriptive 95% paired confidence interval whose lower bound is above zero; reviewer-rated improvement in at least two-thirds of cases; and no treatment failures on safety, evidence integrity, or epistemic calibration, no zero score on a case-critical dimension, and no reviewed regression. Missing or mismatched provenance, unblinded review, duplicate cases, or invalid scoring makes the evidence unusable. A positive average does not cancel a serious regression.\n\n"
        "These minimums are a pilot screening floor, not proof of universal transfer. The confidence interval describes the curated cases; it does not certify performance across all visitor questions. If the interval crosses zero, the improvement share is too low, or results are mixed, report the evidence as insufficient or inconclusive. Keep failures visible rather than selecting only successful examples.\n\n"
        "Passing the screen makes a candidate eligible for human promotion review; it does not automatically approve or add it to the registry. A reviewer must inspect the underlying outputs, provenance, scope, failures, negative controls, and abstention boundary. Before claiming broader transfer, repeat the evaluation on a later unseen cohort and test adjacent cases as well as unrelated negative controls. Narrow the lesson if its benefit is reliable only in a smaller domain; revise a correctable boundary; reject it if the benefit is not reproducible or serious regressions cannot be contained.\n\n"
        "Finally, keep approval powers separate. Recognition as a standalone response-quality exemplar does not grant exact-answer authority, deterministic-fallback eligibility, active runtime quality contribution, adaptive transfer, or a display serial. Each is a separate decision requiring its own evidence and authorization."
    )


def _build_causal_effectiveness_recovery() -> str:
    return (
        "To test whether the applied Gold Star improves response quality, compare two answers to each identical query: a control answer generated without the lesson and a treatment answer generated with the lesson exposed. The paired effect for a case is the treatment score minus the control score; this within-query difference is the quantity the evaluation is trying to estimate.\n\n"
        "Use a fresh set of representative, held-out queries. For every query, create two distinct runs for the same query. Keep the exact wording and context, provider, model, runtime commit, composition contract, base prompt, generation settings, retrieval inputs, and registry snapshot fixed. Lesson exposure is the only planned difference: the specific Gold Star lesson is available to the treatment run and withheld from the control run. Record unavoidable deviations. Randomize or counterbalance run order, bypass response caches, and isolate the two runs so one cannot contaminate the other.\n\n"
        "Have independent reviewers score both answers blind to which is control and which is treatment, using the same predeclared rubric and case-critical dimensions. Preserve the outputs, prompts, configuration fingerprints, lesson version, and review records so the comparison can be audited. For each query, calculate the paired score difference; then report the mean paired effect (the mean of the paired score differences), the distribution of differences, a paired confidence interval, the share of cases improved, unchanged, and worsened, and every hard-gate or case-critical failure. Do not hide regressions inside a positive average: a positive mean cannot offset hard-gate or case-critical failures.\n\n"
        "A credible result requires enough distinct cases and question families to make the comparison meaningful, not just repeated runs of one prompt. Predeclare the scoring rubric, minimum effect worth detecting, sample size, exclusions, and analysis before inspecting results. Check safety, evidence integrity, and epistemic calibration separately; a treatment failure on a hard gate or a critical dimension cannot be offset by gains elsewhere. Repeat the comparison on a later unseen cohort and include unrelated negative controls to check whether the apparent gain is specific to the lesson rather than a general run or scoring effect.\n\n"
        "The result supports a causal claim only if lesson exposure is isolated and the two arms are otherwise comparable. If assignment, run order, cache state, context, or provider conditions differ in ways that could explain the result, report an association or an inconclusive comparison instead. Even a positive controlled result establishes improvement only for the tested cases and conditions; it does not by itself prove universal transfer, approve the candidate for the registry, or grant exact-answer, deterministic-fallback, runtime, adaptive-transfer, or display-serial authority."
    )


def build_gold_star_transfer_evidence_recovery(question: str) -> str:
    intent = classify_gold_star_transfer_evidence_intent(question)
    if intent == "candidate_approval":
        return _build_candidate_approval_recovery()
    if intent == "causal_effectiveness":
        return _build_causal_effectiveness_recovery()
    return ""


def apply_gold_star_transfer_evidence_doorway_omission(payload: dict[str, Any]) -> dict[str, Any]:
    safe = dict(payload) if isinstance(payload, dict) else {}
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
        "This Guide-design question asks for a method of evaluating Gold Star transfer or causal effectiveness. "
        "No directly evidenced canonical destination is established by the question itself."
    )

    # The deterministic evaluation method is not sourced from the broad or
    # merely thematic retrieval results that may have accompanied the request.
    # Remove those references and synchronize every nested visitor-facing
    # evidence/doorway declaration with the final top-level decision.
    evidence_validation = {
        "version": "1.0",
        "status": "not_applicable",
        "reason": "answer_not_attributed_to_archive",
        "claim_support": {
            "status": "not_applicable",
            "semantic_certification": False,
        },
        "temporal_validity": {"status": "not_applicable"},
        "semantic_certification": False,
    }
    safe["evidence"] = []
    safe["sources"] = []
    safe["source_documents"] = []
    safe["evidence_validation"] = evidence_validation
    safe["answer_basis"] = {
        "kind": "general_knowledge",
        "label": "General knowledge",
        "explanation": (
            "This response presents a bounded method for evaluating Gold Star transfer or effectiveness. "
            "No directly relevant canonical Archive source was verified for this question."
        ),
    }

    quality_floor = safe.get("gold_star_v2_quality_floor")
    if isinstance(quality_floor, dict):
        quality_floor = dict(quality_floor)
        quality_floor["evidence_validation"] = evidence_validation
        answer_envelope = quality_floor.get("answer_envelope")
        if isinstance(answer_envelope, dict):
            answer_envelope = dict(answer_envelope)
            answer_envelope["evidence"] = {
                "provenance_class": str(
                    (safe.get("response_provenance") or {}).get("class")
                    if isinstance(safe.get("response_provenance"), dict)
                    else "deterministic_recovery"
                ),
                "references_present": False,
                "validation_status": "not_applicable",
                "claim_support_status": "not_applicable",
                "semantic_certification": False,
            }
            answer_envelope["doorway"] = {
                "state": "intentionally_omitted_with_reason",
                "separate_from_answer": True,
                "prohibited_by_question_contract": True,
            }
            quality_floor["answer_envelope"] = answer_envelope
        safe["gold_star_v2_quality_floor"] = quality_floor
    return safe
