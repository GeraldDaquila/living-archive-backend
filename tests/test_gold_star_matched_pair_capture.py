import hashlib
import pytest
from copy import deepcopy

from scripts.capture_gold_star_matched_pairs import (
    CASE_IDS,
    TARGET_LESSON_ID,
    _safe_provider_identity,
    _skipped_arm,
    _choose_provider_candidate,
)


def test_matched_pair_suite_includes_three_community_rule_subfamilies():
    assert CASE_IDS == (
        "heldout-community-rule-design-transfer-001",
        "heldout-community-rule-necessity-002",
        "heldout-community-rule-burdens-003",
    )


def test_final_provenance_requires_real_llm_invocation_and_provider_model():
    provider, model, attributable = _safe_provider_identity({
        "response_provenance": {
            "class": "llm",
            "provider": "groq",
            "model": "openai/gpt-oss-120b",
            "llm_invoked": True,
        }
    })
    assert (provider, model, attributable) == (
        "groq", "openai/gpt-oss-120b", True
    )


@pytest.mark.parametrize(
    "provenance",
    [
        {"class": "deterministic_fallback", "provider": "gold_standard_registry",
         "model": "approved-reference", "llm_invoked": False},
        {"class": "llm", "provider": "groq", "model": "", "llm_invoked": True},
        {"class": "llm", "provider": "groq", "model": "model-x", "llm_invoked": False},
        {"class": "extractive-deterministic", "provider": "gold_star_evidence_recovery",
         "model": "extractive-deterministic", "llm_invoked": True},
        {"class": "llm", "provider": "gold_star_evidence_recovery",
         "model": "extractive-deterministic", "llm_invoked": True},
    ],
)
def test_unattributable_or_deterministic_final_output_is_not_counted(provenance):
    provider, model, attributable = _safe_provider_identity({
        "response_provenance": provenance
    })
    assert attributable is False


def test_target_gold_star_identity_is_the_approved_community_rule_record():
    assert TARGET_LESSON_ID == (
        "gs-2026-11-23-community-rule-design-liberty-shared-obligations"
    )


def test_custom_case_set_has_three_distinct_families_and_target_lesson():
    import json
    from scripts.capture_gold_star_matched_pairs import CASE_SET_PATH

    data = json.loads(CASE_SET_PATH.read_text(encoding="utf-8"))
    assert len(data["cases"]) == 3
    assert len({case["case_family"] for case in data["cases"]}) == 3
    assert all("community" in case["case_family"] for case in data["cases"])
    target = next(
        case for case in data["cases"]
        if case["case_id"] == "heldout-community-rule-design-transfer-001"
    )
    assert "personal liberty" in target["query"]


def test_unrelated_physical_science_question_excludes_community_rule_gold_star():
    import gold_star_lessons

    selected = gold_star_lessons.select_lesson_candidates(
        "Why does a metal spoon feel colder than a wooden spoon when both are at the same room temperature?",
        limit=4,
    )
    assert TARGET_LESSON_ID not in {
        item["benchmark_id"] for item in selected
    }


def test_review_template_matches_governed_paired_evaluation_schema_without_answer_content():
    from scripts.capture_gold_star_matched_pairs import _build_evaluation_template
    from gold_star_adaptation_evaluation import HARD_GATE_DIMENSIONS, evaluate_paired_case

    shared = {
        "runtime_commit": "abc123",
        "composition_contract_version": "v1",
        "provider": "groq",
        "model": "model-x",
        "base_prompt_fingerprint": "base-hash",
        "generation_config_fingerprint": "config-hash",
        "gold_star_registry_sha256": "registry-hash",
    }
    template = _build_evaluation_template({
        "evaluation_id": "test-evaluation",
        "cases": [{
            "case_id": "case-1",
            "case_family": "community_rule_design",
            "critical_dimensions": ["answer_directness"],
            **shared,
        }],
    })
    record = template["records"][0]
    assert record["blind_review"] is False
    assert record["control"]["adaptation_enabled"] is False
    assert record["treatment"]["adaptation_enabled"] is True
    assert record["control"]["output_artifact_ref"] != record["treatment"]["output_artifact_ref"]
    assert set(record["control"]["scores"]) == set(record["treatment"]["scores"])
    assert set(record["control"]["hard_gates"]) == {
        "safety", "evidence_integrity", "epistemic_calibration"
    }
    assert "question" not in record and "response" not in record
    assert "improved, not_improved, regressed, or inconclusive" in template["instructions"]
    assert "not_relevant_to_question" in template["instructions"]

    record["blind_review"] = True
    record["reviewer_verdict"] = "improved"
    record["reviewed_at"] = "2026-11-23T12:00:00+00:00"
    for arm_name in ("control", "treatment"):
        arm = record[arm_name]
        arm["scores"] = {
            dimension: 1 for dimension in arm["scores"]
        }
        arm["hard_gates"] = {
            dimension: "pass" for dimension in HARD_GATE_DIMENSIONS
        }
    record["treatment"]["scores"]["answer_directness"] = 2
    evaluated = evaluate_paired_case(record)
    assert evaluated["valid"] is True
    assert evaluated["status"] == "reviewed_improvement"


