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



def test_transport_evidence_capabilities_are_owned_by_dispatch_descriptors():
    """Each capture capability comes from the exact descriptor used by dispatch."""
    import provider_bank

    expected = {
        "groq": ("_groq", "sdk_uninstrumented"),
        "gemini": ("_gemini", "shared_http_json_receipt"),
        "workers_ai": ("_workers", "shared_http_json_receipt"),
        "openrouter": ("_openai_compatible", "shared_http_json_receipt"),
        "nvidia": ("_openai_compatible", "shared_http_json_receipt"),
        "mistral": ("_openai_compatible", "shared_http_json_receipt"),
        "cloudflare_gateway": ("_openai_compatible", "shared_http_json_receipt"),
    }
    for provider, (adapter_name, evidence_mode) in expected.items():
        descriptor = provider_bank._provider_adapter_descriptor(provider)
        assert descriptor is not None
        assert descriptor.adapter is getattr(provider_bank, adapter_name)
        assert callable(descriptor.adapter)
        assert descriptor.transport_evidence_mode == evidence_mode
        assert provider_bank.transport_evidence_mode(provider, "test-model") == evidence_mode
        assert provider_bank._provider_adapter_name(provider) == adapter_name

    assert provider_bank._provider_adapter_descriptor("future-provider") is None
    assert provider_bank.transport_evidence_mode("future-provider", "model") == "unknown"
    assert provider_bank.transport_evidence_mode("gemini", "") == "unknown"


def test_provider_bank_dispatch_invokes_descriptor_adapter():
    """Dispatch calls the descriptor's callable rather than a parallel adapter map."""
    import inspect
    import provider_bank

    dispatch_source = inspect.getsource(provider_bank._call)
    assert "_provider_adapter_descriptor(provider).adapter(" in dispatch_source
    assert "_TRANSPORT_EVIDENCE_BY_ADAPTER" not in inspect.getsource(provider_bank)
    for provider in provider_bank._PROVIDER_ADAPTERS:
        assert f'if provider == "{provider}"' in dispatch_source or provider == "openrouter"
    # OpenAI-compatible lanes share the same descriptor adapter while retaining
    # their provider-specific endpoint/key configuration inside _call.
    assert provider_bank._PROVIDER_ADAPTERS["openrouter"].adapter is provider_bank._PROVIDER_ADAPTERS["nvidia"].adapter


def test_provider_bank_dispatch_calls_each_lane_descriptor(monkeypatch):
    """Exercise _call so each provider dispatch is tied to its descriptor callable."""
    import provider_bank

    calls = []
    def adapter(*args, **kwargs):
        calls.append((args, kwargs))
        return "descriptor-dispatched"

    cases = [
        ("groq", {}),
        ("gemini", {"GEMINI_API_KEY": "test-key"}),
        ("workers_ai", {}),
        ("openrouter", {"OPENROUTER_API_KEY": "test-key"}),
        ("mistral", {"MISTRAL_API_KEY": "test-key"}),
        ("nvidia", {"NVIDIA_API_KEY": "test-key"}),
        ("cloudflare_gateway", {}),
    ]
    monkeypatch.setattr(provider_bank, "_cloudflare_credentials", lambda: ("test-token", "test-account"))
    for provider, env in cases:
        for key in ("GEMINI_API_KEY", "GOOGLE_GEMINI_API_KEY", "OPENROUTER_API_KEY",
                    "MISTRAL_API_KEY", "NVIDIA_API_KEY"):
            monkeypatch.delenv(key, raising=False)
        for key, value in env.items():
            monkeypatch.setenv(key, value)
        descriptor = provider_bank._provider_adapter_descriptor(provider)
        monkeypatch.setattr(descriptor, "adapter", adapter)
        result = provider_bank._call(
            True, {"provider": provider, "model": "test-model"},
            [{"role": "user", "content": "synthetic"}], 32,
        )
        assert result == "descriptor-dispatched"
        assert len(calls) == 1, f"{provider} did not invoke its descriptor adapter exactly once"
        args, kwargs = calls[0]
        assert kwargs == {"timeout": 12 if provider == "workers_ai" else None}  # Workers AI applies its bounded adapter default; other lanes preserve explicit no-deadline sentinel
        if provider == "groq":
            assert args == (True, "test-model", [{"role": "user", "content": "synthetic"}], 32, None)
        elif provider == "gemini":
            assert args == ("test-key", "test-model", [{"role": "user", "content": "synthetic"}], 32, None)
        elif provider == "workers_ai":
            assert args == ("test-token", "test-account", "test-model", [{"role": "user", "content": "synthetic"}], 32, None)
        else:
            expected_base = {
                "openrouter": "https://openrouter.ai/api/v1",
                "mistral": "https://api.mistral.ai/v1",
                "nvidia": "https://integrate.api.nvidia.com/v1",
                "cloudflare_gateway": "https://api.cloudflare.com/client/v4/accounts/test-account/ai/v1",
            }[provider]
            expected_key = "test-token" if provider == "cloudflare_gateway" else "test-key"
            assert args == (expected_base, expected_key, provider, "test-model", [{"role": "user", "content": "synthetic"}], 32, None)
        calls.clear()
