# Research Report: Conversion Proposal & Human-in-the-Loop Approval Patterns
**Phase**: Phase 08 — Agent 3 Operations  
**Domain**: Action Proposals, LangGraph Interrupts, and Atomic Gated Execution  
**Author**: Subagent-1 (Context7 & Operations Research Specialist)  

---

## 1. Proposal DTO Contract & Risk Tiers

Every autonomous action proposed by Agent 3 must strictly conform to an `ActionProposal` contract:
- **`action_key`**: `crm.convert_request`
- **`risk_tier`**: `HIGH` (per `STATIC_ACTION_REGISTRY`)
- **`requires_human_approval`**: `True` (Mandatory. Bounded auto is forbidden in Phase 08).
- **`expected_revision`**: Timestamp string for optimistic locking (`REQ-04`).

---

## 2. Rollout Modes Semantics

| Rollout Mode | DB Mutation | Ledger Row | Outbox Event | UI Visibility | Operator Approval |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **SHADOW** | 0 | 0 | 0 | Hidden | N/A (offline accuracy evaluation) |
| **DRAFT** | 0 | 0 | 0 | Visible (Read-Only) | N/A (diff preview only) |
| **APPROVAL** | Gated on HITL | 1 (upon approve) | 1 (upon approve) | Interactive Cockpit | Human approves once |
| **BOUNDED_AUTO** | ❌ FORBIDDEN | ❌ | ❌ | ❌ | ❌ Attempt raises Validation Error |

---

## 3. LangGraph Interrupt & Resume Cycle

Referencing official LangGraph documentation (`https://docs.langchain.com/oss/python/langgraph/interrupts`):
1. **Pause for Human Input**:
   - `operations_agent` node formats a `ConversionProposalDTO`.
   - Node calls `interrupt({"proposal_id": proposal_id, "action": "crm.convert_request"})`.
   - StateGraph transitions to `WAITING_HUMAN` and persists checkpoints via `SqliteSaver` / `PostgresSaver`.
2. **Resume Flow via Command**:
   - When human approves via the Governance Cockpit, Django notifies the Sidecar.
   - Graph resumes using `Command(resume={"decision": "APPROVED", "proposal_id": proposal_id})`.
   - `handle_resume_node` verifies the approval token, sets `execution_state = "COMPLETED"`, and closes the graph cleanly.
   - If rejected, `execution_state = "CANCELLED"` with zero CRM mutation guarantee.

