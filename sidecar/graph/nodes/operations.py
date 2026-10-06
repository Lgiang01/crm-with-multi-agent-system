"""
sidecar/graph/nodes/operations.py

Phase 08 WP2: Operations Agent Node (Agent 3 Operations) for Multi-Agent CRM Sidecar.
Handles Inbound Request Triage, Dedup Candidate Ranking, and Conversion Proposals.
Enforces Invariants:
- INVAR-P04-01: Zero DB access from Sidecar (all data passed via state context).
- INVAR-P08-01: Zero source mutation in SHADOW/DRAFT mode.
- INVAR-P08-02: Exact match authority always dominates.
- INVAR-P08-03: Conversion proposals require human approval (requires_human_approval=True).
"""

import time
import uuid
from typing import Any, Dict, List, Optional
from sidecar.graph.state import AgentGraphState
from sidecar.providers.base import BaseLLMProvider


def execute_operations_agent(state: AgentGraphState, llm: BaseLLMProvider) -> Dict[str, Any]:
    """
    Executes the Operations Agent logic based on the inbound request context.
    Distinguishes between Dedup Candidate Ranking (read-only) and Conversion Proposals (HITL-gated).
    """
    start_time = time.perf_counter()
    current_step = state.get("current_step", 0)

    # Inbound context
    prompt = state.get("prompt", "")
    request_context = state.get("request_context", {}) or {}
    record_data = state.get("record_data", {}) or {}
    exact_candidates = state.get("exact_match_candidates", []) or []

    prompt_lower = prompt.lower()
    is_convert_intent = any(
        kw in prompt_lower
        for kw in ["convert", "chuyển đổi", "tạo deal", "create deal", "proposal"]
    ) or state.get("action_type") == "crm.convert_request"

    is_dedup_intent = any(
        kw in prompt_lower
        for kw in ["dedup", "duplicate", "trùng lặp", "candidate", "triage", "intake"]
    ) or state.get("action_type") == "request.dedup_candidates"

    proposals = list(state.get("proposals", []))
    requires_human = False
    tokens_consumed = 120

    if is_convert_intent:
        # Chế độ 2: Conversion Proposal (HIGH Risk, Requires Human Approval)
        req_id = (
            request_context.get("request_id")
            or record_data.get("id")
            or state.get("target_id")
            or 1
        )
        proposals.append({
            "proposal_id": str(uuid.uuid4()),
            "action_key": "crm.convert_request",
            "sanitized_payload": {
                "request_id": int(req_id) if str(req_id).isdigit() else req_id,
                "target_entity_type": state.get("target_entity_type", "Deal"),
                "target_entity_id": state.get("target_entity_id"),
                "expected_revision": state.get("expected_revision", ""),
                "justification": f"Operations agent conversion recommendation for Request #{req_id}",
            },
            "evidence_ids": [f"request:{req_id}"],
            "estimated_risk": "HIGH",
        })
        requires_human = True
    elif is_dedup_intent:
        # Chế độ 1: Dedup Candidate Ranking (Read-only, Zero Mutation)
        proposals.append({
            "proposal_id": str(uuid.uuid4()),
            "action_key": "request.dedup_candidates",
            "sanitized_payload": {
                "candidates_count": len(exact_candidates),
                "top_candidates": exact_candidates[:5] if exact_candidates else [],
                "rollout_mode": state.get("rollout_mode", "DRAFT"),
            },
            "evidence_ids": ["crm:exact_match_authority"],
            "estimated_risk": "LOW",
        })
        requires_human = False
    else:
        # General Operations: Follow-up / Reconciliation Task (Backward Compatibility)
        proposals.append({
            "proposal_id": str(uuid.uuid4()),
            "action_key": "tasks.create_task",
            "sanitized_payload": {
                "title": f"Follow up: {prompt[:50]}",
                "due_days": 2,
            },
            "evidence_ids": ["doc-operations-context"],
            "estimated_risk": "LOW",
        })
        requires_human = False

    duration_ms = (time.perf_counter() - start_time) * 1000
    steps_history = list(state.get("steps_history", []))
    steps_history.append({
        "step_index": current_step,
        "node_name": "operations_agent",
        "tokens_consumed": tokens_consumed,
        "duration_ms": duration_ms,
    })

    return {
        "current_step": current_step + 1,
        "tools_invoked_count": state.get("tools_invoked_count", 0) + (1 if proposals else 0),
        "total_tokens_used": state.get("total_tokens_used", 0) + tokens_consumed,
        "output_text": f"Operations agent evaluation ({'Conversion proposal' if is_convert_intent else 'Dedup triage'}).",
        "proposals": proposals,
        "requires_human": requires_human,
        "requires_human_approval": requires_human,
        "steps_history": steps_history,
        "last_node": "operations_agent",
    }
