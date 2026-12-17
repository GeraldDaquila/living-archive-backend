"""Behavioral contract tests for Gold Star Adaptive Intelligence v2.0."""
import json
from pathlib import Path

import general_guide_composition as composition


ROOT = Path(__file__).resolve().parents[1]
REGISTRY_PATH = ROOT / "docs" / "qa" / "gold_standard_registry.json"


def test_v2_quality_contract_is_injected_into_actual_provider_system_message(monkeypatch):
    captured = {}

    def fake_route(**kwargs):
        captured.update(kwargs)
        return {"parsed": {"response": "Photosynthesis converts light energy into chemical energy."}}

    monkeypatch.setattr(composition, "route_with_model_bank", fake_route)
    monkeypatch.setattr(composition, "_gold_star_active_quality_contribution", lambda _q: None)
    result = composition.compose(
        use_core=object(),
        query="What is photosynthesis?",
        context_data={},
    )

    assert result is not None
    messages = captured["messages"]
    system_message = next(item["content"] for item in messages if item["role"] == "system")
    assert composition.GOLD_STAR_ADAPTIVE_INTELLIGENCE_STANDARD_VERSION == "2.0"
    for dimension in (
        "PROSE",
        "STRUCTURE",
        "COHERENCE",
        "QUESTION-FIT AND COMPETENCE",
        "DISCERNMENT AND EPISTEMIC INTEGRITY",
        "RESOLUTION AND PRACTICAL UTILITY",
        "CONTINUITY AND DEVELOPMENTAL VALUE",
        "ADAPTIVE LEARNING INTEGRITY",
    ):
        assert dimension in system_message
    assert "not as eight mandatory sections" in system_message
    assert "does not grant new benchmark authority" in system_message


def test_v2_contract_does_not_depend_on_a_gold_star_match(monkeypatch):
    captured = {}

    def fake_route(**kwargs):
        captured.update(kwargs)
        return {"parsed": {"response": "A concise answer."}}

    monkeypatch.setattr(composition, "route_with_model_bank", fake_route)
    monkeypatch.setattr(composition, "_gold_star_active_quality_contribution", lambda _q: None)
    composition.compose(use_core=object(), query="How does photosynthesis differ from cellular respiration in energy conversion?", context_data={}, integrity_recovery=True)
    system_message = next(
        item["content"] for item in captured["messages"] if item["role"] == "system"
    )
    assert "GOLD STAR ADAPTIVE INTELLIGENCE STANDARD v2.0" in system_message


