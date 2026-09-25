# Modules, dataflows và contracts Multi-Agent CRM

## Trạng thái

**AS-IS + TARGET design.** Mỗi bảng/flow ghi rõ trạng thái. `agent_runtime`, service layer, sidecar, Django Ninja và GraphRAG chưa tồn tại trong source hiện tại.

## 1. AS-IS module map

| App | AS-IS responsibility | Verified seam |
|---|---|---|
| `crm` | Request, Lead, Contact, Company, Deal, Product, Payment, email | `crm/models/`, Admin workflows |
| `tasks` | Task, Project, Memo, Resolution, stages | `tasks/models/` |
| `massmail` | MailingOut, accounts, recipient queue, unsubscribe | `massmail/models/`, `massmail/utils/sendmassmail.py` |
| `analytics` | Proxy report models | `analytics/models.py` |
| `chat` | Generic internal messages | `chat/models.py` |
| `quality` | Transaction-quality signal/event | `quality/models/transaction_quality.py` |
| `help` | Pages and group/language/draft-aware paragraphs | `help/models.py:22` |
| `voip` | Zadarma callback and call-end webhook | `voip/views/voipwebhook.py` |
| `common` | shared bases, file relation, user/department behavior | `common/models.py` |
| `settings` | mail/blacklist/system settings | `settings/models.py` |
| `webcrm` | settings, URLs, WSGI | `webcrm/` |

### Important model facts

- `Base1` carries department and validates owner/department consistency; it is **not** a universal authorization filter. Authorization today is in request/admin logic such as `crm/utils/clarify_permission.py:6`.
- `Base2` is independent from `Base`, not `Base2(Base)`.
- `Task` inherits `TaskBase`, not `Base1`; do not assume `Task.department_id`. Task access/assignment target must be derived from owner, co-owner, responsible, project and existing permission rules.
- Current Request matching is heuristic email/phone/name/company matching and can set `verification_required`; it is not semantic-vector merge: `crm/models/request.py:172`.
- Current Deal behavior is Admin-driven. Closing success and marking payment receipt are separate business facts; a stage transition must never infer a received payment.

## 2. TARGET component map

| Component | Deployment boundary | Status | Purpose |
|---|---|---|---|
| Django control-plane app | CRM process | TARGET | AgentRun, proposal, deterministic policy, audit, execution ledger |
| Domain services | CRM process | TARGET | Extract tested business operations from Admin paths; used by Admin and agents |
| LLM sidecar | separate service | TARGET | LangGraph execution, Gemini calls, structured proposal; no CRM DB/ORM |
| PostgreSQL + pgvector | separate migration project | TARGET | CRM target DB, audit and local retrieval |
| Index worker | background queue | TARGET | approved corpus indexing only |

## 3. Target records and relations

```mermaid
erDiagram
    AGENT_RUN ||--o{ ACTION_PROPOSAL : has
    AGENT_RUN ||--o{ POLICY_DECISION : has
    AGENT_RUN ||--o{ TOOL_INVOCATION : records
    AGENT_RUN ||--o| HANDOFF_CASE : may_create
    ACTION_PROPOSAL ||--o| TOOL_INVOCATION : claims
    AGENT_RELEASE ||--o{ AGENT_RUN : pins
    KNOWLEDGE_INDEX_RUN ||--o{ KNOWLEDGE_CHUNK : builds
    KNOWLEDGE_CHUNK ||--o{ KNOWLEDGE_ENTITY : supports
    KNOWLEDGE_ENTITY ||--o{ KNOWLEDGE_RELATION : source
    KNOWLEDGE_ENTITY ||--o{ KNOWLEDGE_RELATION : target
```

These are target records. Required constraints:

- proposal and execution ledger unique on `(run_id, tool_call_id)`;
- authenticated actor and authorization scope stored server-side;
- source revision/index run/access labels in knowledge evidence;
- one active index pointer per retrieval scope;
- append-only audit for executed/blocked/ambiguous effects.

