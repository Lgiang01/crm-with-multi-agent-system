# Tài liệu kỹ thuật Multi-Agent CRM

## Trạng thái

**TO-BE architecture — chưa triển khai.** Bộ tài liệu này là chuẩn thiết kế cho hiện đại hóa CRM; không phải bằng chứng rằng LangGraph, Gemini, PostgreSQL, pgvector, Celery, Django Ninja, `agent_runtime`, hay các service layer đã có trong repository.

## Quy ước sự thật

| Nhãn | Ý nghĩa | Bằng chứng bắt buộc |
|---|---|---|
| **AS-IS** | Hành vi đang có | Source, migration, test hoặc cấu hình hiện hữu |
| **TARGET** | Thiết kế đã chốt, chưa có code | Phase, prerequisite và release gate |
| **GATE** | Điều kiện mở phase hoặc auto-action | Test/eval/ops evidence có thể kiểm chứng |

Không dùng `TARGET` làm căn cứ vận hành production. Chỉ code, migration, test và deploy config mới xác nhận tính năng đã ship.

## AS-IS đã xác minh

- Django MVT/Django Admin; database mặc định là SQLite: `webcrm/settings.py:27-45`.
- Installed apps gồm `crm`, `tasks`, `massmail`, `analytics`, `help`, `chat`, `voip`, `common`, `settings`, `quality`; chưa có `agent_runtime`: `webcrm/settings.py:104-122`.
- Request/contact/lead/deal side effects hiện tập trung trong Admin flows, đặc biệt `crm/site/requestadmin.py:256` và `crm/site/dealadmin.py:419`.
- Task, IMAP và massmail có background/thread logic hiện hữu; chưa dùng Celery. Massmail sender có daily limit và pause ngẫu nhiên 15–35 giây: `massmail/utils/sendmassmail.py:82`.
- VoIP Zadarma có webhook call-end; webhook hiện bỏ qua `NOTIFY_RECORD`: `voip/views/voipwebhook.py:22`.

## TARGET đã chốt

```text
Django CRM control plane
  authenticated identity · permission · AgentRun · proposal/policy/audit
  domain-service execution · outbox · CRM source of truth
        ↕ versioned authenticated contracts
LLM sidecar
  LangGraph execution · Gemini reasoning · read/proposal only
        ↕
Google Gemini API
```

- PostgreSQL + pgvector là **target migration**, không phải database hiện tại.
- LLM sidecar không kết nối trực tiếp CRM database, ORM hay ModelAdmin.
- Django control plane giữ permission, policy, durable business state, audit và execution.
- Gemini chỉ reasoning, structured output và tool proposal; không tự thực thi mutation.
- Mọi external send, payment, close/won/lost deal, delete/merge record luôn yêu cầu approval.

## Cấu trúc tài liệu hệ thống

### 1. Kiến Trúc & Đặc Tả Multi-Agent AI (TARGET)

| Tài liệu | Mục đích |
|---|---|
| [multi_agent_crm_upgrade_specification.md](multi_agent_crm_upgrade_specification.md) | Master TO-BE architecture, migration, rollout và release gates |
| [modules_and_dataflows.md](modules_and_dataflows.md) | AS-IS seams, TARGET contracts, dataflows và API boundary |
| [personas_and_use_cases.md](personas_and_use_cases.md) | Personas, policy matrix, UAT và acceptance gates |
| [agents/README.md](agents/README.md) | Capability topology, phase và shared invariants của 9 Agent |
| [agents/agent_0_supervisor.md](agents/agent_0_supervisor.md) | TARGET policy/audit control plane |
| [agents/agent_1_orchestrator.md](agents/agent_1_orchestrator.md) | TARGET ingress, sidecar orchestration, approval/resume |
| [langgraph_sidecar_execution.md](langgraph_sidecar_execution.md) | TARGET StateGraph, checkpoint, approval/resume và Agent 0–8 capability boundary |
| [agents/agent_2_graphrag_knowledge.md](agents/agent_2_graphrag_knowledge.md) | TARGET GraphRAG-lite/index lifecycle |
| [plans/README.md](plans/README.md) | Canonical versioned phase packets và release evidence |
| [plans/README.md](../plans/README.md) | Thư mục kế hoạch thực thi chuẩn tắc và bằng chứng bàn giao |
| [agents/agent_3_operations.md](agents/agent_3_operations.md) | TARGET Request/Deal/NLQ capability |
| [agents/agent_4_sales_intelligence.md](agents/agent_4_sales_intelligence.md) | TARGET scoring/NBA capability |
| [agents/agent_5_task_management.md](agents/agent_5_task_management.md) | TARGET memo/task/workload capability |
| [agents/agent_6_omnichannel_copilot.md](agents/agent_6_omnichannel_copilot.md) | TARGET conversation/handoff/copilot capability |
| [agents/agent_7_voip_telephony.md](agents/agent_7_voip_telephony.md) | TARGET Phase 3B telephony capability |
| [agents/agent_8_marketing.md](agents/agent_8_marketing.md) | TARGET approval-gated marketing capability |
| [feature-execution-roadmap.md](feature-execution-roadmap.md) | Unified execution plan entrypoint, persona outcomes and release gates |

