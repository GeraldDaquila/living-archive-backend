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
        r"official position|exact source|source passage|quote|quotation|citation|"
        r"my previous|our previous|last time we|what did i say|what did we decide)\b",
        question,
        re.IGNORECASE,
    ):
        return None
    try:
        from deterministic_answer_recovery import compose_recovery
        from gold_star_response_floor import evaluate_response_floor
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
        return {"payload": result, "state": "baseline_unavailable"}
    response = str(result.get("response") or result.get("answer") or "")
    preservation = validate_baseline_preservation(baseline["response"], response)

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
    if preservation.get("status") == "pass" and candidate_floor.get("status") == "pass":
        result["_gold_star_baseline_state"] = "validated_at_final_delivery_boundary"
        result["_gold_star_baseline_preservation"] = preservation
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
    result["_gold_star_baseline_state"] = "restored_at_final_delivery_boundary"\n    result["_gold_star_final_candidate_floor"] = {\n        "status": candidate_floor.get("status"),\n        "reason": candidate_floor.get("reason"),\n        "version": candidate_floor.get("version"),\n    }\n    result["_gold_star_baseline_preservation"] = preservation
    return {"payload": result, "state": "baseline_restored_final_delivery"}
