"""Validated, secret-free receipt for a concrete provider HTTP response.

The receipt records the HTTPS origin and a digest of the request path, never
the path itself. It binds the exact response bytes observed by an adapter.
It does not independently prove provider ownership of the endpoint.
"""
from dataclasses import dataclass
import hashlib
import ipaddress
from urllib.parse import urlsplit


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
    try:
        port = parsed.port
    except ValueError as exc:
        raise ValueError("provider endpoint has an invalid port") from exc
    host = parsed.hostname.casefold()
    # URL origins must bracket IPv6 literals; urlsplit().hostname removes
    # those brackets, so restore them after validating the literal.
    if ":" in host:
        try:
            host = "[" + ipaddress.IPv6Address(host).compressed + "]"
        except ipaddress.AddressValueError as exc:
            raise ValueError("provider endpoint has an invalid IP literal") from exc
    if port not in (None, 443):
        host += ":" + str(port)
    origin = "https://" + host
    path = parsed.path or "/"
    path_digest = hashlib.sha256(path.encode("utf-8")).hexdigest()
    return origin, path_digest


@dataclass(frozen=True)
class ProviderTransportReceipt:
    invocation_id: str
    provider: str
    model: str
    endpoint_origin: str
    endpoint_path_sha256: str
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
        origin, path_digest = _canonical_endpoint(endpoint)
        return cls(
            invocation_id=invocation_id,
            provider=provider.strip(),
            model=model.strip(),
            endpoint_origin=origin,
            endpoint_path_sha256=path_digest,
            http_status=http_status,
            response_length=len(response_bytes),
            response_sha256=hashlib.sha256(response_bytes).hexdigest(),
        )

    def validate(self, *, invocation_id, provider, model, endpoint,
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
        origin, path_digest = _canonical_endpoint(endpoint)
        expected = (
            invocation_id, provider.strip(), model.strip(), origin, path_digest, http_status,
            len(response_bytes), hashlib.sha256(response_bytes).hexdigest(),
        )
        actual = (
            self.invocation_id, self.provider, self.model, self.endpoint_origin,
            self.endpoint_path_sha256, self.http_status, self.response_length,
            self.response_sha256,
        )
        if actual != expected:
            raise ValueError("provider transport receipt does not match observed response")
        return True

    def safe_metadata(self):
        """Return diagnostic metadata without body, query, or endpoint path."""
        return {
            "invocation_id": self.invocation_id,
            "provider": self.provider,
            "model": self.model,
            "endpoint_origin": self.endpoint_origin,
            "endpoint_path_sha256": self.endpoint_path_sha256,
            "http_status": self.http_status,
            "response_length": self.response_length,
            "response_sha256": self.response_sha256,
        }