### 2. Phân Hệ CRM Nền Tảng Hiện Hữu (AS-IS Core CRM)

Toàn bộ tài liệu kỹ thuật, hướng dẫn vận hành và cẩm nang triển khai của nền tảng Django-CRM nguyên khối được quy hoạch tại [docs/core-crm/](core-crm/README.md):

| Tài liệu | Mục đích |
|---|---|
| [core-crm/README.md](core-crm/README.md) | Bản đồ điều hướng và tổng mục lục tài liệu CRM nền tảng |
| [core-crm/crm_system_overview.md](core-crm/crm_system_overview.md) | Tổng quan hệ thống CRM, bộ lọc, phân quyền RBAC & tìm kiếm |
| [core-crm/installation_and_configuration_guide.md](core-crm/installation_and_configuration_guide.md) | Hướng dẫn cài đặt & cấu hình môi trường Production (Linux, NGINX, Gunicorn, PostgreSQL, Redis) |
| [core-crm/django-crm_user_guide.md](core-crm/django-crm_user_guide.md) | Cẩm nang người dùng cuối toàn diện cho các vai trò vận hành |
| [core-crm/crm_app_features.md](core-crm/crm_app_features.md) | Chi tiết phân hệ CRM lõi: Request, Lead, Contact, Company, Deal, Payment, Shipment |
| [core-crm/django-crm_task_features.md](core-crm/django-crm_task_features.md) | Chi tiết phân hệ Quản lý công việc phân cấp (Tasks, Subtasks, Projects) |
| [core-crm/django-crm_memo_features.md](core-crm/django-crm_memo_features.md) | Chi tiết phân hệ Tờ trình nội bộ (Office Memos) & Nghị quyết (Resolutions) |
| [core-crm/django-crm_analytics_app_overview.md](core-crm/django-crm_analytics_app_overview.md) | Chi tiết phân hệ Báo cáo thống kê, Phễu chuyển đổi & Ảnh chụp doanh thu định kỳ |

## Delivery order

1. PostgreSQL rehearsal, writer fence, backup/restore proof and controlled cutover.
2. Service extraction with full Admin/non-Admin command parity.
3. Django control plane, sidecar security and Admin governance approval.
4. Read-only SPA/BFF, local knowledge foundation, then Operator/Sales/Chief/Executive feature slices.
5. Human handoff, then one bounded internal action after release gates pass.
6. Marketing, VoIP and global knowledge only under separately approved deferred plans.

## Published delivery status

Trang public status tách khỏi design docs: [docs/site/ai-delivery-status.md](site/ai-delivery-status.md). Nó phải được cập nhật chỉ sau khi code/migration/test evidence tồn tại.

## Non-negotiable gates

- Cross-department authorization denied.
- Duplicate webhook/tool invocation does not repeat write.
- Approval reject/resume is atomic and auditable.
- External message stays draft until authorized send.
- No PII in logs, metrics, prompts beyond approved minimal context.
- Database restore rehearsal succeeds before customer data automation.
