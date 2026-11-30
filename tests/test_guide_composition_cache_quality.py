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


# Cross-scale Archive recommendation reconciliation — focused task regressions.
def test_cross_scale_reconciliation_exact_visitor_question_is_classified():
    from cross_scale_recommendation_reconciliation import (
        is_cross_scale_recommendation_reconciliation_question,
    )

    query = (
        "Two Archive texts offer different recommendations because one addresses "
        "local repair and the other civilizational redesign. How should the Guide "
        "test whether they conflict, complement one another, or apply at different scales?"
    )
    assert is_cross_scale_recommendation_reconciliation_question(query)


def test_cross_scale_reconciliation_method_recovery_and_final_boundary():
    from cross_scale_recommendation_reconciliation import (
        cross_scale_reconciliation_recovery,
        enforce_cross_scale_reconciliation_payload,
        has_cross_scale_reconciliation_method,
    )

    query = (
        "Two Archive texts offer different recommendations because one addresses "
        "local repair and the other civilizational redesign. How should the Guide "
        "test whether they conflict, complement one another, or apply at different scales?"
    )
    answer = cross_scale_reconciliation_recovery()
    assert has_cross_scale_reconciliation_method(answer)
    assert "does not identify the two texts" in answer
    assert "no conclusion" in answer

    payload = {
        "response": "The Guide could not provide an answer that met its response standards. Please try rephrasing your question.",
        "answer": "The Guide could not provide an answer that met its response standards. Please try rephrasing your question.",
        "answer_basis": {"kind": "unknown"},
        "recommendation": None,
    }
    corrected = enforce_cross_scale_reconciliation_payload(query, payload)
    assert corrected is not payload
    assert has_cross_scale_reconciliation_method(corrected["response"])
    assert corrected["response"] == corrected["answer"]
    assert corrected["processing"] == "cross_scale_recommendation_reconciliation_recovery"
    assert corrected["answer_basis"]["kind"] == "general_knowledge"
    assert corrected["_provider_execution_verified"] is False


def test_cross_scale_reconciliation_preserves_complete_answer_and_rejects_nearby_questions():
    from cross_scale_recommendation_reconciliation import (
        cross_scale_reconciliation_recovery,
        enforce_cross_scale_reconciliation_payload,
        is_cross_scale_recommendation_reconciliation_question,
    )

    query = (
        "Two Archive texts offer different recommendations because one addresses "
        "local repair and the other civilizational redesign. How should the Guide "
        "test whether they conflict, complement one another, or apply at different scales?"
    )
    answer = cross_scale_reconciliation_recovery()
    payload = {"response": answer, "answer_basis": {"kind": "general_knowledge"}}
    assert enforce_cross_scale_reconciliation_payload(query, payload) is payload

    assert not is_cross_scale_recommendation_reconciliation_question(
        "How do local actions connect to civilizational patterns without reducing one to the other?"
    )
    assert not is_cross_scale_recommendation_reconciliation_question(
        "What are the differences between two Archive passages about stewardship?"
    )
    assert not is_cross_scale_recommendation_reconciliation_question(
        "How should two recommendations be compared when they address different scales?"
    )


def test_cross_scale_reconciliation_original_screenshot_is_immutable():
    import json
    from pathlib import Path

    fixture_path = (
        Path(__file__).resolve().parent
        / "fixtures"
        / "general-guide-cross-scale-archive-recommendation-reconciliation-nearmiss-2026-11-30.json"
    )
    fixture = json.loads(fixture_path.read_text(encoding="utf-8"))
    assert fixture["classification"] == "immutable_near_miss"
    assert fixture["query"].startswith("Two Archive texts offer different recommendations")
    assert fixture["response"] == (
        "The Guide could not provide an answer that met its response standards. "
        "Please try rephrasing your question."
    )
    assert fixture["source"]["preservation"].startswith("Immutable original visitor response")



def test_cross_scale_reconciliation_provider_exhaustion_fallback_is_wired():
    from pathlib import Path

    source = (Path(__file__).resolve().parents[1] / "general_guide_composition.py").read_text(
        encoding="utf-8"
    )
    gate = "if cross_scale_reconciliation_plan is not None:"
    fallback = '"response": cross_scale_reconciliation_recovery()'
    assert gate in source
    assert fallback in source[source.index(gate):]
    assert 'recovery="cross_scale_recommendation_reconciliation"' in source


def test_cross_scale_reconciliation_bypasses_legacy_composition_cache():
    from pathlib import Path

    source = (Path(__file__).resolve().parents[1] / "general_guide_composition.py").read_text(
        encoding="utf-8"
    )
    guard = (
        "if evaluation is None and cross_scale_reconciliation_plan is None "
        "and not _requires_fresh_provider_composition(question):"
    )
    assert source.count(guard) == 2



def test_cross_scale_recovery_preempts_generic_conceptual_relationship_provider_fallback():
    from pathlib import Path

    source = (Path(__file__).resolve().parents[1] / "general_guide_composition.py").read_text(
        encoding="utf-8"
    )
    assert source.index(
        "if cross_scale_reconciliation_plan is not None:"
    ) < source.index("relationship_recovery =")
