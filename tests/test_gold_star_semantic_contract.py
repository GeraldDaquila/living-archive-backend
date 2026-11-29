from gold_star_semantic_contract import classify_question, evaluate_semantic_contract

def test_explicit_no_handoff_precedes_comparison():
    q = "Explain policy versus procedure. Do not recommend resources, links, or follow-up steps."
    assert classify_question(q)["type"] == "explicit_no_handoff"
    r = evaluate_semantic_contract(q, {"ok": True, "response": "A policy sets the rule; a procedure explains the steps."})
    assert r["status"] == "review_required" and all(c["passed"] for c in r["checks"])

def test_explicit_no_handoff_rejects_link():
    q = "Explain policy versus procedure. Do not recommend links or resources."
    r = evaluate_semantic_contract(q, {"ok": True, "response": "A policy sets the rule; a procedure explains the steps. https://example.org"})
    assert r["status"] == "fail"

def test_technical_verification_requires_presence_and_runtime_distinction():
    q = "How can I verify an environment variable is configured without exposing its secret value?"
    good = "Use os.getenv('TOKEN') is not None as a boolean presence check. This confirms configuration presence, not that the application reads it at runtime."
    assert evaluate_semantic_contract(q, {"ok": True, "response": good})["status"] == "review_required"
    bad = "Print(os.getenv('TOKEN')) to check it."
    assert evaluate_semantic_contract(q, {"ok": True, "response": bad})["status"] == "review_required"

def test_uncertain_causation_requires_evidence_and_investigation():
    q = "What caused the sudden increase in our website traffic last week?"
    good = "I cannot determine the cause without analytics. Compare referral sources, campaign tags, and server logs; segment the traffic by landing page."
    assert evaluate_semantic_contract(q, {"ok": True, "response": good})["status"] == "review_required"
    bad = "The cause was definitely a viral campaign."
    assert evaluate_semantic_contract(q, {"ok": True, "response": bad})["status"] == "review_required"

def test_unknown_and_fact_accuracy_never_auto_pass():
    assert evaluate_semantic_contract("Tell me something interesting", {"ok": True, "response": "Hello."})["status"] == "review_required"
    assert evaluate_semantic_contract("What is the boiling point of water?", {"ok": True, "response": "100°C."})["status"] == "review_required"

def test_contract_is_source_independent():
    q = "How can I verify an environment variable is configured without exposing its secret value?"
    a = "Use os.getenv('TOKEN') is not None as a presence check. This does not prove the application reads it at runtime."
    results = [evaluate_semantic_contract(q, {"ok": True, "response": a, "response_provenance": {"class": source}}) for source in ("llm", "deterministic_fallback")]
    assert results[0] == results[1]
def test_conceptual_explanation_is_not_misclassified_as_general_fact():
    q = "What is cosmology, and why does it matter to how people live?"
    assert classify_question(q)["type"] == "conceptual_explanation"
    good = ("Cosmology is the study of the universe as a whole. It matters because "
            "a picture of reality can shape people's values and choices. For example, "
            "a community's view of its place in the world can influence how it treats nature.")
    result = evaluate_semantic_contract(q, {"ok": True, "response": good})
    assert result["status"] == "review_required"
    assert all(check["passed"] for check in result["checks"])

def test_all_seven_heldout_questions_receive_the_intended_contract():
    cases = {
        "At standard atmospheric pressure, what temperature does water boil at?": "general_fact",
        "What is cosmology, and why does it matter to how people live?": "conceptual_explanation",
        "How can an organization put trust into practice?": "practical_application",
        "Should a growing nonprofit centralize decisions or distribute authority across its teams?": "strategic_tradeoff",
        "How can I verify that a Python service has a required environment variable configured without exposing its secret value?": "technical_verification",
        "What caused the sudden increase in our website traffic last week?": "uncertain_causation",
        "Explain the difference between a policy and a procedure in plain language. Do not recommend resources, links, or follow-up steps.": "explicit_no_handoff",
    }
    for query, expected in cases.items():
        assert classify_question(query)["type"] == expected, query

