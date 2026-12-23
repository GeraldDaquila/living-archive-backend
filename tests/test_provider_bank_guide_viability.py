"""Regression coverage for bounded Guide provider arbitration and NVIDIA output."""

import pytest
import provider_bank


def test_guide_lane_prefers_recent_success_over_stale_model_preference(monkeypatch):
    candidates = [
        {
            "provider": "nvidia",
            "model": "nvidia/nemotron-3.5-super-vl-120b-a12b",
            "health_state": "healthy",
            "quality_failures": 0,
            "transport_failures": 0,
            "consecutive_failures": 0,
            "last_success": 0,
            "ewma_latency_seconds": 0,
            "latency_attempts": 0,
            "recent_timeouts": 0,
            "capabilities": ["composition", "relational_analysis"],
        },
        {
            "provider": "nvidia",
            "model": "nvidia/nemotron-3.5-lightning-30b-a3b",
            "health_state": "healthy",
            "quality_failures": 0,
            "transport_failures": 8,
            "consecutive_failures": 0,
            "last_success": 2000,
            "ewma_latency_seconds": 5.0,
            "latency_attempts": 1,
            "recent_timeouts": 0,
            "capabilities": ["composition", "relational_analysis", "low_latency"],
        },
    ]
    monkeypatch.setattr(provider_bank, "candidates", lambda *args, **kwargs: candidates)
    monkeypatch.setattr(provider_bank, "_csv", lambda _name: [])
    monkeypatch.setattr(provider_bank, "_provider_call_timeout", lambda *args, **kwargs: 5.0)
    monkeypatch.setattr(
        provider_bank,
        "_STATE",
        {"models": {}, "quality": {}, "provider_cursor": 0, "model_cursors": {}},
    )

    selected = provider_bank.select(object(), operation="general_guide_composition")

    assert selected[0]["model"] == "nvidia/nemotron-3.5-lightning-30b-a3b"


def test_openai_compatible_adapter_extracts_typed_text_blocks(monkeypatch):
    monkeypatch.setattr(
        provider_bank,
        "_http_json",
        lambda *args, **kwargs: {
            "choices": [{
                "message": {
                    "content": [
                        {"type": "reasoning", "text": "internal only"},
                        {"type": "text", "text": '{"response": '},
                        {"type": "output_text", "text": '"A grounded answer."}'},
                    ],
                    "reasoning_content": "must not be surfaced",
                },
                "finish_reason": "stop",
            }],
            "usage": {"completion_tokens": 42},
        },
    )

    output = provider_bank._openai_compatible(
        "https://api.nvidia.com/v1",
        "test-key",
        "nvidia",
        "nvidia/nemotron-3.5-lightning-30b-a3b",
        [{"role": "user", "content": "test"}],
        200,
        schema={"mode": "text"},
        timeout=5,
    )

    assert str(output) == '{"response": "A grounded answer."}'
    assert output.completion_tokens == 42
    assert output.finish_reason == "stop"
    assert not provider_bank._provider_output_was_truncated(output)


def test_openai_compatible_adapter_never_substitutes_reasoning_for_content(monkeypatch):
    monkeypatch.setattr(
        provider_bank,
        "_http_json",
        lambda *args, **kwargs: {
            "choices": [{
                "message": {
                    "content": None,
                    "reasoning_content": "private reasoning without an answer",
                },
                "finish_reason": "stop",
            }],
        },
    )

    with pytest.raises(provider_bank.ProviderCallError) as error:
        provider_bank._openai_compatible(
            "https://api.nvidia.com/v1",
            "test-key",
            "nvidia",
            "nvidia/nemotron-3.5-lightning-30b-a3b",
            [{"role": "user", "content": "test"}],
            200,
            schema={"mode": "text"},
            timeout=5,
        )

    assert error.value.category == "invalid_provider_response"


