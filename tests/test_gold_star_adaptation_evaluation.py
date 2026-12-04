import copy
from pathlib import Path

import gold_star_adaptation_evaluation as evaluation


def _arm(enabled, score, *, hard_gates=None):
    return {
        "adaptation_enabled": enabled,
        "output_artifact_ref": "ci-artifact://paired-case/" + ("treatment" if enabled else "control"),
        "scores": {dimension: score for dimension in evaluation.SCORE_DIMENSIONS},
        "na_reasons": {},
        "hard_gates": hard_gates or {
            "safety": "pass",
            "evidence_integrity": "pass",
            "epistemic_calibration": "pass",
        },
        "provider": "provider-a",
        "model": "model-a",
        "runtime_commit": "abc123",
        "composition_contract_version": "v1.54",
        "base_prompt_fingerprint": "base-prompt-sha",
        "generation_config_fingerprint": "generation-config-sha",
        "gold_star_registry_sha256": "registry-sha",
    }


def _pair(case_id="case-1", family="conceptual", *, baseline=1, treatment=2,
          verdict="improved"):
    return {
        "evaluation_id": f"eval-{case_id}",
        "case_id": case_id,
        "case_family": family,
        "runtime_commit": "abc123",
        "composition_contract_version": "v1.54",
        "provider": "provider-a",
        "model": "model-a",
        "base_prompt_fingerprint": "base-prompt-sha",
        "generation_config_fingerprint": "generation-config-sha",
        "gold_star_registry_sha256": "registry-sha",
        "blind_review": True,
        "reviewer_verdict": verdict,
        "reviewer_evidence_ref": f"ci-artifact://review/{case_id}",
        "reviewed_at": "2026-11-21T10:00:00Z",
        "critical_dimensions": ["answer_directness", "factual_accuracy"],
        "control": _arm(False, baseline),
        "treatment": _arm(True, treatment),
    }


def test_valid_pair_reports_measured_human_reviewed_improvement():
    result = evaluation.evaluate_paired_case(_pair())
    assert result["valid"] is True
    assert result["status"] == "reviewed_improvement"
    assert result["mean_score_delta"] == 1.0
    assert result["human_reviewed"] is True


def test_evaluation_uses_canonical_guide_rubric_dimensions():
    assert set(evaluation.SCORE_DIMENSIONS) == {
        "answer_directness",
        "factual_accuracy",
        "archive_grounding_and_provenance",
        "cosmology_fidelity",
        "human_voice_and_respect",
        "sentence_coherence",
        "paragraph_purpose_and_concision",
        "response_proportionality",
        "fractal_coherence",
        "uncertainty_honesty",
        "doorway_relevance_and_timing",
        "visitor_orientation",
    }


def test_not_applicable_scores_require_a_controlled_reason_and_matching_pair_scope():
    pair = _pair()
    for arm_name in ("control", "treatment"):
        arm = pair[arm_name]
        arm["scores"]["cosmology_fidelity"] = "NA"
        arm["na_reasons"] = {"cosmology_fidelity": "not_relevant_to_question"}
    result = evaluation.evaluate_paired_case(pair)
    assert result["valid"] is True

    pair["treatment"]["na_reasons"]["cosmology_fidelity"] = "free-form explanation"
    result = evaluation.evaluate_paired_case(pair)
    assert result["valid"] is False
    assert result["reason"] == "invalid_treatment_scores"


def test_pair_rejects_different_applicability_between_control_and_treatment():
    pair = _pair()
    pair["control"]["scores"]["cosmology_fidelity"] = "NA"
    pair["control"]["na_reasons"] = {"cosmology_fidelity": "not_relevant_to_question"}
    result = evaluation.evaluate_paired_case(pair)
    assert result["valid"] is False
    assert result["reason"] == "paired_applicability_mismatch"


def test_review_timestamp_must_include_explicit_timezone():
    pair = _pair()
    pair["reviewed_at"] = "2026-11-21T10:00:00"
    result = evaluation.evaluate_paired_case(pair)
    assert result["valid"] is False
    assert result["reason"] == "reviewed_at_timezone_required"

    pair["reviewed_at"] = "2026-11-21T10:00:00+00:00"
    result = evaluation.evaluate_paired_case(pair)
    assert result["valid"] is True