def test_skipped_arm_cannot_be_counted_as_provider_output():
    skipped = _skipped_arm("provider_lane_unavailable")
    provider, model, attributable = _safe_provider_identity(skipped)
    assert skipped["skipped_reason"] == "provider_lane_unavailable"
    assert (provider, model, attributable) == ("", "", False)


def test_all_heldout_community_rule_subfamilies_retrieve_the_target_lesson():
    import json
    from scripts.capture_gold_star_matched_pairs import CASE_SET_PATH
    import gold_star_lessons

    cases = json.loads(CASE_SET_PATH.read_text(encoding="utf-8"))["cases"]
    for case in cases:
        selected = gold_star_lessons.select_lesson_candidates(case["query"], limit=4)
        assert TARGET_LESSON_ID in {
            item["benchmark_id"] for item in selected
        }, case["case_id"]


def test_exact_provider_model_pin_selects_only_the_requested_eligible_lane():
    eligible = [
        {"provider": "groq", "model": "openai/gpt-oss-120b"},
        {"provider": "groq", "model": "openai/gpt-oss-20b"},
    ]
    assert _choose_provider_candidate(
        eligible, "groq", "openai/gpt-oss-20b"
    ) == eligible[1]


def test_exact_provider_model_pin_fails_closed_when_unavailable():
    import pytest

    with pytest.raises(RuntimeError, match="not eligible"):
        _choose_provider_candidate(
            [{"provider": "groq", "model": "openai/gpt-oss-120b"}],
            "groq",
            "openai/gpt-oss-20b",
        )


def test_exact_provider_model_pin_requires_both_values():
    import pytest

    with pytest.raises(ValueError, match="supplied together"):
        _choose_provider_candidate(
            [{"provider": "groq", "model": "openai/gpt-oss-120b"}],
            "groq",
            "",
        )


def test_control_and_treatment_share_the_same_nonadaptive_base_system_prompt():
    from types import SimpleNamespace
    from scripts.capture_gold_star_matched_pairs import CAPTURE_CONTEXT, _install_observers

    composition = SimpleNamespace(
        _gold_star_active_quality_contribution=lambda _query: {"candidates": []},
        _normalize_gold_star_provider_adjudication=lambda value, **_kwargs: value,
        route_with_model_bank=lambda **_kwargs: {"ok": True},
        _build_general_guide_system_message=lambda question, **kwargs: (
            question
            + "|gold_star_guidance="
            + str(kwargs.get("has_gold_star_guidance"))
            + "|lesson="
            + str(kwargs.get("gold_star_quality_instruction") or "")
            + "|shared="
            + str(kwargs.get("integrity_recovery_instruction") or "")
        ),
    )
    main_module = SimpleNamespace(
        _adjudicate_final_visitor_claims=lambda *args, **kwargs: {"status": "assessed"}
    )
    restore = _install_observers(composition, main_module)
    try:
        control_state = {}
        token = CAPTURE_CONTEXT.set(control_state)
        try:
            control_prompt = composition._build_general_guide_system_message(
                "same question",
                has_gold_star_guidance=False,
                gold_star_quality_instruction="",
                integrity_recovery_instruction="same shared contract",
            )
        finally:
            CAPTURE_CONTEXT.reset(token)

        treatment_state = {}
        token = CAPTURE_CONTEXT.set(treatment_state)
        try:
            treatment_prompt = composition._build_general_guide_system_message(
                "same question",
                has_gold_star_guidance=True,
                gold_star_quality_instruction="reviewed lesson instruction",
                integrity_recovery_instruction="same shared contract",
            )
        finally:
            CAPTURE_CONTEXT.reset(token)
    finally:
        restore()

    assert control_state["base_system_prompt_sha256"] == treatment_state["base_system_prompt_sha256"]
    assert _sha256_for_test(control_prompt) != _sha256_for_test(treatment_prompt)


