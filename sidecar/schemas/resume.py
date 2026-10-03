"""
Resume request DTO schemas for Sidecar API.
INVAR-P04-03: Fail-closed on unknown fields via extra='forbid', frozen=True.
"""

from typing import Any, Dict, Literal, Optional
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field


class AgentRunResumeRequestDTO(BaseModel):
    """
    Request DTO for resuming an interrupted AgentRun (Human-in-the-Loop decision).
    """
    model_config = ConfigDict(extra="forbid", frozen=True)

    run_id: UUID = Field(description="Unique UUID of the AgentRun, must match URL param")
    proposal_id: UUID = Field(description="UUID of the proposal being approved or rejected")
    tool_call_id: str = Field(description="ID of the tool call associated with this proposal")
    decision: Literal["APPROVED", "REJECTED"] = Field(description="HITL decision: APPROVED or REJECTED")
    ledger_status: Optional[str] = Field(default=None, description="Execution ledger claim status from control plane")
    result_payload: Optional[Dict[str, Any]] = Field(default=None, description="Tool execution result payload if approved")
    rejection_reason: Optional[str] = Field(default=None, description="Reason for rejection if rejected")
