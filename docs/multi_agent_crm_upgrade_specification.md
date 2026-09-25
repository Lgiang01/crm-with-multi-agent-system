# Đặc tả nâng cấp Django CRM thành Multi-Agent Platform

## Trạng thái và phạm vi

**TARGET architecture — chưa triển khai.** Tài liệu là kim chỉ nam thiết kế sau audit source CRM và RecSys-MLops. Không được diễn giải các model, API, sidecar, migration, SLO hay tool dưới đây là capability hiện hữu trước khi có code, migration, test và deploy evidence.

## 1. AS-IS đã xác minh

| Mảng | Sự thật hiện hữu | Source |
|---|---|---|
| Web/runtime | Django MVT và Django Admin; WSGI | `webcrm/urls.py:14`, `webcrm/settings.py:155` |
| Database | SQLite mặc định; MySQL/PostgreSQL chỉ là options comment | `webcrm/settings.py:27` |
| CRM mutation | Request/contact/lead flow nằm trong `RequestAdmin`; Deal transition/close nằm trong `DealAdmin` | `crm/site/requestadmin.py:256`, `crm/site/dealadmin.py:419` |
| Permissions | Chief/superoperator/superuser global; operator theo department; owner/co-owner scope | `crm/utils/clarify_permission.py:6` |
| Knowledge source | `Paragraph` có groups, language, draft, verification flags; Product thuộc CRM scope | `help/models.py:89`, `crm/models/product.py:29` |
| Tasks | Active subtask chặn parent close; completed subtasks có thể auto-close parent | `tasks/models/task.py:53`, `tasks/models/task.py:78` |
| Massmail | Sender thread, daily limits, random pause 15–35s; unsubscribe đặt `MassContact.massmail` và recipient `massmail` false | `massmail/utils/sendmassmail.py:82`, `massmail/views/unsubscribes.py:7` |
| VoIP | Zadarma webhook xác thực signature/IP, xử lý call-end, bỏ qua `NOTIFY_RECORD` | `voip/views/voipwebhook.py:22` |

## 2. Bài học RecSys-MLops

Adopt discipline, not platform:

- Versioned tool contracts, strict DTO validation, immutable evidence snapshots.
- Idempotency, fail-closed state machine, explicit `NEEDS_ATTENTION` for ambiguous effects.
- Index manifest, staged validation, promotion/rollback evidence.
- Release decisions separate from deployment mutation.

Do **not** adopt Kafka/Flink/Spark/Feast/Kubeflow/KServe/A2A/KEDA/Istio/Jenkins control planes during VM-first period. RecSys-MLops is a strong reference implementation, not proof that its entire stack is required or production-validated for CRM.

## 3. Architecture decision

### 3.1 Target topology

```text
[Django CRM control plane]
identity + existing authorization
AgentRun / Proposal / PolicyDecision / ToolInvocation
Django service boundary + outbox + audit
             ↕ authenticated, versioned contracts
[LLM sidecar]
LangGraph execution + Gemini provider adapter
read context + structured proposal + no ORM/no direct CRM DB
```

### 3.2 Ownership rules

| Owner | Must own | Must not own |
|---|---|---|
| Django CRM | authenticated principal, record authorization, business state, policy, approval, idempotency, audit, actual write | LLM reasoning loop |
| LLM sidecar | context shaping, Gemini call, schema-valid proposal, execution checkpoint | CRM database, ORM, ModelAdmin, external mutation |
| Gemini | reasoning, extraction, classification, draft text, tool proposal | authorization, policy approval, CRM write, audit truth |

### 3.3 Sidecar contract

Each sidecar request includes server-created `run_id`, `thread_id`, actor capability scope, tool registry version, sanitized read context, and deadline. The sidecar returns structured proposal or read result. Django rejects unknown fields, stale contract versions, forbidden tool names, and any proposal whose target record cannot be authorized server-side.

The sidecar has no database credential for CRM. If LangGraph checkpoint durability is used, it receives a separate execution-state store/database with a least-privilege user. `thread_id` equals immutable `AgentRun` UUID. Checkpoints are execution recovery only; Django records remain business truth.

## 4. Target control-plane records

All following records are **TARGET** Django models; none exists today.

| Record | Purpose | Required invariants |
|---|---|---|
| `AgentRun` | Durable business lifecycle | server-generated run ID, actor, status, release, idempotency scope |
| `ActionProposal` | One proposed tool action | immutable `tool_call_id`, input hash, evidence IDs, approval state |
| `PolicyDecision` | Deterministic verdict | authenticated actor-derived scope, registry version, reason, timestamp |
| `ToolInvocation` | Execution ledger | unique `(run_id, tool_call_id)`, result hash, external correlation ID |
| `HandoffCase` | Human-control queue | channel conversation, assignee, state transition audit |
| `AgentRelease` | Version snapshot | prompt/provider/tool/policy/index versions |
| `KnowledgeIndexRun` | Index lifecycle | source manifest, model/dimension, validation evidence, active-pointer version |

### 4.1 Lifecycle

```text
RECEIVED → ROUTED → PROPOSED → POLICY_CHECKED
       → WAITING_HUMAN → CLAIMED → EXECUTING → COMPLETED
                              ↘ NEEDS_ATTENTION
POLICY_CHECKED → BLOCKED | CANCELLED
```

A resume endpoint derives actor from authenticated request, loads proposal by path-owned run ID, checks approver authority, and atomically claims one unclaimed proposal. It never accepts `user_id`, department, run ID, risk amount, target model, or authority from body fields. Replays return stored result. Ambiguous timeout after mutation becomes `NEEDS_ATTENTION`; no blind retry.

## 5. Policy model

