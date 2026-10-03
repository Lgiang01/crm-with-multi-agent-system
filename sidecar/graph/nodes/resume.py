"""
LangGraph node for Human-in-the-Loop resume handling.
WP4: Closes human-in-the-loop lifecycle by consuming approval/rejection decisions.
INVAR-P04-01: Zero CRM DB access. No Django/ORM imports.
"""

import time
from typing import Any, Dict
from sidecar.graph.state import AgentGraphState


def handle_resume_node(state: AgentGraphState) -> Dict[str, Any]:
    """
    Consumes human decision (APPROVED / REJECTED) and updates state to terminal state.
    - If decision == 'APPROVED': execution_state = 'COMPLETED', saves result_payload into tool_result
    - If decision == 'REJECTED': execution_state = 'CANCELLED', saves rejection_reason into output_text
    - Does NOT call any new tool, does NOT access CRM DB.
    - Transitions to render_response -> END.
    """
    start_time = time.perf_counter()
    current_step = state.get("current_step", 0)

    decision = state.get("decision") or state.get("resume_decision")
    result_payload = state.get("result_payload")
    rejection_reason = state.get("rejection_reason")

    if decision == "APPROVED":
        execution_state = "COMPLETED"
        tool_result = result_payload if result_payload is not None else {}
        output_text = state.get("output_text") or "Proposal approved and executed."
    elif decision == "REJECTED":
        execution_state = "CANCELLED"
        tool_result = None
        output_text = rejection_reason or "Proposal rejected by operator."
    else:
        execution_state = "FAILED"
        tool_result = None
        output_text = f"Invalid resume decision: {decision}"

    duration_ms = (time.perf_counter() - start_time) * 1000
    steps_history = list(state.get("steps_history", []))
    steps_history.append({
        "step_index": current_step,
        "node_name": "handle_resume",
        "tokens_consumed": 0,
        "duration_ms": duration_ms,
    })

    updates: Dict[str, Any] = {
        "current_step": current_step + 1,
        "execution_state": execution_state,
        "output_text": output_text,
        "steps_history": steps_history,
        "requires_human_approval": False,
    }

    if tool_result is not None:
        updates["tool_result"] = tool_result
    if rejection_reason is not None:
        updates["rejection_reason"] = rejection_reason

    return updates
