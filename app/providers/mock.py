import asyncio
from typing import Any

from app.providers.base import ProviderError, ProviderResponse, TransientProviderError


class MockAIProvider:
    name = "mock"
    model_name = "mock-deterministic-v1"

    async def run_workflow(
        self,
        workflow_name: str,
        input_payload: dict[str, Any],
    ) -> ProviderResponse:
        await asyncio.sleep(0)

        if input_payload.get("simulate_transient_failure"):
            raise TransientProviderError("Simulated transient provider failure")
        if input_payload.get("simulate_failure"):
            raise ProviderError("Simulated provider failure")

        text = str(input_payload.get("text", ""))
        output = {
            "workflow": workflow_name,
            "provider": self.name,
            "result": {
                "summary": text[:180] if text else "No text supplied.",
                "input_keys": sorted(input_payload.keys()),
                "metadata": {
                    "mocked": True,
                    "deterministic": True,
                },
            },
        }
        prompt_tokens = max(len(str(input_payload)) // 4, 1)
        completion_tokens = max(len(str(output)) // 4, 1)

        return ProviderResponse(
            provider_name=self.name,
            model_name=self.model_name,
            output_payload=output,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=prompt_tokens + completion_tokens,
        )

