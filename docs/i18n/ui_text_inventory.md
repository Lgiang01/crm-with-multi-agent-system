# Bảng Kê Chi Tiết Văn Bản Giao Diện (UI Text Inventory EN → VI)

- **Tổng số tệp chứa UI text**: 202
- **Tổng số chuỗi UI trích xuất**: 2750

## Thống Kê Theo Loại Phần Tử (By Element Type)

| Loại phần tử | Số lượng |
|--------------|----------|
| `gettext` | 1153 |
| `trans_tag` | 670 |
| `verbose_name` | 506 |
| `help_text` | 134 |
| `title_attr` | 94 |
| `verbose_name_plural` | 69 |
| `aria_label` | 58 |
| `heading` | 20 |
| `button_text` | 16 |
| `label` | 15 |
| `placeholder` | 11 |
| `js_alert` | 4 |

---

## Danh Mục Chi Tiết Từng Tệp

### `agent_runtime/admin.py`
*Phân loại: Django ModelAdmin & Site Config* — **3 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 275 | `gettext` | Promote selected run to ACTIVE (CAS) |
| 309 | `gettext` | Run Staging Validation Gate |
| 334 | `gettext` | Rollback active pointer to this run |

### `agent_runtime/models/action_proposal.py`
*Phân loại: Django Models (verbose_name & help_text)* — **54 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 23 | `gettext` | Proposal ID |
| 29 | `gettext` | Agent Run |
| 33 | `gettext` | Tool Call ID |
| 34 | `gettext` | Unique tool call identifier from sidecar/graph execution. |
| 39 | `gettext` | Action Key |
| 40 | `gettext` | Static action registry key, e.g. crm.convert_request. |
| 47 | `gettext` | Risk Tier |
| 52 | `gettext` | Sanitized Input |
| 53 | `gettext` | Input parameters validated and cleaned server-side. |
| 58 | `gettext` | Evidence Revision IDs |
| 59 | `gettext` | Revision hashes/tokens providing provenance justification. |
| 66 | `gettext` | Status |
| 73 | `gettext` | Target Content Type |
| 79 | `gettext` | Target Object ID |
| 86 | `gettext` | Target Revision |
| 94 | `gettext` | Approved By |
| 102 | `gettext` | Claimed By |
| 107 | `gettext` | Claimed At |
| 115 | `gettext` | Rejected By |
| 119 | `gettext` | Revision |
| 124 | `gettext` | Rejection Reason |
| 129 | `gettext` | Reconciliation Note |
| 134 | `gettext` | Expires At |
| 139 | `gettext` | Created At |
| 144 | `gettext` | Resolved At |
| 148 | `gettext` | Action Proposal |
| 149 | `gettext` | Action Proposals |