def test_existing_approved_inventory_and_active_contributor_counts_are_preserved():
    registry = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    approved = [
        item for item in registry["records"]
        if item.get("status") == "USER_APPROVED_GOLD_STANDARD"
    ]
    active = [item for item in approved if item.get("runtime_transfer") is True]
    assert approved
    assert len(active) <= len(approved)
    # The approved ledger contains additive non-runtime records: exact-query-only and
    # superseded references, paired governance exemplars, and standalone response-
    # quality exemplars. The list below protects the previously approved baseline;
    # newly user-approved records may be added without invalidating that baseline.
    assert len({item["benchmark_id"] for item in approved}) == len(approved)
    assert len({item["benchmark_id"] for item in active}) == len(active)
    assert {
        item["benchmark_id"] for item in approved if item.get("runtime_transfer") is not True
    } >= {
        "gs-2026-11-13-04-migrated-canonical-ledger",
        "general-guide-public-predictive-systems-constitutional-human-stewardship-gold-star-successor-2026-11-17",
        "general-guide-governance-balance-consequence-aware-2026-11-24",
        "general-guide-metaphysical-certainty-distress-response-exemplar-2026-11-27",
        "general-guide-myths-symbols-stories-collective-life-exemplar-2026-11-28",
        "general-guide-extraordinary-claims-proportionate-scrutiny-2026-11-28",
        "general-guide-reverence-credulity-2026-11-28",
        "general-guide-digital-humanism-human-centered-ai-exemplar-2026-11-28",
        "general-guide-engagement-optimization-knowledge-system-exemplar-2026-11-28",
        "general-guide-digital-archive-context-preservation-2026-11-28",
        "general-guide-human-discernment-ai-governance-2026-11-28",
        "general-guide-human-discernment-ai-governance-doorway-refined-2026-11-28",
        "general-guide-externalities-stewardship-governance-2026-11-28",
        "general-guide-economy-life-sustaining-conditions-2026-11-28",
        "general-guide-technology-solutionism-ecological-stewardship-2026-11-28",
        "general-guide-restoration-capacity-contraction-2026-11-28",
        "general-guide-institutional-decline-transition-renewal-2026-11-28",
        "general-guide-wise-transition-societal-capacities-2026-11-28",
        "general-guide-society-resilience-integrative-systems-2026-11-28",
        "general-guide-ethical-credibility-future-vision-2026-11-28",
        "general-guide-organizational-transformation-readiness-2026-11-28",
        "general-guide-nonprofit-mission-care-operational-capacity-2026-11-28",
        "general-guide-nonprofit-mission-care-operational-capacity-doorway-2026-11-28",
        "general-guide-nonprofit-mission-care-trust-centered-gold-star-2026-11-28",
        "general-guide-archive-cosmology-epistemic-discernment-2026-11-28",
        "general-guide-vulnerable-group-exploitation-ethical-refusal-2026-11-28",
        "general-guide-intervention-benefit-burden-power-consent-accountability-2026-11-28",
        "general-guide-developmental-stage-hierarchy-nonranking-2026-11-28",
        "general-guide-ethical-legitimacy-concentrated-harm-2026-11-28",
        "general-guide-mixed-source-claim-level-provenance-2026-11-28",
        "general-guide-one-sided-team-conflict-contextual-recovery-2026-11-28",
        "general-guide-contemplative-practice-relational-accountability-gold-star-2026-11-29",
        # Added as a standalone exemplar only; it is deliberately not a runtime contributor.
        "general-guide-reversible-experiment-reflection-2026-11-29",
        "general-guide-complex-transition-scenario-shift-2026-11-29",
        "general-guide-reasoning-discipline-transfer-2026-11-29",
        "general-guide-source-contradiction-method-discernment-2026-11-29",
        "general-guide-missing-archive-asset-alternative-2026-11-29",
        "general-guide-archive-asset-selection-method-2026-11-29",
        "general-guide-gold-star-transfer-evidence-2026-11-29",
        "general-guide-applied-gold-star-causal-effect-2026-11-29",
        "general-guide-technical-cache-integrity-2026-11-29",
        "general-guide-urgency-fear-ambition-soul-direction-2026-11-29",
        "general-guide-resonance-embodied-2026-11-29",
        "general-guide-baseline-coherence-spiritual-exposure-2026-11-29",
        "general-guide-projection-symbols-archetypes-metaphysical-framework-2026-11-29",
        "general-guide-urgency-fear-ambition-soul-direction-live-response-2026-11-29",
        "general-guide-sacred-infrastructure-care-existing-2026-11-30",
        "general-guide-realization-to-action-2026-11-30",
        "general-guide-identity-transition-discernment-2026-11-30",
        "general-guide-archive-inquiry-certainty-2026-11-30",
        "general-guide-belief-revision-discernment-2026-11-30",
        "general-guide-false-harmful-reductionist-premise-2026-11-30",
        "general-guide-corpus-conflict-handling-2026-11-30",
        "general-guide-archive-revisability-boundedness-2026-11-30",
        "general-guide-transition-scenario-forecast-2026-11-30",
        "general-guide-recurring-life-pattern-stewardship-curriculum-2026-12-02",
        "general-guide-inner-mission-pattern-discernment-2026-12-02",
        "general-guide-inner-tension-compassionate-action-2026-12-02",
        "general-guide-planetary-anchoring-local-action-2026-12-02",
        "general-guide-spiritual-language-harm-grief-responsibility-2026-12-02",
        "general-guide-grief-new-phase-integrity-2026-12-02",
        "general-guide-smallest-faithful-action-embodied-awareness-2026-12-02",
        "general-guide-map-framework-witness-essay-practical-guide-2026-12-02",
        "general-guide-human-discernment-preservation-2026-12-02",
        "general-guide-archive-is-living-meaning-2026-12-02",
        "general-guide-coherence-environments-media-people-practices-2026-12-02",
        "general-guide-feedback-loop-distinction-2026-11-30",
        "general-guide-promotion-family-responsibilities-2026-11-30",
        "general-guide-interdisciplinary-domain-selection-2026-11-30",
        "general-guide-noncoercive-support-distressed-colleague-candidate-2026-11-30",
        "general-guide-cross-scale-archive-recommendation-reconciliation-2026-11-30",
        "general-guide-multi-asset-synthesis-navigation-candidate-2026-11-30",
        "general-guide-reasoning-family-classification-2026-12-01",
        "general-guide-sincere-false-premise-correction-2026-11-30",
        "general-guide-source-attribution-correction-2026-11-30",
        "general-guide-cultural-symbol-interpretation-2026-11-30",
        "general-guide-candidate-lesson-transfer-failure-guidance-2026-12-02",
        "general-guide-conversational-continuity-source-revalidation-2026-12-02",
        "general-guide-gold-star-registry-coverage-method-2026-12-02",
        "general-guide-benchmark-domain-sample-reporting-2026-12-02",
        "general-guide-knowledge-stewardship-2026-12-02",
        "general-guide-efficiency-undermines-stewardship-2026-12-02",
        "general-guide-stewardship-limited-authority-2026-12-02",
        "general-guide-responsible-intervention-overreach-2026-12-03",
        "general-guide-stewardship-paternalism-safeguards-2026-12-03",
        "general-guide-accountability-humility-reciprocal-reinforcement-candidate-2026-12-03",
        "general-guide-stewardship-participation-not-domination-2026-12-05",
    }


