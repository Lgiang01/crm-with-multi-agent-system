# Persona-based AI feature execution roadmap

## Status

**TARGET execution roadmap — no phase is implemented by this document.** It coordinates the architecture specification and one [unified execution plan](../plans/260926-multi-agent-crm-unified-execution/plan.md).

## Delivery model

AI features ship per persona and function, not as a single “multi-agent release”. Every packet includes outcome, API, Django domain/data boundary, sidecar behavior, Admin/SPA UX, event contract, isolated tests, release gate and rollback.

```text
Foundation plan
  → Admin governance pilot
  → SPA/BFF read-only workspaces
  → draft/approval workflows
  → one bounded internal action at a time
```

## Program plan

[Unified Multi-Agent CRM Execution](../plans/260926-multi-agent-crm-unified-execution/plan.md)

> **Kế hoạch thực thi duy nhất:** [plans/README.md](../plans/README.md). Chỉ triển khai theo canonical plan được liên kết tại đó.

### Unified delivery sequence

| Phase | Canonical plan | Primary outcome |
|---:|---|---|
| 01 | [Unified plan](../plans/260926-multi-agent-crm-unified-execution/plan.md) | PostgreSQL cutover and writer fence |
| 02 | [Unified plan](../plans/260926-multi-agent-crm-unified-execution/plan.md) | Complete Admin/non-Admin command parity |
| 03 | [Unified plan](../plans/260926-multi-agent-crm-unified-execution/plan.md) | Policy, proposal, ledger and recovery |
| 04 | [Unified plan](../plans/260926-multi-agent-crm-unified-execution/plan.md) | No-CRM-DB Gemini sidecar |
| 05 | [Unified plan](../plans/260926-multi-agent-crm-unified-execution/plan.md) | Approval/audit/reconciliation UI |
| 06 | [Unified plan](../plans/260926-multi-agent-crm-unified-execution/plan.md) | Read-only Sales/Operator workspaces |
| 07 | [Unified plan](../plans/260926-multi-agent-crm-unified-execution/plan.md) | ACL-filtered local retrieval |
| 08 | [Unified plan](../plans/260926-multi-agent-crm-unified-execution/plan.md) | Dedup/conversion proposal workflow |
| 09 | [Unified plan](../plans/260926-multi-agent-crm-unified-execution/plan.md) | Cited product/policy guidance |
| 10 | [Unified plan](../plans/260926-multi-agent-crm-unified-execution/plan.md) | Explainable Deal proposals |
| 11 | [Unified plan](../plans/260926-multi-agent-crm-unified-execution/plan.md) | Memo/task drafts and workload view |
| 12 | [Unified plan](../plans/260926-multi-agent-crm-unified-execution/plan.md) | Scoped aggregate NLQ |
| 13 | [Unified plan](../plans/260926-multi-agent-crm-unified-execution/plan.md) | Human-control and staff drafts |
| 14 | [Unified plan](../plans/260926-multi-agent-crm-unified-execution/plan.md) | One reversible internal automation |
| 15 | [Unified plan](../plans/260926-multi-agent-crm-unified-execution/plan.md) | Marketing, VoIP, global knowledge require new plans |

Every phase remains TARGET until code, migration, tests and deploy evidence exist.

| Persona | First value | Primary UI |
|---|---|---|
| Administrator/Ops | governance, recovery, release/index control | Django Admin |
| Operator | intake context, dedup candidates, conversion proposal | Admin then SPA Inbox |
| Sales | cited knowledge, Deal brief, draft next action | Admin pilot then SPA My Work |
| Chief | proposal approvals, memo/task drafts, scoped oversight | Admin then SPA workspace |
| Executive | scoped natural-language aggregates | SPA read-only |
| Employee | task draft and workload suggestion | SPA later |
| Customer | no direct autonomous message in MVP | staff-mediated only |

## Non-negotiable rules

- Django owns authorization, policy, business state, audit and execution.
- Sidecar has no CRM database, ORM or ModelAdmin access.
- SPA BFF token never enters browser; Django rechecks actor/object permission.
- External messages, payment, Deal close, massmail, delete and merge never use bounded auto.
- `NEEDS_ATTENTION` is a reconciled operator state, not a retry button.
- AS-IS code/test/config is implementation truth; all packet routes/models/UI are TARGET until shipped.

## Validation

Before code changes, use each packet’s release gate. After implementation, update [AI delivery status](site/ai-delivery-status.md) only with source, migration, test and deploy evidence.
