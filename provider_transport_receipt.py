"""Validated, secret-free receipt for a concrete provider HTTP response.

A receipt proves that an instrumented adapter observed a response from the
recorded HTTPS endpoint and that the retained response bytes match its digest.
It does not independently prove provider ownership of that endpoint.
"""
from dataclasses import dataclass
import hashlib
from urllib.parse import urlsplit, urlunsplit


def _canonical_endpoint(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("provider endpoint is required")
    parsed = urlsplit(value.strip())
    if parsed.scheme.casefold() != "https" or not parsed.hostname:
        raise ValueError("provider endpoint must be an HTTPS URL")
    if parsed.username is not None or parsed.password is not None:
        raise ValueError("provider endpoint must not contain user information")
    if parsed.query or parsed.fragment:
        raise ValueError("provider endpoint must not contain query or fragment data")
    host = parsed.hostname.casefold()
    port = parsed.port
    if port not in (None, 443):
        host = host + ":" + str(port)
    path = parsed.path or "/"
    return urlunsplit(("https", host, path, "", ""))


@dataclass(frozen=True)
class ProviderTransportReceipt:
    invocation_id: str
    provider: str
    model: str
    endpoint: str
    http_status: int
    response_length: int
    response_sha256: str

    @classmethod
    def capture(cls, *, invocation_id, provider, model, endpoint,
                http_status, response_bytes):
        if not all(isinstance(value, str) and value.strip()
                   for value in (invocation_id, provider, model)):
            raise ValueError("transport invocation identity is required")
        if not isinstance(response_bytes, bytes) or not response_bytes:
            raise ValueError("non-empty raw response bytes are required")
        if isinstance(http_status, bool) or not isinstance(http_status, int):
            raise ValueError("HTTP status must be an integer")
        if not 100 <= http_status <= 599:
            raise ValueError("HTTP status is outside the valid range")
        return cls(
            invocation_id=invocation_id,
            provider=provider.strip(),
            model=model.strip(),
            endpoint=_canonical_endpoint(endpoint),
            http_status=http_status,
            response_length=len(response_bytes),
            response_sha256=hashlib.sha256(response_bytes).hexdigest(),
        )

    def validate(self, *, invocation_id, provider, model, endpoint,
                 http_status, response_bytes):
        if not isinstance(response_bytes, bytes) or not response_bytes:
            raise ValueError("non-empty raw response bytes are required")
        expected_endpoint = _canonical_endpoint(endpoint)
        expected_digest = hashlib.sha256(response_bytes).hexdigest()
        expected = (
            invocation_id, provider, model, expected_endpoint, http_status,
            len(response_bytes), expected_digest,
        )
        actual = (
            self.invocation_id, self.provider, self.model, self.endpoint,
            self.http_status, self.response_length, self.response_sha256,
        )
        if actual != expected:
            raise ValueError("provider transport receipt does not match observed response")
        return True

    def safe_metadata(self):
        """Return receipt fields safe for structured diagnostics; no body or secrets."""
        return {
            "invocation_id": self.invocation_id,
            "provider": self.provider,
            "model": self.model,
            "endpoint": self.endpoint,
            "http_status": self.http_status,
            "response_length": self.response_length,
            "response_sha256": self.response_sha256,
        }
