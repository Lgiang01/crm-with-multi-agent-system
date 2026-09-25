---
phase: 3
title: "Django Control Plane"
status: pending
priority: P1
effort: "5-7d"
dependencies: [1, 2]
---

# Phase 3: Django Control Plane

## Overview

Add durable agent records and deterministic proposal policy inside Django. This phase creates no public AI capability and no automatic business write.

## Requirements

- Server-owned run/proposal/policy/execution/audit state.
- Atomic approval/rejection and execution claim.
- Static tool registry with risk/action/version contracts.
- Existing authentication/object authorization reused, not replaced.
- Outbox/execution ledger distinguishes pre-effect, terminal, and ambiguous effect.

## Related Code Files

- Create: `agent_runtime/` Django app, models, migrations, policy service, proposal service, execution ledger, outbox, admin views.
- Modify: `webcrm/settings.py`, project URLs/admin registration as needed.
- Create: targeted tests for model constraints, policy and concurrent claims.

## Implementation Steps

1. Define minimal records: AgentRun, ActionProposal, PolicyDecision, ToolInvocation/execution ledger, HandoffCase, AgentRelease, KnowledgeIndexRun pointer.
2. Add unique constraints for run/event/proposal/execution identity and append-only audit rules.
3. Implement static tool registry and deterministic risk/approval matrix.
4. Implement policy service that derives actor/scope from server context and loads target record under existing authorization.
5. Implement transactional approval/rejection with locked proposal claim and replay result retrieval.
6. Implement domain-service execution wrapper/outbox; ambiguous terminal result becomes `NEEDS_ATTENTION`.
7. Define operations owner and reconciliation protocol: inspect target effect using correlation/evidence, transition through manual resolution states, record resolver/decision, and prohibit new bounded automation while unresolved ambiguous effects exist.
8. Add staff/admin read-only status surfaces; no user-controlled raw tool endpoint.
9. Test concurrent approval, unauthorized approval, stale release, duplicate event, rejected proposal, ambiguous error and manual reconciliation paths.

## Success Criteria

- [ ] Body payload cannot choose effective actor/department/tool risk.
- [ ] One proposal executes at most once.
- [ ] Audit links decision/evidence/execution/correlation IDs.
- [ ] Policy rejection makes no business mutation.
- [ ] `NEEDS_ATTENTION` stops retries, is operator-visible and has a named reconciliation owner/protocol.
- [ ] No approval or automation release proceeds with unresolved ambiguous executions.

## Risk Assessment

Control-plane records can become a new authority bypass. Keep all tool definitions static/versioned and treat generic model/ContentType input as prohibited.
