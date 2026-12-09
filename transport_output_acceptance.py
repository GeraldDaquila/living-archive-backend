"""Explicit selected invocation output acceptance."""
from dataclasses import dataclass

@dataclass(frozen=True)
class OutputAcceptance:
    invocation_id: str
    provider: str
    model: str
    output_sha256: str
    accepted: bool
    schema_valid: bool

    def __post_init__(self):
        if not self.invocation_id or not self.provider or not self.model:
            raise ValueError("output acceptance identity is required")
        if not self.output_sha256 or not self.accepted or not self.schema_valid:
            raise ValueError("output acceptance must represent accepted, schema-valid output")