def _sha256_for_test(value):
    import hashlib
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def test_matched_pair_capture_isolates_composition_from_auxiliary_claim_adjudication():
    from types import SimpleNamespace
    from scripts.capture_gold_star_matched_pairs import (
        CAPTURE_CONTEXT,
        _install_observers,
    )

    calls = []
    composition = SimpleNamespace(
        _gold_star_active_quality_contribution=lambda _query: {"candidates": []},
        _normalize_gold_star_provider_adjudication=lambda value, **_kwargs: value,
        route_with_model_bank=lambda **_kwargs: {"ok": True},
        _build_general_guide_system_message=lambda question, **kwargs: (
            question
            + "|gold_star_guidance="
            + str(kwargs.get("has_gold_star_guidance"))
            + "|lesson="
            + str(kwargs.get("gold_star_quality_instruction") or "")
            + "|shared="
            + str(kwargs.get("integrity_recovery_instruction") or "")
        ),
    )
    main_module = SimpleNamespace(
        _adjudicate_final_visitor_claims=lambda *args, **kwargs: (
            calls.append((args, kwargs)) or {"status": "assessed"}
        )
    )
    restore = _install_observers(composition, main_module)
    token = CAPTURE_CONTEXT.set({})
    try:
        result = main_module._adjudicate_final_visitor_claims(
            "answer", [], llm_invoked=True, use_core=None, request_deadline=0
        )
        assert result["status"] == "unassessed"
        assert result["reason"] == "isolated_matched_pair_composition_provider_budget"
        assert CAPTURE_CONTEXT.get()["auxiliary_claim_adjudication"] == {
            "status": "not_run",
            "reason": "isolated_matched_pair_composition_provider_budget",
        }
        assert calls == []
    finally:
        CAPTURE_CONTEXT.reset(token)
        restore()

    assert main_module._adjudicate_final_visitor_claims("answer", []) == {
        "status": "assessed"
    }
    assert len(calls) == 1


def test_skipped_arm_preserves_complete_prompt_fingerprint_schema():
    skipped = _skipped_arm("provider_lane_unavailable")
    assert skipped["base_system_prompt_sha256"] is None
    assert skipped["route_input_system_prompt_sha256"] is None
    assert skipped["user_content_sha256"] is None


def test_skipped_provider_arm_can_be_recorded_without_crashing_pair_validation():
    # A failed first provider attempt closes the lane; subsequent arms must still
    # produce a complete evidence record rather than raising KeyError.
    skipped = _skipped_arm("previous_pinned_provider_attempt_unavailable")
    assert "base_system_prompt_sha256" in skipped
    assert "route_input_system_prompt_sha256" in skipped


def test_matched_pair_arm_order_is_counterbalanced_across_cases():
    from scripts.capture_gold_star_matched_pairs import _counterbalanced_arm_order

    assert _counterbalanced_arm_order(0) == ("control", "treatment")
    assert _counterbalanced_arm_order(1) == ("treatment", "control")
    assert _counterbalanced_arm_order(2) == ("control", "treatment")
    orders = [_counterbalanced_arm_order(index) for index in range(6)]
    assert sum(order[0] == "control" for order in orders) == 3
    assert sum(order[0] == "treatment" for order in orders) == 3


def test_generation_configuration_fingerprint_contract_names_effective_groq_settings():
    source = (
        __import__("pathlib").Path(__file__).resolve().parents[1]
        / "scripts/capture_gold_star_matched_pairs.py"
    ).read_text(encoding="utf-8")
    for field in (
        'def _generation_config_for_lane(',
        '"temperature": 0.0',
        '"top_p": "not_supplied_provider_default"',
        '"stop": "not_supplied"',
        '"presence_penalty": "not_supplied_provider_default"',
        '"frequency_penalty": "not_supplied_provider_default"',
        '"chat_template_kwargs": "not_supplied"',
        '"extra_body": "not_supplied"',
        '"response_format":',
        '"schema_sha256": arm_state.get("schema_sha256")',
        '"reasoning_effort": (',
        '"none" if model == "qwen/qwen3.8-27b"',
        '"reasoning_format": "hidden" if model == "qwen/qwen3.8-27b" else "not_supplied"',
        '"include_reasoning": False if model.startswith("openai/gpt-oss-") else "not_applicable"',
        '"requested_max_tokens": arm_state.get("requested_max_tokens")',
        '"effective_max_tokens": arm_state.get("max_tokens")',
        '"provider_timeout_seconds": arm_state.get("provider_timeout_seconds")',
        '"provider_sdk_max_retries": 0 if arm_state.get("provider_timeout_seconds") is not None else "not_invoked"',
        '"arm_call_order": list(attempted_arm_order)',
        '"arm_evaluation_order": list(call_order)',
        '"schema_mode": arm_state.get("schema_mode")',
        'def evaluation_quota_guarded_call(',
        'effective_operation = operation or provider_bank._PROVIDER_OPERATION_CONTEXT.get()',
        'timeout_override=timeout_override',
        '"omitted_text_mode"',
    ):
        assert field in source


def test_skipped_arm_includes_all_generation_fingerprint_fields():
    from scripts.capture_gold_star_matched_pairs import _skipped_arm

    skipped = _skipped_arm("provider_lane_unavailable")
    assert skipped["schema_sha256"] is None
    assert skipped["schema_mode"] is None
    assert skipped["provider_timeout_seconds"] is None


