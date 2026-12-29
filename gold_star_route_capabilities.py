"""Guide-owned route capability declarations for Gold Star v2.

Declarations describe the operational scope and limits of a route. They do
not certify that a particular answer is correct, complete, or semantically
adequate. Specialist adapter implementation and integrity boundaries remain
owned by their existing modules.
"""
from __future__ import annotations

from typing import Any, Dict, Mapping

VERSION = "1.0"

# Each record is deliberately narrow. Task-family labels describe the kind of
# operation a route is designed to perform, not a guarantee for every query.
_ROUTE_CAPABILITIES: Dict[str, Dict[str, Any]] = {
    "provider_registry_authority_early_boundary": {
        "route_class": "answer_first_deterministic_method",
        "supported_task_families": ["provider_health_and_registry_authority_reconciliation"],
        "unsupported_task_families": ["live_node_audit", "registry_mutation_or_replication", "approval_adjudication", "unverified_runtime_parity_claim"],
        "evidence_modes": ["canonical_git_main_artifact_identity", "registry_digest_and_provenance", "timestamped_provider_health_observations", "explicit_reconciliation_state_machine"],
        "abstention_modes": ["live_state_not_inspected", "authority_unverifiable", "registry_mismatch_freeze", "provider_health_stale"],
        "scope": "Explains how to distinguish operational server roles, canonical registry authority, and provider-health observations; it does not inspect or change live nodes, authorize a registry update, or attest to current parity.",
    },
    "archive_evidence_insufficiency_early_boundary": {
        "route_class": "answer_first_deterministic_method",
        "supported_task_families": ["archive_evidence_insufficiency_method", "source_absence_vs_retrieval_failure_distinction"],
        "unsupported_task_families": ["specific_archive_source_absence_claim_without_retrieval", "canonical_doctrine_inference_without_source", "unbounded_archive_research"],
        "evidence_modes": ["bounded_evidence_insufficiency_contract", "explicit_retrieval_status_and_uncertainty"],
        "abstention_modes": ["specific_source_requires_retrieval", "clarification_if_needed_to_locate_source", "no_unverified_archive_absence_claim"],
        "scope": "Explains how USE should handle insufficient evidence and distinguish source absence from retrieval failure; it does not claim that a particular Archive source was searched, found, or absent.",
    },
    "benchmark_domain_sample_reporting_early_boundary": {
        "route_class": "answer_first_deterministic_method",
        "supported_task_families": ["benchmark_domain_sample_reporting", "uneven_domain_sample_interpretation"],
        "unsupported_task_families": ["claim_of_unmeasured_domain_reliability", "population_generalization_without_sampling_support", "unverified_live_benchmark_results"],
        "evidence_modes": ["predefined_statistical_reporting_contract", "per_domain_numerator_denominator_and_uncertainty", "explicit_aggregation_definitions"],
        "abstention_modes": ["provider_not_invoked", "retrieval_not_invoked", "no_archive_doorway", "insufficient_sample_evidence"],
        "scope": "Explains how to report benchmark performance under uneven domain sample sizes; it does not calculate unprovided results, certify population reliability, or select an unrelated Archive destination.",
    },
    "guide_basic_inquiry": {
        "route_class": "guide_composition",
        "supported_task_families": ["explanation", "analysis", "comparison", "synthesis", "drafting", "planning", "summarization"],
        "unsupported_task_families": ["unverified_live_facts", "actions_requiring_external_authority", "tasks_outside_available_evidence"],
        "evidence_modes": ["retrieved_archive_context", "provider_generated_general_knowledge", "explicit_uncertainty"],
        "abstention_modes": ["clarification", "evidence_limitation", "provider_unavailable", "safety_handoff"],
        "scope": "General Guide composition through the provider-neutral composition seam; task-specific adequacy and evidence remain subject to validation.",
    },
    "guide_basic_inquiry_recovery": {
        "route_class": "deterministic_recovery",
        "supported_task_families": ["bounded_recovery", "limited_explanation"],
        "unsupported_task_families": ["open_ended_research", "complex_multi_source_synthesis", "unverified_live_facts"],
        "evidence_modes": ["bounded_local_recovery_context", "general_knowledge_with_limits"],
        "abstention_modes": ["recovery_limit", "clarification", "evidence_limitation"],
        "scope": "Provider-exhaustion recovery only; must not imitate a full provider answer where the deterministic recovery cannot complete the task.",
    },
    "guide_broad_conceptual_boundary": {
        "route_class": "purpose_built_deterministic",
        "supported_task_families": ["bounded_conceptual_definition"],
        "unsupported_task_families": ["open_ended_analysis", "personalized_advice", "multi_source_research", "live_facts"],
        "evidence_modes": ["predefined_general_knowledge"],
        "abstention_modes": ["outside_boundary", "clarification"],
        "scope": "A narrowly matched stable conceptual-definition boundary; not a general deterministic answer engine.",
    },
    "guide_reversible_experiment_early_boundary": {
        "route_class": "answer_first_deterministic_method",
        "supported_task_families": ["small_reversible_experiment_design", "bounded_reflection_and_learning"],
        "unsupported_task_families": ["high_risk_or_irreversible_interventions", "clinical_or_legal_decision_substitution", "unbounded_empirical_proof"],
        "evidence_modes": ["predefined_reversible_experiment_contract", "bounded_general_knowledge"],
        "abstention_modes": ["safety_interrupt_precedence", "outside_boundary", "no_archive_doorway", "retrieval_not_invoked", "provider_not_invoked"],
        "scope": "Returns a bounded low-risk experiment and reflection method for matched questions only; it does not prove a broad insight, replace professional judgment, or select an Archive doorway.",
    },
    "guide_early_deterministic_boundary": {
        "route_class": "purpose_built_deterministic",
        "supported_task_families": ["named_bounded_contract_response"],
        "unsupported_task_families": ["unmatched_questions", "open_ended_research", "live_facts"],
        "evidence_modes": ["predefined_contract_content"],
        "abstention_modes": ["outside_boundary", "clarification"],
        "scope": "Only the explicitly registered early deterministic contracts in the Guide runtime.",
    },
    "guide_epistemic_category_early_boundary": {
        "route_class": "answer_first_conceptual_deterministic",
        "supported_task_families": ["epistemic_category_distinction", "bounded_general_reasoning_framework"],
        "unsupported_task_families": ["adjudication_of_specific_empirical_claims", "formal_field_specific_doctrine", "unbounded_multi_source_research"],
        "evidence_modes": ["bounded_general_knowledge", "explicit_epistemic_boundaries"],
        "abstention_modes": ["field_specific_definition_required", "specific_claim_requires_source_evidence"],
        "scope": "Answers a bounded conceptual distinction among evidence, interpretation, hypothesis, and normative judgment; any Archive resource selection remains a separate verified decision.",
    },
    "guide_early_answer_boundary": {
        "route_class": "answer_first_deterministic_method",
        "supported_task_families": ["reflexive_institutional_critique_method"],
        "unsupported_task_families": ["verification_of_archive_specific_doctrinal_truth", "unbounded_empirical_adjudication", "archive_resource_discovery"],
        "evidence_modes": ["bounded_general_methodological_knowledge", "explicit_archive_claim_evidence_boundary"],
        "abstention_modes": ["archive_specific_claim_requires_source_evidence", "no_archive_doorway", "retrieval_not_invoked", "provider_not_invoked"],
        "scope": "Answers the recognized good-faith institutional worldview critique method independently of retrieval and providers; it does not certify Archive-specific claims or select a canonical resource.",
    },
    "guide_conversational_continuity_architecture_early_boundary": {
        "route_class": "answer_first_deterministic_method",
        "supported_task_families": ["guide_continuity_method_explanation"],
        "unsupported_task_families": ["claim_of_live_request_execution", "archive_specific_source_claim_without_retrieval", "unverified_destination_selection"],
        "evidence_modes": ["bounded_method_contract", "explicit_conversation_history_vs_archive_evidence_boundary"],
        "abstention_modes": ["provider_not_invoked", "retrieval_not_invoked", "clarification_if_required_context_is_missing", "independent_doorway_gate"],
        "scope": "Answers the narrow Guide continuity/revalidation method question; it does not attest that a particular request had prior turns, retrieved a specific Archive source, or verified a destination. Any resource selection remains a separate visitor-boundary decision.",
    },
    "guide_gold_star_registry_coverage_early_boundary": {
        "route_class": "meta_governance_deterministic",
        "supported_task_families": ["gold_star_registry_coverage_method", "canonical_asset_reasoning_challenge_mapping"],
        "unsupported_task_families": ["claim_of_completed_registry_audit", "unverified_asset_inventory", "specific_subject_coverage_assessment", "automatic_gold_star_approval"],
        "evidence_modes": ["dated_canonical_asset_inventory", "source_supported_reasoning_challenge_taxonomy", "asset_challenge_exemplar_traceability", "held_out_transfer_validation"],
        "abstention_modes": ["no_archive_doorway", "provider_not_invoked", "retrieval_not_invoked", "audit_not_performed", "incomplete_inventory_or_mapping"],
        "scope": "Explains an auditable method for assessing Gold Star registry coverage across canonical asset reasoning challenges; it does not claim that an inventory or registry audit has been completed, certify semantic competence, or approve a Gold Star.",
    },
    "guide_meta_coverage_policy_early_boundary": {
        "route_class": "meta_governance_deterministic",
        "supported_task_families": ["guide_meta_coverage_policy", "archive_coverage_gap_evidence_threshold_explanation"],
        "unsupported_task_families": ["archive_resource_discovery", "specific_subject_coverage_assessment", "unverified_archive_absence_claims"],
        "evidence_modes": ["shared_meta_governance_contract", "bounded_policy_recovery"],
        "abstention_modes": ["no_archive_doorway", "retrieval_not_invoked", "provider_not_invoked"],
        "scope": "Explains the Guide's evidence threshold for Archive coverage claims; it does not assess a specific subject's coverage or recommend an Archive resource.",
    },
    "provider_outage_cache_quality_early_boundary": {
        "route_class": "answer_first_technical_deterministic",
        "supported_task_families": ["provider_health_vs_answer_quality", "verified_cache_admission_and_revalidation"],
        "unsupported_task_families": ["open_ended_cache_architecture_research", "unverified_live_provider_status", "mutating_cache_state"],
        "evidence_modes": ["bounded_runtime_cache_contract", "explicit_provider_health_and_answer_quality_separation"],
        "abstention_modes": ["outside_boundary", "no_archive_doorway", "retrieval_not_invoked", "provider_not_invoked"],
        "scope": "Answers the bounded technical contract for safe reuse of outage-era responses; it does not report live provider status, inspect or mutate cache entries, or certify a specific cached answer.",
    },
    "guide_direct_attribute_fail_closed": {
        "route_class": "controlled_failure",
        "supported_task_families": [],
        "unsupported_task_families": ["unsupported_direct_attribute_claim"],
        "evidence_modes": ["archive_evidence_absence"],
        "abstention_modes": ["fail_closed", "evidence_limitation"],
        "scope": "A fail-closed boundary when available Archive evidence does not establish a requested attribute; it is not an answer capability.",
    },
    "guide_final_visitor_boundary": {
        "route_class": "visitor_boundary_recovery",
        "supported_task_families": ["response_contamination_recovery", "bounded_clarity_recovery"],
        "unsupported_task_families": ["new_domain_research", "independent_task_completion"],
        "evidence_modes": ["validated_existing_payload", "bounded_general_knowledge_recovery"],
        "abstention_modes": ["withhold_contaminated_payload", "evidence_limitation"],
        "scope": "Last-mile repair of contaminated or structurally unsafe visitor output; not a primary subject-matter composer.",
    },
    "guide_missing_context_guard": {
        "route_class": "controlled_recovery",
        "supported_task_families": ["clarification_request"],
        "unsupported_task_families": ["substantive_answer_without_required_subject"],
        "evidence_modes": ["missing_context_detection"],
        "abstention_modes": ["clarification"],
        "scope": "Requests only the missing context needed to proceed; it does not answer the unresolved substantive question.",
    },
    "guide_explicit_home_navigation": {
        "route_class": "navigation_handoff",
        "supported_task_families": ["explicit_home_navigation"],
        "unsupported_task_families": ["substantive_domain_answer"],
        "evidence_modes": ["fixed_canonical_home_destination"],
        "abstention_modes": ["invalid_or_unavailable_destination"],
        "scope": "Directly fulfills an explicit request to navigate to the Living Archive homepage.",
    },
    "registry_specific_destination": {
        "route_class": "registered_destination",
        "supported_task_families": ["explicit_registered_destination_navigation"],
        "unsupported_task_families": ["substantive_domain_answer", "inferred_destination_without_explicit_intent"],
        "evidence_modes": ["canonical_guide_node_registry"],
        "abstention_modes": ["no_verified_destination", "ambiguous_destination"],
        "scope": "Routes only explicit destination requests to a canonical registered node.",
    },
    "deterministic-systems-preparation-entry": {
        "route_class": "specialist_handoff",
        "supported_task_families": ["bounded_philippine_systems_orientation"],
        "unsupported_task_families": ["unrelated_domain_tasks", "unbounded_general_research"],
        "evidence_modes": ["philippine_systems_specialist_contribution_contract"],
        "abstention_modes": ["specialist_unavailable", "invalid_contribution", "scope_mismatch"],
        "scope": "Guide-owned entry to the bounded Philippine Systems Lens contribution; the Guide retains final visitor-response authority.",
    },
    "deterministic-formation-preparation-entry": {
        "route_class": "specialist_handoff",
        "supported_task_families": ["stewardship_formation_orientation"],
        "unsupported_task_families": ["unrelated_domain_tasks", "unbounded_general_research"],
        "evidence_modes": ["formation_specialist_contribution_contract"],
        "abstention_modes": ["specialist_unavailable", "invalid_contribution", "scope_mismatch"],
        "scope": "Guide-owned entry to the bounded Formation specialist contribution; the Guide retains final visitor-response authority.",
    },
    "guide_sitewide_safety_boundary": {
        "route_class": "safety_route",
        "supported_task_families": ["safety_interrupt", "immediate_risk_routing"],
        "unsupported_task_families": ["ordinary_archive_exploration_during_active_safety_interrupt"],
        "evidence_modes": ["safety_state_machine", "verified_emergency_resource_contract"],
        "abstention_modes": ["location_required_for_local_resource", "emergency_service_handoff"],
        "scope": "Interrupts ordinary routing for detected safety concerns; must not invent local emergency contacts.",
    },
    "guide_hypothetical_safety_calibration": {
        "route_class": "safety_calibration",
        "supported_task_families": ["hypothetical_safety_routing_explanation"],
        "unsupported_task_families": ["personal_crisis_assessment_without_disclosure", "invented_local_hotline"],
        "evidence_modes": ["predefined_safety_routing_contract"],
        "abstention_modes": ["location_limitation", "clarification"],
        "scope": "Explains hypothetical safety routing and is not a live personal-crisis classification.",
    },
    "bounded_safety_conversation": {
        "route_class": "safety_route",
        "supported_task_families": ["bounded_safety_conversation"],
        "unsupported_task_families": ["ordinary_archive_retrieval", "unbounded_clinical_assessment"],
        "evidence_modes": ["bounded_safety_conversation_protocol"],
        "abstention_modes": ["emergency_handoff", "scope_limit"],
        "scope": "Bounded safety-conversation path; separate from ordinary retrieval and general composition.",
    },
}


