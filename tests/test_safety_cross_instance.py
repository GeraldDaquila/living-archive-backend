import json
import time
from urllib.request import Request

from fastapi import FastAPI
from fastapi.testclient import TestClient

import safety_cross_instance as probe
import safety_session


def _app():
    app = FastAPI()
    probe.register_safety_cross_instance_routes(app)
    return app


def _signed_mirror_request(token, secret, nonce=None, timestamp=None):
    nonce = nonce or "n" * 24
    timestamp = str(timestamp or int(time.time()))
    body = json.dumps(
        {"protocol_version": "v1", "probe_id": "test-probe-0001", "token": token},
        separators=(",", ":"),
        sort_keys=True,
    ).encode()
    key = secret.encode("utf-8") if isinstance(secret, str) else secret
    signature = probe._signature(key, "POST", probe.MIRROR_PATH, timestamp, nonce, body)
    return body, {
        "X-Safety-Probe-Timestamp": timestamp,
        "X-Safety-Probe-Nonce": nonce,
        "X-Safety-Probe-Signature": signature,
    }


def test_internal_routes_are_not_published_in_openapi_and_fail_closed_when_disabled(monkeypatch):
    monkeypatch.delenv("SAFETY_PROBE_TRIGGER_SECRET", raising=False)
    monkeypatch.delenv("SAFETY_PROBE_PEER_SECRET", raising=False)
    app = _app()
    assert probe.PRIMARY_PATH not in app.openapi()["paths"]
    assert probe.MIRROR_PATH not in app.openapi()["paths"]
    response = TestClient(app).post(probe.PRIMARY_PATH, json={})
    assert response.status_code == 404
    assert response.json()["verified"] is False


def test_mirror_verifies_only_peer_signed_synthetic_session(monkeypatch):
    peer = "p" * 48
    monkeypatch.setenv("SAFETY_PROBE_PEER_SECRET", peer)
    monkeypatch.setattr(safety_session, "_SECRET", b"session-key-shared-between-instances")
    token = safety_session.issue_safety_session(
        state=probe._SYNTHETIC_STATE,
        question=probe._SYNTHETIC_QUESTION,
        request_id="test-probe-0001",
    )
    body, headers = _signed_mirror_request(token, peer, nonce="mirror-valid-nonce-0000001")
    response = TestClient(_app()).post(probe.MIRROR_PATH, content=body, headers=headers)
    assert response.status_code == 200
    assert response.json() == {"verified": True}
    assert token not in response.text


def test_mirror_rejects_tampered_signature_and_replay(monkeypatch):
    peer = "p" * 48
    monkeypatch.setenv("SAFETY_PROBE_PEER_SECRET", peer)
    monkeypatch.setattr(safety_session, "_SECRET", b"session-key-shared-between-instances")
    token = safety_session.issue_safety_session(
        state=probe._SYNTHETIC_STATE,
        question=probe._SYNTHETIC_QUESTION,
    )
    body, headers = _signed_mirror_request(token, peer, nonce="mirror-replay-nonce-00000001")
    bad = dict(headers, **{"X-Safety-Probe-Signature": "0" * 64})
    client = TestClient(_app())
    bad_response = client.post(probe.MIRROR_PATH, content=body, headers=bad)
    assert bad_response.status_code == 401
    assert bad_response.json() == {"verified": False}
    assert client.post(probe.MIRROR_PATH, content=body, headers=headers).status_code == 200
    replay = client.post(probe.MIRROR_PATH, content=body, headers=headers)
    assert replay.status_code == 409
    assert replay.json() == {"verified": False}


def test_primary_to_mirror_probe_uses_distinct_credentials_and_returns_boolean_only(monkeypatch):
    trigger = "t" * 48
    peer = "p" * 48
    session_key = b"session-key-shared-between-instances"
    monkeypatch.setenv("SAFETY_PROBE_TRIGGER_SECRET", trigger)
    monkeypatch.setenv("SAFETY_PROBE_PEER_SECRET", peer)
    monkeypatch.setenv("SAFETY_PROBE_MIRROR_VERIFY_URL", "https://living-archive-backend-mirror.onrender.com/internal/safety/verify-probe")
    monkeypatch.setattr(safety_session, "_SECRET", session_key)
    mirror_client = TestClient(_app())

    class MirrorResponse:
        status = 200
        def __enter__(self): return self
        def __exit__(self, *args): return False
        def read(self, size=-1):
            content = mirror_result_holder["response"].content
            return content[:size] if size >= 0 else content

    def fake_urlopen(request: Request, timeout=5):
        assert request.full_url == "https://living-archive-backend-mirror.onrender.com/internal/safety/verify-probe"
        assert timeout == 5
        mirror_result_holder["response"] = mirror_client.post(
            probe.MIRROR_PATH,
            content=request.data,
            headers={
                "X-Safety-Probe-Timestamp": request.get_header("X-safety-probe-timestamp"),
                "X-Safety-Probe-Nonce": request.get_header("X-safety-probe-nonce"),
                "X-Safety-Probe-Signature": request.get_header("X-safety-probe-signature"),
            },
        )
        return MirrorResponse()

    mirror_result_holder = {}
    class FakeOpener:
        def open(self, request, timeout=5):
            return fake_urlopen(request, timeout=timeout)
    monkeypatch.setattr(probe, "build_opener", lambda *handlers: FakeOpener())
    client = TestClient(_app())
    response = client.post(
        probe.PRIMARY_PATH,
        headers={"Authorization": f"Bearer {trigger}"},
        json={
            "probe_id": "primary-probe-0001",
            "timestamp": int(time.time()),
            "nonce": "primary-trigger-nonce-000001",
        },
    )
    assert mirror_result_holder["response"].status_code == 200
    assert response.status_code == 200
    assert response.json() == {
        "protocol_version": "v1",
        "target": "USE2-Mirror",
        "verified": True,
        "status": "verified",
    }
    assert "token" not in response.text
    assert session_key.decode() not in response.text


