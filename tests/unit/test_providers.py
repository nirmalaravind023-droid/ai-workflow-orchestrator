import asyncio

import pytest

from app.providers.base import ProviderError, TransientProviderError
from app.providers.mock import MockAIProvider


def test_mock_provider_returns_normalized_response():
    provider = MockAIProvider()

    response = asyncio.run(
        provider.run_workflow(
            "summarize_document",
            {"text": "A production backend should be observable and testable."},
        )
    )

    assert response.provider_name == "mock"
    assert response.model_name == "mock-deterministic-v1"
    assert response.output_payload["workflow"] == "summarize_document"
    assert response.total_tokens > 0


def test_mock_provider_can_simulate_retryable_failure():
    provider = MockAIProvider()

    with pytest.raises(TransientProviderError):
        asyncio.run(
            provider.run_workflow("summarize_document", {"simulate_transient_failure": True})
        )


def test_mock_provider_can_simulate_non_retryable_failure():
    provider = MockAIProvider()

    with pytest.raises(ProviderError):
        asyncio.run(provider.run_workflow("summarize_document", {"simulate_failure": True}))
