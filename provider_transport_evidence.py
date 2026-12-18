"""Attempt-scoped response evidence; SDK extraction is never raw wire bytes."""
from dataclasses import dataclass, field
import hashlib, json, uuid

def _digest(data): return hashlib.sha256(data).hexdigest()

@dataclass(frozen=True)
class AttemptIdentity:
    attempt_id: str
    provider: str
    model: str
    operation: str
    ordinal: int
    @classmethod
    def create(cls, provider, model, operation, ordinal):
        if not all(str(x or "").strip() for x in (provider, model, operation)) or int(ordinal) < 1:
            raise ValueError("invalid physical attempt identity")
        return cls(uuid.uuid4().hex, str(provider), str(model), str(operation), int(ordinal))

@dataclass(frozen=True)
class TransportReceipt:
    attempt: AttemptIdentity
    evidence_kind: str
    status_code: int | None
    body_sha256: str
    body_length: int
    complete: bool
    raw_body: bytes = field(repr=False, compare=False, default=b"")
    sdk_response_type: str | None = None
    @classmethod
    def from_http(cls, attempt, status_code, raw_body, *, complete=True):
        if not isinstance(raw_body, bytes): raise TypeError("HTTP receipt requires exact bytes")
        return cls(attempt, "http_response_bytes", int(status_code), _digest(raw_body), len(raw_body), bool(complete), raw_body)
    @classmethod
    def from_sdk_extraction(cls, attempt, extracted_text, response_type, *, complete):
        data = str(extracted_text or "").encode()
        return cls(attempt, "sdk_extracted_response", None, _digest(data), len(data), bool(complete), b"", str(response_type or "unknown"))
    def validate(self, attempt, *, require_complete=True):
        if self.attempt != attempt: raise ValueError("receipt belongs to a different physical attempt")
        if require_complete and not self.complete: raise ValueError("response receipt is incomplete")
        if self.evidence_kind == "http_response_bytes":
            if self.status_code is None or not 200 <= int(self.status_code) < 300:
                raise ValueError("HTTP receipt status is not successful")
            if len(self.raw_body) != self.body_length or _digest(self.raw_body) != self.body_sha256: raise ValueError("HTTP receipt body digest/length mismatch")
        elif self.evidence_kind == "sdk_extracted_response":
            if not self.sdk_response_type: raise ValueError("SDK receipt missing response type")
        else: raise ValueError("unsupported evidence class")
        return True

@dataclass(frozen=True)
class AcceptedOutputLineage:
    attempt: AttemptIdentity
    receipt_sha256: str
    extracted_sha256: str
    parsed_sha256: str
    accepted_sha256: str
    transformations: tuple[str, ...]
    @classmethod
    def bind(cls, receipt, attempt, extracted_text, parsed_value, accepted_value, transformations):
        receipt.validate(attempt)
        steps = tuple(str(x) for x in transformations)
        if not steps or any(not x.strip() for x in steps): raise ValueError("explicit transformation lineage required")
        def d(v):
            b = v if isinstance(v, bytes) else v.encode() if isinstance(v, str) else json.dumps(v, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
            return _digest(b)
        return cls(attempt, receipt.body_sha256, d(extracted_text), d(parsed_value), d(accepted_value), steps)
    def validate(self, receipt, attempt):
        receipt.validate(attempt)
        if self.attempt != attempt or self.receipt_sha256 != receipt.body_sha256: raise ValueError("lineage does not bind to this attempt receipt")
        if not all((self.extracted_sha256, self.parsed_sha256, self.accepted_sha256, self.transformations)): raise ValueError("lineage incomplete")
        return True