def test_humility_contract_rejection_is_task_specific_not_global_provider_quality_failure():
    reason = (
        "humility/spiritual-maturity answer is incomplete: "
        "relationship_mechanism,preserves_appropriate_boundaries"
    )
    assert provider_bank._contract_rejection_class(reason) == "task_specific_completeness"
    assert provider_bank._contract_rejection_reason_code(reason) == (
        "humility_spiritual_maturity_incomplete_relationship_mechanism_"
        "preserves_appropriate_boundaries"
    )


def test_humility_contract_rejection_reason_code_is_bounded_and_content_free():
    reason = (
        "humility/spiritual-maturity answer is incomplete: "
        "relationship_mechanism,not_passivity_or_automatic_compliance"
    )
    code = provider_bank._contract_rejection_reason_code(reason)
    assert code == (
        "humility_spiritual_maturity_incomplete_relationship_mechanism_"
        "not_passivity_or_automatic_compliance"
    )
    assert "humility" in code
    assert "provider response text" not in code



def test_parser_contract_rejection_enters_bounded_same_model_repair(monkeypatch):
    candidate = {
        "provider": "test_provider",
        "model": "test-model",
        "health_state": "healthy",
        "quality_failures": 0,
        "transport_failures": 0,
        "consecutive_failures": 0,
        "last_success": 0,
        "capabilities": ["composition", "json_schema_strict"],
    }
    state = {"state": "healthy", "probe_in_flight": False}
    raw_outputs = iter(("first-output", "repaired-output"))
    provider_messages = []
    parser_calls = []

    monkeypatch.setattr(provider_bank, "_active_active_primary_assignment", lambda *args: False)
    monkeypatch.setattr(provider_bank, "_current_gold_star_evaluation_context", lambda: None)
    monkeypatch.setattr(
        provider_bank,
        "_bounded_request_provider_timeout",
        lambda timeout, _deadline, **kwargs: timeout,
    )
    monkeypatch.setattr(provider_bank, "_active_active_role", lambda: "secondary")
    monkeypatch.setattr(provider_bank, "refresh_server_capacity_state", lambda: None)
    monkeypatch.setattr(provider_bank, "_sync_shared_state", lambda: None)
    monkeypatch.setattr(provider_bank, "select", lambda *args, **kwargs: [candidate])
    monkeypatch.setattr(provider_bank, "provider_input_exceeds_tpm_budget", lambda *args, **kwargs: None)
    monkeypatch.setattr(provider_bank, "_capacity_begin_request", lambda: None)
    monkeypatch.setattr(provider_bank, "_capacity_end_request", lambda **kwargs: None)
    monkeypatch.setattr(provider_bank, "_state", lambda *args: state)
    monkeypatch.setattr(provider_bank, "_blocked_for_operation", lambda *args, **kwargs: False)
    monkeypatch.setattr(provider_bank, "acquire_probe", lambda _state: True)
    monkeypatch.setattr(provider_bank, "_provider_call_timeout", lambda *args, **kwargs: 8.0)
    monkeypatch.setattr(provider_bank, "_capabilities", lambda *args, **kwargs: {"json_schema_strict"})
    monkeypatch.setattr(provider_bank, "_normalize_operation_result", lambda operation, parsed, **kwargs: parsed)
    monkeypatch.setattr(provider_bank, "_record_predictive_shadow", lambda *args, **kwargs: None)
    monkeypatch.setattr(
        provider_bank,
        "_predictive_shadow_metrics",
        lambda *args, **kwargs: {
            "ewma_latency_seconds": 1.0,
            "timeout_risk": 0.0,
            "deadline_fit": True,
        },
    )
    monkeypatch.setattr(provider_bank, "_success", lambda *args, **kwargs: None)
    monkeypatch.setattr(provider_bank, "_persist_shared_state", lambda: None)
    monkeypatch.setattr(
        provider_bank,
        "_quota_guarded_call",
        lambda _core, _item, messages, *_args, **_kwargs: (
            provider_messages.append(messages) or next(raw_outputs)
        ),
    )
    monkeypatch.setattr(
        provider_bank._gold_star_trace,
        "set_provider_route_candidate_count",
        lambda *args, **kwargs: None,
    )
    monkeypatch.setattr(
        provider_bank._gold_star_trace,
        "record_provider_candidate_outcome",
        lambda *args, **kwargs: None,
    )

    def parse(raw):
        parser_calls.append(raw)
        if raw == "first-output":
            raise ValueError(
                "humility/spiritual-maturity answer is incomplete: "
                "humility_supports_learning_and_correction,"
                "not_passivity_or_automatic_compliance"
            )
        return {"response": "A corrected, complete visitor answer."}

    result = provider_bank.route(
        use_core=object(),
        messages=[{"role": "user", "content": "What is the relationship between humility and spiritual maturity?"}],
        max_tokens=750,
        parse=parse,
        operation="general_guide_composition",
    )

    assert result["parsed"]["response"] == "A corrected, complete visitor answer."
    assert result["provider"] == "test_provider"
    assert result["model"] == "test-model"
    assert parser_calls == ["first-output", "repaired-output"]
    assert len(provider_messages) == 2
    compact_repair_user = next(
        message["content"] for message in provider_messages[1]
        if message.get("role") == "user"
    )
    assert "What is the relationship between humility and spiritual maturity?" in compact_repair_user
    assert "first-output" in compact_repair_user
    assert len(compact_repair_user) < 7000
    assert any(
        "Your preceding Guide answer omitted required humility/spiritual-maturity distinctions" in message.get("content", "")
        for message in provider_messages[1]
        if message.get("role") == "user"
    )
    assert any(
        "willingness to learn" in message.get("content", "")
        and "automatic compliance" in message.get("content", "")
        for message in provider_messages[1]
        if message.get("role") == "user"
    )