### `agent_runtime/models/agent_release.py`
*Phân loại: Django Models (verbose_name & help_text)* — **44 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 15 | `gettext` | Release ID |
| 19 | `gettext` | Release Name |
| 25 | `gettext` | Version |
| 26 | `gettext` | Unique semantic version tag, e.g. v1.0.0 or 2026.10.02-alpha. |
| 31 | `gettext` | Is Active |
| 32 | `gettext` | Whether this release is the current active target for new runs. |
| 38 | `gettext` | Prompt Hash |
| 39 | `gettext` | SHA-256 hash of system prompts and template bundles. |
| 45 | `gettext` | Provider Hash |
| 46 | `gettext` | SHA-256 hash of LLM model and provider configurations. |
| 52 | `gettext` | Tool Hash |
| 53 | `gettext` | SHA-256 hash of tool schema definitions. |
| 59 | `gettext` | Policy Hash |
| 60 | `gettext` | SHA-256 hash of deterministic policy rules. |
| 65 | `gettext` | Allowed Capabilities |
| 66 | `gettext` | List of enabled capability strings, e.g. ["knowledge", "operations", "sales"]. |
| 66 | `help_text` | List of enabled capability strings, e.g. [ |
| 71 | `gettext` | Egress Allowlist |
| 72 | `gettext` | List of permitted external egress domains and endpoints. |
| 76 | `gettext` | Created At |
| 81 | `gettext` | Activated At |
| 85 | `gettext` | Agent Release |
| 86 | `gettext` | Agent Releases |

### `agent_runtime/models/agent_run.py`
*Phân loại: Django Models (verbose_name & help_text)* — **52 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 20 | `gettext` | Run ID |
| 26 | `gettext` | Actor |
| 27 | `gettext` | Server-derived authenticated user responsible for this execution. |
| 35 | `gettext` | Department |
| 36 | `gettext` | Server-derived department/group scope of the actor. |
| 43 | `gettext` | Target Content Type |
| 49 | `gettext` | Target Object ID |
| 56 | `gettext` | Target Revision |
| 57 | `gettext` | Revision hash or token of target record when run initiated. |
| 62 | `gettext` | Idempotency Key Hash |
| 63 | `gettext` | SHA-256 hash of the idempotency key. |
| 69 | `gettext` | Context Hash |
| 70 | `gettext` | SHA-256 hash of the sanitized context payload. |
| 77 | `gettext` | Status |
| 85 | `gettext` | Agent Release |
| 90 | `gettext` | Source Channel |
| 97 | `gettext` | Input Event Key |
| 102 | `gettext` | Resolved Scope |
| 106 | `gettext` | Token Budget |
| 110 | `gettext` | Tokens Used |
| 115 | `gettext` | Error Message |
| 120 | `gettext` | Created At |
| 124 | `gettext` | Updated At |
| 129 | `gettext` | Completed At |
| 133 | `gettext` | Agent Run |
| 134 | `gettext` | Agent Runs |

### `agent_runtime/models/bff_session.py`
*Phân loại: Django Models (verbose_name & help_text)* — **36 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 19 | `gettext` | Binding ID |
| 25 | `gettext` | Token Hash (SHA-256) |
| 26 | `gettext` | SHA-256 hash of server-only token. Raw token is never stored. |
| 32 | `gettext` | Actor |
| 33 | `gettext` | Authenticated user for whom this BFF session was bound. |
| 38 | `gettext` | Issuer |
| 43 | `gettext` | Audience |
| 48 | `gettext` | Authorized Party |
| 52 | `gettext` | Session Version |
| 53 | `gettext` | Cryptographic hash of Django session key and actor auth signature. |
| 59 | `gettext` | Anti-Replay Nonce |
| 63 | `gettext` | Revocation Generation |
| 67 | `gettext` | Expires At |
| 72 | `gettext` | Is Revoked |
| 77 | `gettext` | Revoked At |
| 81 | `gettext` | Created At |
| 85 | `gettext` | BFF Session Binding |
| 86 | `gettext` | BFF Session Bindings |

### `agent_runtime/models/enums.py`
*Phân loại: Django Models (verbose_name & help_text)* — **67 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 7 | `gettext` | Received |
| 8 | `gettext` | Routed |
| 9 | `gettext` | Proposed |
| 10 | `gettext` | Policy Checked |
| 11 | `gettext` | Waiting Human |
| 12 | `gettext` | Claimed |
| 13 | `gettext` | Executing |
| 14 | `gettext` | Completed |
| 15 | `gettext` | Blocked |
| 16 | `gettext` | Cancelled |
| 17 | `gettext` | Needs Attention |
| 22 | `gettext` | Proposed |
| 23 | `gettext` | Partially Approved |
| 24 | `gettext` | Approved |
| 25 | `gettext` | Rejected |
| 26 | `gettext` | Executed |
| 27 | `gettext` | Cancelled |
| 28 | `gettext` | Expired |
| 33 | `gettext` | Chief |
| 34 | `gettext` | Record Owner |
| 35 | `gettext` | Admin |
| 40 | `gettext` | Ordinary |
| 41 | `gettext` | Success Stage |
| 42 | `gettext` | Conditional Success Stage |
| 48 | `gettext` | Low |
| 49 | `gettext` | Medium |
| 50 | `gettext` | High |
| 51 | `gettext` | Critical |
| 56 | `gettext` | Blocked |
| 57 | `gettext` | Require Approval |
| 58 | `gettext` | Allow Bounded |
| 59 | `gettext` | Needs Attention |
| 64 | `gettext` | Claimed |
| 65 | `gettext` | Completed |
| 66 | `gettext` | Failed |
| 67 | `gettext` | Needs Attention |
| 72 | `gettext` | Pending |
| 73 | `gettext` | Leased |
| 74 | `gettext` | Processed |
| 75 | `gettext` | Failed |
| 76 | `gettext` | Dead Letter |
| 81 | `gettext` | Pending |
| 82 | `gettext` | Assigned |
| 83 | `gettext` | Resolved |
| 84 | `gettext` | Dismissed |
| 89 | `gettext` | Blue |
| 90 | `gettext` | Green |
| 95 | `gettext` | Building |
| 96 | `gettext` | Validating |
| 97 | `gettext` | Active |
| 98 | `gettext` | Retired |
| 99 | `gettext` | Failed |
| 100 | `gettext` | Rollback |
| 105 | `gettext` | Product |
| 106 | `gettext` | Policy |
| 107 | `gettext` | SLA |
| 108 | `gettext` | Requirement |
| 109 | `gettext` | Feature |
| 114 | `gettext` | Compatible With |
| 115 | `gettext` | Requires |
| 116 | `gettext` | Governed By |
| 117 | `gettext` | Supersedes |
| 118 | `gettext` | Part Of |
| 129 | `gettext` | Shadow |
| 130 | `gettext` | Draft |
| 131 | `gettext` | Approval |
| 132 | `gettext` | Bounded Auto |

### `agent_runtime/models/graphrag.py`
*Phân loại: Django Models (verbose_name & help_text)* — **75 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 21 | `gettext` | Compatible Vector Field |
| 91 | `gettext` | Chunk ID |
| 97 | `gettext` | Knowledge Index Run |
| 101 | `gettext` | Source Model |
| 105 | `gettext` | Source ID |
| 110 | `gettext` | Source Revision |
| 114 | `gettext` | Chunk Index |
| 117 | `gettext` | Text Content |
| 121 | `gettext` | Token Count |
| 127 | `gettext` | Embedding |
| 132 | `gettext` | Allowed Groups |
| 133 | `gettext` | List of group IDs allowed to access this chunk. |
| 137 | `gettext` | Is Public |
| 141 | `gettext` | Is Draft |
| 145 | `gettext` | Is Unverified |
| 150 | `gettext` | Created At |
| 154 | `gettext` | GraphRAG Chunk |
| 155 | `gettext` | GraphRAG Chunks |
| 185 | `gettext` | Entity ID |
| 191 | `gettext` | Knowledge Index Run |
| 195 | `gettext` | Name |
| 199 | `gettext` | Canonical Slug |
| 204 | `gettext` | Entity Type |
| 209 | `gettext` | Description |
| 213 | `gettext` | Created At |
| 217 | `gettext` | GraphRAG Entity |
| 218 | `gettext` | GraphRAG Entities |
| 238 | `gettext` | Relation ID |
| 244 | `gettext` | Knowledge Index Run |
| 250 | `gettext` | Source Entity |
| 256 | `gettext` | Target Entity |
| 261 | `gettext` | Relation Type |
| 265 | `gettext` | Weight |
| 269 | `gettext` | Confidence |
| 275 | `gettext` | Evidence Chunks |
| 279 | `gettext` | Created At |
| 283 | `gettext` | GraphRAG Relation |
| 284 | `gettext` | GraphRAG Relations |

### `agent_runtime/models/handoff_case.py`
*Phân loại: Django Models (verbose_name & help_text)* — **32 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 18 | `gettext` | Case ID |
| 24 | `gettext` | Agent Run |
| 30 | `gettext` | Case Number |
| 31 | `gettext` | Human-readable or ticket-aligned case tracking identifier. |
| 38 | `gettext` | Status |
| 43 | `gettext` | Reason Code |
| 44 | `gettext` | Standardized reason code, e.g. POLICY_BLOCK, UNCERTAIN_EVIDENCE, USER_REQUEST. |
| 49 | `gettext` | Summary |
| 50 | `gettext` | Summary of conversation and reason for escalation. |
| 58 | `gettext` | Assigned Agent |
| 59 | `gettext` | Human operator or specialist assigned to manage the handoff. |
| 64 | `gettext` | Channel |
| 69 | `gettext` | Created At |
| 74 | `gettext` | Resolved At |
| 78 | `gettext` | Handoff Case |
| 79 | `gettext` | Handoff Cases |

### `agent_runtime/models/knowledge_index.py`
*Phân loại: Django Models (verbose_name & help_text)* — **48 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 17 | `gettext` | Index Run ID |
| 23 | `gettext` | Slot |
| 28 | `gettext` | Embedding Model Name |
| 32 | `gettext` | Dimensions |
| 38 | `gettext` | Scope |
| 43 | `gettext` | Distance Metric |
| 50 | `gettext` | Status |
| 55 | `gettext` | Source Manifest |
| 56 | `gettext` | Metadata of indexed documents, source models, and revisions. |
| 61 | `gettext` | Validation Evidence |
| 62 | `gettext` | Benchmark evaluation and retrieval sanity check evidence. |
| 67 | `gettext` | Created At |
| 72 | `gettext` | Completed At |
| 76 | `gettext` | Knowledge Index Run |
| 77 | `gettext` | Knowledge Index Runs |
| 102 | `gettext` | Scope |
| 103 | `gettext` | Partition scope for the active pointer, e.g. "global", "crm", or "knowledge". |
| 103 | `help_text` | Partition scope for the active pointer, e.g. |
| 109 | `gettext` | Active Index Run |
| 114 | `gettext` | Version Token |
| 115 | `gettext` | Opaque version token used for optimistic concurrency / Compare-And-Swap (CAS) locking. |
| 119 | `gettext` | Sequential Version |
| 123 | `gettext` | Updated At |
| 127 | `gettext` | Knowledge Active Pointer |
| 128 | `gettext` | Knowledge Active Pointers |

### `agent_runtime/models/outbox_event.py`
*Phân loại: Django Models (verbose_name & help_text)* — **46 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 18 | `gettext` | Event ID |
| 23 | `gettext` | Business Key |
| 24 | `gettext` | Correlation key tying event to business entity or run. |
| 29 | `gettext` | Event Type |
| 30 | `gettext` | Canonical event type, e.g. agent_run.created, proposal.approved. |
| 35 | `gettext` | Schema Version |
| 40 | `gettext` | Producer |
| 44 | `gettext` | Payload |
| 50 | `gettext` | Payload Hash |
| 55 | `gettext` | Redaction Class |
| 56 | `gettext` | Classification determining PII redaction policy. |
| 63 | `gettext` | Status |
| 70 | `gettext` | Lease Token |
| 71 | `gettext` | Worker lease token for safe concurrent dispatch. |
| 76 | `gettext` | Lease Expires At |
| 80 | `gettext` | Retry Count |
| 85 | `gettext` | Available At |
| 86 | `gettext` | Timestamp when event is eligible for dispatch / backoff retry. |
| 91 | `gettext` | Created At |
| 96 | `gettext` | Processed At |
| 101 | `gettext` | Error Log |
| 105 | `gettext` | Outbox Event |
| 106 | `gettext` | Outbox Events |

### `agent_runtime/models/policy_decision.py`
*Phân loại: Django Models (verbose_name & help_text)* — **28 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 32 | `gettext` | Decision ID |
| 38 | `gettext` | Agent Run |
| 46 | `gettext` | Action Proposal |
| 52 | `gettext` | Verdict |
| 57 | `gettext` | Reason Code |
| 62 | `gettext` | Policy Version |
| 68 | `gettext` | Scope Hash |
| 69 | `gettext` | SHA-256 hash of server-derived authorization scope. |
| 75 | `gettext` | Evidence Hash |
| 81 | `gettext` | Evaluator Version |
| 86 | `gettext` | Violation Details |
| 91 | `gettext` | Decided At |
| 97 | `gettext` | Policy Decision |
| 98 | `gettext` | Policy Decisions |

### `agent_runtime/models/proposal_approval.py`
*Phân loại: Django Models (verbose_name & help_text)* — **20 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 15 | `gettext` | Approved |
| 16 | `gettext` | Rejected |
| 23 | `gettext` | Approval ID |
| 29 | `gettext` | Action Proposal |
| 35 | `gettext` | Approver |
| 40 | `gettext` | Approval Role |
| 46 | `gettext` | Decision |
| 51 | `gettext` | Note |
| 56 | `gettext` | Created At |
| 60 | `gettext` | Proposal Approval |
| 61 | `gettext` | Proposal Approvals |

### `agent_runtime/models/tool_invocation.py`
*Phân loại: Django Models (verbose_name & help_text)* — **40 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 17 | `gettext` | Invocation ID |
| 23 | `gettext` | Agent Run |
| 29 | `gettext` | Action Proposal |
| 33 | `gettext` | Tool Call ID |
| 34 | `gettext` | Copied from proposal to enforce idempotency constraint. |
| 41 | `gettext` | Claim Token |
| 42 | `gettext` | Unique token securing row-level execution lease. |
| 47 | `gettext` | Claim Expires At |
| 52 | `gettext` | Command Name |
| 53 | `gettext` | Underlying domain service command, e.g. convert_request. |
| 60 | `gettext` | Ledger Status |
| 66 | `gettext` | Result Payload Hash |
| 67 | `gettext` | SHA-256 hash of canonical domain service result payload. |
| 72 | `gettext` | Result Payload |
| 77 | `gettext` | Error Message |
| 85 | `gettext` | Outbox Event |
| 90 | `gettext` | Created At |
| 95 | `gettext` | Completed At |
| 99 | `gettext` | Tool Invocation |
| 100 | `gettext` | Tool Invocations |

### `agent_runtime/templates/admin/agent_runtime/actionproposal/components/action_buttons.html`
*Phân loại: Governance Cockpit (ActionProposal)* — **8 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 4 | `heading` | Governance Decision Controls |
| 27 | `label` | Reconciliation Resolution (Required) |
| 36 | `label` | Audit Evidence Note (Minimum 10 characters required) |
| 43 | `placeholder` | Document CRM verification, correlation IDs, and justification (min 10 chars)... |
| 60 | `heading` | Approve &amp; Execute Proposal |
| 76 | `heading` | Reject Proposal (Zero Domain Mutation) |
| 84 | `label` | Rejection Reason (Minimum 10 characters required) |
| 91 | `placeholder` | Provide explicit audit reason for rejecting this proposal (min 10 chars)... |

### `agent_runtime/templates/admin/agent_runtime/actionproposal/components/audit_timeline.html`
*Phân loại: Governance Cockpit (ActionProposal)* — **2 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 4 | `heading` | Immutable Audit Timeline |
| 9 | `aria_label` | Proposal lifecycle events |

### `agent_runtime/templates/admin/agent_runtime/actionproposal/components/diff_viewer.html`
*Phân loại: Governance Cockpit (ActionProposal)* — **4 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 4 | `heading` | State Diff Inspection (Before vs. Proposed) |
| 20 | `aria_label` | Field-level state comparison |
| 42 | `aria_label` | Redacted field value |
| 58 | `aria_label` | Redacted field value |

### `agent_runtime/templates/admin/agent_runtime/actionproposal/detail.html`
*Phân loại: Governance Cockpit (ActionProposal)* — **1 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 576 | `heading` | Proposal Metadata &amp; Policy Contract |

### `agent_runtime/templates/admin/agent_runtime/actionproposal/queue.html`
*Phân loại: Governance Cockpit (ActionProposal)* — **7 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 487 | `aria_label` | Proposal queue filter tabs |
| 533 | `label` | Search: |
| 538 | `placeholder` | Search Proposal ID, Run ID, Action Key... |
| 541 | `label` | Risk Tier: |
| 550 | `button_text` | Apply Filter |
| 557 | `aria_label` | Action Proposals Governance Queue |
| 651 | `aria_label` | Proposal queue pagination |

### `agent_runtime/templates/admin/knowledge/dashboard.html`
*Phân loại: Knowledge Cockpit (GraphRAG)* — **51 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 392 | `trans_tag` | GraphRAG-lite Knowledge Cockpit |
| 394 | `trans_tag` | Zero-downtime Blue/Green Index Promotion &middot; Staging Validation Gates &middot; Sub-second Rollback |
| 407 | `trans_tag` | Emergency Rollback (< 100ms) |
| 414 | `trans_tag` | Rollback Unavailable |
| 422 | `aria_label` | GraphRAG Control Plane Navigation |
| 423 | `trans_tag` | GraphRAG Registry: |
| 425 | `trans_tag` | Index Runs |
| 428 | `trans_tag` | Active Pointers |
| 431 | `trans_tag` | Knowledge Chunks |
| 434 | `trans_tag` | Ontology Entities |
| 437 | `trans_tag` | Graph Relations |
| 440 | `trans_tag` | Outbox Invalidation Ledger |
| 451 | `trans_tag` | ACTIVE SLOT |
| 473 | `trans_tag` | Run ID: |
| 474 | `trans_tag` | Model: |
| 475 | `trans_tag` | Pointer Version: |
| 476 | `trans_tag` | Promoted At: |
| 484 | `trans_tag` | View Validation Report |
| 489 | `trans_tag` | No active knowledge index pointer initialized. |
| 499 | `trans_tag` | STAGING CANDIDATE SLOT |
| 525 | `trans_tag` | Run ID: |
| 526 | `trans_tag` | Slot: |
| 527 | `trans_tag` | Validation Gate: |
| 536 | `trans_tag` | Created At: |
| 549 | `trans_tag` | CAS Promote to Active |
| 552 | `title_attr` | Only Validated runs can be promoted |
| 556 | `trans_tag` | CAS Promote to Active |
| 565 | `trans_tag` | Audit Report |
| 570 | `trans_tag` | No staging index generation currently building or validating. |
| 581 | `trans_tag` | Live Hybrid Retrieval & Zero-ACL Sandbox |
| 584 | `trans_tag` | Test 4-step retrieval (Pre-retrieval ACL Filter &rarr; Vector Search &rarr; 1-2 Hop CTE &rarr; Canonical Hash Post-Ve... |
| 587 | `trans_tag` | Actor: |
| 598 | `trans_tag` | Nhập câu hỏi kiểm thử truy xuất (VD: CloudCRM Pro, chiết khấu, SLA, hoặc câu hỏi ngoài phạm vi)... |
| 598 | `placeholder` | {% trans |
| 599 | `aria_label` | Test Knowledge Query |
| 602 | `trans_tag` | Execute Hybrid Retrieval |
| 615 | `trans_tag` | Status: |
| 628 | `trans_tag` | Latency: |
| 629 | `trans_tag` | Subgraph: |
| 630 | `trans_tag` | Citations: |
| 646 | `trans_tag` | Fail-Closed Enforced: Zero verified citations matched under current actor ACL or canonical hash check. Hallucination ... |
| 656 | `trans_tag` | Index Generation History |
| 666 | `trans_tag` | Tìm theo Model, Slot, Status... |
| 666 | `placeholder` | {% trans |
| 667 | `aria_label` | Filter Index Runs |
| 670 | `trans_tag` | All Slots |
| 675 | `trans_tag` | Filter |
| 679 | `trans_tag` | Reset |
| 689 | `trans_tag` | Run ID |
| 696 | `trans_tag` | Created At |
| 720 | `trans_tag` | No index runs recorded. |

### `agent_runtime/templates/admin/knowledge/validation_report.html`
*Phân loại: Knowledge Cockpit (GraphRAG)* — **3 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 148 | `trans_tag` | Staging Validation Gate Report |
| 156 | `trans_tag` | Back to Cockpit |
| 245 | `trans_tag` | Raw Validation Evidence JSON Payload |

### `agent_runtime/templates/agent_runtime/workspace/base.html`
*Phân loại: Workspace (Sales & Operator BFF)* — **2 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 612 | `aria_label` | Axiom CRM Workspace |
| 618 | `aria_label` | Điều hướng chính |

### `agent_runtime/templates/agent_runtime/workspace/components/ambiguous_error.html`
*Phân loại: Workspace (Sales & Operator BFF)* — **3 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 2 | `aria_label` | Lỗi xử lý yêu cầu |
| 8 | `heading` | Đã xảy ra sự cố không xác định |
| 13 | `button_text` | Tải lại an toàn (Safe GET Retry) |

### `agent_runtime/templates/agent_runtime/workspace/components/degraded.html`
*Phân loại: Workspace (Sales & Operator BFF)* — **3 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 2 | `aria_label` | Hệ thống đang hoạt động ở chế độ suy giảm |
| 8 | `heading` | Chế độ vận hành suy giảm (Degraded Mode) |
| 13 | `button_text` | Thử tải lại an toàn (GET) |

### `agent_runtime/templates/agent_runtime/workspace/components/empty.html`
*Phân loại: Workspace (Sales & Operator BFF)* — **1 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 2 | `aria_label` | Không có dữ liệu |

### `agent_runtime/templates/agent_runtime/workspace/components/forbidden.html`
*Phân loại: Workspace (Sales & Operator BFF)* — **1 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 2 | `aria_label` | Quyền truy cập bị từ chối |

### `agent_runtime/templates/agent_runtime/workspace/components/loading_skeleton.html`
*Phân loại: Workspace (Sales & Operator BFF)* — **1 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 2 | `aria_label` | Đang tải dữ liệu... |

### `agent_runtime/templates/agent_runtime/workspace/components/stale.html`
*Phân loại: Workspace (Sales & Operator BFF)* — **3 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 2 | `aria_label` | Dữ liệu phiên bản cũ |
| 8 | `heading` | Phiên bản dữ liệu cũ (Stale Revision) |
| 13 | `button_text` | Tải lại dữ liệu |

### `agent_runtime/templates/agent_runtime/workspace/components/success.html`
*Phân loại: Workspace (Sales & Operator BFF)* — **2 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 2 | `aria_label` | Dữ liệu sẵn sàng |
| 8 | `heading` | Dữ liệu sẵn sàng (Scope: ) |

### `agent_runtime/templates/agent_runtime/workspace/components/unavailable.html`
*Phân loại: Workspace (Sales & Operator BFF)* — **1 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 2 | `title_attr` | Tính năng AI đang trong kế hoạch phát hành Phase {{ feature.target_phase\|default: |

### `agent_runtime/templates/agent_runtime/workspace/detail.html`
*Phân loại: Workspace (Sales & Operator BFF)* — **7 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 139 | `heading` | Match Candidates |
| 150 | `heading` | Field-level Diff Viewer |
| 159 | `heading` | Operator Actions |
| 161 | `button_text` | Review match |
| 162 | `button_text` | Draft conversion |
| 163 | `button_text` | Open record |
| 164 | `button_text` | Approve once |

### `agent_runtime/templates/agent_runtime/workspace/operator.html`
*Phân loại: Workspace (Sales & Operator BFF)* — **9 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 49 | `title_attr` | Dự kiến phát hành Phase 08 |
| 53 | `title_attr` | Dự kiến phát hành Phase 09 |
| 57 | `title_attr` | Dự kiến phát hành Phase 10 |
| 79 | `label` | Tìm kiếm Request theo ID, Ticket hoặc Tiêu đề |
| 85 | `placeholder` | Tìm ID (ID123), ticket (ticket:TCK-1) hoặc tiêu đề... |
| 95 | `button_text` | Lọc |
| 176 | `title_attr` | Mở trong Django Admin |
| 189 | `aria_label` | Phân trang |
| 207 | `title_attr` | Hộp thư đến đang trống |

### `agent_runtime/templates/agent_runtime/workspace/sales.html`
*Phân loại: Workspace (Sales & Operator BFF)* — **10 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 50 | `title_attr` | Dự kiến phát hành Phase {{ feat.target_phase }} |
| 67 | `heading` | Phễu Bán Hàng Đa Tiền Tệ (Pipeline Funnel) |
| 76 | `title_attr` | {{ stage.stage\|default:stage.stage_name }}: {{ stage.count }} deals |
| 131 | `label` | Tìm kiếm Deals theo ID, Ticket hoặc Tên |
| 137 | `placeholder` | Tìm ID (ID123), ticket (ticket:TCK-1) hoặc tên deal... |
| 145 | `label` | Lọc theo Giai đoạn |
| 178 | `button_text` | Lọc |
| 258 | `title_attr` | Mở trong Django Admin |
| 271 | `aria_label` | Phân trang |
| 289 | `title_attr` | Không tìm thấy Deals nào |

### `analytics/models.py`
*Phân loại: Django Models (verbose_name & help_text)* — **36 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 15 | `gettext` | IncomeStat Snapshot |
| 16 | `gettext` | IncomeStat Snapshots |
| 28 | `gettext` | Sales Report |
| 29 | `gettext` | Sales Report |
| 36 | `gettext` | Request Summary |
| 37 | `gettext` | Requests Summary |
| 44 | `gettext` | Lead source Summary |
| 45 | `gettext` | Lead source Summary |
| 52 | `gettext` | Closing reason Summary |
| 53 | `gettext` | Closing reason Summary |
| 60 | `gettext` | Deal Summary |
| 61 | `gettext` | Deal Summary |
| 68 | `gettext` | Income Summary |
| 69 | `gettext` | Income Summary |
| 76 | `gettext` | Sales funnel |
| 77 | `gettext` | Sales funnel |
| 84 | `gettext` | Conversion Summary |
| 85 | `gettext` | Conversion Summary |

### `analytics/site/anlmodeladmin.py`
*Phân loại: Django ModelAdmin & Site Config* — **2 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 106 | `gettext` | Payments |
| 112 | `gettext` | Payment date |

### `analytics/site/closingreasonstatadmin.py`
*Phân loại: Django ModelAdmin & Site Config* — **2 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 15 | `gettext` | Products |
| 63 | `gettext` | Closing reason over month |

### `analytics/site/conversionadmin.py`
*Phân loại: Django ModelAdmin & Site Config* — **8 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 13 | `gettext` | Conversion of requests into successful deals (for the last 365 days) |
| 41 | `gettext` | Conversion of primary requests |
| 43 | `gettext` | Conversion |
| 45 | `gettext` | Total requests |
| 46 | `gettext` | Total primary requests |
| 59 | `gettext` | Conversion |
| 60 | `gettext` | Total requests |
| 103 | `gettext` | Total primary requests |

### `analytics/site/dealstatadmin.py`
*Phân loại: Django ModelAdmin & Site Config* — **9 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 17 | `gettext` | Deal Summary for last 365 days |
| 44 | `gettext` | Total deals |
| 45 | `gettext` | Relevant deals |
| 46 | `gettext` | Closed successfully (primary) |
| 47 | `gettext` | Average days to close successfully (primary) |
| 49 | `gettext` | Total deals |
| 60 | `gettext` | Irrelevant deals |
| 69 | `gettext` | Relevant deals |
| 78 | `gettext` | Won deals |

### `analytics/site/incomestatadmin.py`
*Phân loại: Django ModelAdmin & Site Config* — **16 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 48 | `gettext` | Income Summary |
| 135 | `gettext` | The snapshot has been saved successfully. |
| 188 | `gettext` | Income monthly in the previous period |
| 193 | `gettext` | Payments received |
| 207 | `gettext` | Amount |
| 208 | `gettext` | Order |
| 229 | `gettext` | Total amount |
| 239 | `gettext` | Guaranteed income |
| 246 | `gettext` | High probability income |
| 253 | `gettext` | Low probability income |
| 295 | `gettext` | Income averaged over the year ({}). |
| 307 | `gettext` | Total won deals |
| 308 | `gettext` | Average won deals a month |
| 309 | `gettext` | Average income amount a month |
| 405 | `gettext` | Order |
| 451 | `gettext` | Total amount |

### `analytics/site/leadsourcestatadmin.py`
*Phân loại: Django ModelAdmin & Site Config* — **9 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 16 | `gettext` | Request source statistics |
| 17 | `gettext` | Number of requests for each source |
| 18 | `gettext` | Requests over country |
| 19 | `gettext` | for all period |
| 20 | `gettext` | for last 365 days |
| 21 | `gettext` | conversion |
| 22 | `gettext` | Total requests |
| 23 | `gettext` | Not specified |
| 118 | `gettext` | Relevant requests over month |

### `analytics/site/outputstatadmin.py`
*Phân loại: Django ModelAdmin & Site Config* — **13 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 39 | `gettext` | Payment date |
| 40 | `gettext` | pcs |
| 45 | `gettext` | Country |
| 49 | `gettext` | All |
| 77 | `gettext` | All |
| 107 | `gettext` | Owner |
| 112 | `gettext` | All |
| 122 | `gettext` | All |
| 170 | `gettext` | Product |
| 200 | `gettext` | Sold products summary (by date of payment receipt) |
| 288 | `gettext` | Sold products |
| 294 | `gettext` | Price |
| 319 | `gettext` | Total amount |

### `analytics/site/requeststatadmin.py`
*Phân loại: Django ModelAdmin & Site Config* — **11 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 19 | `gettext` | Request source statistics |
| 20 | `gettext` | Number of requests for each source |
| 21 | `gettext` | Requests over country |
| 22 | `gettext` | for all period |
| 23 | `gettext` | for last 365 days |
| 24 | `gettext` | conversion |
| 25 | `gettext` | Total requests |
| 26 | `gettext` | Not specified |
| 54 | `gettext` | Request Summary for last 365 days |
| 98 | `gettext` | average monthly value |
| 99 | `gettext` | Requests by month |

### `analytics/site/salesfunnelsadmin.py`
*Phân loại: Django ModelAdmin & Site Config* — **1 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 38 | `gettext` | Total closed deals |

### `analytics/templates/admin/analytics/closingreasonstat/closingreasons_summary_change_list.html`
*Phân loại: Django Admin Templates* — **3 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 4 | `trans_tag` | Statistics on the Closing reason of deals for all the time |
| 12 | `trans_tag` | total requests |
| 18 | `trans_tag` | Requests over country |

### `analytics/templates/admin/analytics/incomestat/change_list_object_tools.html`
*Phân loại: Django Admin Templates* — **3 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 9 | `trans_tag` | Switch currency |
| 9 | `title_attr` | {% translate |
| 19 | `trans_tag` | Save snapshot |

### `analytics/templates/admin/analytics/outputstat/change_list_object_tools.html`
*Phân loại: Django Admin Templates* — **2 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 9 | `trans_tag` | Switch currency |
| 9 | `title_attr` | {% translate |

### `analytics/templates/admin/analytics/salesfunnel/sales_funnel_change_list.html`
*Phân loại: Django Admin Templates* — **2 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 4 | `trans_tag` | Sales funnel for last 365 days |
| 60 | `trans_tag` | Number of deals closed/lost at each stage. |

### `analytics/templates/analytics/notice.html`
*Phân loại: Analytics App Templates* — **1 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 2 | `trans_tag` | Note! The calculations use data for the whole year. But the charts begin on the first of the next month. |

### `chat/forms/chatmessageform.py`
*Phân loại: Django Forms (labels & error_messages)* — **2 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 29 | `gettext` | Please write a message |
| 35 | `gettext` | Please select at least one recipient |

### `chat/models.py`
*Phân loại: Django Models (verbose_name & help_text)* — **16 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 15 | `gettext` | message |
| 16 | `gettext` | messages |
| 24 | `gettext` | Message |
| 28 | `gettext` | Owner |
| 34 | `gettext` | answer to |
| 42 | `gettext` | recipients |
| 47 | `gettext` | to |
| 52 | `gettext` | Creation date |

### `chat/site/chatmessageadmin.py`
*Phân loại: Django ModelAdmin & Site Config* — **8 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 51 | `gettext` | recipients |
| 52 | `gettext` | Error: the file is missing. |
| 54 | `gettext` | task operator |
| 55 | `gettext` | You received a message regarding - |
| 127 | `gettext` | Additional information |
| 140 | `gettext` | Recipients |
| 271 | `gettext` | reply |
| 285 | `gettext` | Reply to |

### `chat/templates/admin/chat/chatmessage/submit_line.html`
*Phân loại: Django Admin Templates* — **2 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 7 | `trans_tag` | Close |
| 11 | `trans_tag` | Delete |

### `chat/templates/chat/chatmessage_email.html`
*Phân loại: Chat App Templates* — **2 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 6 | `heading` | : " |
| 7 | `trans_tag` | View in CRM |

### `chat/templates/chat_buttons.html`
*Phân loại: Chat App Templates* — **6 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 3 | `trans_tag` | Add chat message |
| 3 | `title_attr` | {% translate |
| 8 | `trans_tag` | There are unread messages |
| 8 | `title_attr` | {% translate |
| 12 | `trans_tag` | View chat messages |
| 12 | `title_attr` | {% translate |

### `common/admin.py`
*Phân loại: Django ModelAdmin & Site Config* — **2 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 231 | `gettext` | staff |
| 237 | `gettext` | superuser |

### `common/forms/userprofileform.py`
*Phân loại: Django Forms (labels & error_messages)* — **1 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 25 | `gettext` | Image file size exceeds 5MB limit |

### `common/models.py`
*Phân loại: Django Models (verbose_name & help_text)* — **81 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 23 | `gettext` | Creation date |
| 27 | `gettext` | Update date |
| 31 | `gettext` | Owner |
| 37 | `gettext` | Modified By |
| 55 | `gettext` | was added successfully. |
| 56 | `gettext` | Re-adding blocked. |
| 74 | `gettext` | Department |
| 86 | `gettext` | Department and Owner do not match |
| 87 | `gettext` | Department and Owner do not match |
| 92 | `gettext` | Department and Owner do not match |
| 116 | `gettext` | Department |
| 117 | `gettext` | Departments |
| 124 | `gettext` | Default country |
| 131 | `gettext` | Default currency |
| 135 | `gettext` | Works globally |
| 136 | `gettext` | The department operates in foreign markets. |
| 142 | `gettext` | Reminder |
| 143 | `gettext` | Reminders |
| 157 | `gettext` | Subject |
| 158 | `gettext` | Briefly, what is this reminder about? |
| 162 | `gettext` | Description |
| 165 | `gettext` | Reminder date |
| 169 | `gettext` | Active |
| 173 | `gettext` | Send notification email |
| 177 | `gettext` | Creation date |
| 183 | `gettext` | Owner |
| 193 | `gettext` | File |
| 194 | `gettext` | Files |
| 198 | `gettext` | Attached file |
| 204 | `gettext` | Attach to the deal |
| 227 | `gettext` | Stage |
| 228 | `gettext` | Stages |
| 232 | `gettext` | Default |
| 233 | `gettext` | Will be selected by default when creating a new task |
| 249 | `gettext` | User profile |
| 250 | `gettext` | User profiles |
| 301 | `gettext` | Phone |
| 307 | `gettext` | UTC time zone |
| 311 | `gettext` | Activate this time zone |
| 315 | `gettext` | CRM email notifications |
| 316 | `gettext` | Disabling will stop receiving emails from the CRM system. |
| 320 | `gettext` | Field for temporary storage of messages to the user |
| 328 | `gettext` | Avatar |

### `common/site/basemodeladmin.py`
*Phân loại: Django ModelAdmin & Site Config* — **8 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 19 | `gettext` | Tags |
| 20 | `gettext` | Add tags |
| 21 | `gettext` | Creation date |
| 22 | `gettext` | Export selected objects |
| 23 | `gettext` | Next step deadline |
| 84 | `gettext` | Filters may affect search results. |
| 100 | `gettext` | Act |
| 179 | `gettext` | Workflow |

### `common/site/dashboard.py`
*Phân loại: Django ModelAdmin & Site Config* — **2 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 190 | `gettext` | Toàn hệ thống |
| 312 | `gettext` | Toàn hệ thống |

### `common/site/userprofileadmin.py`
*Phân loại: Django ModelAdmin & Site Config* — **5 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 34 | `gettext` | View chat messages |
| 102 | `gettext` | Language |
| 193 | `gettext` | Act |
| 214 | `gettext` | Language |
| 222 | `gettext` | UTC time zone |

### `common/static/common/js/axiom_sales_guidance.js`
*Phân loại: Frontend JavaScript* — **2 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 578 | `js_alert` | Tính năng đề xuất sản phẩm yêu cầu mở từ chi tiết Deal hoặc Request. |
| 607 | `js_alert` | Lỗi kết nối khi lấy đề xuất sản phẩm. |

### `common/templates/admin/common/reminder/submit_line.html`
*Phân loại: Django Admin Templates* — **5 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 4 | `trans_tag` | Save |
| 5 | `trans_tag` | Save and continue editing |
| 5 | `trans_tag` | Save and view |
| 8 | `trans_tag` | Close |
| 12 | `trans_tag` | Delete |

### `common/templates/admin/common/userprofile/change_form_object_tools.html`
*Phân loại: Django Admin Templates* — **1 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 8 | `trans_tag` | View on site |

### `common/templates/admin/common/userprofile/submit_line.html`
*Phân loại: Django Admin Templates* — **5 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 4 | `trans_tag` | Save |
| 5 | `trans_tag` | Save and continue editing |
| 5 | `trans_tag` | Save and view |
| 8 | `trans_tag` | Close |
| 12 | `trans_tag` | Delete |

### `common/templates/common/copy_department.html`
*Phân loại: Common App Templates* — **3 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 23 | `trans_tag` | Please select the department to copy. |
| 30 | `label` | : |
| 40 | `trans_tag` | Submit |

### `common/templates/common/email_notification_base.html`
*Phân loại: Common App Templates* — **3 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 24 | `heading` | &#128206; |
| 28 | `title_attr` | {% translate |
| 30 | `trans_tag` | Error: the file is missing. |

### `common/templates/common/notice_participants_email.html`
*Phân loại: Common App Templates* — **3 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 5 | `heading` | : |
| 6 | `trans_tag` | View in CRM |
| 12 | `trans_tag` | Due date |

### `common/templates/common/reminder_button.html`
*Phân loại: Common App Templates* — **4 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 4 | `trans_tag` | There are reminders |
| 4 | `title_attr` | {% translate |
| 10 | `trans_tag` | Create a reminder |
| 10 | `title_attr` | {% translate |

### `common/templates/common/select_emails.html`
*Phân loại: Common App Templates* — **14 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 31 | `trans_tag` | Delete |
| 31 | `button_text` | delete |
| 32 | `button_text` | do_not_disturb_alt |
| 33 | `trans_tag` | Mark as read |
| 33 | `trans_tag` | Mark as |
| 33 | `title_attr` | {% translate |
| 56 | `trans_tag` | This email is already imported. |
| 56 | `title_attr` | {% translate |
| 73 | `trans_tag` | Delete |
| 73 | `button_text` | delete |
| 74 | `button_text` | do_not_disturb_alt |
| 75 | `trans_tag` | Mark as read |
| 75 | `trans_tag` | Mark as |
| 75 | `title_attr` | {% translate |

### `common/templates/common/user_transfer.html`
*Phân loại: Common App Templates* — **4 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 23 | `trans_tag` | Please select a user and a new department for him. |
| 31 | `label` | : |
| 41 | `label` | : |
| 51 | `trans_tag` | Submit |

### `crm/admin.py`
*Phân loại: Django ModelAdmin & Site Config* — **15 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 101 | `gettext` | Add tags |
| 105 | `gettext` | Contact details |
| 115 | `gettext` | Additional information |
| 128 | `gettext` | Name |
| 158 | `gettext` | Contact info |
| 175 | `gettext` | Add tags |
| 179 | `gettext` | Relations |
| 186 | `gettext` | Additional information |
| 222 | `gettext` | Add tags |
| 236 | `gettext` | Additional information |
| 274 | `gettext` | Add tags |
| 278 | `gettext` | Contact details |
| 289 | `gettext` | Additional information |
| 342 | `gettext` | Relations |
| 351 | `gettext` | Additional information |

### `crm/forms/admin_forms.py`
*Phân loại: Django Forms (labels & error_messages)* — **18 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 25 | `gettext` | A country must be specified. |
| 26 | `gettext` | Marketing currency already exists. |
| 27 | `gettext` | State currency already exists. |
| 28 | `gettext` | Enter a valid alphabetic code. |
| 29 | `gettext` | The currency cannot be both state and marketing. |
| 73 | `gettext` | Not allowed address |
| 93 | `gettext` | City does not match the country |
| 123 | `gettext` | Invalid value |
| 158 | `gettext` | Such an object already exists |
| 183 | `gettext` | Please fill in the field. |
| 191 | `gettext` | To convert, please fill in the fields below. |
| 226 | `gettext` | Specify the deal amount |
| 227 | `gettext` | Specify the deal amount |
| 255 | `gettext` | Contact does not match the company |
| 260 | `gettext` | Select only Contact or only Lead |
| 265 | `gettext` | Select only Company or only Lead |
| 272 | `gettext` | At least one product must be specified. |
| 353 | `gettext` | Such a tag already exists. |

### `crm/forms/contact_form.py`
*Phân loại: Django Forms (labels & error_messages)* — **7 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 13 | `gettext` | Your name |
| 17 | `gettext` | Your E-mail |
| 20 | `gettext` | Subject |
| 24 | `gettext` | Phone number (with country code) |
| 28 | `gettext` | Company name |
| 32 | `gettext` | Message |
| 72 | `gettext` | Sorry, invalid reCAPTCHA. Please try again or send an email. |

### `crm/models/base_contact.py`
*Phân loại: Django Models (verbose_name & help_text)* — **61 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 22 | `gettext` | The name of the contact person (one word). |
| 23 | `gettext` | First name |
| 27 | `gettext` | Middle name |
| 28 | `gettext` | The middle name of the contact person. |
| 32 | `gettext` | The last name of the contact person (one word). |
| 33 | `gettext` | Last name |
| 37 | `gettext` | The title (position) of the contact person. |
| 38 | `gettext` | Title / Position |
| 48 | `gettext` | Sex |
| 52 | `gettext` | Date of Birth |
| 56 | `gettext` | Secondary email |
| 60 | `gettext` | Phone |
| 66 | `gettext` | Mobile phone |
| 70 | `gettext` | City |
| 75 | `gettext` | Company city |
| 76 | `gettext` | Object of City in database |
| 81 | `gettext` | Country |
| 85 | `gettext` | Avatar |
| 136 | `gettext` | Address |
| 142 | `gettext` | Region/State |
| 148 | `gettext` | District/County |
| 153 | `gettext` | Description |
| 157 | `gettext` | Disqualified |
| 163 | `verbose_name` | Email |
| 164 | `gettext` | Use comma to separate Emails. |
| 171 | `gettext` | Lead Source |
| 175 | `gettext` | Mass mailing |
| 176 | `gettext` | Mailing list recipient. |
| 181 | `gettext` | Tags |
| 191 | `gettext` | Last contact date |
| 198 | `gettext` | Assigned to |

### `crm/models/company.py`
*Phân loại: Django Models (verbose_name & help_text)* — **34 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 13 | `gettext` | Company |
| 14 | `gettext` | Companies |
| 21 | `gettext` | Company name |
| 27 | `gettext` | Alternative names |
| 28 | `gettext` | Separate them with commas. |
| 34 | `gettext` | Website |
| 39 | `gettext` | Active |
| 45 | `gettext` | Phone |
| 51 | `gettext` | City name |
| 57 | `gettext` | City |
| 64 | `gettext` | Registration number |
| 65 | `gettext` | Registration number of Company |
| 72 | `gettext` | country |
| 73 | `gettext` | Company Country |
| 80 | `gettext` | Type of company |
| 85 | `gettext` | Industry of company |
| 89 | `gettext` | Logo |

### `crm/models/contact.py`
*Phân loại: Django Models (verbose_name & help_text)* — **6 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 12 | `gettext` | Contact person |
| 13 | `gettext` | Contact persons |
| 19 | `gettext` | Company of contact |

### `crm/models/country.py`
*Phân loại: Django Models (verbose_name & help_text)* — **17 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 6 | `gettext` | has already been assigned to the city |
| 15 | `gettext` | Name |
| 21 | `gettext` | Alternative names |
| 22 | `gettext` | Separate them with commas. |
| 31 | `gettext` | Country |
| 32 | `gettext` | Countries |
| 43 | `gettext` | City |
| 44 | `gettext` | Cities |
| 49 | `gettext` | Country |

### `crm/models/crmemail.py`
*Phân loại: Django Models (verbose_name & help_text)* — **30 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 11 | `gettext` | Email |
| 12 | `gettext` | Emails in CRM |
| 16 | `gettext` | To |
| 17 | `gettext` | You can specify multiple addresses, separated by commas |
| 21 | `gettext` | From |
| 22 | `gettext` | The Email address of sender |
| 26 | `gettext` | You can specify multiple addresses, separated by commas |
| 30 | `gettext` | You can specify multiple addresses, separated by commas |
| 38 | `gettext` | Request a read receipt |
| 39 | `gettext` | Not supported by all mail services. |
| 44 | `gettext` | Deal |
| 49 | `gettext` | Lead |
| 54 | `gettext` | Contact |
| 59 | `gettext` | Company |
| 64 | `gettext` | Request |

### `crm/models/deal.py`
*Phân loại: Django Models (verbose_name & help_text)* — **67 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 13 | `gettext` | Deal |
| 14 | `gettext` | Deals |
| 18 | `gettext` | Name |
| 19 | `gettext` | Deal name |
| 23 | `gettext` | Next step |
| 29 | `gettext` | Step date |
| 30 | `gettext` | Date to which the next step should be taken. |
| 35 | `gettext` | Description |
| 40 | `gettext` | Workflow |
| 46 | `gettext` | Stage |
| 51 | `gettext` | Dates of the stages |
| 52 | `gettext` | Dates of passing the stages |
| 57 | `gettext` | Date of deal closing |
| 62 | `gettext` | Date of won deal closing |
| 70 | `gettext` | Amount |
| 71 | `gettext` | Total deal amount without VAT |
| 78 | `gettext` | Currency |
| 85 | `gettext` | Closing reason |
| 90 | `gettext` | Probability (%) |
| 101 | `gettext` | City |
| 109 | `gettext` | country |
| 110 | `gettext` | Country |
| 117 | `gettext` | Lead |
| 124 | `gettext` | Contact |
| 132 | `gettext` | Request |
| 141 | `gettext` | Company of contact |
| 148 | `gettext` | Partner contact |
| 156 | `gettext` | Relevant |
| 160 | `gettext` | Active |
| 164 | `gettext` | Important |
| 169 | `gettext` | Tags |
| 176 | `gettext` | Remind me. |
| 183 | `gettext` | Co-owner |
| 203 | `gettext` | Next step |

### `crm/models/lead.py`
*Phân loại: Django Models (verbose_name & help_text)* — **23 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 12 | `gettext` | Lead |
| 13 | `gettext` | Leads |
| 17 | `gettext` | Disqualified |
| 21 | `gettext` | Company name |
| 29 | `gettext` | Company phone |
| 33 | `gettext` | Company address |
| 37 | `gettext` | Company email |
| 44 | `gettext` | Type of company |
| 49 | `gettext` | Industry of company |
| 53 | `gettext` | Contact |
| 57 | `gettext` | Company of contact |
| 76 | `gettext` | Disqualified |

### `crm/models/others.py`
*Phân loại: Django Models (verbose_name & help_text)* — **40 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 27 | `gettext` | Type of Clients |
| 28 | `gettext` | Types of Clients |
| 33 | `gettext` | Industry of Clients |
| 34 | `gettext` | Industries of Clients |
| 42 | `gettext` | Second default |
| 43 | `gettext` | Will be selected next after the default stage. |
| 47 | `gettext` | success stage |
| 51 | `gettext` | conditional success stage |
| 52 | `gettext` | For example, receiving the first payment |
| 56 | `gettext` | goods shipped |
| 57 | `gettext` | Have the goods been shipped at this stage already? |
| 63 | `gettext` | Lead Source |
| 64 | `gettext` | Lead Sources |
| 76 | `gettext` | form template name |
| 77 | `gettext` | The name of the html template file if needed. |
| 81 | `gettext` | success page template name |
| 82 | `gettext` | The name of the html template file if needed. |
| 95 | `gettext` | success reason |
| 101 | `gettext` | Closing reason |
| 102 | `gettext` | Closing reasons |

### `crm/models/output.py`
*Phân loại: Django Models (verbose_name & help_text)* — **28 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 10 | `gettext` | Output |
| 11 | `gettext` | Outputs |
| 20 | `gettext` | Product |
| 24 | `gettext` | Quantity |
| 28 | `gettext` | Shipping date |
| 29 | `gettext` | Shipment date as per contract |
| 33 | `gettext` | Planned shipping date |
| 37 | `gettext` | Actual shipping date |
| 38 | `gettext` | Date when the product was shipped |
| 42 | `gettext` | Shipped |
| 43 | `gettext` | Product is shipped |
| 47 | `gettext` | serial number |
| 72 | `gettext` | Shipment |
| 73 | `gettext` | Shipments |

### `crm/models/payment.py`
*Phân loại: Django Models (verbose_name & help_text)* — **68 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 16 | `gettext` | Currency |
| 17 | `gettext` | Currencies |
| 21 | `gettext` | Alphabetic Code for the Representation of Currencies. |
| 26 | `gettext` | Rate to state currency |
| 27 | `gettext` | Exchange rate against the state currency. |
| 32 | `gettext` | Rate to marketing currency |
| 33 | `gettext` | Exchange rate against the state currency. |
| 37 | `gettext` | Is it the state currency? |
| 41 | `gettext` | Is it the marketing currency? |
| 45 | `gettext` | This currency is subject to automatic updating. |
| 49 | `gettext` | Update date |
| 70 | `gettext` | Amount |
| 71 | `gettext` | without VAT |
| 77 | `gettext` | Currency |
| 82 | `gettext` | Please specify a currency. |
| 92 | `gettext` | Payment |
| 93 | `gettext` | Payments |
| 100 | `gettext` | received |
| 101 | `gettext` | guaranteed |
| 102 | `gettext` | high probability |
| 103 | `gettext` | low probability |
| 112 | `gettext` | Payment date |
| 118 | `gettext` | Payment status |
| 122 | `gettext` | contract number |
| 126 | `gettext` | invoice number |
| 130 | `gettext` | order number |
| 134 | `gettext` | Payment through representative office |
| 157 | `gettext` | Payment share |
| 177 | `gettext` | Currency rate |
| 178 | `gettext` | Currency rates |
| 183 | `gettext` | approximate currency rate |
| 184 | `gettext` | official currency rate |
| 194 | `gettext` | Currency rate date |
| 198 | `gettext` | Rate to state currency |
| 199 | `gettext` | Exchange rate against the state currency. |
| 203 | `gettext` | Rate to marketing currency |
| 204 | `gettext` | Exchange rate against the state currency. |
| 210 | `gettext` | Exchange rate type |

### `crm/models/product.py`
*Phân loại: Django Models (verbose_name & help_text)* — **30 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 9 | `gettext` | Product category |
| 10 | `gettext` | Product categories |
| 15 | `gettext` | Name |
| 19 | `gettext` | Description |
| 31 | `gettext` | Product |
| 32 | `gettext` | Products |
| 37 | `gettext` | Name |
| 41 | `gettext` | Description |
| 45 | `gettext` | Price |
| 49 | `gettext` | Currency |
| 55 | `gettext` | On sale |
| 58 | `gettext` | Goods |
| 59 | `gettext` | Service |
| 64 | `gettext` | Type |
| 69 | `gettext` | Product category |
| 73 | `gettext` | Main image |

### `crm/models/request.py`
*Phân loại: Django Models (verbose_name & help_text)* — **76 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 19 | `gettext` | Request |
| 20 | `gettext` | Requests |
| 24 | `gettext` | Request for |
| 28 | `gettext` | First name |
| 29 | `gettext` | The name of the contact person (one word). |
| 33 | `gettext` | Middle name |
| 34 | `gettext` | The middle name of the contact person. |
| 38 | `gettext` | Last name |
| 39 | `gettext` | The last name of the contact person (one word). |
| 50 | `gettext` | Lead source |
| 51 | `gettext` | Lead Source |
| 55 | `gettext` | Company name |
| 59 | `gettext` | Date of receipt |
| 60 | `gettext` | Date of receipt of the request. |
| 64 | `gettext` | Lead |
| 68 | `gettext` | Contact |
| 73 | `gettext` | Company of contact |
| 77 | `gettext` | Deal |
| 82 | `gettext` | Products |
| 86 | `gettext` | Country |
| 92 | `gettext` | City |
| 93 | `gettext` | Object of City in database |
| 99 | `gettext` | City |
| 103 | `gettext` | Description |
| 107 | `gettext` | Translation |
| 111 | `gettext` | Remark |
| 115 | `gettext` | Pending |
| 116 | `gettext` | Waiting for validation of fields filling |
| 120 | `gettext` | Subsequent |
| 126 | `gettext` | Duplicate |
| 127 | `gettext` | Duplicate request. The deal will not be created. |
| 131 | `gettext` | Verification required |
| 132 | `gettext` | Links are set automatically and require verification. |
| 136 | `gettext` | Case/Incident |
| 137 | `gettext` | A request that does not involve payment |
| 144 | `gettext` | Co-owner |
| 153 | `gettext` | Company and contact person do not match. |
| 154 | `gettext` | Company and contact person do not match. |
| 158 | `gettext` | Specify the contact person or lead. But not both. |
| 159 | `gettext` | Specify the contact person or lead. But not both. |

### `crm/models/tag.py`
*Phân loại: Django Models (verbose_name & help_text)* — **6 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 9 | `gettext` | Tag |
| 10 | `gettext` | Tags |
| 14 | `gettext` | Tag name |

### `crm/site/companyadmin.py`
*Phân loại: Django ModelAdmin & Site Config* — **5 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 140 | `gettext` | Contact details |
| 150 | `gettext` | Additional information |
| 245 | `gettext` | Warning: |
| 247 | `gettext` | Owner will also be changed for contact persons. |
| 252 | `gettext` | Change owner of selected Companies |

### `crm/site/contactadmin.py`
*Phân loại: Django ModelAdmin & Site Config* — **2 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 119 | `gettext` | Contact details |
| 137 | `gettext` | Additional information |

### `crm/site/crmadminsite.py`
*Phân loại: Django ModelAdmin & Site Config* — **1 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 22 | `gettext` | Your Excel file |

### `crm/site/crmemailadmin.py`
*Phân loại: Django ModelAdmin & Site Config* — **12 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 33 | `gettext` | Signature |
| 34 | `gettext` | Please note that this is a list of unsent emails. |
| 151 | `gettext` | Emails in the CRM database. |
| 230 | `gettext` | Relations |
| 370 | `gettext` | Box |
| 379 | `gettext` | sent |
| 388 | `gettext` | inbox |
| 397 | `gettext` | outbox |
| 406 | `gettext` | trash |
| 411 | `gettext` | Content |
| 421 | `gettext` | Previous correspondence |
| 444 | `gettext` | No subject |

### `crm/site/crmmodeladmin.py`
*Phân loại: Django ModelAdmin & Site Config* — **14 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 65 | `gettext` | View website in new tab |
| 66 | `gettext` | Callback to smartphone |
| 67 | `gettext` | Callback to your smartphone |
| 69 | `gettext` | Viber chat |
| 70 | `gettext` | Chat or viber call |
| 72 | `gettext` | WhatsApp chat |
| 73 | `gettext` | Chat or WhatsApp call |
| 76 | `gettext` | Mailing list recipient. |
| 78 | `gettext` | Signed up for email newsletters |
| 80 | `gettext` | Unsubscribed from email newsletters |
| 82 | `gettext` | The recipient has not received any mailings. |
| 304 | `gettext` | Create Email |
| 396 | `gettext` | Messengers |
| 525 | `gettext` | Mass mailing |

### `crm/site/currencyadmin.py`
*Phân loại: Django ModelAdmin & Site Config* — **2 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 35 | `gettext` | State currency must be specified. |
| 40 | `gettext` | Marketing currency must be specified. |

### `crm/site/dealadmin.py`
*Phân loại: Django ModelAdmin & Site Config* — **24 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 54 | `gettext` | Closing date |
| 60 | `gettext` | View Contact in new tab |
| 61 | `gettext` | View Company in new tab |
| 63 | `gettext` | Composite Transaction‑Quality Score |
| 65 | `gettext` | Deal counter |
| 66 | `gettext` | View Lead in new tab |
| 67 | `gettext` | Unanswered email |
| 71 | `gettext` | Unread chat message |
| 74 | `gettext` | Payment received |
| 77 | `gettext` | Specify the date of shipment |
| 80 | `gettext` | Specify products |
| 83 | `gettext` | Expired shipment date |
| 88 | `gettext` | Relevant deal |
| 292 | `gettext` | View the Request |
| 297 | `gettext` | Request |
| 318 | `gettext` | Contact info |
| 339 | `gettext` | Relations |
| 347 | `gettext` | Additional information |
| 580 | `gettext` | Create Email to Contact |
| 583 | `gettext` | Create Email to Lead |
| 709 | `gettext` | Expected |
| 717 | `gettext` | Paid |
| 747 | `gettext` | Translation |
| 772 | `gettext` | Contact is Lead (no company) |

### `crm/site/leadadmin.py`
*Phân loại: Django ModelAdmin & Site Config* — **6 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 123 | `gettext` | Person contact details |
| 132 | `gettext` | Additional person details |
| 144 | `gettext` | Company contact details |
| 160 | `gettext` | Additional information |
| 268 | `gettext` | Warning: |
| 270 | `gettext` | This Lead is disqualified! Please read the description. |

### `crm/site/paymentadmin.py`
*Phân loại: Django ModelAdmin & Site Config* — **3 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 206 | `gettext` | Payment date |
| 224 | `gettext` | Payments |
| 254 | `gettext` | Amount |

### `crm/site/productadmin.py`
*Phân loại: Django ModelAdmin & Site Config* — **4 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 13 | `gettext` | Category |
| 26 | `gettext` | Additional information |
| 111 | `gettext` | Type |
| 118 | `gettext` | Type |

### `crm/site/requestadmin.py`
*Phân loại: Django ModelAdmin & Site Config* — **17 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 72 | `gettext` | Client Loyalty |
| 79 | `gettext` | Country not specified in request |
| 80 | `gettext` | You received the deal |
| 81 | `gettext` | You are the co-owner of the deal |
| 88 | `gettext` | Primary request |
| 89 | `gettext` | You are the co-owner of the request |
| 90 | `gettext` | You received the request |
| 91 | `gettext` | pending |
| 92 | `gettext` | processed |
| 93 | `gettext` | Status |
| 94 | `gettext` | Subsequent request |
| 122 | `gettext` | Relations |
| 131 | `gettext` | Additional information |
| 328 | `gettext` | Specify products |
| 508 | `gettext` | Found the counterparty assigned to |
| 554 | `gettext` | Request |
| 607 | `gettext` | The {name} “{obj}” was added successfully. |

### `crm/site/shipmentadmin.py`
*Phân loại: Django ModelAdmin & Site Config* — **17 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 26 | `gettext` | actual |
| 27 | `gettext` | Actual shipping date. |
| 32 | `gettext` | Deal is paid. |
| 33 | `gettext` | Next<br>payment |
| 34 | `gettext` | order |
| 36 | `gettext` | pcs |
| 37 | `gettext` | The product has not been shipped yet. |
| 38 | `gettext` | The product has been shipped. |
| 39 | `gettext` | shipment |
| 40 | `gettext` | Product shipment |
| 41 | `gettext` | to contract |
| 42 | `gettext` | Date of shipment according to a contract. |
| 47 | `gettext` | View the deal |
| 202 | `gettext` | Deal |
| 251 | `gettext` | contract number |
| 260 | `gettext` | paid |
| 275 | `gettext` | Deal |

### `crm/site/tagadmin.py`
*Phân loại: Django ModelAdmin & Site Config* — **1 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 26 | `gettext` | Additional information |

### `crm/static/crm/js/axiom_deal_guidance.js`
*Phân loại: Frontend JavaScript* — **1 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 396 | `js_alert` | Vui lòng chọn lý do đóng Deal. |

### `crm/templates/admin/crm/change_form.html`
*Phân loại: Django Admin Templates* — **1 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 4 | `trans_tag` | Error: |

### `crm/templates/admin/crm/city/submit_line.html`
*Phân loại: Django Admin Templates* — **7 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 4 | `trans_tag` | Save |
| 5 | `trans_tag` | Save as new |
| 6 | `trans_tag` | Save and add another |
| 7 | `trans_tag` | Save and continue editing |
| 7 | `trans_tag` | Save and view |
| 10 | `trans_tag` | Close |
| 14 | `trans_tag` | Delete |

### `crm/templates/admin/crm/company/change_form_object_tools.html`
*Phân loại: Django Admin Templates* — **8 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 4 | `title_attr` | {% translate |
| 9 | `trans_tag` | Сorrespondence |
| 9 | `title_attr` | {% translate |
| 22 | `title_attr` | {% translate |
| 27 | `title_attr` | {% translate |
| 32 | `trans_tag` | Got massmails |
| 32 | `title_attr` | {% translate |
| 40 | `trans_tag` | Open in Admin |

### `crm/templates/admin/crm/company/change_list_object_tools.html`
*Phân loại: Django Admin Templates* — **2 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 14 | `trans_tag` | Make Massmail |
| 25 | `trans_tag` | Export all |

### `crm/templates/admin/crm/company/submit_line.html`
*Phân loại: Django Admin Templates* — **7 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 4 | `trans_tag` | Save |
| 5 | `trans_tag` | Save as new |
| 6 | `trans_tag` | Save and add another |
| 7 | `trans_tag` | Save and continue editing |
| 7 | `trans_tag` | Save and view |
| 10 | `trans_tag` | Close |
| 14 | `trans_tag` | Delete |

### `crm/templates/admin/crm/contact/change_form_object_tools.html`
*Phân loại: Django Admin Templates* — **5 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 18 | `trans_tag` | Сorrespondence |
| 18 | `title_attr` | {% translate |
| 26 | `trans_tag` | Got massmails |
| 26 | `title_attr` | {% translate |
| 34 | `trans_tag` | Open in Admin |

### `crm/templates/admin/crm/contact/change_list_object_tools.html`
*Phân loại: Django Admin Templates* — **2 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 14 | `trans_tag` | Make Massmail |
| 25 | `trans_tag` | Export all |

### `crm/templates/admin/crm/contact/submit_line.html`
*Phân loại: Django Admin Templates* — **6 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 4 | `trans_tag` | Save |
| 5 | `trans_tag` | Save as new |
| 6 | `trans_tag` | Save and continue editing |
| 6 | `trans_tag` | Save and view |
| 9 | `trans_tag` | Close |
| 13 | `trans_tag` | Delete |

### `crm/templates/admin/crm/crmemail/change_form.html`
*Phân loại: Django Admin Templates* — **1 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 4 | `trans_tag` | Error: |

### `crm/templates/admin/crm/crmemail/change_form_object_tools.html`
*Phân loại: Django Admin Templates* — **22 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 6 | `title_attr` | {% translate |
| 9 | `trans_tag` | reply all |
| 9 | `title_attr` | {% translate |
| 12 | `title_attr` | {% translate |
| 17 | `trans_tag` | View next email |
| 17 | `trans_tag` | Next |
| 17 | `title_attr` | {% translate |
| 22 | `trans_tag` | View previous email |
| 22 | `trans_tag` | Previous |
| 22 | `title_attr` | {% translate |
| 27 | `trans_tag` | View the deal |
| 27 | `title_attr` | {% translate |
| 31 | `trans_tag` | View the request |
| 31 | `title_attr` | {% translate |
| 36 | `trans_tag` | View original email |
| 36 | `title_attr` | {% translate |
| 42 | `trans_tag` | Download the original email as an EML file. |
| 42 | `title_attr` | {% translate |
| 46 | `trans_tag` | Print preview |
| 46 | `title_attr` | {% translate |
| 53 | `trans_tag` | Open in Admin |

### `crm/templates/admin/crm/crmemail/stacked.html`
*Phân loại: Django Admin Templates* — **2 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 20 | `trans_tag` | View |
| 22 | `trans_tag` | View on site |

### `crm/templates/admin/crm/crmemail/submit_line.html`
*Phân loại: Django Admin Templates* — **7 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 7 | `trans_tag` | Reply all |
| 14 | `trans_tag` | Save |
| 15 | `trans_tag` | Save as new |
| 16 | `trans_tag` | Save and continue editing |
| 16 | `trans_tag` | Save and view |
| 19 | `trans_tag` | Close |
| 23 | `trans_tag` | Delete |

### `crm/templates/admin/crm/deal/change_form_object_tools.html`
*Phân loại: Deal Cockpit & CRM Deals* — **15 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 5 | `trans_tag` | View office memos |
| 5 | `title_attr` | {% translate |
| 6 | `trans_tag` | Office memos |
| 9 | `trans_tag` | Add |
| 9 | `trans_tag` | Office memo |
| 9 | `title_attr` | {% translate |
| 14 | `trans_tag` | View the correspondence on this Deal |
| 14 | `title_attr` | {% translate |
| 22 | `trans_tag` | Import Email regarding this Deal |
| 22 | `title_attr` | {% translate |
| 29 | `trans_tag` | View Deals with this Company |
| 29 | `title_attr` | {% translate |
| 38 | `trans_tag` | View the history of changes for this Deal |
| 38 | `title_attr` | {% translate |

### `crm/templates/admin/crm/deal/change_list_object_tools.html`
*Phân loại: Deal Cockpit & CRM Deals* — **4 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 13 | `trans_tag` | A deal is created based on a request |
| 13 | `title_attr` | {% translate |
| 14 | `trans_tag` | Add |
| 20 | `trans_tag` | Successful deals |

### `crm/templates/admin/crm/deal/deal_cockpit.html`
*Phân loại: Deal Cockpit & CRM Deals* — **108 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 22 | `trans_tag` | Trạng thái hoạt động của Deal Cockpit |
| 22 | `aria_label` | {% translate |
| 33 | `trans_tag` | Đang nạp dữ liệu phân tích AI và biến động đề xuất của Deal... |
| 40 | `trans_tag` | Deal Mới Khởi Tạo |
| 42 | `trans_tag` | Hồ sơ deal này chưa ghi nhận lịch sử tương tác hoặc ghi chú trao đổi. Trợ lý AI sẽ tự động phân tích khi có dữ liệu mới. |
| 49 | `trans_tag` | Dịch Vụ AI Tạm Thời Không Khả Dụng |
| 51 | `trans_tag` | Sidecar offline hoặc trả về NO_RELEVANT_KNOWLEDGE. Bạn vẫn có thể thao tác quản trị bình thường trên form CRM. |
| 58 | `trans_tag` | Truy Cập Bị Giới Hạn |
| 60 | `trans_tag` | Bạn không thuộc bộ phận quản lý hồ sơ này hoặc không đủ thẩm quyền xem các đề xuất chuyên sâu. |
| 67 | `trans_tag` | Cảnh Báo Xung Đột Phiên Bản (Stale Revision) |
| 69 | `trans_tag` | Deal has been updated by another user. Please reload. |
| 72 | `trans_tag` | Tải lại trang |
| 79 | `trans_tag` | Chế Độ Dự Phòng Cục Bộ (Degraded Mode) |
| 81 | `trans_tag` | Kết quả được suy luận từ tri thức cục bộ với độ tin cậy thấp. Vui lòng xác minh kỹ trước khi ra quyết định. |
| 88 | `trans_tag` | Thao Tác Thành Công |
| 90 | `trans_tag` | Đề xuất đã được khởi tạo thành công và đang chuyển sang quy trình phê duyệt kép. |
| 97 | `trans_tag` | Cần Quản Trị Viên Chú Ý (NEEDS_ATTENTION) |
| 99 | `trans_tag` | Hệ thống gặp sự cố không xác định khi phân tích dữ liệu Deal. Hồ sơ đã được đánh dấu chuyển sang trạng thái cần rà soát. |
| 108 | `trans_tag` | Thông tin thương mại và hồ sơ Deal |
| 108 | `aria_label` | {% translate |
| 117 | `trans_tag` | Mã định danh Ticket |
| 117 | `title_attr` | {% translate |
| 127 | `trans_tag` | Đề xuất Đóng Deal |
| 135 | `trans_tag` | Chủ sở hữu Deal |
| 149 | `trans_tag` | Giai đoạn hiện tại |
| 157 | `trans_tag` | Giá trị thương mại |
| 167 | `trans_tag` | Ngày dự kiến đóng |
| 175 | `trans_tag` | Ngày chốt thắng (Win Date) |
| 183 | `trans_tag` | Bộ phận quản lý |
| 195 | `trans_tag` | Tiến trình phê duyệt Deal |
| 195 | `aria_label` | {% translate |
| 199 | `trans_tag` | Quy Trình Phê Duyệt Kép (Dual-Approval Stepper) |
| 216 | `trans_tag` | Bước 1: Trưởng bộ phận |
| 217 | `trans_tag` | Đã chấp thuận |
| 250 | `trans_tag` | Bước 2: Chủ sở hữu / Quản trị viên |
| 251 | `trans_tag` | Đang chờ ký duyệt |
| 265 | `trans_tag` | Cần chữ ký hoàn tất bước chuyển đổi |
| 277 | `trans_tag` | Trạng thái phê duyệt: Trưởng phòng đã chấp thuận bước 1. Đang chờ Chủ sở hữu ký duyệt bước 2. |
| 291 | `trans_tag` | Tóm Tắt Bối Cảnh Deal Từ AI (Synthesized Brief) |
| 299 | `trans_tag` | Độ tin cậy cao: 85% từ các bằng chứng trích dẫn đã xác thực |
| 299 | `aria_label` | {% translate |
| 304 | `trans_tag` | ĐỘ TIN CẬY: 85% (HIGH CONFIDENCE) |
| 314 | `trans_tag` | Căn cứ trích dẫn (Citations): |
| 326 | `trans_tag` | Xem chi tiết căn cứ DOC-SLA-001 |
| 326 | `aria_label` | {% translate |
| 340 | `trans_tag` | Xem chi tiết căn cứ INTERACTION-EMAIL-45 |
| 340 | `aria_label` | {% translate |
| 360 | `trans_tag` | Khuyến Nghị Hành Động Kế Tiếp (Next-Step Action Draft) |
| 362 | `trans_tag` | BẢN THẢO CHỈ ĐỌC |
| 373 | `trans_tag` | Lý do: |
| 380 | `trans_tag` | INVAR-P10-01: Thao tác điền dữ liệu chỉ diễn ra ở phía client, TUYỆT ĐỐI không ghi vào CSDL. |
| 389 | `trans_tag` | Điền nội dung khuyến nghị vào trường next_step của form Admin |
| 389 | `title_attr` | {% translate |
| 391 | `trans_tag` | Apply to Form (Điền vào Form) |
| 407 | `trans_tag` | So Sánh Biến Động Đề Xuất (Visual Stage Transition Diff) |
| 412 | `trans_tag` | Ẩn các trường không đổi (Alt+D) |
| 424 | `trans_tag` | GIAI ĐOẠN BÁN HÀNG THƯỜNG (ORDINARY STAGE) — RỦI RO MEDIUM/HIGH |
| 432 | `trans_tag` | GIAI ĐOẠN THÀNH CÔNG (SUCCESS STAGE) — RỦI RO CRITICAL (CẦN PHÊ DUYỆT KÉP) |
| 440 | `trans_tag` | THÀNH CÔNG CÓ ĐIỀU KIỆN (CONDITIONAL SUCCESS) — RỦI RO CRITICAL (CẦN PHÊ DUYỆT KÉP) |
| 445 | `trans_tag` | Bảng so sánh chi tiết biến động Deal |
| 445 | `aria_label` | {% translate |
| 448 | `trans_tag` | Trường dữ liệu |
| 449 | `trans_tag` | Giá trị hiện tại trong DB |
| 450 | `trans_tag` | Giá trị đề xuất thay đổi |
| 457 | `trans_tag` | Giai đoạn (Stage) |
| 458 | `trans_tag` | SỬA ĐỔI |
| 461 | `trans_tag` | Giá trị cũ: Discovery |
| 461 | `aria_label` | {% translate |
| 464 | `trans_tag` | Giá trị mới đề xuất: Proposal Review |
| 464 | `aria_label` | {% translate |
| 471 | `trans_tag` | Ngày chốt thắng (Win Date) |
| 472 | `trans_tag` | THÊM MỚI |
| 478 | `trans_tag` | Gán ngày hiện tại |
| 478 | `aria_label` | {% translate |
| 485 | `trans_tag` | Số tiền (Amount) |
| 486 | `trans_tag` | GIỮ NGUYÊN |
| 510 | `trans_tag` | Lịch Sử Phê Duyệt & Quản Trị (Governance Audit Trail) |
| 512 | `trans_tag` | IMMUTABLE AUDIT LOG |
| 522 | `trans_tag` | Trưởng phòng |
| 526 | `trans_tag` | Chấp thuận đề xuất chuyển giai đoạn sang Proposal Review sau khi thẩm định hợp đồng. |
| 541 | `trans_tag` | Khởi tạo ActionProposal CRM_UPDATE_DEAL_STAGE dựa trên phân tích tương tác khách hàng. |
| 571 | `trans_tag` | Đề Xuất Đóng Deal (Close Deal Proposal) |
| 577 | `trans_tag` | Đóng hộp thoại đề xuất |
| 577 | `aria_label` | {% translate |
| 587 | `trans_tag` | QUY CHUẨN ĐỘC LẬP THANH TOÁN (DEAL-01 & DEAL-02) |
| 590 | `trans_tag` | Lưu ý quan trọng trước khi gửi đề xuất đóng Deal: |
| 592 | `trans_tag` | Chốt thắng (Won) không tự động ghi nhận thanh toán (win_closing_date ≠ payment received) và không tự sinh Payment mới. |
| 593 | `trans_tag` | Chốt bại (Lost) bảo tồn toàn bộ thanh toán đã thu (status= |
| 594 | `trans_tag` | BẢO VỆ PHÊ DUYỆT: |
| 594 | `trans_tag` | TUYỆT ĐỐI không có nút tự động đóng deal lập tức. Mọi hành động đóng deal bắt buộc tạo ActionProposal chờ phê duyệt kép. |
| 601 | `trans_tag` | Kết quả đóng Deal: |
| 605 | `trans_tag` | Thành công (Won) |
| 609 | `trans_tag` | Thất bại (Lost) |
| 615 | `trans_tag` | Lý do đóng Deal: |
| 617 | `trans_tag` | Chọn lý do chuẩn hóa |
| 618 | `trans_tag` | Ký kết hợp đồng đầy đủ |
| 619 | `trans_tag` | Khách hàng duyệt báo giá chính thức |
| 620 | `trans_tag` | Vượt quá ngân sách khách hàng |
| 621 | `trans_tag` | Chọn nhà cung cấp đối thủ |
| 626 | `trans_tag` | Ghi chú & Lý do chi tiết: |
| 630 | `trans_tag` | Nhập lý do chi tiết giải trình cho Trưởng bộ phận và Chủ sở hữu... |
| 630 | `placeholder` | {% translate |
| 638 | `trans_tag` | Hủy bỏ |
| 641 | `trans_tag` | Tạo Đề Xuất Đóng Deal (Submit Proposal) |
| 669 | `trans_tag` | Căn cứ Xác minh: |
| 675 | `trans_tag` | Đóng bảng chi tiết trích dẫn |
| 675 | `aria_label` | {% translate |
| 687 | `trans_tag` | Đang nạp trích đoạn căn cứ... |

### `crm/templates/admin/crm/deal/submit_line.html`
*Phân loại: Deal Cockpit & CRM Deals* — **6 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 4 | `trans_tag` | Save |
| 5 | `trans_tag` | Save as new |
| 6 | `trans_tag` | Save and continue editing |
| 6 | `trans_tag` | Save and view |
| 9 | `trans_tag` | Close |
| 13 | `trans_tag` | Delete |

### `crm/templates/admin/crm/inline_emails.html`
*Phân loại: Django Admin Templates* — **16 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 6 | `trans_tag` | Last few letters |
| 27 | `trans_tag` | View original email |
| 27 | `title_attr` | {% translate |
| 32 | `trans_tag` | Download the original email as an EML file. |
| 32 | `title_attr` | {% translate |
| 35 | `title_attr` | {% translate |
| 36 | `title_attr` | {% translate |
| 37 | `trans_tag` | reply all |
| 37 | `title_attr` | {% translate |
| 38 | `title_attr` | {% translate |
| 39 | `trans_tag` | Print preview |
| 39 | `title_attr` | {% translate |
| 59 | `label` | : |
| 66 | `trans_tag` | View or Download |
| 66 | `title_attr` | {% translate |
| 68 | `trans_tag` | Error: the file is missing. |

### `crm/templates/admin/crm/lead/change_form_object_tools.html`
*Phân loại: Django Admin Templates* — **5 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 10 | `trans_tag` | View correspondence |
| 10 | `title_attr` | {% translate |
| 17 | `trans_tag` | Got massmails |
| 17 | `title_attr` | {% translate |
| 25 | `trans_tag` | View on site |

### `crm/templates/admin/crm/lead/change_list_object_tools.html`
*Phân loại: Django Admin Templates* — **1 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 18 | `trans_tag` | Export all |

### `crm/templates/admin/crm/lead/submit_line.html`
*Phân loại: Django Admin Templates* — **6 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 4 | `trans_tag` | Save |
| 5 | `trans_tag` | Save as new |
| 7 | `trans_tag` | Save and continue editing |
| 7 | `trans_tag` | Save and view |
| 13 | `trans_tag` | Close |
| 17 | `trans_tag` | Delete |

### `crm/templates/admin/crm/payment/change_list.html`
*Phân loại: Django Admin Templates* — **9 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 4 | `trans_tag` | Error: |
| 43 | `trans_tag` | Total sum |
| 44 | `trans_tag` | with VAT |
| 45 | `trans_tag` | with VAT |
| 65 | `trans_tag` | Filter |
| 68 | `trans_tag` | Hide counts |
| 69 | `trans_tag` | Show counts |
| 72 | `trans_tag` | Clear all filters |
| 96 | `trans_tag` | Save |

### `crm/templates/admin/crm/payment/submit_line.html`
*Phân loại: Django Admin Templates* — **6 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 4 | `trans_tag` | Save |
| 5 | `trans_tag` | Save as new |
| 6 | `trans_tag` | Save and continue editing |
| 6 | `trans_tag` | Save and view |
| 9 | `trans_tag` | Close |
| 13 | `trans_tag` | Delete |

### `crm/templates/admin/crm/request/change_form_object_tools.html`
*Phân loại: Django Admin Templates* — **10 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 5 | `trans_tag` | View the deal |
| 5 | `title_attr` | {% translate |
| 13 | `title_attr` | {% translate |
| 19 | `trans_tag` | View correspondence |
| 19 | `title_attr` | {% translate |
| 27 | `trans_tag` | Import Email regarding this Request |
| 27 | `title_attr` | {% translate |
| 33 | `trans_tag` | Print preview |
| 33 | `title_attr` | {% translate |
| 40 | `trans_tag` | View on site |

### `crm/templates/admin/crm/request/change_list_object_tools.html`
*Phân loại: Django Admin Templates* — **3 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 12 | `trans_tag` | Create a request based on an email. |
| 12 | `title_attr` | {% translate |
| 13 | `trans_tag` | Import request from |

### `crm/templates/admin/crm/request/submit_line.html`
*Phân loại: Django Admin Templates* — **12 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 4 | `trans_tag` | Save |
| 5 | `trans_tag` | Save as new |
| 6 | `trans_tag` | Save and continue editing |
| 6 | `trans_tag` | Save and view |
| 9 | `trans_tag` | Close |
| 15 | `trans_tag` | Create deal |
| 15 | `trans_tag` | Request đang chờ AI proposal approval. Vui lòng xử lý trong Governance Cockpit. |
| 15 | `title_attr` | {% translate |
| 17 | `trans_tag` | Conversion proposal pending HITL review &nearr; |
| 20 | `trans_tag` | Create deal |
| 25 | `trans_tag` | Close |
| 29 | `trans_tag` | Delete |

### `crm/templates/admin/crm/shipment/change_form_object_tools.html`
*Phân loại: Django Admin Templates* — **2 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 6 | `trans_tag` | View the deal |
| 14 | `trans_tag` | View on site |

### `crm/templates/admin/crm/shipment/submit_line.html`
*Phân loại: Django Admin Templates* — **6 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 4 | `trans_tag` | Save |
| 5 | `trans_tag` | Save as new |
| 6 | `trans_tag` | Save and continue editing |
| 6 | `trans_tag` | Save and view |
| 9 | `trans_tag` | Close |
| 13 | `trans_tag` | Delete |

### `crm/templates/crm/addfiles.html`
*Phân loại: Crm App Templates* — **1 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 20 | `trans_tag` | Please select files to attach to the letter. |

### `crm/templates/crm/change_owner_companies.html`
*Phân loại: Crm App Templates* — **3 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 20 | `trans_tag` | Please choose a new owner for selected Companies and their Contact persons |
| 26 | `label` | : |
| 36 | `trans_tag` | Submit |

### `crm/templates/crm/contact_form.html`
*Phân loại: Crm App Templates* — **1 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 42 | `button_text` | Submit |

### `crm/templates/crm/del_duplicate_button.html`
*Phân loại: Crm App Templates* — **2 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 5 | `trans_tag` | Correctly delete this object as a duplicate. |
| 5 | `title_attr` | {% translate |

### `crm/templates/crm/import_objects.html`
*Phân loại: Crm App Templates* — **3 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 20 | `trans_tag` | Please select a file to import. |
| 31 | `trans_tag` | Submit |
| 34 | `trans_tag` | Only the following columns will be imported if they exist (the order doesn |

### `crm/templates/crm/make_massmail.html`
*Phân loại: Crm App Templates* — **1 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 18 | `trans_tag` | Make a choice |

### `crm/templates/crm/print_request.html`
*Phân loại: Crm App Templates* — **2 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 32 | `trans_tag` | Request for |
| 32 | `heading` | : |

### `crm/templates/crm/select_original_obj.html`
*Phân loại: Crm App Templates* — **2 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 31 | `trans_tag` | Select the original to which the linked objects will be reconnected. |
| 47 | `trans_tag` | Submit |

### `help/models.py`
*Phân loại: Django Models (verbose_name & help_text)* — **46 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 13 | `gettext` | list |
| 14 | `gettext` | instance |
| 24 | `gettext` | Help page |
| 25 | `gettext` | Help pages |
| 31 | `gettext` | app label |
| 37 | `gettext` | model |
| 44 | `gettext` | page |
| 48 | `gettext` | Title |
| 49 | `gettext` | Title |
| 53 | `gettext` | Available on CRM page |
| 62 | `gettext` | Language |
| 91 | `gettext` | Paragraph |
| 92 | `gettext` | Paragraphs |
| 102 | `gettext` | Groups |
| 110 | `gettext` | Title of paragraph. |
| 111 | `gettext` | Title |
| 121 | `gettext` | Language |
| 125 | `gettext` | draft |
| 126 | `gettext` | Will not be published. |
| 130 | `gettext` | Verification required |
| 131 | `gettext` | Content requires additional verification. |
| 136 | `gettext` | Index number |
| 137 | `gettext` | The sequence number of the paragraph on the page. |
| 143 | `gettext` | Link to a related paragraph if exists. |

### `help/templates/admin/help/page/change_form_object_tools.html`
*Phân loại: Django Admin Templates* — **1 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 3 | `trans_tag` | Open in Admin |

### `help/templates/admin/help/stacked.html`
*Phân loại: Django Admin Templates* — **2 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 16 | `trans_tag` | View |
| 18 | `trans_tag` | View on site |

### `massmail/admin.py`
*Phân loại: Django ModelAdmin & Site Config* — **2 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 30 | `gettext` | Service information |
| 36 | `gettext` | Additional information |

### `massmail/models/baseeml.py`
*Phân loại: Django Models (verbose_name & help_text)* — **11 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 14 | `help_text` | The subject of the message. You can use {{first_name}}, |
| 16 | `gettext` | Subject |
| 22 | `gettext` | Choose signature |
| 23 | `gettext` | Sender's signature. |
| 23 | `help_text` | Sender |
| 27 | `gettext` | Previous correspondence |
| 28 | `gettext` | Previous correspondence. Will be added after signature |

### `massmail/models/email_account.py`
*Phân loại: Django Models (verbose_name & help_text)* — **32 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 15 | `gettext` | Email Account |
| 16 | `gettext` | Email Accounts |
| 20 | `gettext` | The name of the Email Account. For example Gmail |
| 24 | `gettext` | Use this account for regular business correspondence. |
| 28 | `gettext` | Allow to use this account for massmail. |
| 32 | `gettext` | Import emails from this account. |
| 36 | `help_text` | The SMTP host. |
| 40 | `gettext` | The IMAP host |
| 44 | `gettext` | The username to use to authenticate to the SMTP server. |
| 48 | `gettext` | The auth_password to use to authenticate to the SMTP server. |
| 52 | `gettext` | The application password to use to authenticate to the SMTP server. |
| 56 | `gettext` | Port to use for the SMTP server |
| 60 | `gettext` | The from_email field. |
| 79 | `gettext` | OAuth 2.0 token for obtaining an access token. |
| 106 | `gettext` | DateTime of last import |
| 110 | `gettext` | Co-owner |
| 117 | `gettext` | Specify the imap host |

### `massmail/models/email_message.py`
*Phân loại: Django Models (verbose_name & help_text)* — **4 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 15 | `gettext` | Email Message |
| 16 | `gettext` | Email Messages |

### `massmail/models/eml_accounts_queue.py`
*Phân loại: Django Models (verbose_name & help_text)* — **2 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 19 | `gettext` | The queue of the user email accounts. |

### `massmail/models/mailing_out.py`
*Phân loại: Django Models (verbose_name & help_text)* — **27 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 12 | `gettext` | Mailing Out |
| 13 | `gettext` | Mailing Outs |
| 22 | `gettext` | Active |
| 23 | `gettext` | Active but Error |
| 24 | `gettext` | Paused |
| 25 | `gettext` | Interrupted |
| 26 | `gettext` | Done |
| 30 | `gettext` | Name |
| 31 | `gettext` | The name of the message. |
| 37 | `gettext` | Message |
| 41 | `gettext` | Status |
| 44 | `gettext` | Recipients |
| 45 | `gettext` | Number of recipients |
| 55 | `gettext` | Recipients type |
| 59 | `gettext` | Report |
| 63 | `gettext` | Creation date |

### `massmail/models/signature.py`
*Phân loại: Django Models (verbose_name & help_text)* — **6 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 13 | `gettext` | Signature |
| 14 | `gettext` | Signatures |
| 24 | `gettext` | The name of the signature. |

### `massmail/site/emailaccountadmin.py`
*Phân loại: Django ModelAdmin & Site Config* — **10 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 17 | `gettext` | Emails Sent That Day |
| 18 | `gettext` | Number of emails sent on that mailing date |
| 19 | `gettext` | import |
| 22 | `gettext` | last import date |
| 25 | `gettext` | last mailing date |
| 28 | `gettext` | main |
| 29 | `gettext` | Default email account for all customer correspondence |
| 30 | `gettext` | mass mailing |
| 31 | `gettext` | Email account availability for mass mailing |
| 201 | `gettext` | notifications |

### `massmail/site/emlmessageadmin.py`
*Phân loại: Django ModelAdmin & Site Config* — **5 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 66 | `gettext` | Preview |
| 71 | `gettext` | Edit |
| 78 | `gettext` | Additional information |
| 134 | `gettext` | Message |
| 138 | `gettext` | Signature |

### `massmail/site/mailingoutadmin.py`
*Phân loại: Django ModelAdmin & Site Config* — **10 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 21 | `gettext` | Available Email accounts for MassMail |
| 22 | `gettext` | Accounts |
| 25 | `gettext` | Recipient<br>type |
| 26 | `gettext` | You do not have an email account available for massmaling. |
| 35 | `gettext` | Number of recipients |
| 36 | `gettext` | Today |
| 37 | `gettext` | Sent today |
| 176 | `gettext` | Exclude recipients |
| 184 | `gettext` | Message |
| 197 | `gettext` | notification |

### `massmail/site/signatureadmin.py`
*Phân loại: Django ModelAdmin & Site Config* — **3 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 32 | `gettext` | Change |
| 38 | `gettext` | Additional information |
| 49 | `gettext` | Preview |

### `massmail/templates/admin/massmail/emailaccount/change_form_object_tools.html`
*Phân loại: Django Admin Templates* — **2 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 4 | `trans_tag` | Get or update a refresh token |
| 10 | `trans_tag` | View on site |

### `massmail/templates/admin/massmail/emlmessage/change_form_object_tools.html`
*Phân loại: Django Admin Templates* — **3 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 5 | `trans_tag` | Send a test |
| 11 | `trans_tag` | Copy message |
| 20 | `trans_tag` | View on site |

### `massmail/templates/admin/massmail/mailingout/change_form_object_tools.html`
*Phân loại: Django Admin Templates* — **4 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 13 | `trans_tag` | Successful recipients |
| 20 | `trans_tag` | Failed recipients |
| 25 | `trans_tag` | Send failed recipients |
| 33 | `trans_tag` | View on site |

### `massmail/templates/admin/massmail/mailingout/change_list_object_tools.html`
*Phân loại: Django Admin Templates* — **1 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 6 | `trans_tag` | Make Massmail |

### `massmail/templates/admin/massmail/mailingout/submit_line.html`
*Phân loại: Django Admin Templates* — **6 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 4 | `trans_tag` | Save |
| 5 | `trans_tag` | Save as new |
| 6 | `trans_tag` | Save and continue editing |
| 6 | `trans_tag` | Save and view |
| 9 | `trans_tag` | Close |
| 13 | `trans_tag` | Delete |

### `massmail/templates/admin/massmail/signature/change_form_object_tools.html`
*Phân loại: Django Admin Templates* — **1 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 8 | `trans_tag` | View on site |

### `massmail/templates/massmail/pic_upload.html`
*Phân loại: Massmail App Templates* — **6 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 7 | `trans_tag` | Upload the image file to the CRM server |
| 15 | `trans_tag` | Please select an image file to upload. |
| 32 | `trans_tag` | Submit |
| 36 | `trans_tag` | To specify the address of the uploaded file, use the tag - |
| 36 | `heading` | cid_media 'pics/file_name.ext' . |
| 37 | `trans_tag` | Upload only files that will be used many times. For example, a company logo. |

### `massmail/templates/massmail/pic_upload_buttons.html`
*Phân loại: Massmail App Templates* — **4 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 3 | `trans_tag` | View the uploaded images on the CRM server |
| 3 | `title_attr` | {% translate |
| 6 | `trans_tag` | Upload an image file to the CRM server |
| 6 | `title_attr` | {% translate |

### `massmail/templates/massmail/show_uploaded_images.html`
*Phân loại: Massmail App Templates* — **3 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 7 | `trans_tag` | Uploaded images |
| 15 | `trans_tag` | Uploaded images |
| 23 | `heading` | cid_media 'pics/ ' |

### `quality/models/transaction_quality.py`
*Phân loại: Django Models (verbose_name & help_text)* — **26 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 13 | `gettext` | Transaction-Quality Signal |
| 14 | `gettext` | Transaction-Quality Signals |
| 17 | `gettext` | Weight (%) |
| 18 | `gettext` | A positive or negative integer reflecting the change in transaction quality. |
| 23 | `gettext` | Notes |
| 32 | `gettext` | Transaction-Quality Event |
| 33 | `gettext` | Transaction-Quality Events |
| 38 | `gettext` | Signal |
| 41 | `gettext` | Weight (%) |
| 42 | `gettext` | A positive or negative integer reflecting the change in transaction quality. |
| 47 | `gettext` | Deal |
| 51 | `gettext` | Creation date |
| 56 | `gettext` | Details |

### `quality/site/transactionqualityeventadmin.py`
*Phân loại: Django ModelAdmin & Site Config* — **1 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 23 | `gettext` | Weight (%) |

### `quality/templates/admin/quality/transactionqualityevent/stacked.html`
*Phân loại: Django Admin Templates* — **2 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 20 | `trans_tag` | View |
| 22 | `trans_tag` | View on site |

### `settings/models.py`
*Phân loại: Django Models (verbose_name & help_text)* — **36 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 18 | `gettext` | Banned company name |
| 19 | `gettext` | Banned company names |
| 24 | `gettext` | Name |
| 40 | `gettext` | Massmail Settings |
| 41 | `gettext` | Massmail Settings |
| 45 | `help_text` | Daily message limit for email accounts. |
| 49 | `help_text` | Send only during business hours. |
| 53 | `help_text` | Start of working hours. |
| 57 | `help_text` | End of working hours. |
| 81 | `gettext` | Public email domain |
| 82 | `gettext` | Public email domains |
| 87 | `gettext` | Domain |
| 115 | `gettext` | Reminder settings |
| 116 | `gettext` | Reminder settings |
| 121 | `gettext` | Check interval |
| 149 | `gettext` | Stop Phrase |
| 150 | `gettext` | Stop Phrases |
| 155 | `gettext` | Phrase |
| 159 | `gettext` | Last occurrence date |
| 160 | `gettext` | Date of last occurrence of the phrase |

### `static/crm/js/axiom_deal_guidance.js`
*Phân loại: Frontend JavaScript* — **1 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 396 | `js_alert` | Vui lòng chọn lý do đóng Deal. |

### `tasks/admin.py`
*Phân loại: Django ModelAdmin & Site Config* — **6 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 70 | `gettext` | Change responsible |
| 77 | `gettext` | Change subscribers |
| 81 | `gettext` | Additional information |
| 124 | `gettext` | Change responsible |
| 131 | `gettext` | Change subscribers |
| 135 | `gettext` | Additional information |

### `tasks/forms.py`
*Phân loại: Django Forms (labels & error_messages)* — **4 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 32 | `gettext` | Please specify a name |
| 38 | `gettext` | Please specify a responsible |
| 48 | `gettext` | Date should not be in the past. |
| 114 | `gettext` | Date should not be in the past. |

### `tasks/models/memo.py`
*Phân loại: Django Models (verbose_name & help_text)* — **42 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 13 | `gettext` | Memo |
| 14 | `gettext` | Memos |
| 20 | `gettext` | pending |
| 21 | `gettext` | postponed |
| 22 | `gettext` | reviewed |
| 27 | `gettext` | Name |
| 33 | `gettext` | to whom |
| 41 | `gettext` | Task |
| 49 | `gettext` | For what |
| 57 | `gettext` | Project |
| 65 | `gettext` | Deal |
| 68 | `gettext` | Description |
| 72 | `gettext` | Сonclusion |
| 76 | `gettext` | Draft |
| 77 | `gettext` | Available only to the owner. |
| 81 | `gettext` | Notified |
| 82 | `gettext` | The recipient and subscribers are notified. |
| 87 | `gettext` | Tags |
| 92 | `gettext` | Review date |
| 99 | `gettext` | Stage |
| 104 | `gettext` | subscribers |
| 110 | `gettext` | Notified subscribers |
| 123 | `gettext` | The office memo has been reviewed |

### `tasks/models/project.py`
*Phân loại: Django Models (verbose_name & help_text)* — **6 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 9 | `gettext` | Project |
| 10 | `gettext` | Projects |
| 17 | `gettext` | Stage |

### `tasks/models/projectstage.py`
*Phân loại: Django Models (verbose_name & help_text)* — **8 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 9 | `gettext` | Project stage |
| 10 | `gettext` | Project stages |
| 14 | `gettext` | Active |
| 15 | `gettext` | Is the project active at this stage? |

### `tasks/models/resolution.py`
*Phân loại: Django Models (verbose_name & help_text)* — **6 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 9 | `gettext` | Resolution |
| 10 | `gettext` | Resolutions |
| 13 | `gettext` | Name |

### `tasks/models/stagebase.py`
*Phân loại: Django Models (verbose_name & help_text)* — **12 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 14 | `gettext` | Default |
| 15 | `gettext` | Will be selected by default when creating a new task |
| 19 | `gettext` | Done |
| 20 | `gettext` | Mark if this stage is "done" |
| 20 | `help_text` | Mark if this stage is |
| 24 | `gettext` | In progress |
| 25 | `gettext` | Mark if this stage is "in progress" |
| 25 | `help_text` | Mark if this stage is |

### `tasks/models/tag.py`
*Phân loại: Django Models (verbose_name & help_text)* — **8 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 8 | `gettext` | Tag |
| 9 | `gettext` | Tags |
| 12 | `gettext` | Tag name |
| 17 | `gettext` | Tag for |

### `tasks/models/task.py`
*Phân loại: Django Models (verbose_name & help_text)* — **20 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 15 | `gettext` | Task |
| 16 | `gettext` | Tasks |
| 24 | `gettext` | task |
| 32 | `gettext` | project |
| 35 | `gettext` | Stage |
| 39 | `gettext` | Hide main task |
| 40 | `gettext` | Hide the main task when this sub-task is closed. |
| 46 | `gettext` | Lead time |
| 47 | `gettext` | Task execution time in format - DD HH:MM:SS |
| 92 | `gettext` | The main task is closed automatically. |
| 93 | `gettext` | Done |

### `tasks/models/taskbase.py`
*Phân loại: Django Models (verbose_name & help_text)* — **45 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 20 | `gettext` | Low |
| 21 | `gettext` | Middle |
| 22 | `gettext` | High |
| 26 | `gettext` | Priority |
| 32 | `gettext` | Name |
| 33 | `gettext` | Short title |
| 38 | `gettext` | Description |
| 40 | `gettext` | Note |
| 41 | `gettext` | Due date |
| 42 | `gettext` | Start date |
| 44 | `gettext` | Date of task closing |
| 49 | `gettext` | Responsible |
| 55 | `gettext` | Notified responsible |
| 61 | `gettext` | subscribers |
| 67 | `gettext` | Notified subscribers |
| 73 | `gettext` | Workflow |
| 77 | `gettext` | Next step |
| 78 | `gettext` | Describe briefly what needs to be done in the next step. |
| 81 | `gettext` | Step date |
| 82 | `gettext` | Date to which the next step should be taken. |
| 86 | `gettext` | Active |
| 90 | `gettext` | Remind me. |
| 97 | `gettext` | Co-owner |
| 100 | `gettext` | Tags |

### `tasks/models/taskstage.py`
*Phân loại: Django Models (verbose_name & help_text)* — **8 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 9 | `gettext` | Task stage |
| 10 | `gettext` | Task stages |
| 14 | `gettext` | Active |
| 15 | `gettext` | Is the task active at this stage? |

### `tasks/site/memoadmin.py`
*Phân loại: Django ModelAdmin & Site Config* — **16 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 42 | `gettext` | Department |
| 43 | `gettext` | draft |
| 45 | `gettext` | overdue |
| 46 | `gettext` | postponed |
| 47 | `gettext` | Status |
| 48 | `gettext` | You are subscribed to a new office memo |
| 49 | `gettext` | reviewed |
| 50 | `gettext` | unreviewed |
| 51 | `gettext` | The office memo was written |
| 52 | `gettext` | You've received a office memo |
| 121 | `gettext` | Your office memo has been deleted |
| 188 | `gettext` | Change subscribers |
| 191 | `gettext` | Additional information |
| 398 | `gettext` | View the task |
| 402 | `gettext` | View the project |
| 474 | `gettext` | subscribers |

### `tasks/site/projectadmin.py`
*Phân loại: Django ModelAdmin & Site Config* — **1 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 17 | `gettext` | Acquainted with the project |

### `tasks/site/taskadmin.py`
*Phân loại: Django ModelAdmin & Site Config* — **10 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 40 | `gettext` | The task was created |
| 41 | `gettext` | The subtask was created |
| 42 | `gettext` | The subtask |
| 260 | `gettext` | later than due date of parent task. |
| 351 | `gettext` | Main task |
| 363 | `gettext` | Lead time |
| 370 | `gettext` | Lead time |
| 379 | `gettext` | Create subtask |
| 380 | `gettext` | Create subtask |
| 383 | `gettext` | Completed |

### `tasks/site/tasksbasemodeladmin.py`
*Phân loại: Django ModelAdmin & Site Config* — **21 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 46 | `gettext` | You have been assigned as the task co-owner |
| 47 | `gettext` | Due date |
| 50 | `gettext` | The task is closed |
| 51 | `gettext` | The subtask is closed |
| 57 | `gettext` | The project is closed |
| 58 | `gettext` | View chat messages |
| 60 | `gettext` | You are subscribed to a new task |
| 61 | `gettext` | You have a new task assigned |
| 167 | `gettext` | Change responsible |
| 176 | `gettext` | Change subscribers |
| 217 | `gettext` | Change subscribers |
| 221 | `gettext` | Add tags |
| 228 | `gettext` | Additional information |
| 466 | `gettext` | Priority |
| 470 | `gettext` | Low |
| 471 | `gettext` | Middle |
| 472 | `gettext` | High |
| 474 | `gettext` | Priority |
| 479 | `gettext` | responsible |
| 483 | `gettext` | subscribers |
| 509 | `gettext` | Attach files |

### `tasks/templates/admin/tasks/memo/change_form_object_tools.html`
*Phân loại: Django Admin Templates* — **3 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 8 | `trans_tag` | View the deal |
| 14 | `trans_tag` | View the task |
| 21 | `trans_tag` | View the project |

### `tasks/templates/admin/tasks/memo/submit_line.html`
*Phân loại: Django Admin Templates* — **7 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 5 | `trans_tag` | Create task |
| 6 | `trans_tag` | Create project |
| 8 | `trans_tag` | Save |
| 9 | `trans_tag` | Save and continue editing |
| 9 | `trans_tag` | Save and view |
| 12 | `trans_tag` | Close |
| 16 | `trans_tag` | Delete |

### `tasks/templates/admin/tasks/project/submit_line.html`
*Phân loại: Django Admin Templates* — **6 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 4 | `trans_tag` | Save |
| 5 | `trans_tag` | Save and continue editing |
| 5 | `trans_tag` | Save and view |
| 6 | `trans_tag` | Create task |
| 9 | `trans_tag` | Close |
| 13 | `trans_tag` | Delete |

### `tasks/templates/admin/tasks/task/change_form_object_tools.html`
*Phân loại: Django Admin Templates* — **3 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 6 | `trans_tag` | Create subtask |
| 14 | `trans_tag` | View the project |
| 21 | `trans_tag` | View main task |

### `tasks/templates/admin/tasks/task/submit_line.html`
*Phân loại: Django Admin Templates* — **9 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 4 | `trans_tag` | Mark the task as completed and save. |
| 4 | `title_attr` | {% translate |
| 6 | `trans_tag` | Create subtask |
| 9 | `trans_tag` | Create project |
| 13 | `trans_tag` | Save |
| 14 | `trans_tag` | Save and continue editing |
| 14 | `trans_tag` | Save and view |
| 17 | `trans_tag` | Close |
| 21 | `trans_tag` | Delete |

### `templates/admin/auth/group/change_list_object_tools.html`
*Phân loại: Django Admin Templates* — **3 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 12 | `trans_tag` | Creates a copy of the department |
| 12 | `title_attr` | {% translate |
| 13 | `trans_tag` | Copy department |

### `templates/admin/auth/user/change_list_object_tools.html`
*Phân loại: Django Admin Templates* — **3 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 12 | `trans_tag` | Transfer of a manager to another department |
| 12 | `title_attr` | {% translate |
| 13 | `trans_tag` | Transfer of a manager |

### `templates/admin/base.html`
*Phân loại: Django Admin Templates* — **6 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 35 | `trans_tag` | Skip to main content |
| 50 | `trans_tag` | Welcome, |
| 58 | `trans_tag` | View site |
| 67 | `trans_tag` | Change password |
| 71 | `trans_tag` | Log out |
| 86 | `aria_label` | {% translate |

### `templates/admin/color_theme_toggle.html`
*Phân loại: Django Admin Templates* — **3 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 3 | `trans_tag` | Toggle theme (current theme: auto) |
| 4 | `trans_tag` | Toggle theme (current theme: light) |
| 5 | `trans_tag` | Toggle theme (current theme: dark) |

### `templates/admin/crm/deal/deal_cockpit.html`
*Phân loại: Deal Cockpit & CRM Deals* — **109 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 22 | `trans_tag` | Trạng thái hoạt động của Deal Cockpit |
| 22 | `aria_label` | {% translate |
| 33 | `trans_tag` | Đang nạp dữ liệu phân tích AI và biến động đề xuất của Deal... |
| 40 | `trans_tag` | Deal Mới Khởi Tạo |
| 42 | `trans_tag` | Hồ sơ deal này chưa ghi nhận lịch sử tương tác hoặc ghi chú trao đổi. Trợ lý AI sẽ tự động phân tích khi có dữ liệu mới. |
| 49 | `trans_tag` | Dịch Vụ AI Tạm Thời Không Khả Dụng |
| 51 | `trans_tag` | Sidecar offline hoặc trả về NO_RELEVANT_KNOWLEDGE. Bạn vẫn có thể thao tác quản trị bình thường trên form CRM. |
| 58 | `trans_tag` | Truy Cập Bị Giới Hạn |
| 60 | `trans_tag` | Bạn không thuộc bộ phận quản lý hồ sơ này hoặc không đủ thẩm quyền xem các đề xuất chuyên sâu. |
| 67 | `trans_tag` | Cảnh Báo Xung Đột Phiên Bản (Stale Revision) |
| 69 | `trans_tag` | Deal has been updated by another user. Please reload. |
| 72 | `trans_tag` | Tải lại trang |
| 79 | `trans_tag` | Chế Độ Dự Phòng Cục Bộ (Degraded Mode) |
| 81 | `trans_tag` | Kết quả được suy luận từ tri thức cục bộ với độ tin cậy thấp. Vui lòng xác minh kỹ trước khi ra quyết định. |
| 88 | `trans_tag` | Thao Tác Thành Công |
| 90 | `trans_tag` | Đề xuất đã được khởi tạo thành công và đang chuyển sang quy trình phê duyệt kép. |
| 97 | `trans_tag` | Cần Quản Trị Viên Chú Ý (NEEDS_ATTENTION) |
| 99 | `trans_tag` | Hệ thống gặp sự cố không xác định khi phân tích dữ liệu Deal. Hồ sơ đã được đánh dấu chuyển sang trạng thái cần rà soát. |
| 108 | `trans_tag` | Thông tin thương mại và hồ sơ Deal |
| 108 | `aria_label` | {% translate |
| 117 | `trans_tag` | Mã định danh Ticket |
| 117 | `title_attr` | {% translate |
| 127 | `trans_tag` | Đề xuất Đóng Deal |
| 135 | `trans_tag` | Chủ sở hữu Deal |
| 143 | `trans_tag` | Chưa phân công |
| 149 | `trans_tag` | Giai đoạn hiện tại |
| 157 | `trans_tag` | Giá trị thương mại |
| 167 | `trans_tag` | Ngày dự kiến đóng |
| 175 | `trans_tag` | Ngày chốt thắng (Win Date) |
| 183 | `trans_tag` | Bộ phận quản lý |
| 195 | `trans_tag` | Tiến trình phê duyệt Deal |
| 195 | `aria_label` | {% translate |
| 199 | `trans_tag` | Quy Trình Phê Duyệt Kép (Dual-Approval Stepper) |
| 216 | `trans_tag` | Bước 1: Trưởng bộ phận |
| 217 | `trans_tag` | Đã chấp thuận |
| 250 | `trans_tag` | Bước 2: Chủ sở hữu / Quản trị viên |
| 251 | `trans_tag` | Đang chờ ký duyệt |
| 265 | `trans_tag` | Cần chữ ký hoàn tất bước chuyển đổi |
| 277 | `trans_tag` | Trạng thái phê duyệt: Trưởng phòng đã chấp thuận bước 1. Đang chờ Chủ sở hữu ký duyệt bước 2. |
| 291 | `trans_tag` | Tóm Tắt Bối Cảnh Deal Từ AI (Synthesized Brief) |
| 299 | `trans_tag` | Độ tin cậy cao: 85% từ các bằng chứng trích dẫn đã xác thực |
| 299 | `aria_label` | {% translate |
| 304 | `trans_tag` | ĐỘ TIN CẬY: 85% (HIGH CONFIDENCE) |
| 314 | `trans_tag` | Căn cứ trích dẫn (Citations): |
| 326 | `trans_tag` | Xem chi tiết căn cứ DOC-SLA-001 |
| 326 | `aria_label` | {% translate |
| 340 | `trans_tag` | Xem chi tiết căn cứ INTERACTION-EMAIL-45 |
| 340 | `aria_label` | {% translate |
| 360 | `trans_tag` | Khuyến Nghị Hành Động Kế Tiếp (Next-Step Action Draft) |
| 362 | `trans_tag` | BẢN THẢO CHỈ ĐỌC |
| 373 | `trans_tag` | Lý do: |
| 380 | `trans_tag` | INVAR-P10-01: Thao tác điền dữ liệu chỉ diễn ra ở phía client, TUYỆT ĐỐI không ghi vào CSDL. |
| 389 | `trans_tag` | Điền nội dung khuyến nghị vào trường next_step của form Admin |
| 389 | `title_attr` | {% translate |
| 391 | `trans_tag` | Apply to Form (Điền vào Form) |
| 407 | `trans_tag` | So Sánh Biến Động Đề Xuất (Visual Stage Transition Diff) |
| 412 | `trans_tag` | Ẩn các trường không đổi (Alt+D) |
| 424 | `trans_tag` | GIAI ĐOẠN BÁN HÀNG THƯỜNG (ORDINARY STAGE) — RỦI RO MEDIUM/HIGH |
| 432 | `trans_tag` | GIAI ĐOẠN THÀNH CÔNG (SUCCESS STAGE) — RỦI RO CRITICAL (CẦN PHÊ DUYỆT KÉP) |
| 440 | `trans_tag` | THÀNH CÔNG CÓ ĐIỀU KIỆN (CONDITIONAL SUCCESS) — RỦI RO CRITICAL (CẦN PHÊ DUYỆT KÉP) |
| 445 | `trans_tag` | Bảng so sánh chi tiết biến động Deal |
| 445 | `aria_label` | {% translate |
| 448 | `trans_tag` | Trường dữ liệu |
| 449 | `trans_tag` | Giá trị hiện tại trong DB |
| 450 | `trans_tag` | Giá trị đề xuất thay đổi |
| 457 | `trans_tag` | Giai đoạn (Stage) |
| 458 | `trans_tag` | SỬA ĐỔI |
| 461 | `trans_tag` | Giá trị cũ: Discovery |
| 461 | `aria_label` | {% translate |
| 464 | `trans_tag` | Giá trị mới đề xuất: Proposal Review |
| 464 | `aria_label` | {% translate |
| 471 | `trans_tag` | Ngày chốt thắng (Win Date) |
| 472 | `trans_tag` | THÊM MỚI |
| 478 | `trans_tag` | Gán ngày hiện tại |
| 478 | `aria_label` | {% translate |
| 485 | `trans_tag` | Số tiền (Amount) |
| 486 | `trans_tag` | GIỮ NGUYÊN |
| 510 | `trans_tag` | Lịch Sử Phê Duyệt & Quản Trị (Governance Audit Trail) |
| 512 | `trans_tag` | IMMUTABLE AUDIT LOG |
| 522 | `trans_tag` | Trưởng phòng |
| 526 | `trans_tag` | Chấp thuận đề xuất chuyển giai đoạn sang Proposal Review sau khi thẩm định hợp đồng. |
| 541 | `trans_tag` | Khởi tạo ActionProposal CRM_UPDATE_DEAL_STAGE dựa trên phân tích tương tác khách hàng. |
| 571 | `trans_tag` | Đề Xuất Đóng Deal (Close Deal Proposal) |
| 577 | `trans_tag` | Đóng hộp thoại đề xuất |
| 577 | `aria_label` | {% translate |
| 587 | `trans_tag` | QUY CHUẨN ĐỘC LẬP THANH TOÁN (DEAL-01 & DEAL-02) |
| 590 | `trans_tag` | Lưu ý quan trọng trước khi gửi đề xuất đóng Deal: |
| 592 | `trans_tag` | Chốt thắng (Won) không tự động ghi nhận thanh toán (win_closing_date ≠ payment received) và không tự sinh Payment mới. |
| 593 | `trans_tag` | Chốt bại (Lost) bảo tồn toàn bộ thanh toán đã thu (status= |
| 594 | `trans_tag` | BẢO VỆ PHÊ DUYỆT: |
| 594 | `trans_tag` | TUYỆT ĐỐI không có nút tự động đóng deal lập tức. Mọi hành động đóng deal bắt buộc tạo ActionProposal chờ phê duyệt kép. |
| 601 | `trans_tag` | Kết quả đóng Deal: |
| 605 | `trans_tag` | Thành công (Won) |
| 609 | `trans_tag` | Thất bại (Lost) |
| 615 | `trans_tag` | Lý do đóng Deal: |
| 617 | `trans_tag` | Chọn lý do chuẩn hóa |
| 618 | `trans_tag` | Ký kết hợp đồng đầy đủ |
| 619 | `trans_tag` | Khách hàng duyệt báo giá chính thức |
| 620 | `trans_tag` | Vượt quá ngân sách khách hàng |
| 621 | `trans_tag` | Chọn nhà cung cấp đối thủ |
| 626 | `trans_tag` | Ghi chú & Lý do chi tiết: |
| 630 | `trans_tag` | Nhập lý do chi tiết giải trình cho Trưởng bộ phận và Chủ sở hữu... |
| 630 | `placeholder` | {% translate |
| 638 | `trans_tag` | Hủy bỏ |
| 641 | `trans_tag` | Tạo Đề Xuất Đóng Deal (Submit Proposal) |
| 669 | `trans_tag` | Căn cứ Xác minh: |
| 675 | `trans_tag` | Đóng bảng chi tiết trích dẫn |
| 675 | `aria_label` | {% translate |
| 687 | `trans_tag` | Đang nạp trích đoạn căn cứ... |

### `templates/admin/crm_date_filter.html`
*Phân loại: Django Admin Templates* — **3 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 18 | `trans_tag` | Specify dates |
| 23 | `label` | : |
| 29 | `label` | : |

### `templates/admin/dashboards/admin_dashboard.html`
*Phân loại: CRM Dashboards* — **19 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 7 | `trans_tag` | Bàn làm việc Quản trị (Admin Operations) |
| 10 | `trans_tag` | Hệ thống Trực tuyến |
| 18 | `trans_tag` | Tổng Giao dịch Hệ thống |
| 23 | `trans_tag` | Toàn bộ giao dịch CRM |
| 27 | `trans_tag` | Tổng Nhiệm vụ |
| 32 | `trans_tag` | Nhiệm vụ trên hệ thống |
| 36 | `trans_tag` | Khách hàng tiềm năng |
| 41 | `trans_tag` | Tổng Leads toàn hệ thống |
| 45 | `trans_tag` | Nhiệm vụ Quá hạn |
| 48 | `trans_tag` | quá hạn |
| 50 | `trans_tag` | Cần rà soát |
| 59 | `trans_tag` | Danh mục Quản trị & Cấu hình Ứng dụng |
| 68 | `trans_tag` | Xem ứng dụng |
| 68 | `trans_tag` | Chi tiết |
| 68 | `title_attr` | {% translate |
| 87 | `trans_tag` | Thêm |
| 87 | `title_attr` | {% translate |
| 99 | `trans_tag` | Không có dữ liệu ứng dụng. |

### `templates/admin/dashboards/chief_dashboard.html`
*Phân loại: CRM Dashboards* — **24 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 7 | `trans_tag` | Bàn làm việc Điều hành (Executive Desk) |
| 17 | `trans_tag` | Tổng Giao dịch Phòng ban |
| 22 | `trans_tag` | Toàn bộ giao dịch trong phạm vi |
| 26 | `trans_tag` | Khách hàng tiềm năng |
| 31 | `trans_tag` | Trong phạm vi phòng ban |
| 35 | `trans_tag` | Yêu cầu Tiếp nhận |
| 38 | `trans_tag` | yêu cầu |
| 40 | `trans_tag` | Hàng đợi CSKH phòng ban |
| 48 | `trans_tag` | Tổng quan Pipeline Phòng ban |
| 49 | `trans_tag` | Giai đoạn cấu hình động |
| 78 | `trans_tag` | Giao dịch Phòng ban Gần đây |
| 79 | `trans_tag` | Mới nhất theo thời điểm tạo |
| 84 | `trans_tag` | Giao dịch |
| 85 | `trans_tag` | Người phụ trách |
| 86 | `trans_tag` | Giai đoạn |
| 87 | `trans_tag` | Giá trị |
| 111 | `trans_tag` | Danh mục Chức năng Được cấp quyền |
| 120 | `trans_tag` | Xem ứng dụng |
| 120 | `trans_tag` | Chi tiết |
| 120 | `title_attr` | {% translate |
| 139 | `trans_tag` | Thêm |
| 139 | `title_attr` | {% translate |
| 151 | `trans_tag` | Không có dữ liệu ứng dụng. |

### `templates/admin/dashboards/general_dashboard.html`
*Phân loại: CRM Dashboards* — **9 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 6 | `trans_tag` | Bàn làm việc Tổng quan |
| 9 | `trans_tag` | Trực tuyến |
| 20 | `trans_tag` | Xem ứng dụng |
| 20 | `trans_tag` | Chi tiết |
| 20 | `title_attr` | {% translate |
| 39 | `trans_tag` | Thêm |
| 39 | `title_attr` | {% translate |
| 51 | `trans_tag` | Bạn không có quyền truy cập ứng dụng nào trong phạm vi hiện hành. |

### `templates/admin/dashboards/operator_dashboard.html`
*Phân loại: CRM Dashboards* — **16 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 7 | `trans_tag` | Bàn làm việc Tiếp nhận & CSKH (Operator Desk) |
| 17 | `trans_tag` | Hàng đợi Tiếp nhận (Intake Queue) |
| 20 | `trans_tag` | yêu cầu |
| 22 | `trans_tag` | Yêu cầu trong phòng ban |
| 30 | `trans_tag` | Yêu cầu Tiếp nhận Gần đây |
| 31 | `trans_tag` | Sắp xếp theo thời gian đến |
| 36 | `trans_tag` | Tên yêu cầu |
| 37 | `trans_tag` | Thời điểm tạo |
| 59 | `trans_tag` | Danh mục Chức năng Được cấp quyền |
| 68 | `trans_tag` | Xem ứng dụng |
| 68 | `trans_tag` | Chi tiết |
| 68 | `title_attr` | {% translate |
| 87 | `trans_tag` | Thêm |
| 87 | `title_attr` | {% translate |
| 99 | `trans_tag` | Không có dữ liệu ứng dụng. |

### `templates/admin/dashboards/sales_dashboard.html`
*Phân loại: CRM Dashboards* — **24 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 7 | `trans_tag` | Bàn làm việc Kinh doanh (Sales Workspace) |
| 15 | `trans_tag` | Tạo Giao dịch |
| 17 | `trans_tag` | Thêm Lead |
| 30 | `trans_tag` | Giao dịch đang phụ trách |
| 35 | `trans_tag` | Thuộc sở hữu hoặc đồng sở hữu |
| 39 | `trans_tag` | Khách hàng tiềm năng |
| 44 | `trans_tag` | Trong phạm vi phân quyền |
| 52 | `trans_tag` | Tiến độ Pipeline Bán hàng |
| 53 | `trans_tag` | Giai đoạn cấu hình động |
| 82 | `trans_tag` | Giao dịch cần thực hiện bước kế tiếp |
| 83 | `trans_tag` | Sắp xếp theo hạn chót |
| 88 | `trans_tag` | Giao dịch |
| 89 | `trans_tag` | Hành động kế tiếp |
| 90 | `trans_tag` | Hạn chót |
| 91 | `trans_tag` | Giai đoạn |
| 92 | `trans_tag` | Giá trị |
| 117 | `trans_tag` | Danh mục Chức năng Được cấp quyền |
| 126 | `trans_tag` | Xem ứng dụng |
| 126 | `trans_tag` | Chi tiết |
| 126 | `title_attr` | {% translate |
| 145 | `trans_tag` | Thêm |
| 145 | `title_attr` | {% translate |
| 157 | `trans_tag` | Chưa có ứng dụng nào được phân quyền trong phạm vi hiện hành. |

### `templates/admin/dashboards/task_dashboard.html`
*Phân loại: CRM Dashboards* — **21 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 7 | `trans_tag` | Bàn làm việc Công việc & Dự án (Task Desk) |
| 17 | `trans_tag` | Nhiệm vụ đang phụ trách |
| 20 | `trans_tag` | nhiệm vụ |
| 22 | `trans_tag` | Trong phạm vi quyền hạn |
| 26 | `trans_tag` | Nhiệm vụ quá hạn |
| 29 | `trans_tag` | quá hạn |
| 31 | `trans_tag` | Cần xử lý ưu tiên |
| 39 | `trans_tag` | Danh sách Nhiệm vụ Cần xử lý |
| 40 | `trans_tag` | Sắp xếp theo hạn chót |
| 45 | `trans_tag` | Nhiệm vụ |
| 46 | `trans_tag` | Hạn chót |
| 47 | `trans_tag` | Giai đoạn |
| 48 | `trans_tag` | Độ ưu tiên |
| 72 | `trans_tag` | Danh mục Chức năng Được cấp quyền |
| 81 | `trans_tag` | Xem ứng dụng |
| 81 | `trans_tag` | Chi tiết |
| 81 | `title_attr` | {% translate |
| 100 | `trans_tag` | Thêm |
| 100 | `title_attr` | {% translate |
| 112 | `trans_tag` | Không có dữ liệu ứng dụng. |

### `templates/admin/includes/ai_copilot_drawer.html`
*Phân loại: AI Copilot Drawer & Guidance* — **40 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 22 | `trans_tag` | Axiom Cited Sales Guidance |
| 23 | `trans_tag` | Agent 4 Sales Intelligence · GraphRAG Grounded |
| 30 | `trans_tag` | Đóng ngăn trợ lý AI Copilot |
| 30 | `aria_label` | {% translate |
| 31 | `trans_tag` | Đóng ngăn trợ lý |
| 31 | `title_attr` | {% translate |
| 39 | `trans_tag` | Phạm vi: Toàn hệ thống (General) |
| 47 | `trans_tag` | Bằng chứng trích dẫn đầy đủ, độ bất định thấp nhất |
| 47 | `aria_label` | {% translate |
| 53 | `trans_tag` | ĐÃ XÁC THỰC (VERIFIED) |
| 58 | `trans_tag` | Gợi ý câu hỏi nhanh |
| 58 | `aria_label` | {% translate |
| 59 | `trans_tag` | Chính sách cam kết SLA hỗ trợ 24/7 |
| 60 | `trans_tag` | Chính sách SLA |
| 62 | `trans_tag` | Sản phẩm đề xuất phù hợp với nhu cầu khách hàng |
| 63 | `trans_tag` | Sản phẩm đề xuất |
| 65 | `trans_tag` | Chính sách chiết khấu và thanh toán |
| 66 | `trans_tag` | Chiết khấu & Giá |
| 68 | `trans_tag` | Quy định bảo mật và tích hợp hệ thống |
| 69 | `trans_tag` | Bảo mật & Tích hợp |
| 88 | `trans_tag` | Dự thảo phù hợp sản phẩm |
| 88 | `aria_label` | {% translate |
| 101 | `trans_tag` | Nhập câu hỏi về chính sách, sản phẩm, SLA (Enter để gửi)... |
| 101 | `placeholder` | {% translate |
| 102 | `trans_tag` | Câu hỏi cho Trợ lý Tri thức |
| 102 | `aria_label` | {% translate |
| 110 | `trans_tag` | Tạo dự thảo phân tích phù hợp sản phẩm chỉ đọc |
| 110 | `title_attr` | {% translate |
| 112 | `trans_tag` | Đề xuất Sản phẩm (Draft) |
| 119 | `trans_tag` | Gửi câu hỏi |
| 119 | `aria_label` | {% translate |
| 121 | `trans_tag` | Tra cứu |
| 145 | `trans_tag` | Căn cứ Xác minh: |
| 151 | `trans_tag` | Đóng bảng chi tiết trích dẫn |
| 151 | `aria_label` | {% translate |
| 163 | `trans_tag` | Đang nạp trích đoạn an toàn... |
| 167 | `trans_tag` | Trích dẫn được xác thực trực tiếp qua GraphRAG Index và kiểm tra đối chiếu mã băm SHA-256 live hash trước khi tổng hợ... |
| 178 | `trans_tag` | Mở Axiom AI Copilot |
| 178 | `aria_label` | {% translate |
| 183 | `trans_tag` | AI Copilot |

### `templates/admin/includes/ai_proposals_modal.html`
*Phân loại: Django Admin Templates* — **25 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 11 | `trans_tag` | Hàng đợi Phê duyệt Đề xuất AI (Action Proposals) |
| 12 | `trans_tag` | Theo chính sách an toàn: Mọi thao tác ghi dữ liệu CRM quan trọng đều phải được nhân sự có thẩm quyền phê duyệt trước ... |
| 14 | `button_text` | &times; |
| 18 | `trans_tag` | Tất cả đề xuất |
| 19 | `trans_tag` | Bán hàng (Agent 4) |
| 20 | `trans_tag` | Vận hành & Dedup (Agent 3) |
| 21 | `trans_tag` | Công việc (Agent 5) |
| 35 | `trans_tag` | Độ tin cậy: |
| 42 | `trans_tag` | Phát hiện đối tượng khách hàng trùng lặp cần gộp (Request Dedup) |
| 51 | `trans_tag` | Dữ liệu hiện tại (Before) |
| 65 | `trans_tag` | Đề xuất sau khi duyệt (Proposed After) |
| 84 | `trans_tag` | Từ chối |
| 88 | `trans_tag` | Chấp thuận & Ghi sổ (Approve) |
| 102 | `trans_tag` | Độ tin cậy: |
| 109 | `trans_tag` | Đề xuất nâng giai đoạn Deal #104 |
| 118 | `trans_tag` | Giai đoạn hiện tại (Stage) |
| 132 | `trans_tag` | Đề xuất cập nhật (Proposed) |
| 151 | `trans_tag` | Từ chối |
| 155 | `trans_tag` | Chấp thuận & Nâng Stage |
| 169 | `trans_tag` | Độ tin cậy: |
| 176 | `trans_tag` | Phân rã Công văn #12 thành 3 đầu việc thực thi cho các bộ phận |
| 211 | `trans_tag` | Từ chối |
| 215 | `trans_tag` | Chấp thuận & Tạo 3 Tasks |
| 226 | `trans_tag` | Tất cả đề xuất AI đã được xử lý! |
| 227 | `trans_tag` | Hiện tại không có đề xuất nào đang chờ phê duyệt. Hệ sinh thái AI Agent tiếp tục giám sát ngầm theo chính sách. |

### `templates/admin/includes/handoff_banner.html`
*Phân loại: Django Admin Templates* — **6 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 7 | `trans_tag` | Hệ sinh thái Multi-AI Agent: |
| 8 | `trans_tag` | AI đang hỗ trợ tự động (HITL Gated) |
| 13 | `trans_tag` | Chính sách kiểm soát: |
| 18 | `trans_tag` | Đề xuất chờ duyệt: |
| 25 | `trans_tag` | Nhân sự tiếp quản |
| 29 | `trans_tag` | Xem hàng đợi duyệt (3) |

### `templates/admin/nav_sidebar.html`
*Phân loại: Django Admin Templates* — **28 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 2 | `trans_tag` | Toggle navigation |
| 2 | `aria_label` | {% translate |
| 3 | `aria_label` | {% translate |
| 8 | `trans_tag` | Tìm kiếm chức năng… |
| 8 | `placeholder` | {% translate |
| 9 | `trans_tag` | Filter navigation items |
| 9 | `aria_label` | {% translate |
| 18 | `trans_tag` | Tổng quan |
| 27 | `trans_tag` | Bàn làm việc |
| 51 | `trans_tag` | Add |
| 51 | `title_attr` | {% translate |
| 68 | `trans_tag` | CRM & Bán hàng |
| 106 | `trans_tag` | Add |
| 106 | `title_attr` | {% translate |
| 123 | `trans_tag` | Công việc & Phối hợp |
| 147 | `trans_tag` | Add |
| 147 | `title_attr` | {% translate |
| 164 | `trans_tag` | AI Agent & Giám sát |
| 174 | `trans_tag` | Duyệt đề xuất AI |
| 186 | `trans_tag` | Bàn giao & Handoff |
| 199 | `trans_tag` | Cơ sở tri thức (KB) |
| 210 | `trans_tag` | Add |
| 210 | `title_attr` | {% translate |
| 227 | `trans_tag` | Hệ thống & Cấu hình |
| 255 | `trans_tag` | Add |
| 255 | `title_attr` | {% translate |
| 288 | `trans_tag` | Add |
| 288 | `title_attr` | {% translate |

### `templates/crm_help_link.html`
*Phân loại: Root Base & Shared Templates* — **1 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 3 | `title_attr` | {% translate |

### `templates/language_chooser.html`
*Phân loại: Root Base & Shared Templates* — **3 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 7 | `trans_tag` | Select language |
| 9 | `trans_tag` | Select language |
| 9 | `aria_label` | {% translate |

### `voip/models.py`
*Phân loại: Django Models (verbose_name & help_text)* — **17 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 9 | `gettext` | PBX extension |
| 10 | `gettext` | SIP connection |
| 11 | `gettext` | Virtual phone number |
| 21 | `gettext` | Type |
| 25 | `gettext` | Active |
| 29 | `gettext` | Number |
| 33 | `gettext` | Caller ID |
| 42 | `gettext` | Provider |
| 43 | `gettext` | Specify VoIP service provider |
| 49 | `gettext` | Owner |

### `voip/templates/voip/connection.html`
*Phân loại: Voip App Templates* — **2 chuỗi**

| Dòng | Loại | Văn bản gốc (English / Context) |
|------|------|---------------------------------|
| 10 | `trans_tag` | Please select what |
| 23 | `trans_tag` | Submit |

