# Research Report: Concurrency Control & Dual-Path Race Protection
**Phase**: Phase 08 — Agent 3 Operations  
**Domain**: Row-Level Locking, Barrier Testing, and Idempotency  
**Author**: Subagent-1 (Context7 & Operations Research Specialist)  

---

## 1. Dual-Path Race Scenario

In hybrid systems transitioning from legacy monolith to autonomous governance, two competing write paths exist:
- **Path A (Legacy Admin Action)**: Admin clicks `_create-deal` button in standard Django admin (`crm/templates/admin/crm/request/submit_line.html`).
- **Path B (Governance Proposal Approval)**: Chief or Operator approves an AI `ActionProposal` via `POST /api/v1/governance/proposals/{id}/approve` (or admin change form).

Both operations aim to mutate the same `Request` record into a `Deal`.

```
                    Inbound Request (pending=True, deal=None)
                                  │
                 ┌────────────────┴────────────────┐
                 ▼                                 ▼
      Path A: Legacy Admin              Path B: AI Proposal Approval
       (_create-deal submit)               (approve_proposal)
                 │                                 │
                 └───────────────┬─────────────────┘
                                 ▼
                     select_for_update() Lock
                                 │
                 ┌───────────────┴────────────────┐
                 ▼                                ▼
       Winner Transaction (1)           Loser Transaction (N-1)
       - Validates pending=True         - Sees pending=False / deal!=None
       - Sets deal, pending=False       - Raises InvariantViolationError (REQ-02)
       - Writes 1 ToolInvocation         - Or StaleRevisionError (REQ-04)
       - Writes 1 OutboxEvent           - 0 DB writes, 0 corrupt state
       - Commits cleanly                - Clean rollback
```

---

## 2. Locking Strategy (INVAR-P08-03)

Referencing Django official documentation (`https://github.com/django/django/blob/main/docs/ref/models/querysets.md`):
- `with transaction.atomic():`
  - `req = Request.objects.select_for_update().get(id=request_id)`
  - When the first transaction evaluates `select_for_update()`, all other concurrent transactions attempting to read the row for update block until the lock is released.
  - Upon release, the second transaction re-reads the row and observes `req.pending is False` or `req.deal is not None`, triggering an immediate `InvariantViolationError` (`REQ-02`).
  - If a client provided an obsolete revision timestamp, it fails immediately with `StaleRevisionError` (`REQ-04`).

---

## 3. UI Conflict Resolution in submit_line.html

To prevent the race from happening at the presentation layer:
- In `crm/templates/admin/crm/request/submit_line.html`, the system checks whether the Request has an active `ActionProposal` with status `WAITING_HUMAN` or `PENDING_APPROVAL`.
- If a proposal is pending, the `_create-deal` submit button is disabled with an explanatory tooltip: *"Request đang chờ phê duyệt AI Proposal"*, directing the user to the Governance Cockpit.

