"""
Mock LLM Provider for unit testing and deterministic graph simulation.
"""

from typing import Any, Dict, Optional, Type
from pydantic import BaseModel

from sidecar.providers.base import BaseLLMProvider, LLMResponse, LLMUsage


class MockLLMProvider(BaseLLMProvider):
    """Deterministic mock provider returning configured responses or schemas."""

    def __init__(
        self,
        default_text: str = "Mock reasoning analysis complete.",
        default_structured_payload: Optional[Dict[str, Any]] = None,
        simulated_tokens: int = 150,
    ):
        self.default_text = default_text
        self.default_structured_payload = default_structured_payload or {}
        self.simulated_tokens = simulated_tokens
        self.invocation_count = 0
        self.last_prompt: Optional[str] = None

    def generate(
        self,
        prompt: str,
        system_instruction: Optional[str] = None,
        max_output_tokens: int = 4096,
        temperature: float = 0.2,
    ) -> LLMResponse:
        self.invocation_count += 1
        self.last_prompt = prompt
        return LLMResponse(
            content=self.default_text,
            usage=LLMUsage(
                prompt_tokens=self.simulated_tokens // 2,
                completion_tokens=self.simulated_tokens // 2,
                total_tokens=self.simulated_tokens,
            ),
            finish_reason="stop",
        )

    def generate_structured(
        self,
        prompt: str,
        response_schema: Type[BaseModel],
        system_instruction: Optional[str] = None,
        max_output_tokens: int = 4096,
    ) -> BaseModel:
        self.invocation_count += 1
        self.last_prompt = prompt

        payload = self.default_structured_payload or {}
        # If payload doesn't fit schema, instantiate default instance
        try:
            return response_schema.model_validate(payload)
        except Exception:
            # Fallback to empty initialization if permitted
            return response_schema.model_construct(**payload)
