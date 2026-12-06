"""Tests for fail-closed Gold Star pair validity classification."""
from scripts.gold_star_capture_validity import arm_validity, pair_validity


def valid_arm():
    return {
        "response": "A nonempty answer.",
        "provider_route_receipt": {
            "verified": True, "invocation_id": "req-1",
            "provider": "groq", "model": "openai/gpt-oss-120b",
            "route_response_present": True,
        },
        "response_provenance": {
            "llm_invoked": True, "class": "llm",
            "fallback_used": False, "recovery_used": False,
        },
    }


def test_clean_provider_arm_passes():
    assert arm_validity(
        valid_arm(), expected_provider="groq", expected_model="openai/gpt-oss-120b"
    ) == []


def test_empty_response_without_receipt_fails_closed():
    arm = {
        "response": "",
        "provider_route_receipt": {},
        "response_provenance": {},
    }
    failures = arm_validity(
        arm, expected_provider="groq", expected_model="openai/gpt-oss-120b"
    )
    assert "empty_final_response" in failures
    assert "provider_route_receipt_unverified" in failures
    assert "final_provenance_not_llm" in failures


def test_recovery_answer_cannot_pass_as_provider_generated():
    arm = valid_arm()
    arm["response_provenance"] = {
        "llm_invoked": False, "class": "provider_assisted_recovery",
        "fallback_used": True, "fallback_reason": "provider unavailable",
    }
    failures = arm_validity(
        arm, expected_provider="groq", expected_model="openai/gpt-oss-120b"
    )
    assert "final_provenance_not_llm" in failures
    assert "final_provenance_class_not_clean_llm" in failures
    assert "final_response_recovery_or_fallback" in failures
    assert "final_response_fallback_reason_present" in failures


def test_pair_requires_treatment_only_candidate_injection_and_both_clean_arms():
    control = valid_arm()
    treatment = valid_arm()
    for arm in (control, treatment):
        arm["candidate_id"] = "candidate-95"
        arm["candidate_sha256"] = "abc123"
    treatment["candidate_injected"] = True
    record = {"control": control, "treatment": treatment}
    result = pair_validity(
        record, expected_provider="groq", expected_model="openai/gpt-oss-120b"
    )
    assert result["valid_for_provider_attributable_scoring"] is True


def test_missing_treatment_injection_fails_pair():
    control = valid_arm()
    treatment = valid_arm()
    for arm in (control, treatment):
        arm["candidate_id"] = "candidate-95"
        arm["candidate_sha256"] = "abc123"
    result = pair_validity(
        {"control": control, "treatment": treatment},
        expected_provider="groq", expected_model="openai/gpt-oss-120b"
    )
    assert result["valid_for_provider_attributable_scoring"] is False
    assert "candidate_treatment_only_injection_not_verified" in result["pair_failures"]
