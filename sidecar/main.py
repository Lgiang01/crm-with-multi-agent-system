"""
AI Reasoning Sidecar - FastAPI Application Entrypoint.
Dedicated to sandboxed LLM reasoning (LangGraph + Gemini).
INVAR-P04-01: Zero CRM DB access. No Django/ORM imports.
INVAR-P04-02: One-way synchronous transport, no callbacks.
INVAR-P04-03: Fail-closed DTOs with Pydantic v2.
"""

from typing import Any, Dict
from uuid import UUID
from fastapi import Depends, FastAPI, HTTPException, Path as FastApiPath, status
import uvicorn

from sidecar.auth.middleware import authenticate_agent_run
from sidecar.checkpoint import get_checkpointer
from sidecar.config import settings
from sidecar.endpoints.resume import router as resume_router
from sidecar.graph.builder import build_reasoning_graph
from sidecar.graph.state import AgentGraphState
from sidecar.providers.gemini import GeminiProvider
from sidecar.providers.mock import MockLLMProvider
from sidecar.schemas import (
    ActionProposalDTO,
    AgentRunRequestDTO,
    AgentRunResponseDTO,
    ExecutionState,
    StepExecutionDTO,
)

app = FastAPI(
    title="CRM AI Reasoning Sidecar",
    description="Isolated runtime for LangGraph reasoning & Gemini structured proposals",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# Initialize Provider & Graph instance
# If GEMINI_API_KEY is mock or placeholder, use MockLLMProvider for deterministic tests
if (
    settings.GEMINI_API_KEY.startswith("mock")
    or "your_paid" in settings.GEMINI_API_KEY
    or not settings.GEMINI_API_KEY
):
    provider = MockLLMProvider(default_text="Automated reasoning analysis.")
else:
    provider = GeminiProvider(
        api_key=settings.GEMINI_API_KEY,
        model_name=settings.GEMINI_MODEL,
        timeout_seconds=settings.GEMINI_TIMEOUT_SECONDS,
        region=settings.GEMINI_REGION,
    )

reasoning_graph = build_reasoning_graph(
    provider=provider,
    checkpointer=get_checkpointer(),
)
app.state.reasoning_graph = reasoning_graph
app.include_router(resume_router)


@app.get("/healthz", tags=["Probes"])
async def health_check():
    """Liveness probe for Docker / Kubernetes / Ops monitoring."""
    return {
        "status": "healthy",
        "service": "ai-reasoning-sidecar",
        "version": "1.0.0",
    }


@app.get("/readyz", tags=["Probes"])
async def readiness_check():
    """Readiness probe verifying internal runtime readiness."""
    return {
        "status": "ready",
        "model": settings.GEMINI_MODEL,
        "region": settings.GEMINI_REGION,
    }


@app.post(
    "/v1/agent-runs/{run_id}",
    response_model=AgentRunResponseDTO,
    tags=["Agent Execution"],
    status_code=status.HTTP_200_OK,
)
async def execute_agent_run(
    run_id: UUID = FastApiPath(..., description="Unique UUID of the AgentRun"),
    request_dto: AgentRunRequestDTO = ...,
    auth_claims: Dict[str, Any] = Depends(authenticate_agent_run),
) -> AgentRunResponseDTO:
    """
    INVAR-P04-02: Synchronous execution returning complete ResponseDTO.
    Authenticated via Ed25519 asymmetric JWT. Zero callbacks to Django.
    """
    if request_dto.run_id != run_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Path run_id '{run_id}' does not match body run_id '{request_dto.run_id}'",
        )

    context_data = dict(request_dto.context.sanitized_attributes)
    if hasattr(request_dto.context, "citations") and request_dto.context.citations and "citations" not in context_data:
        context_data["citations"] = [c.model_dump() for c in request_dto.context.citations]

    initial_state: AgentGraphState = {
        "run_id": str(run_id),
        "agent_type": request_dto.agent_type.value,
        "prompt": request_dto.prompt,
        "context": context_data,
        "budget_max_steps": request_dto.budget.max_steps,
        "budget_tool_limit": request_dto.budget.tool_budget,
        "budget_token_ceiling": request_dto.budget.token_ceiling,
        "current_step": 0,
        "tools_invoked_count": 0,
        "total_tokens_used": 0,
        "proposals": [],
        "steps_history": [],
        "output_text": "",
        "execution_state": "COMPLETED",
        "error_message": None,
        "requires_human_approval": False,
    }

    config = {"configurable": {"thread_id": str(run_id)}}
    final_state = reasoning_graph.invoke(initial_state, config=config)

    proposals_dto = [
        ActionProposalDTO(
            proposal_id=UUID(p["proposal_id"]),
            action_key=p["action_key"],
            sanitized_payload=p["sanitized_payload"],
            evidence_ids=p.get("evidence_ids", []),
            estimated_risk=p.get("estimated_risk", "LOW"),
        )
        for p in final_state.get("proposals", [])
    ]

    steps_dto = [
        StepExecutionDTO(
            step_index=s["step_index"],
            node_name=s["node_name"],
            tokens_consumed=s["tokens_consumed"],
            duration_ms=s["duration_ms"],
        )
        for s in final_state.get("steps_history", [])
    ]

    exec_state = final_state.get("execution_state", "COMPLETED")
    try:
        validated_state = ExecutionState(exec_state)
    except ValueError:
        validated_state = ExecutionState.FAILED

    return AgentRunResponseDTO(
        run_id=run_id,
        execution_state=validated_state,
        output_text=final_state.get("output_text", ""),
        proposals=proposals_dto,
        steps=steps_dto,
        total_tokens_used=final_state.get("total_tokens_used", 0),
        error_message=final_state.get("error_message"),
    )


if __name__ == "__main__":
    uvicorn.run(
        "sidecar.main:app",
        host=settings.SIDECAR_HOST,
        port=settings.SIDECAR_PORT,
        log_level="info",
    )