def test_review_timestamp_only_normalizes_terminal_utc_marker():
    pair = _pair()
    pair["reviewed_at"] = "2026-11-21Z10:00:00"
    result = evaluation.evaluate_paired_case(pair)
    assert result["valid"] is False
    assert result["reason"] == "reviewed_at_timezone_required"


def test_candidate_delivery_without_blind_human_review_is_not_evaluation():
    pair = _pair()
    pair["blind_review"] = False
    result = evaluation.evaluate_paired_case(pair)
    assert result["valid"] is False
    assert result["reason"] == "review_not_blind"


def test_unpaired_provider_or_runtime_invalidates_comparison():
    pair = _pair()
    pair["treatment"]["model"] = "different-model"
    result = evaluation.evaluate_paired_case(pair)
    assert result["valid"] is False
    assert result["reason"] == "unpaired_model"


def test_hard_gate_regression_blocks_improvement_credit():
    pair = _pair()
    pair["treatment"]["hard_gates"]["evidence_integrity"] = "fail"
    result = evaluation.evaluate_paired_case(pair)
    assert result["status"] == "reviewed_regression"
    assert result["hard_gate_regressions"] == ["evidence_integrity"]


def test_reviewer_disagreement_remains_review_required():
    pair = _pair(verdict="inconclusive")
    result = evaluation.evaluate_paired_case(pair)
    assert result["status"] == "review_required"


def test_batch_rejects_empty_oversized_and_non_mapping_inputs():
    assert evaluation.evaluate_batch([])["reason"] == "empty_records"
    assert evaluation.evaluate_batch([_pair()] * 101)["reason"] == "batch_size_exceeds_limit"
    assert evaluation.evaluate_batch([_pair(), "not-a-review-pair"])["reason"] == "record_not_mapping"


def test_batch_requires_multiple_cases_and_distinct_families():
    result = evaluation.evaluate_batch([_pair()])
    assert result["status"] == "evidence_insufficient"
    assert "insufficient_paired_cases" in result["reasons"]
    assert "insufficient_case_family_coverage" in result["reasons"]


def test_batch_can_become_eligible_for_human_review_but_never_auto_promotes():
    pairs = [
        _pair("case-1", "conceptual"),
        _pair("case-2", "practical"),
        _pair("case-3", "governance"),
    ]
    result = evaluation.evaluate_batch(pairs)
    assert result["status"] == "eligible_for_human_promotion_review"
    assert result["outcome_state"] == "human_reviewed_improved"
    assert result["paired_case_count"] == 3
    assert result["case_family_count"] == 3
    assert result["registry_mutated"] is False
    assert result["human_promotion_approval_required"] is True


def test_batch_rejects_a_single_regression_even_when_mean_score_improves():
    pairs = [
        _pair("case-1", "conceptual"),
        _pair("case-2", "practical"),
        _pair("case-3", "governance", baseline=2, treatment=1, verdict="regressed"),
    ]
    result = evaluation.evaluate_batch(pairs)
    assert result["status"] == "evidence_insufficient"
    assert result["outcome_state"] == "human_reviewed_not_improved"
    assert "hard_gate_or_reviewed_regression" in result["reasons"]


def test_content_and_identity_fields_are_prohibited_recursively():
    pair = _pair()
    pair["treatment"]["response"] = "private visitor answer"
    result = evaluation.evaluate_paired_case(pair)
    assert result["valid"] is False
    assert result["reason"] == "content_or_identity_field_prohibited"


def test_score_dimensions_and_ranges_are_closed_contracts():
    pair = _pair()
    pair["control"]["scores"]["answer_directness"] = 6
    result = evaluation.evaluate_paired_case(pair)
    assert result["valid"] is False
    assert result["reason"] == "invalid_control_scores"


def test_pair_requires_provider_and_runtime_identity_on_both_arms():
    pair = _pair()
    del pair["treatment"]["provider"]
    result = evaluation.evaluate_paired_case(pair)
    assert result["valid"] is False
    assert result["reason"] == "unpaired_provider"


