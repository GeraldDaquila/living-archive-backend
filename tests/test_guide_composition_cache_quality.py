"""Adversarial tests for final-boundary composition-cache admission."""
import time

import general_guide_composition as composition


def _clear_cache():
    with composition._COMPOSITION_CACHE_LOCK:
        composition._COMPOSITION_CACHE.clear()
    composition.discard_pending_composition_cache()


def _candidate(response="A substantive answer.", provider="fallback-provider"):
    return {
        "response": response,
        "provider": provider,
        "model": "fallback-model",
        "_provider_execution_verified": True,
    }


def _visitor_payload(response="A substantive answer.", floor_status="pass"):
    return {
        "ok": True,
        "intent": "TOPICAL_INQUIRY",
        "response": response,
        "response_provenance": {"class": "provider_composition"},
        "gold_star_v2_quality_floor": {
            "status": floor_status,
            "contract": "gold-star-v2",
        },
    }


def test_provider_fallback_during_outage_can_be_cached_only_after_final_floor_passes():
    _clear_cache()
    candidate = _candidate()
    candidate["_provider_health_state"] = "degraded"
    composition.stage_pending_composition_cache("fallback-key", candidate, "question")

    assert composition.commit_pending_composition_cache(
        "question", _visitor_payload(), 200
    ) is True

    entry = composition._get_validated_composition_cache_entry("fallback-key")
    assert entry is not None
    metadata = entry[2]
    assert metadata["quality_state"] == "verified"
    assert metadata["validation_status"] == "pass"
    assert metadata["provider"] == "fallback-provider"
    assert metadata["provider_outcome"] == "provider_verified"
    assert metadata["provider_health_state"] == "degraded"
    assert 200 <= metadata["http_status"] < 300


def test_provider_success_does_not_admit_semantically_rejected_response():
    _clear_cache()
    composition.stage_pending_composition_cache("rejected-key", _candidate(), "question")

    assert composition.commit_pending_composition_cache(
        "question", _visitor_payload(floor_status="fail"), 503
    ) is False
    assert "rejected-key" not in composition._COMPOSITION_CACHE


def test_provider_outage_or_transport_failure_does_not_admit_incomplete_response():
    _clear_cache()
    composition.stage_pending_composition_cache("outage-key", _candidate("Partial answer."), "question")

    assert composition.commit_pending_composition_cache(
        "question", _visitor_payload("Partial answer.", floor_status="fail"), 200
    ) is False
    assert "outage-key" not in composition._COMPOSITION_CACHE


def test_non_success_http_status_never_enters_verified_cache():
    _clear_cache()
    composition.stage_pending_composition_cache("http-key", _candidate(), "question")

    assert composition.commit_pending_composition_cache(
        "question", _visitor_payload(), 503
    ) is False
    assert "http-key" not in composition._COMPOSITION_CACHE


def test_final_boundary_mutation_prevents_caching_staged_candidate():
    _clear_cache()
    composition.stage_pending_composition_cache("mutated-key", _candidate(), "question")

    assert composition.commit_pending_composition_cache(
        "question", _visitor_payload("A different final answer."), 200
    ) is False
    assert "mutated-key" not in composition._COMPOSITION_CACHE


def test_legacy_entries_without_quality_receipt_are_evicted():
    _clear_cache()
    composition._COMPOSITION_CACHE["legacy-key"] = (
        time.monotonic(), _candidate()
    )

    assert composition._get_validated_composition_cache_entry("legacy-key") is None
    assert "legacy-key" not in composition._COMPOSITION_CACHE


def test_cached_response_digest_detects_post_admission_mutation():
    _clear_cache()
    composition.stage_pending_composition_cache("tamper-key", _candidate(), "question")
    assert composition.commit_pending_composition_cache(
        "question", _visitor_payload(), 200
    ) is True

    entry = composition._COMPOSITION_CACHE["tamper-key"]
    entry[1]["response"] = "Tampered answer."
    assert composition._get_validated_composition_cache_entry("tamper-key") is None
    assert "tamper-key" not in composition._COMPOSITION_CACHE


def test_late_verified_writer_does_not_overwrite_first_verified_entry():
    _clear_cache()
    composition.stage_pending_composition_cache("race-key", _candidate("First answer."), "question")
    assert composition.commit_pending_composition_cache(
        "question", _visitor_payload("First answer."), 200
    ) is True

    composition.stage_pending_composition_cache("race-key", _candidate("Second answer.", provider="other-provider"), "question")
    assert composition.commit_pending_composition_cache(
        "question", _visitor_payload("Second answer."), 200
    ) is True

    entry = composition._get_validated_composition_cache_entry("race-key")
    assert entry is not None
    assert entry[1]["response"] == "First answer."
    assert entry[1]["provider"] == "fallback-provider"


