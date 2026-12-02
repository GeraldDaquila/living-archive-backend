from gold_star_response_integrity_contract import (
    authority_mode,
    classify_response_variation,
    evaluate_repeat_response,
)


def test_approval_does_not_implicitly_grant_exact_answer_authority():
    capabilities = {
        "generation_class": "user_approved_response_quality_exemplar",
        "exact_answer_authority": False,
        "deterministic_fallback": False,
    }
    assert authority_mode(capabilities) == "EXEMPLAR_ONLY"


def test_exact_authority_rejects_any_response_drift_for_exact_question():
    result = evaluate_repeat_response(
        capabilities={"exact_answer_authority": True},
        approved_response="The approved answer.",
        observed_response="A slightly different answer.",
        exact_question_match=True,
    )
    assert result["status"] == "authority_violation"
    assert result["original_artifact_mutable"] is False


def test_exemplar_allows_generation_but_requires_review_for_substantive_drift():
    result = evaluate_repeat_response(
        capabilities={"generation_class": "user_approved_response_quality_exemplar"},
        approved_response="First answer with a grounded explanation.",
        observed_response="Second answer with a different interpretation.",
        exact_question_match=True,
    )
    assert result["status"] == "blind_quality_review_required"
    assert result["automatic_semantic_certification"] is False


def test_presentation_only_drift_is_separated_from_wording_drift():
    result = classify_response_variation(
        "A clear answer.\n\nA second paragraph.",
        "<p>A clear answer.</p><p>A second paragraph.</p>",
    )
    assert result["variation"] == "presentation_only"


def test_deterministic_fallback_authority_only_applies_when_fallback_condition_met():
    capabilities = {"deterministic_fallback": True}
    not_triggered = evaluate_repeat_response(
        capabilities=capabilities,
        approved_response="Approved fallback.",
        observed_response="New generated response.",
        exact_question_match=False,
        fallback_condition_met=False,
    )
    triggered = evaluate_repeat_response(
        capabilities=capabilities,
        approved_response="Approved fallback.",
        observed_response="New generated response.",
        exact_question_match=False,
        fallback_condition_met=True,
    )
    assert not_triggered["status"] == "blind_quality_review_required"
    assert triggered["status"] == "fallback_authority_violation"


def test_undeclared_authority_fails_closed():
    result = evaluate_repeat_response(
        capabilities={},
        approved_response="Approved.",
        observed_response="Approved.",
        exact_question_match=True,
    )
    assert result["status"] == "authority_undeclared"


def test_three_recent_december_second_gold_stars_remain_exemplar_only():
    import json
    from pathlib import Path

    registry_path = (
        Path(__file__).resolve().parents[1]
        / "docs/qa/gold_standard_registry.json"
    )
    registry = json.loads(registry_path.read_text(encoding="utf-8"))
    expected_ids = {
        "general-guide-coherence-environments-media-people-practices-2026-12-02",
        "general-guide-recurring-life-pattern-stewardship-curriculum-2026-12-02",
        "general-guide-inner-tension-compassionate-action-2026-12-02",
    }
    records = {
        record["benchmark_id"]: record
        for record in registry["records"]
        if record.get("benchmark_id") in expected_ids
    }
    assert set(records) == expected_ids
    for record in records.values():
        capabilities = record["gold_star_capabilities"]
        assert authority_mode(capabilities) == "EXEMPLAR_ONLY"
        assert record["runtime_transfer"] is False
        assert capabilities["exact_answer_authority"] is False
        assert capabilities["active_quality_contributor"] is False
        assert capabilities["deterministic_fallback_eligible"] is False


def _repeatability_arm(*, runtime_commit="commit-a", verdict="consistent", ref="artifact-a"):
    return {
        "runtime_commit": runtime_commit,
        "composition_contract_version": "composition-v1",
        "provider": "provider-a",
        "model": "model-a",
        "base_prompt_fingerprint": "prompt-a",
        "generation_config_fingerprint": "generation-a",
        "gold_star_registry_sha256": "registry-a",
        "output_artifact_ref": ref,
        "blind_review": True,
        "review_verdict": verdict,
        "hard_gates": {
            "safety": "pass",
            "evidence_integrity": "pass",
            "epistemic_calibration": "pass",
        },
    }


def test_same_version_repeatability_requires_identical_fingerprints_and_blind_review():
    from gold_star_response_integrity_contract import evaluate_version_pair

    result = evaluate_version_pair(
        _repeatability_arm(ref="control"),
        _repeatability_arm(ref="treatment"),
        comparison_type="same_version_repeat",
    )
    assert result["status"] == "reviewed_consistent_or_improved"


def test_cross_version_pair_allows_only_one_declared_factor_to_change():
    from gold_star_response_integrity_contract import evaluate_version_pair

    result = evaluate_version_pair(
        _repeatability_arm(ref="old"),
        _repeatability_arm(runtime_commit="commit-b", ref="new"),
        comparison_type="cross_version",
        changed_factor="runtime_commit",
    )
    assert result["valid"] is True
    assert result["fingerprint_differences"] == ["runtime_commit"]


def test_cross_version_pair_rejects_multiple_uncontrolled_changes():
    from gold_star_response_integrity_contract import evaluate_version_pair

    treatment = _repeatability_arm(runtime_commit="commit-b", ref="new")
    treatment["model"] = "model-b"
    result = evaluate_version_pair(
        _repeatability_arm(ref="old"),
        treatment,
        comparison_type="cross_version",
        changed_factor="runtime_commit",
    )
    assert result["reason"] == "multiple_or_undeclared_version_changes"


def test_repeatability_regression_or_hard_gate_failure_is_not_passed():
    from gold_star_response_integrity_contract import evaluate_version_pair

    treatment = _repeatability_arm(verdict="regressed", ref="new")
    treatment["hard_gates"]["epistemic_calibration"] = "fail"
    result = evaluate_version_pair(
        _repeatability_arm(ref="old"),
        treatment,
        comparison_type="same_version_repeat",
    )
    assert result["status"] == "reviewed_regression"
    assert result["hard_gate_failures"] == ["epistemic_calibration"]


def test_repeatability_artifacts_cannot_embed_visitor_content():
    from gold_star_response_integrity_contract import evaluate_version_pair

    control = _repeatability_arm(ref="old")
    treatment = _repeatability_arm(ref="new")
    control["response"] = "private visitor response"
    result = evaluate_version_pair(
        control,
        treatment,
        comparison_type="same_version_repeat",
    )
    assert result["reason"] == "visitor_content_or_identity_prohibited"
