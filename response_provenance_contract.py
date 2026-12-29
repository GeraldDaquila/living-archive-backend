"""Truthful provenance helpers for deterministic visitor-boundary recovery."""

from __future__ import annotations


def build_deterministic_recovery_provenance(
    payload,
    *,
    provider: str,
    model: str | None,
    provenance_class: str = "deterministic_recovery",
    quality_adjusted_llm_eligible: bool = False,
) -> dict:
    """Describe the final deterministic answer without inventing upstream history.

    The final answer may be deterministic even when an upstream provider was
    invoked. Preserve an explicit invocation fact and retain the prior route
    identity for audit. Missing invocation telemetry is represented as unknown,
    never as a false no-invocation claim.
    """
    source = payload if isinstance(payload, dict) else {}
    upstream = source.get("response_provenance")
    upstream = upstream if isinstance(upstream, dict) else {}

    invoked = source.get("llm_invoked")
    if not isinstance(invoked, bool):
        invoked = upstream.get("llm_invoked")
    if not isinstance(invoked, bool):
        invoked = None

    result = {
        "class": provenance_class,
        "provider": provider,
        "model": model,
        "quality_adjusted_llm_eligible": bool(quality_adjusted_llm_eligible),
        "llm_candidate_admitted": False,
    }
    if invoked is None:
        status = upstream.get("llm_invocation_status")
        result["llm_invocation_status"] = (
            status if isinstance(status, str) and status.strip()
            else "not_recorded_upstream"
        )
    else:
        result["llm_invoked"] = invoked

    # Carry an already-preserved origin forward through multiple deterministic
    # finalizers; otherwise record the immediate upstream provenance envelope.
    for field in ("class", "provider", "model"):
        existing = upstream.get(f"upstream_{field}")
        current = upstream.get(field)
        value = existing if existing not in (None, "") else current
        if value not in (None, ""):
            result[f"upstream_{field}"] = value

    # Some legacy producers expose invocation facts only at the payload root.
    # Retain useful upstream identifiers only when an invocation is explicit.
    if invoked is True:
        for field in ("provider", "model"):
            if result.get(f"upstream_{field}") in (None, ""):
                value = source.get(field)
                if value not in (None, ""):
                    result[f"upstream_{field}"] = value

    return result
