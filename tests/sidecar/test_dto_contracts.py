"""
Unit tests for Sidecar DTO contracts and Fail-Closed Schema Validation.
INVAR-P04-03: Pydantic v2 with extra='forbid' and frozen=True.
"""

import uuid
import pytest
from pydantic import ValidationError

from sidecar.schemas import (
    ActionProposalDTO,
    AgentRunRequestDTO,
    AgentRunResponseDTO,
    ContextBudgetDTO,
    ExecutionState,
    SanitizedContextDTO,
    SidecarAgentType,
    StepExecutionDTO,
)


def test_valid_request_dto_success():
    run_id = uuid.uuid4()
    req = AgentRunRequestDTO(
        run_id=run_id,
        agent_type=SidecarAgentType.KNOWLEDGE_RETRIEVAL,
        prompt="Find relevant policy for refunds",
        context=SanitizedContextDTO(
            target_id="req-123",
            target_revision="rev-abc",
            actor_role="manager",
            sanitized_attributes={"query": "refund policy"},
        ),
        budget=ContextBudgetDTO(max_steps=8, tool_budget=4, token_ceiling=10000),
    )
    assert req.run_id == run_id
    assert req.agent_type == SidecarAgentType.KNOWLEDGE_RETRIEVAL
    assert req.budget.max_steps == 8

    # Roundtrip JSON test
    json_data = req.model_dump_json()
    reloaded = AgentRunRequestDTO.model_validate_json(json_data)
    assert reloaded == req


def test_request_dto_unknown_field_rejected():
    """INVAR-P04-03: Extra fields must cause immediate ValidationError."""
    with pytest.raises(ValidationError, match="extra_forbidden"):
        AgentRunRequestDTO(
            run_id=uuid.uuid4(),
            agent_type=SidecarAgentType.OPERATIONS,
            prompt="Process operations",
            context=SanitizedContextDTO(),
            budget=ContextBudgetDTO(),
            unauthorized_injection="malicious_payload",  # Extra field
        )


def test_context_budget_unknown_field_rejected():
    with pytest.raises(ValidationError, match="extra_forbidden"):
        ContextBudgetDTO(max_steps=5, unknown_limit=999)


def test_sanitized_context_unknown_field_rejected():
    with pytest.raises(ValidationError, match="extra_forbidden"):
        SanitizedContextDTO(actor_role="operator", raw_database_url="postgres://...")


def test_budget_bounds_enforced():
    with pytest.raises(ValidationError):
        ContextBudgetDTO(max_steps=100)  # ge=1, le=25

    with pytest.raises(ValidationError):
        ContextBudgetDTO(tool_budget=-1)  # ge=0

    with pytest.raises(ValidationError):
        ContextBudgetDTO(token_ceiling=100)  # ge=500


def test_valid_response_dto_success():
    run_id = uuid.uuid4()
    prop_id = uuid.uuid4()
    resp = AgentRunResponseDTO(
        run_id=run_id,
        execution_state=ExecutionState.COMPLETED,
        output_text="Task has been planned successfully.",
        proposals=[
            ActionProposalDTO(
                proposal_id=prop_id,
                action_key="tasks.create_task",
                sanitized_payload={"title": "Follow up"},
                evidence_ids=["doc-1"],
                estimated_risk="LOW",
            )
        ],
        steps=[
            StepExecutionDTO(
                step_index=0,
                node_name="route",
                tokens_consumed=150,
                duration_ms=45.2,
            )
        ],
        total_tokens_used=150,
    )
    assert resp.execution_state == ExecutionState.COMPLETED
    assert len(resp.proposals) == 1
    assert resp.proposals[0].proposal_id == prop_id

    # Roundtrip JSON test
    json_data = resp.model_dump_json()
    reloaded = AgentRunResponseDTO.model_validate_json(json_data)
    assert reloaded == resp


def test_response_dto_unknown_field_rejected():
    """INVAR-P04-03: Extra field on response must fail closed."""
    with pytest.raises(ValidationError, match="extra_forbidden"):
        AgentRunResponseDTO(
            run_id=uuid.uuid4(),
            execution_state=ExecutionState.COMPLETED,
            output_text="Done",
            total_tokens_used=100,
            sneaky_extra="not_in_contract",
        )


def test_action_proposal_unknown_field_rejected():
    with pytest.raises(ValidationError, match="extra_forbidden"):
        ActionProposalDTO(
            proposal_id=uuid.uuid4(),
            action_key="tasks.create_task",
            sanitized_payload={},
            injected_admin_override=True,
        )


def test_dto_immutability_frozen():
    """Verify frozen=True prevents mutation after initialization."""
    budget = ContextBudgetDTO(max_steps=5)
    with pytest.raises(ValidationError, match="frozen_instance"):
        budget.max_steps = 10
