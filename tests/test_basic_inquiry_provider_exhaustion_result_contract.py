"""Regression tests for the provider-exhaustion deterministic recovery contract."""

import hashlib

import main


def test_missing_deterministic_recovery_is_normalized_without_attribute_error():
    result = main._normalize_basic_inquiry_recovery_result(None)

    assert isinstance(result, dict)
    assert result["response"] == ""
    assert result["provider"] == "rejected_non_substantive_recovery"
    assert result["model"] == "recovery-contract-empty"


def test_string_deterministic_recovery_is_wrapped_as_visitor_response():
    result = main._normalize_basic_inquiry_recovery_result("  A bounded answer.  ")

    assert result["response"] == "A bounded answer."
    assert result["provider"] == "bounded_string_recovery_normalized"
    assert result["recommendation"] is None


def test_dictionary_deterministic_recovery_is_preserved():
    original = {
        "response": "A complete answer.",
        "provider": "registered_recovery",
        "recommendation": None,
    }

    result = main._normalize_basic_inquiry_recovery_result(original)

    assert result is original
    assert result["response"] == "A complete answer."
    assert result["provider"] == "registered_recovery"

def test_provider_exhaustion_continues_when_deterministic_recovery_is_missing(monkeypatch):
    monkeypatch.setattr(
        main,
        "_basic_inquiry_round1_deterministic_response",
        lambda *args, **kwargs: None,
    )

    result = main._basic_inquiry_provider_exhaustion_response(
        "What is a practical starting point for a difficult decision?",
        {},
        {"context_blocks": ""},
    )

    assert isinstance(result, dict)
    assert isinstance(result.get("response"), str)
    assert isinstance(result.get("provider"), str) and result["provider"]

def test_deterministic_recovery_handles_available_recommendation_without_doorway():
    result = main._basic_inquiry_round1_deterministic_response(
        "What practical mechanisms can a small nonprofit use to implement accountability?",
        {},
        {"authoritative_doorway": None},
        recommendation_available=True,
    )

    assert isinstance(result, dict)
    assert isinstance(result.get("response"), str) and result["response"]
    assert result["recommendation"] is None
    assert result["doorway_url"] == ""



def test_rejected_provider_exhaustion_returns_explicit_nonempty_visitor_notice():
    result = main._provider_exhaustion_unavailable_result()

    assert result["response"]
    assert "could not produce a sufficiently reliable answer" in result["response"]
    assert result["provider"] == "rejected_non_substantive_recovery"
    assert result["model"] == "quality-gate-rejection"
    assert result["recommendation"] is None


def test_calibration_leadership_disagreement_recovery_has_legitimate_authority_boundary():
    result = main._seven_question_calibration_recovery(
        "What happens when the organization's leadership disagrees with the people affected by a decision? Who should have the final say?"
    )

    assert result is not None
    assert "governing documents" in result["response"]
    assert "not simply by the most senior person" in result["response"]
    assert result["provider"] == "bounded_leadership_affected_party_recovery"


def test_calibration_anti_retaliation_recovery_protects_dissent_and_independent_review():
    result = main._seven_question_calibration_recovery(
        "How can an organization protect people who challenge leadership decisions from retaliation or exclusion?"
    )

    assert result is not None
    assert "anti-retaliation" in result["response"]
    assert "independent" in result["response"]
    assert "appeal route" in result["response"]


def test_calibration_archive_resource_support_recovery_is_source_honest_and_linked():
    result = main._seven_question_calibration_recovery(
        "Which Living Archive principles or resources support these recommendations, and how do they inform the practical mechanisms you described?"
    )

    assert result is not None
    assert result["answer_basis"]["kind"] == "archive_supported"
    # Recovery deliberately cites only the one published source whose body was
    # retrieved and verified. Do not reintroduce unverified resource claims.
    assert len(result["evidence"]) == 1
    evidence = result["evidence"][0]
    assert evidence["url"] == "https://geralddaquila.com/2026/12/14/community-accountability-systems/"
    assert evidence["source_type"] == "canonical_archive"
    assert len(evidence["content_sha256"]) == 64
    assert all(char in "0123456789abcdef" for char in evidence["content_sha256"])
    assert evidence["content_chars"] > 0
    assert evidence["verification"] == "canonical_https_url_and_nonempty_source_body"
    assert evidence["id"] == hashlib.sha256(
        (evidence["url"] + "\n" + evidence["content_sha256"]).encode("utf-8")
    ).hexdigest()[:24]
    assert "not procedures quoted from the article" in result["response"]
    assert "Community Accountability Systems" in result["response"]
    assert "30-day pilot" in result["response"]


def test_calibration_recovery_is_used_by_the_deterministic_last_resort_path():
    result = main._basic_inquiry_round1_deterministic_response(
        "Which Living Archive principles or resources support these recommendations, and how do they inform the practical mechanisms you described?",
        {},
        {"context_blocks": ""},
    )

    assert result["provider"] == "bounded_archive_resource_support_recovery"
    assert result["response"]
