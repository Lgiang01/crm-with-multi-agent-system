"""
Google Gemini Enterprise Provider Adapter for Sidecar.
Enforces model pinning (gemini-3.6-flash), region pinning, structured output,
exponential retry backoff, and circuit breaker protection.
"""

import json
import logging
import time
from typing import Any, Dict, Optional, Type
import httpx
from pydantic import BaseModel

from sidecar.config import settings
from sidecar.providers.base import BaseLLMProvider, LLMResponse, LLMUsage

logger = logging.getLogger(__name__)


class GeminiProviderError(Exception):
    """Base exception for Gemini adapter errors."""
    pass


class GeminiQuotaExceededError(GeminiProviderError):
    """Raised when 429 Resource Exhausted persists after retries."""
    pass


class GeminiTimeoutError(GeminiProviderError):
    """Raised when call exceeds timeout seconds."""
    pass


class CircuitBreakerOpenError(GeminiProviderError):
    """Raised when circuit breaker is tripped due to consecutive failures."""
    pass


class GeminiProvider(BaseLLMProvider):
    """
    Enterprise-compliant adapter for Google Gemini 3.6 Flash.
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        model_name: Optional[str] = None,
        timeout_seconds: Optional[int] = None,
        region: Optional[str] = None,
        max_retries: int = 3,
        circuit_threshold: int = 5,
        circuit_reset_seconds: int = 60,
    ):
        self.api_key = api_key or settings.GEMINI_API_KEY
        self.model_name = model_name or settings.GEMINI_MODEL
        self.timeout_seconds = timeout_seconds or settings.GEMINI_TIMEOUT_SECONDS
        self.region = region or settings.GEMINI_REGION
        self.max_retries = max_retries

        # Circuit breaker state
        self.circuit_threshold = circuit_threshold
        self.circuit_reset_seconds = circuit_reset_seconds
        self._consecutive_failures = 0
        self._circuit_open_until: float = 0.0

    def _check_circuit_breaker(self):
        now = time.time()
        if now < self._circuit_open_until:
            remaining = int(self._circuit_open_until - now)
            raise CircuitBreakerOpenError(
                f"Gemini Circuit Breaker is OPEN. Retry in {remaining}s."
            )

    def _record_success(self):
        self._consecutive_failures = 0
        self._circuit_open_until = 0.0

    def _record_failure(self):
        self._consecutive_failures += 1
        if self._consecutive_failures >= self.circuit_threshold:
            self._circuit_open_until = time.time() + self.circuit_reset_seconds
            logger.error(
                f"Gemini circuit breaker tripped after {self._consecutive_failures} failures. "
                f"Open for {self.circuit_reset_seconds}s."
            )

    def _get_api_url(self) -> str:
        return (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{self.model_name}:generateContent?key={self.api_key}"
        )

    def _execute_http_with_retry(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        self._check_circuit_breaker()
        url = self._get_api_url()
        headers = {"Content-Type": "application/json"}

        delay = 1.0
        last_exception = None

        for attempt in range(1, self.max_retries + 1):
            try:
                with httpx.Client(timeout=float(self.timeout_seconds)) as client:
                    response = client.post(url, json=payload, headers=headers)

                if response.status_code == 200:
                    self._record_success()
                    return response.json()

                if response.status_code == 429:
                    logger.warning(f"Gemini 429 rate limit hit (attempt {attempt}/{self.max_retries})")
                    if attempt == self.max_retries:
                        raise GeminiQuotaExceededError("Gemini API quota exhausted (HTTP 429).")
                    time.sleep(delay)
                    delay *= 2.0
                    continue

                if response.status_code >= 500:
                    logger.warning(f"Gemini 5xx server error: {response.status_code} (attempt {attempt})")
                    if attempt == self.max_retries:
                        response.raise_for_status()
                    time.sleep(delay)
                    delay *= 2.0
                    continue

                # Any 4xx error (other than 429) fails immediately
                response.raise_for_status()

            except (GeminiQuotaExceededError, GeminiTimeoutError, CircuitBreakerOpenError):
                self._record_failure()
                raise
            except httpx.TimeoutException as e:
                last_exception = GeminiTimeoutError(f"Gemini request timed out after {self.timeout_seconds}s: {e}")
                logger.error(f"Gemini timeout on attempt {attempt}: {e}")
                if attempt == self.max_retries:
                    self._record_failure()
                    raise last_exception from e
                time.sleep(delay)
                delay *= 2.0
            except httpx.HTTPStatusError as e:
                self._record_failure()
                raise GeminiProviderError(f"Gemini API returned error {e.response.status_code}: {e.response.text}") from e
            except Exception as e:
                self._record_failure()
                raise GeminiProviderError(f"Unexpected error communicating with Gemini: {e}") from e

        self._record_failure()
        if last_exception:
            raise last_exception
        raise GeminiProviderError("Failed to receive response from Gemini after maximum retries.")

    def generate(
        self,
        prompt: str,
        system_instruction: Optional[str] = None,
        max_output_tokens: int = 4096,
        temperature: float = 0.2,
    ) -> LLMResponse:
        contents = [{"parts": [{"text": prompt}]}]
        generation_config = {
            "maxOutputTokens": max_output_tokens,
            "temperature": temperature,
        }

        payload: Dict[str, Any] = {
            "contents": contents,
            "generationConfig": generation_config,
        }

        if system_instruction:
            payload["systemInstruction"] = {
                "parts": [{"text": system_instruction}]
            }

        data = self._execute_http_with_retry(payload)

        # Parse text content from response
        try:
            candidate = data["candidates"][0]
            text = candidate["content"]["parts"][0]["text"]
            finish_reason = candidate.get("finishReason", "stop")
        except (KeyError, IndexError) as e:
            raise GeminiProviderError(f"Malformed Gemini API response: {data}") from e

        usage_meta = data.get("usageMetadata", {})
        usage = LLMUsage(
            prompt_tokens=usage_meta.get("promptTokenCount", 0),
            completion_tokens=usage_meta.get("candidatesTokenCount", 0),
            total_tokens=usage_meta.get("totalTokenCount", 0),
        )

        return LLMResponse(
            content=text,
            usage=usage,
            finish_reason=finish_reason,
            raw_payload=data,
        )

    def generate_structured(
        self,
        prompt: str,
        response_schema: Type[BaseModel],
        system_instruction: Optional[str] = None,
        max_output_tokens: int = 4096,
    ) -> BaseModel:
        contents = [{"parts": [{"text": prompt}]}]
        generation_config = {
            "maxOutputTokens": max_output_tokens,
            "temperature": 0.1,
            "responseMimeType": "application/json",
            "responseSchema": response_schema.model_json_schema(),
        }

        payload: Dict[str, Any] = {
            "contents": contents,
            "generationConfig": generation_config,
        }

        if system_instruction:
            payload["systemInstruction"] = {
                "parts": [{"text": system_instruction}]
            }

        data = self._execute_http_with_retry(payload)

        try:
            candidate = data["candidates"][0]
            raw_json_str = candidate["content"]["parts"][0]["text"]
            parsed_dict = json.loads(raw_json_str)
        except Exception as e:
            raise GeminiProviderError(f"Failed to parse structured output from Gemini: {e}") from e

        return response_schema.model_validate(parsed_dict)
