"""Final visitor-serialization acceptance for bounded friendship recovery."""
from pathlib import Path

from friendship_boundary_contract import (
    friendship_boundary_matches,
    friendship_response_is_complete,
    native_friendship_response_text,
)
import gold_star_response_floor
from gold_star_response_floor import apply_response_floor_boundary


TARGET = (
    "I am struggling with a friendship where I want to be understood "
    "but also need boundaries."
)


def test_provider_exhaustion_is_recovered_and_transport_restored_only_after_floor_pass():
    failed = {
        "ok": False,
        "query": TARGET,
        "intent": "TOPICAL_INQUIRY",
        "response": "",
        "error_type": "provider_or_quality_floor_unavailable",
    }
    result, status = apply_response_floor_boundary(TARGET, failed, 503)

    assert status == 200
    assert result["ok"] is True
    assert result["response"] == native_friendship_response_text()
    assert friendship_response_is_complete(result["response"])
    assert result["gold_star_v2_quality_floor"]["status"] == "pass"
    assert result["visitor_transport_recovery"]["recovery_kind"] == "native_friendship_boundary_answer"
    provenance = result["response_provenance"]
    assert provenance["class"] == "deterministic_contract_recovery"
    assert provenance["llm_invoked"] is False
    assert provenance["llm_candidate_admitted"] is False


def test_incomplete_provider_answer_is_replaced_by_validated_native_answer():
    payload = {
        "ok": True,
        "query": TARGET,
        "intent": "TOPICAL_INQUIRY",
        "response": "You should communicate clearly with your friend.",
        "response_provenance": {
            "class": "llm",
            "provider": "test-provider",
            "model": "test-model",
            "llm_invoked": True,
        },
    }
    result, status = apply_response_floor_boundary(TARGET, payload, 200)

    assert status == 200
    assert result["response"] == native_friendship_response_text()
    assert result["response_provenance"]["class"] == "deterministic_contract_recovery"
    assert result["response_provenance"]["llm_invoked"] is False


def test_unrelated_query_does_not_receive_friendship_recovery():
    query = "Explain institutional responsibility."
    payload = {"ok": False, "query": query, "response": ""}
    result, status = apply_response_floor_boundary(query, payload, 503)

    assert status == 503
    assert result["ok"] is False
    assert "visitor_transport_recovery" not in result


def test_exact_gold_star_path_is_not_repaired_or_rewritten():
    payload = {
        "ok": False,
        "query": TARGET,
        "intent": "TOPICAL_INQUIRY",
        "response": "",
        "error_type": "provider_or_quality_floor_unavailable",
    }
    result, status = apply_response_floor_boundary(
        TARGET, payload, 503, exact_standard=True
    )

    assert status == 503
    assert result["ok"] is False
    assert "visitor_transport_recovery" not in result


def test_friendship_final_reassertion_is_after_last_baseline_mutation():
    source = (Path(__file__).resolve().parents[1] / "main.py").read_text(encoding="utf-8")
    baseline = source.index("enforce_final_delivery_floor(query, safe_payload)")
    final_friendship = source.index("Final friendship-boundary reassertion")
    trace = source.index("# Attach a fixed-schema provider trace")
    assert baseline < final_friendship < trace
    assert "apply_response_floor_boundary(" in source[final_friendship:trace]



def test_quality_gate_exception_during_recovery_fails_closed(monkeypatch):
    original_evaluator = gold_star_response_floor.evaluate_response_floor

    def unavailable_during_friendship_recovery(query, payload, **kwargs):
        if isinstance(payload, dict) and payload.get("processing") == (
            "native_friendship_boundary_final_floor_recovery"
        ):
            raise RuntimeError("quality gate unavailable")
        return original_evaluator(query, payload, **kwargs)

    monkeypatch.setattr(
        gold_star_response_floor,
        "evaluate_response_floor",
        unavailable_during_friendship_recovery,
    )
    failed = {
        "ok": False,
        "query": TARGET,
        "intent": "TOPICAL_INQUIRY",
        "response": "",
        "error_type": "provider_or_quality_floor_unavailable",
    }

    result, status = apply_response_floor_boundary(TARGET, failed, 503)

    assert status == 503
    assert result["ok"] is False
    assert "visitor_transport_recovery" not in result
    assert result["gold_star_v2_quality_floor"]["status"] == "fail"

def test_actual_outer_visitor_serialization_reasserts_friendship_answer(monkeypatch):
    # Exercise the real ASGI outer visitor boundary, not just the shared floor
    # helper or a static source-order assertion.
    import importlib.util

    helper_path = Path(__file__).resolve().parent / "test_gold_star_visitor_boundary.py"
    helper_spec = importlib.util.spec_from_file_location(
        "gold_star_visitor_boundary_test_helpers", helper_path
    )
    helper_module = importlib.util.module_from_spec(helper_spec)
    assert helper_spec is not None and helper_spec.loader is not None
    helper_spec.loader.exec_module(helper_module)
    _run_outer_visitor_boundary = helper_module._run_outer_visitor_boundary

    payload = {
        "ok": True,
        "query": TARGET,
        "intent": "TOPICAL_INQUIRY",
        "response": "You should communicate clearly with your friend.",
        "response_provenance": {
            "class": "llm",
            "provider": "test-provider",
            "model": "test-model",
            "llm_invoked": True,
        },
    }

    result, status = _run_outer_visitor_boundary(monkeypatch, payload)

    assert status == 200
    assert result["response"] == native_friendship_response_text()
    assert friendship_response_is_complete(result["response"])
    assert result["gold_star_v2_quality_floor"]["status"] == "pass"
    assert result["response_provenance"]["class"] == "deterministic_contract_recovery"
    assert result["response_provenance"]["llm_invoked"] is False
