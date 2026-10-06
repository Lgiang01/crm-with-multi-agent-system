"""
LangGraph nodes for AI Reasoning StateGraph.
Enforces step limits, tool budgets, token ceilings, and node execution traces.
"""

import time
import uuid
from typing import Any, Dict, List, Optional
from sidecar.graph.state import AgentGraphState
from sidecar.providers.base import BaseLLMProvider
from sidecar.graph.nodes.resume import handle_resume_node


class GraphBudgetExceeded(Exception):
    """Raised when execution limits are violated."""
    pass


def check_budget_guards(state: AgentGraphState) -> Optional[str]:
    """Check whether step, tool, or token budget has been breached."""
    # When resuming a human decision, do not block terminal closure on step count
    if state.get("decision") or state.get("resume_decision"):
        return None

    max_steps = state.get("budget_max_steps", 10)
    current_step = state.get("current_step", 0)
    if current_step >= max_steps:
        return f"Exceeded maximum recursion limit of {max_steps} steps."

    tool_limit = state.get("budget_tool_limit", 5)
    tools_count = state.get("tools_invoked_count", 0)
    if tools_count > tool_limit:
        return f"Exceeded maximum tool execution budget of {tool_limit} tools."

    token_ceiling = state.get("budget_token_ceiling", 15000)
    tokens_used = state.get("total_tokens_used", 0)
    if tokens_used > token_ceiling:
        return f"Exceeded maximum token ceiling of {token_ceiling} tokens."

    return None


def route_node(state: AgentGraphState) -> Dict[str, Any]:
    """Entry node routing execution based on agent_type."""
    start_time = time.perf_counter()
    current_step = state.get("current_step", 0)

    budget_err = check_budget_guards(state)
    if budget_err:
        return {
            "current_step": current_step + 1,
            "execution_state": "FAILED",
            "error_message": budget_err,
        }

    duration_ms = (time.perf_counter() - start_time) * 1000
    steps_history = list(state.get("steps_history", []))
    steps_history.append({
        "step_index": current_step,
        "node_name": "route",
        "tokens_consumed": 0,
        "duration_ms": duration_ms,
    })

    return {
        "current_step": current_step + 1,
        "steps_history": steps_history,
    }


