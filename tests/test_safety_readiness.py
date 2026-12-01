import safety_readiness


def test_readiness_reports_core_and_external_dependency_separately(monkeypatch):
    import safety_session

    monkeypatch.setattr(safety_session, "_SECRET", b"readiness-test-secret")
    result = safety_readiness.build_safety_readiness_snapshot()

    assert result["status"] == "ready"
    assert result["safety_execution_ready"] is True
    assert result["deterministic_safety"]["loaded"] is True
    assert result["authenticated_continuity"]["available"] is True
    assert result["authenticated_continuity"]["token_round_trip"] is True
    assert result["emergency_intelligence"]["configured"] is True
    assert result["emergency_intelligence"]["reachability"] == "not_probed"
    assert "secret" not in repr(result).casefold()


def test_readiness_is_not_ready_without_session_secret(monkeypatch):
    import safety_session

    monkeypatch.setattr(safety_session, "_SECRET", b"")
    result = safety_readiness.build_safety_readiness_snapshot()

    assert result["status"] == "not_ready"
    assert result["safety_execution_ready"] is False
    assert result["deterministic_safety"]["loaded"] is True
    assert result["authenticated_continuity"]["available"] is False
    assert result["authenticated_continuity"]["token_round_trip"] is False
    # The external resource integration remains separately observable.
    assert result["emergency_intelligence"]["configured"] is True


def test_readiness_snapshot_does_not_claim_external_reachability(monkeypatch):
    import safety_session

    monkeypatch.setattr(safety_session, "_SECRET", b"readiness-test-secret")
    result = safety_readiness.build_safety_readiness_snapshot()

    assert result["emergency_intelligence"]["reachability"] == "not_probed"


def test_readiness_never_returns_external_endpoint_or_embedded_credentials(monkeypatch):
    import safety_session

    monkeypatch.setattr(safety_session, "_SECRET", b"readiness-test-secret")
    monkeypatch.setenv(
        "EMERGENCY_INTELLIGENCE_ENDPOINT",
        "https://user:password@example.invalid/path?api_key=do-not-disclose",
    )
    result = safety_readiness.build_safety_readiness_snapshot()

    emergency = result["emergency_intelligence"]
    assert emergency["configured"] is True
    assert emergency["reachability"] == "not_probed"
    assert "endpoint" not in emergency
    serialized = repr(result).casefold()
    for sensitive_fragment in ("password", "api_key", "do-not-disclose", "user:"):
        assert sensitive_fragment not in serialized
