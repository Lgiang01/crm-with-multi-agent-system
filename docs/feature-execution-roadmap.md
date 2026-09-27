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

### Giai đoạn I — phạm vi triển khai (Agent 0–4)

Giai đoạn I chỉ triển khai năm agent từ **Agent 0** đến **Agent 4**. Phạm vi bắt buộc kết thúc tại **Phase 10**; **Phase 12** là tùy chọn nếu cần NLQ Analytics read-only của Agent 3. Không triển khai Phase 11, 13, 14 hoặc 15 trong giai đoạn này.

| Giai đoạn | Phase | Agent phụ trách | Kết quả |
|---|---:|---|---|
| Nền tảng hạ tầng và Control Plane | 01 | Hạ tầng | PostgreSQL, pgvector, writer fence |
|  | 02 | Domain | Tương đương lệnh Admin/non-Admin |
|  | 03 | Agent 0 + 1 | Policy, proposal, ledger, recovery |
|  | 04 | Agent 1 | Gemini sidecar không truy cập CRM DB |
|  | 05 | Agent 0 + 1 | Approval, audit, reconciliation |
|  | 06 | Frontend/BFF | Workspace Sales/Operator chỉ đọc |
| Năng lực chuyên biệt | 07 | Agent 2 | Local retrieval có ACL |
|  | 08 | Agent 3 | Intake, dedup, conversion proposal |
|  | 09 | Agent 2 + 4 | Hướng dẫn tri thức có trích dẫn |
|  | 10 | Agent 3 + 4 | Deal proposal có giải thích |
| Tùy chọn | 12 | Agent 3 | NLQ aggregate read-only |

```text
01 → 02 → 03 → 04 → 05 → 06
                 ↘ 07 → 09 → 10
                 ↘ 08
                 ↘ 12 (tùy chọn)
```

**Hoãn sang giai đoạn sau:** Phase 11 (Agent 5, Chief task/memo), Phase 13–14 (Agent 6, human handoff và bounded internal action), Phase 15 (Agent 7–8, VoIP/STT và Marketing/Massmail).

### Unified delivery sequence

| Phase | Canonical plan | Primary outcome | Scope Giai đoạn I |
|---:|---|---|---|
| 01 | [Unified plan](../plans/260926-multi-agent-crm-unified-execution/plan.md) | PostgreSQL cutover and writer fence | Bắt buộc |
| 02 | [Unified plan](../plans/260926-multi-agent-crm-unified-execution/plan.md) | Complete Admin/non-Admin command parity | Bắt buộc |
| 03 | [Unified plan](../plans/260926-multi-agent-crm-unified-execution/plan.md) | Policy, proposal, ledger and recovery | Bắt buộc |
| 04 | [Unified plan](../plans/260926-multi-agent-crm-unified-execution/plan.md) | No-CRM-DB Gemini sidecar | Bắt buộc |
| 05 | [Unified plan](../plans/260926-multi-agent-crm-unified-execution/plan.md) | Approval/audit/reconciliation UI | Bắt buộc |
| 06 | [Unified plan](../plans/260926-multi-agent-crm-unified-execution/plan.md) | Read-only Sales/Operator workspaces | Bắt buộc |
| 07 | [Unified plan](../plans/260926-multi-agent-crm-unified-execution/plan.md) | ACL-filtered local retrieval | Bắt buộc |
| 08 | [Unified plan](../plans/260926-multi-agent-crm-unified-execution/plan.md) | Dedup/conversion proposal workflow | Bắt buộc |
| 09 | [Unified plan](../plans/260926-multi-agent-crm-unified-execution/plan.md) | Cited product/policy guidance | Bắt buộc |
| 10 | [Unified plan](../plans/260926-multi-agent-crm-unified-execution/plan.md) | Explainable Deal proposals | Bắt buộc |
| 11 | [Unified plan](../plans/260926-multi-agent-crm-unified-execution/plan.md) | Memo/task drafts and workload view | Hoãn |
| 12 | [Unified plan](../plans/260926-multi-agent-crm-unified-execution/plan.md) | Scoped aggregate NLQ | Tùy chọn |
| 13 | [Unified plan](../plans/260926-multi-agent-crm-unified-execution/plan.md) | Human-control and staff drafts | Hoãn |
| 14 | [Unified plan](../plans/260926-multi-agent-crm-unified-execution/plan.md) | One reversible internal automation | Hoãn |
| 15 | [Unified plan](../plans/260926-multi-agent-crm-unified-execution/plan.md) | Marketing, VoIP, global knowledge require new plans | Hoãn |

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