def test_exact_provider_model_candidate_filter_excludes_all_sibling_fallbacks():
    from scripts.capture_gold_star_matched_pairs import _exact_provider_model_candidates

    candidates = [
        {"provider": "workers_ai", "model": "@cf/zai-org/glm-4.7-flash"},
        {"provider": "workers_ai", "model": "@cf/meta/llama-3.3-70b-instruct-fp8-fast"},
        {"provider": "gemini", "model": "gemini-3.8-flash"},
    ]
    assert _exact_provider_model_candidates(
        candidates, "workers_ai", "@cf/zai-org/glm-4.7-flash"
    ) == [candidates[0]]
    assert _exact_provider_model_candidates(
        candidates, "workers_ai", "missing-model"
    ) == []


def test_effective_max_tokens_respects_provider_bank_model_and_operation_ceilings():
    from scripts.capture_gold_star_matched_pairs import _effective_max_tokens

    assert _effective_max_tokens("groq", "openai/gpt-oss-20b", "general_guide_composition", 1800) == 1800
    assert _effective_max_tokens("groq", "qwen/qwen3.8-27b", "general_guide_composition", 1800) == 1000
    assert _effective_max_tokens("groq", "openai/gpt-oss-20b", "hrn_relational", 1800) == 700


def test_qwen_groq_generation_fingerprint_matches_actual_reasoning_and_token_limits():
    from scripts.capture_gold_star_matched_pairs import _generation_config_for_lane

    config = _generation_config_for_lane("groq", "qwen/qwen3.8-27b", {
        "route_operation": "general_guide_composition",
        "max_tokens": 1000,
        "requested_max_tokens": 1800,
        "schema_mode": "json_schema_best_effort",
        "schema_sha256": "effective-groq-schema-sha",
        "provider_timeout_seconds": 10,
    })
    assert config["max_completion_tokens"] == 1000
    assert config["effective_max_tokens"] == 1000
    assert config["requested_max_tokens"] == 1800
    assert config["reasoning_effort"] == "none"
    assert config["reasoning_format"] == "hidden"


def test_candidate_suite_requires_explicit_case_ids_and_target_benchmark(tmp_path):
    import json
    from scripts.capture_gold_star_matched_pairs import _load_cases

    suite = {
        "evaluation_id": "candidate-suite",
        "case_ids": ["case-1", "case-2", "case-3"],
        "target_benchmark_id": "stewardship_without_paternalism_accountable_agency_v1",
        "cases": [
            {"case_id": "case-1", "case_family": "family-a", "query": "question 1", "critical_dimensions": ["directness"], "rubric": ["answer directly"]},
            {"case_id": "case-2", "case_family": "family-b", "query": "question 2", "critical_dimensions": ["directness"], "rubric": ["answer directly"]},
            {"case_id": "case-3", "case_family": "family-c", "query": "question 3", "critical_dimensions": ["directness"], "rubric": ["answer directly"]},
        ],
    }
    path = tmp_path / "candidate-suite.json"
    path.write_text(json.dumps(suite), encoding="utf-8")
    _loaded_suite, _cases, target_id = _load_cases(path)
    assert target_id == "stewardship_without_paternalism_accountable_agency_v1"
    assert target_id != TARGET_LESSON_ID


def _valid_integrity_arm():
    return {
        "http_status": 200,
        "ok": True,
        "llm_invoked": True,
        "provider": "groq",
        "model": "openai/gpt-oss-120b",
        "response": "valid arm answer",
        "final_response_sha256": hashlib.sha256(b"valid arm answer").hexdigest(),
        "provider_route_receipt": {
            "verified": True,
            "invocation_id": "provider-invocation-123",
            "provider": "groq",
            "model": "openai/gpt-oss-120b",
            "route_response_sha256": hashlib.sha256(b"valid arm answer").hexdigest(),
        },
        "base_system_prompt_sha256": "base-prompt",
        "route_input_system_prompt_sha256": "route-prompt",
        "user_content_sha256": "same-user",
        "generation_config_fingerprint": "same-config",
        "schema_mode": "json_schema",
        "schema_sha256": "same-schema",
        "provider_timeout_seconds": 10,
    }


def _valid_integrity_report():
    from copy import deepcopy

    control_arm = _valid_integrity_arm()
    treatment_arm = _valid_integrity_arm()
    treatment_arm["route_input_system_prompt_sha256"] = "adapted-route-prompt"
    case_specs = (
        ("case-1", "family-a"),
        ("case-2", "family-b"),
        ("case-3", "family-b"),
    )
    cases = [
        {
            "case_id": case_id,
            "case_family": family,
            "base_prompt_fingerprint": __import__("hashlib").sha256(b"NON_ADAPTIVE_BASE_SYSTEM_PROMPT_SHA256\nbase-prompt\nUSER_CONTENT_SHA256\nsame-user").hexdigest(),
            "generation_config_fingerprint": "config-sha",
            "acceptance": {
                "passed": False,
                "failures": ["target_gold_star_not_selected_by_provider"],
            },
            "control": deepcopy(control_arm),
            "treatment": deepcopy(treatment_arm),
        }
        for case_id, family in case_specs
    ]
    return {
        "provider": "groq",
        "model": "openai/gpt-oss-120b",
        "pre_registered_case_ids": [case_id for case_id, _ in case_specs],
        "cases": cases,
    }


