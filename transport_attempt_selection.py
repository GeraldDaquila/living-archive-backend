"""Selection record for the one accepted transport attempt."""
from dataclasses import dataclass

@dataclass(frozen=True)
class SelectedAttempt:
    invocation_id: str
    provider: str
    model: str
    selection_reason: str

    def __post_init__(self):
        if not all((self.invocation_id, self.provider, self.model, self.selection_reason)):
            raise ValueError("selected attempt requires complete identity and reason")
