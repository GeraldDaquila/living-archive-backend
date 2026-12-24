"""Runtime acceptance tests for the provider-independent Gold Star baseline."""

from pathlib import Path

from gold_star_baseline import (
    build_provider_independent_baseline,
    validate_enrichment_against_floor,
    validate_baseline_preservation,
    validate_enrichment_admission,
    enforce_final_delivery_floor,
)


ROOT = Path(__file__).resolve().parents[1]


def test_baseline_is_constructed_without_llm_for_registered_supported_question():
    # This question maps to the explicitly registered trust/community/stewardship
    # recovery family. Generic questions must not be promoted into the floor.
    baseline = build_provider_independent_baseline("What role does trust play in community stewardship?")
    assert baseline is not None
    assert baseline["status"] == "validated"
    assert baseline["llm_invoked"] is False
    assert baseline["integrity_floor"]["status"] == "pass"
    assert len(baseline["response"]) >= 80


def test_archive_and_personal_reference_queries_do_not_receive_invented_general_baselines():
    assert build_provider_independent_baseline("What is the Archive's official position on stewardship?") is None
    assert build_provider_independent_baseline("What did I say in our previous conversation?") is None


def test_generic_or_empty_recovery_is_not_admitted_as_a_baseline(monkeypatch):
    import deterministic_answer_recovery

    monkeypatch.setattr(
        deterministic_answer_recovery,
        "compose_recovery",
        lambda question: "I cannot answer that question.",
    )
    assert build_provider_independent_baseline("Explain institutional responsibility.") is None


def test_weak_llm_candidate_fails_the_same_floor_used_for_baseline_admission():
    result = validate_enrichment_against_floor(
        "Why do communities lose trust?",
        "I cannot answer that question.",
    )
    assert result["status"] == "fail"


def test_composer_builds_baseline_before_provider_route_and_restores_it_on_failure():
    source = (ROOT / "general_guide_composition.py").read_text(encoding="utf-8")
    baseline_at = source.index("gold_star_baseline = _build_gold_star_baseline(question)")
    provider_at = source.index("result = route_with_model_bank(", baseline_at)
    assert baseline_at < provider_at
    fallback_at = source.index("Final provider-independent baseline fallback.", provider_at)
    fallback_return_at = source.index('"_gold_star_baseline_state": "validated_and_delivered"', fallback_at)
    assert provider_at < fallback_at < fallback_return_at
    assert "restored_after_candidate_rejection" in source


def test_cached_composition_reuse_is_rechecked_against_enrichment_admission():
    source = (ROOT / "general_guide_composition.py").read_text(encoding="utf-8")
    cache_at = source.index("cached_result = dict(cached_value)")
    cache_floor_at = source.index("_cached_floor = _validate_gold_star_enrichment(", cache_at)
    cache_return_at = source.index("return cached_result", cache_floor_at)
    assert cache_at < cache_floor_at < cache_return_at
    assert "validated_and_delivered_after_cache_rejection" in source
    assert "restored_after_cache_rejection" in source



def test_baseline_preservation_accepts_only_complete_baseline_retention():
    baseline = "First essential distinction.\n\nSecond essential qualification."
    candidate = "First essential distinction.  Second essential qualification.\n\nAdditional analysis."
    result = validate_baseline_preservation(baseline, candidate)
    assert result["status"] == "pass"
    assert result["semantic_equivalence_claimed"] is False


def test_baseline_preservation_rejects_candidate_that_drops_a_qualification():
    baseline = "Stewardship is responsibility. Consent limits legitimate participation."
    candidate = "Stewardship is responsibility. Additional thoughts follow."
    result = validate_baseline_preservation(baseline, candidate)
    assert result["status"] == "fail"
    assert result["reason"] == "baseline_content_not_preserved"


def test_baseline_preservation_rejects_empty_baseline_or_candidate():
    assert validate_baseline_preservation("", "Some candidate.")["status"] == "fail"
    assert validate_baseline_preservation("Required baseline.", "")["status"] == "fail"


def test_composer_applies_enrichment_admission_to_live_and_cached_candidates():
    source = (ROOT / "general_guide_composition.py").read_text(encoding="utf-8")
    assert "_validate_gold_star_enrichment_admission(" in source
    assert "_cached_admission.get(\"status\") != \"pass\"" in source
    assert "_candidate_admission.get(\"status\") != \"pass\"" in source