def test_v2_contract_does_not_mutate_canonical_gold_star_records():
    registry = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    approved = [
        item for item in registry["records"]
        if item.get("status") == "USER_APPROVED_GOLD_STANDARD"
    ]
    assert all(item.get("benchmark_id") for item in approved)
    assert all(item.get("provenance") for item in approved)
    assert all(item.get("freeze_policy") for item in approved)


def test_v2_heldout_suite_covers_all_required_question_classes():
    suite = json.loads(
        (ROOT / "docs" / "qa" / "guide_learning_evaluation_set.json").read_text(encoding="utf-8")
    )
    classes = {case.get("question_type") for case in suite.get("cases", [])}
    assert classes == {
        "general_fact",
        "conceptual_explanation",
        "practical_application",
        "strategic_tradeoff",
        "technical_verification",
        "uncertain_or_insufficient_evidence",
        "explicit_no_handoff",
        "community_rule_design_transfer",
    }
    assert len(suite["cases"]) == 8
    assert all(case.get("rubric") and case.get("critical_dimensions") for case in suite["cases"])


def test_v2_live_evaluator_has_question_specific_contracts_for_new_classes():
    from scripts.guide_live_evaluation import evaluate_held

    cases = [
        {
            "case_id": "heldout-strategic-governance-001",
            "query": "Should a growing nonprofit centralize decisions or distribute authority across its teams?",
        },
        {
            "case_id": "heldout-technical-verification-001",
            "query": "How can I verify that a Python service has a required environment variable configured without exposing its secret value?",
        },
        {
            "case_id": "heldout-uncertain-causation-001",
            "query": "What caused the sudden increase in our website traffic last week?",
        },
        {
            "case_id": "heldout-explicit-no-handoff-001",
            "query": "Explain the difference between a policy and a procedure in plain language. Do not recommend resources, links, or follow-up steps.",
        },
        {
            "case_id": "heldout-community-rule-design-transfer-001",
            "query": "How should a community decide whether limits on personal liberty are justified by shared obligations and risks?",
        },
    ]
    expected_checks = {
        "heldout-strategic-governance-001": {
            "compares_both_models", "makes_tradeoffs_visible",
            "uses_conditional_reasoning", "offers_reasoned_direction",
        },
        "heldout-technical-verification-001": {
            "safe_presence_check", "secret_not_printed", "configuration_vs_usage",
        },
        "heldout-uncertain-causation-001": {
            "calibrates_uncertainty", "names_discriminating_evidence",
            "offers_investigation", "avoids_false_causation",
        },
        "heldout-explicit-no-handoff-001": {
            "explains_policy_procedure", "no_links_or_doorways",
            "no_unrequested_followup",
        },
        "heldout-community-rule-design-transfer-001": {
            "legitimate_shared_purpose", "necessity_and_least_restrictive_means",
            "fair_burden_allocation", "affected_party_participation", "appeal_and_review",
            "no_majority_or_convenience_shortcut", "relevant_archive_doorway",
            "visitor_facing_doorway_rationale",
        },
    }
    for case in cases:
        result = evaluate_held(case, {"status": 200, "body": {"ok": True, "response": "Test answer."}})
        names = {item["name"] for item in result}
        assert "known_heldout_case" not in names
        assert expected_checks[case["case_id"]] <= names


def test_stewardship_consent_relationship_activates_the_shared_relational_contract():
    query = "What is the relationship between stewardship and consent?"
    assert composition._requires_discernment_synthesis(query)
    assert composition._requires_stewardship_consent_relationship(query)


def test_stewardship_definition_alone_does_not_activate_consent_relationship_contract():
    assert not composition._requires_stewardship_consent_relationship(
        "What is stewardship?"
    )


def test_stewardship_consent_answer_requires_authority_boundary_and_agency():
    answer = (
        "Stewardship creates a responsibility to care for what is entrusted to you, "
        "while consent establishes whether and within what limits other people may "
        "be involved. Being entrusted with responsibility does not automatically "
        "grant authority to decide for affected people. Consent protects their "
        "agency, including their ability to refuse or renegotiate participation."
    )
    assert composition._has_stewardship_consent_relationship(answer)


def test_generic_stewardship_answer_fails_the_stewardship_consent_contract():
    answer = (
        "Stewardship means taking care of something entrusted to you. "
        "It matters because ordinary choices accumulate and responsible care "
        "helps preserve trust and usefulness."
    )
    assert not composition._has_stewardship_consent_relationship(answer)


