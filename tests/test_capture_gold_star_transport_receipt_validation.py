"""Fail-closed synthetic tests for capture-arm HTTP transport receipt attribution."""
from scripts.capture_gold_star_matched_pairs import _validate_http_transport_receipts


def _receipts(**overrides):
    prepared = {
        "outcome": "request_prepared",
        "provider": "provider-a",
        "model": "model-x",
        "capture_arm": "control",
        "capture_provider": "provider-a",
        "capture_model": "model-x",
        "capture_operation": "guide-compose",
    }
    terminal = {
        "outcome": "http_response_received",
        "http_status": 200,
        "provider": "provider-a",
        "model": "model-x",
        "capture_arm": "control",
        "capture_provider": "provider-a",
        "capture_model": "model-x",
        "response_sha256": "a" * 64,
        "capture_operation": "guide-compose",
    }
    terminal.update(overrides)
    return [prepared, terminal]


def test_receipt_validator_accepts_one_matching_successful_arm():
    assert _validate_http_transport_receipts(
        _receipts(), "control", "provider-a", "model-x", "guide-compose"
    )


def test_receipt_validator_rejects_missing_or_prepared_only_receipts():
    assert not _validate_http_transport_receipts([], "control", "provider-a", "model-x", "guide-compose")
    assert not _validate_http_transport_receipts(
        [_receipts()[0]], "control", "provider-a", "model-x", "guide-compose"
    )


def test_receipt_validator_rejects_duplicate_terminal_receipts():
    receipts = _receipts()
    receipts.append(dict(receipts[-1]))
    assert not _validate_http_transport_receipts(
        receipts, "control", "provider-a", "model-x", "guide-compose"
    )


def test_receipt_validator_rejects_arm_or_lane_mismatch():
    assert not _validate_http_transport_receipts(
        _receipts(capture_arm="treatment"), "control", "provider-a", "model-x", "guide-compose"
    )
    assert not _validate_http_transport_receipts(
        _receipts(provider="provider-b"), "control", "provider-a", "model-x", "guide-compose"
    )
    assert not _validate_http_transport_receipts(
        _receipts(model="model-y"), "control", "provider-a", "model-x", "guide-compose"
    )


def test_receipt_validator_rejects_http_error_and_non_200():
    assert not _validate_http_transport_receipts(
        _receipts(outcome="http_error", http_status=429),
        "control", "provider-a", "model-x", "guide-compose",
    )
    assert not _validate_http_transport_receipts(
        _receipts(http_status=503), "control", "provider-a", "model-x", "guide-compose"
    )


def test_receipt_validator_rejects_malformed_entries_and_prepared_identity_mismatch():
    receipts = _receipts()
    receipts.append("not-a-receipt")
    assert not _validate_http_transport_receipts(
        receipts, "control", "provider-a", "model-x", "guide-compose"
    )
    receipts = _receipts()
    receipts[0]["capture_arm"] = "treatment"
    assert not _validate_http_transport_receipts(
        receipts, "control", "provider-a", "model-x", "guide-compose"
    )


def test_receipt_validator_rejects_operation_mismatch():
    assert not _validate_http_transport_receipts(
        _receipts(capture_operation="other-op"),
        "control", "provider-a", "model-x", "guide-compose",
    )


def test_capture_lane_support_uses_provider_bank_adapter_evidence_mode():
    from scripts.capture_gold_star_matched_pairs import _http_receipt_capture_lane_supported
    from provider_bank import transport_evidence_mode

    assert transport_evidence_mode("groq", "openai/gpt-oss-120b") == "sdk_uninstrumented"
    assert transport_evidence_mode("gemini", "gemini-2.5-flash") == "shared_http_json_receipt"
    assert transport_evidence_mode("openrouter", "openrouter/free") == "shared_http_json_receipt"
    assert transport_evidence_mode("future-provider", "future-model") == "unknown"
    assert transport_evidence_mode("", "model") == "unknown"
    assert transport_evidence_mode("gemini", "") == "unknown"
    assert not _http_receipt_capture_lane_supported("groq", "openai/gpt-oss-120b")
    assert not _http_receipt_capture_lane_supported("future-provider", "future-model")
    assert not _http_receipt_capture_lane_supported("", "model")
    assert not _http_receipt_capture_lane_supported("gemini", "")
    assert _http_receipt_capture_lane_supported("gemini", "gemini-2.5-flash")
    assert _http_receipt_capture_lane_supported("openrouter", "openrouter/free")
    assert _http_receipt_capture_lane_supported("workers_ai", "@cf/model")


def test_capture_lane_fails_closed_for_unknown_adapter_evidence_mode(monkeypatch):
    from scripts.capture_gold_star_matched_pairs import _http_receipt_capture_lane_supported
    import provider_bank

    monkeypatch.setattr(provider_bank, "transport_evidence_mode", lambda provider, model: "unknown")
    assert not _http_receipt_capture_lane_supported("future-provider", "future-model")


def test_receipt_validator_rejects_missing_or_malformed_response_digest():
    assert not _validate_http_transport_receipts(
        _receipts(response_sha256="short"),
        "control", "provider-a", "model-x", "guide-compose",
    )
    receipts = _receipts()
    receipts.reverse()
    assert not _validate_http_transport_receipts(
        receipts, "control", "provider-a", "model-x", "guide-compose",
    )



def test_transport_evidence_declarations_resolve_to_real_provider_bank_adapters():
    """Every declared evidence adapter must exist as a callable Bank adapter."""
    import provider_bank

    declared_providers = {
        "groq": "_groq",
        "gemini": "_gemini",
        "workers_ai": "_workers_ai",
        "openrouter": "_compatible",
        "nvidia": "_compatible",
        "mistral": "_compatible",
        "cloudflare_gateway": "_compatible",
    }
    for provider, expected_adapter in declared_providers.items():
        adapter_name = provider_bank._provider_adapter_name(provider)
        assert adapter_name == expected_adapter
        assert callable(getattr(provider_bank, adapter_name, None))
        assert provider_bank.transport_evidence_mode(provider, "test-model") in {
            "sdk_uninstrumented", "shared_http_json_receipt",
        }

    assert set(provider_bank._TRANSPORT_EVIDENCE_BY_ADAPTER) == {
        "_groq", "_gemini", "_compatible", "_workers_ai",
    }


def test_evidence_adapter_declaration_stays_aligned_with_provider_bank_dispatch():
    """Fail tests if _call routes a declared lane through a different adapter."""
    import inspect
    import provider_bank

    dispatch_source = inspect.getsource(provider_bank._call)
    expected_dispatch_calls = {
        "groq": "_groq(",
        "gemini": "_gemini(",
        "workers_ai": "_workers(",
        "openrouter": "_openai_compatible(",
        "nvidia": "_openai_compatible(",
        "mistral": "_openai_compatible(",
        "cloudflare_gateway": "_openai_compatible(",
    }
    for provider, adapter_call in expected_dispatch_calls.items():
        marker = f'if provider == "{provider}"'
        assert marker in dispatch_source
        branch_start = dispatch_source.index(marker)
        next_branch = dispatch_source.find("\\n    if provider == ", branch_start + len(marker))
        branch = dispatch_source[branch_start:next_branch if next_branch >= 0 else len(dispatch_source)]
        assert adapter_call in branch, f"{provider} dispatch branch drifted from declared adapter"
        assert provider_bank._provider_adapter_name(provider) in provider_bank._TRANSPORT_EVIDENCE_BY_ADAPTER
