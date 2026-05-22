from dataclasses import dataclass
from decimal import Decimal
from typing import Any, Protocol


class ProviderError(Exception):
    """Base provider exception."""


class ProviderConfigurationError(ProviderError):
    """Raised when a provider is selected but not configured."""


class TransientProviderError(ProviderError):
    """Raised when a provider call can be retried."""


@dataclass(frozen=True)
class ProviderResponse:
    provider_name: str
    model_name: str
    output_payload: dict[str, Any]
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
    estimated_cost_usd: Decimal | None = None


class AIProvider(Protocol):
    name: str

    async def run_workflow(
        self,
        workflow_name: str,
        input_payload: dict[str, Any],
    ) -> ProviderResponse:
        """Run an AI workflow and return normalized output plus usage metadata."""

