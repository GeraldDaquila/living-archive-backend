"""Selected output identity and digest gate."""
from dataclasses import dataclass

@dataclass(frozen=True)
class SelectedOutput:
    invocation_id: str
    provider: str
    model: str
    output_sha256: str

    def __post_init__(self):
        if not all((self.invocation_id, self.provider, self.model, self.output_sha256)):
            raise ValueError("selected output requires complete identity and digest")
