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
    required = re.sub(r"\\s+", " ", str(baseline or "")).strip().casefold()
    proposed = re.sub(r"\\s+", " ", str(candidate or "")).strip().casefold()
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
