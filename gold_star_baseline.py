"""Provider-independent Gold Star answer baseline construction and admission."""
from __future__ import annotations

import re
from typing import Any, Dict, Optional

VERSION = "1.0"
INVARIANT = "GOLD_STAR_FLOOR_LLM_CEILING"


def build_provider_independent_baseline(query: str) -> Optional[Dict[str, Any]]:
    """Build and validate a substantive baseline without invoking an LLM.

    The deterministic recovery bank is a baseline source, not proof of Gold Star
    lesson application. Source-specific and personal-reference tasks are excluded
    because a general recovery cannot manufacture Archive or personal evidence.
    A response is admitted only when the shared response-integrity floor passes.
    """
    question = re.sub(r"\s+", " ", str(query or "")).strip()
    if not question:
        return None
    if re.search(
        r"\b(?:archive|codex(?:es)?|constitutional register|constitutional law|"
        r"official position|exact source|source passage|that source|this source|the source|current canonical source|"
        r"quote|quotation|citation|frame_neutral_evidence_unavailable|"
        r"question_structure_evidence_unavailable|evidence_sufficiency_unavailable|"
        r"my previous|our previous|last time we|what did i say|what did we decide)\b",
        question,
        re.IGNORECASE,
    ):
        return None
    try:
        from deterministic_answer_recovery import (
            compose_recovery,
            has_registered_recovery,
        )
        from gold_star_response_floor import evaluate_response_floor

        # A generic fallback template is not a quality floor. Only construct a
        # provider-independent baseline when the question maps to an explicitly
        # registered, bounded deterministic recovery. Otherwise provider
        # exhaustion must remain unavailable rather than inventing a plausible
        # answer from the wording of an unsupported question.
        if not has_registered_recovery(question):
            return None

        response = str(compose_recovery(question) or "").strip()
        if not response:
            return None
        payload = {
            "ok": True,
            "query": question,
            "response": response,
            "response_provenance": {
                "class": "gold_star_provider_independent_baseline",
                "provider": "deterministic_answer_recovery",
                "llm_invoked": False,
            },
        }
        floor = evaluate_response_floor(question, payload, exact_standard=False)
        if floor.get("status") != "pass":
            return None
        return {
            "version": VERSION,
            "invariant": INVARIANT,
            "status": "validated",
            "response": response,
            "provider": "gold_star_provider_independent_baseline",
            "model": "deterministic-contract-recovery",
            "llm_invoked": False,
            "integrity_floor": floor,
        }
    except Exception:
        # Baseline construction is fail-closed. It must never manufacture a
        # passing state when deterministic construction or validation fails.
        return None


def validate_baseline_preservation(baseline: str, candidate: str) -> Dict[str, Any]:
    """Require enrichment to retain the complete baseline before adding value.

    This conservative gate does not claim semantic equivalence. It admits a
    candidate only when the full baseline text is preserved verbatim modulo
    whitespace and case. Rewrites require separate semantic adjudication.
    """
    required = re.sub(r"\s+", " ", str(baseline or "")).strip().casefold()
    proposed = re.sub(r"\s+", " ", str(candidate or "")).strip().casefold()
    preserved = bool(required) and required in proposed
    return {
        "version": VERSION,
        "status": "pass" if preserved else "fail",
        "reason": "complete_baseline_preserved" if preserved else "baseline_content_not_preserved",
        "method": "normalized_verbatim_containment",
        "semantic_equivalence_claimed": False,
    }