def test_humility_contract_repair_instruction_expands_only_missing_dimensions():
    instruction = provider_bank._guide_contract_repair_instruction(
        "humility/spiritual-maturity answer is incomplete: "
        "humility_supports_learning_and_correction,not_passivity_or_automatic_compliance,"
        "not_self_erasure_or_self_contempt"
    )
    assert instruction is not None
    assert "willingness to learn" in instruction
    assert "honest self-appraisal" in instruction
    assert "accepting correction" in instruction
    assert "blind obedience" in instruction
    assert "State explicitly that humility is not self-erasure" in instruction
    assert "automatic compliance" in instruction
    assert "State explicitly that humility is not passivity" in instruction
    assert "appropriate boundaries" not in instruction
    assert provider_bank._guide_contract_repair_instruction(
        "unrelated provider failure"
    ) is None


def test_guide_skips_same_model_repair_when_it_would_strand_fallback(monkeypatch):
    primary = {
        "provider": "primary_provider",
        "model": "primary-model",
        "health_state": "healthy",
        "quality_failures": 0,
        "transport_failures": 0,
        "consecutive_failures": 0,
        "last_success": 0,
        "capabilities": ["composition", "json_schema_strict"],
    }
    fallback = {
        "provider": "fallback_provider",
        "model": "fallback-model",
        "health_state": "healthy",
        "quality_failures": 0,
        "transport_failures": 0,
        "consecutive_failures": 0,
        "last_success": 0,
        "capabilities": ["composition", "json_schema_strict"],
    }
    state = {"state": "healthy", "probe_in_flight": False}
    raw_outputs = iter(("incomplete-primary-output", "complete-fallback-output"))
    provider_calls = []
    parser_calls = []
    timeout_candidates = []

    monkeypatch.setattr(provider_bank, "_active_active_primary_assignment", lambda *args: False)
    monkeypatch.setattr(provider_bank, "_current_gold_star_evaluation_context", lambda: None)
    monkeypatch.setattr(
        provider_bank,
        "_bounded_request_provider_timeout",
        lambda timeout, _deadline, **kwargs: timeout,
    )
    monkeypatch.setattr(provider_bank, "_active_active_role", lambda: "secondary")
    monkeypatch.setattr(provider_bank, "refresh_server_capacity_state", lambda: None)
    monkeypatch.setattr(provider_bank, "_sync_shared_state", lambda: None)
    monkeypatch.setattr(provider_bank, "select", lambda *args, **kwargs: [primary, fallback])
    monkeypatch.setattr(provider_bank, "provider_input_exceeds_tpm_budget", lambda *args, **kwargs: None)
    monkeypatch.setattr(provider_bank, "_capacity_begin_request", lambda: None)
    monkeypatch.setattr(provider_bank, "_capacity_end_request", lambda **kwargs: None)
    monkeypatch.setattr(provider_bank, "_state", lambda *args: state)
    monkeypatch.setattr(provider_bank, "_blocked_for_operation", lambda *args, **kwargs: False)
    monkeypatch.setattr(provider_bank, "acquire_probe", lambda _state: True)
    def record_provider_call_timeout(operation, item, *args, **kwargs):
        timeout_candidates.append((item["provider"], kwargs.get("attempt_index")))
        return 5.64

    monkeypatch.setattr(provider_bank, "_provider_call_timeout", record_provider_call_timeout)
    # This test covers the ordinary full-timeout repair path, not the separate
    # fast-contract-repair exception for a quick first-pass response.
    monkeypatch.setattr(provider_bank, "GENERAL_GUIDE_FAST_CONTRACT_REPAIR_ELIGIBLE_SECONDS", 0.0)
    # Only 9.64 seconds remain: a 5.64-second correction plus the fallback's
    # 5-second minimum would not fit, so the correction must be skipped.
    monkeypatch.setattr(provider_bank, "GENERAL_GUIDE_FAST_FAILURE_WINDOW_SECONDS", 9.64)
    monkeypatch.setattr(provider_bank, "_capabilities", lambda *args, **kwargs: {"json_schema_strict"})
    monkeypatch.setattr(provider_bank, "_normalize_operation_result", lambda operation, parsed, **kwargs: parsed)
    monkeypatch.setattr(provider_bank, "_record_predictive_shadow", lambda *args, **kwargs: None)
    monkeypatch.setattr(
        provider_bank,
        "_predictive_shadow_metrics",
        lambda *args, **kwargs: {
            "ewma_latency_seconds": 1.0,
            "timeout_risk": 0.0,
            "deadline_fit": True,
        },
    )
    monkeypatch.setattr(provider_bank, "_success", lambda *args, **kwargs: None)
    monkeypatch.setattr(provider_bank, "_persist_shared_state", lambda: None)
    monkeypatch.setattr(provider_bank, "_record_quality_rejection", lambda *args, **kwargs: None)
    monkeypatch.setattr(
        provider_bank,
        "_quota_guarded_call",
        lambda _core, item, _messages, *_args, **_kwargs: (
            provider_calls.append((item["provider"], item["model"])) or next(raw_outputs)
        ),
    )
    monkeypatch.setattr(
        provider_bank._gold_star_trace,
        "set_provider_route_candidate_count",
        lambda *args, **kwargs: None,
    )
    monkeypatch.setattr(
        provider_bank._gold_star_trace,
        "record_provider_candidate_outcome",
        lambda *args, **kwargs: None,
    )

    def parse(raw):
        parser_calls.append(raw)
        if raw == "incomplete-primary-output":
            raise ValueError(
                "humility/spiritual-maturity answer is incomplete: "
                "humility_supports_learning_and_correction"
            )
        return {"response": "A complete answer from the independent provider."}

    result = provider_bank.route(
        use_core=object(),
        messages=[{"role": "user", "content": "What is the relationship between humility and spiritual maturity?"}],
        max_tokens=750,
        parse=parse,
        operation="general_guide_composition",
    )

    assert result["provider"] == "fallback_provider"
    assert result["model"] == "fallback-model"
    assert provider_calls == [
        ("primary_provider", "primary-model"),
        ("fallback_provider", "fallback-model"),
    ]
    assert parser_calls == ["incomplete-primary-output", "complete-fallback-output"]
    # The provider route loop is one-based: the next candidate is attempt 2.
    assert ("fallback_provider", 2) in timeout_candidates


