from typing import Any, Protocol

from relayforge.ai.schemas import InvestigationResult


class AIProvider(Protocol):
    name: str

    def investigate(self, context: dict[str, Any]) -> InvestigationResult:
        """Return a schema-validated investigation. Implementations must not invent live-model metrics."""