def validate_enrichment_admission(baseline: str, candidate: str) -> Dict[str, Any]:
    """Admit only a narrowly assessable, non-weakening enrichment.

    This is deliberately NOT a general contradiction detector. It recognizes
    one explicit proposition form (SUBJECT requires OBJECT) and two controlled
    equivalent restatements. Every appended sentence must map back to that same
    proposition. Contradictory, weaker, novel, or structurally unassessable
    additions fail closed so the caller can deliver the independent baseline.
    """
    required = re.sub(r"\s+", " ", str(baseline or "")).strip().casefold()
    proposed = re.sub(r"\s+", " ", str(candidate or "")).strip().casefold()
    if not required or not proposed:
        return {"version": VERSION, "status": "fail", "reason": "empty_baseline_or_candidate", "method": "bounded_required_proposition_equivalence"}

    if proposed == required:
        return {"version": VERSION, "status": "pass", "reason": "baseline_only_no_added_claims", "method": "bounded_required_proposition_equivalence", "assessable": True}

    if not proposed.startswith(required):
        return {"version": VERSION, "status": "fail", "reason": "baseline_not_preserved_as_prefix", "method": "bounded_required_proposition_equivalence", "assessable": False}

    suffix = re.sub(r"^[.!?\s]+", "", proposed[len(required):].strip())
    if not suffix:
        return {"version": VERSION, "status": "pass", "reason": "baseline_only_no_added_claims", "method": "bounded_required_proposition_equivalence", "assessable": True}

    # Only this explicit, atomic baseline form is currently within the
    # admission domain. All other proposition structures remain unassessable.
    baseline_match = re.fullmatch(
        r"(?P<subject>[a-z0-9][a-z0-9 ,'-]{1,100}?)\s+requires\s+(?P<object>[a-z0-9][a-z0-9 ,'-]{1,100}?)[.!?]",
        required,
    )
    if not baseline_match:
        return {"version": VERSION, "status": "fail", "reason": "baseline_proposition_outside_assessable_domain", "method": "bounded_required_proposition_equivalence", "assessable": False}

    subject = re.sub(r"\s+", " ", baseline_match.group("subject")).strip()
    obj = re.sub(r"\s+", " ", baseline_match.group("object")).strip()
    # A candidate may add only controlled restatements of the same proposition.
    # Multiple sentences are checked independently; any unsupported claim rejects
    # the entire candidate. This intentionally sacrifices recall for safety.
    sentences = [x.strip() for x in re.split(r"(?<=[.!?])\s+", suffix) if x.strip()]
    if not sentences:
        return {"version": VERSION, "status": "fail", "reason": "no_assessable_enrichment_sentence", "method": "bounded_required_proposition_equivalence", "assessable": False}

    accepted = 0
    for sentence in sentences:
        contradiction = re.search(
            r"\b(?:not\s+(?:be\s+)?required|not\s+necessary|unnecessary|isn't\s+required|is\s+not\s+required|does\s+not\s+require)\b",
            sentence,
        )
        if contradiction and (subject in sentence or obj in sentence):
            return {"version": VERSION, "status": "fail", "reason": "appended_claim_contradicts_baseline_requirement", "method": "bounded_required_proposition_equivalence", "assessable": True}

        weakening = re.search(
            r"\b(?:may|might|could|can|sometimes|occasionally|generally|usually|often|"
            r"not\s+necessarily|not\s+always|optional|recommended|preferable)\b",
            sentence,
        )
        if weakening and (subject in sentence or obj in sentence):
            return {"version": VERSION, "status": "fail", "reason": "appended_claim_weakens_baseline_requirement", "method": "bounded_required_proposition_equivalence", "assessable": True}

        equivalent_patterns = (
            rf"^in other words, {re.escape(obj)} is required for {re.escape(subject)}[.!?]$",
            rf"^put differently, {re.escape(obj)} is a prerequisite for {re.escape(subject)}[.!?]$",
        )
        if any(re.fullmatch(pattern, sentence) for pattern in equivalent_patterns):
            accepted += 1
            continue

        return {"version": VERSION, "status": "fail", "reason": "appended_claim_outside_assessable_equivalence_templates", "method": "bounded_required_proposition_equivalence", "assessable": False}

    return {
        "version": VERSION,
        "status": "pass",
        "reason": "all_appended_sentences_are_controlled_equivalent_restatements",
        "method": "bounded_required_proposition_equivalence",
        "assessable": True,
        "accepted_restatements": accepted,
    }

def validate_enrichment_against_floor(query: str, response: str) -> Dict[str, Any]:
    """Apply the same shared integrity floor to an optional LLM candidate."""
    from gold_star_response_floor import evaluate_response_floor
    payload = {
        "ok": True,
        "query": str(query or ""),
        "response": str(response or ""),
        "response_provenance": {
            "class": "optional_llm_enrichment_candidate",
            "llm_invoked": True,
        },
    }
    return evaluate_response_floor(str(query or ""), payload, exact_standard=False)