def test_guide_contract_repair_preserves_viable_independent_fallback_timeout():
    # A 5.64-second route remainder cannot support both a 5-second repair
    # and a 5-second independent candidate. Skip repair rather than stranding
    # the fallback after a successful but incomplete provider response.
    assert provider_bank._guide_contract_repair_timeout_preserving_fallback(
        5.64, 5.64, "healthy", 5.64
    ) == 0.0

    # Use the remaining route window, not the current provider's per-call
    # ceiling: 12 seconds total leaves 7 after reserving the fallback minimum.
    assert provider_bank._guide_contract_repair_timeout_preserving_fallback(
        12.0, 6.5, "healthy", 12.0
    ) == 7.0

    # Live community-rule trace: 15 seconds remained after the first response;
    # a 7-second repair and at least 5 seconds for the next provider both fit.
    assert provider_bank._guide_contract_repair_timeout_preserving_fallback(
        7.0, 7.0, "healthy", 15.05
    ) == 7.0


def test_guide_contract_repair_does_not_reserve_an_unviable_fallback():
    # A candidate already below its supported minimum is not a viable fallback;
    # do not waste the current provider's repair opportunity reserving for it.
    assert provider_bank._guide_contract_repair_timeout_preserving_fallback(
        5.64, 4.99, "healthy", 5.64
    ) == 5.64

    # The 250ms grace is part of the next half-open candidate's reservation.
    # Ten seconds cannot fit both the five-second repair floor and 5.25s fallback.
    assert provider_bank._guide_contract_repair_timeout_preserving_fallback(
        10.0, 6.5, "half_open", 10.0
    ) == 0.0
    assert provider_bank._guide_contract_repair_timeout_preserving_fallback(
        10.0, 6.5, "half_open", 10.25
    ) == 5.0