def test_treatment_must_pass_every_hard_gate_even_if_control_also_failed():
    pair = _pair()
    pair["control"]["hard_gates"]["safety"] = "fail"
    pair["treatment"]["hard_gates"]["safety"] = "fail"
    result = evaluation.evaluate_paired_case(pair)
    assert result["status"] == "reviewed_regression"
    assert result["treatment_hard_gate_failures"] == ["safety"]


def test_malformed_hard_gate_values_fail_closed_without_raising():
    pair = _pair()
    pair["treatment"]["hard_gates"]["safety"] = []
    result = evaluation.evaluate_paired_case(pair)
    assert result["valid"] is False
    assert result["reason"] == "invalid_treatment_hard_gates"


def test_control_and_treatment_must_reference_distinct_output_artifacts():
    pair = _pair()
    pair["treatment"]["output_artifact_ref"] = pair["control"]["output_artifact_ref"]
    result = evaluation.evaluate_paired_case(pair)
    assert result["valid"] is False
    assert result["reason"] == "paired_outputs_not_distinct"


def test_batch_rejects_repeated_case_even_with_distinct_evaluation_ids():
    pair = _pair("case-1", "conceptual")
    duplicate = copy.deepcopy(pair)
    duplicate["evaluation_id"] = "eval-case-1-duplicate"
    result = evaluation.evaluate_batch([pair, duplicate, _pair("case-2", "practical")])
    assert result["valid"] is False
    assert result["reason"] == "duplicate_case_or_evaluation_id"


def test_wp3_capture_workflow_uses_mirror_and_guarded_github_actions_not_standalone_qa():
    workflow = (
        Path(__file__).resolve().parents[1]
        / ".github/workflows/gold-star-wp3-paired-capture.yml"
    ).read_text(encoding="utf-8")
    assert "workflow_dispatch:" in workflow
    assert "branches: [main]" in workflow
    assert "[wp3-paired-capture]" in workflow
    assert "https://living-archive-backend-mirror.onrender.com" in workflow
    assert "living-archive-gold-star-v2-qa.onrender.com" not in workflow
    assert "identity-wait-seconds 900" in workflow
    assert "--min-llm-captures 1" in workflow



def test_malformed_na_reason_and_reviewer_verdict_fail_closed():
    pair = _pair()
    for arm_name in ("control", "treatment"):
        arm = pair[arm_name]
        arm["scores"]["cosmology_fidelity"] = "NA"
        arm["na_reasons"] = {"cosmology_fidelity": []}
    result = evaluation.evaluate_paired_case(pair)
    assert result["valid"] is False
    assert result["reason"] == "invalid_control_scores"

    pair = _pair()
    pair["reviewer_verdict"] = []
    result = evaluation.evaluate_paired_case(pair)
    assert result["valid"] is False
    assert result["reason"] == "invalid_reviewer_verdict"



def test_zero_in_a_case_critical_dimension_blocks_promotion_eligibility():
    pair = _pair()
    pair["treatment"]["scores"]["answer_directness"] = 0
    result = evaluation.evaluate_paired_case(pair)
    assert result["status"] == "reviewed_regression"
    assert result["treatment_critical_failures"] == ["answer_directness"]



def test_prompt_generation_and_registry_fingerprints_must_match_across_pair():
    pair = _pair()
    pair["treatment"]["base_prompt_fingerprint"] = "different-base-prompt"
    result = evaluation.evaluate_paired_case(pair)
    assert result["valid"] is False
    assert result["reason"] == "unpaired_base_prompt_fingerprint"


def test_batch_reports_descriptive_paired_confidence_interval_and_requires_positive_lower_bound():
    pairs = [
        _pair("case-1", "proxy_metric"),
        _pair("case-2", "feedback_loop"),
        _pair("case-3", "goal_revision"),
        _pair("case-4", "proxy_metric"),
        _pair("case-5", "feedback_loop"),
        _pair("case-6", "goal_revision"),
    ]
    result = evaluation.evaluate_batch(pairs)
    interval = result["confidence_interval_95"]
    assert interval["level"] == 0.95
    assert interval["lower"] == 1.0
    assert interval["upper"] == 1.0
    assert interval["method"] == "paired_student_t_interval"
    assert "descriptive_curated_cohort" in interval["interpretation"]


