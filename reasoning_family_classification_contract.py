"""Structural reasoning-family classification contract.

This contract deliberately does not infer reasoning operations from topic words.
It compares an explicit challenge specification with reviewer-governed family
descriptors. Legacy qualitative-review prose is not silently upgraded into a
complete taxonomy; missing structural metadata produces abstention.
"""
from __future__ import annotations

from itertools import combinations
from typing import Any, Dict, Mapping, Sequence, Tuple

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
    if "compatible_with" not in entry or not isinstance(entry.get("compatible_with"), (list, tuple, set)):
        missing.append("compatible_with")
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
        "compatible_with": _strings(entry.get("compatible_with")),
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

    # Search by increasing composition size so the first successful layer is minimal.
    # A hard candidate bound keeps this deterministic and prevents combinatorial blow-up.
    compatible = [d for d in descriptors
                  if d["reasoning_operation"] == operation
                  and d["expected_output"] == expected_output
                  and set(inputs).issubset(set(d["required_inputs"]))
                  and set(d["invariants"]) & set(obligations)]
    if len(compatible) > 32:
        return {"outcome": "INSUFFICIENT_INFORMATION",
                "reason": "composition_candidate_set_exceeds_safe_bound",
                "candidate_count": len(compatible),
                "covered_obligations": [], "uncovered_obligations": list(obligations)}
    compatible.sort(key=lambda d: d["reasoning_family"])
    covered = set()
    selected = []
    for size in range(2, min(4, len(compatible)) + 1):
        solutions = []
        for group in combinations(compatible, size):
            if any(
                other["reasoning_family"] not in item["compatible_with"]
                or item["reasoning_family"] not in other["compatible_with"]
                for item, other in combinations(group, 2)
            ):
                continue
            union = set().union(*(set(item["invariants"]) for item in group))
            if set(obligations).issubset(union):
                solutions.append((group, union))
        if solutions:
            if len(solutions) > 1:
                return {"outcome": "AMBIGUOUS",
                        "reason": "multiple_minimal_compatible_compositions",
                        "families": [[item["reasoning_family"] for item in group]
                                     for group, _union in solutions],
                        "covered_obligations": list(obligations),
                        "uncovered_obligations": []}
            selected, covered = solutions[0]
            return {"outcome": "COMPOSITE_FAMILY",
                    "reason": "minimal_compatible_composition_covers_all_obligations",
                    "families": [item["reasoning_family"] for item in selected],
                    "covered_obligations": sorted(covered), "uncovered_obligations": []}
    if len(compatible) > 4 and set(obligations).issubset(
        set().union(*(set(d["invariants"]) for d in compatible))
    ):
        return {"outcome": "INSUFFICIENT_INFORMATION",
                "reason": "potential_composition_exceeds_safe_depth_bound",
                "families": [d["reasoning_family"] for d in compatible],
                "covered_obligations": list(obligations),
                "uncovered_obligations": []}

    # If no complete solution exists, report the strongest *valid* partial
    # composition. Never union coverage across mutually incompatible families.
    partial = []
    for size in range(1, min(4, len(compatible)) + 1):
        for group in combinations(compatible, size):
            if any(
                other["reasoning_family"] not in item["compatible_with"]
                or item["reasoning_family"] not in other["compatible_with"]
                for item, other in combinations(group, 2)
            ):
                continue
            union = set().union(*(set(item["invariants"]) for item in group)) & set(obligations)
            partial.append((group, union))
    if partial:
        best_coverage = max(len(union) for _group, union in partial)
        best = [(group, union) for group, union in partial if len(union) == best_coverage]
    else:
        best = [(tuple(), set())]
    if len(best) > 1:
        return {"outcome": "AMBIGUOUS",
                "reason": "multiple_equally_covering_partial_family_compositions",
                "families": [[item["reasoning_family"] for item in group]
                             for group, _union in best],
                "covered_obligations": sorted(set.intersection(
                    *(set(union) for _group, union in best)
                )) if best else [],
                "uncovered_obligations": sorted(set(obligations) - set.intersection(
                    *(set(union) for _group, union in best)
                )) if best else list(obligations)}
    selected, covered = best[0]
    uncovered = sorted(set(obligations) - covered)
    return {"outcome": "NEW_CHALLENGE_CANDIDATE",
            "reason": "no_valid_family_or_composition_covers_all_essential_obligations",
            "families": [item["reasoning_family"] for item in selected],
            "covered_obligations": sorted(covered),
            "uncovered_obligations": uncovered,
            "approval_state": "NOT_CREATED_NOT_APPROVED"}

def build_reasoning_family_classification_instruction(query: str) -> str:
    """Return a focused visitor-answer contract only for taxonomy/novelty questions."""
    import re
    q = str(query or "")
    asks_classification = bool(re.search(
        r"\b(?:reasoning famil(?:y|ies)|reasoning challenge|inquiry famil(?:y|ies))\b", q, re.I
    ))
    asks_boundary = bool(re.search(
        r"\b(?:existing|new|novel|genuinely new|unfamiliar|belongs to|distinguish|classif\w*)\b", q, re.I
    ))
    if not (asks_classification and asks_boundary):
        return ""
    return (
        "REASONING-FAMILY CLASSIFICATION — STRUCTURAL TEST:\n"
        "Explain that a reasoning family is defined by the operation it performs, not merely its topic or vocabulary. "
        "Compare the challenge's essential reasoning operation, required inputs and conditions, obligations/invariants, "
        "expected output, and abstention boundary with the governed catalogue. "
        "Keep subject/domain similarity, operation compatibility, and novelty as separate judgments. "
        "A new subject using an existing operation is not automatically a new family; a familiar subject requiring a "
        "different operation may be. A provider's own family label is evidence to inspect, never authority.\n"
        "Return one of four substantive determinations: EXISTING_FAMILY when one approved family covers every essential "
        "obligation; COMPOSITE_FAMILY when the smallest compatible combination covers them without conflict, redundancy, "
        "or incompatible assumptions; NEW_CHALLENGE_CANDIDATE only when a sufficiently complete catalogue leaves named "
        "essential obligations uncovered; or INSUFFICIENT_INFORMATION/AMBIGUOUS when the challenge or catalogue cannot "
        "support a reliable comparison. Name uncovered obligations and evidence. Never infer novelty from unfamiliar "
        "words, silently create a family, or treat a candidate as approved. The existing qualitative review catalogue does not itself establish the structural descriptors required for a positive family match; when those descriptors are absent, state that the present evidence is insufficient rather than claiming the catalogue has classified the challenge. Preserve uncertainty and abstain when the "
        "structural evidence is incomplete."
    )