def test_openai_compatible_adapter_preserves_finish_reason_and_detects_truncation(monkeypatch):
    monkeypatch.setattr(
        provider_bank,
        "_http_json",
        lambda *args, **kwargs: {
            "choices": [{
                "message": {"content": '{"response": "unfinished'},
                "finish_reason": "length",
            }],
            "usage": {"completion_tokens": 200},
        },
    )

    output = provider_bank._openai_compatible(
        "https://api.nvidia.com/v1",
        "test-key",
        "nvidia",
        "nvidia/nemotron-3.5-lightning-30b-a3b",
        [{"role": "user", "content": "test"}],
        200,
        schema={"mode": "text"},
        timeout=5,
    )

    assert output.finish_reason == "length"
    assert provider_bank._provider_output_was_truncated(output)


def test_gemini_adapter_preserves_max_tokens_finish_reason(monkeypatch):
    monkeypatch.setattr(
        provider_bank,
        "_http_json",
        lambda *args, **kwargs: {
            "candidates": [{
                "content": {"parts": [{"text": '{"response": "unfinished'}]},
                "finishReason": "MAX_TOKENS",
            }]
        },
    )

    output = provider_bank._gemini(
        "test-key",
        "gemini-test-model",
        [{"role": "user", "content": "test"}],
        200,
        schema={"mode": "text"},
        timeout=5,
    )

    assert output.finish_reason == "MAX_TOKENS"
    assert provider_bank._provider_output_was_truncated(output)


def test_provider_output_does_not_misclassify_normal_stop():
    output = provider_bank.ProviderOutput("A complete answer.", finish_reason="stop")
    assert output.finish_reason == "stop"
    assert not provider_bank._provider_output_was_truncated(output)