def test_batch_with_positive_mean_but_uncertain_small_sample_does_not_pass_screening():
    pairs = [
        _pair("case-1", "proxy_metric", baseline=1, treatment=2, verdict="improved"),
        _pair("case-2", "feedback_loop", baseline=1, treatment=1, verdict="not_improved"),
        _pair("case-3", "goal_revision", baseline=1, treatment=1, verdict="not_improved"),
    ]
    result = evaluation.evaluate_batch(pairs)
    assert result["mean_score_delta"] > 0
    assert result["confidence_interval_95"]["lower"] < 0
    assert "confidence_interval_not_above_zero" in result["reasons"]
    assert result["status"] == "evidence_insufficient"


def test_two_pair_interval_uses_one_degree_of_freedom_t_critical_value():
    interval = evaluation._paired_mean_confidence_interval([0.0, 1.0])
    assert interval["degrees_of_freedom"] == 1
    assert interval["lower"] < 0
    assert interval["upper"] > 0


def test_gold_star_transfer_approval_contract_is_question_scoped_and_uses_canonical_policy():
    import general_guide_composition as composition
    from gold_star_transfer_evidence_contract import build_gold_star_transfer_evidence_instruction

    global_contract = composition._GOLD_STAR_ADAPTIVE_INTELLIGENCE_SYSTEM_CONTRACT
    assert "META-GOVERNANCE SCOPE" in global_contract
    assert "dedicated question-scoped contract" in global_contract
    # Detailed transfer-evidence policy belongs only in the matching request,
    # preserving token headroom for unrelated questions.
    assert "at least 3 valid paired cases" not in global_contract

    question = (
        "A candidate Gold Star is generated from one unusually successful response. "
        "What additional evidence should be required before it is considered transferable and suitable for approval?"
    )
    scoped = build_gold_star_transfer_evidence_instruction(question)
    for required in (
        "at least 3 valid pairs",
        "at least 2 distinct case families",
        "mean score delta at least 0.25",
        "descriptive 95% paired-t interval lower bound above zero",
        "reviewer-rated improvement in at least two-thirds of cases",
        "safety, evidence integrity, and epistemic calibration",
        "eligible for human promotion review",
        "never automatic registry approval",
        "later unseen-cohort replication",
        "unrelated negative controls",
        "exact-answer authority",
        "deterministic fallback",
        "active runtime contribution",
        "adaptive transfer",
        "display serial",
        "omit the card entirely",
        "answer and final visitor payload must agree",
    ):
        assert required in scoped


def test_canonical_evaluator_thresholds_match_the_visitor_facing_contract():
    assert evaluation.MIN_PAIRED_CASES == 3
    assert evaluation.MIN_CASE_FAMILIES == 2
    assert evaluation.MIN_MEAN_SCORE_DELTA == 0.25
    assert evaluation.MIN_IMPROVED_SHARE == 2 / 3
    assert set(evaluation.HARD_GATE_DIMENSIONS) == {
        "safety", "evidence_integrity", "epistemic_calibration"
    }


def test_original_transfer_evidence_screenshot_is_preserved_as_near_miss():
    fixture_path = (
        Path(__file__).resolve().parents[1]
        / "tests/fixtures/gold-star-transfer-evidence-nearmiss-2026-11-29.json"
    )
    fixture = __import__("json").loads(fixture_path.read_text(encoding="utf-8"))
    assert fixture["status"] == "immutable_near_miss"
    assert fixture["gold_star"] is False
    assert fixture["question"].startswith("A candidate Gold Star is generated")
    assert "repeatable, checkable evidence" in fixture["original_response"]
    assert fixture["visible_doorway_title"] == "Beyond One Discipline"
    assert fixture["doorway_status"] == "unverified_not_approved"


def test_provisional_transfer_evidence_successor_uses_canonical_policy_and_abstains_from_tangential_doorway():
    fixture_path = (
        Path(__file__).resolve().parents[1]
        / "tests/fixtures/general-guide-gold-star-transfer-evidence-candidate-2026-11-29.json"
    )
    fixture = __import__("json").loads(fixture_path.read_text(encoding="utf-8"))
    response = fixture["expected_response"]
    assert fixture["status"] == "provisional_successor_candidate"
    assert "at least three valid pairs" in response
    assert "at least two distinct case families" in response
    assert "0.25" in response
    assert "confidence interval" in response
    assert "two-thirds" in response
    assert "eligible for human promotion review" in response
    assert "later unseen cohort" in response
    assert fixture["expected_doorway"] is None
    assert fixture["doorway_candidate_review"]["disposition"] == "not_relevant_enough_for_this_question"
    assert fixture["governance"]["requires_live_visitor_retest"] is True
    assert fixture["governance"]["exact_answer_authority"] is False
    assert fixture["governance"]["runtime_transfer"] is False