def test_primary_trigger_nonce_cannot_be_replayed(monkeypatch):
    trigger = "t" * 48
    peer = "p" * 48
    monkeypatch.setenv("SAFETY_PROBE_TRIGGER_SECRET", trigger)
    monkeypatch.setenv("SAFETY_PROBE_PEER_SECRET", peer)
    monkeypatch.setenv("SAFETY_PROBE_MIRROR_VERIFY_URL", "https://living-archive-backend-mirror.onrender.com/internal/safety/verify-probe")
    monkeypatch.setattr(safety_session, "_SECRET", b"session-key-for-probe-test")
    class OfflineOpener:
        def open(self, *args, **kwargs):
            raise OSError("offline test")
    monkeypatch.setattr(probe, "build_opener", lambda *handlers: OfflineOpener())
    client = TestClient(_app())
    payload = {
        "probe_id": "primary-probe-0002",
        "timestamp": int(time.time()),
        "nonce": "primary-trigger-nonce-000002",
    }
    headers = {"Authorization": f"Bearer {trigger}"}
    assert client.post(probe.PRIMARY_PATH, headers=headers, json=payload).status_code == 503
    assert client.post(probe.PRIMARY_PATH, headers=headers, json=payload).status_code == 409


def test_mirror_rejects_primary_token_when_session_keys_differ(monkeypatch):
    peer = "p" * 48
    monkeypatch.setenv("SAFETY_PROBE_PEER_SECRET", peer)
    monkeypatch.setattr(safety_session, "_SECRET", b"primary-session-key")
    token = safety_session.issue_safety_session(
        state=probe._SYNTHETIC_STATE,
        question=probe._SYNTHETIC_QUESTION,
    )
    body, headers = _signed_mirror_request(token, peer, nonce="mirror-different-key-nonce")
    monkeypatch.setattr(safety_session, "_SECRET", b"different-mirror-session-key")
    response = TestClient(_app()).post(probe.MIRROR_PATH, content=body, headers=headers)
    assert response.status_code == 503
    assert response.json() == {"verified": False}
    assert token not in response.text


def test_mirror_url_is_pinned_to_the_configured_recovery_peer():
    assert probe._valid_mirror_url(
        "https://living-archive-backend-mirror.onrender.com/internal/safety/verify-probe"
    )
    assert not probe._valid_mirror_url(
        "https://attacker.example/internal/safety/verify-probe"
    )
    assert not probe._valid_mirror_url(
        "http://living-archive-backend-mirror.onrender.com/internal/safety/verify-probe"
    )
    assert not probe._valid_mirror_url(
        "https://living-archive-backend-mirror.onrender.com.evil.example/internal/safety/verify-probe"
    )
    assert not probe._valid_mirror_url(
        "https://living-archive-backend-mirror.onrender.com/internal/safety/verify-probe/"
    )


def test_internal_routes_are_registered_behind_the_production_asgi_boundary(monkeypatch):
    monkeypatch.delenv("SAFETY_PROBE_TRIGGER_SECRET", raising=False)
    monkeypatch.delenv("SAFETY_PROBE_PEER_SECRET", raising=False)
    monkeypatch.delenv("SAFETY_PROBE_MIRROR_VERIFY_URL", raising=False)
    import guide_runtime
    import main

    registered = {getattr(route, "path", None) for route in guide_runtime.app.routes}
    assert probe.PRIMARY_PATH in registered
    assert probe.MIRROR_PATH in registered
    assert probe.PRIMARY_PATH not in guide_runtime.app.openapi()["paths"]
    assert probe.MIRROR_PATH not in guide_runtime.app.openapi()["paths"]

    response = TestClient(main.app).post(probe.PRIMARY_PATH, json={})
    assert response.status_code == 404
    assert response.json()["verified"] is False


def test_mirror_disabled_response_is_boolean_only(monkeypatch):
    monkeypatch.delenv("SAFETY_PROBE_PEER_SECRET", raising=False)
    response = TestClient(_app()).post(
        probe.MIRROR_PATH,
        content=b"{}",
        headers={"Content-Type": "application/json"},
    )
    assert response.status_code == 404
    assert response.json() == {"verified": False}


def test_primary_and_mirror_reject_probe_credentials_reused_as_session_keys(monkeypatch):
    shared = "s" * 48
    monkeypatch.setenv("SAFETY_PROBE_TRIGGER_SECRET", "t" * 48)
    monkeypatch.setenv("SAFETY_PROBE_PEER_SECRET", shared)
    monkeypatch.setenv(
        "SAFETY_PROBE_MIRROR_VERIFY_URL",
        "https://living-archive-backend-mirror.onrender.com/internal/safety/verify-probe",
    )
    monkeypatch.setattr(safety_session, "_SECRET", shared.encode())
    assert probe._enabled_primary() is False
    response = TestClient(_app()).post(
        probe.MIRROR_PATH,
        content=b"{}",
        headers={"Content-Type": "application/json"},
    )
    assert response.status_code == 404
    assert response.json() == {"verified": False}
