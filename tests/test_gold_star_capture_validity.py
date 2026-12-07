"""Tests against the actual matched-pair capture runner arm schema."""
from scripts.gold_star_capture_validity import arm_validity, arm_attempt_history_warnings, pair_validity


def valid_arm():
    response = "A nonempty answer."
    import hashlib
    digest = hashlib.sha256(response.encode()).hexdigest()
    return {
        "http_status": 200,
        "ok": True,
        "response": response,
        "final_response_sha256": digest,
        "provider": "groq",
        "model": "openai/gpt-oss-120b",
        "llm_invoked": True,
        "provider_route_receipt": {
            "verified": True, "invocation_id": "req-1",
            "provider": "groq", "model": "openai/gpt-oss-120b",
            "route_response_sha256": digest, "route_response_present": True,
        },
        "response_provenance": {"class": "llm", "fallback_used": False, "recovery_used": False},
        "provider_boundary_attempts": [{
            "provider_invoked": True, "provider": "groq",
            "model": "openai/gpt-oss-120b",
            "outcome": "provider_response", "fallback_reason": None,
        }],
        "candidate_id": "candidate-95",
        "candidate_sha256": "a" * 64,
        "candidate_injected": False,
    }


def test_actual_capture_runner_clean_arm_passes():
    assert arm_validity(
        valid_arm(), expected_provider="groq", expected_model="openai/gpt-oss-120b"
    ) == []


def test_empty_and_recovery_arm_fails_closed():
    arm = valid_arm()
    arm["response"] = ""
    arm["response_provenance"] = {"class": "provider_assisted_recovery", "fallback_reason": "provider down"}
    arm["provider_route_receipt"] = {}
    failures = arm_validity(
        arm, expected_provider="groq", expected_model="openai/gpt-oss-120b"
    )
    assert "empty_final_response" in failures
    assert "provider_route_receipt_unverified" in failures
    assert "final_provenance_class_not_clean_llm" in failures
    assert "final_response_fallback_reason_present" in failures


def test_provider_route_response_must_match_final_answer():
    arm = valid_arm()
    arm["provider_route_receipt"]["route_response_sha256"] = "different"
    failures = arm_validity(
        arm, expected_provider="groq", expected_model="openai/gpt-oss-120b"
    )
    assert "provider_vs_final_response_hash_mismatch" in failures


def test_same_lane_failed_attempt_is_reported_but_does_not_disqualify_verified_final():
    arm = valid_arm()
    arm["provider_boundary_attempts"].append({
        "provider_invoked": True, "provider": "groq",
        "model": "openai/gpt-oss-120b", "outcome": "timeout",
        "fallback_reason": "retry_after_timeout",
    })
    failures = arm_validity(
        arm, expected_provider="groq", expected_model="openai/gpt-oss-120b"
    )
    assert failures == []
    assert "provider_attempt_nonresponse_before_or_alongside_success" in arm_attempt_history_warnings(arm)


def test_pair_requires_treatment_only_injection_and_both_clean_arms():
    control, treatment = valid_arm(), valid_arm()
    treatment["candidate_injected"] = True
    result = pair_validity(
        {"control": control, "treatment": treatment},
        expected_provider="groq", expected_model="openai/gpt-oss-120b"
    )
    assert result["valid_for_provider_attributable_scoring"] is True


def test_missing_treatment_injection_fails_pair():
    control, treatment = valid_arm(), valid_arm()
    result = pair_validity(
        {"control": control, "treatment": treatment},
        expected_provider="groq", expected_model="openai/gpt-oss-120b"
    )
    assert result["valid_for_provider_attributable_scoring"] is False
    assert "candidate_treatment_only_injection_not_verified" in result["pair_failures"]



def test_transient_same_lane_failure_is_warning_not_final_answer_invalidity():
    arm = valid_arm()
    arm["provider_boundary_attempts"].insert(0, {
        "provider_invoked": True,
        "provider": "groq",
        "model": "openai/gpt-oss-120b",
        "outcome": "timeout",
        "fallback_reason": "retry_after_timeout",
        "operation": "general_guide_composition",
    })
    assert arm_validity(
        arm, expected_provider="groq", expected_model="openai/gpt-oss-120b"
    ) == []
    assert arm_attempt_history_warnings(arm) == [
        "provider_attempt_fallback_or_retry_reason_recorded",
        "provider_attempt_nonresponse_before_or_alongside_success",
    ]


def test_attempt_lane_substitution_invalidates_arm():
    arm = valid_arm()
    arm["provider_boundary_attempts"].insert(0, {
        "provider_invoked": True,
        "provider": "other-provider",
        "model": "other-model",
        "outcome": "provider_response",
        "fallback_reason": None,
        "operation": "general_guide_composition",
    })
    failures = arm_validity(
        arm, expected_provider="groq", expected_model="openai/gpt-oss-120b"
    )
    assert "provider_boundary_attempt_provider_mismatch" in failures
    assert "provider_boundary_attempt_model_mismatch" in failures