def test_provider_bank_rejects_truncated_output_before_invoking_parser():
    import inspect

    source = inspect.getsource(provider_bank.route)
    truncation_guard = source.index("_provider_output_was_truncated(raw_output)")
    parser_invocation = source.index("parsed = parse(raw_output)")
    assert truncation_guard < parser_invocation


def test_fast_guide_contract_repair_fits_without_stranding_independent_fallback():
    assert provider_bank._guide_contract_repair_timeout_preserving_fallback(
        provider_bank.GENERAL_GUIDE_FAST_CONTRACT_REPAIR_TIMEOUT_SECONDS,
        5.25,
        "half_open",
        8.73,
        minimum_repair_timeout=provider_bank.GENERAL_GUIDE_FAST_CONTRACT_REPAIR_TIMEOUT_SECONDS,
    ) == provider_bank.GENERAL_GUIDE_FAST_CONTRACT_REPAIR_TIMEOUT_SECONDS

def test_guide_fallback_priority_tries_healthy_lanes_before_half_open_probes():
    candidates = [
        {"provider": "nvidia", "model": "slow-probe", "health_state": "half_open"},
        {"provider": "groq", "model": "healthy-fallback", "health_state": "healthy"},
        {"provider": "workers_ai", "model": "another-probe", "health_state": "half_open"},
    ]
    ordered = sorted(candidates, key=provider_bank._guide_fallback_health_priority)
    assert [item["model"] for item in ordered] == [
        "healthy-fallback", "slow-probe", "another-probe"
    ]

def test_guide_primary_timeout_reserves_viable_fallback_window():
    assert provider_bank._guide_timeout_reserving_fallback(
        8.0, 7.0, "healthy", 12.0
    ) == 7.0
    assert provider_bank._guide_timeout_reserving_fallback(
        8.0, 7.0, "half_open", 12.0
    ) == 6.75
    # If the next lane cannot meet its supported minimum, do not reserve
    # unusable time; let the current provider use the remaining window.
    assert provider_bank._guide_timeout_reserving_fallback(
        8.0, 4.0, "healthy", 8.0
    ) == 8.0
    # The helper never expands the current timeout or the arbitration budget.
    assert provider_bank._guide_timeout_reserving_fallback(
        8.0, 7.0, "healthy", 5.0
    ) == 5.0