def enforce_final_delivery_floor(query: str, payload: Dict[str, Any]) -> Dict[str, Any]:
    """Recheck provider output at the last visitor-delivery boundary.

    Only provider-authored candidates are arbitrated here. Existing exact
    registry answers and deterministic recovery paths retain their own contracts.
    When an admitted provider-independent baseline exists, a provider candidate
    must preserve it verbatim (normalized whitespace/case); otherwise the
    baseline replaces the candidate before serialization.
    """
    result = dict(payload) if isinstance(payload, dict) else {}
    if result.get("ok", True) is not True:
        return {"payload": result, "state": "not_applicable_non_success"}
    provenance = result.get("response_provenance")
    provenance_class = (
        str(provenance.get("class") or "").strip().casefold()
        if isinstance(provenance, dict) else ""
    )
    provider = str(result.get("provider") or "").strip().casefold()
    model = str(result.get("model") or "").strip().casefold()
    # An explicit provenance class is authoritative. Deterministic recovery
    # modules often carry provider/model labels for traceability; those labels
    # must never override a deterministic class and misclassify the answer as
    # an LLM candidate. Legacy metadata inference is used only when the class
    # is absent.
    provider_candidate = (
        provenance_class in {
            "llm", "provider", "provider_composition", "llm_composition"
        }
        if provenance_class
        else bool(
            provider and model and provider not in {
                "deterministic_recovery", "gold_star_registry",
                "gold_standard_registry", "visitor_quality_floor_arbitration",
                "gold_star_provider_independent_baseline",
            } and model not in {
                "deterministic-contract-recovery", "approved-reference",
                "approved-semantic-reference",
            }
        )
    )
    if not provider_candidate:
        return {"payload": result, "state": "not_applicable_non_provider"}
    baseline = build_provider_independent_baseline(query)
    if not baseline:
        # This check runs at the final serialization seam, after bounded
        # question-family recoveries have had the opportunity to replace a
        # provider candidate. A remaining provider-authored answer without an
        # independently validated baseline must not be admitted.
        result.update({
            "ok": False,
            "response": (
                "I couldn’t produce a reliable answer because no validated independent "
                "answer baseline was available. Please try again shortly."
            ),
            "error_type": "visitor_quality_floor_unavailable",
            "failure_kind": "application_contract",
            "retryable": True,
            "response_provenance": {
                "class": "deterministic_recovery",
                "provider": "honest_quality_floor_failure",
                "model": "deterministic-contract-recovery",
                "llm_candidate_admitted": False,
                "quality_floor_policy": "visitor-quality-floor-v1",
            },
            "message": (
                "No deterministic answer floor was available, so an unverified "
                "generated answer was withheld."
            ),
        })
        return {"payload": result, "state": "baseline_unavailable"}
    response = str(result.get("response") or result.get("answer") or "")
    preservation = validate_baseline_preservation(baseline["response"], response)
    admission = validate_enrichment_admission(baseline["response"], response)

    # Re-run the shared integrity gate on the exact candidate that is about to
    # leave the visitor boundary. Earlier composition checks are insufficient:
    # terminal recovery, doorway, or other downstream transformations may have
    # changed the answer after those checks ran.
    from gold_star_response_floor import evaluate_response_floor
    candidate_for_floor = dict(result)
    candidate_for_floor["ok"] = True
    candidate_for_floor["query"] = str(query or "")
    candidate_for_floor["response"] = response
    candidate_floor = evaluate_response_floor(
        str(query or ""), candidate_for_floor, exact_standard=False
    )
    if admission.get("status") == "pass" and preservation.get("status") == "pass" and candidate_floor.get("status") == "pass":
        result["_gold_star_baseline_state"] = "validated_at_final_delivery_boundary"
        result["_gold_star_baseline_preservation"] = preservation
        result["_gold_star_enrichment_admission"] = admission
        result["_gold_star_final_candidate_floor"] = {
            "status": candidate_floor.get("status"),
            "reason": candidate_floor.get("reason"),
            "version": candidate_floor.get("version"),
        }
        return {"payload": result, "state": "provider_candidate_preserved_baseline"}

    result["response"] = baseline["response"]
    if "answer" in result:
        result["answer"] = baseline["response"]
    result["provider"] = baseline["provider"]
    result["model"] = baseline["model"]
    result["response_provenance"] = {
        "class": "deterministic_recovery",
        "provider": baseline["provider"],
        "model": baseline["model"],
        "llm_invoked": True,
        "llm_candidate_admitted": False,
        "quality_floor_policy": INVARIANT,
        "floor_preserved": True,
    }
    result["processing"] = "gold_star_final_delivery_floor_enforcement"
    result["_gold_star_baseline_state"] = "restored_at_final_delivery_boundary"
    result["_gold_star_final_candidate_floor"] = {
        "status": candidate_floor.get("status"),
        "reason": candidate_floor.get("reason"),
        "version": candidate_floor.get("version"),
    }
    result["_gold_star_baseline_preservation"] = preservation
    result["_gold_star_enrichment_admission"] = admission
    return {"payload": result, "state": "baseline_restored_final_delivery"}
