# Agent 0 — deterministic policy and audit

## Status

**TARGET — not implemented.** Existing `TransactionQualityEvent` is a business quality record, not an agent execution audit: `quality/models/transaction_quality.py:30`.

## Purpose

A Django control-plane service decides whether a server-created proposal is blocked, requires approval, or may execute under a narrow allowlist. It is pure deterministic code; LLM output cannot grant authority.

## Inputs and trusted sources

| Input | Trusted source |
|---|---|
| Actor | authenticated Django request/service principal |
| Record scope | server-loaded scoped record and existing permission helper |
| Tool/action risk | versioned static registry |
| Proposal | durable `ActionProposal` created by server after schema validation |
| Evidence | immutable source IDs/revisions or approved business record IDs |
| Idempotency | execution ledger unique `(run_id, tool_call_id)` |

Never trust client-supplied `user_id`, department, target model, amount, risk class or tool prefix.

## TARGET checks

1. authenticated principal and object permission;
2. tool registry/release contract version;
3. target record ownership/scope loaded server-side;
4. action class and static risk policy;
5. evidence presence, access and revision;
6. idempotency/execution claim;
7. rate, concurrency and step budget;
8. data classification/redaction before sidecar/logging.

A documented check is not complete until its test exists. Start with complete checks for the read-only/draft route; do not advertise an “eight-dimension” production gate before all eight run.

## Verdicts

| Verdict | Result |
|---|---|
| `BLOCKED` | no execution; append decision/audit |
| `REQUIRE_APPROVAL` | persist proposal; authorized human may claim/reject |
| `ALLOW_BOUNDED` | only a separately approved low-risk action; execution ledger required |
| `NEEDS_ATTENTION` | ambiguous post-effect; stop retries and notify operator |

## Audit contract

TARGET records include decision ID, run ID, proposal/tool-call ID, registry/release version, actor ID, record reference, evidence references, sanitized input/result hashes, correlation ID, verdict and timestamps. An audit record never substitutes for a permission check.

## CTQS boundary

`TransactionQualityEvent` may receive an explicit business event after an authorized domain operation. Policy engine must not invent CTQS weight, infer payment, or use CTQS as an authorization grant.

## Required gates

- cross-department/object denial;
- untrusted payload cannot impersonate actor or change scope;
- stale tool contract blocked;
- missing/revoked evidence blocked;
- duplicate claim returns stored result;
- ambiguous post-write timeout becomes `NEEDS_ATTENTION`;
- PII absent from decision logs.

## References

- [Master policy](../multi_agent_crm_upgrade_specification.md#5-policy-model)
- [Agent 1 lifecycle](agent_1_orchestrator.md)
