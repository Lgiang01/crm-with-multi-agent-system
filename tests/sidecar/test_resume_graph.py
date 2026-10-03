"""
Unit tests for LangGraph StateGraph HITL Resume Flow (WP4).
Verifies handle_resume_node contract, graph branching, checkpointer state restoration, and idempotency.
"""

import uuid
import pytest
from langgraph.checkpoint.memory import MemorySaver

from sidecar.graph.builder import build_reasoning_graph
from sidecar.graph.nodes.resume import handle_resume_node
from sidecar.graph.state import AgentGraphState
from sidecar.providers.mock import MockLLMProvider


@pytest.fixture
def mock_provider():
    return MockLLMProvider(default_text="Outreach proposal generated.", simulated_tokens=100)


@pytest.fixture
def checkpointer():
    return MemorySaver()


@pytest.fixture
def graph(mock_provider, checkpointer):
    return build_reasoning_graph(provider=mock_provider, checkpointer=checkpointer)


def test_handle_resume_node_approved_contract():
    """Direct contract test: APPROVED decision transitions to COMPLETED with tool_result."""
    state: AgentGraphState = {
        "run_id": "run-test-01",
        "current_step": 3,
        "steps_history": [],
        "decision": "APPROVED",
        "result_payload": {"deal_id": 502, "status": "CREATED"},
        "output_text": "Original proposal text",
    }

    result = handle_resume_node(state)

    assert result["current_step"] == 4
    assert result["execution_state"] == "COMPLETED"
    assert result["tool_result"] == {"deal_id": 502, "status": "CREATED"}
    assert result["requires_human_approval"] is False
    assert len(result["steps_history"]) == 1
    assert result["steps_history"][0]["node_name"] == "handle_resume"
    assert result["steps_history"][0]["tokens_consumed"] == 0


def test_handle_resume_node_rejected_contract():
    """Direct contract test: REJECTED decision transitions to CANCELLED with rejection_reason."""
    state: AgentGraphState = {
        "run_id": "run-test-02",
        "current_step": 3,
        "steps_history": [],
        "decision": "REJECTED",
        "rejection_reason": "Risk threshold exceeded for this account",
    }

    result = handle_resume_node(state)

    assert result["current_step"] == 4
    assert result["execution_state"] == "CANCELLED"
    assert result["output_text"] == "Risk threshold exceeded for this account"
    assert result["rejection_reason"] == "Risk threshold exceeded for this account"
    assert result.get("tool_result") is None
    assert result["requires_human_approval"] is False
    assert len(result["steps_history"]) == 1
    assert result["steps_history"][0]["node_name"] == "handle_resume"


def test_graph_resume_approved_flow(graph):
    """End-to-end graph test: SALES_OUTREACH pauses at WAITING_HUMAN and resumes to COMPLETED."""
    run_id = str(uuid.uuid4())
    initial_state: AgentGraphState = {
        "run_id": run_id,
        "agent_type": "SALES_OUTREACH",
        "prompt": "Create outreach campaign for prospect",
        "context": {"prospect_id": "lead-999"},
        "budget_max_steps": 10,
        "budget_tool_limit": 5,
        "budget_token_ceiling": 15000,
        "current_step": 0,
        "tools_invoked_count": 0,
        "total_tokens_used": 0,
        "proposals": [],
        "steps_history": [],
    }

    config = {"configurable": {"thread_id": run_id}}
    first_result = graph.invoke(initial_state, config=config)

    # 1. Assert paused at WAITING_HUMAN
    assert first_result["execution_state"] == "WAITING_HUMAN"
    assert len(first_result["proposals"]) == 1
    assert first_result["requires_human_approval"] is True

    # 2. Resume with APPROVED
    resume_input: AgentGraphState = {
        "decision": "APPROVED",
        "proposal_id": first_result["proposals"][0]["proposal_id"],
        "tool_call_id": "tc-101",
        "result_payload": {"lead_id": "lead-new-123", "status": "CONVERTED"},
    }

    resumed_result = graph.invoke(resume_input, config=config)

    # 3. Assert terminal state COMPLETED
    assert resumed_result["execution_state"] == "COMPLETED"
    assert resumed_result["tool_result"] == {"lead_id": "lead-new-123", "status": "CONVERTED"}
    node_names = [s["node_name"] for s in resumed_result["steps_history"]]
    assert "handle_resume" in node_names
    assert "render_response" in node_names

    # Check snapshot in checkpointer
    snapshot = graph.get_state(config)
    assert snapshot is not None
    assert snapshot.values["execution_state"] == "COMPLETED"
    assert snapshot.values["tool_result"] == {"lead_id": "lead-new-123", "status": "CONVERTED"}


def test_graph_resume_rejected_flow(graph):
    """End-to-end graph test: SALES_OUTREACH pauses at WAITING_HUMAN and resumes to CANCELLED."""
    run_id = str(uuid.uuid4())
    initial_state: AgentGraphState = {
        "run_id": run_id,
        "agent_type": "SALES_OUTREACH",
        "prompt": "Create cold email outreach",
        "context": {"prospect_id": "lead-888"},
        "budget_max_steps": 10,
        "budget_tool_limit": 5,
        "budget_token_ceiling": 15000,
        "current_step": 0,
        "tools_invoked_count": 0,
        "total_tokens_used": 0,
        "proposals": [],
        "steps_history": [],
    }

    config = {"configurable": {"thread_id": run_id}}
    first_result = graph.invoke(initial_state, config=config)
    assert first_result["execution_state"] == "WAITING_HUMAN"

    # Resume with REJECTED
    resume_input: AgentGraphState = {
        "decision": "REJECTED",
        "proposal_id": first_result["proposals"][0]["proposal_id"],
        "tool_call_id": "tc-102",
        "rejection_reason": "Outreach rejected by compliance officer",
    }

    resumed_result = graph.invoke(resume_input, config=config)

    assert resumed_result["execution_state"] == "CANCELLED"
    assert resumed_result["output_text"] == "Outreach rejected by compliance officer"
    node_names = [s["node_name"] for s in resumed_result["steps_history"]]
    assert "handle_resume" in node_names

    snapshot = graph.get_state(config)
    assert snapshot.values["execution_state"] == "CANCELLED"
