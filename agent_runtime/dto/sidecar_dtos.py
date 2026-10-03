"""
Mirror DTO contracts in Django Control Plane for Sidecar communication.
INVAR-P04-03: Strict validation enforcing extra='forbid' and frozen=True.
"""

from enum import Enum
from typing import Any, Dict, List, Optional
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field


class SidecarAgentType(str, Enum):
    KNOWLEDGE_RETRIEVAL = "KNOWLEDGE_RETRIEVAL"
    OPERATIONS = "OPERATIONS"
    SALES_OUTREACH = "SALES_OUTREACH"


class ExecutionState(str, Enum):
    COMPLETED = "COMPLETED"
    WAITING_HUMAN = "WAITING_HUMAN"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"


class ContextBudgetDTO(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    max_steps: int = Field(default=10, ge=1, le=25)
    tool_budget: int = Field(default=5, ge=0, le=15)
    token_ceiling: int = Field(default=15000, ge=500, le=50000)


class SanitizedContextDTO(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    target_id: Optional[str] = None
    target_revision: Optional[str] = None
    actor_role: str = "operator"
    sanitized_attributes: Dict[str, Any] = Field(default_factory=dict)


class AgentRunRequestDTO(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    run_id: UUID
    agent_type: SidecarAgentType
    prompt: str = Field(min_length=1, max_length=10000)
    context: SanitizedContextDTO
    budget: ContextBudgetDTO = Field(default_factory=ContextBudgetDTO)


class ActionProposalDTO(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    proposal_id: UUID
    action_key: str
    sanitized_payload: Dict[str, Any]
    evidence_ids: List[str] = Field(default_factory=list)
    estimated_risk: str = "LOW"


class StepExecutionDTO(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    step_index: int = Field(ge=0)
    node_name: str
    tokens_consumed: int = Field(ge=0)
    duration_ms: float = Field(ge=0.0)


class AgentRunResponseDTO(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    run_id: UUID
    execution_state: ExecutionState
    output_text: str
    proposals: List[ActionProposalDTO] = Field(default_factory=list)
    steps: List[StepExecutionDTO] = Field(default_factory=list)
    total_tokens_used: int = Field(ge=0)
    error_message: Optional[str] = None


class AgentRunResumeRequestDTO(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    run_id: UUID
    proposal_id: UUID
    tool_call_id: str
    decision: str  # APPROVED or REJECTED
    ledger_status: Optional[str] = None
    result_payload: Optional[Dict[str, Any]] = None
    rejection_reason: Optional[str] = None
