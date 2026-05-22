import json
from typing import Any

from pydantic import SecretStr

from app.providers.base import ProviderConfigurationError, ProviderError, ProviderResponse


class OpenAIProvider:
    name = "openai"

    def __init__(self, api_key: SecretStr | None, model_name: str | None) -> None:
        if not api_key or not api_key.get_secret_value():
            raise ProviderConfigurationError("OPENAI_API_KEY is required when AI_PROVIDER=openai")
        if not model_name:
            raise ProviderConfigurationError("OPENAI_MODEL is required when AI_PROVIDER=openai")
        self.api_key = api_key
        self.model_name = model_name

    async def run_workflow(
        self,
        workflow_name: str,
        input_payload: dict[str, Any],
    ) -> ProviderResponse:
        try:
            from openai import AsyncOpenAI

            client = AsyncOpenAI(api_key=self.api_key.get_secret_value())
            completion = await client.chat.completions.create(
                model=self.model_name,
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "You are an AI workflow execution engine. Return compact JSON-like "
                            "results and avoid exposing secrets or credentials."
                        ),
                    },
                    {
                        "role": "user",
                        "content": json.dumps(
                            {"workflow": workflow_name, "input": input_payload},
                            default=str,
                        ),
                    },
                ],
            )
        except ProviderConfigurationError:
            raise
        except Exception as exc:
            raise ProviderError("OpenAI provider call failed") from exc

        content = completion.choices[0].message.content or ""
        usage = completion.usage
        prompt_tokens = usage.prompt_tokens if usage else 0
        completion_tokens = usage.completion_tokens if usage else 0
        total_tokens = usage.total_tokens if usage else prompt_tokens + completion_tokens

        return ProviderResponse(
            provider_name=self.name,
            model_name=self.model_name,
            output_payload={
                "workflow": workflow_name,
                "provider": self.name,
                "result": content,
            },
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=total_tokens,
        )

