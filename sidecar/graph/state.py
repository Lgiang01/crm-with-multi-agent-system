"""
State definition for LangGraph Reasoning StateGraph.
"""

from typing import Any, Dict, List, Optional, TypedDict


class AgentGraphState(TypedDict, total=False):
    """
    Mutable state passed across LangGraph nodes.
    """
    run_id: str
    agent_type: str
    prompt: str
    context: Dict[str, Any]

    # Execution Bounds
    budget_max_steps: int
    budget_tool_limit: int
    budget_token_ceiling: int

    # Runtime Counters
    current_step: int
    tools_invoked_count: int
    total_tokens_used: int

    # Results & Trace
    proposals: List[Dict[str, Any]]
    steps_history: List[Dict[str, Any]]
    output_text: str
    execution_state: str
    error_message: Optional[str]
    requires_human_approval: bool

    # HITL Resume Fields (WP4)
    decision: Optional[str]
    resume_decision: Optional[str]
    proposal_id: Optional[str]
    tool_call_id: Optional[str]
    ledger_status: Optional[str]
    result_payload: Optional[Dict[str, Any]]
    tool_result: Optional[Dict[str, Any]]
    rejection_reason: Optional[str]
    wait_reason: Optional[str]
