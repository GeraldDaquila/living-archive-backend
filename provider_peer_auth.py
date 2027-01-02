"""Dedicated authentication and destination policy for active-active peer calls.

This credential is intentionally separate from the general Provider Bank gateway
credential. Rotation supports a short overlap window; the current secret remains
mandatory so a stale previous-only configuration fails closed.
"""
from __future__ import annotations

import hmac
import os
from urllib.parse import urlsplit

PEER_SECRET_ENV = "USE_ACTIVE_ACTIVE_PEER_SECRET"
PEER_SECRET_PREVIOUS_ENV = "USE_ACTIVE_ACTIVE_PEER_SECRET_PREVIOUS"
PEER_PATH = "/api/active-active-guide-capability"
PRIMARY_HOST = "living-archive-backend.onrender.com"
SECONDARY_HOST = "living-archive-backend-mirror.onrender.com"


def _current_secret() -> str:
    return str(os.getenv(PEER_SECRET_ENV) or "").strip()


def _previous_secret() -> str:
    return str(os.getenv(PEER_SECRET_PREVIOUS_ENV) or "").strip()



def authorize_active_active_peer(token: str | None) -> None:
    # Keep provider_bank importable in lightweight test/runtime contexts that do
    # not load FastAPI; only the HTTP route needs the framework exception type.
    from fastapi import HTTPException

    current = _current_secret()
    if not current:
        raise HTTPException(
            status_code=503,
            detail="Active-active peer authentication is not configured.",
        )
    supplied = str(token or "").strip()
    accepted = (current, _previous_secret())
    if not supplied or not any(
        candidate and hmac.compare_digest(supplied, candidate)
        for candidate in accepted
    ):
        raise HTTPException(
            status_code=401,
            detail="Active-active peer authorization failed.",
        )


def is_allowed_counterpart_url(url: str, role: str) -> bool:
    """Allow only the opposite production peer over HTTPS on the fixed route."""
    if role not in {"primary", "secondary"}:
        return False
    expected_host = SECONDARY_HOST if role == "primary" else PRIMARY_HOST
    try:
        parsed = urlsplit(str(url or "").strip())
        return (
            parsed.scheme.casefold() == "https"
            and (parsed.hostname or "").casefold() == expected_host
            and parsed.port in (None, 443)
            and parsed.username is None
            and parsed.password is None
            and parsed.path == PEER_PATH
            and not parsed.query
            and not parsed.fragment
        )
    except ValueError:
        return False