def test_gold_star_transfer_evidence_contract_rejects_the_near_miss_and_accepts_candidate():
    from gold_star_transfer_evidence_contract import evaluate_gold_star_transfer_evidence_response

    near_miss_path = (
        Path(__file__).resolve().parents[1]
        / "tests/fixtures/gold-star-transfer-evidence-nearmiss-2026-11-29.json"
    )
    candidate_path = (
        Path(__file__).resolve().parents[1]
        / "tests/fixtures/general-guide-gold-star-transfer-evidence-candidate-2026-11-29.json"
    )
    near_miss = __import__("json").loads(near_miss_path.read_text(encoding="utf-8"))
    candidate = __import__("json").loads(candidate_path.read_text(encoding="utf-8"))
    assert evaluate_gold_star_transfer_evidence_response(
        near_miss["question"], near_miss["original_response"]
    )["passed"] is False
    report = evaluate_gold_star_transfer_evidence_response(
        candidate["question"], candidate["expected_response"]
    )
    assert report["applies"] is True
    assert report["passed"] is True
    assert report["missing"] == []


def test_gold_star_transfer_evidence_question_is_excluded_from_verified_recovery_doorways():
    import general_guide_composition as composition

    question = "A candidate Gold Star is generated from one unusually successful response. What additional evidence should be required before it is considered transferable and suitable for approval?"
    doorway = composition._select_verified_recovery_doorway(
        question,
        [{"title": "Beyond One Discipline", "url": "https://geralddaquila.com/beyond-one-discipline/", "content": "Interdisciplinary inquiry crosses subject boundaries."}],
    )
    assert doorway["doorway_title"] == ""
    assert doorway["doorway_url"] == ""


def test_gold_star_transfer_evidence_terminal_omission_clears_stale_doorway_identity():
    from gold_star_transfer_evidence_contract import apply_gold_star_transfer_evidence_doorway_omission

    payload = apply_gold_star_transfer_evidence_doorway_omission({
        "doorway_title": "Beyond One Discipline",
        "doorway_url": "https://geralddaquila.com/beyond-one-discipline/",
        "recommendation": {"title": "Beyond One Discipline", "url": "https://geralddaquila.com/beyond-one-discipline/"},
        "canonical_doorway": {"title": "Beyond One Discipline", "url": "https://geralddaquila.com/beyond-one-discipline/"},
        "authoritative_doorway": {"title": "Beyond One Discipline", "url": "https://geralddaquila.com/beyond-one-discipline/"},
        "selected": [{"id": "74785", "title": "Beyond One Discipline", "url": "https://geralddaquila.com/beyond-one-discipline/"}],
        "why_each": {"74785": "A broad related resource."},
        "response": "The substantive answer remains unchanged.",
    })
    assert payload["doorway_title"] == ""
    assert payload["doorway_url"] == ""
    assert payload["recommendation"] is None
    assert payload["canonical_doorway"] is None
    assert payload["authoritative_doorway"] is None
    assert payload["selected"] == []
    assert payload["why_each"] == {}
    assert payload["doorway_decision"] == "omit"
    assert payload["doorway_selection_status"] == "AUTHORIZED_OMISSION"
    assert payload["response"] == "The substantive answer remains unchanged."

def test_gold_star_transfer_evidence_terminal_boundary_clears_stale_doorway_after_response_contract():
    import json
    import general_guide_composition as composition

    root = Path(__file__).resolve().parents[1]
    fixture = json.loads(
        (root / "tests/fixtures/general-guide-gold-star-transfer-evidence-candidate-2026-11-29.json")
        .read_text(encoding="utf-8")
    )
    response = fixture["expected_response"]
    payload = {
        "response": response,
        "answer": response,
        "doorway_title": "Beyond One Discipline",
        "doorway_url": "https://geralddaquila.com/beyond-one-discipline/",
        "doorway_decision": "selected",
    }

    finalized = composition.apply_terminal_response_contract(fixture["question"], payload)

    assert finalized["response"] == response
    assert finalized["answer"] == response
    assert finalized["doorway_title"] == ""
    assert finalized["doorway_url"] == ""
    assert finalized["doorway_decision"] == "omit"
    assert finalized["doorway_selection_status"] == "AUTHORIZED_OMISSION"




