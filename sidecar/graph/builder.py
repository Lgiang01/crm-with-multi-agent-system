"""
LangGraph StateGraph builder for AI Reasoning Sidecar.
Constructs flat StateGraph with deterministic branching, budget guards, and checkpointer.
"""

from typing import Any, Dict, Optional
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph

from sidecar.graph.nodes import (
    handle_resume_node,
    make_agent_node,
    render_response_node,
    route_node,
    submit_proposal_node,
    wait_human_node,
)
from sidecar.graph.state import AgentGraphState
from sidecar.providers.base import BaseLLMProvider
from sidecar.providers.mock import MockLLMProvider


def route_decision(state: AgentGraphState) -> str:
    """Conditional routing based on agent_type, error, or resume."""
    if state.get("execution_state") == "FAILED":
        return "render_response"

    if state.get("decision") or state.get("resume_decision"):
        return "handle_resume"

    agent_type = state.get("agent_type", "KNOWLEDGE_RETRIEVAL")
    if agent_type == "OPERATIONS":
        return "operations_agent"
    elif agent_type == "SALES_DEAL_GUIDANCE":
        return "deal_guidance_agent"
    elif agent_type in ("SALES_OUTREACH", "SALES_GUIDANCE"):
        return "sales_agent"
    return "knowledge_agent"


def proposal_decision(state: AgentGraphState) -> str:
    """Conditional decision after proposal submission."""
    if state.get("execution_state") == "FAILED":
        return "render_response"

    if state.get("requires_human_approval", False):
        return "wait_human"
    return "render_response"


def build_reasoning_graph(
    provider: Optional[BaseLLMProvider] = None,
    checkpointer: Optional[Any] = None,
) -> Any:
    """
    Build and compile the LangGraph StateGraph.
    """
    llm_provider = provider or MockLLMProvider()
    saver = checkpointer or MemorySaver()

    builder = StateGraph(AgentGraphState)

    # 1. Add Nodes
    builder.add_node("route", route_node)
    builder.add_node("knowledge_agent", make_agent_node("KNOWLEDGE_RETRIEVAL", llm_provider))
    builder.add_node("operations_agent", make_agent_node("OPERATIONS", llm_provider))
    builder.add_node("sales_agent", make_agent_node("SALES_OUTREACH", llm_provider))
    builder.add_node("deal_guidance_agent", make_agent_node("SALES_DEAL_GUIDANCE", llm_provider))
    builder.add_node("submit_proposal", submit_proposal_node)
    builder.add_node("wait_human", wait_human_node)
    builder.add_node("handle_resume", handle_resume_node)
    builder.add_node("render_response", render_response_node)

    # 2. Add Edges
    builder.add_edge(START, "route")

    builder.add_conditional_edges(
        "route",
        route_decision,
        {
            "knowledge_agent": "knowledge_agent",
            "operations_agent": "operations_agent",
            "sales_agent": "sales_agent",
            "deal_guidance_agent": "deal_guidance_agent",
            "handle_resume": "handle_resume",
            "render_response": "render_response",
        },
    )

    builder.add_edge("knowledge_agent", "submit_proposal")
    builder.add_edge("operations_agent", "submit_proposal")
    builder.add_edge("sales_agent", "submit_proposal")
    builder.add_edge("deal_guidance_agent", "submit_proposal")

    builder.add_conditional_edges(
        "submit_proposal",
        proposal_decision,
        {
            "wait_human": "wait_human",
            "render_response": "render_response",
        },
    )

    builder.add_edge("wait_human", "render_response")
    builder.add_edge("handle_resume", "render_response")
    builder.add_edge("render_response", END)

    # Compile with checkpointer
    return builder.compile(checkpointer=saver)
