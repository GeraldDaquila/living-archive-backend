"""Authenticated, bounded Primary-to-Mirror Safety continuity probe.

The routes remain dormant unless their dedicated probe credentials and fixed
Mirror URL are configured. Visitor session signing remains a separate secret.
"""
from __future__ import annotations

import asyncio
import hashlib
import hmac
import json
import logging
import os
import re
import secrets
import threading
import time
from collections import OrderedDict, deque
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request as UrlRequest, build_opener

from fastapi import Request
from fastapi.responses import JSONResponse

PROTOCOL_VERSION = "v1"
PRIMARY_PATH = "/internal/safety/cross-instance-probe"
MIRROR_PATH = "/internal/safety/verify-probe"
_MIRROR_HOST = "living-archive-backend-mirror.onrender.com"
_SYNTHETIC_STATE = "readiness_probe"
_SYNTHETIC_QUESTION = "Safety cross-instance readiness probe."
_MAX_BODY_BYTES = 4096
_CLOCK_SKEW_SECONDS = 60
_NONCE_TTL_SECONDS = 120
_NONCE_LIMIT = 2048
_NONCE_RE = re.compile(r"^[A-Za-z0-9_-]{20,128}$")
_PROBE_ID_RE = re.compile(r"^[A-Za-z0-9._-]{8,80}$")
_NONCES: OrderedDict[str, float] = OrderedDict()
_RATE_EVENTS = {"primary-trigger": deque(), "mirror-peer": deque()}
_RATE_LOCK = threading.Lock()
_NONCE_LOCK = threading.Lock()


def _secret(name: str) -> bytes:
    return str(os.getenv(name) or "").encode("utf-8")


def _visitor_session_secret() -> bytes:
    from safety_session import _SECRET
    return _SECRET


def _primary_configuration_status() -> dict[str, bool]:
    trigger = _secret("SAFETY_PROBE_TRIGGER_SECRET")
    peer = _secret("SAFETY_PROBE_PEER_SECRET")
    session = _visitor_session_secret()
    return {
        "trigger_present_and_long_enough": len(trigger) >= 32,
        "peer_present_and_long_enough": len(peer) >= 32,
        "visitor_session_secret_present": bool(session),
        "trigger_peer_distinct": bool(trigger and peer and not hmac.compare_digest(trigger, peer)),
        "trigger_session_distinct": bool(trigger and session and not hmac.compare_digest(trigger, session)),
        "peer_session_distinct": bool(peer and session and not hmac.compare_digest(peer, session)),
        "probe_secrets_distinct": bool(
            trigger and peer and session
            and not hmac.compare_digest(trigger, peer)
            and not hmac.compare_digest(trigger, session)
            and not hmac.compare_digest(peer, session)
        ),
        "mirror_url_valid": _valid_mirror_url(os.getenv("SAFETY_PROBE_MIRROR_VERIFY_URL", "")),
    }


def _enabled_primary() -> bool:
    return all(_primary_configuration_status().values())


def _valid_mirror_url(value: str) -> bool:
    try:
        parsed = urlsplit(str(value or "").strip())
        return (
            parsed.scheme == "https"
            and parsed.hostname == _MIRROR_HOST
            and parsed.port in (None, 443)
            and parsed.username is None
            and parsed.password is None
            and parsed.path == MIRROR_PATH
            and not parsed.query
            and not parsed.fragment
        )
    except Exception:
        return False


def _fresh(timestamp: int, now: int | None = None) -> bool:
    current = int(time.time()) if now is None else int(now)
    return abs(current - timestamp) <= _CLOCK_SKEW_SECONDS


def _allow_rate(namespace: str, now: float | None = None) -> bool:
    current = time.time() if now is None else float(now)
    with _RATE_LOCK:
        events = _RATE_EVENTS[namespace]
        while events and current - events[0] > 60:
            events.popleft()
        if len(events) >= 6:
            return False
        events.append(current)
        return True