def is_reasoning_family_classification_question(query: str) -> bool:
    """Recognize questions asking how to distinguish existing and novel reasoning families."""
    import re
    q = str(query or "")
    family = re.search(r"\b(?:reasoning famil(?:y|ies)|inquiry famil(?:y|ies))\b", q, re.I)
    challenge = re.search(r"\b(?:reasoning challenge|new challenge|novel challenge)\b", q, re.I)
    boundary = re.search(
        r"\b(?:existing|new|novel|genuinely new|belongs to|distinguish|classif\w*)\b",
        q, re.I,
    )
    return bool(family and (challenge or boundary))


def evaluate_reasoning_family_classification_response(query: str, response: str) -> Dict[str, Any]:
    """Hard visitor-answer contract; phrase checks guard task coverage, not truth claims."""
    import re
    applies = is_reasoning_family_classification_question(query)
    text = str(response or "")
    low = text.casefold()
    requirements = {
        "reasoning_operation_vs_topic": bool(
            re.search(r"\breasoning operation\b", low)
            and re.search(r"\b(?:topic|subject|vocabulary)\b", low)
        ),
        "required_inputs": bool(re.search(r"\brequired inputs?\b|\binputs?\b", low)),
        "obligations_or_invariants": bool(re.search(r"\b(?:obligations?|invariants?)\b", low)),
        "expected_output": bool(re.search(r"\bexpected output\b|\boutput\b", low)),
        "abstention_boundary": bool(re.search(r"\b(?:abstain|insufficient information|abstention)\b", low)),
        "existing_family": "existing_family" in low or "existing family" in low,
        "composite_family": "composite_family" in low or "composite family" in low,
        "new_challenge_candidate": "new_challenge_candidate" in low or "new challenge candidate" in low,
        "ambiguous_outcome": "ambiguous" in low,
        "novelty_not_vocabulary": bool(
            re.search(r"\b(?:unfamiliar words|unfamiliar vocabulary|vocabulary alone|topic alone|new subject)\b", low)
        ),
        "catalogue_evidence_limit": bool(
            re.search(r"\b(?:catalogue|catalog)\b", low)
            and re.search(r"\b(?:structural descriptor|insufficient evidence|not yet contain|does not yet contain|incomplete)\b", low)
        ),
    }
    missing = [name for name, passed in requirements.items() if not passed]
    return {
        "applies": applies,
        "passed": (not applies) or not missing,
        "missing": missing if applies else [],
        "requirements": requirements if applies else {},
        "contract_version": "reasoning-family-visitor-boundary-v1",
    }


def build_reasoning_family_classification_recovery() -> str:
    """Substantive deterministic answer; disclose that current catalogue evidence is incomplete."""
    return (
        "A reasoning family is defined by the work of reasoning it performs, not by the subject it discusses or the words used to describe it. "
        "Two questions about different subjects may belong to the same family when they require the same essential reasoning operation; "
        "two questions about the same subject may belong to different families when one requires a materially different operation.\n\n"
        "The comparison must be structural. First specify the challenge's essential reasoning operation and the conditions under which it applies. "
        "Then identify its required inputs, the obligations and invariants that must be preserved, the expected output, and the boundary at which "
        "the system must abstain. Compare those elements with each governed family descriptor. Keep subject or domain similarity separate from "
        "operation compatibility: a shared topic is not proof of a shared reasoning method, and unfamiliar vocabulary is not proof of novelty.\n\n"
        "There are four possible determinations. EXISTING_FAMILY applies when one approved family covers the operation, required inputs, every essential "
        "obligation, expected output, and relevant abstention boundary. COMPOSITE_FAMILY applies only when the smallest set of existing families covers "
        "all essential obligations and their assumptions are compatible, with no contradiction, material redundancy, or uncovered responsibility. "
        "NEW_CHALLENGE_CANDIDATE applies only when the challenge is sufficiently specified and a complete, governed catalogue has been examined, "
        "yet essential obligations remain uncovered by every valid family or composition. It is a proposal for review, not a created or approved family. "
        "AMBIGUOUS applies when more than one materially different classification or composition remains equally supported. "
        "INSUFFICIENT_INFORMATION applies when the challenge specification or catalogue evidence is incomplete, or a safe comparison cannot be made.\n\n"
        "A provider's label or confidence is only a claim to examine; it does not decide the classification. The evidence record should show the compared "
        "operation, inputs, obligations, invariants, output, abstention boundary, compatibility checks, uncovered obligations, and reasons for any exclusion. "
        "If the catalogue lacks structural descriptors, the correct result is insufficient information—not a claim that the challenge is new. "
        "The current qualitative review catalogue does not yet provide the complete structural descriptors needed to make a positive classification here, "
        "so this method can be specified, but a definitive family assignment must wait for that governed evidence."
    )
