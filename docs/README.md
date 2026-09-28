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

## Thứ tự bàn giao (Delivery order)

1. Diễn tập PostgreSQL, rào chắn dừng ghi (writer fence), bằng chứng sao lưu/phục hồi và chuyển đổi có kiểm soát.
2. Bóc tách service với sự tương đương đầy đủ giữa lệnh Admin và ngoài Admin.
3. Tầng điều khiển Django control plane, bảo mật sidecar và giao diện phê duyệt quản trị Admin.
4. Giao diện SPA/BFF chỉ đọc, nền tảng tri thức cục bộ, sau đó là các lát cắt tính năng cho Vận hành/Kinh doanh/Trưởng bộ phận/Lãnh đạo.
5. Bàn giao cho nhân sự (Human handoff), sau đó là một hành động nội bộ có giới hạn sau khi vượt qua các release gates.
6. Marketing, VoIP và tri thức toàn cục chỉ được triển khai theo các kế hoạch riêng biệt đã được phê duyệt hoãn lại.

## Trạng thái bàn giao đã xuất bản

Trang trạng thái công khai tách biệt khỏi tài liệu thiết kế: [docs/site/ai-delivery-status.md](site/ai-delivery-status.md). Trang này chỉ được cập nhật khi đã có bằng chứng thực tế về mã nguồn/migration/kiểm thử.

## Các chốt chặn bất khả xâm phạm (Non-negotiable gates)

- Từ chối phân quyền chéo giữa các phòng ban.
- Sự kiện webhook/lời gọi công cụ trùng lặp không được phép thực hiện ghi dữ liệu lần hai.
- Thao tác từ chối/tiếp tục phê duyệt phải có tính nguyên tử và có khả năng kiểm toán đầy đủ.
- Tin nhắn gửi ra bên ngoài luôn ở trạng thái bản nháp cho đến khi được con người phê duyệt gửi đi.
- Tuyệt đối không để lộ PII trong logs, metrics, prompts vượt quá ngữ cảnh tối thiểu được cấp phép.
- Diễn tập phục hồi cơ sở dữ liệu phải thành công trước khi áp dụng bất kỳ tự động hóa nào lên dữ liệu khách hàng.