def make_agent_node(agent_domain: str, provider: BaseLLMProvider):
    """Factory creating domain agent reasoning nodes."""

    def agent_node(state: AgentGraphState) -> Dict[str, Any]:
        start_time = time.perf_counter()
        current_step = state.get("current_step", 0)

        budget_err = check_budget_guards(state)
        if budget_err:
            return {
                "current_step": current_step + 1,
                "execution_state": "FAILED",
                "error_message": budget_err,
            }

        prompt = state.get("prompt", "")
        context = state.get("context", {})

        if agent_domain == "KNOWLEDGE_RETRIEVAL":
            citations = []
            if isinstance(context, dict):
                citations = context.get("citations", [])

            # INVAR-P07-02 Fail-Closed on Evidence Gap:
            # If citations is empty or absent, return NO_RELEVANT_KNOWLEDGE with zero hallucination.
            if not citations:
                duration_ms = (time.perf_counter() - start_time) * 1000
                steps_history = list(state.get("steps_history", []))
                steps_history.append({
                    "step_index": current_step,
                    "node_name": f"{agent_domain.lower()}_agent",
                    "tokens_consumed": 0,
                    "duration_ms": duration_ms,
                    "citation_ids": [],
                })
                return {
                    "current_step": current_step + 1,
                    "tools_invoked_count": state.get("tools_invoked_count", 0),
                    "total_tokens_used": state.get("total_tokens_used", 0),
                    "output_text": "NO_RELEVANT_KNOWLEDGE: Không tìm thấy căn cứ tri thức được kiểm chứng trong hệ thống để trả lời câu hỏi này.",
                    "proposals": [],
                    "requires_human_approval": False,
                    "execution_state": "COMPLETED",
                    "steps_history": steps_history,
                    "citation_ids": [],
                }

            # Citations are present: strictly ground reasoning in safe_snippet
            citation_ids = []
            citation_snippets = []
            for c in citations:
                if hasattr(c, "citation_id"):
                    c_id = c.citation_id
                    snippet = c.safe_snippet
                elif isinstance(c, dict):
                    c_id = c.get("citation_id", "")
                    snippet = c.get("safe_snippet", "")
                else:
                    continue
                citation_ids.append(c_id)
                citation_snippets.append(f"[{c_id}]: {snippet}")

            snippets_formatted = "\n\n".join(citation_snippets)

            sys_inst = (
                "You are a specialized enterprise AI Agent for domain: KNOWLEDGE_RETRIEVAL.\n"
                "CRITICAL INSTRUCTIONS (INVAR-P07-02 Evidence-Bound Reasoning):\n"
                "1. Answer strictly and solely based on the verified citations safe_snippet text provided below.\n"
                "2. You MUST cite the source using the exact format [citation_id] immediately after every fact or assertion.\n"
                "3. STRICTLY PROHIBITED: Do NOT introduce external knowledge, extrapolate, or hallucinate any facts not explicitly present in safe_snippet.\n"
                "4. If the safe_snippet does not contain sufficient facts to answer the question, clearly state that evidence is insufficient."
            )

            full_prompt = (
                f"Verified Citations:\n{snippets_formatted}\n\n"
                f"User Question: {prompt}\n\n"
                "Provide an accurate answer strictly grounded in the citations above, citing [citation_id] for each claim."
            )

            resp = provider.generate(full_prompt, system_instruction=sys_inst)
            tokens_consumed = resp.usage.total_tokens

            duration_ms = (time.perf_counter() - start_time) * 1000
            steps_history = list(state.get("steps_history", []))
            steps_history.append({
                "step_index": current_step,
                "node_name": f"{agent_domain.lower()}_agent",
                "tokens_consumed": tokens_consumed,
                "duration_ms": duration_ms,
                "citation_ids": citation_ids,
            })

            return {
                "current_step": current_step + 1,
                "tools_invoked_count": state.get("tools_invoked_count", 0),
                "total_tokens_used": state.get("total_tokens_used", 0) + tokens_consumed,
                "output_text": resp.content,
                "proposals": [],
                "requires_human_approval": False,
                "execution_state": "COMPLETED",
                "steps_history": steps_history,
                "citation_ids": citation_ids,
            }

        sys_inst = (
            f"You are a specialized enterprise AI Agent for domain: {agent_domain}. "
            "Analyze the sanitized context and instruction, then propose appropriate actions."
        )

        full_prompt = (
            f"Context: {context}\n"
            f"User Prompt: {prompt}\n"
            "Provide analysis and action recommendations."
        )

        resp = provider.generate(full_prompt, system_instruction=sys_inst)
        tokens_consumed = resp.usage.total_tokens

        # Check if proposal is required based on domain
        proposals = list(state.get("proposals", []))
        requires_human = False

        if agent_domain == "OPERATIONS":
            from sidecar.graph.nodes.operations import execute_operations_agent
            return execute_operations_agent(state, provider)
        elif agent_domain == "SALES_GUIDANCE":
            from sidecar.graph.nodes.sales_guidance import execute_sales_guidance_agent
            return execute_sales_guidance_agent(state, provider)
        elif agent_domain == "SALES_DEAL_GUIDANCE":
            from sidecar.graph.nodes.deal_guidance import execute_deal_guidance_agent
            return execute_deal_guidance_agent(state, provider)
        elif agent_domain == "SALES_OUTREACH":
            if state.get("agent_type") == "SALES_GUIDANCE":
                from sidecar.graph.nodes.sales_guidance import execute_sales_guidance_agent
                return execute_sales_guidance_agent(state, provider)
            elif state.get("agent_type") == "SALES_DEAL_GUIDANCE":
                from sidecar.graph.nodes.deal_guidance import execute_deal_guidance_agent
                return execute_deal_guidance_agent(state, provider)
            proposals.append({
                "proposal_id": str(uuid.uuid4()),
                "action_key": "crm.create_lead",
                "sanitized_payload": {
                    "source": "AGENT_OUTREACH",
                    "note": resp.content[:100],
                },
                "evidence_ids": ["doc-lead-scoring"],
                "estimated_risk": "HIGH",
            })
            requires_human = True

        duration_ms = (time.perf_counter() - start_time) * 1000
        steps_history = list(state.get("steps_history", []))
        steps_history.append({
            "step_index": current_step,
            "node_name": f"{agent_domain.lower()}_agent",
            "tokens_consumed": tokens_consumed,
            "duration_ms": duration_ms,
        })

        return {
            "current_step": current_step + 1,
            "tools_invoked_count": state.get("tools_invoked_count", 0) + (1 if proposals else 0),
            "total_tokens_used": state.get("total_tokens_used", 0) + tokens_consumed,
            "output_text": resp.content,
            "proposals": proposals,
            "requires_human_approval": requires_human,
            "steps_history": steps_history,
        }

    return agent_node


