from app.core.config import Settings, get_settings
from app.providers.base import AIProvider
from app.providers.mock import MockAIProvider
from app.providers.openai import OpenAIProvider


def get_ai_provider(settings: Settings | None = None) -> AIProvider:
    active_settings = settings or get_settings()
    if active_settings.ai_provider == "openai":
        return OpenAIProvider(active_settings.openai_api_key, active_settings.openai_model)
    return MockAIProvider()

