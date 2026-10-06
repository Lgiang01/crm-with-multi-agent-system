"""
Request DTO schemas for Sidecar API.
INVAR-P04-03: Fail-closed on unknown fields via extra='forbid', frozen=True.
"""

from typing import Any, Dict, List, Optional
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field

from sidecar.schemas.citation import CitationDTO
from sidecar.schemas.enums import SidecarAgentType


class ContextBudgetDTO(BaseModel):
    """Execution bounds passed by Django Control Plane."""
    model_config = ConfigDict(extra="forbid", frozen=True)

    max_steps: int = Field(default=10, ge=1, le=25, description="Max StateGraph steps")
    tool_budget: int = Field(default=5, ge=0, le=15, description="Max tool executions")
    token_ceiling: int = Field(default=15000, ge=500, le=50000, description="Max token limit")


class SanitizedContextDTO(BaseModel):
    """Sanitized and PII-redacted context received from Django."""
    model_config = ConfigDict(extra="forbid", frozen=True)

    target_id: Optional[str] = Field(default=None, description="Identifier of target entity")
    target_revision: Optional[str] = Field(default=None, description="Revision hash of target entity")
    actor_role: str = Field(default="operator", description="Actor permission scope role")
    sanitized_attributes: Dict[str, Any] = Field(
        default_factory=dict,
        description="Key-value pairs of pruned, sanitized attributes"
    )
    citations: List[CitationDTO] = Field(
        default_factory=list,
        description="Verified knowledge citations"
    )


class AgentRunRequestDTO(BaseModel):
    """Complete incoming execution request from Django Worker."""
    model_config = ConfigDict(extra="forbid", frozen=True)

    run_id: UUID = Field(description="Unique AgentRun ID")
    agent_type: SidecarAgentType = Field(description="Target agent personality and route")
    prompt: str = Field(min_length=1, max_length=10000, description="User instruction or event trigger")
    context: SanitizedContextDTO = Field(description="Sanitized contextual attributes")
    budget: ContextBudgetDTO = Field(default_factory=ContextBudgetDTO, description="Resource bounds")