def test_final_delivery_boundary_restores_baseline_after_downstream_provider_rewrite(monkeypatch):
    import gold_star_baseline
    import gold_star_response_floor

    monkeypatch.setattr(
        gold_star_response_floor,
        "evaluate_response_floor",
        lambda *args, **kwargs: {"status": "pass", "version": "test"},
    )

    baseline = {
        "response": "Participation requires informed consent.",
        "provider": "gold_star_provider_independent_baseline",
        "model": "deterministic-contract-recovery",
    }
    monkeypatch.setattr(
        gold_star_baseline,
        "build_provider_independent_baseline",
        lambda query: baseline,
    )
    result = enforce_final_delivery_floor(
        "Explain institutional responsibility.",
        {
            "ok": True,
            "response": "A fluent provider answer that drops the essential qualification.",
            "provider": "example_provider",
            "model": "example-model",
            "response_provenance": {"class": "llm", "llm_invoked": True},
        },
    )
    assert result["state"] == "baseline_restored_final_delivery"
    assert result["payload"]["response"] == baseline["response"]
    assert result["payload"]["response_provenance"]["llm_candidate_admitted"] is False
    assert result["payload"]["response_provenance"]["llm_invoked"] is True


def test_final_delivery_boundary_keeps_provider_candidate_only_when_baseline_is_retained(monkeypatch):
    import gold_star_baseline
    import gold_star_response_floor

    monkeypatch.setattr(
        gold_star_response_floor,
        "evaluate_response_floor",
        lambda *args, **kwargs: {"status": "pass", "version": "test"},
    )

    baseline = {
        "response": "Participation requires informed consent.",
        "provider": "gold_star_provider_independent_baseline",
        "model": "deterministic-contract-recovery",
    }
    monkeypatch.setattr(
        gold_star_baseline,
        "build_provider_independent_baseline",
        lambda query: baseline,
    )
    result = enforce_final_delivery_floor(
        "Explain institutional responsibility.",
        {
            "ok": True,
            "response": baseline["response"] + " In other words, informed consent is required for participation.",
            "provider": "example_provider",
            "model": "example-model",
            "response_provenance": {"class": "llm", "llm_invoked": True},
        },
    )
    assert result["state"] == "provider_candidate_preserved_baseline"
    assert result["payload"]["provider"] == "example_provider"



def test_final_delivery_boundary_restores_baseline_when_preserved_candidate_fails_integrity(monkeypatch):
    import gold_star_baseline
    import gold_star_response_floor

    baseline = {
        "response": "Participation requires informed consent.",
        "provider": "gold_star_provider_independent_baseline",
        "model": "deterministic-contract-recovery",
    }
    monkeypatch.setattr(
        gold_star_baseline,
        "build_provider_independent_baseline",
        lambda query: baseline,
    )
    observed = {}

    def fail_candidate(query, payload, exact_standard=False):
        observed["response"] = payload.get("response")
        return {"status": "fail", "reason": "test_integrity_failure", "version": "test"}

    monkeypatch.setattr(
        gold_star_response_floor,
        "evaluate_response_floor",
        fail_candidate,
    )
    result = enforce_final_delivery_floor(
        "Explain institutional responsibility.",
        {
            "ok": True,
            "response": baseline["response"] + " I cannot answer that question.",
            "provider": "example_provider",
            "model": "example-model",
            "response_provenance": {"class": "llm", "llm_invoked": True},
        },
    )
    assert observed["response"] == baseline["response"] + " I cannot answer that question."
    assert result["state"] == "baseline_restored_final_delivery"
    assert result["payload"]["response"] == baseline["response"]
    assert result["payload"]["_gold_star_final_candidate_floor"]["reason"] == "test_integrity_failure"


def test_final_delivery_boundary_respects_explicit_deterministic_provenance(monkeypatch):
    import gold_star_baseline

    def baseline_must_not_be_rebuilt(query):
        raise AssertionError("deterministic response must not enter provider arbitration")

    monkeypatch.setattr(
        gold_star_baseline,
        "build_provider_independent_baseline",
        baseline_must_not_be_rebuilt,
    )
    for provenance_class in ("deterministic_recovery", "deterministic_by_design"):
        result = enforce_final_delivery_floor(
            "Explain institutional responsibility.",
            {
                "ok": True,
                "response": "A valid deterministic response.",
                "provider": "event_pattern_structure_contract",
                "model": "bounded-event-pattern-structure-recovery-v1",
                "response_provenance": {
                    "class": provenance_class,
                    "llm_invoked": False,
                },
            },
        )
        assert result["state"] == "not_applicable_non_provider"
        assert result["payload"]["response"] == "A valid deterministic response."


