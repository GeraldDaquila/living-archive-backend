"""Structural reasoning-family classification contract.

This contract deliberately does not infer reasoning operations from topic words.
It compares an explicit challenge specification with reviewer-governed family
descriptors. Legacy qualitative-review prose is not silently upgraded into a
complete taxonomy; missing structural metadata produces abstention.
"""
from __future__ import annotations

from typing import Any, Dict, Iterable, List, Mapping, Sequence, Tuple

OUTCOMES = frozenset({
    "EXISTING_FAMILY",
    "COMPOSITE_FAMILY",
    "NEW_CHALLENGE_CANDIDATE",
    "INSUFFICIENT_INFORMATION",
    "AMBIGUOUS",
})
_REQUIRED_FAMILY_FIELDS = (
    "reasoning_operation",
    "required_inputs",
    "invariants",
    "expected_output",
    "abstention_boundary",
)
_REQUIRED_CHALLENGE_FIELDS = (
    "reasoning_operation",
    "required_inputs",
    "obligations",
    "expected_output",
)


def _strings(value: Any) -> Tuple[str, ...]:
    if not isinstance(value, (list, tuple, set)):
        return ()
    return tuple(sorted({str(item).strip() for item in value if str(item).strip()}))


def validate_family_descriptor(entry: Mapping[str, Any]) -> Dict[str, Any]:
    """Return a normalized descriptor or a precise list of missing fields."""
    missing = [field for field in _REQUIRED_FAMILY_FIELDS
               if not entry.get(field) or
               (isinstance(entry.get(field), (list, tuple, set)) and not _strings(entry.get(field)))]
    family = str(entry.get("reasoning_family") or "").strip()
    if not family:
        missing.append("reasoning_family")
    return {
        "valid": not missing,
        "reasoning_family": family,
        "missing_fields": sorted(set(missing)),
        "reasoning_operation": str(entry.get("reasoning_operation") or "").strip(),
        "required_inputs": _strings(entry.get("required_inputs")),
        "invariants": _strings(entry.get("invariants")),
        "expected_output": str(entry.get("expected_output") or "").strip(),
        "abstention_boundary": str(entry.get("abstention_boundary") or "").strip(),
    }


def _covers(family: Mapping[str, Any], challenge: Mapping[str, Any]) -> bool:
    """Require operation identity and complete obligation/input/output coverage."""
    return bool(
        family["reasoning_operation"] == challenge["reasoning_operation"]
        and set(challenge["required_inputs"]).issubset(set(family["required_inputs"]))
        and set(challenge["obligations"]).issubset(set(family["invariants"]))
        and family["expected_output"] == challenge["expected_output"]
    )


def classify_reasoning_challenge(
    query: str,
    challenge_spec: Mapping[str, Any] | None,
    family_catalogue: Sequence[Mapping[str, Any]],
) -> Dict[str, Any]:
    """Classify by declared reasoning structure; never by topic similarity.

    NEW_CHALLENGE_CANDIDATE is available only when the supplied catalogue is
    structurally complete. A candidate is not an approved or newly created family.
    """
    source_query = str(query or "").strip()
    if not source_query or not isinstance(challenge_spec, Mapping):
        return {"outcome": "INSUFFICIENT_INFORMATION", "reason": "challenge_spec_missing",
                "covered_obligations": [], "uncovered_obligations": []}
    missing_challenge = [field for field in _REQUIRED_CHALLENGE_FIELDS
                         if not challenge_spec.get(field)]
    if missing_challenge:
        return {"outcome": "INSUFFICIENT_INFORMATION", "reason": "challenge_spec_incomplete",
                "missing_fields": missing_challenge,
                "covered_obligations": [], "uncovered_obligations": []}
    operation = str(challenge_spec.get("reasoning_operation") or "").strip()
    expected_output = str(challenge_spec.get("expected_output") or "").strip()
    inputs = _strings(challenge_spec.get("required_inputs"))
    obligations = _strings(challenge_spec.get("obligations"))
    if not operation or not expected_output or not inputs or not obligations:
        return {"outcome": "INSUFFICIENT_INFORMATION", "reason": "challenge_spec_incomplete",
                "covered_obligations": [], "uncovered_obligations": list(obligations)}
    challenge = {"reasoning_operation": operation, "expected_output": expected_output,
                 "required_inputs": inputs, "obligations": obligations}
    descriptors = [validate_family_descriptor(item) for item in family_catalogue
                   if isinstance(item, Mapping)]
    if not descriptors:
        return {"outcome": "INSUFFICIENT_INFORMATION", "reason": "catalogue_empty",
                "covered_obligations": [], "uncovered_obligations": list(obligations)}
    incomplete = [d["reasoning_family"] or "unnamed" for d in descriptors if not d["valid"]]
    if incomplete:
        return {"outcome": "INSUFFICIENT_INFORMATION",
                "reason": "catalogue_lacks_structural_descriptors",
                "incomplete_families": incomplete,
                "covered_obligations": [], "uncovered_obligations": list(obligations)}
    matches = [d for d in descriptors if _covers(d, challenge)]
    if len(matches) == 1:
        return {"outcome": "EXISTING_FAMILY", "reason": "single_family_covers_all_obligations",
                "families": [matches[0]["reasoning_family"]],
                "covered_obligations": list(obligations), "uncovered_obligations": []}
    if len(matches) > 1:
        return {"outcome": "AMBIGUOUS", "reason": "multiple_single_family_matches",
                "families": [d["reasoning_family"] for d in matches],
                "covered_obligations": list(obligations), "uncovered_obligations": []}

    # Bounded composition: only same-operation, same-output families can combine.
    compatible = [d for d in descriptors
                  if d["reasoning_operation"] == operation
                  and d["expected_output"] == expected_output
                  and set(inputs).issubset(set(d["required_inputs"]))]
    covered = set()
    selected = []
    remaining = list(compatible)
    while remaining:
        best = max(remaining, key=lambda d: len(set(d["invariants"]) & (set(obligations) - covered)))
        gain = set(best["invariants"]) & (set(obligations) - covered)
        if not gain:
            break
        selected.append(best)
        covered.update(gain)
        remaining.remove(best)
        if covered.issuperset(obligations):
            return {"outcome": "COMPOSITE_FAMILY",
                    "reason": "minimal_compatible_composition_covers_all_obligations",
                    "families": [d["reasoning_family"] for d in selected],
                    "covered_obligations": sorted(covered), "uncovered_obligations": []}
    uncovered = sorted(set(obligations) - covered)
    return {"outcome": "NEW_CHALLENGE_CANDIDATE",
            "reason": "complete_catalogue_does_not_cover_essential_obligations",
            "families": [d["reasoning_family"] for d in selected],
            "covered_obligations": sorted(covered),
            "uncovered_obligations": uncovered,
            "approval_state": "NOT_CREATED_NOT_APPROVED"}