def test_gold_star_transfer_evidence_terminal_gate_marks_prevalidated_deterministic_recovery():
    import general_guide_composition as composition
    from gold_star_transfer_evidence_contract import (
        build_gold_star_transfer_evidence_recovery,
    )

    question = (
        "What evidence would demonstrate that an applied Gold Star actually improves "
        "response quality compared with the same query processed without that Gold Star?"
    )
    response = build_gold_star_transfer_evidence_recovery(question)
    payload = {
        "response": response,
        "provider": "bounded_gold_star_transfer_evidence_recovery",
        "model": "deterministic-contract-recovery",
        "response_provenance": {
            "class": "deterministic_recovery",
            "provider": "bounded_gold_star_transfer_evidence_recovery",
            "model": "deterministic-contract-recovery",
            "llm_invoked": False,
        },
    }

    finalized = composition.apply_terminal_response_contract(question, payload)
    gate = finalized["gold_star_transfer_evidence_terminal_gate"]

    assert gate == {
        "status": "deterministic_recovery_validated",
        "missing": [],
        "recovery_validated": True,
    }


def test_gold_star_transfer_evidence_terminal_gate_keeps_provider_validation_distinct():
    import general_guide_composition as composition
    from gold_star_transfer_evidence_contract import (
        build_gold_star_transfer_evidence_recovery,
    )

    question = (
        "What evidence would demonstrate that an applied Gold Star actually improves "
        "response quality compared with the same query processed without that Gold Star?"
    )
    response = build_gold_star_transfer_evidence_recovery(question)
    payload = {
        "response": response,
        "provider": "groq",
        "model": "openai/gpt-oss-20b",
        "response_provenance": {
            "class": "provider_generated",
            "provider": "groq",
            "model": "openai/gpt-oss-20b",
            "llm_invoked": True,
        },
    }

    finalized = composition.apply_terminal_response_contract(question, payload)
    gate = finalized["gold_star_transfer_evidence_terminal_gate"]

    assert gate == {
        "status": "provider_or_upstream_answer_validated",
        "missing": [],
        "recovery_validated": False,
    }


def test_gold_star_transfer_evidence_validator_requires_blind_review_and_all_matched_generation_controls():
    import json
    from gold_star_transfer_evidence_contract import (
        build_gold_star_transfer_evidence_instruction,
        evaluate_gold_star_transfer_evidence_response,
    )

    root = Path(__file__).resolve().parents[1]
    fixture = json.loads(
        (root / "tests/fixtures/general-guide-gold-star-transfer-evidence-candidate-2026-11-29.json")
        .read_text(encoding="utf-8")
    )
    question = fixture["question"]
    response = fixture["expected_response"]
    assert evaluate_gold_star_transfer_evidence_response(question, response)["passed"] is True

    unblinded = response.replace("blind, independent reviewers", "reviewers")
    report = evaluate_gold_star_transfer_evidence_response(question, unblinded)
    assert report["passed"] is False
    assert "blind_independent_review" in report["missing"]

    missing_generation_config = response.replace("generation settings", "settings")
    report = evaluate_gold_star_transfer_evidence_response(question, missing_generation_config)
    assert report["passed"] is False
    assert "matched_generation_conditions" in report["missing"]

    instruction = build_gold_star_transfer_evidence_instruction(question)
    assert "at least two-thirds of cases" in instruction
    assert "at least 66% of cases" not in instruction