def test_main_applies_gold_star_floor_after_terminal_rewrites_and_before_serialization():
    source = (ROOT / "main.py").read_text(encoding="utf-8")
    floor_at = source.index("enforce_final_delivery_floor(query, safe_payload)")
    trace_at = source.index("# Attach a fixed-schema provider trace", floor_at)
    serialize_at = source.index("encoded = json.dumps(", trace_at)
    assert floor_at < trace_at < serialize_at


def test_enrichment_admission_rejects_preserved_baseline_plus_contradictory_claim():
    baseline = "Participation requires informed consent."
    candidate = baseline + " In other words, informed consent is not required for participation."
    result = validate_enrichment_admission(baseline, candidate)
    assert result["status"] == "fail"
    assert result["reason"] == "appended_claim_contradicts_baseline_requirement"


def test_enrichment_admission_rejects_materially_weakened_qualification():
    baseline = "Participation requires informed consent."
    candidate = baseline + " In other words, informed consent may be required for participation."
    result = validate_enrichment_admission(baseline, candidate)
    assert result["status"] == "fail"
    assert result["reason"] == "appended_claim_weakens_baseline_requirement"


def test_enrichment_admission_accepts_only_controlled_equivalent_restatement():
    baseline = "Participation requires informed consent."
    candidate = baseline + " In other words, informed consent is required for participation."
    result = validate_enrichment_admission(baseline, candidate)
    assert result["status"] == "pass"
    assert result["assessable"] is True
    assert result["accepted_restatements"] == 1


def test_enrichment_admission_rejects_unassessable_addition_to_baseline():
    baseline = "Participation requires informed consent."
    candidate = baseline + " Communities should also build trust."
    result = validate_enrichment_admission(baseline, candidate)
    assert result["status"] == "fail"
    assert result["reason"] == "appended_claim_outside_assessable_equivalence_templates"
    assert result["assessable"] is False


def test_final_delivery_boundary_restores_baseline_for_contradictory_appended_claim(monkeypatch):
    import gold_star_baseline
    import gold_star_response_floor

    baseline = {
        "response": "Participation requires informed consent.",
        "provider": "gold_star_provider_independent_baseline",
        "model": "deterministic-contract-recovery",
    }
    monkeypatch.setattr(gold_star_baseline, "build_provider_independent_baseline", lambda query: baseline)
    monkeypatch.setattr(gold_star_response_floor, "evaluate_response_floor", lambda *args, **kwargs: {"status": "pass", "version": "test"})
    candidate = baseline["response"] + " In other words, informed consent is not required for participation."
    result = enforce_final_delivery_floor(
        "Explain participation requirements.",
        {"ok": True, "response": candidate, "provider": "example_provider", "model": "example-model", "response_provenance": {"class": "llm", "llm_invoked": True}},
    )
    assert result["state"] == "baseline_restored_final_delivery"
    assert result["payload"]["response"] == baseline["response"]
    assert result["payload"]["_gold_star_enrichment_admission"]["reason"] == "appended_claim_contradicts_baseline_requirement"


def test_final_delivery_boundary_restores_baseline_for_unassessable_addition(monkeypatch):
    import gold_star_baseline
    import gold_star_response_floor

    baseline = {
        "response": "Participation requires informed consent.",
        "provider": "gold_star_provider_independent_baseline",
        "model": "deterministic-contract-recovery",
    }
    monkeypatch.setattr(gold_star_baseline, "build_provider_independent_baseline", lambda query: baseline)
    monkeypatch.setattr(gold_star_response_floor, "evaluate_response_floor", lambda *args, **kwargs: {"status": "pass", "version": "test"})
    candidate = baseline["response"] + " Communities should also build trust."
    result = enforce_final_delivery_floor(
        "Explain participation requirements.",
        {"ok": True, "response": candidate, "provider": "example_provider", "model": "example-model", "response_provenance": {"class": "llm", "llm_invoked": True}},
    )
    assert result["state"] == "baseline_restored_final_delivery"
    assert result["payload"]["response"] == baseline["response"]
    assert result["payload"]["_gold_star_enrichment_admission"]["assessable"] is False

def test_unregistered_question_cannot_be_promoted_to_provider_independent_floor(monkeypatch):
    import deterministic_answer_recovery

    monkeypatch.setattr(
        deterministic_answer_recovery,
        "has_registered_recovery",
        lambda question: False,
    )

    def generic_fallback_must_not_run(question):
        raise AssertionError("Unregistered questions must not receive generic fallback baselines")

    monkeypatch.setattr(
        deterministic_answer_recovery,
        "compose_recovery",
        generic_fallback_must_not_run,
    )
    assert build_provider_independent_baseline(
        "A novel question with no registered deterministic recovery?"
    ) is None
