"""
Unit tests for LangGraph StateGraph execution, branching, and budget guards (WP5).
"""

import uuid
import pytest
from langgraph.checkpoint.memory import MemorySaver

from sidecar.graph.builder import build_reasoning_graph
from sidecar.graph.state import AgentGraphState
from sidecar.providers.mock import MockLLMProvider


@pytest.fixture
def mock_provider():
    return MockLLMProvider(default_text="Mock reasoning completed.", simulated_tokens=100)


@pytest.fixture
def checkpointer():
    return MemorySaver()


@pytest.fixture
def graph(mock_provider, checkpointer):
    return build_reasoning_graph(provider=mock_provider, checkpointer=checkpointer)


def test_knowledge_retrieval_agent_execution(graph):
    run_id = str(uuid.uuid4())
    state: AgentGraphState = {
        "run_id": run_id,
        "agent_type": "KNOWLEDGE_RETRIEVAL",
        "prompt": "Find knowledge about product A",
        "context": {
            "category": "hardware",
            "citations": [
                {
                    "citation_id": "cite_prod_a",
                    "source_model": "crm.product",
                    "source_id": "1",
                    "source_revision": "0" * 64,
                    "safe_snippet": "Product A is hardware category",
                    "verified_at": "2026-10-06T00:00:00Z",
                }
            ],
        },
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
    result = graph.invoke(state, config=config)

    assert result["execution_state"] == "COMPLETED"
    assert result["output_text"] == "Mock reasoning completed."
    assert result["total_tokens_used"] == 100
    assert len(result["steps_history"]) >= 3
    node_names = [s["node_name"] for s in result["steps_history"]]
    assert "route" in node_names
    assert "knowledge_retrieval_agent" in node_names
    assert "submit_proposal" in node_names
    assert "render_response" in node_names


def test_operations_agent_execution_creates_task_proposal(graph):
    run_id = str(uuid.uuid4())
    state: AgentGraphState = {
        "run_id": run_id,
        "agent_type": "OPERATIONS",
        "prompt": "Reconcile daily payments",
        "context": {},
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
    result = graph.invoke(state, config=config)

    assert result["execution_state"] == "COMPLETED"
    assert len(result["proposals"]) == 1
    assert result["proposals"][0]["action_key"] == "tasks.create_task"
    assert result["proposals"][0]["estimated_risk"] == "LOW"


def test_sales_outreach_execution_enters_waiting_human(graph):
    run_id = str(uuid.uuid4())
    state: AgentGraphState = {
        "run_id": run_id,
        "agent_type": "SALES_OUTREACH",
        "prompt": "Send introduction email to prospect",
        "context": {"prospect_id": "99"},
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
    result = graph.invoke(state, config=config)

    assert result["execution_state"] == "WAITING_HUMAN"
    assert len(result["proposals"]) == 1
    assert result["proposals"][0]["action_key"] == "crm.create_lead"
    assert result["proposals"][0]["estimated_risk"] == "HIGH"
    node_names = [s["node_name"] for s in result["steps_history"]]
    assert "wait_human" in node_names


def test_budget_guard_max_steps_exceeded(graph):
    run_id = str(uuid.uuid4())
    # Set max_steps to 0 so it immediately breaches budget
    state: AgentGraphState = {
        "run_id": run_id,
        "agent_type": "KNOWLEDGE_RETRIEVAL",
        "prompt": "Test budget",
        "context": {},
        "budget_max_steps": 1,
        "budget_tool_limit": 5,
        "budget_token_ceiling": 15000,
        "current_step": 1,
        "tools_invoked_count": 0,
        "total_tokens_used": 0,
        "proposals": [],
        "steps_history": [],
    }

    config = {"configurable": {"thread_id": run_id}}
    result = graph.invoke(state, config=config)

    assert result["execution_state"] == "FAILED"
    assert "Exceeded maximum recursion limit" in result["error_message"]


def test_budget_guard_token_ceiling_exceeded(graph):
    run_id = str(uuid.uuid4())
    state: AgentGraphState = {
        "run_id": run_id,
        "agent_type": "KNOWLEDGE_RETRIEVAL",
        "prompt": "Test tokens",
        "context": {},
        "budget_max_steps": 10,
        "budget_tool_limit": 5,
        "budget_token_ceiling": 50,  # Below mock provider's 100 tokens
        "current_step": 0,
        "tools_invoked_count": 0,
        "total_tokens_used": 60,  # Already exceeded
        "proposals": [],
        "steps_history": [],
    }

    config = {"configurable": {"thread_id": run_id}}
    result = graph.invoke(state, config=config)

    assert result["execution_state"] == "FAILED"
    assert "Exceeded maximum token ceiling" in result["error_message"]