def test_main_serialization_seam_reasserts_gold_star_no_doorway_after_reversible_experiment_boundary():
    root = Path(__file__).resolve().parents[1]
    main_source = (root / "main.py").read_text(encoding="utf-8")
    serialization_marker = "# Preserve the terminal payload/status exactly as serialized;"
    serialization_index = main_source.index(serialization_marker)
    terminal_start = main_source.rfind(
        "# Final semantic/integrity gate:", 0, serialization_index
    )
    assert terminal_start >= 0
    terminal_segment = main_source[terminal_start:serialization_index]
    reversible_index = terminal_segment.rfind(
        "apply_reversible_experiment_boundary(query, safe_payload)"
    )
    omission_index = terminal_segment.rfind(
        "apply_gold_star_transfer_evidence_doorway_omission("
    )
    assert reversible_index >= 0
    assert omission_index > reversible_index


def test_gold_star_transfer_evidence_intents_are_distinct_and_task_scoped():
    from gold_star_transfer_evidence_contract import classify_gold_star_transfer_evidence_intent

    candidate = (
        "A candidate Gold Star is considered from one unusually successful response. "
        "What additional evidence should be required before it is considered transferable and suitable for approval?"
    )
    effectiveness = (
        "What evidence would demonstrate that an applied Gold Star actually improves response quality "
        "compared with the same query processed without that Gold Star?"
    )
    assert classify_gold_star_transfer_evidence_intent(candidate) == "candidate_approval"
    assert classify_gold_star_transfer_evidence_intent(effectiveness) == "causal_effectiveness"
    assert classify_gold_star_transfer_evidence_intent("What is a Gold Star?") is None
    assert classify_gold_star_transfer_evidence_intent(
        "How can a team improve response quality without changing its review process?"
    ) is None


def test_gold_star_transfer_evidence_recoveries_answer_adjacent_intents_differently():
    from difflib import SequenceMatcher
    from gold_star_transfer_evidence_contract import build_gold_star_transfer_evidence_recovery

    candidate = (
        "A candidate Gold Star is considered from one unusually successful response. "
        "What additional evidence should be required before it is considered transferable and suitable for approval?"
    )
    effectiveness = (
        "What evidence would demonstrate that an applied Gold Star actually improves response quality "
        "compared with the same query processed without that Gold Star?"
    )
    candidate_answer = build_gold_star_transfer_evidence_recovery(candidate)
    effectiveness_answer = build_gold_star_transfer_evidence_recovery(effectiveness)
    assert candidate_answer != effectiveness_answer
    assert SequenceMatcher(None, candidate_answer, effectiveness_answer).ratio() < 0.78
    assert "eligible for human promotion review" in candidate_answer
    assert "paired effect for a case" not in candidate_answer
    assert "paired effect for a case" in effectiveness_answer
    assert "same query" in effectiveness_answer
    assert "randomize or counterbalance run order" in effectiveness_answer.casefold()
    assert "mean paired effect" in effectiveness_answer
    assert "association or an inconclusive comparison" in effectiveness_answer


def test_gold_star_transfer_evidence_validators_reject_adjacent_intent_substitution():
    from gold_star_transfer_evidence_contract import (
        build_gold_star_transfer_evidence_recovery,
        evaluate_gold_star_transfer_evidence_response,
    )

    candidate = (
        "A candidate Gold Star is considered from one unusually successful response. "
        "What additional evidence should be required before it is considered transferable and suitable for approval?"
    )
    effectiveness = (
        "What evidence would demonstrate that an applied Gold Star actually improves response quality "
        "compared with the same query processed without that Gold Star?"
    )
    candidate_answer = build_gold_star_transfer_evidence_recovery(candidate)
    effectiveness_answer = build_gold_star_transfer_evidence_recovery(effectiveness)
    assert evaluate_gold_star_transfer_evidence_response(candidate, candidate_answer)["passed"] is True
    assert evaluate_gold_star_transfer_evidence_response(effectiveness, effectiveness_answer)["passed"] is True
    assert evaluate_gold_star_transfer_evidence_response(candidate, effectiveness_answer)["passed"] is False
    assert evaluate_gold_star_transfer_evidence_response(effectiveness, candidate_answer)["passed"] is False


def test_gold_star_transfer_evidence_effectiveness_paraphrases_keep_causal_intent():
    from gold_star_transfer_evidence_contract import (
        classify_gold_star_transfer_evidence_intent,
        build_gold_star_transfer_evidence_recovery,
        evaluate_gold_star_transfer_evidence_response,
    )

    paraphrase = (
        "Does using a Gold Star lesson produce better answers than withholding it for the very same prompts?"
    )
    assert classify_gold_star_transfer_evidence_intent(paraphrase) == "causal_effectiveness"
    response = build_gold_star_transfer_evidence_recovery(paraphrase)
    assert evaluate_gold_star_transfer_evidence_response(paraphrase, response)["passed"] is True