## 4. Target contracts

### 4.1 Sidecar read/proposal contract

Django sends server-derived actor scope, allowed tools, release version, deadline and sanitized context. The sidecar returns one of:

- read result with source evidence;
- draft/proposal with strict DTO;
- handoff request;
- failure without side effect.

Django independently loads target records, authorizes, checks policy, claims execution and calls a domain service. No sidecar request can nominate a user, department, record type, risk tier or permission by payload.

### 4.2 API status

The following are **TARGET contracts**, not routes currently served by `webcrm/urls.py`:

| Contract | Caller | Effect |
|---|---|---|
| inbound event acceptance | authenticated webhook/UI | durable run creation/idempotency result |
| sidecar context/proposal | sidecar | read/proposal only |
| proposal approval/rejection | authorized staff | atomic claim or recorded rejection |
| knowledge reindex/promotion | administrator | staged index lifecycle |
| internal draft retrieval | authorized staff | read-only draft/citation response |

Django Ninja adoption is optional implementation detail; public API versioning, authentication and schemas are mandatory before exposing routes.

## 5. AS-IS and TARGET flows

### 5.1 Request intake

**AS-IS:** web/email flows create Request and Admin code resolves contacts/leads/deals. 

**TARGET:** an inbound event is idempotently accepted; sidecar may produce a dedup proposal. Existing heuristic matching stays authoritative until a separately evaluated vector-assisted candidate ranking exists. Attaching, converting or merging requires operator approval in initial phases and a locked “no existing Deal from this Request” check.

### 5.2 Deal update

**AS-IS:** DealAdmin updates stage, workflow and related state.

**TARGET:** domain service extraction must match Admin regression behavior first. Non-terminal stage update begins approval-only. Won/lost always requires approval and immutable evidence; payment receipt remains an explicit payment operation, never a side effect inferred from proposal/stage.

### 5.3 Tasks

**AS-IS:** active subtasks block close; all completed assigned subtasks can auto-close parent.

**TARGET:** memo decomposition returns draft items. Authorized manager review is required before creation. Create request includes source Memo/revision, derived authority, deterministic idempotency key and accepted priority mapping (`LOW`, `MIDDLE`, `HIGH` unless a migration adds more).

### 5.4 Massmail

**AS-IS:** `MailingOut`, `MassContact`, `EmlAccountsQueue` and sender thread manage delivery. Unsubscribe sets recipient and MassContact `massmail=False`.

**TARGET:** AI may propose segment/copy only. Approval snapshot must freeze rendered content, recipient count, suppression result, owner/account and unsubscribe link. Dispatch remains existing workflow until a separately tested outbox/queue migration exists.

### 5.5 VoIP

**AS-IS:** signed Zadarma call-end webhook looks up CRM objects and appends Deal workflow text; recording event is ignored.

**TARGET Phase 3B:** signature verification → idempotent provider-event record → durable enqueue → redacted recording reference/transcript draft → authorized human approval for Request/Deal mutation. Screen pop, STT and WebSocket are not current features and carry measured SLO targets only after instrumentation.

### 5.6 Knowledge indexing

**TARGET:** build staging scope from source manifest; validate source access/schema/count/vector/golden queries; conditionally promote one active pointer. Local retrieval plus limited graph traversal only. Missing or revoked source access fails closed.

## 6. Phase gates

| Phase | Gate |
|---|---|
| PostgreSQL migration | backup/restore rehearsal, row/checksum verification, rollback path |
| Service extraction | current Admin regression tests and behavior comparison |
| Read-only sidecar | ACL denial, citation, redaction, provider failure tests |
| Approval | atomic concurrent resume, audit and draft-vs-send tests |
| Bounded automation | per-tool idempotency/rollback and owner approval |

## References

- [Master specification](multi_agent_crm_upgrade_specification.md)
- [Use cases](personas_and_use_cases.md)
- [Capabilities](agents/README.md)