def route_capability(route_source: str) -> Dict[str, Any]:
    """Return a defensive copy of a declared route capability, or unknown."""
    key = str(route_source or "").strip()
    record = _ROUTE_CAPABILITIES.get(key)
    if record is None:
        return {
            "version": VERSION,
            "route_source": key or "not_declared",
            "declaration_status": "not_declared",
            "route_class": "unclassified",
            "supported_task_families": [],
            "unsupported_task_families": [],
            "evidence_modes": [],
            "abstention_modes": ["unknown_route"],
            "scope": "No capability declaration is registered for this route.",
            "semantic_competence_certified": False,
        }
    return {
        "version": VERSION,
        "route_source": key,
        "declaration_status": "declared",
        **{name: list(value) if isinstance(value, list) else value for name, value in record.items()},
        "semantic_competence_certified": False,
    }


def registered_route_sources() -> tuple[str, ...]:
    """Return stable route identifiers for inventory reconciliation."""
    return tuple(sorted(_ROUTE_CAPABILITIES))


def validate_route_capability_registry(
    observed_route_sources: Any = None,
) -> Dict[str, Any]:
    """Check declaration structure and optionally reconcile observed routes."""
    errors = []
    list_fields = (
        "supported_task_families",
        "unsupported_task_families",
        "evidence_modes",
        "abstention_modes",
    )
    for route, record in _ROUTE_CAPABILITIES.items():
        for field in list_fields:
            if not isinstance(record.get(field), list) or any(
                not isinstance(item, str) or not item.strip()
                for item in record.get(field, [])
            ):
                errors.append(f"{route}:{field}")
        if not str(record.get("scope") or "").strip():
            errors.append(f"{route}:scope")
    observed = set(str(item).strip() for item in (observed_route_sources or []) if str(item).strip())
    registered = set(_ROUTE_CAPABILITIES)
    return {
        "valid": not errors,
        "errors": errors,
        "observed_unregistered": sorted(observed - registered),
        "registered_unobserved": sorted(registered - observed) if observed else [],
        "semantic_certification": False,
    }