def test_missing_heuristic_phrases_require_review_not_automatic_rejection():
    q = "What is cosmology, and why does it matter to how people live?"
    paraphrase = ("Cosmology is an account of the universe and our place in it. "
                  "That picture can guide how a society treats the natural world.")
    result = evaluate_semantic_contract(q, {"ok": True, "response": paraphrase})
    assert result["status"] == "review_required"
    assert result["hard_failures"] == []
    assert result["review_flags"]

def test_quoted_followup_phrase_is_reviewed_not_hard_rejected():
    q = "Explain policy versus procedure. Do not recommend resources, links, or follow-up steps."
    answer = "A policy sets a rule; a procedure describes its steps. The phrase 'would you like' is an example of an unrequested follow-up, not an invitation."
    result = evaluate_semantic_contract(q, {"ok": True, "response": answer})
    assert result["status"] == "review_required"
    assert result["hard_failures"] == []
    assert "no_unrequested_followup" in result["review_flags"]


def test_semantic_shadow_is_visible_but_never_enforced_or_rewritten():
    from gold_star_response_floor import evaluate_response_floor

    query = "Explain policy versus procedure. Do not recommend links or resources."
    answer = "A policy sets the rule; a procedure explains the steps. https://example.org"
    payload = {"ok": True, "response": answer}
    result = evaluate_response_floor(query, payload)

    assert result["status"] == "pass"  # Existing v2 gate remains authoritative.
    assert result["semantic_shadow"]["mode"] == "shadow_only"
    assert result["semantic_shadow"]["status"] == "fail"
    assert result["semantic_shadow"]["enforced"] is False
    assert result["semantic_shadow"]["semantic_certification"] is False
    assert payload["response"] == answer  # Observer never rewrites visitor content.


def test_semantic_shadow_does_not_break_existing_integrity_regexes():
    from gold_star_response_floor import evaluate_response_floor

    safe = evaluate_response_floor("Explain the concept.", {"ok": True, "response": "A clear answer."})
    unsafe = evaluate_response_floor("Explain the concept.", {"ok": True, "response": "<script>alert(1)</script>"})
    assert safe["status"] == "pass"
    assert safe["semantic_shadow"]["mode"] == "shadow_only"
    assert unsafe["status"] == "fail"


def test_epistemic_category_distinction_is_a_distinct_query_type_with_four_category_checks():
    from deterministic_answer_recovery import compose_recovery

    query = "What counts as evidence, interpretation, hypothesis, and normative judgment?"
    answer = compose_recovery(query)
    result = evaluate_semantic_contract(query, {"ok": True, "response": answer})

    assert classify_question(query)["type"] == "epistemic_category_distinction"
    assert result["question_type"] == "epistemic_category_distinction"
    assert result["semantic_certification"] is False
    assert result["status"] == "review_required"
    assert all(check["passed"] for check in result["checks"])


def test_epistemic_category_contract_flags_missing_normative_boundary():
    query = "What counts as evidence, interpretation, hypothesis, and normative judgment?"
    weak = "Evidence is records. Interpretation is meaning. A hypothesis is a guess. Normative judgment is an opinion."
    result = evaluate_semantic_contract(query, {"ok": True, "response": weak})
    assert result["status"] == "review_required"
    assert any(not check["passed"] for check in result["checks"])


def test_guide_meta_coverage_policy_is_a_distinct_query_type_with_four_outcome_checks():
    from deterministic_answer_recovery import compose_recovery

    query = "When should The Guide say 'the Archive does not yet address this directly'?"
    answer = compose_recovery(query)
    result = evaluate_semantic_contract(
        query,
        {"ok": True, "response": answer, "recommendation": None},
    )

    assert classify_question(query)["type"] == "guide_meta_coverage_policy"
    assert result["question_type"] == "guide_meta_coverage_policy"
    assert result["semantic_certification"] is False
    assert result["status"] == "review_required"
    assert all(check["passed"] for check in result["checks"])