def test_quality_receipt_schema_mismatch_fails_closed():
    _clear_cache()
    composition.stage_pending_composition_cache("schema-key", _candidate(), "question")
    assert composition.commit_pending_composition_cache(
        "question", _visitor_payload(), 200
    ) is True

    entry = composition._COMPOSITION_CACHE["schema-key"]
    entry[2]["schema"] = "old-or-unknown-schema"
    assert composition._get_validated_composition_cache_entry("schema-key") is None


def test_request_mismatch_does_not_commit_staged_candidate():
    _clear_cache()
    composition.stage_pending_composition_cache("request-key", _candidate(), "original question")

    assert composition.commit_pending_composition_cache(
        "different question", _visitor_payload(), 200
    ) is False
    assert "request-key" not in composition._COMPOSITION_CACHE


def test_expired_verified_entry_is_evicted_before_reuse():
    _clear_cache()
    composition.stage_pending_composition_cache("expired-key", _candidate(), "question")
    assert composition.commit_pending_composition_cache(
        "question", _visitor_payload(), 200
    ) is True

    entry = composition._COMPOSITION_CACHE["expired-key"]
    expired_now = entry[0] + composition._COMPOSITION_CACHE_TTL_SECONDS + 1
    assert composition._get_validated_composition_cache_entry(
        "expired-key", now=expired_now
    ) is None
    assert "expired-key" not in composition._COMPOSITION_CACHE


def test_cache_hit_rejected_by_final_floor_is_evicted():
    _clear_cache()
    composition.stage_pending_composition_cache("cache-hit-key", _candidate(), "question")
    assert composition.commit_pending_composition_cache(
        "question", _visitor_payload(), 200
    ) is True

    cached = composition._get_validated_composition_cache_entry("cache-hit-key")
    assert cached is not None
    composition.mark_composition_cache_hit("cache-hit-key", cached[1], "question")

    assert composition.commit_pending_composition_cache(
        "question", _visitor_payload(floor_status="fail"), 503
    ) is False
    assert "cache-hit-key" not in composition._COMPOSITION_CACHE


def test_cache_hit_rewritten_after_retrieval_is_evicted_even_if_new_payload_passes():
    _clear_cache()
    composition.stage_pending_composition_cache("cache-rewrite-key", _candidate(), "question")
    assert composition.commit_pending_composition_cache(
        "question", _visitor_payload(), 200
    ) is True

    cached = composition._get_validated_composition_cache_entry("cache-rewrite-key")
    assert cached is not None
    composition.mark_composition_cache_hit("cache-rewrite-key", cached[1], "question")

    assert composition.commit_pending_composition_cache(
        "question", _visitor_payload("Rewritten answer."), 200
    ) is False
    assert "cache-rewrite-key" not in composition._COMPOSITION_CACHE


def test_valid_cache_hit_survives_final_boundary_revalidation():
    _clear_cache()
    composition.stage_pending_composition_cache("cache-valid-key", _candidate(), "question")
    assert composition.commit_pending_composition_cache(
        "question", _visitor_payload(), 200
    ) is True

    cached = composition._get_validated_composition_cache_entry("cache-valid-key")
    assert cached is not None
    composition.mark_composition_cache_hit("cache-valid-key", cached[1], "question")

    assert composition.commit_pending_composition_cache(
        "question", _visitor_payload(), 200
    ) is False
    assert "cache-valid-key" in composition._COMPOSITION_CACHE


def test_future_dated_cache_receipt_is_evicted():
    _clear_cache()
    composition.stage_pending_composition_cache("future-key", _candidate(), "question")
    assert composition.commit_pending_composition_cache(
        "question", _visitor_payload(), 200
    ) is True

    entry = composition._COMPOSITION_CACHE["future-key"]
    composition._COMPOSITION_CACHE["future-key"] = (
        time.monotonic() + 60, entry[1], entry[2]
    )
    assert composition._get_validated_composition_cache_entry("future-key") is None
    assert "future-key" not in composition._COMPOSITION_CACHE


def test_recomposition_after_cache_hit_evicts_previous_entry():
    _clear_cache()
    composition.stage_pending_composition_cache("recompose-key", _candidate(), "question")
    assert composition.commit_pending_composition_cache(
        "question", _visitor_payload(), 200
    ) is True

    cached = composition._get_validated_composition_cache_entry("recompose-key")
    assert cached is not None
    composition.mark_composition_cache_hit("recompose-key", cached[1], "question")

    composition.discard_pending_composition_cache()
    assert "recompose-key" not in composition._COMPOSITION_CACHE