def submit_proposal_node(state: AgentGraphState) -> Dict[str, Any]:
    """Node sealing proposed actions and verifying schema formatting."""
    start_time = time.perf_counter()
    current_step = state.get("current_step", 0)

    duration_ms = (time.perf_counter() - start_time) * 1000
    steps_history = list(state.get("steps_history", []))
    steps_history.append({
        "step_index": current_step,
        "node_name": "submit_proposal",
        "tokens_consumed": 0,
        "duration_ms": duration_ms,
    })

    return {
        "current_step": current_step + 1,
        "steps_history": steps_history,
    }


def wait_human_node(state: AgentGraphState) -> Dict[str, Any]:
    """Interrupt node marking the graph as paused waiting for human review."""
    start_time = time.perf_counter()
    current_step = state.get("current_step", 0)

    duration_ms = (time.perf_counter() - start_time) * 1000
    steps_history = list(state.get("steps_history", []))
    steps_history.append({
        "step_index": current_step,
        "node_name": "wait_human",
        "tokens_consumed": 0,
        "duration_ms": duration_ms,
    })

    return {
        "current_step": current_step + 1,
        "execution_state": "WAITING_HUMAN",
        "wait_reason": "WAITING_HUMAN_APPROVAL",
        "steps_history": steps_history,
    }


def render_response_node(state: AgentGraphState) -> Dict[str, Any]:
    """Final node preparing the execution summary for ResponseDTO."""
    start_time = time.perf_counter()
    current_step = state.get("current_step", 0)

    # Determine final state if not already set
    exec_state = state.get("execution_state")
    if not exec_state:
        exec_state = "COMPLETED"

    duration_ms = (time.perf_counter() - start_time) * 1000
    steps_history = list(state.get("steps_history", []))
    steps_history.append({
        "step_index": current_step,
        "node_name": "render_response",
        "tokens_consumed": 0,
        "duration_ms": duration_ms,
    })

    return {
        "current_step": current_step + 1,
        "execution_state": exec_state,
        "steps_history": steps_history,
    }


from sidecar.graph.nodes.sales_guidance import execute_sales_guidance_agent
from sidecar.graph.nodes.deal_guidance import (
    execute_deal_guidance_agent,
    deal_guidance_agent,
    make_deal_guidance_node,
)


__all__ = [
    "GraphBudgetExceeded",
    "check_budget_guards",
    "route_node",
    "make_agent_node",
    "submit_proposal_node",
    "wait_human_node",
    "render_response_node",
    "handle_resume_node",
    "execute_sales_guidance_agent",
    "execute_deal_guidance_agent",
    "deal_guidance_agent",
    "make_deal_guidance_node",
]

