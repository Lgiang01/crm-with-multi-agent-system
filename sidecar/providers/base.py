"""
Abstract Base LLM Provider interface for AI Reasoning Sidecar.
"""

from abc import ABC, abstractmethod
from typing import Any, Dict, Optional, Type
from pydantic import BaseModel, ConfigDict, Field


class LLMUsage(BaseModel):
    """Token consumption accounting."""
    model_config = ConfigDict(extra="forbid", frozen=True)

    prompt_tokens: int = Field(default=0, ge=0)
    completion_tokens: int = Field(default=0, ge=0)
    total_tokens: int = Field(default=0, ge=0)


class LLMResponse(BaseModel):
    """Standardized response from any LLM backend."""
    model_config = ConfigDict(extra="forbid", frozen=True)

    content: str
    usage: LLMUsage
    finish_reason: str = "stop"
    raw_payload: Optional[Dict[str, Any]] = None


class BaseLLMProvider(ABC):
    """Base interface for all LLM providers (Gemini, Vertex AI, Mock)."""

    @abstractmethod
    def generate(
        self,
        prompt: str,
        system_instruction: Optional[str] = None,
        max_output_tokens: int = 4096,
        temperature: float = 0.2,
    ) -> LLMResponse:
        """Synchronously generate text response from the model."""
        pass

    @abstractmethod
    def generate_structured(
        self,
        prompt: str,
        response_schema: Type[BaseModel],
        system_instruction: Optional[str] = None,
        max_output_tokens: int = 4096,
    ) -> BaseModel:
        """Generate structured output adhering strictly to response_schema."""
        pass