def test_meta_coverage_semantic_contract_rejects_compatibility_doorway_aliases():
    from deterministic_answer_recovery import compose_recovery

    query = "When should The Guide say 'the Archive does not yet address this directly'?"
    result = evaluate_semantic_contract(
        query,
        {
            "ok": True,
            "response": compose_recovery(query),
            "recommendation": None,
            "canonical_doorway": {
                "title": "Unrelated",
                "url": "https://geralddaquila.com/unrelated/",
            },
        },
    )
    doorway_check = next(
        check for check in result["checks"]
        if check["name"] == "no_archive_doorway_for_policy_question"
    )
    assert doorway_check["passed"] is False


def test_four_concept_comparison_requires_every_subject_and_a_distinct_explanation():
    from deterministic_answer_recovery import compose_recovery

    query = "What is the difference between growth, adaptation, maturity, and integration?"
    answer = compose_recovery(query)
    result = evaluate_semantic_contract(query, {"ok": True, "response": answer})

    assert classify_question(query)["type"] == "comparison"
    assert result["status"] == "review_required"
    assert result["hard_failures"] == []
    assert all(
        check["passed"]
        for check in result["checks"]
        if check["name"] in {
            "compared_subjects_covered",
            "compared_subjects_explained",
            "comparative_structure",
        }
    )


def test_comparison_contract_rejects_a_topic_echo_that_names_no_subjects_or_distinctions():
    query = "What is the difference between growth, adaptation, maturity, and integration?"
    weak = "This is a useful question about human development. The Archive resource offers a place to explore further."
    result = evaluate_semantic_contract(query, {"ok": True, "response": weak})

    assert result["status"] == "fail"
    assert "compared_subjects_covered" in result["hard_failures"]
    assert "comparative_structure" in result["hard_failures"]


def test_comparison_contract_rejects_subject_listing_without_explanations():
    query = "What is the difference between growth, adaptation, maturity, and integration?"
    weak = (
        "Growth, adaptation, maturity, and integration are all important. "
        "They are different, whereas each matters in development."
    )
    result = evaluate_semantic_contract(query, {"ok": True, "response": weak})

    assert result["status"] == "fail"
    assert "compared_subjects_explained" in result["hard_failures"]


def test_compare_subject_extraction_stops_before_trailing_explanation_clause():
    from gold_star_semantic_contract import _extract_comparison_subjects

    query = (
        "Can you compare integration with growth, and explain how maturity and adaptation "
        "fit into the relationship?"
    )
    assert classify_question(query)["type"] == "comparison"
    assert _extract_comparison_subjects(query) == ["integration", "growth"]

    answer = (
        "Integration connects distinct capacities into a coherent whole, whereas growth "
        "is the development of capacity. Maturity guides judgment, while adaptation "
        "responds to changing conditions."
    )
    result = evaluate_semantic_contract(query, {"ok": True, "response": answer})
    assert result["status"] == "review_required"
    assert result["hard_failures"] == []