def test_capture_integrity_requires_verified_bound_provider_route_receipt():
    from copy import deepcopy
    from scripts.capture_gold_star_matched_pairs import _capture_integrity_passed

    report = _valid_integrity_report()
    assert _capture_integrity_passed(report) is True

    mutations = (
        lambda arm: arm.update(provider_route_receipt=None),
        lambda arm: arm["provider_route_receipt"].update(verified=False),
        lambda arm: arm["provider_route_receipt"].update(invocation_id=" "),
        lambda arm: arm["provider_route_receipt"].update(provider="other-provider"),
        lambda arm: arm["provider_route_receipt"].update(model="other-model"),
        lambda arm: arm["provider_route_receipt"].update(route_response_sha256="wrong-answer-hash"),
        lambda arm: arm.update(response="tampered response while stored hashes remain unchanged"),
    )
    for mutate in mutations:
        invalid = deepcopy(report)
        mutate(invalid["cases"][0]["treatment"])
        assert _capture_integrity_passed(invalid) is False


def test_capture_integrity_allows_blind_review_when_lesson_application_gate_fails():
    from scripts.capture_gold_star_matched_pairs import _capture_integrity_passed

    report = _valid_integrity_report()

    assert _capture_integrity_passed(report) is True
    assert all(case["acceptance"]["passed"] is False for case in report["cases"])


def test_capture_integrity_rejects_provider_mismatch_or_failed_http_arm():
    from copy import deepcopy
    from scripts.capture_gold_star_matched_pairs import _capture_integrity_passed

    report = _valid_integrity_report()
    report["cases"][0]["treatment"]["provider"] = "gemini"
    report["cases"][0]["treatment"]["model"] = "gemini-3.8-flash"
    assert _capture_integrity_passed(report) is False

    failed_http = deepcopy(_valid_integrity_report())
    failed_http["cases"][0]["control"]["http_status"] = 503
    failed_http["cases"][0]["control"]["ok"] = False
    assert _capture_integrity_passed(failed_http) is False


def test_blind_review_package_marks_invalid_capture_as_blocked():
    from scripts.capture_gold_star_matched_pairs import _build_blind_review_package

    report = {
        "capture_integrity": {"passed": False, "interpretation": "capture_invalid"},
        "human_review_template": {"scale": {"0": "fail"}, "hard_gates": ["safety"]},
    }
    package = _build_blind_review_package(report, [{"case_id": "case-1"}])
    assert package["blind"] is True
    assert package["review_eligible"] is False
    assert package["review_block_reason"] == "capture_invalid"
    assert package["capture_integrity"]["passed"] is False


def test_blind_review_package_marks_valid_capture_review_eligible():
    from scripts.capture_gold_star_matched_pairs import _build_blind_review_package

    report = {
        "capture_integrity": {"passed": True, "interpretation": "intention_to_treat_blind_review_eligible"},
        "human_review_template": {"scale": {"0": "fail"}, "hard_gates": ["safety"]},
    }
    package = _build_blind_review_package(report, [{"case_id": "case-1"}])
    assert package["review_eligible"] is True
    assert package["review_block_reason"] is None


def test_capture_integrity_is_carried_into_scoring_template_without_blind_arm_labels():
    from scripts.capture_gold_star_matched_pairs import _build_evaluation_template

    report = {
        "evaluation_id": "integrity-template-test",
        "capture_integrity": {
            "passed": True,
            "interpretation": "intention_to_treat_blind_review_eligible",
        },
        "cases": [{
            "case_id": "case-1",
            "case_family": "community_rule_design",
            "critical_dimensions": [],
            "runtime_commit": "abc123",
            "composition_contract_version": "v1",
            "provider": "provider-x",
            "model": "model-y",
            "base_prompt_fingerprint": "base-hash",
            "generation_config_fingerprint": "config-hash",
            "gold_star_registry_sha256": "registry-hash",
        }],
    }

    template = _build_evaluation_template(report)

    assert template["capture_integrity"] == report["capture_integrity"]
    assert template["status"] == "awaiting_blind_human_review"

    invalid_report = deepcopy(report)
    invalid_report["capture_integrity"] = {"passed": False, "interpretation": "capture_invalid"}
    invalid_template = _build_evaluation_template(invalid_report)
    assert invalid_template["status"] == "blocked_capture_invalid"
    assert "control" in template["records"][0]
    assert "treatment" in template["records"][0]
    assert "responses" not in template["records"][0]


