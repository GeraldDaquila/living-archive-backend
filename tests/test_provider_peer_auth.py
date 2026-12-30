"""Fail-closed tests for the dedicated active-active peer boundary."""
import pytest
from fastapi import HTTPException

import provider_peer_auth as peer
import provider_bank


def test_peer_accepts_current_secret(monkeypatch):
    monkeypatch.setenv(peer.PEER_SECRET_ENV, "peer-current-test")
    monkeypatch.delenv(peer.PEER_SECRET_PREVIOUS_ENV, raising=False)
    peer.authorize_active_active_peer("peer-current-test")


def test_peer_accepts_previous_secret_during_overlap(monkeypatch):
    monkeypatch.setenv(peer.PEER_SECRET_ENV, "peer-new-test")
    monkeypatch.setenv(peer.PEER_SECRET_PREVIOUS_ENV, "peer-old-test")
    peer.authorize_active_active_peer("peer-old-test")
    peer.authorize_active_active_peer("peer-new-test")


def test_peer_rejects_gateway_credential(monkeypatch):
    monkeypatch.setenv(peer.PEER_SECRET_ENV, "peer-only-test")
    monkeypatch.setenv("USE_PROVIDER_BANK_SHARED_SECRET", "gateway-only-test")
    with pytest.raises(HTTPException) as exc:
        peer.authorize_active_active_peer("gateway-only-test")
    assert exc.value.status_code == 401


def test_peer_requires_current_secret_even_if_previous_exists(monkeypatch):
    monkeypatch.delenv(peer.PEER_SECRET_ENV, raising=False)
    monkeypatch.setenv(peer.PEER_SECRET_PREVIOUS_ENV, "peer-old-test")
    with pytest.raises(HTTPException) as exc:
        peer.authorize_active_active_peer("peer-old-test")
    assert exc.value.status_code == 503


def test_peer_rejects_empty_or_unknown_token(monkeypatch):
    monkeypatch.setenv(peer.PEER_SECRET_ENV, "peer-current-test")
    monkeypatch.delenv(peer.PEER_SECRET_PREVIOUS_ENV, raising=False)
    for token in (None, "", " ", "wrong"):
        with pytest.raises(HTTPException) as exc:
            peer.authorize_active_active_peer(token)
        assert exc.value.status_code == 401


@pytest.mark.parametrize("role,url", [
    ("primary", "https://living-archive-backend-mirror.onrender.com/api/active-active-guide-capability"),
    ("secondary", "https://living-archive-backend.onrender.com/api/active-active-guide-capability"),
])
def test_counterpart_url_accepts_only_opposite_production_peer(role, url):
    assert peer.is_allowed_counterpart_url(url, role)


@pytest.mark.parametrize("role,url", [
    ("primary", "http://living-archive-backend-mirror.onrender.com/api/active-active-guide-capability"),
    ("primary", "https://evil.example/api/active-active-guide-capability"),
    ("primary", "https://living-archive-backend.onrender.com/api/active-active-guide-capability"),
    ("secondary", "https://living-archive-backend-mirror.onrender.com/api/active-active-guide-capability"),
    ("primary", "https://living-archive-backend-mirror.onrender.com.evil.example/api/active-active-guide-capability"),
    ("primary", "https://user:pass@living-archive-backend-mirror.onrender.com/api/active-active-guide-capability"),
    ("primary", "https://living-archive-backend-mirror.onrender.com:8443/api/active-active-guide-capability"),
    ("primary", "https://living-archive-backend-mirror.onrender.com/api/active-active-guide-capability?x=1"),
    ("primary", "https://living-archive-backend-mirror.onrender.com/other"),
])
def test_counterpart_url_rejects_downgrade_wrong_peer_and_url_confusion(role, url):
    assert not peer.is_allowed_counterpart_url(url, role)


def test_counterpart_url_rejects_unknown_role():
    assert not peer.is_allowed_counterpart_url(
        "https://living-archive-backend.onrender.com/api/active-active-guide-capability",
        "unexpected",
    )


def test_provider_bank_uses_peer_secret_not_gateway_secret(monkeypatch):
    monkeypatch.setenv(peer.PEER_SECRET_ENV, "peer-dedicated-test")
    monkeypatch.setenv("USE_PROVIDER_BANK_SHARED_SECRET", "gateway-dedicated-test")
    assert provider_bank._active_active_secret() == "peer-dedicated-test"