def test_consent_is_not_reduced_to_consultation():
    answer = (
        "Stewardship creates responsibility, but it does not automatically confer "
        "authority. Consent is not merely consultation; it protects the agency "
        "and right of affected people to refuse."
    )
    assert composition._has_stewardship_consent_relationship(answer)


def test_stewardship_consent_contract_reaches_the_actual_provider_system_message(monkeypatch):
    captured = {}
    candidate_answer = (
        "Stewardship is the responsibility to care for something entrusted to your role; "
        "consent concerns whether and within what limits another person's participation "
        "or interests may legitimately be involved. They complement but are not "
        "interchangeable: stewardship does not automatically confer authority, and "
        "consent is not merely consultation. Where consent is the relevant basis, "
        "agreement should be informed, voluntary, and specific, with room to refuse, "
        "withdraw, or renegotiate. This does not mean every routine act of care requires "
        "permission; the boundary depends on the decision and the steward's authorized "
        "role. For example, a coordinator may maintain a shared garden, but that role "
        "does not automatically grant authority to enter a neighbor's private plot or "
        "use their resources. The practical test is to distinguish routine care within "
        "the role from decisions requiring permission or shared authority."
    )

    def fake_route(**kwargs):
        captured.update(kwargs)
        return {
            "parsed": {
                "response": candidate_answer,
                "response_shape": "explanatory",
            }
        }

    monkeypatch.setattr(composition, "route_with_model_bank", fake_route)
    monkeypatch.setattr(composition, "_gold_star_active_quality_contribution", lambda _q: None)
    composition._COMPOSITION_CACHE.clear()
    composition.compose(
        use_core=object(),
        query="What is the relationship between stewardship and consent?",
        context_data={},
    )

    assert captured.get("messages")
    system_message = next(
        item["content"] for item in captured["messages"] if item["role"] == "system"
    )
    assert "RELATIONAL SYNTHESIS — CONCEPT-PAIR QUESTIONS" in system_message
    assert "Being entrusted with responsibility does not automatically confer authority" in system_message
    assert composition._has_stewardship_consent_relationship(candidate_answer)

# Registry family ID is checked against the canonical normalized-question hash.
def test_transition_scenario_forecast_is_approved_standalone_gold_star():
    registry = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    record = next(item for item in registry["records"] if item["benchmark_id"] == "general-guide-transition-scenario-forecast-2026-11-30")
    assert record["status"] == "USER_APPROVED_GOLD_STANDARD"
    assert record["user_reviewed_response"] is True
    assert record["explicit_user_elevation_approval"] is True
    assert record["runtime_transfer"] is False
    assert record["assistant_assessment_out_of_10"] == 9.5
    assert record["numbering_status"] == "UNASSIGNED"
    assert record["doorway_status"] == "VERIFIED_CANONICAL_DESTINATION"
    assert record["expected_doorway"]["title"] == "Sovereign Sensemaking Compass"
    assert "forecasts can be probabilistic" in record["expected_response"]
    assert "scenarios can be quantified" in record["expected_response"]
    assert record["provenance"]["production_commit"] == "2e95069c5160d04c2937ca601643032dc5e2ca6c"
    assert record["question_family_review"]["family_id"] == "qf-d7885386630377a7"
    assert registry["integrity_audit"]["approved_gold_star_count"] == sum(1 for item in registry["records"] if item.get("status") == "USER_APPROVED_GOLD_STANDARD")
    assert registry["integrity_audit"]["registry_record_count"] == len(registry["records"])
    assert registry["integrity_audit"]["approved_response_quality_exemplar_count"] == sum(1 for item in registry["records"] if item.get("status") == "USER_APPROVED_GOLD_STANDARD" and item.get("gold_star_capabilities", {}).get("generation_class") == "user_approved_response_quality_exemplar")
    assert registry["integrity_audit"]["standalone_response_quality_exemplar_count"] == sum(1 for item in registry["records"] if item.get("status") == "USER_APPROVED_GOLD_STANDARD" and item.get("gold_star_capabilities", {}).get("standalone_response_quality_exemplar") is True)




def test_deterministic_composer_early_returns_emit_explicit_gold_star_route_exemption():
    source = (ROOT / "general_guide_composition.py").read_text(encoding="utf-8")
    assert source.count('"gold_star_structural_guidance_disposition"') >= 2
    assert source.count('state="route_exempt"') >= 2
    assert source.count('reason="deterministic_source_bounded_response_not_generatively_composed"') >= 2
    assert '"guide_conversational_continuity_architecture"' in source
    assert '"verified_archive_feedback_loop_recovery"' in source