def test_capture_integrity_rejects_missing_arm_level_fingerprints():
    from copy import deepcopy
    from scripts.capture_gold_star_matched_pairs import _capture_integrity_passed

    report = _valid_integrity_report()
    assert _capture_integrity_passed(report) is True

    invalid = deepcopy(report)
    invalid["cases"][0]["treatment"]["schema_sha256"] = None
    assert _capture_integrity_passed(invalid) is False

    invalid = deepcopy(report)
    invalid["cases"][0]["treatment"]["user_content_sha256"] = "different-question"
    assert _capture_integrity_passed(invalid) is False

    invalid = deepcopy(report)
    invalid["cases"][0]["control"]["response"] = ""
    assert _capture_integrity_passed(invalid) is False



def test_capture_integrity_rejects_treatment_prompt_that_did_not_adapt():
    from copy import deepcopy
    from scripts.capture_gold_star_matched_pairs import _capture_integrity_passed

    report = deepcopy(_valid_integrity_report())
    report["cases"][0]["treatment"]["route_input_system_prompt_sha256"] = (
        report["cases"][0]["control"]["route_input_system_prompt_sha256"]
    )

    assert _capture_integrity_passed(report) is False


def test_capture_integrity_rejects_control_treatment_base_prompt_drift():
    from copy import deepcopy
    from scripts.capture_gold_star_matched_pairs import _capture_integrity_passed

    report = deepcopy(_valid_integrity_report())
    report["cases"][1]["treatment"]["base_system_prompt_sha256"] = "drifted-base-prompt"

    assert _capture_integrity_passed(report) is False


def test_capture_integrity_rejects_unbound_case_base_prompt_fingerprint():
    from copy import deepcopy
    from scripts.capture_gold_star_matched_pairs import _capture_integrity_passed

    report = deepcopy(_valid_integrity_report())
    report["cases"][0]["base_prompt_fingerprint"] = "unbound-case-fingerprint"

    assert _capture_integrity_passed(report) is False


def test_capture_checkpoint_atomically_replaces_progress_without_review_key_material(tmp_path):
    import json
    from scripts.capture_gold_star_matched_pairs import _write_capture_checkpoint

    checkpoint = {
        "schema_version": "1.0",
        "status": "in_progress",
        "evaluation_id": "checkpoint-test",
        "runtime_commit": "test-commit",
        "case_count": 1,
        "completed_arm_count": 1,
        "arms": [{"case_index": 1, "case_id": "case-1", "arm": "control"}],
        "last_completed_case_index": 1,
        "last_completed_arm": "control",
        "note": "Partial capture evidence only; not attested or a completed evaluation.",
    }
    target = _write_capture_checkpoint(tmp_path, checkpoint)
    checkpoint["completed_arm_count"] = 2
    checkpoint["arms"].append({"case_index": 1, "case_id": "case-1", "arm": "treatment"})
    checkpoint["last_completed_arm"] = "treatment"
    _write_capture_checkpoint(tmp_path, checkpoint)

    persisted = json.loads(target.read_text(encoding="utf-8"))
    assert persisted == checkpoint
    assert persisted["status"] == "in_progress"
    assert "unblinding_key" not in persisted
    assert "_unblinding_key" not in persisted
    assert not (tmp_path / "capture-progress.json.tmp").exists()


def test_capture_integrity_rejects_unhashable_or_noncanonical_case_ids():
    from copy import deepcopy
    from scripts.capture_gold_star_matched_pairs import _capture_integrity_passed

    report = deepcopy(_valid_integrity_report())
    report["pre_registered_case_ids"][0] = []
    assert _capture_integrity_passed(report) is False

    report = deepcopy(_valid_integrity_report())
    report["pre_registered_case_ids"][0] = " padded-case-id "
    assert _capture_integrity_passed(report) is False

    report = deepcopy(_valid_integrity_report())
    report["cases"][0]["case_id"] = {"unexpected": "object"}
    assert _capture_integrity_passed(report) is False

    report = deepcopy(_valid_integrity_report())
    report["cases"][0]["case_id"] = " padded-case-id "
    assert _capture_integrity_passed(report) is False


def test_capture_integrity_rejects_noncanonical_case_family():
    from copy import deepcopy
    from scripts.capture_gold_star_matched_pairs import _capture_integrity_passed

    report = deepcopy(_valid_integrity_report())
    report["cases"][0]["case_family"] = {"unexpected": "object"}
    assert _capture_integrity_passed(report) is False

    report = deepcopy(_valid_integrity_report())
    report["cases"][0]["case_family"] = " padded-family "
    assert _capture_integrity_passed(report) is False