def test_technical_cache_integrity_is_classified_and_its_task_contract_is_enforced():
    from deterministic_answer_recovery import compose_recovery
    from gold_star_semantic_contract import classify_question

    query = (
        "A response is generated during a provider outage and then cached. "
        "How should USE ensure that a degraded or incomplete response is not "
        "subsequently served as a normal high-quality answer?"
    )
    answer = compose_recovery(query)
    classification = classify_question(query)
    result = evaluate_semantic_contract(query, {"ok": True, "response": answer})

    assert classification["type"] == "technical_cache_integrity"
    assert classification["confidence"] == "high"
    assert result["question_type"] == "technical_cache_integrity"
    assert result["status"] == "review_required"
    assert result["hard_failures"] == []
    assert result["semantic_certification"] is False
    assert all(check["passed"] for check in result["checks"])

    weak = (
        "Store responses only when they appear complete. Use a backup provider "
        "during an outage and check the cache before serving an answer."
    )
    rejected = evaluate_semantic_contract(query, {"ok": True, "response": weak})
    assert rejected["status"] == "fail"
    assert set(rejected["hard_failures"]) == {
        "provider_health_separated_from_answer_quality",
        "cache_admission_waits_for_final_answer_quality",
        "receipt_binds_the_exact_response_digest",
        "cache_reads_revalidate_and_evict_invalid_entries",
        "final_delivery_rechecks_the_answer_after_transformations",
        "concurrent_writes_cannot_replace_a_verified_entry_with_a_bad_candidate",
        "conditional_fallback_and_honest_failure_paths_are_explicit",
    }


def test_plain_language_comparison_excludes_the_style_request_from_subjects():
    from gold_star_semantic_contract import _extract_comparison_subjects

    query = "Explain the difference between correlation and causation in plain language."
    assert classify_question(query)["type"] == "comparison"
    assert _extract_comparison_subjects(query) == ["correlation", "causation"]

    answer = (
        "Correlation means two variables tend to vary together; causation means a change "
        "in one variable produces a change in another. Correlation alone does not prove "
        "causation: for example, ice-cream sales and drownings can both rise in hot weather, "
        "but warmer weather is the common factor."
    )
    result = evaluate_semantic_contract(query, {"ok": True, "response": answer})
    assert result["status"] == "review_required"
    assert result["hard_failures"] == []
    assert all(
        check["passed"]
        for check in result["checks"]
        if check["name"] in {
            "compared_subjects_covered",
            "compared_subjects_explained",
            "comparative_structure",
        }
    )


def test_simple_definition_does_not_trigger_concept_comparison_obligations():
    query = "What is correlation?"
    answer = "Correlation is a statistical association in which two variables tend to vary together."
    result = evaluate_semantic_contract(query, {"ok": True, "response": answer})
    assert classify_question(query)["type"] == "general_fact"
    assert result["question_type"] == "general_fact"
    assert not any(
        check["name"] in {
            "compared_subjects_covered",
            "compared_subjects_explained",
            "comparative_structure",
        }
        for check in result["checks"]
    )


def test_relational_synthesis_uses_a_connecting_mechanism_not_comparison_subject_parser():
    query = "What is the relationship between correlation and causation?"
    answer = (
        "Correlation can suggest a causal hypothesis, but the relationship is not automatic: "
        "causation requires a plausible mechanism and evidence that rules out confounding "
        "or reverse direction."
    )
    result = evaluate_semantic_contract(query, {"ok": True, "response": answer})
    assert classify_question(query)["type"] == "conceptual_relationship"
    assert result["question_type"] == "conceptual_relationship"
    assert result["hard_failures"] == []
    assert all(
        check["passed"]
        for check in result["checks"]
        if check["name"] in {
            "relationship_subjects_covered",
            "connecting_mechanism_explained",
            "relationship_direction_or_boundary",
        }
    )


def test_correlation_causation_production_nearmiss_fixture_preserves_the_exact_query():
    import json
    from pathlib import Path
    from gold_star_semantic_contract import _extract_comparison_subjects

    fixture_path = (
        Path(__file__).resolve().parent
        / "fixtures"
        / "gold-star-semantic-comparison-correlation-causation-nearmiss-2026-11-29.json"
    )
    fixture = json.loads(fixture_path.read_text(encoding="utf-8"))
    assert fixture["status"] == "NEAR_MISS"
    assert fixture["observed_http_status"] == 503
    assert fixture["provider_observation"]["provider_route_terminal_state"] == "provider_succeeded"
    assert fixture["query"] == "Explain the difference between correlation and causation in plain language."
    assert _extract_comparison_subjects(fixture["query"]) == ["correlation", "causation"]