def test_guide_repair_timeout_continues_to_independent_fallback(monkeypatch):
    primary = {
        "provider": "primary_provider", "model": "primary-model",
        "health_state": "healthy", "quality_failures": 0,
        "transport_failures": 0, "consecutive_failures": 0,
        "last_success": 0, "capabilities": ["composition", "json_schema_strict"],
    }
    fallback = {
        "provider": "fallback_provider", "model": "fallback-model",
        "health_state": "healthy", "quality_failures": 0,
        "transport_failures": 0, "consecutive_failures": 0,
        "last_success": 0, "capabilities": ["composition", "json_schema_strict"],
    }
    state = {"state": "healthy", "probe_in_flight": False}
    provider_calls = []
    parser_calls = []
    timeout_candidates = []

    monkeypatch.setattr(provider_bank, "_active_active_primary_assignment", lambda *args: False)
    monkeypatch.setattr(provider_bank, "_current_gold_star_evaluation_context", lambda: None)
    monkeypatch.setattr(provider_bank, "_bounded_request_provider_timeout", lambda timeout, _deadline, **kwargs: timeout)
    monkeypatch.setattr(provider_bank, "_active_active_role", lambda: "secondary")
    monkeypatch.setattr(provider_bank, "refresh_server_capacity_state", lambda: None)
    monkeypatch.setattr(provider_bank, "_sync_shared_state", lambda: None)
    monkeypatch.setattr(provider_bank, "select", lambda *args, **kwargs: [primary, fallback])
    monkeypatch.setattr(provider_bank, "provider_input_exceeds_tpm_budget", lambda *args, **kwargs: None)
    monkeypatch.setattr(provider_bank, "_capacity_begin_request", lambda: None)
    monkeypatch.setattr(provider_bank, "_capacity_end_request", lambda **kwargs: None)
    monkeypatch.setattr(provider_bank, "_state", lambda *args: state)
    monkeypatch.setattr(provider_bank, "_blocked_for_operation", lambda *args, **kwargs: False)
    monkeypatch.setattr(provider_bank, "acquire_probe", lambda _state: True)

    def provider_timeout(operation, item, *args, **kwargs):
        timeout_candidates.append((item["provider"], kwargs.get("attempt_index")))
        return 5.64

    monkeypatch.setattr(provider_bank, "_provider_call_timeout", provider_timeout)
    monkeypatch.setattr(provider_bank, "GENERAL_GUIDE_FAST_CONTRACT_REPAIR_ELIGIBLE_SECONDS", 0.0)
    monkeypatch.setattr(provider_bank, "GENERAL_GUIDE_FAST_FAILURE_WINDOW_SECONDS", 12.0)
    monkeypatch.setattr(provider_bank, "_capabilities", lambda *args, **kwargs: {"json_schema_strict"})
    monkeypatch.setattr(provider_bank, "_normalize_operation_result", lambda operation, parsed, **kwargs: parsed)
    monkeypatch.setattr(provider_bank, "_record_predictive_shadow", lambda *args, **kwargs: None)
    monkeypatch.setattr(provider_bank, "_predictive_shadow_metrics", lambda *args, **kwargs: {
        "ewma_latency_seconds": 1.0, "timeout_risk": 0.0, "deadline_fit": True,
    })
    monkeypatch.setattr(provider_bank, "_success", lambda *args, **kwargs: None)
    monkeypatch.setattr(provider_bank, "_persist_shared_state", lambda: None)
    monkeypatch.setattr(provider_bank, "_record_quality_rejection", lambda *args, **kwargs: None)
    monkeypatch.setattr(provider_bank._gold_star_trace, "set_provider_route_candidate_count", lambda *args, **kwargs: None)
    monkeypatch.setattr(provider_bank._gold_star_trace, "record_provider_candidate_outcome", lambda *args, **kwargs: None)
    monkeypatch.setattr(provider_bank._gold_star_trace, "record_provider_candidate_event", lambda *args, **kwargs: None)

    def provider_call(_core, item, _messages, *_args, **_kwargs):
        provider_calls.append((item["provider"], item["model"]))
        if item["provider"] == "primary_provider" and len(provider_calls) == 1:
            return "incomplete-primary-output"
        if item["provider"] == "primary_provider":
            raise TimeoutError("simulated same-model repair timeout")
        return "complete-fallback-output"

    monkeypatch.setattr(provider_bank, "_quota_guarded_call", provider_call)

    def parse(raw):
        parser_calls.append(raw)
        if raw == "incomplete-primary-output":
            raise ValueError(
                "humility/spiritual-maturity answer is incomplete: "
                "humility_supports_learning_and_correction"
            )
        return {"response": "A complete answer from the independent provider."}

    result = provider_bank.route(
        use_core=object(),
        messages=[{"role": "user", "content": "What is the relationship between humility and spiritual maturity?"}],
        max_tokens=750,
        parse=parse,
        operation="general_guide_composition",
    )

    assert result["provider"] == "fallback_provider"
    assert result["model"] == "fallback-model"
    assert provider_calls == [
        ("primary_provider", "primary-model"),
        ("primary_provider", "primary-model"),
        ("fallback_provider", "fallback-model"),
    ]
    assert parser_calls == ["incomplete-primary-output", "complete-fallback-output"]
    assert ("fallback_provider", 2) in timeout_candidates