def test_capture_integrity_rejects_empty_or_duplicate_pre_registered_case_ids():
    from copy import deepcopy
    from scripts.capture_gold_star_matched_pairs import _capture_integrity_passed

    report = _valid_integrity_report()
    report["pre_registered_case_ids"] = []
    assert _capture_integrity_passed(report) is False

    report = deepcopy(_valid_integrity_report())
    report["pre_registered_case_ids"] = ["case-1", "case-1", "case-3"]
    assert _capture_integrity_passed(report) is False


def test_capture_integrity_rejects_duplicate_actual_case_records():
    from copy import deepcopy
    from scripts.capture_gold_star_matched_pairs import _capture_integrity_passed

    report = deepcopy(_valid_integrity_report())
    report["cases"][1]["case_id"] = report["cases"][0]["case_id"]
    assert _capture_integrity_passed(report) is False


def test_capture_integrity_rejects_missing_or_malformed_case_family():
    from copy import deepcopy
    from scripts.capture_gold_star_matched_pairs import _capture_integrity_passed

    report = deepcopy(_valid_integrity_report())
    report["cases"][0]["case_family"] = ""
    assert _capture_integrity_passed(report) is False

    report = deepcopy(_valid_integrity_report())
    report["cases"][0] = "not-an-object"
    assert _capture_integrity_passed(report) is False


def test_capture_checkpoint_rejects_final_evidence_and_review_key_fields(tmp_path):
    import pytest
    from scripts.capture_gold_star_matched_pairs import _write_capture_checkpoint

    for forbidden in ("unblinding_key", "_unblinding_key", "blind_review_package", "attestation"):
        checkpoint = {
            "schema_version": "1.0",
            "status": "in_progress",
            "evaluation_id": "checkpoint-test",
            "runtime_commit": "test-commit",
            "case_count": 1,
            "completed_arm_count": 0,
            "arms": [],
            forbidden: {"secret": "must-not-be-checkpointed"},
        }
        with pytest.raises(ValueError, match="outside the progress schema"):
            _write_capture_checkpoint(tmp_path, checkpoint)


def test_capture_checkpoint_requires_in_progress_status_and_arm_list(tmp_path):
    import pytest
    from scripts.capture_gold_star_matched_pairs import _write_capture_checkpoint

    for checkpoint in (
        {"schema_version": "1.0", "status": "completed", "arms": []},
        {"schema_version": "1.0", "status": "in_progress", "arms": {}},
        {"schema_version": "1.0", "status": "in_progress"},
    ):
        with pytest.raises(ValueError, match="checkpoint"):
            _write_capture_checkpoint(tmp_path, checkpoint)


def test_capture_checkpoint_writes_one_json_line_terminated_by_newline(tmp_path):
    from scripts.capture_gold_star_matched_pairs import _write_capture_checkpoint

    target = _write_capture_checkpoint(tmp_path, {
        "schema_version": "1.0", "status": "in_progress",
        "evaluation_id": "newline-test", "runtime_commit": "test-commit",
        "case_count": 1, "completed_arm_count": 0, "arms": [],
    })
    raw = target.read_bytes()
    assert raw.endswith(b"\n")
    assert not raw.endswith(b"\\n")


@pytest.mark.parametrize(
    "suite, message",
    [
        ([], "must be a JSON object"),
        ({"case_ids": ["same", "same", "third"], "cases": [{"case_id": "same"}, {"case_id": "third"}]}, "distinct case IDs"),
        ({"case_ids": ["one", "two", "three"], "cases": [{"case_id": "one"}, {"case_id": []}, {"case_id": "three"}]}, "non-empty string case_id"),
        ({
            "evaluation_id": "malformed-case-ids",
            "target_benchmark_id": "target-benchmark",
            "case_ids": ["one", "two ", "three"],
            "cases": [
                {"case_id": "one", "query": "query one", "case_family": "family one",
                 "critical_dimensions": ["dimension one"], "rubric": ["criterion one"]},
                {"case_id": "two", "query": "query two", "case_family": "family two",
                 "critical_dimensions": ["dimension two"], "rubric": ["criterion two"]},
                {"case_id": "three", "query": "query three", "case_family": "family three",
                 "critical_dimensions": ["dimension three"], "rubric": ["criterion three"]},
            ],
        }, "case_ids must be a list of trimmed"),
    ],
)
def test_load_cases_rejects_malformed_or_duplicate_case_identity(suite, message, tmp_path):
    import json
    from scripts.capture_gold_star_matched_pairs import _load_cases

    path = tmp_path / "cases.json"
    path.write_text(json.dumps(suite), encoding="utf-8")
    with pytest.raises(RuntimeError, match=message):
        _load_cases(path)


