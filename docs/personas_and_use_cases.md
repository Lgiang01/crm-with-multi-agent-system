# Personas, use cases và acceptance gates

## Trạng thái

**TARGET product specification — chưa triển khai.** Personas biểu đạt nhu cầu nghiệp vụ, không phải permission roles. Mọi authority phải map vào authenticated actor, group, ownership và object permission hiện hữu.

## 1. Persona và authorization

| Persona | Need | Authorization source, not persona name |
|---|---|---|
| Administrator | platform/knowledge/release operations | superuser/superoperator plus explicit admin policy |
| Chief/Executive | approve scoped business actions and reports | `chiefs`, object scope, department selection rules |
| Operator | intake and request handling | `operators` within department |
| Sales representative | work own/co-owned deals | owner/co-owner plus existing permission helper |
| Task employee | task execution | responsible/owner/co-owner/project permission |
| External customer | public channel interaction | channel identity and explicit conversation policy only |

Current middleware derives roles such as `superoperators`, `operators`, `chiefs`, `managers`, `accountants`, `task_operators`, and `department heads`: `common/utils/usermiddleware.py:74`. Persona labels never grant approval rights.

## 2. Universal rollout states

Each use case advances independently:

```text
READ_ONLY → SHADOW → DRAFT → APPROVAL → BOUNDED_AUTO
```

- **READ_ONLY:** no mutation; return cited result or no-answer.
- **SHADOW:** proposal/audit only; human current workflow remains source of action.
- **DRAFT:** visible staff draft; no external or business mutation.
- **APPROVAL:** authorized human claims/rejects one immutable proposal.
- **BOUNDED_AUTO:** only after capability-specific evidence; no high-risk action qualifies.

## 3. Use-case matrix

| UC | Capability | Initial state | Permanent boundary |
|---|---|---|---|
| 01 | social/webhook intake | SHADOW | target only; channel idempotency before persistence |
| 02 | dedup candidate ranking | DRAFT | operator confirms any attachment/merge |
| 03 | Request → Lead/Deal | APPROVAL | locked Request/no-Deal check |
| 04 | lead scoring | READ_ONLY | explanatory factors/model version; no auto tag/write |
| 05 | non-terminal Deal stage | APPROVAL | actor/record permission, evidence, execution ledger |
| 06 | close won/lost | APPROVAL | never auto; payment receipt separate |
| 07 | NLQ analytics | READ_ONLY | allowlisted aggregate plan, data timestamp, scope |
| 08 | product/policy local knowledge | READ_ONLY | source ACL/revision/index citation |
| 09 | global knowledge summary | deferred | excluded from GraphRAG-lite MVP |
| 10 | compatibility recommendation | DRAFT | cite approved product/policy facts |
| 11 | Memo decomposition | DRAFT | manager confirms tasks before create |
| 12 | workload/overdue view | READ_ONLY | suggestions only until authority model exists |
| 13 | human handoff | APPROVAL for assignment | no auto external message after control transfer |
| 14 | staff smart reply | DRAFT | staff sends manually |
| 15 | VoIP screen pop | deferred Phase 3B | measured latency and event idempotency gate |
| 16 | call transcript/insight | deferred Phase 3B | human approval before CRM mutation |
| 17 | marketing segment/copy | DRAFT | recipient suppression and owner scope |
| 18 | campaign dispatch | APPROVAL | frozen approval snapshot; never auto |
| Direct external customer message | approval always | no bounded-auto exception | authorized staff sends final rendered content |

## 4. Human handoff policy

Trigger for direct customer request, policy block, missing knowledge evidence, security signal, or staff takeover. Target HandoffCase must record conversation identity, channel, status, assigned authorized user/team, reason, source summary revision and transition audit.

Once human control begins:

1. sidecar cannot send externally;
2. suggestions are drafts only;
3. assignment/release is authorized and audited;
4. an approved acknowledgement, if product policy permits, occurs **before** control transfer as a separately logged action;
5. AI reactivation is explicit staff action.

## 5. UX requirements are targets

Staff UI must show: proposal diff, source evidence, actor/record scope, risk class, contract/release version, approval/rejection action, and final execution/audit result. It must never show success until the Django execution ledger records terminal result.

Screen pop, live chat widget, graphs, dashboards and WebSocket alerts are target interfaces. Performance values require baseline, workload, percentile and telemetry definition before becoming SLOs.

## 6. Acceptance suite

Every UC release requires happy path **and** these evidence cases where relevant:

| Gate | Required proof |
|---|---|
| Authorization | actor from server session cannot access other department/object |
| Idempotency | duplicate event/double approval returns stored result, no duplicate write |
| Approval | reject causes no write; approve claim is atomic |
| Evidence | missing/stale source blocks proposed mutation |
| External output | generated text stays draft until authorized send |
| Audit | proposal, decision, invocation and correlation IDs stored |
| Recovery | ambiguous post-write timeout becomes `NEEDS_ATTENTION` |
| Privacy | logs/checkpoints/provider context/eval fixtures redacted |

## 7. Measurable product targets

Do not claim response time, accuracy, uplift, delivery rate, spam avoidance or labor saving before measurement. Each future SLO must state: phase, workload, percentile, environment, sampling window, owner and alert action.

## References

- [Master architecture](multi_agent_crm_upgrade_specification.md)
- [Modules and flows](modules_and_dataflows.md)
- [Capability specs](agents/README.md)