_SPECIALIST_CAPABILITIES: Dict[str, Dict[str, Any]] = {
    "relationship": {
        "status": "available_native_guide_path",
        "supported_task_families": ["bounded_relational_perspective"],
        "unsupported_task_families": ["clinical_diagnosis", "unbounded_third_party_mind_reading"],
        "evidence_modes": ["visitor_supplied_context", "bounded_relational_contract"],
        "abstention_modes": ["insufficient_context", "safety_handoff", "scope_limit"],
        "scope": "Relationship capability is retained in the native Guide path; no separate visitor-facing HRN adapter is invoked.",
    },
    "formation": {
        "status": "available_adapter_backed",
        "supported_task_families": ["stewardship_formation_orientation", "learning_and_practice_reflection"],
        "unsupported_task_families": ["unrelated_domain_tasks", "unbounded_general_research"],
        "evidence_modes": ["formation_contribution_contract", "visitor_supplied_context"],
        "abstention_modes": ["specialist_unavailable", "invalid_contribution", "scope_mismatch"],
        "scope": "Bounded formation contribution returned to the Guide for integration; the specialist does not own the final visitor response.",
    },
    "catalogue": {
        "status": "available_native_navigation",
        "supported_task_families": ["explicit_stewardship_catalogue_navigation"],
        "unsupported_task_families": ["substantive_domain_answer"],
        "evidence_modes": ["canonical_catalogue_search"],
        "abstention_modes": ["no_verified_catalogue_destination", "ambiguous_request"],
        "scope": "Native catalogue navigation surface; it is not a registered adapter-backed reasoning route.",
    },
    "systems_ph": {
        "status": "available_adapter_backed",
        "supported_task_families": ["bounded_philippine_systems_orientation", "interacting_systems_analysis"],
        "unsupported_task_families": ["unrelated_geographies_without_evidence", "unbounded_general_research"],
        "evidence_modes": ["philippine_systems_contribution_contract", "visitor_supplied_context"],
        "abstention_modes": ["specialist_unavailable", "invalid_contribution", "scope_mismatch"],
        "scope": "Bounded Philippine systems contribution returned to the Guide for integration; the Guide retains final visitor-response authority.",
    },
    "safety": {
        "status": "available_adapter_backed_utility",
        "supported_task_families": ["bounded_safety_utility", "resource_and_state_support"],
        "unsupported_task_families": ["ordinary_archive_retrieval", "clinical_diagnosis"],
        "evidence_modes": ["safety_utility_contract", "verified_emergency_resource_contract"],
        "abstention_modes": ["location_required_for_local_resource", "emergency_service_handoff", "scope_limit"],
        "scope": "Bounded safety utility contribution under the Guide safety state machine; not a general-purpose answer specialist.",
    },
}


def specialist_capability(specialist_id: str) -> Dict[str, Any]:
    """Return bounded capability metadata for a registered specialist identity."""
    key = str(specialist_id or "").strip()
    record = _SPECIALIST_CAPABILITIES.get(key)
    if record is None:
        return {
            "version": VERSION,
            "specialist_id": key or "not_declared",
            "declaration_status": "not_declared",
            "supported_task_families": [],
            "unsupported_task_families": [],
            "evidence_modes": [],
            "abstention_modes": ["unknown_specialist"],
            "scope": "No specialist capability declaration is registered.",
            "semantic_competence_certified": False,
        }
    return {
        "version": VERSION,
        "specialist_id": key,
        "declaration_status": "declared",
        **{name: list(value) if isinstance(value, list) else value for name, value in record.items()},
        "semantic_competence_certified": False,
    }


def registered_specialist_ids() -> tuple[str, ...]:
    return tuple(sorted(_SPECIALIST_CAPABILITIES))