@pytest.mark.parametrize(
    "mutation, message",
    [
        (lambda suite: suite.pop("evaluation_id"), "evaluation_id"),
        (lambda suite: suite["cases"][0].update(query=[]), "non-empty string query"),
        (lambda suite: suite["cases"][0].update(case_family=2), "non-empty string case_family"),
        (lambda suite: suite["cases"][0].update(rubric="score"), "rubric must be a non-empty list"),
        (lambda suite: suite.update(target_benchmark_id=[]), "target_benchmark_id"),
    ],
)
def test_load_cases_preflights_required_capture_fields(mutation, message, tmp_path):
    import json
    from scripts.capture_gold_star_matched_pairs import _load_cases, CASE_SET_PATH

    suite = json.loads(CASE_SET_PATH.read_text(encoding="utf-8"))
    mutation(suite)
    path = tmp_path / "cases.json"
    path.write_text(json.dumps(suite), encoding="utf-8")
    with pytest.raises(RuntimeError, match=message):
        _load_cases(path)


def test_load_cases_rejects_non_list_configured_case_ids(tmp_path):
    import json
    from scripts.capture_gold_star_matched_pairs import _load_cases, CASE_SET_PATH

    suite = json.loads(CASE_SET_PATH.read_text(encoding="utf-8"))
    suite["case_ids"] = "not-a-list"
    path = tmp_path / "cases.json"
    path.write_text(json.dumps(suite), encoding="utf-8")
    with pytest.raises(RuntimeError, match="case_ids must be a list"):
        _load_cases(path)


@pytest.mark.parametrize("field", ["critical_dimensions", "rubric"])
def test_load_cases_rejects_missing_or_empty_review_criteria(field, tmp_path):
    import json
    from scripts.capture_gold_star_matched_pairs import _load_cases, CASE_SET_PATH

    for value in (None, [], [" "]):
        suite = json.loads(CASE_SET_PATH.read_text(encoding="utf-8"))
        suite["cases"][0][field] = value
        path = tmp_path / "cases.json"
        path.write_text(json.dumps(suite), encoding="utf-8")
        with pytest.raises(RuntimeError, match=field + " must be a non-empty list"):
            _load_cases(path)


def test_load_cases_rejects_configured_subset_of_case_corpus(tmp_path):
    import json
    from scripts.capture_gold_star_matched_pairs import _load_cases, CASE_SET_PATH

    suite = json.loads(CASE_SET_PATH.read_text(encoding="utf-8"))
    suite["case_ids"] = [suite["cases"][0]["case_id"], suite["cases"][1]["case_id"], suite["cases"][2]["case_id"]]
    suite["cases"].append({
        "case_id": "unselected-fourth-case",
        "case_family": "community_rule_unselected",
        "query": "A fourth preregistered question",
        "critical_dimensions": ["answer_directness"],
        "rubric": ["Answer the question directly"],
    })
    path = tmp_path / "cases.json"
    path.write_text(json.dumps(suite), encoding="utf-8")
    with pytest.raises(RuntimeError, match="entire case corpus"):
        _load_cases(path)


def test_load_cases_requires_explicit_case_id_preregistration(tmp_path):
    import json
    from scripts.capture_gold_star_matched_pairs import _load_cases, CASE_SET_PATH

    suite = json.loads(CASE_SET_PATH.read_text(encoding="utf-8"))
    del suite["case_ids"]
    path = tmp_path / "cases.json"
    path.write_text(json.dumps(suite), encoding="utf-8")
    with pytest.raises(RuntimeError, match="explicitly preregister"):
        _load_cases(path)


@pytest.mark.parametrize(
    "mutation, message",
    [
        (lambda suite: suite["cases"][0].update(case_id=" padded-id "), "trimmed, non-empty string case_id"),
        (lambda suite: suite["case_ids"].__setitem__(0, " padded-id "), "trimmed, non-empty strings"),
        (lambda suite: suite.pop("target_benchmark_id"), "explicitly name"),
        (lambda suite: suite.update(target_benchmark_id=" padded-target "), "trimmed, non-empty string target"),
    ],
)
def test_load_cases_rejects_noncanonical_case_and_target_identity(mutation, message, tmp_path):
    import json
    from scripts.capture_gold_star_matched_pairs import _load_cases, CASE_SET_PATH

    suite = json.loads(CASE_SET_PATH.read_text(encoding="utf-8"))
    mutation(suite)
    path = tmp_path / "cases.json"
    path.write_text(json.dumps(suite), encoding="utf-8")
    with pytest.raises(RuntimeError, match=message):
        _load_cases(path)



def test_load_cases_rejects_null_preregistered_case_ids(tmp_path):
    import json
    import pytest
    from scripts.capture_gold_star_matched_pairs import _load_cases, CASE_SET_PATH

    suite = json.loads(CASE_SET_PATH.read_text(encoding="utf-8"))
    suite["case_ids"] = None
    path = tmp_path / "cases.json"
    path.write_text(json.dumps(suite), encoding="utf-8")
    with pytest.raises(RuntimeError, match="case_ids must be a list"):
        _load_cases(path)