Policy is deterministic Python, backed by a static tool registry. No LLM approves another LLM.

| Check | Server-side source | Failure |
|---|---|---|
| Principal and authorization | authenticated request + existing permission service + scoped record query | `BLOCKED` |
| Tool/version | current registry and release snapshot | `BLOCKED` |
| Target/ownership | loaded target record, not caller payload | `BLOCKED` |
| Evidence | immutable source IDs/revisions, required per risk class | `BLOCKED` or `WAITING_HUMAN` |
| Idempotency | execution ledger unique key | existing result or `NEEDS_ATTENTION` |
| Risk | registry action class, not tool-name prefix | allow/approval/block |
| Rate/concurrency | durable quotas/claims | `BLOCKED` |
| PII/injection | field allowlist/redaction before sidecar/logging | context reduction/block |

### Authoritative action matrix

| Action | Initial release mode | Later requirement |
|---|---|---|
| Read/search/classify/summarize | read-only/shadow | ACL and citation tests |
| Draft reply/quote/task proposal | draft only | human confirms rendered output |
| Internal task/reminder | approval first | bounded auto after idempotency/authority proof |
| Non-terminal Deal stage | approval first | bounded auto only from explicit allowlist and release gate |
| External customer message | approval always | no auto-send in this plan |
| Won/lost Deal, payment, massmail, delete, merge | approval always | dual-control where policy requires |

## 6. GraphRAG-lite target

### 6.1 Scope

MVP supports **local retrieval + 1–2 hop relational traversal only**. Global Leiden/community/DRIFT claims are excluded until separate data model, benchmark and evaluation evidence exist.

Ingest only explicitly publishable source revisions:

- `help.Paragraph`: correct language, non-draft, verified where policy requires, and group visibility compatible with retrieval actor.
- `crm.Product`: scoped to authorized department/context.

Do not globally index Deal, Payment, Contact, private email, customer chat or call transcript. On source permission/revision/revocation, invalidate affected chunks before further retrieval.

### 6.2 Data and citation contract

Every chunk/entity/relation contains `source_model`, `source_id`, source revision/hash, access labels, index-run ID, embedding provider/model/dimension/normalization, and created time. Every answer citation exposes immutable source revision and `index_run_id`; citations are checked against source access before response.

Embedding provider is replaceable. Default target is local embedding for sensitive data. Gemini embedding is allowed only for approved low-risk corpus after documented provider plan, data handling, retention, region and DPA review. Changing model, dimension or distance metric requires a new index run and full reindex.

### 6.3 Index promotion

Use one active-index pointer per scope/tenant. Build a staging index run, validate source counts/schema/vector validity/golden retrieval/ACL-denial cases, then promote through transaction + conditional pointer version update. Exactly one active pointer may exist per scope. Rollback changes pointer only; it never deletes evidence.

## 7. Migration and deployment

### 7.1 PostgreSQL migration is a separate gate

Current DB is SQLite. PostgreSQL 16 + pgvector is target only after:

1. production inventory and compatibility review;
2. backup and restore rehearsal;
3. isolated migration rehearsal with checksum/row-count/permission verification;
4. rollback decision and tested cutover window;
5. PostgreSQL-only integration tests for pgvector and transaction semantics.

No AI write automation before migration evidence is accepted.

### 7.2 Proposed VM-first topology

**TARGET, not a current compose file.** Initial proposed topology has seven services: `nginx`, `django-web`, `llm-sidecar`, `postgres`, `redis`, `celery-indexer`, `celery-beat`. Add a separate worker only when measurable queue isolation requires it.

Minimum operations gates: structured redacted logs, delivered alerts for availability/error/queue/backup failure, encrypted backups, monthly restore proof, dependency pinning, secret injection outside git, token/tool/time/concurrency quotas, and authenticated smoke tests.

## 8. Gemini data boundary

- Provider adapter uses official Google GenAI SDK and validates structured responses with Pydantic.
- Provider retention, training-use, regional processing and session-storage guarantees remain unverified until the actual paid plan, SDK configuration and contract have been reviewed and recorded.
- Send minimum sanitized context. Never send full CRM dumps, credentials, payment identifiers, private conversation histories, or raw audit logs.
- Redaction uses field allowlists and data classification; regex alone is insufficient.
- Log only technical IDs/hashes where possible; never use email, phone, names, session IDs or raw prompt content as metrics labels.

## 9. Delivery phases and gates

| Phase | Scope | Required gate |
|---|---|---|
| 0 | DB migration/recovery | restore rehearsal and cutover approval |
| 1 | service extraction + control-plane records | existing Admin regression suite still passes |
| 2 | sidecar read-only shadow | citation, ACL, redaction, provider failure tests |
| 3 | draft/approval/handoff | concurrent approval, idempotency, audit/outbox tests |
| 4 | bounded internal automation | per-tool release gate and rollback proof |
| 5 | omnichannel/analytics/VoIP/marketing | capability-specific security/e2e/load evidence |

## 10. Mandatory release gates

1. cross-department denial;
2. duplicate event and double-approval idempotency;
3. draft never sends externally without authorization;
4. tool timeout after write records `NEEDS_ATTENTION` without retry;
5. source-access revocation removes GraphRAG visibility;
6. citation source/revision/index integrity;
7. PII redaction in logs, checkpoints, provider context and eval fixtures;
8. deployment rollback and database restore evidence.

## References

- [Capability topology](agents/README.md)
- [Modules and dataflows](modules_and_dataflows.md)
- [Personas and use cases](personas_and_use_cases.md)
- RecSys-MLops local reference: `/home/nhattu/WorkSpace/MyProjects/RecSys-MLops`
