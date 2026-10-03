"""
Resume endpoint for AI Reasoning Sidecar (Human-in-the-Loop closure).
POST /v1/agent-runs/{run_id}/resume

INVAR-P04-01: Zero CRM DB access. No Django/ORM imports.
INVAR-P04-02: One-way synchronous transport, no callbacks.
INVAR-P04-03: Fail-closed DTOs with Pydantic v2.
"""

from typing import Any, Dict
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Path as FastApiPath, Request, status

from sidecar.auth.middleware import authenticate_agent_run
from sidecar.graph.state import AgentGraphState
from sidecar.schemas import (
    ActionProposalDTO,
    AgentRunResponseDTO,
    AgentRunResumeRequestDTO,
    ExecutionState,
    StepExecutionDTO,
)

router = APIRouter(tags=["Agent Execution"])


def format_run_response(run_id: UUID, state: Dict[str, Any]) -> AgentRunResponseDTO:
    """Format an AgentGraphState dictionary into AgentRunResponseDTO."""
    proposals_dto = [
        ActionProposalDTO(
            proposal_id=UUID(p["proposal_id"]),
            action_key=p["action_key"],
            sanitized_payload=p["sanitized_payload"],
            evidence_ids=p.get("evidence_ids", []),
            estimated_risk=p.get("estimated_risk", "LOW"),
        )
        for p in state.get("proposals", [])
    ]

    steps_dto = [
        StepExecutionDTO(
            step_index=s["step_index"],
            node_name=s["node_name"],
            tokens_consumed=s["tokens_consumed"],
            duration_ms=s["duration_ms"],
        )
        for s in state.get("steps_history", [])
    ]

    exec_state = state.get("execution_state", "COMPLETED")
    try:
        validated_state = ExecutionState(exec_state)
    except ValueError:
        validated_state = ExecutionState.FAILED

    return AgentRunResponseDTO(
        run_id=run_id,
        execution_state=validated_state,
        output_text=state.get("output_text", ""),
        proposals=proposals_dto,
        steps=steps_dto,
        total_tokens_used=state.get("total_tokens_used", 0),
        error_message=state.get("error_message"),
    )


def _get_reasoning_graph(request: Request) -> Any:
    """Retrieve reasoning_graph from app state or sidecar.main."""
    if hasattr(request.app.state, "reasoning_graph") and request.app.state.reasoning_graph is not None:
        return request.app.state.reasoning_graph
    from sidecar.main import reasoning_graph
    return reasoning_graph


@router.post(
    "/v1/agent-runs/{run_id}/resume",
    response_model=AgentRunResponseDTO,
    status_code=status.HTTP_200_OK,
)
async def resume_agent_run(
    request: Request,
    run_id: UUID = FastApiPath(..., description="Unique UUID of the AgentRun to resume"),
    request_dto: AgentRunResumeRequestDTO = ...,
    auth_claims: Dict[str, Any] = Depends(authenticate_agent_run),
) -> AgentRunResponseDTO:
    """
    Resume an interrupted AgentRun following Human-in-the-Loop decision.
    Authenticated via Ed25519 asymmetric JWT with fresh JTI.
    """
    if request_dto.run_id != run_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Path run_id '{run_id}' does not match body run_id '{request_dto.run_id}'",
        )

    graph = _get_reasoning_graph(request)
    config = {"configurable": {"thread_id": str(run_id)}}

    snapshot = graph.get_state(config)
    if not snapshot or not snapshot.values:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Agent run '{run_id}' not found in checkpointer.",
        )

    current_state = snapshot.values.get("execution_state")

    # Idempotent response if already in a terminal state
    if current_state in ("COMPLETED", "CANCELLED"):
        return format_run_response(run_id, snapshot.values)

    if current_state != "WAITING_HUMAN":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Agent run '{run_id}' cannot be resumed from state '{current_state}'.",
        )

    resume_input: AgentGraphState = {
        "decision": request_dto.decision,
        "proposal_id": str(request_dto.proposal_id),
        "tool_call_id": request_dto.tool_call_id,
        "ledger_status": request_dto.ledger_status,
        "result_payload": request_dto.result_payload,
        "rejection_reason": request_dto.rejection_reason,
    }

    final_state = graph.invoke(resume_input, config=config)
    return format_run_response(run_id, final_state)
