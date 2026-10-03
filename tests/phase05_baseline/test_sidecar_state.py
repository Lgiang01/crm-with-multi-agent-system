"""
Phase 05 Baseline Snapshot: AI Reasoning Sidecar StateGraph, Nodes, and Checkpointer.
Captures verbatim Phase 04 Sidecar contracts before Phase 05 Human-in-the-Loop (HITL) extensions.

Every test captures:
1. INPUT (AgentGraphState, execution bounds, agent types, config)
2. OUTPUT (Execution state, generated proposals, steps history, error messages)
3. DB / RUNTIME STATE (MemorySaver checkpoint snapshots, node call traces, token metrics)
"""

import uuid
from langgraph.checkpoint.memory import MemorySaver

from sidecar.graph.builder import build_reasoning_graph
from sidecar.graph.nodes import check_budget_guards, wait_human_node
from sidecar.graph.state import AgentGraphState
from sidecar.providers.mock import MockLLMProvider


class TestPhase04SidecarBaseline:
    """
    Baseline snapshot of Phase 04 LangGraph StateGraph execution, topology, and budget guards.
    """

    def test_stategraph_compile_and_node_topology(self):
        """
        Verify that StateGraph compiles deterministically with all Phase 04 nodes.
        INPUT: provider, checkpointer
        OUTPUT: compiled Runnable graph
        RUNTIME STATE: graph nodes include route, agents, submit_proposal, wait_human, render_response.
        """
        provider = MockLLMProvider(default_text="Baseline reasoning.", simulated_tokens=50)
        checkpointer = MemorySaver()

        # 1. INPUT -> 2. OUTPUT
        graph = build_reasoning_graph(provider=provider, checkpointer=checkpointer)
        assert graph is not None

        # 3. RUNTIME STATE
        # In LangGraph, nodes can be inspected from the underlying graph or state definition
        node_keys = graph.nodes.keys()
        expected_nodes = {
            "route",
            "knowledge_agent",
            "operations_agent",
            "sales_agent",
            "submit_proposal",
            "wait_human",
            "render_response",
        }
        for expected in expected_nodes:
            assert expected in node_keys, f"Node '{expected}' must be present in compiled StateGraph."

    def test_budget_guard_max_steps_exceeded(self):
        """
        Verify budget guard breaches fail-closed when current_step >= budget_max_steps.
        INPUT: AgentGraphState with current_step=10, budget_max_steps=10
        OUTPUT: execution_state="FAILED", error_message contains 'recursion limit'
        RUNTIME STATE: Graph halts without calling LLM or domain agents.
        """
        provider = MockLLMProvider()
        checkpointer = MemorySaver()
        graph = build_reasoning_graph(provider=provider, checkpointer=checkpointer)

        run_id = str(uuid.uuid4())
        # 1. INPUT
        state: AgentGraphState = {
            "run_id": run_id,
            "agent_type": "KNOWLEDGE_RETRIEVAL",
            "prompt": "Evaluate budget enforcement",
            "context": {},
            "budget_max_steps": 5,
            "budget_tool_limit": 5,
            "budget_token_ceiling": 15000,
            "current_step": 5,  # Exceeded
            "tools_invoked_count": 0,
            "total_tokens_used": 0,
            "proposals": [],
            "steps_history": [],
        }

        # 2. OUTPUT
        config = {"configurable": {"thread_id": run_id}}
        result = graph.invoke(state, config=config)

        assert result["execution_state"] == "FAILED"
        assert "Exceeded maximum recursion limit of 5 steps." in result["error_message"]

        # 3. RUNTIME STATE: Only route was called, no proposals
        assert len(result["proposals"]) == 0

    def test_budget_guard_token_ceiling_exceeded(self):
        """
        Verify budget guard breaches fail-closed when total_tokens_used > budget_token_ceiling.
        INPUT: AgentGraphState with total_tokens_used=16000, budget_token_ceiling=15000
        OUTPUT: execution_state="FAILED", error_message contains 'token ceiling'
        """
        provider = MockLLMProvider()
        checkpointer = MemorySaver()
        graph = build_reasoning_graph(provider=provider, checkpointer=checkpointer)

        run_id = str(uuid.uuid4())
        # 1. INPUT
        state: AgentGraphState = {
            "run_id": run_id,
            "agent_type": "OPERATIONS",
            "prompt": "Check token budget enforcement",
            "context": {},
            "budget_max_steps": 10,
            "budget_tool_limit": 5,
            "budget_token_ceiling": 1000,
            "current_step": 0,
            "tools_invoked_count": 0,
            "total_tokens_used": 1200,  # Pre-breached
            "proposals": [],
            "steps_history": [],
        }

        # 2. OUTPUT
        config = {"configurable": {"thread_id": run_id}}
        result = graph.invoke(state, config=config)

        assert result["execution_state"] == "FAILED"
        assert "Exceeded maximum token ceiling of 1000 tokens." in result["error_message"]

    def test_budget_guard_tool_limit_exceeded(self):
        """
        Verify budget guard breaches fail-closed when tools_invoked_count > budget_tool_limit.
        INPUT: AgentGraphState with tools_invoked_count=6, budget_tool_limit=5
        OUTPUT: execution_state="FAILED", error_message contains 'tool execution budget'
        """
        provider = MockLLMProvider()
        checkpointer = MemorySaver()
        graph = build_reasoning_graph(provider=provider, checkpointer=checkpointer)

        run_id = str(uuid.uuid4())
        # 1. INPUT
        state: AgentGraphState = {
            "run_id": run_id,
            "agent_type": "SALES_OUTREACH",
            "prompt": "Check tool limit enforcement",
            "context": {},
            "budget_max_steps": 10,
            "budget_tool_limit": 2,
            "budget_token_ceiling": 15000,
            "current_step": 0,
            "tools_invoked_count": 3,  # Pre-breached
            "total_tokens_used": 0,
            "proposals": [],
            "steps_history": [],
        }

        # 2. OUTPUT
        config = {"configurable": {"thread_id": run_id}}
        result = graph.invoke(state, config=config)

        assert result["execution_state"] == "FAILED"
        assert "Exceeded maximum tool execution budget of 2 tools." in result["error_message"]

    def test_sales_outreach_transitions_to_waiting_human(self):
        """
        Verify Phase 04 sales outreach flow proposes high-risk action and enters WAITING_HUMAN.
        INPUT: agent_type="SALES_OUTREACH", high-risk lead generation
        OUTPUT: execution_state="WAITING_HUMAN", requires_human_approval=True
        RUNTIME STATE: steps_history records 'wait_human' node execution.
        """
        provider = MockLLMProvider(default_text="Drafted VIP outreach message.", simulated_tokens=150)
        checkpointer = MemorySaver()
        graph = build_reasoning_graph(provider=provider, checkpointer=checkpointer)

        run_id = str(uuid.uuid4())
        # 1. INPUT
        state: AgentGraphState = {
            "run_id": run_id,
            "agent_type": "SALES_OUTREACH",
            "prompt": "Create outreach lead for prospect Acme Corp",
            "context": {"prospect": "Acme Corp"},
            "budget_max_steps": 10,
            "budget_tool_limit": 5,
            "budget_token_ceiling": 15000,
            "current_step": 0,
            "tools_invoked_count": 0,
            "total_tokens_used": 0,
            "proposals": [],
            "steps_history": [],
        }

        # 2. OUTPUT
        config = {"configurable": {"thread_id": run_id}}
        result = graph.invoke(state, config=config)

        assert result["execution_state"] == "WAITING_HUMAN"
        assert result["requires_human_approval"] is True
        assert len(result["proposals"]) == 1

        proposal = result["proposals"][0]
        assert proposal["action_key"] == "crm.create_lead"
        assert proposal["estimated_risk"] == "HIGH"
        assert proposal["sanitized_payload"]["source"] == "AGENT_OUTREACH"

        # 3. RUNTIME STATE: wait_human node trace present
        node_names = [s["node_name"] for s in result["steps_history"]]
        assert "route" in node_names
        assert "sales_outreach_agent" in node_names
        assert "submit_proposal" in node_names
        assert "wait_human" in node_names
        assert "render_response" in node_names

    def test_operations_agent_transitions_to_completed(self):
        """
        Verify Phase 04 operations agent proposes low-risk action and completes without human block.
        INPUT: agent_type="OPERATIONS"
        OUTPUT: execution_state="COMPLETED", requires_human_approval=False
        RUNTIME STATE: proposal action_key="tasks.create_task", risk="LOW"
        """
        provider = MockLLMProvider(default_text="Scheduled maintenance task.", simulated_tokens=70)
        checkpointer = MemorySaver()
        graph = build_reasoning_graph(provider=provider, checkpointer=checkpointer)

        run_id = str(uuid.uuid4())
        # 1. INPUT
        state: AgentGraphState = {
            "run_id": run_id,
            "agent_type": "OPERATIONS",
            "prompt": "Follow up payment reconciliation",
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

        # 2. OUTPUT
        config = {"configurable": {"thread_id": run_id}}
        result = graph.invoke(state, config=config)

        assert result["execution_state"] == "COMPLETED"
        assert result["requires_human_approval"] is False
        assert len(result["proposals"]) == 1

        proposal = result["proposals"][0]
        assert proposal["action_key"] == "tasks.create_task"
        assert proposal["estimated_risk"] == "LOW"


class TestPhase04WaitHumanBaseline:
    """
    Baseline snapshot specifically isolating wait_human_node behavior and checkpointer snapshots.
    """

    def test_wait_human_node_direct_contract(self):
        """
        Direct contract test of wait_human_node:
        INPUT: AgentGraphState at current_step=3
        OUTPUT: dict with execution_state='WAITING_HUMAN', current_step=4, steps_history trace appended
        """
        # 1. INPUT
        state: AgentGraphState = {
            "run_id": "test-run-wait-01",
            "agent_type": "SALES_OUTREACH",
            "current_step": 3,
            "steps_history": [
                {"step_index": 0, "node_name": "route", "tokens_consumed": 0, "duration_ms": 1.0},
                {"step_index": 1, "node_name": "sales_agent", "tokens_consumed": 50, "duration_ms": 10.0},
                {"step_index": 2, "node_name": "submit_proposal", "tokens_consumed": 0, "duration_ms": 1.0},
            ],
            "proposals": [{"action_key": "crm.create_lead", "estimated_risk": "HIGH"}],
            "requires_human_approval": True,
        }

        # 2. OUTPUT
        result = wait_human_node(state)

        assert result["current_step"] == 4
        assert result["execution_state"] == "WAITING_HUMAN"
        assert len(result["steps_history"]) == 4

        last_step = result["steps_history"][-1]
        assert last_step["step_index"] == 3
        assert last_step["node_name"] == "wait_human"
        assert last_step["tokens_consumed"] == 0
        assert last_step["duration_ms"] >= 0.0

    def test_wait_human_checkpointer_snapshot_persistence(self):
        """
        Verify MemorySaver checkpointer captures durable state when graph pauses at WAITING_HUMAN.
        INPUT: SALES_OUTREACH invocation with checkpointer thread_id=run_id
        OUTPUT: snapshot retrieved via graph.get_state(config)
        RUNTIME STATE: snapshot.values contains execution_state='WAITING_HUMAN' and proposals list.
        """
        saver = MemorySaver()
        provider = MockLLMProvider(default_text="Outreach proposal ready.", simulated_tokens=90)
        graph = build_reasoning_graph(provider=provider, checkpointer=saver)

        run_id = str(uuid.uuid4())
        # 1. INPUT
        state: AgentGraphState = {
            "run_id": run_id,
            "agent_type": "SALES_OUTREACH",
            "prompt": "Outreach to executive lead",
            "context": {"lead_source": "Conference"},
            "budget_max_steps": 10,
            "budget_tool_limit": 5,
            "budget_token_ceiling": 15000,
            "current_step": 0,
            "tools_invoked_count": 0,
            "total_tokens_used": 0,
            "proposals": [],
            "steps_history": [],
        }

        # 2. OUTPUT
        config = {"configurable": {"thread_id": run_id}}
        graph.invoke(state, config=config)

        # 3. RUNTIME STATE (Checkpointer snapshot verification)
        snapshot = graph.get_state(config)
        assert snapshot is not None
        assert snapshot.values["run_id"] == run_id
        assert snapshot.values["execution_state"] == "WAITING_HUMAN"
        assert snapshot.values["requires_human_approval"] is True
        assert len(snapshot.values["proposals"]) == 1
        assert snapshot.values["proposals"][0]["action_key"] == "crm.create_lead"
