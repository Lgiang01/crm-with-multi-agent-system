# Agent 1 — ingress and sidecar coordination

## Status

**TARGET — not implemented.** Current routes are Django URL/Admin routes; no Ninja router or LangGraph runtime exists: `webcrm/urls.py:14`.

## Purpose

Django accepts authenticated webhook/UI events, creates durable control-plane state, then invokes a separate LLM sidecar through an authenticated versioned contract. This is coordination, not an LLM authority service.

## AS-IS integration seams

- Website/contact and app routes: `webcrm/urls.py:14`.
- Request creation/conversion Admin flow: `crm/site/requestadmin.py:256`.
- Existing permissions: `crm/utils/clarify_permission.py:6`.
- Existing user-role derivation: `common/utils/usermiddleware.py:74`.

## TARGET lifecycle

```text
accept event → idempotency claim → AgentRun → sidecar read/proposal
→ PolicyDecision → proposal persisted
→ reject | atomic approval claim → domain service
→ completed | needs_attention
```

Inbound event uniqueness must be provider-aware, for example `(channel, provider_event_id)`; an event hash alone is insufficient when provider replay semantics are known. Sidecar receives only an opaque run/thread ID, authorized capability scope, release/tool version, sanitized context and deadline.

## Approval and resume

Approval request path owns run ID. Django derives approver from session/token and loads proposal server-side. Required behavior:

1. verify run is pending and proposal belongs to path run;
2. authorize approver against proposal action and record;
3. `select_for_update`/conditional update claims exactly one proposal;
4. create or reuse unique execution ledger `(run_id, tool_call_id)`;
5. execute through domain service/outbox;
6. return stored terminal result on retry/double-click.

A timeout cannot prove whether a write committed. Mark ambiguous effect `NEEDS_ATTENTION`, preserve correlation/evidence and do not re-run it automatically.

## LangGraph boundary

LangGraph is optional execution machinery in the sidecar. If `interrupt()` is used, compile graph with documented durable checkpointer, map `thread_id = AgentRun UUID`, initialize backend before use, set retention, and choose durable writes before approval. Checkpoint is not business truth; Django state/proposal/execution ledger is.

## Initial routes

| Contract | Initial capability |
|---|---|
| inbound acceptance | durable idempotent run creation |
| context request | read-only, scoped and sanitized |
| proposal submission | schema validation, no execution |
| approve/reject | authorized atomic claim |
| status | actor-scoped run/audit view |

External inbound connectors and customer-facing automation are deferred. Start internal/read-only shadow requests.

## Required tests

- duplicate inbound event;
- actor/run mismatch;
- concurrent double approval;
- sidecar crash/checkpoint recovery;
- stale proposal/release rejection;
- timeout after domain operation;
- sidecar cannot request forbidden tool or unsanitized context.

## References

- [Master lifecycle](../multi_agent_crm_upgrade_specification.md#41-lifecycle)
- [Policy engine](agent_0_supervisor.md)
