"""Governed cross-family deterministic recovery dispatcher at the visitor response boundary.

Only explicit, bounded conceptual contracts are eligible. This is general synthesis,
never canonical Living Archive attribution or Gold Star replay.
"""
from __future__ import annotations
import re
from typing import Any\nfrom autonomy_dependence_interdependence_contract import (\n    requires_autonomy_dependence_interdependence_recovery,\n    autonomy_dependence_interdependence_recovery_response,\n)

VERSION = "1.0"


def classify_recovery_query(query: str) -> str | None:
    q = re.sub(r"\s+", " ", str(query or "")).casefold()
    healing = bool(re.search(r"\b(?:personal healing|individual healing|healing process)\\b", q))
    institutional = bool(re.search(r"\b(?:institutional|institutions|institution)\\b", q))
    cultural = bool(re.search(r"\b(?:cultural|culture|cultures)\\b", q))
    change = bool(re.search(r"\bchange|changing|transformation|transforming\\b", q))
    relation = bool(re.search(r"\b(?:relate|relationship|connect|connection|influence|affect|shape)\\b", q))
    if healing and institutional and cultural and change and relation:
        return "personal_healing_institutional_cultural_change"
    if requires_autonomy_dependence_interdependence_recovery(query):
        return "autonomy_dependence_interdependence"
    return None


def recovery_answer(contract: str) -> str:
    if contract == "personal_healing_institutional_cultural_change":
        return (
            "Personal healing and institutional or cultural change are related, but neither "
            "automatically produces the other. Healing can help people recognize fear, shame, "
            "defensive habits, and inherited assumptions; that can widen their capacity to listen, "
            "take responsibility, repair harm, and participate without reproducing the same patterns. "
            "When people bring those capacities into shared life, they may support changes in norms, "
            "relationships, leadership, and institutional practice. Yet institutions also shape the "
            "conditions in which people heal: safety, access to care, fair procedures, belonging, "
            "and whether dissent or vulnerability is punished. Cultural change therefore requires "
            "more than individual insight—it also requires collective learning, changed incentives, "
            "accountable structures, and practices that make healthier conduct possible and durable. "
            "The relationship is reciprocal: personal healing can contribute to institutional change, "
            "while institutional and cultural reform can reduce harms and create conditions for further "
            "healing. This is a general interdisciplinary synthesis, not a claim that the Living Archive "
            "contains a canonical answer to this question."
        )
    if contract == "autonomy_dependence_interdependence":
        return autonomy_dependence_interdependence_recovery_response()
    return ""


def dispatch_recovery(query: str, payload: Any, floor_result: dict[str, Any], http_status: int,
                     *, exact_standard: bool = False) -> dict[str, Any] | None:
    if exact_standard or not isinstance(payload, dict):
        return None
    contract = classify_recovery_query(query)
    if not contract:
        return None
    text = " ".join(str(payload.get(k) or "").casefold() for k in ("response", "answer"))
    generic = (
        "could not provide an answer that met its response standards" in text
        or "did not provide an answer that met its response standards" in text
        or "please try rephrasing your question" in text
    )
    failed = floor_result.get("status") in {"fail", "not_applicable"} or http_status >= 400
    if not (generic or failed):
        return None
    answer = recovery_answer(contract)
    if not answer:
        return None
    candidate = dict(payload)
    candidate.update({"ok": True, "query": str(query or ""), "response": answer,
                      "error_type": None, "failure_kind": None, "retryable": False,
                      "processing": "governed_cross_family_deterministic_recovery"})
    if "answer" in candidate:
        candidate["answer"] = answer
    for key in ("answer_basis", "evidence", "evidence_validation"):
        candidate.pop(key, None)
    candidate["response_provenance"] = {
        "class": "deterministic_recovery",
        "provider": "governed_cross_family_recovery_dispatcher",
        "model": f"bounded-{contract}-v{VERSION}",
        "llm_invoked": bool(payload.get("response") or payload.get("answer")),
        "llm_candidate_admitted": False,
        "quality_floor_policy": "shared-v2-final-boundary-general-synthesis",
    }
    return candidate
