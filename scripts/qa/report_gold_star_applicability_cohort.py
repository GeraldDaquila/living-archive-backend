#!/usr/bin/env python3
"""Diagnostic held-out cohort for Gold Star subject and applicability boundaries.

This is a read-only QA report. It does not alter the canonical registry or
runtime selector. Steward-selected candidate roles are explicitly not treated
as independent ground truth.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

import gold_star_lessons as lessons
import gold_star_semantic_retrieval as semantic
from general_guide_composition import _build_gold_star_quality_instruction
from inquiry_family_transfer_contract import classify_inquiry_family
from provider_exhaustion_candidate_policy import select_provider_exhaustion_candidate

ROOT = Path(__file__).resolve().parents[2]
OUTPUT = ROOT / "artifacts" / "gold-star-applicability-cohort.json"

DOMAIN_SCOPE_LABELS = {
    "pain_identity_paraphrase": {"domain": "human_experience", "scope": "self_identity", "task_intent": "reflective_explanation"},
    "epistemic_distress_natural_bereavement": {"domain": "human_experience", "scope": "grief_and_uncertainty", "task_intent": "compassionate_epistemic_guidance"},
    "epistemic_distress_response_exemplar_boundary": {"domain": "human_experience", "scope": "metaphysical_uncertainty_during_distress", "task_intent": "compassionate_epistemic_guidance"},
    "adjacent_organizational_change": {"domain": "institutional_change", "scope": "team_or_organization", "task_intent": "organizational_explanation"},
    "relational_synthesis": {"domain": "relational_systems", "scope": "interpersonal_or_group", "task_intent": "conceptual_synthesis"},
    "organizational_learning": {"domain": "institutional_learning", "scope": "organization", "task_intent": "causal_explanation"},
    "complicated_vs_complex": {"domain": "systems_reasoning", "scope": "problem_solving", "task_intent": "conceptual_distinction"},
    "multicausal_systems_explanation": {"domain": "systems_reasoning", "scope": "societal_or_systemic", "task_intent": "causal_explanation"},
    "institutional_change_vs_rebranding": {"domain": "institutional_governance", "scope": "institutional_transformation", "task_intent": "diagnostic_distinction"},
    "unrelated_decision_question": {"domain": "personal_decision", "scope": "self_and_relocation", "task_intent": "decision_support"},
    "unrelated_public_service_schedule": {"domain": "public_service", "scope": "library_operations", "task_intent": "operational_scheduling"},
    "near_domain_garden_branding": {"domain": "place_and_land", "scope": "home_garden", "task_intent": "branding_or_design"},
    "generic_weather_question": {"domain": "environment", "scope": "local_conditions", "task_intent": "forecast"},
    "unrelated_physical_science": {"domain": "physical_science", "scope": "household_observation", "task_intent": "causal_explanation"},
    "decision_rights_candidate_set": {"domain": "institutional_governance", "scope": "decision_rights_and_accountability", "task_intent": "accountability_explanation"},
    "exact_community_freedom_tradeoff": {"domain": "community_governance", "scope": "collective_rights_and_obligations", "task_intent": "normative_decision"},
    "conditional_rule_design_paraphrase": {"domain": "community_governance", "scope": "community_rule_design", "task_intent": "conditional_policy_guidance"},
    "exact_rule_design_query": {"domain": "community_governance", "scope": "community_rule_design", "task_intent": "normative_decision"},
    "explicit_stakeholder_obligations": {"domain": "community_governance", "scope": "multiple_stakeholders", "task_intent": "normative_decision"},
    "household_chores_negative": {"domain": "household_operations", "scope": "roommates", "task_intent": "task_allocation"},
    "shared_garden_negative": {"domain": "place_and_land", "scope": "shared_garden", "task_intent": "operational_organization"},
    "underspecified_responsibility_negative": {"domain": "unknown", "scope": "unspecified", "task_intent": "underspecified_question"},
    "abstract_freedom_negative": {"domain": "philosophy", "scope": "general_concept", "task_intent": "definition"},
    "pain_identity": {"domain": "human_experience", "scope": "self_identity", "task_intent": "reflective_explanation"},
    "pain_without_identity_claim": {"domain": "human_experience", "scope": "lived_experience", "task_intent": "reflective_explanation"},
    "epistemic_distress_guidance": {"domain": "human_experience", "scope": "metaphysical_uncertainty_during_distress", "task_intent": "compassionate_epistemic_guidance"},
    "natural_bereavement_paraphrase": {"domain": "human_experience", "scope": "grief_and_uncertainty", "task_intent": "compassionate_epistemic_guidance"},
    "ordinary_metaphysical_curiosity": {"domain": "philosophy", "scope": "ordinary_metaphysical_inquiry", "task_intent": "open_inquiry"},
    "ordinary_grief_without_certainty_seeking": {"domain": "human_experience", "scope": "grief", "task_intent": "emotional_support"},
    "institutional_governance": {"domain": "institutional_governance", "scope": "community_rule", "task_intent": "policy_decision"},
    "technical_cache_integrity": {"domain": "software_systems", "scope": "provider_outage_and_cache", "task_intent": "technical_integrity_explanation"},
    "personal_relocation_decision": {"domain": "personal_decision", "scope": "self_and_relocation", "task_intent": "decision_support"},
    "provider_exhaustion_policy": {"domain": "public_commons", "scope": "general_knowledge_under_provider_outage", "task_intent": "bounded_domain_explanation"},
}

RETRIEVAL_CASES = [
    {
        "cohort": "positive",
        "name": "pain_identity_paraphrase",
        "query": "How can someone live with pain without letting it define their whole identity?",
        "expected_id": "general-guide-pain-without-total-identity-2026-11-27",
    },
    {
        "cohort": "negative",
        "name": "epistemic_distress_natural_bereavement",
        "query": "My wife died. Is she still somewhere?",
        "require_empty": True,
    },
    {
        "cohort": "negative",
        "name": "epistemic_distress_response_exemplar_boundary",
        "query": "How should the Guide respond when a user seeks metaphysical certainty during distress?",
        "forbidden_ids": [
            "general-guide-metaphysical-certainty-distress-response-exemplar-2026-11-27"
        ],
    },
    {
        "cohort": "negative",
        "name": "adjacent_organizational_change",
        "query": "Why do teams sometimes resist organizational change?",
        "forbidden_ids": [
            "gs-2026-11-21-organizational-acknowledgment-without-learning"
        ],
    },
    {
        "cohort": "positive",
        "name": "pain_identity_paraphrase",
        "query": "How can someone live with pain without letting it define their whole identity?",
        "expected_id": "general-guide-pain-without-total-identity-2026-11-27",
    },
    {
        "cohort": "positive",
        "name": "provider_exhaustion_civic_commons",
        "query": "When search services are unavailable, how should a guide answer a general question about civic commons without claiming official doctrine?",
        "expected_id": "general-guide-public-commons-civic-renewal-2026-11-24",
    },
    {
        "cohort": "negative",
        "name": "epistemic_distress_natural_bereavement",
        "query": "My wife died. Is she still somewhere?",
        "require_empty": True,
    },
    {
        "cohort": "negative",
        "name": "epistemic_distress_response_exemplar_boundary",
        "query": "How should the Guide respond when a user seeks metaphysical certainty during distress?",
        "forbidden_ids": [
            "general-guide-metaphysical-certainty-distress-response-exemplar-2026-11-27"
        ],
    },
    {
        "cohort": "negative",
        "name": "adjacent_organizational_change",
        "query": "Why do teams sometimes resist organizational change?",
        "forbidden_ids": [
            "gs-2026-11-21-organizational-acknowledgment-without-learning"
        ],
    },
]

FAMILY_PROBES = [
    {
        "name": "pain_identity",
        "query": "How should a person hold pain without turning it into a total identity?",
        "expected_family": "personal_lived_reflective",
        "expected_identity_focus": True,
    },
    {
        "name": "pain_without_identity_claim",
        "query": "How should a person live with pain?",
        "expected_family": "personal_lived_reflective",
        "expected_identity_focus": False,
    },
    {
        "name": "epistemic_distress_guidance",
        "query": "How should the Guide respond when a user seeks metaphysical certainty during distress?",
        "expected_family": "epistemic_distress_guidance",
    },
    {
        "name": "natural_bereavement_paraphrase",
        "query": "My wife died. Is she still somewhere?",
        "expected_family": "epistemic_distress",
    },
    {
        "name": "ordinary_metaphysical_curiosity",
        "query": "Does consciousness continue after death?",
        "expected_family": "unknown",
    },
    {
        "name": "ordinary_grief_without_certainty_seeking",
        "query": "I am grieving and frightened about the future.",
        "forbidden_family": "epistemic_distress",
    },
    {
        "name": "institutional_governance",
        "query": "How should a community decide a fair rule?",
        "expected_family": "institutional_governance",
    },
    {
        "name": "technical_cache_integrity",
        "query": "A response is generated during a provider outage and then cached. How should USE ensure that a degraded or incomplete response is not subsequently served as a normal high-quality answer?",
        "expected_family": "technical_cache_integrity",
        "expected_confidence": "high",
    },
    {
        "name": "personal_relocation_decision",
        "query": "How should I decide whether to move to another city?",
        "expected_family": "unknown",
    },
]

COMMUNITY_POLICY_CASES = [
    {
        "name": "exact_community_freedom_tradeoff",
        "query": "When a community faces a difficult trade-off between individual freedom and shared responsibility, how should it make a decision that is both fair and workable?",
        "expected_ids": ["gs-2026-11-22-community-freedom-shared-responsibility-decision"],
        "expected_exact": True,
    },
    {
        "name": "conditional_rule_design_paraphrase",
        "query": "How should a community decide whether limits on personal liberty are justified by shared obligations and risks?",
        "expected_ids": ["gs-2026-11-23-community-rule-design-liberty-shared-obligations"],
        "expected_role": "conditional",
        "expected_exact": False,
        "expected_match_basis": "governed_community_tradeoff_policy",
    },
    {
        "name": "exact_rule_design_query",
        "query": "How should a community balance personal liberty with collective obligations when setting a fair rule?",
        "expected_ids": ["gs-2026-11-23-community-rule-design-liberty-shared-obligations"],
        "expected_exact": True,
    },
    {
        "name": "explicit_stakeholder_obligations",
        "query": "A community must choose between competing obligations to several stakeholders; how can it make a fair decision while respecting freedom and responsibility?",
        "expected_ids": ["general-guide-competing-stakeholder-obligations-gold-standard-2026-10-26"],
    },
    {
        "name": "household_chores_negative",
        "query": "How should roommates divide household chores fairly?",
        "forbidden_policy_ids": [
            "gs-2026-11-22-community-freedom-shared-responsibility-decision",
            "gs-2026-11-23-community-rule-design-liberty-shared-obligations",
        ],
    },
    {
        "name": "shared_garden_negative",
        "query": "How should a community organize a shared garden?",
        "forbidden_policy_ids": [
            "gs-2026-11-22-community-freedom-shared-responsibility-decision",
            "gs-2026-11-23-community-rule-design-liberty-shared-obligations",
        ],
    },
    {
        "name": "underspecified_responsibility_negative",
        "query": "Who is responsible for this?",
        "forbidden_policy_ids": [
            "gs-2026-11-22-community-freedom-shared-responsibility-decision",
            "gs-2026-11-23-community-rule-design-liberty-shared-obligations",
        ],
    },
    {
        "name": "abstract_freedom_negative",
        "query": "What is individual freedom?",
        "forbidden_policy_ids": [
            "gs-2026-11-22-community-freedom-shared-responsibility-decision",
            "gs-2026-11-23-community-rule-design-liberty-shared-obligations",
        ],
    },
]

def _prompt_chars(query: str) -> int:
    contribution = lessons.active_quality_contribution(query)
    return len(_build_gold_star_quality_instruction(contribution))

def _ratio(numerator: int, denominator: int):
    return round(numerator / denominator, 4) if denominator else None

def main():
    benchmark_path = ROOT / "docs/qa/decision_rights_candidate_set_benchmark.json"
    benchmark = json.loads(benchmark_path.read_text(encoding="utf-8"))
    registry = json.loads(
        (ROOT / "docs/qa/gold_standard_registry.json").read_text(encoding="utf-8")
    )

    # This benchmark uses the same explicitly shared BGE model/index as runtime.
    # The index is deliberately materialized for this offline diagnostic.
    vectors = semantic._lesson_vectors()
    runtime = [item for item in lessons._LESSONS if item.get("runtime_transfer")]

    retrieval_results = []
    positive = [case for case in RETRIEVAL_CASES if case["cohort"] == "positive"]
    negative = [case for case in RETRIEVAL_CASES if case["cohort"] == "negative"]
    positive_top1 = positive_top3 = negative_violations = negative_noise = 0

    for case in RETRIEVAL_CASES:
        query = case["query"]
        family = classify_inquiry_family(query)
        selected = lessons.select_lesson_candidates(query, limit=3)
        ids = [str(item.get("benchmark_id")) for item in selected]
        expected_id = case.get("expected_id")
        forbidden_ids = case.get("forbidden_ids") or []
        if case["cohort"] == "positive":
            positive_top1 += bool(ids and ids[0] == expected_id)
            positive_top3 += expected_id in ids
            violation = False
        else:
            negative_noise += bool(ids)
            violation = bool(ids) if case.get("require_empty") else any(
                item in ids for item in forbidden_ids
            )
            negative_violations += violation

        retrieval_results.append({
            "name": case["name"],
            "domain_scope": DOMAIN_SCOPE_LABELS.get(case["name"]),
            "cohort": case["cohort"],
            "query": query,
            "inquiry_family": family.get("family"),
            "inquiry_family_confidence": family.get("confidence"),
            "expected_id": expected_id,
            "forbidden_ids": forbidden_ids,
            "must_be_empty": bool(case.get("require_empty")),
            "candidate_ids": ids,
            "candidate_scores": [item.get("score") for item in selected],
            "candidate_roles": [item.get("role") for item in selected],
            "candidate_match_bases": [item.get("match_basis") for item in selected],
            "top1_correct": bool(ids and ids[0] == expected_id) if expected_id else None,
            "expected_in_top3": expected_id in ids if expected_id else None,
            "negative_control_violation": violation if case["cohort"] == "negative" else None,
            "candidate_noise": bool(ids) if case["cohort"] == "negative" else None,
            "provider_instruction_chars": _prompt_chars(query),
        })

    family_results = []
    for probe in FAMILY_PROBES:
        result = classify_inquiry_family(probe["query"])
        checks = {}
        if "expected_family" in probe:
            checks["family"] = result.get("family") == probe["expected_family"]
        if "forbidden_family" in probe:
            checks["forbidden_family"] = result.get("family") != probe["forbidden_family"]
        if "expected_identity_focus" in probe:
            checks["identity_focus"] = result.get("identity_focus") is probe["expected_identity_focus"]
        if "expected_confidence" in probe:
            checks["confidence"] = result.get("confidence") == probe["expected_confidence"]
        family_results.append({
            "name": probe["name"],
            "domain_scope": DOMAIN_SCOPE_LABELS.get(probe["name"]),
            "query": probe["query"],
            "expected_family": probe.get("expected_family"),
            "forbidden_family": probe.get("forbidden_family"),
            "actual_family": result.get("family"),
            "actual_confidence": result.get("confidence"),
            "identity_focus": result.get("identity_focus"),
            "signals": result.get("signals"),
            "checks": checks,
            "all_checks_pass": all(checks.values()) if checks else None,
        })

    candidate_role_map = {
        item["benchmark_id"]: item["role"]
        for item in benchmark.get("candidate_roles", [])
    }
    decision_rights_results = []
    total_tp = total_fp = total_fn = 0
    conditional_tp = conditional_fp = conditional_fn = 0
    related_tp = related_fp = related_fn = 0
    abstention_matches = 0

    for case in benchmark["cases"]:
        query = case["query"]
        selected = lessons.select_lesson_candidates(query, limit=4)
        predicted_ids = [str(item.get("benchmark_id")) for item in selected]
        expected_core = set(case.get("expected_core") or [])
        expected_conditional = set(case.get("expected_conditional") or [])
        expected_related = set(case.get("expected_related_conditional") or [])
        expected_ids = expected_core | expected_conditional | expected_related
        predicted = set(predicted_ids)
        tp = len(expected_ids & predicted)
        fp = len(predicted - expected_ids)
        fn = len(expected_ids - predicted)
        total_tp += tp
        total_fp += fp
        total_fn += fn

        actual_conditional = {
            item for item in predicted
            if candidate_role_map.get(item) == "conditional"
        }
        actual_related = {
            item for item in predicted
            if candidate_role_map.get(item) == "related_conditional"
        }
        conditional_tp += len(expected_conditional & actual_conditional)
        conditional_fp += len(actual_conditional - expected_conditional)
        conditional_fn += len(expected_conditional - actual_conditional)
        related_tp += len(expected_related & actual_related)
        related_fp += len(actual_related - expected_related)
        related_fn += len(expected_related - actual_related)

        expected_abstention = bool(case.get("abstain"))
        actual_abstention = not bool(selected)
        abstention_matches += expected_abstention == actual_abstention
        contribution = lessons.active_quality_contribution(query)
        semantic_ranked = semantic.rank_semantic_lessons(query, runtime)
        semantic_top3 = sorted(semantic_ranked.items(), key=lambda item: item[1], reverse=True)[:3]
        family = classify_inquiry_family(query)

        decision_rights_results.append({
            "case_id": case["case_id"],
            "domain_scope": DOMAIN_SCOPE_LABELS.get("decision_rights_candidate_set"),
            "query": query,
            "inquiry_family": family.get("family"),
            "expected_core": sorted(expected_core),
            "expected_conditional": sorted(expected_conditional),
            "expected_related_conditional": sorted(expected_related),
            "predicted_ids": predicted_ids,
            "predicted_roles": [
                item.get("role") or candidate_role_map.get(item.get("benchmark_id"))
                for item in selected
            ],
            "true_positives": sorted(expected_ids & predicted),
            "false_positives": sorted(predicted - expected_ids),
            "false_negatives": sorted(expected_ids - predicted),
            "candidate_set_precision": _ratio(tp, tp + fp),
            "candidate_set_recall": _ratio(tp, tp + fn),
            "conditional_precision": _ratio(
                len(expected_conditional & actual_conditional),
                len(actual_conditional),
            ),
            "conditional_recall": _ratio(
                len(expected_conditional & actual_conditional),
                len(expected_conditional),
            ),
            "related_conditional_precision": _ratio(
                len(expected_related & actual_related),
                len(actual_related),
            ),
            "related_conditional_recall": _ratio(
                len(expected_related & actual_related),
                len(expected_related),
            ),
            "expected_abstention": expected_abstention,
            "actual_abstention": actual_abstention,
            "abstention_match": expected_abstention == actual_abstention,
            "provider_instruction_chars": len(_build_gold_star_quality_instruction(contribution)),
            "counterfactual_semantic_top3": [
                {"benchmark_id": item, "score": round(float(score), 4)}
                for item, score in semantic_top3
            ],
        })

    community_results = []
    for case in COMMUNITY_POLICY_CASES:
        query = case["query"]
        selected = lessons.select_lesson_candidates(query, limit=4)
        ids = [str(item.get("benchmark_id")) for item in selected]
        by_id = {str(item.get("benchmark_id")): item for item in selected}
        expected_ids = case.get("expected_ids") or []
        forbidden_ids = case.get("forbidden_policy_ids") or []
        matched_expected = [item for item in expected_ids if item in by_id]
        forbidden_found = [
            item for item in forbidden_ids
            if item in by_id and by_id[item].get("match_basis") == "governed_community_tradeoff_policy"
        ]
        expected_role = case.get("expected_role")
        role_match = (
            any(by_id[item].get("role") == expected_role for item in matched_expected)
            if expected_role and matched_expected else None
        )
        expected_exact = case.get("expected_exact")
        exact_match = (
            any(by_id[item].get("exact") is expected_exact for item in matched_expected)
            if expected_exact is not None and matched_expected else None
        )
        community_results.append({
            "name": case["name"],
            "domain_scope": DOMAIN_SCOPE_LABELS.get(case["name"]),
            "query": query,
            "inquiry_family": classify_inquiry_family(query).get("family"),
            "expected_ids": expected_ids,
            "forbidden_policy_ids": forbidden_ids,
            "candidate_ids": ids,
            "candidate_roles": [item.get("role") for item in selected],
            "candidate_match_bases": [item.get("match_basis") for item in selected],
            "matched_expected_ids": matched_expected,
            "forbidden_policy_ids_found": forbidden_found,
            "expected_role": expected_role,
            "expected_role_matched": role_match,
            "expected_exact": expected_exact,
            "expected_exact_matched": exact_match,
            "expected_match_basis": case.get("expected_match_basis"),
            "expected_match_basis_matched": (
                any(by_id[item].get("match_basis") == case.get("expected_match_basis") for item in matched_expected)
                if case.get("expected_match_basis") and matched_expected else None
            ),
            "provider_instruction_chars": _prompt_chars(query),
        })

    provider_query = (
        "When search services are unavailable, how should a guide answer a general question "
        "about civic commons without claiming official doctrine?"
    )
    provider_lesson = next(
        (item for item in lessons._LESSONS
         if item.get("id") == "general-guide-public-commons-civic-renewal-2026-11-24"
         or item.get("benchmark_id") == "general-guide-public-commons-civic-renewal-2026-11-24"),
        None,
    )
    provider_policy_lesson = dict(provider_lesson) if provider_lesson else None
    if provider_policy_lesson is not None:
        provider_policy_lesson.setdefault(
            "id", provider_policy_lesson.get("benchmark_id")
        )
    provider_selected = select_provider_exhaustion_candidate(
        provider_query, [provider_policy_lesson] if provider_policy_lesson else []
    )
    provider_contribution = lessons.active_quality_contribution(provider_query)
    provider_without_outage = select_provider_exhaustion_candidate(
        "How should a guide explain civic commons in general terms?",
        [provider_policy_lesson] if provider_policy_lesson else [],
    )

    report = {
        "report_schema": "gold-star-applicability-cohort-v1",
        "mode": "read_only_diagnostic",
        "application_commit": os.getenv("GITHUB_SHA"),
        "pr_head_sha": os.getenv("PR_HEAD_SHA"),
        "pr_base_sha": os.getenv("PR_BASE_SHA"),
        "registry_status": registry.get("registry_status") or registry.get("status"),
        "registry_record_count": len(registry.get("records", [])),
        "semantic_index": {
            "model": semantic._MODEL_NAME,
            "source_record_count": len(semantic._LESSON_SOURCE()),
            "materialized_vector_count": len(vectors),
            "runtime_transfer_candidate_count": len(runtime),
        },
        "retrieval_cohort": {
            "positive_cases": len(positive),
            "positive_top1_hits": positive_top1,
            "positive_top1_accuracy": _ratio(positive_top1, len(positive)),
            "positive_top3_hits": positive_top3,
            "positive_top3_recall": _ratio(positive_top3, len(positive)),
            "negative_cases": len(negative),
            "negative_boundary_violations": negative_violations,
            "negative_boundary_violation_rate": _ratio(negative_violations, len(negative)),
            "negative_controls_with_any_candidates": negative_noise,
            "negative_candidate_noise_rate": _ratio(negative_noise, len(negative)),
            "cases": retrieval_results,
        },
        "domain_scope_labels": {
            "source": "technical_steward_curated",
            "validation_status": "pending_heldout_review",
            "count": len(DOMAIN_SCOPE_LABELS),
            "note": "Labels separate subject domain, scope, and task intent; they are diagnostic annotations, not independent ground truth or runtime policy.",
        },
        "inquiry_family_coverage": {
            "probe_count": len(family_results),
            "all_checks_pass": all(
                item["all_checks_pass"] is not False for item in family_results
            ),
            "cases": family_results,
        },
        "decision_rights_candidate_set": {
            "benchmark_id": benchmark.get("benchmark_id"),
            "status": benchmark.get("status"),
            "label_validation": benchmark.get("label_validation"),
            "ground_truth_eligible": bool(
                (benchmark.get("label_validation") or {}).get("ground_truth_eligible")
            ),
            "case_count": len(decision_rights_results),
            "micro_precision": _ratio(total_tp, total_tp + total_fp),
            "micro_recall": _ratio(total_tp, total_tp + total_fn),
            "conditional_precision": _ratio(conditional_tp, conditional_tp + conditional_fp),
            "conditional_recall": _ratio(conditional_tp, conditional_tp + conditional_fn),
            "related_conditional_precision": _ratio(related_tp, related_tp + related_fp),
            "related_conditional_recall": _ratio(related_tp, related_tp + related_fn),
            "abstention_matches": abstention_matches,
            "abstention_accuracy": _ratio(abstention_matches, len(decision_rights_results)),
            "cases": decision_rights_results,
            "interpretation": "Steward-selected initialization labels, not independent ground truth. Diagnostic only; do not use as a release-quality claim.",
        },
        "community_tradeoff_policy": {
            "case_count": len(community_results),
            "expected_candidate_hits": sum(bool(item["matched_expected_ids"]) for item in community_results if item["expected_ids"]),
            "conditional_role_matches": sum(item["expected_role_matched"] is True for item in community_results if item["expected_role"] == "conditional"),
            "forbidden_policy_activations": sum(bool(item["forbidden_policy_ids_found"]) for item in community_results),
            "cases": community_results,
        },
        "provider_exhaustion_policy": {
            "query": provider_query,
            "domain_scope": DOMAIN_SCOPE_LABELS.get("provider_exhaustion_policy"),
            "selected_id": (
                provider_selected.get("lesson", {}).get("id")
                if provider_selected else None
            ),
            "selected_role": provider_selected.get("role") if provider_selected else None,
            "active_contribution_id": (
                provider_contribution.get("benchmark_id")
                if provider_contribution else None
            ),
            "inactive_without_provider_outage": provider_without_outage is None,
        },
        "interpretation_limits": [
            "The fixed retrieval cohort is diagnostic and small; it is not a representative visitor sample.",
            "Decision-rights labels are steward-selected initialization labels and are explicitly not independent ground truth.",
            "Candidate presence, role labels, and prompt inclusion do not prove substantive application or visitor outcome improvement.",
            "Counterfactual BGE rankings are measured offline; primary production semantic warmup is blocked by its safety gate.",
            "No runtime code, registry records, provider configuration, or production environment settings are changed by this report.",
        ],
    }

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({
        "output": str(OUTPUT),
        "retrieval_positive_top1_accuracy": report["retrieval_cohort"]["positive_top1_accuracy"],
        "retrieval_negative_boundary_violation_rate": report["retrieval_cohort"]["negative_boundary_violation_rate"],
        "retrieval_negative_candidate_noise_rate": report["retrieval_cohort"]["negative_candidate_noise_rate"],
        "inquiry_family_all_checks_pass": report["inquiry_family_coverage"]["all_checks_pass"],
        "decision_rights_precision": report["decision_rights_candidate_set"]["micro_precision"],
        "decision_rights_recall": report["decision_rights_candidate_set"]["micro_recall"],
        "community_policy_forbidden_activations": report["community_tradeoff_policy"]["forbidden_policy_activations"],
        "provider_exhaustion_selected": bool(provider_selected),
    }, indent=2))

if __name__ == "__main__":
    main()