def test_normal_attempt_started_then_provider_response_has_no_failure_warning():
    arm = valid_arm()
    arm["provider_boundary_attempts"].insert(0, {
        "provider_invoked": True,
        "provider": "groq",
        "model": "openai/gpt-oss-120b",
        "outcome": "attempt_started",
        "fallback_reason": None,
        "operation": "general_guide_composition",
    })
    assert arm_validity(
        arm, expected_provider="groq", expected_model="openai/gpt-oss-120b"
    ) == []
    assert arm_attempt_history_warnings(arm) == []


def test_rewritten_final_answer_after_provider_route_is_invalid():
    arm = valid_arm()
    arm["response"] = "Recovered or rewritten final answer."
    arm["final_response_sha256"] = "final-hash-does-not-match-provider-route"
    arm["response_provenance"] = {
        "class": "provider_assisted_recovery",
        "provider": "groq",
        "model": "openai/gpt-oss-120b",
        "llm_invoked": False,
        "fallback_used": True,
        "recovery_used": True,
    }
    failures = arm_validity(
        arm, expected_provider="groq", expected_model="openai/gpt-oss-120b"
    )
    assert "provider_vs_final_response_hash_mismatch" in failures
    assert "final_provenance_class_not_clean_llm" in failures
    assert "final_response_recovery_or_fallback" in failures



def test_verified_receipt_without_successful_boundary_event_fails_closed():
    arm = valid_arm()
    arm["provider_boundary_attempts"] = [{
        "provider_invoked": True,
        "provider": "groq",
        "model": "openai/gpt-oss-120b",
        "outcome": "timeout",
        "fallback_reason": "timeout",
    }]
    failures = arm_validity(
        arm, expected_provider="groq", expected_model="openai/gpt-oss-120b"
    )
    assert "provider_boundary_success_not_observed" in failures


def test_missing_boundary_history_fails_closed():
    arm = valid_arm()
    arm.pop("provider_boundary_attempts")
    failures = arm_validity(
        arm, expected_provider="groq", expected_model="openai/gpt-oss-120b"
    )
    assert "provider_boundary_success_not_observed" in failures

def test_pair_rejects_candidate_injection_leaking_into_control():
    control, treatment = valid_arm(), valid_arm()
    control["candidate_injected"] = True
    treatment["candidate_injected"] = True
    result = pair_validity(
        {"control": control, "treatment": treatment},
        expected_provider="groq", expected_model="openai/gpt-oss-120b"
    )
    assert result["valid_for_provider_attributable_scoring"] is False
    assert "candidate_treatment_only_injection_not_verified" in result["pair_failures"]


def test_pair_rejects_candidate_hash_mismatch_between_arms():
    control, treatment = valid_arm(), valid_arm()
    treatment["candidate_injected"] = True
    treatment["candidate_sha256"] = "different-candidate-hash"
    result = pair_validity(
        {"control": control, "treatment": treatment},
        expected_provider="groq", expected_model="openai/gpt-oss-120b"
    )
    assert result["valid_for_provider_attributable_scoring"] is False
    assert "candidate_treatment_only_injection_not_verified" in result["pair_failures"]


def test_pair_rejects_invalid_control_arm_even_when_treatment_is_clean():
    control, treatment = valid_arm(), valid_arm()
    treatment["candidate_injected"] = True
    control["llm_invoked"] = False
    result = pair_validity(
        {"control": control, "treatment": treatment},
        expected_provider="groq", expected_model="openai/gpt-oss-120b"
    )
    assert result["valid_for_provider_attributable_scoring"] is False
    assert "capture_runner_not_attributable_llm" in result["control_failures"]


def test_pair_rejects_candidate_id_not_matching_loaded_contract():
    control, treatment = valid_arm(), valid_arm()
    treatment["candidate_injected"] = True
    result = pair_validity(
        {"control": control, "treatment": treatment},
        expected_provider="groq", expected_model="openai/gpt-oss-120b",
        expected_candidate_id="registered-candidate",
        expected_candidate_sha256="a" * 64,
    )
    assert result["valid_for_provider_attributable_scoring"] is False
    assert "candidate_identity_does_not_match_registered_contract" in result["pair_failures"]


def test_pair_rejects_candidate_hash_not_matching_loaded_contract():
    control, treatment = valid_arm(), valid_arm()
    treatment["candidate_injected"] = True
    result = pair_validity(
        {"control": control, "treatment": treatment},
        expected_provider="groq", expected_model="openai/gpt-oss-120b",
        expected_candidate_id="candidate-95",
        expected_candidate_sha256="b" * 64,
    )
    assert result["valid_for_provider_attributable_scoring"] is False
    assert "candidate_hash_does_not_match_registered_contract" in result["pair_failures"]


def test_pair_rejects_malformed_candidate_sha256():
    control, treatment = valid_arm(), valid_arm()
    treatment["candidate_injected"] = True
    treatment["candidate_sha256"] = "abc123"
    result = pair_validity(
        {"control": control, "treatment": treatment},
        expected_provider="groq", expected_model="openai/gpt-oss-120b",
    )
    assert result["valid_for_provider_attributable_scoring"] is False
    assert "candidate_sha256_not_valid_digest" in result["pair_failures"]
