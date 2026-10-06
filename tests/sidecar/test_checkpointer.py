"""
Unit tests for Sidecar isolated checkpointer (WP6).
INVAR-P04-01: Zero CRM DB access. Memory checkpointer isolates graph state.
"""

import uuid
from langgraph.checkpoint.memory import MemorySaver

from sidecar.graph.builder import build_reasoning_graph
from sidecar.graph.state import AgentGraphState
from sidecar.providers.mock import MockLLMProvider


def test_checkpointer_saves_and_retrieves_state():
    saver = MemorySaver()
    provider = MockLLMProvider()
    graph = build_reasoning_graph(provider=provider, checkpointer=saver)

    run_id = str(uuid.uuid4())
    state: AgentGraphState = {
        "run_id": run_id,
        "agent_type": "KNOWLEDGE_RETRIEVAL",
        "prompt": "Explain policy X",
        "context": {
            "doc_id": "1",
            "citations": [
                {
                    "citation_id": "cite_policy_x",
                    "source_model": "help.paragraph",
                    "source_id": "1",
                    "source_revision": "0" * 64,
                    "safe_snippet": "Policy X details",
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
    graph.invoke(state, config=config)

    # Inspect checkpoint
    snapshot = graph.get_state(config)
    assert snapshot is not None
    assert snapshot.values["run_id"] == run_id
    assert snapshot.values["execution_state"] == "COMPLETED"
    assert snapshot.values["output_text"] == "Mock reasoning analysis complete."
