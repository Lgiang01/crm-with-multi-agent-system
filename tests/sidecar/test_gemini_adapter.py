"""
Unit tests for Gemini Provider Adapter and Mock Provider.
"""

from unittest.mock import MagicMock, patch
import pytest
import httpx
from pydantic import BaseModel, ConfigDict, Field

from sidecar.providers import (
    CircuitBreakerOpenError,
    GeminiProvider,
    GeminiProviderError,
    GeminiQuotaExceededError,
    GeminiTimeoutError,
    MockLLMProvider,
)


class SampleActionSchema(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    action: str = Field(description="Action key")
    confidence: float = Field(ge=0.0, le=1.0)


def test_mock_provider_text_generation():
    provider = MockLLMProvider(default_text="Mocked analysis text", simulated_tokens=200)
    resp = provider.generate("Analyze query")
    assert resp.content == "Mocked analysis text"
    assert resp.usage.total_tokens == 200
    assert provider.invocation_count == 1
    assert provider.last_prompt == "Analyze query"


def test_mock_provider_structured_generation():
    payload = {"action": "tasks.create_task", "confidence": 0.95}
    provider = MockLLMProvider(default_structured_payload=payload)
    result = provider.generate_structured("Select action", response_schema=SampleActionSchema)
    assert isinstance(result, SampleActionSchema)
    assert result.action == "tasks.create_task"
    assert result.confidence == 0.95


@patch("httpx.Client.post")
def test_gemini_provider_successful_generation(mock_post):
    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = {
        "candidates": [
            {
                "content": {"parts": [{"text": "Gemini response text"}]},
                "finishReason": "STOP",
            }
        ],
        "usageMetadata": {
            "promptTokenCount": 50,
            "candidatesTokenCount": 25,
            "totalTokenCount": 75,
        },
    }
    mock_post.return_value = mock_resp

    provider = GeminiProvider(api_key="test-key", model_name="gemini-3.6-flash")
    resp = provider.generate("Hello world")

    assert resp.content == "Gemini response text"
    assert resp.usage.total_tokens == 75
    assert resp.finish_reason == "STOP"


@patch("httpx.Client.post")
def test_gemini_provider_429_quota_exhausted(mock_post):
    mock_resp = MagicMock()
    mock_resp.status_code = 429
    mock_post.return_value = mock_resp

    provider = GeminiProvider(api_key="test-key", max_retries=2)
    with patch("time.sleep"):  # Speed up retries
        with pytest.raises(GeminiQuotaExceededError, match="quota exhausted"):
            provider.generate("Query")


@patch("httpx.Client.post")
def test_gemini_provider_timeout_error(mock_post):
    mock_post.side_effect = httpx.TimeoutException("Read timeout")

    provider = GeminiProvider(api_key="test-key", max_retries=2, timeout_seconds=5)
    with patch("time.sleep"):
        with pytest.raises(GeminiTimeoutError, match="timed out"):
            provider.generate("Query")


def test_circuit_breaker_trips_after_consecutive_failures():
    provider = GeminiProvider(api_key="test-key", circuit_threshold=3, circuit_reset_seconds=60)

    # Simulate 3 consecutive failures
    for _ in range(3):
        provider._record_failure()

    with pytest.raises(CircuitBreakerOpenError, match="Circuit Breaker is OPEN"):
        provider.generate("Query")
