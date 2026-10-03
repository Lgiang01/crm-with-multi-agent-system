"""
Response DTO schemas for Sidecar API.
INVAR-P04-03: Fail-closed on unknown fields via extra='forbid', frozen=True.
"""

from typing import Any, Dict, List, Optional
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field

from sidecar.schemas.enums import ExecutionState


class ActionProposalDTO(BaseModel):
    """Proposal emitted by reasoning graph requiring policy verification."""
    model_config = ConfigDict(extra="forbid", frozen=True)

    proposal_id: UUID = Field(description="Unique proposal identifier")
    action_key: str = Field(description="Action registry key, e.g. tasks.create_task")
    sanitized_payload: Dict[str, Any] = Field(description="Structured action arguments")
    evidence_ids: List[str] = Field(default_factory=list, description="Citations supporting action")
    estimated_risk: str = Field(default="LOW", description="Sidecar estimated risk tier")


class StepExecutionDTO(BaseModel):
    """Telemetry record for a single graph node transition."""
    model_config = ConfigDict(extra="forbid", frozen=True)

    step_index: int = Field(ge=0, description="0-indexed step sequence")
    node_name: str = Field(description="StateGraph node executed")
    tokens_consumed: int = Field(ge=0, description="Tokens used in this step")
    duration_ms: float = Field(ge=0.0, description="Wall clock duration in milliseconds")


class AgentRunResponseDTO(BaseModel):
    """Complete synchronous response returned to Django Control Plane."""
    model_config = ConfigDict(extra="forbid", frozen=True)

    run_id: UUID = Field(description="Referenced AgentRun ID")
    execution_state: ExecutionState = Field(description="Terminal state of reasoning run")
    output_text: str = Field(description="Final agent natural language response or explanation")
    proposals: List[ActionProposalDTO] = Field(default_factory=list, description="Generated proposals")
    steps: List[StepExecutionDTO] = Field(default_factory=list, description="Execution step trace")
    total_tokens_used: int = Field(ge=0, description="Total tokens consumed across all steps")
    error_message: Optional[str] = Field(default=None, description="Error detail if execution failed")