def _consume_nonce(namespace: str, nonce: str, now: float | None = None) -> bool:
    current = time.time() if now is None else float(now)
    key = f"{namespace}:{nonce}"
    with _NONCE_LOCK:
        expired = [item for item, seen in _NONCES.items() if current - seen > _NONCE_TTL_SECONDS]
        for item in expired:
            _NONCES.pop(item, None)
        if key in _NONCES:
            return False
        _NONCES[key] = current
        while len(_NONCES) > _NONCE_LIMIT:
            _NONCES.popitem(last=False)
        return True


def _canonical(method: str, path: str, timestamp: str, nonce: str, body: bytes) -> bytes:
    digest = hashlib.sha256(body).hexdigest()
    return "\n".join((method.upper(), path, timestamp, nonce, digest)).encode("utf-8")


def _signature(secret: bytes, method: str, path: str, timestamp: str, nonce: str, body: bytes) -> str:
    return hmac.new(secret, _canonical(method, path, timestamp, nonce, body), hashlib.sha256).hexdigest()


async def _bounded_body(request: Request) -> bytes | None:
    chunks: list[bytes] = []
    size = 0
    async for chunk in request.stream():
        size += len(chunk)
        if size > _MAX_BODY_BYTES:
            return None
        chunks.append(chunk)
    return b"".join(chunks)


def _json_object(raw: bytes) -> dict | None:
    try:
        value = json.loads(raw.decode("utf-8"))
        return value if isinstance(value, dict) else None
    except Exception:
        return None


def _mirror_target() -> str:
    return str(os.getenv("SAFETY_PROBE_MIRROR_VERIFY_URL") or "").strip()


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, request, file_pointer, code, message, headers, new_url):
        return None


def _call_mirror(token: str, probe_id: str) -> bool:
    from safety_session import safety_session_available

    peer_secret = _secret("SAFETY_PROBE_PEER_SECRET")
    target = _mirror_target()
    if len(peer_secret) < 32 or not _valid_mirror_url(target) or not safety_session_available():
        return False
    body = json.dumps(
        {"protocol_version": PROTOCOL_VERSION, "probe_id": probe_id, "token": token},
        separators=(",", ":"),
        sort_keys=True,
    ).encode("utf-8")
    timestamp = str(int(time.time()))
    nonce = secrets.token_urlsafe(24)
    signature = _signature(peer_secret, "POST", MIRROR_PATH, timestamp, nonce, body)
    request = UrlRequest(
        target,
        data=body,
        method="POST",
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json",
            "X-Safety-Probe-Timestamp": timestamp,
            "X-Safety-Probe-Nonce": nonce,
            "X-Safety-Probe-Signature": signature,
        },
    )
    try:
        opener = build_opener(_NoRedirect())
        with opener.open(request, timeout=5) as response:
            if int(getattr(response, "status", 0)) != 200:
                return False
            payload = _json_object(response.read(1025))
            return bool(
                payload
                and len(json.dumps(payload)) <= 1024
                and payload.get("verified") is True
                and set(payload) == {"verified"}
            )
    except Exception:
        return False


