# Agent 3 — operations capability

## Status

**TARGET — not implemented.** Existing Request matching is heuristic and Admin-driven; current Deal lifecycle is in `crm/site/dealadmin.py`, not a service layer.

## AS-IS anchors

- Request exact/heuristic contact/lead matching: `crm/models/request.py:172`.
- Request Admin side effects: `crm/site/requestadmin.py:256`.
- Deal stage/closing side effects: `crm/site/dealadmin.py:419`.
- Analytics models are proxies: `analytics/models.py:32`.

## Delivery boundary

Before any agent mutation, extract domain services from Admin paths while preserving current behavior with regression tests. Admin and future agent must call same tested business operation. Agent/sidecar never invokes ModelAdmin, ORM or raw SQL.

## Initial capability modes

| Capability | Initial mode | Required condition before write |
|---|---|---|
| Request duplicate ranking | DRAFT | operator review; no auto attach/merge |
| Request → Lead/Deal | APPROVAL | locked “Request has no Deal” check; authorized operator |
| Non-terminal Deal stage | APPROVAL | extracted service parity, actor/object permission, evidence and ledger |
| Won/lost Deal | APPROVAL always | explicit closing reason/evidence; payment remains separate |
| NLQ analytics | READ_ONLY | allowlisted aggregate plan, server-derived scope and data timestamp |

## Dedup contract

Exact existing matching remains authoritative during MVP. Optional vector ranking produces candidates only, with reason and evidence. It cannot merge objects, overwrite Contact/Company values or change `Request.pending` without authorized operator confirmation.

## Deal contract

Target service loads Deal/stage under transaction, authorizes authenticated actor through existing permission semantics, validates department/stage constraints, applies only requested business changes, appends workflow through existing methods, and records execution ledger/audit. It must not infer received payment from successful stage or proposal.

## NLQ contract

LLM returns a constrained query plan selected from allowlisted aggregates/filters, not executable ORM/Python/SQL. Django validates plan, derives actor scope, executes aggregate and returns metric source/timestamp. No caller-supplied department authority.

## Required tests

- Request candidate ranking cannot mutate source;
- operator approval required for conversion;
- duplicate conversion claim;
- cross-department/object denial;
- non-terminal vs close Deal policy;
- payment is unchanged by stage unless explicit payment operation;
- NLQ rejects unknown field/aggregate and honors scope.

## References

- [AS-IS/TARGET flows](../modules_and_dataflows.md)
- [Policy](agent_0_supervisor.md)