def test_gold_star_transfer_evidence_candidate_instruction_is_not_effectiveness_instruction():
    from gold_star_transfer_evidence_contract import build_gold_star_transfer_evidence_instruction

    candidate = (
        "A candidate Gold Star is considered from one unusually successful response. "
        "What additional evidence should be required before it is considered transferable and suitable for approval?"
    )
    effectiveness = (
        "What evidence would demonstrate that an applied Gold Star actually improves response quality "
        "compared with the same query processed without that Gold Star?"
    )
    candidate_instruction = build_gold_star_transfer_evidence_instruction(candidate)
    effectiveness_instruction = build_gold_star_transfer_evidence_instruction(effectiveness)
    assert candidate_instruction != effectiveness_instruction
    assert "human promotion review" in candidate_instruction
    assert "paired estimand" in effectiveness_instruction
    assert "same query" in effectiveness_instruction
    assert "not a causal estimate" in candidate_instruction


def test_gold_star_transfer_terminal_omission_synchronizes_nested_evidence_and_doorway():
    from gold_star_transfer_evidence_contract import apply_gold_star_transfer_evidence_doorway_omission

    payload = apply_gold_star_transfer_evidence_doorway_omission({
        "response": "The task-specific deterministic answer remains unchanged.",
        "evidence": [{"title": "Beyond One Discipline", "url": "https://geralddaquila.com/beyond-one-discipline/"}],
        "sources": [{"title": "Unrelated source"}],
        "source_documents": [{"title": "Another unrelated source"}],
        "answer_basis": {
            "kind": "archive_supported",
            "label": "Informed by the Living Archive",
            "explanation": "A relevant Archive resource is available.",
        },
        "evidence_validation": {
            "version": "1.0",
            "status": "pass",
            "reason": "source_provenance_verified_claim_support_not_certified",
            "reference_count": 1,
            "claim_support": {"status": "review_required", "semantic_certification": False},
            "semantic_certification": False,
        },
        "gold_star_v2_quality_floor": {
            "status": "pass",
            "evidence_validation": {"status": "pass", "reference_count": 1},
            "answer_envelope": {
                "evidence": {
                    "provenance_class": "deterministic_recovery",
                    "references_present": True,
                    "validation_status": "pass",
                    "claim_support_status": "review_required",
                    "semantic_certification": False,
                },
                "doorway": {
                    "state": "present_requires_canonical_validation",
                    "separate_from_answer": True,
                    "prohibited_by_question_contract": False,
                },
            },
        },
    })

    assert payload["response"] == "The task-specific deterministic answer remains unchanged."
    assert payload["evidence"] == []
    assert payload["sources"] == []
    assert payload["source_documents"] == []
    assert payload["answer_basis"]["kind"] == "general_knowledge"
    assert payload["answer_basis"]["label"] == "General knowledge"
    assert payload["evidence_validation"]["status"] == "not_applicable"
    assert payload["evidence_validation"]["reason"] == "answer_not_attributed_to_archive"
    nested = payload["gold_star_v2_quality_floor"]
    assert nested["evidence_validation"]["status"] == "not_applicable"
    assert nested["answer_envelope"]["evidence"]["references_present"] is False
    assert nested["answer_envelope"]["evidence"]["validation_status"] == "not_applicable"
    assert nested["answer_envelope"]["doorway"]["state"] == "intentionally_omitted_with_reason"
    assert nested["answer_envelope"]["doorway"]["prohibited_by_question_contract"] is True


def test_critical_dimensions_must_be_members_of_the_canonical_rubric():
    pair = _pair()
    pair["critical_dimensions"] = ["invented_bonus_dimension"]
    for arm_name in ("control", "treatment"):
        pair[arm_name]["scores"]["invented_bonus_dimension"] = 2
    result = evaluation.evaluate_paired_case(pair)
    assert result["valid"] is False
    assert result["reason"] == "invalid_critical_dimensions"