async def _primary_probe(request: Request):
    configuration = _primary_configuration_status()
    if not all(configuration.values()):
        # Log only boolean configuration checks; never log secret values or lengths.
        logging.getLogger(__name__).warning(
            "Safety cross-instance probe is dormant; configuration checks: %s",
            json.dumps(configuration, sort_keys=True),
        )
        return JSONResponse({"status": "not_enabled", "verified": False}, status_code=404)
    trigger_secret = _secret("SAFETY_PROBE_TRIGGER_SECRET")
    supplied = request.headers.get("authorization", "")
    if not supplied.startswith("Bearer ") or not hmac.compare_digest(
        supplied[7:].encode("utf-8"), trigger_secret
    ):
        return JSONResponse({"status": "not_authorized", "verified": False}, status_code=401)

    raw = await _bounded_body(request)
    payload = _json_object(raw) if raw is not None else None
    if not payload or set(payload) != {"probe_id", "timestamp", "nonce"}:
        return JSONResponse({"status": "invalid_probe", "verified": False}, status_code=400)
    probe_id, timestamp, nonce = payload.get("probe_id"), payload.get("timestamp"), payload.get("nonce")
    if (
        not isinstance(probe_id, str)
        or not _PROBE_ID_RE.fullmatch(probe_id)
        or isinstance(timestamp, bool)
        or not isinstance(timestamp, int)
        or not _fresh(timestamp)
        or not isinstance(nonce, str)
        or not _NONCE_RE.fullmatch(nonce)
    ):
        return JSONResponse({"status": "invalid_probe", "verified": False}, status_code=400)
    if not _allow_rate("primary-trigger"):
        return JSONResponse({"status": "rate_limited", "verified": False}, status_code=429)
    if not _consume_nonce("primary-trigger", nonce):
        return JSONResponse({"status": "rejected", "verified": False}, status_code=409)

    from safety_session import issue_safety_session

    token = issue_safety_session(
        state=_SYNTHETIC_STATE,
        question=_SYNTHETIC_QUESTION,
        request_id=probe_id,
    )
    if not token:
        return JSONResponse({"status": "not_ready", "verified": False}, status_code=503)
    verified = await asyncio.to_thread(_call_mirror, token, probe_id)
    return JSONResponse(
        {
            "protocol_version": PROTOCOL_VERSION,
            "target": "USE2-Mirror",
            "verified": verified,
            "status": "verified" if verified else "not_verified",
        },
        status_code=200 if verified else 503,
    )


async def _mirror_verify(request: Request):
    peer_secret = _secret("SAFETY_PROBE_PEER_SECRET")
    session_secret = _visitor_session_secret()
    if (
        len(peer_secret) < 32
        or not session_secret
        or hmac.compare_digest(peer_secret, session_secret)
    ):
        return JSONResponse({"verified": False}, status_code=404)
    raw = await _bounded_body(request)
    payload = _json_object(raw) if raw is not None else None
    timestamp = request.headers.get("x-safety-probe-timestamp", "")
    nonce = request.headers.get("x-safety-probe-nonce", "")
    supplied_signature = request.headers.get("x-safety-probe-signature", "")
    try:
        parsed_timestamp = int(timestamp)
    except (TypeError, ValueError):
        parsed_timestamp = -1
    if (
        not payload
        or set(payload) != {"protocol_version", "probe_id", "token"}
        or payload.get("protocol_version") != PROTOCOL_VERSION
        or not isinstance(payload.get("probe_id"), str)
        or not _PROBE_ID_RE.fullmatch(payload["probe_id"])
        or not isinstance(payload.get("token"), str)
        or len(payload["token"]) > 2048
        or not _NONCE_RE.fullmatch(nonce)
        or not re.fullmatch(r"^[0-9a-f]{64}$", supplied_signature)
        or not _fresh(parsed_timestamp)
    ):
        return JSONResponse({"verified": False}, status_code=401)

    expected = _signature(peer_secret, "POST", MIRROR_PATH, timestamp, nonce, raw)
    if not hmac.compare_digest(expected, supplied_signature):
        return JSONResponse({"verified": False}, status_code=401)
    if not _allow_rate("mirror-peer"):
        return JSONResponse({"verified": False}, status_code=429)
    if not _consume_nonce("mirror-peer", nonce):
        return JSONResponse({"verified": False}, status_code=409)

    from safety_session import verify_safety_session

    claims = verify_safety_session(payload["token"])
    verified = claims == {
        "state": _SYNTHETIC_STATE,
        "question": _SYNTHETIC_QUESTION,
    }
    return JSONResponse(
        {"verified": verified},
        status_code=200 if verified else 503,
    )


def register_safety_cross_instance_routes(app) -> None:
    """Attach hidden internal routes to the existing FastAPI app."""
    app.add_api_route(
        PRIMARY_PATH,
        _primary_probe,
        methods=["POST"],
        include_in_schema=False,
        name="internal_safety_cross_instance_probe",
    )
    app.add_api_route(
        MIRROR_PATH,
        _mirror_verify,
        methods=["POST"],
        include_in_schema=False,
        name="internal_safety_verify_probe",
    )
