# KIẾN TRÚC TỔNG THỂ MULTI-AGENT AI SYSTEM & CRM PLATFORM

> Tài liệu hợp nhất toàn diện 8 văn kiện kiến trúc cốt lõi của hệ thống Multi-Agent CRM.

## 📑 Mục Lục Tài Liệu Hợp Nhất (Consolidated Table of Contents)

- [docs/README.md](#source-docs-README-md)
- [docs/multi_agent_crm_upgrade_specification.md](#source-docs-multi_agent_crm_upgrade_specification-md)
- [docs/modules_and_dataflows.md](#source-docs-modules_and_dataflows-md)
- [docs/personas_and_use_cases.md](#source-docs-personas_and_use_cases-md)
- [docs/langgraph_sidecar_execution.md](#source-docs-langgraph_sidecar_execution-md)
- [docs/feature-execution-roadmap.md](#source-docs-feature-execution-roadmap-md)
- [docs/multi_role_ui_dashboard_plan.md](#source-docs-multi_role_ui_dashboard_plan-md)
- [docs/roadmap/ai_adoption_roadmap.md](#source-docs-roadmap-ai_adoption_roadmap-md)

---

<a id="source-docs-README-md"></a>

## 📄 Phần Tài Liệu: `docs/README.md`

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



---

<a id="source-docs-multi_agent_crm_upgrade_specification-md"></a>

## 📄 Phần Tài Liệu: `docs/multi_agent_crm_upgrade_specification.md`

# Đặc tả nâng cấp Django CRM thành Multi-Agent Platform

> **LƯU Ý**: Tài liệu gốc. Xin vui lòng tham khảo bản quy hoạch tổng thể mới nhất tại [ai_adoption_roadmap.md](roadmap/ai_adoption_roadmap.md) bao gồm lộ trình 4 giai đoạn, kiến trúc 4 trụ cột và checklist chuẩn hóa.

## Trạng thái và phạm vi

**TARGET architecture — chưa triển khai.** Tài liệu là kim chỉ nam thiết kế sau audit source CRM và RecSys-MLops. Không được diễn giải các model, API, sidecar, migration, SLO hay tool dưới đây là capability hiện hữu trước khi có code, migration, test và deploy evidence.

## 1. AS-IS đã xác minh

| Mảng | Sự thật hiện hữu | Source |
| --- | --- | --- |
| Web/runtime | Django MVT và Django Admin; WSGI | `webcrm/urls.py:14`, `webcrm/settings.py:155` |
| Database | SQLite mặc định; MySQL/PostgreSQL chỉ là options comment | `webcrm/settings.py:27` |
| CRM mutation | Request/contact/lead flow nằm trong `RequestAdmin`; Deal transition/close nằm trong `DealAdmin` | `crm/site/requestadmin.py:256`, `crm/site/dealadmin.py:419` |
| Permissions | Chief/superoperator/superuser global; operator theo department; owner/co-owner scope | `crm/utils/clarify_permission.py:6` |
| Knowledge source | `Paragraph` có groups, language, draft, verification flags; Product thuộc CRM scope | `help/models.py:89`, `crm/models/product.py:29` |
| Tasks | Active subtask chặn parent close; completed subtasks có thể auto-close parent | `tasks/models/task.py:53`, `tasks/models/task.py:78` |
| Massmail | Sender thread, daily limits, random pause 15–35s; unsubscribe đặt `MassContact.massmail` và recipient `massmail` false | `massmail/utils/sendmassmail.py:82`, `massmail/views/unsubscribes.py:7` |
| VoIP | Zadarma webhook xác thực signature/IP, xử lý call-end, bỏ qua `NOTIFY_RECORD` | `voip/views/voipwebhook.py:22` |

## 2. Bài học từ RecSys-MLops

Tiếp thu kỷ luật kỹ thuật, không sao chép nguyên xi nền tảng hạ tầng:

- Hợp đồng công cụ có phiên bản (versioned tool contracts), xác thực DTO nghiêm ngặt, bản chụp bằng chứng bất biến (immutable evidence snapshots).
- Tính lũy nghiệm (idempotency), máy trạng thái đóng an toàn (fail-closed state machine), trạng thái `NEEDS_ATTENTION` rõ ràng cho các tác vụ có hiệu ứng mơ hồ.
- Manifest cho chỉ mục tri thức, thẩm định staging đa tầng, lưu trữ bằng chứng thăng cấp/rollback.
- Tách biệt quyết định release khỏi việc thay đổi hạ tầng triển khai.

**Không** đưa các control plane phức tạp như Kafka/Flink/Spark/Feast/Kubeflow/KServe/A2A/KEDA/Istio/Jenkins vào giai đoạn ưu tiên máy ảo đơn (VM-first). RecSys-MLops là tài liệu tham khảo triển khai có giá trị, không phải bằng chứng cho thấy toàn bộ tech stack của nó là cần thiết hoặc đã được kiểm chứng trên production cho CRM.

## 3. Quyết định kiến trúc (Architecture decision)

### 3.1 Tô-pô mục tiêu (Target topology)

```text
[Django CRM control plane]
danh tính + phân quyền hiện hữu
AgentRun / ActionProposal / PolicyDecision / ToolInvocation
ranh giới Django domain service + outbox + kiểm toán (audit)
             ↕ hợp đồng có phiên bản, đã xác thực (authenticated, versioned contracts)
[LLM sidecar]
runtime LangGraph + adapter nhà cung cấp Gemini
context chỉ đọc + đề xuất có cấu trúc + không ORM/không truy cập trực tiếp CRM DB
```

### 3.2 Quy tắc sở hữu (Ownership rules)

| Chủ thể (Owner) | Bắt buộc sở hữu | Tuyệt đối không sở hữu |
| --- | --- | --- |
| Django CRM | Tác nhân đã xác thực, quyền hạn bản ghi, trạng thái nghiệp vụ, chính sách, phê duyệt, tính lũy nghiệm, kiểm toán, thao tác ghi thực tế | Vòng lặp suy luận LLM (reasoning loop) |
| LLM sidecar | Định hình context, gọi Gemini, đề xuất hợp lệ schema, checkpoint thực thi | Database CRM, ORM, ModelAdmin, thay đổi dữ liệu bên ngoài |
| Gemini | Suy luận, trích xuất, phân loại, soạn thảo văn bản, đề xuất công cụ | Cấp quyền, phê duyệt chính sách, ghi dữ liệu CRM, chân lý kiểm toán |

### 3.3 Hợp đồng Sidecar (Sidecar contract)

Mỗi request gửi sang sidecar bao gồm `run_id`, `thread_id` do server tạo, phạm vi năng lực tác nhân, phiên bản tool registry, context chỉ đọc đã làm sạch, và thời hạn xử lý (deadline). Sidecar trả về đề xuất có cấu trúc hoặc kết quả đọc. Django từ chối các trường không xác định, phiên bản hợp đồng lỗi thời, tên tool bị cấm, và bất kỳ đề xuất nào có bản ghi đích không thể phân quyền ở phía server.

Sidecar không nắm giữ thông tin xác thực database cho CRM. Nếu sử dụng tính năng lưu checkpoint bền vững của LangGraph, sidecar nhận một kho lưu trữ/database trạng thái thực thi độc lập với user có đặc quyền tối thiểu. `thread_id` luôn bằng UUID bất biến của `AgentRun`. Checkpoint chỉ phục vụ khôi phục thực thi; các bản ghi Django luôn là nguồn chân lý nghiệp vụ.

### 3.4 Ranh giới triển khai LangGraph (LangGraph implementation boundary)

Giai đoạn I sử dụng một `StateGraph` phẳng duy nhất, chỉ điều hướng dựa trên danh sách trắng năng lực (capability allowlist) do Django cung cấp: Agent 2 trả về tri thức có căn cứ, Agent 3 trả về đề xuất vận hành, và Agent 4 trả về bản nháp bán hàng chỉ đọc. Chính sách của Agent 0 và tiếp nhận/quản lý run của Agent 1 vẫn là các service tiền định của Django nằm ngoài graph. Không sử dụng supervisor/swarm, agent tự chuyển tiếp việc (self-selected handoff), hay graph node tự thực thi công cụ CRM.

Một đề xuất phải được lưu bền vững và kiểm tra chính sách bởi Django trước khi kích hoạt ngắt phê duyệt (approval interrupt). Endpoint tiếp tục (resume) xác nhận quyền sở hữu nguyên tử và thực thi đề xuất thông qua domain service, lưu kết quả cuối cùng bền vững, sau đó tiếp tục graph chỉ để render kết quả bền vững đó. `interrupt()` không được đặt sau một tác dụng phụ (side effect) vì node sẽ chạy lại khi resume.

## 4. Các bản ghi control-plane mục tiêu (Target control-plane records)

Tất cả các bản ghi dưới đây là các Django model **MỤC TIÊU (TARGET)**; hiện chưa có model nào tồn tại trong mã nguồn.

| Bản ghi | Mục đích | Bất biến bắt buộc |
| --- | --- | --- |
| `AgentRun` | Vòng đời nghiệp vụ bền vững | Run ID do server tạo, tác nhân, trạng thái, bản release, phạm vi lũy nghiệm |
| `ActionProposal` | Một hành động tool đề xuất | `tool_call_id` bất biến, hash đầu vào, ID bằng chứng, trạng thái phê duyệt |
| `PolicyDecision` | Phán quyết tiền định | Phạm vi trích xuất từ tác nhân đã xác thực, phiên bản registry, lý do, dấu thời gian |
| `ToolInvocation` | Sổ cái thực thi | Khóa duy nhất `(run_id, tool_call_id)`, hash kết quả, ID tương quan bên ngoài |
| `HandoffCase` | Hàng đợi kiểm soát con người | Hội thoại kênh, người được phân công, kiểm toán chuyển đổi trạng thái |
| `AgentRelease` | Bản chụp phiên bản | Phiên bản prompt / provider / tool / policy / index |
| `KnowledgeIndexRun` | Vòng đời chỉ mục | Manifest nguồn, model / số chiều, bằng chứng thẩm định, phiên bản con trỏ active |

### 4.1 Vòng đời (Lifecycle)

```text
RECEIVED → ROUTED → PROPOSED → POLICY_CHECKED
       → WAITING_HUMAN → CLAIMED → EXECUTING → COMPLETED
                               ↘ NEEDS_ATTENTION
POLICY_CHECKED → BLOCKED | CANCELLED
```

Endpoint tiếp tục (resume) trích xuất tác nhân từ request đã xác thực, nạp đề xuất theo run ID thuộc đường dẫn, kiểm tra thẩm quyền của người duyệt, và xác nhận quyền sở hữu nguyên tử cho đúng một đề xuất chưa được xử lý. Endpoint tuyệt đối không chấp nhận `user_id`, phòng ban, run ID, số tiền rủi ro, model đích, hay thẩm quyền từ các trường trong body. Các yêu cầu phát lại (replay) trả về kết quả đã lưu. Timeout không rõ ràng sau khi ghi dữ liệu sẽ chuyển thành trạng thái `NEEDS_ATTENTION`; cấm thử lại mù quáng (no blind retry).

## 5. Mô hình chính sách (Policy model)

Chính sách là code Python tiền định, được hỗ trợ bởi một registry công cụ tĩnh. Không để LLM này đi phê duyệt LLM khác.

| Kiểm tra | Nguồn phía Server | Xử lý khi thất bại |
| --- | --- | --- |
| Danh tính và phân quyền | Request đã xác thực + service phân quyền hiện hữu + query bản ghi có phạm vi | `BLOCKED` |
| Tool / Phiên bản | Registry hiện tại và bản chụp release | `BLOCKED` |
| Bản ghi đích / Quyền sở hữu | Bản ghi đích được nạp ở server, không lấy từ payload client | `BLOCKED` |
| Bằng chứng (Evidence) | ID nguồn / phiên bản bất biến, bắt buộc theo từng mức rủi ro | `BLOCKED` hoặc `WAITING_HUMAN` |
| Tính lũy nghiệm (Idempotency) | Khóa duy nhất trong sổ cái thực thi (execution ledger) | Kết quả hiện có hoặc `NEEDS_ATTENTION` |
| Mức độ rủi ro | Phân loại hành động trong registry, không dựa vào tiền tố tên tool | Cho phép / Phê duyệt / Chặn |
| Tần suất / Đồng thời | Hạn mức bền vững / xác nhận claim | `BLOCKED` |
| PII / Prompt Injection | Danh sách trắng trường / loại bỏ dữ liệu nhạy cảm trước sidecar/logging | Giảm bớt context / Chặn |

### Ma trận hành động có thẩm quyền (Authoritative action matrix)

| Hành động | Chế độ release ban đầu | Yêu cầu ở giai đoạn sau |
| --- | --- | --- |
| Đọc / tìm kiếm / phân loại / tóm tắt | Chỉ đọc / Chạy bóng (read-only/shadow) | Các bài test ACL và trích dẫn |
| Soạn nháp câu trả lời / báo giá / đề xuất task | Chỉ tạo bản nháp (draft only) | Con người xác nhận nội dung đã render |
| Task nội bộ / lời nhắc | Phê duyệt trước (approval first) | Tự động có giới hạn sau khi chứng minh tính lũy nghiệm/thẩm quyền |
| Chuyển giai đoạn Deal chưa kết thúc | Phê duyệt trước (approval first) | Tự động có giới hạn chỉ khi có trong allowlist rõ ràng và qua cổng release |
| Tin nhắn gửi khách hàng bên ngoài | Luôn cần phê duyệt (approval always) | Không tự động gửi tin trong kế hoạch này |
| Đóng Deal Thắng/Thua, thanh toán, massmail, xóa, gộp | Luôn cần phê duyệt (approval always) | Kiểm soát kép (dual-control) ở nơi chính sách yêu cầu |

## 6. Mục tiêu GraphRAG-lite (GraphRAG-lite target)

### 6.1 Phạm vi

MVP hỗ trợ **truy xuất cục bộ + duyệt quan hệ 1–2 bước (1–2 hop relational traversal)**. Các tính năng phân cụm Leiden / tóm tắt cộng đồng / DRIFT bị loại trừ cho đến khi có mô hình dữ liệu, benchmark và bằng chứng đánh giá riêng biệt.

Chỉ nạp các phiên bản nguồn được công bố rõ ràng:

- `help.Paragraph`: đúng ngôn ngữ, không phải bản nháp, đã xác thực khi chính sách yêu cầu, và hiển thị nhóm tương thích với tác nhân truy vấn.
- `crm.Product`: phân phạm vi theo phòng ban / ngữ cảnh được cấp quyền.

Tuyệt đối không đánh chỉ mục toàn cục đối với Deal, Payment, Contact, email riêng tư, chat khách hàng hay bản gỡ băng cuộc gọi. Khi quyền/phiên bản nguồn thay đổi hoặc bị thu hồi, vô hiệu hóa các chunk bị ảnh hưởng trước lần truy xuất tiếp theo.

### 6.2 Hợp đồng dữ liệu và trích dẫn (Data and citation contract)

Mỗi chunk/entity/relation lưu trữ `source_model`, `source_id`, phiên bản/mã băm nguồn, nhãn truy cập, ID lượt chạy chỉ mục, provider/model/số chiều/chuẩn hóa embedding, và thời gian tạo. Mỗi trích dẫn câu trả lời phải công khai phiên bản nguồn bất biến và `index_run_id`; trích dẫn được kiểm tra lại quyền truy cập nguồn trước khi gửi phản hồi.

Provider embedding có thể thay thế. Mặc định dùng embedding cục bộ cho dữ liệu nhạy cảm. Gemini embedding chỉ được dùng cho tập dữ liệu rủi ro thấp đã duyệt sau khi xem xét gói dịch vụ, chính sách lưu giữ dữ liệu, khu vực địa lý và DPA. Thay đổi model, số chiều hoặc độ đo khoảng cách đòi hỏi một lượt chạy chỉ mục mới và full reindex.

### 6.3 Thăng cấp chỉ mục (Index promotion)

Sử dụng một con trỏ chỉ mục active trên mỗi phạm vi/tenant. Dựng lượt chạy chỉ mục staging, xác thực số lượng nguồn / schema / tính hợp lệ của vector / truy vấn mẫu golden retrieval / các ca từ chối ACL, sau đó thăng cấp qua transaction + cập nhật phiên bản con trỏ có điều kiện. Tồn tại duy nhất một con trỏ active cho mỗi phạm vi. Rollback chỉ thay đổi con trỏ; tuyệt đối không xóa bằng chứng lượt chạy.

## 7. Di chuyển dữ liệu và triển khai (Migration and deployment)

### 7.1 Di chuyển PostgreSQL là một cổng độc lập

Database hiện tại là SQLite. PostgreSQL 16 + pgvector chỉ trở thành mục tiêu sau khi:

1. Hoàn tất kiểm kê production và đánh giá tính tương thích;
2. Diễn tập sao lưu và phục hồi;
3. Diễn tập di chuyển dữ liệu độc lập với việc xác thực checksum / số lượng dòng / phân quyền;
4. Có quyết định rollback và khung thời gian chuyển đổi (cutover window) đã được kiểm thử;
5. Các bài test tích hợp riêng cho PostgreSQL đối với pgvector và ngữ nghĩa transaction.

Không tự động hóa thao tác ghi của AI trước khi bằng chứng di chuyển dữ liệu được phê duyệt.

### 7.2 Tô-pô đề xuất ưu tiên máy ảo (VM-first topology)

**MỤC TIÊU (TARGET), chưa phải file compose hiện tại.** Tô-pô đề xuất ban đầu có 7 service: `nginx`, `django-web`, `llm-sidecar`, `postgres`, `redis`, `celery-indexer`, `celery-beat`. Chỉ bổ sung worker riêng biệt khi có yêu cầu cách ly hàng đợi đo đạc được.

Các chốt chặn vận hành tối thiểu: log có cấu trúc đã lọc PII, gửi cảnh báo khi lỗi tính sẵn sàng / error / hàng đợi / backup, sao lưu mã hóa, bằng chứng phục hồi hàng tháng, ghim chặt phiên bản phụ thuộc (dependency pinning), inject secret bên ngoài git, hạn mức token / tool / thời gian / đồng thời, và smoke test có xác thực.

## 8. Ranh giới dữ liệu Gemini (Gemini data boundary)

- Adapter nhà cung cấp sử dụng Google GenAI SDK chính thức và xác thực các phản hồi có cấu trúc bằng Pydantic.
- Các cam kết về lưu giữ dữ liệu, huấn luyện mô hình, xử lý theo vùng địa lý và lưu trữ phiên của provider vẫn chưa được xác minh cho đến khi hợp đồng, gói trả phí thực tế và cấu hình SDK được rà soát và ghi nhận.
- Chỉ gửi lượng context tối thiểu đã được làm sạch. Tuyệt đối không gửi toàn bộ dump dữ liệu CRM, thông tin đăng nhập, định danh thanh toán, lịch sử hội thoại riêng tư, hay log kiểm toán thô.
- Loại bỏ dữ liệu nhạy cảm bằng danh sách cho phép của trường và phân loại dữ liệu; chỉ dùng regex là không đủ.
- Chỉ ghi log các ID / mã băm kỹ thuật khi có thể; tuyệt đối không dùng email, số điện thoại, tên, session ID hay nội dung prompt thô làm nhãn chỉ số.

## 9. Các giai đoạn và chốt chặn bàn giao (Delivery phases and gates)

| Phase | Phạm vi | Chốt chặn bắt buộc |
| --- | --- | --- |
| 0 | Di chuyển DB / Phục hồi | Diễn tập phục hồi và phê duyệt cutover |
| 1 | Bóc tách service + Bản ghi control-plane | Bộ test hồi quy Admin hiện hữu vẫn pass 100% |
| 2 | Sidecar chỉ đọc chạy bóng | Các test trích dẫn, ACL, làm sạch PII, xử lý lỗi provider |
| 3 | Nháp / Phê duyệt / Bàn giao | Các test phê duyệt đồng thời, lũy nghiệm, kiểm toán/outbox |
| 4 | Tự động hóa nội bộ có giới hạn | Cổng release theo từng tool và bằng chứng rollback |
| 5 | Đa kênh / Analytics / VoIP / Marketing | Bằng chứng bảo mật / E2E / tải chuyên biệt cho từng năng lực |

## 10. Các chốt chặn phát hành bắt buộc (Mandatory release gates)

1. Từ chối truy cập chéo phòng ban;
2. Tính lũy nghiệm khi sự kiện bị trùng lặp hoặc phê duyệt hai lần;
3. Bản nháp không bao giờ gửi ra bên ngoài khi chưa có cấp quyền;
4. Timeout của tool sau khi ghi dữ liệu phải ghi nhận `NEEDS_ATTENTION`, không retry;
5. Thu hồi quyền truy cập nguồn lập tức xóa quyền xem trong GraphRAG;
6. Tính toàn vẹn của nguồn trích dẫn / phiên bản / chỉ mục;
7. Làm sạch PII trong log, checkpoint, context của provider và fixture đánh giá;
8. Bằng chứng rollback triển khai và phục hồi cơ sở dữ liệu.

## Tài liệu tham khảo (References)

- [Tô-pô năng lực Agent](agents/README.md)
- [Thực thi LangGraph sidecar](langgraph_sidecar_execution.md)
- [Điều phối Agent 1](agents/agent_1_orchestrator.md)
- [Tri thức GraphRAG-lite Agent 2](agents/agent_2_graphrag_knowledge.md)
- [Kế hoạch chuẩn Stage I](plans/260928-multi-agent-crm-stage-i/plan.md)
- [Kế hoạch chuẩn Stage I](../plans/260928-multi-agent-crm-stage-i/plan.md)
- [Modules và luồng dữ liệu](modules_and_dataflows.md)
- [Personas và kịch bản sử dụng](personas_and_use_cases.md)
- Tham chiếu cục bộ RecSys-MLops: `/home/nhattu/WorkSpace/MyProjects/RecSys-MLops`



---

<a id="source-docs-modules_and_dataflows-md"></a>

## 📄 Phần Tài Liệu: `docs/modules_and_dataflows.md`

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



---

<a id="source-docs-personas_and_use_cases-md"></a>

## 📄 Phần Tài Liệu: `docs/personas_and_use_cases.md`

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



---

<a id="source-docs-langgraph_sidecar_execution-md"></a>

## 📄 Phần Tài Liệu: `docs/langgraph_sidecar_execution.md`

# Triển khai LangGraph sidecar cho Multi-Agent CRM

> **LƯU Ý**: Tài liệu phụ trợ. Xin vui lòng tham khảo bản quy hoạch tổng thể mới nhất tại [ai_adoption_roadmap.md](roadmap/ai_adoption_roadmap.md) bao gồm lộ trình 4 giai đoạn, kiến trúc 4 trụ cột và checklist chuẩn hóa.

## Trạng thái

**TARGET — chưa triển khai.** Tài liệu này mô tả ranh giới runtime cho Agent 0–8. Không xác nhận `agent_runtime`, LangGraph, Gemini, checkpointer hay sidecar đã tồn tại.

## Mục tiêu và ranh giới

LangGraph chỉ điều phối suy luận có trạng thái trong sidecar. Django là nguồn chân lý duy nhất cho danh tính, ACL, `AgentRun`, proposal, policy, approval, execution ledger, domain write và audit.

```text
Django Agent 0/1
  authenticate → idempotency claim → AgentRun → sanitize context
  → sidecar request

LangGraph sidecar
  deterministic capability route
  → knowledge | operations proposal | sales draft | deferred capability
  → structured result/proposal

Django Agent 0/1
  schema validation → PolicyDecision → persist/approve/execute/audit
```

Sidecar không có CRM database credential, ORM, ModelAdmin, Django session hay endpoint mutation tổng quát. Gemini không quyết định quyền, mức rủi ro hoặc quyền thực thi.

## Tô-pô graph Stage I

Dùng một `StateGraph` phẳng, không dùng supervisor/swarm hay graph tự do chọn agent/tool.

| Node | Owner | Input đã tin cậy | Output được phép |
| --- | --- | --- | --- |
| `route_capability` | Sidecar | `capability` allowlist do Django cấp | một route tĩnh |
| `knowledge` | Agent 2 | query + ACL-filtered evidence DTO | answer grounded hoặc `NO_RELEVANT_KNOWLEDGE` |
| `operations` | Agent 3 | scoped facts + release/tool versions | proposal schema-valid |
| `sales` | Agent 4 | scoped Lead/Deal features | read-only draft có provenance |
| `submit_proposal` | Django API boundary | proposal DTO | policy verdict/reference |
| `wait_human` | Sidecar | persisted proposal reference | checkpoint interrupt/resume |
| `render_result` | Sidecar | terminal Django result | safe result DTO |

Agent 0 là deterministic policy/audit service Django, không phải LLM node. Agent 1 tạo run và gọi sidecar, không để graph tự cấp capability. Agent 5–8 là route deferred: chỉ được thêm sau phase/gate riêng.

## State và contract

State chỉ chứa dữ liệu đã được Django làm sạch:

```text
run_id/thread_id, capability, release_version, deadline,
sanitzed_context, evidence/citations, proposal reference,
policy verdict, terminal result reference
```

Không checkpoint raw CRM payload, email, số điện thoại, token, session, audit payload hay PII không cần thiết. Mọi request/response có `contract_version`, `release_version`, opaque `run_id`, deadline và schema strict; Django từ chối unknown field, stale version và tool không có trong registry.

`thread_id` luôn bằng UUID bất biến của `AgentRun`. Một run độc lập dùng một thread; không tái dùng thread cho user/session khác.

## Approval, interrupt và resume

1. Node Agent 3 trả proposal có `tool_call_id` bất biến; sidecar chưa thực thi gì.
2. Django validate schema, lưu `ActionProposal`, chạy Agent 0 và trả `BLOCKED`, `REQUIRE_APPROVAL` hoặc `ALLOW_BOUNDED`.
3. Chỉ `REQUIRE_APPROVAL` mới pause tại `interrupt()` với proposal reference đã được lưu bền vững.
4. Endpoint Django `/runs/{run_id}/resume` lấy actor từ session/token, lock proposal, kiểm ACL, claim duy nhất `(run_id, tool_call_id)`, chạy domain service/outbox, ghi `ToolInvocation`.
5. Sau terminal result đã lưu, endpoint gọi graph bằng `Command(resume=...)`; graph chỉ render kết quả đã có.

`interrupt()` khởi chạy lại node khi resume. Node pause phải thuần: không tạo proposal, gọi external service hay mutation trước interrupt. Timeout không xác minh được effect sau write phải thành `NEEDS_ATTENTION`, không resume hay retry mù.

## Checkpoint và recovery

Nếu approval/resume dùng LangGraph persistence, compile graph với checkpointer PostgreSQL riêng/schema riêng và least-privilege role. `setup()` chỉ chạy khi provisioning/migration state store; mỗi invoke truyền `configurable.thread_id`.

Checkpoint chỉ khôi phục execution. Nó không chứng minh domain write, không thay `ActionProposal`, `PolicyDecision` hay `ToolInvocation`. Có retention, purge và restore test riêng. Sidecar crash trước proposal có thể chạy lại theo idempotency request; crash/timeout sau submission chỉ hỏi Django theo `run_id`, không tái thực thi.

## Ánh xạ năng lực Agent 0–8 (Capability mapping)

| Agent | Vai trò trong LangGraph | Giai đoạn bàn giao |
| ---: | --- | --- |
| 0 | Chính sách/kiểm toán Django nằm ngoài graph (Django policy/audit) | Stage I |
| 1 | Điều phối luồng vào/lượt chạy Django; nguồn định tuyến xác định | Stage I |
| 2 | Node truy xuất có căn cứ, chỉ cung cấp trích dẫn | Phase 07/09 |
| 3 | Node đề xuất khử trùng lặp/chuyển đổi/Deal | Phase 08/10 |
| 4 | Node giải trình/soạn nháp bán hàng chỉ đọc | Phase 09/10 |
| 5 | Node soạn nháp tờ trình/công việc; tuyệt đối không ghi dữ liệu task | Hoãn lại (Deferred) |
| 6 | Node soạn nháp copilot nhân sự/bàn giao | Hoãn lại (Deferred) |
| 7 | Node soạn nháp thông tin chi tiết cuộc gọi VoIP đã khử PII | Hoãn lại (Phase 3B) |
| 8 | Node soạn nháp tệp khách hàng/nội dung; tuyệt đối không tự gửi | Hoãn lại (Deferred) |

## Các chốt chặn bắt buộc (Required gates)

- Từ chối truy cập chéo phòng ban/đối tượng trước khi nạp ngữ cảnh và truy xuất.
- Từ chối schema sai lệch, phiên bản phát hành cũ hoặc công cụ bị cấm.
- Khử thông tin định danh cá nhân (PII) trong ngữ cảnh gửi nhà cung cấp, checkpoint, logs và fixtures.
- Khôi phục sau sự cố luôn trả về kết quả Django bền vững đã có, tuyệt đối không lặp lại thao tác thay đổi dữ liệu.
- Phê duyệt đồng thời chỉ kích hoạt một lần thực thi sổ cái duy nhất.
- Câu trả lời của GraphRAG bắt buộc phải có trích dẫn đã qua xác thực hoặc phải đóng an toàn khi lỗi (fail-closed).

## Liên kết

- [Master architecture](multi_agent_crm_upgrade_specification.md)
- [Agent 1 orchestration](agents/agent_1_orchestrator.md)
- [Agent 2 GraphRAG-lite](agents/agent_2_graphrag_knowledge.md)
- [Stage I plans](plans/260928-multi-agent-crm-stage-i/plan.md)
- [Đặc tả kiến trúc tổng thể (Master architecture)](multi_agent_crm_upgrade_specification.md)
- [Điều phối Agent 1 (Agent 1 orchestration)](agents/agent_1_orchestrator.md)
- [Tri thức GraphRAG-lite Agent 2](agents/agent_2_graphrag_knowledge.md)
- [Kế hoạch Giai đoạn I (Stage I plans)](../plans/260928-multi-agent-crm-stage-i/plan.md)



---

<a id="source-docs-feature-execution-roadmap-md"></a>

## 📄 Phần Tài Liệu: `docs/feature-execution-roadmap.md`

# Persona-based AI feature execution roadmap
# Lộ trình thực thi tính năng AI theo Persona

## Status
## Trạng thái

**TARGET execution roadmap — no phase is implemented by this document.** It coordinates the architecture specification and one versioned [canonical Stage I plan](plans/260928-multi-agent-crm-stage-i/plan.md).
**Lộ trình thực thi MỤC TIÊU (TARGET) — chưa có phase nào được triển khai trong tài liệu này.** Tài liệu này điều phối đặc tả kiến trúc và [kế hoạch chuẩn tắc Giai đoạn I](../plans/260928-multi-agent-crm-stage-i/plan.md).

## Delivery model
## Mô hình bàn giao

AI features ship per persona and function, not as a single “multi-agent release”. Every packet includes outcome, API, Django domain/data boundary, sidecar behavior, Admin/SPA UX, event contract, isolated tests, release gate and rollback.
Các tính năng AI được phát hành theo từng vai trò (persona) và chức năng cụ thể, không phát hành dồn cục dưới dạng "bản phát hành multi-agent duy nhất". Mỗi gói công việc đều bao gồm kết quả đầu ra, API, ranh giới dữ liệu/domain của Django, hành vi của sidecar, giao diện Admin/SPA, hợp đồng sự kiện, bộ kiểm thử cô lập, chốt nghiệm thu phát hành và quy trình khôi phục (rollback).

```text
Foundation plan
  → Admin governance pilot
  → SPA/BFF read-only workspaces
  → draft/approval workflows
  → one bounded internal action at a time
Kế hoạch nền tảng hạ tầng
  → Thí điểm quản trị Admin
  → Không gian làm việc SPA/BFF chỉ đọc
  → Quy trình soạn nháp/phê duyệt
  → Từng hành động nội bộ có giới hạn độc lập
```

## Program plan
## Chương trình kế hoạch

[Unified Multi-Agent CRM Execution](plans/260928-multi-agent-crm-stage-i/plan.md)
[Kế hoạch thực thi chuẩn tắc Giai đoạn I](../plans/260928-multi-agent-crm-stage-i/plan.md)

> **Kế hoạch thực thi versioned:** [docs/plans/README.md](plans/README.md). `plans/` ở repository root là workspace internal bị Git ignore, không phải nguồn canonical.
> **Kế hoạch thực thi chuẩn tắc:** Toàn bộ kế hoạch được quản lý duy nhất tại thư mục [`plans/README.md`](../plans/README.md).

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
### Trình tự bàn giao hợp nhất

| Phase | Canonical plan | Primary outcome | Scope Giai đoạn I |
| Phase | Kế hoạch chuẩn tắc | Kết quả chính | Phạm vi Giai đoạn I |
|---:|---|---|---|
| 01 | [PostgreSQL/recovery](plans/260928-multi-agent-crm-stage-i/phase-01-postgresql-recovery.md) | PostgreSQL cutover and writer fence | Bắt buộc |
| 02 | [Service parity](plans/260928-multi-agent-crm-stage-i/phase-02-service-parity.md) | Complete Admin/non-Admin command parity | Bắt buộc |
| 03 | [Control plane](plans/260928-multi-agent-crm-stage-i/phase-03-control-plane.md) | Policy, proposal, ledger and recovery | Bắt buộc |
| 04 | [LangGraph sidecar](plans/260928-multi-agent-crm-stage-i/phase-04-langgraph-sidecar.md) | No-CRM-DB Gemini sidecar | Bắt buộc |
| 05 | [Approval/reconciliation](plans/260928-multi-agent-crm-stage-i/phase-05-approval-reconciliation.md) | Approval/audit/reconciliation UI | Bắt buộc |
| 06 | [Read-only workspace](plans/260928-multi-agent-crm-stage-i/phase-06-readonly-workspace.md) | Read-only Sales/Operator workspaces | Bắt buộc |
| 07 | [GraphRAG foundation](plans/260928-multi-agent-crm-stage-i/phase-07-graphrag-foundation.md) | ACL-filtered local retrieval | Bắt buộc |
| 08 | [Operations proposals](plans/260928-multi-agent-crm-stage-i/phase-08-operations-proposals.md) | Dedup/conversion proposal workflow | Bắt buộc |
| 09 | [Cited sales guidance](plans/260928-multi-agent-crm-stage-i/phase-09-cited-sales-guidance.md) | Cited product/policy guidance | Bắt buộc |
| 10 | [Deal proposals](plans/260928-multi-agent-crm-stage-i/phase-10-deal-proposals.md) | Explainable Deal proposals | Bắt buộc |
| 11 | Chưa có canonical packet | Memo/task drafts and workload view | Hoãn |
| 12 | Chưa có canonical packet | Scoped aggregate NLQ | Tùy chọn |
| 13 | Chưa có canonical packet | Human-control and staff drafts | Hoãn |
| 14 | Chưa có canonical packet | One reversible internal automation | Hoãn |
| 15 | Chưa có canonical packet | Marketing, VoIP, global knowledge require new plans | Hoãn |
| 01 | [PostgreSQL/recovery](../plans/260928-multi-agent-crm-stage-i/phase-01-postgresql-recovery.md) | Chuyển đổi PostgreSQL và rào chắn dừng ghi (writer fence) | Bắt buộc |
| 02 | [Service parity](../plans/260928-multi-agent-crm-stage-i/phase-02-service-parity.md) | Tương đương lệnh hoàn toàn giữa Admin và non-Admin | Bắt buộc |
| 03 | [Control plane](../plans/260928-multi-agent-crm-stage-i/phase-03-control-plane.md) | Chính sách (Policy), đề xuất, sổ cái và phục hồi | Bắt buộc |
| 04 | [LangGraph sidecar](../plans/260928-multi-agent-crm-stage-i/phase-04-langgraph-sidecar.md) | Sidecar Gemini không truy cập CRM DB | Bắt buộc |
| 05 | [Approval/reconciliation](../plans/260928-multi-agent-crm-stage-i/phase-05-approval-reconciliation.md) | Giao diện phê duyệt/kiểm toán/đối soát | Bắt buộc |
| 06 | [Read-only workspace](../plans/260928-multi-agent-crm-stage-i/phase-06-readonly-workspace.md) | Không gian làm việc Sales/Operator chỉ đọc | Bắt buộc |
| 07 | [GraphRAG foundation](../plans/260928-multi-agent-crm-stage-i/phase-07-graphrag-foundation.md) | Truy xuất cục bộ có phân quyền ACL | Bắt buộc |
| 08 | [Operations proposals](../plans/260928-multi-agent-crm-stage-i/phase-08-operations-proposals.md) | Luồng đề xuất khử trùng lặp và chuyển đổi | Bắt buộc |
| 09 | [Cited sales guidance](../plans/260928-multi-agent-crm-stage-i/phase-09-cited-sales-guidance.md) | Chỉ dẫn sản phẩm/chính sách có trích dẫn | Bắt buộc |
| 10 | [Deal proposals](../plans/260928-multi-agent-crm-stage-i/phase-10-deal-proposals.md) | Đề xuất Deal có khả năng giải trình | Bắt buộc |
| 11 | Chưa có gói chuẩn tắc | Bản nháp Memo/Task và góc nhìn khối lượng công việc | Hoãn |
| 12 | Chưa có gói chuẩn tắc | Truy vấn ngôn ngữ tự nhiên tổng hợp có phạm vi (Scoped NLQ) | Tùy chọn |
| 13 | Chưa có gói chuẩn tắc | Kiểm soát của con người và bản nháp cho nhân sự | Hoãn |
| 14 | Chưa có gói chuẩn tắc | Một tự động hóa nội bộ có khả năng đảo ngược | Hoãn |
| 15 | Chưa có gói chuẩn tắc | Marketing, VoIP, tri thức toàn cục yêu cầu kế hoạch mới | Hoãn |

Every phase remains TARGET until code, migration, tests and deploy evidence exist.
Mọi phase đều duy trì trạng thái MỤC TIÊU (TARGET) cho đến khi có bằng chứng thực tế về mã nguồn, migration, kiểm thử và cấu hình triển khai.

| Persona | First value | Primary UI |
| Vai trò (Persona) | Giá trị ban đầu | Giao diện chính |
|---|---|---|
| Administrator/Ops | governance, recovery, release/index control | Django Admin |
| Operator | intake context, dedup candidates, conversion proposal | Admin then SPA Inbox |
| Sales | cited knowledge, Deal brief, draft next action | Admin pilot then SPA My Work |
| Chief | proposal approvals, memo/task drafts, scoped oversight | Admin then SPA workspace |
| Executive | scoped natural-language aggregates | SPA read-only |
| Employee | task draft and workload suggestion | SPA later |
| Customer | no direct autonomous message in MVP | staff-mediated only |
| Quản trị viên/Vận hành | Quản trị, phục hồi, kiểm soát phát hành/chỉ mục | Django Admin |
| Điều phối viên (Operator) | Ngữ cảnh tiếp nhận, ứng viên trùng lặp, đề xuất chuyển đổi | Admin sau đó tới Hộp thư SPA |
| Nhân viên kinh doanh (Sales) | Tri thức có trích dẫn, tóm tắt Deal, đề xuất bước tiếp theo | Thí điểm Admin sau đó tới SPA Việc của tôi |
| Trưởng bộ phận (Chief) | Phê duyệt đề xuất, bản nháp memo/task, giám sát có phạm vi | Admin sau đó tới Không gian làm việc SPA |
| Lãnh đạo (Executive) | Báo cáo tổng hợp ngôn ngữ tự nhiên có phạm vi | SPA chỉ đọc |
| Nhân viên nội bộ | Bản nháp công việc và gợi ý khối lượng việc | SPA ở giai đoạn sau |
| Khách hàng | Tuyệt đối không nhận tin nhắn tự động trực tiếp trong MVP | Chỉ tương tác qua trung gian nhân sự |

## Non-negotiable rules
## Các quy tắc bất khả xâm phạm

- Django owns authorization, policy, business state, audit and execution.
- Sidecar has no CRM database, ORM or ModelAdmin access.
- SPA BFF token never enters browser; Django rechecks actor/object permission.
- External messages, payment, Deal close, massmail, delete and merge never use bounded auto.
- `NEEDS_ATTENTION` is a reconciled operator state, not a retry button.
- AS-IS code/test/config is implementation truth; all packet routes/models/UI are TARGET until shipped.
- Django nắm giữ toàn quyền về ủy quyền, chính sách, trạng thái nghiệp vụ, kiểm toán và thực thi.
- Sidecar hoàn toàn không có quyền truy cập cơ sở dữ liệu CRM, ORM hay ModelAdmin.
- Token của SPA BFF tuyệt đối không bao giờ được gửi xuống trình duyệt; Django luôn kiểm tra lại quyền hạn chủ thể/đối tượng.
- Tin nhắn gửi ra bên ngoài, thanh toán, đóng Deal, gửi mail hàng loạt, xóa và hợp nhất bản ghi tuyệt đối không bao giờ được tự động hóa có giới hạn (bounded auto).
- Trạng thái `NEEDS_ATTENTION` là trạng thái vận hành cần đối soát của nhân sự, không phải là nút bấm thử lại (retry).
- Mã nguồn/kiểm thử/cấu hình HIỆN HỮU (AS-IS) là sự thật thực thi; toàn bộ routes/models/UI trong các gói công việc đều là MỤC TIÊU (TARGET) cho tới khi đã hoàn thiện phát hành.

## Validation
## Đánh giá và nghiệm thu

Before code changes, use each packet’s release gate. After implementation, update [AI delivery status](site/ai-delivery-status.md) only with source, migration, test and deploy evidence.
Trước khi thay đổi mã nguồn, hãy đối chiếu cổng nghiệm thu phát hành của từng gói công việc. Sau khi triển khai, chỉ cập nhật [Trạng thái bàn giao AI](site/ai-delivery-status.md) khi đã có đầy đủ bằng chứng về mã nguồn, migration, kiểm thử và triển khai thực tế.



---

<a id="source-docs-multi_role_ui_dashboard_plan-md"></a>

## 📄 Phần Tài Liệu: `docs/multi_role_ui_dashboard_plan.md`

# Kế hoạch dashboard theo quyền — Axiom CRM

> **Trạng thái:** REVISED DRAFT — chưa tạo capability AI mới.  
> **Phạm vi:** Sửa dashboard Django Admin theo role, scope và permission đang tồn tại; từng lát AI chỉ hiển thị khi canonical plan có code, migration, test và deploy evidence.  
> **Nguồn sự thật:** code AS-IS, permission Django, `docs/personas_and_use_cases.md`, `docs/modules_and_dataflows.md`, `docs/feature-execution-roadmap.md`, `docs/site/ai-delivery-status.md`.

---

## 1. Mục tiêu, phạm vi, giới hạn

### Mục tiêu phát hành đầu tiên

1. Mọi người dùng hợp lệ mở trang chủ CRM với shell Admin, stylesheet, sidebar và theme đầy đủ.
2. Dashboard chỉ hiển thị số liệu, shortcut và widget thuộc scope server-side của actor.
3. Sidebar tiếp tục lấy từ `available_apps`; không tạo menu role hardcode song song với Django permission.
4. Sales và Task có workspace đọc dữ liệu AS-IS có ích ngay; không cần sidecar, SPA hay migration.
5. Không để card, chart, AI text hoặc link tiết lộ record/route ngoài quyền.

### Không thuộc release này

- Không tạo `agent_runtime`, sidecar, GraphRAG, WebSocket, telemetry AI, omnichannel inbox, VoIP screen pop, vector deduplication hoặc SPA/BFF.
- Không biến draft/proposal AI thành thao tác tự động.
- Không đổi permission model, group membership, schema Deal/Task hay luồng Admin hiện hữu.
- Chưa làm phân quyền chi tiết cho từng đối tượng sử dụng (actor) là end-user (object-level policies, portal khách hàng, granular actor controls); release hiện tại tập trung chuẩn hóa dashboard theo vai trò nội bộ CRM.
- Không công bố KPI, latency, uplift hay số lượng test chưa có evidence chạy thật.

### Sự cố cần chặn

Tài khoản non-superuser như `iamsales` từng nhận dashboard thiếu base shell/CSS và widget không đúng thẩm quyền. `CrmSite.index()` đã cung cấp `app_list`; `CrmSite.each_context()` đã tạo `available_apps` theo permission và counter (`common/site/crmsite.py:84-113`, `common/site/crmsite.py:126-146`). Release đầu phải tái dùng hai context này, không dựng navigation riêng.

---

## 2. Sự thật kỹ thuật đã xác minh

| Chủ đề | Sự thật AS-IS | Hệ quả thiết kế |
| --- | --- | --- |
| Role flags | Middleware gán `is_superoperator`, `is_operator`, `is_chief`, `is_manager`, `is_accountant`, `is_task_operator`, `is_department_head` từ group (`common/utils/usermiddleware.py:76-90`). | Persona chỉ chọn bố cục dashboard; không cấp quyền. Không dùng group giả định `Global sales`. |
| Department | Superuser/chief/superoperator/accountant có thể chọn department qua query/session; user khác bị gán department đầu tiên và `is_chief=False` (`common/utils/usermiddleware.py:49-73`). | Mọi KPI/filter phải dùng department đã được server resolve trong request, không nhận department từ browser payload. |
| CRM scope | `CrmModelAdmin.get_queryset()` giới hạn theo `department_id`; superoperator xem departments thuộc group (`crm/site/crmmodeladmin.py:238-248`). | Dashboard CRM phải gọi cùng scope helper sau khi tách không đổi behavior; cấm truy vấn model thô rồi tự lọc khác logic. |
| Sales ownership | Deal có `owner` kế thừa từ `Base`, `co_owner`, `department`, `stage`, `next_step_date`, `amount`, `currency` (`crm/models/deal.py:11-186`). | Sales “của tôi” là tập scoped CRM rồi thu hẹp `owner OR co_owner`; không được vượt department scope. |
| Task scope | Task quyền hiện hữu gồm `owner`, `co_owner`, `responsible`, `subscribers`, task cha/subtask; `task_operator` có scope rộng hơn (`tasks/site/tasksbasemodeladmin.py:251-282`). | Không dùng `responsible` đơn lẻ cho Task dashboard. Tái dùng scope Task chung. |
| Navigation | Django đã tạo `available_apps` sau model permission và thêm counters (`common/site/crmsite.py:126-146`). | Shortcut/link dashboard phải là tập con của `available_apps` hoặc được kiểm tra permission phía server trước render. |
| Theme | `templates/admin/base.html` đã nạp nav sidebar/theme script; `templates/admin/nav_sidebar.html` có toggle/search với nhãn ARIA; `axiom_theme.css` đã có dark mode. | Sửa nguyên nhân shell bị thiếu trước; không thay toàn bộ base template hay tạo sidebar thứ hai. |
| AI target | Agent runtime, sidecar, GraphRAG, proposal/approval ledger, telemetry đều chưa triển khai (`docs/agents/README.md:1-36`). | Widget AI phải là unavailable/empty state rõ ràng đến khi capability có evidence phát hành. |

---

## 3. Mô hình authorization và dashboard dispatch

### 3.1 Quy tắc bất biến

- Django session, group, object permission và scoped queryset là authority. Client không được chọn role, department, record, risk tier hoặc permission.
- `dashboard_kind` chỉ quyết định composition. Nó không thay thế `has_view_permission`, `get_queryset`, object permission hay backend authorization.
- User đa role nhận **một primary dashboard** theo precedence xác định, nhưng không nhận thêm record/action ngoài quyền hiện hữu.
- Link ẩn không phải kiểm soát truy cập. Deep link tới model/action cấm vẫn phải bị Django từ chối hoặc redirect theo behavior hiện hữu.
- `available_apps` luôn là nguồn navigation. Dashboard không render app/model URL chỉ vì persona “nên cần”.

### 3.2 Primary dashboard resolver đề xuất

Tạo một resolver thuần, server-side, trả về `kind`, `capabilities`, scope hiện hành và template. Không đặt chuỗi group/lệnh quyền trong Django template.

| Thứ tự | Điều kiện capability đã derive | Primary dashboard | Ghi chú |
|---:| --- | --- | --- |
| 1 | `is_superuser` | `admin_ops` | Quyền vẫn do Django Admin quyết định. |
| 2 | `is_superoperator` | `admin_ops` | Không gộp vào Operator; đây là scope đa department. |
| 3 | `is_chief` | `chief` | Áp dụng department selection từ session. |
| 4 | `is_operator` | `operator` | Intake AS-IS trong department, không phải omnichannel AI. |
| 5 | `is_manager` | `sales` | Workspace deal own/co-owned sau CRM scope. |
| 6 | `is_task_operator` | `task` | Scope Task hiện hữu, không chỉ `responsible`. |
| 7 | còn lại | `general` | Safe dashboard chỉ có app navigation và shortcut đã authorized. |

`is_department_head` và `is_accountant` là capability bổ sung; không tự map thành Executive hay Sales nếu chưa có policy explicit. Resolver phải trả toàn bộ capability để template chỉ render module đã được policy cho phép.

### 3.3 Candidate file ownership

| File | Thay đổi dự kiến | Ranh giới |
| --- | --- | --- |
| `common/site/crmsite.py` | Gọi resolver/context dashboard từ `CrmSite.index()`. | Giữ nguyên contract `app_list`, `available_apps`, counters. |
| `common/site/dashboard.py` *(mới, tối thiểu)* | Resolver role + context builder read-only + contract typed/dict. | Không chứa policy mutation hay ORM raw vượt scoped helpers. |
| `crm/site/crmmodeladmin.py` | Tách scope CRM không đổi behavior thành helper dùng chung. | Admin và dashboard cùng gọi, test parity bắt buộc. |
| `tasks/site/tasksbasemodeladmin.py` | Tách scope Task không đổi behavior thành helper dùng chung. | Giữ logic owner/co-owner/responsible/subscribers/parent task. |
| `templates/admin/index.html` | Shared dashboard shell gọi include theo `dashboard.kind`. | Không viết điều kiện quyền phức tạp trong template. |
| `templates/admin/dashboards/` | Chỉ thêm partial khi phase tương ứng đạt gate. | Không scaffold 5 dashboard rỗng từ đầu. |
| `common/static/common/css/axiom_theme.css` | CSS namespaced cho dashboard khi thật sự cần. | Giữ sidebar/theme tokens hiện có; không sửa global vô cớ. |
| `tests/` | Unit/integration/browser regression. | Mở rộng fixture expected permission nếu permission thật thay đổi. |

---

## 4. Contract dữ liệu dashboard

### 4.1 Context bắt buộc

`get_dashboard_context(request)` chỉ trả dữ liệu đã server-scope:

```text
DashboardContext
├── kind: admin_ops | chief | operator | sales | task | general
├── generated_at: timezone-aware timestamp
├── scope: display-safe label; không tin client supplied id
├── navigation: available_apps đã permission-filtered
├── modules: mỗi module có state + data/empty_reason
└── links: chỉ URL Django đã authorized
```

Module state cố định:

| State | Khi dùng | Render |
| --- | --- | --- |
| `ready` | AS-IS data/query có quyền, kết quả hợp lệ. | Data, thời điểm cập nhật, link authorized. |
| `empty` | User có quyền nhưng scope chưa có record. | Empty state + shortcut hợp lệ, không số giả. |
| `unavailable` | Capability target chưa có code/release. | Nhãn “Chưa phát hành”; không nút action giả. |
| `error` | Query/service lỗi đã được xử lý ở boundary. | Thông báo trung tính, retry điều hướng trang; không lộ exception/PII. |

Không cache ở Phase 1. Sau khi đo query count và latency, cache tối đa 60 giây chỉ khi cache key chứa actor id, resolved department scope, language, timezone và revision/invalidation phù hợp. Không dùng cache chung có thể làm lộ count/record giữa users.

### 4.2 Quy tắc scope theo module

| Module | Nguồn dữ liệu | Scope bắt buộc | Không được làm |
| --- | --- | --- | --- |
| Sales My Deals | shared CRM-scoped Deal queryset → `owner=user OR co_owner=user` | Department/server scope trước ownership. | `Deal.objects` trực tiếp, sum toàn công ty, query `co_owner` ngoài scope. |
| Leads mới | shared CRM-scoped Lead queryset | Scope CRM; khoảng thời gian dùng `creation_date` timezone-aware. | Tuyên bố SLA “24h” nếu không có policy/đồng hồ nghiệp vụ. |
| Task workload | shared Task-scoped queryset | Owner/co-owner/responsible/subscriber/task-child theo helper hiện hữu. | Lọc `responsible=user` đơn lẻ. |
| Requests/Operator | shared CRM Request scope và flow hiện hữu | Department + model permission. | Gắn nhãn AI dedup hoặc merge action chưa phát hành. |
| Chief aggregate | scoped CRM/analytics data | Resolved department/all-department policy, currency policy. | Bypass `department_id`; global aggregate mặc định. |
| Admin/Ops | `available_apps`, health AS-IS | Django Admin permission. | Hiển thị RAG/agent health như data thật. |

### 4.3 Định nghĩa KPI, funnel, pipeline và báo cáo

Không ghi số mẫu như “320M/500M”, “68%” hoặc stage cố định vào UI production. Mọi card cần label, công thức, scope, as-of timestamp, trạng thái empty/error và link drill-down đã authorized.

| Bề mặt | Dữ liệu/phép tính hợp lệ ban đầu | Điều kiện trước render | Chưa được hứa |
| --- | --- | --- | --- |
| **Stat tile** | count Deals active/relevant; count Leads trong cửa sổ thời gian; count Tasks overdue/active từ scoped query. | Không có mẫu số → `—`, không chia 0. | KPI doanh số target nếu chưa có nguồn target được phê duyệt. |
| **Pipeline funnel** | Group theo `Stage` đã cấu hình, ordered bằng `index_number`; mỗi stage count + amount trong **một currency**. | Không đặt 5 stage cố định; stage không có record vẫn hiển thị khi active/configured. | Conversion/velocity nếu chưa có event timestamps chuẩn. |
| **Deal list / next step** | Top N deal scoped, `next_step`, `next_step_date`, stage, amount, currency; thứ tự urgent/rồi date. | Mỗi row link change-view chỉ khi authorized. | Nhắc/đổi stage tự động. |
| **Win/close metric** | Chỉ sau khi product owner chốt denominator/window, dùng `Stage.success_stage`, `win_closing_date` và closing logic có test. | Công thức + window hiển thị cho user. | “Win rate” suy đoán từ stage hiện tại. |
| **Revenue / total amount** | Group theo currency, hoặc sử dụng base-currency conversion đã có nguồn rate/as-of rõ ràng. | Currency code/symbol và as-of visible. | Cộng lẫn currency vào một hero number. |
| **Department report** | Read-only aggregate scope-safe; một metric/một trục. | Dataset timestamp, filter scope và table fallback. | Dual-axis, ranking có thể đổi màu entity, forecast không có model/evidence. |

#### Quy tắc biểu diễn dữ liệu

- Chọn **stat tile** cho một headline; không vẽ chart để trang trí.
- Funnel dùng một series ordered theo Stage. Nhãn stage/count/amount trực tiếp; có bảng dữ liệu tương đương.
- Report nhiều series: legend luôn có khi từ hai series; entity giữ màu cố định sau filter; series thứ chín gộp `Khác` hoặc facet, không tự sinh màu.
- Không dual-axis. Hai đơn vị khác nhau dùng hai biểu đồ/tables riêng hoặc indexed base đã được product owner phê duyệt.
- Status color chỉ dành `good/warning/serious/critical`, luôn kèm icon + text; không dùng màu là tín hiệu duy nhất.
- Text/label dùng ink tokens, không tô theo series color. Border 1px/hairline, grid và axis recessive.
- Categorical palette, light/dark surface chỉ được chốt khi implement chart; chạy `validate_palette.js` của skill `dataviz` ở cả light và dark trước ship.
- Chart interactive về sau phải có hover target/tooltip, keyboard/table fallback. Server-render Phase 1 không cần chart nếu stat/list đủ trả lời câu hỏi.

---

## 5. Bố cục role theo capability hiện hữu

### 5.1 Shared shell

- Tái dùng `admin/base.html`, `admin/base_site.html`, nav sidebar, theme toggle, i18n và `available_apps` hiện hữu.
- Main content có landmarks `main`, `section`, heading hierarchy; sidebar toggle/search giữ accessible name.
- Không dùng `Inter`, `Roboto`, `Arial`, emoji hoặc shadow nặng. Kế thừa font token hiện hữu; nếu bổ sung font, chỉ dùng font đã được phê duyệt/lưu trong product như Geist Sans hoặc SF Pro-compatible stack.
- CTA chỉ xuất hiện nếu matching model/action đã permission-check; prefer link Django Admin đang tồn tại hơn endpoint mới.

### 5.2 Sales — first read-only slice

| Module | Phase 2 content | State hiện tại |
| --- | --- | --- |
| My pipeline | Scoped own/co-owned Deal counts theo Stage cấu hình động. | AS-IS data, sau scope-helper parity. |
| Next steps | Danh sách deal có `next_step_date`, link tới deal authorized. | AS-IS data. |
| New leads | Count/list scoped Lead theo cửa sổ thời gian đã ghi rõ. | AS-IS data. |
| Smart reply / product guidance | `unavailable`. | TARGET; UI chưa render card action. |
| Sales forecast / velocity | `unavailable` hoặc stat hợp lệ đã định nghĩa. | Cần data contract/evidence riêng. |

### 5.3 Task — first read-only slice

| Module | Phase 3 content | State hiện tại |
| --- | --- | --- |
| My work | Scoped Task list, due/next-step dates, priority, active state. | AS-IS data. |
| Overdue / due soon | Count/list theo timezone server/user đã xác định. | AS-IS data. |
| Memo-derived tasks | Link tới Memo/Task có quyền. | AS-IS task/memo data. |
| AI decomposition / workload suggestion | `unavailable`. | TARGET draft-only capability. |

### 5.4 Operator

| Module | Release trong dashboard | Boundary |
| --- | --- | --- |
| Request queue | Scoped Request links/counts đang tồn tại. | Permission + department server-side. |
| Duplicate indication | Chỉ biểu thị `verification_required`/heuristic AS-IS nếu source cho phép. | Không tự merge/attach/convert. |
| Conversion | Link tới Admin flow hiện hữu khi user có quyền. | Không có “one click AI conversion”. |
| Intake omnichannel / handoff | `unavailable`. | TARGET; cần event/outbox/idempotency/handoff models. |

### 5.5 Chief và Admin/Ops

| Dashboard | Release đầu | Target chỉ sau gate |
| --- | --- | --- |
| Chief | Scoped, read-only aggregate hợp lệ; existing Admin navigation; department selector hiện hữu. | Proposal approval cockpit, NLQ, forecast, agent approvals. |
| Admin/Ops | App navigation, existing Admin health/config pages authorized. | Agent telemetry, knowledge-index status, release control UI. |

Mọi proposal/approval target, sau khi capability tồn tại, phải hiển thị: immutable diff, evidence/revision, actor-record scope, risk class, contract/release version, approve/reject, terminal execution/audit result. Không hiện “thành công” trước khi execution ledger có terminal state (`docs/personas_and_use_cases.md:69-73`).

---

## 6. Accessibility, responsive, i18n và privacy

### Accessibility baseline

- Native link/button cho interactive controls; focus-visible không bị CSS reset; keyboard order khớp visual order.
- Touch target tối thiểu 44×44px trên mobile.
- Status không dựa màu; icon+text, contrast đạt WCAG AA cho text/border state.
- Table/list fallback cho funnel/report; number có localized formatting và accessible label gồm metric, scope, timestamp.
- Empty/error state không dùng illustration/text trang trí thay nội dung; card heading giải thích dữ liệu nào thiếu.
- Không render AI/source raw HTML. Django autoescape mặc định; rich/trusted content phải có sanitize contract riêng.

### Responsive matrix

| Viewport | Quy tắc | Bằng chứng |
|---:|---|---|
| 375px | Một cột, sidebar toggle usable, CTA không tràn, table scroll container riêng. | Chrome snapshot + keyboard check. |
| 768px | KPI wrap 2 cột khi hợp lý, filter không che content. | Chrome snapshot light/dark. |
| 1440px | Grid không kéo metric quá rộng, sidebar/main không overlap. | Chrome snapshot light/dark. |

Mọi copy mới qua `{% translate %}` / locale workflow; không hardcode Vietnamese-only text vào template. Timestamp, currency và date dùng localization hiện hành.

---

## 7. Lộ trình thực thi và release gates

| Phase | Outcome nhỏ nhất | Việc thực hiện | Gate trước phase kế tiếp |
|---:| --- | --- | --- |
| 0 — Baseline | Reproduce lỗi non-superuser. | Chụp Chrome baseline `iamsales`/fixture role; record console/network CSS failure; chụp desktop/mobile. | Có reproduction + expected shell screenshot; không sửa dựa ảnh cũ. |
| 1 — Shell + dispatch | Index luôn giữ base shell và nav permission-aware. | Add resolver tối thiểu; `CrmSite.index()` set `dashboard`; shared index shell; nav lấy `available_apps`; general fallback. | Unit resolver matrix; `tests/test_base.py` menu/perms pass; direct links không thay behavior. |
| 2 — Scope parity | Một nguồn truth cho dashboard/Admin query scope. | Extract CRM/Task scope helpers không đổi semantics; Admin cũ và dashboard gọi chung; thêm parity test. | Sales/task cross-department và co-owner/subscriber denial tests pass. |
| 3 — Sales read-only | Sales My Work hữu dụng, không AI. | Stat/list/funnel dynamic stage từ scoped data; currency-safe numbers; empty state. | Sales sees own/co-owned within scope only; no system aggregate; visual/a11y checks pass. |
| 4 — Task + Operator AS-IS | Workload và Requests không data leak. | Task workload/list qua shared scope; Operator request queue/AS-IS duplicate indicator. | Matrix owner/co-owner/responsible/subscriber/task_operator + department passes. |
| 5 — Chief/Admin read-only | Scoped aggregate và Ops navigation không claim target state. | Add only verified aggregates and existing links; unavailable state for target capability. | Department session selector and multi-role precedence tests pass. |
| 6 — Target capability slices | One target capability per canonical plan gate. | Follow `docs/feature-execution-roadmap.md`; add UI only with domain contract/API/migration/test/rollback. | Authorization, idempotency, evidence, audit, recovery, privacy gates from `docs/personas_and_use_cases.md:75-88`. |
| 7 — Rollout | Reversible production delivery. | Canary test users → internal cohort → wider release; retain existing index fallback behind setting. | Screenshot diff, browser suite, Django suite, logs free of PII/secrets. |

Không thêm feature flag framework. Một Django setting boolean (`ROLE_DASHBOARD_ENABLED`) đủ cho canary/rollback Phase 1; default fallback là index hiện hữu. Xóa setting sau full rollout ổn định thay vì giữ compatibility mãi.

---

## 8. Test matrix và acceptance criteria

### 8.1 Server-side tests

| Test | Bằng chứng phải có |
|---|---|
| Resolver precedence | Superuser, superoperator, chief, operator, manager, task operator, no-role và multi-role xác định primary kind; không thay permission. |
| Department state | Superuser/chief/superoperator/accountant với `department`, session `department_id`, `all`; user thường không spoof scope. |
| CRM scope parity | Dashboard queryset bằng Admin queryset trước ownership refinement; Sales own/co-owned không xem record ngoài department. |
| Task scope parity | Owner, co-owner, responsible, subscriber, parent/subtask và `task_operator` đúng behavior hiện hữu. |
| Navigation | `available_apps`/`app_list` không thay đổi ngoài dashboard shell; cập nhật `tests/main_menu_data.py` chỉ nếu permission thật thay đổi. |
| Deep links | Mỗi shortcut cấm không accessible qua URL trực tiếp; mỗi shortcut visible mở đúng Admin route. |
| Metrics | Zero denominator, no stage, no record, multiple currency, timezone boundary, inactive/relevant records. |
| Template safety | Missing optional field/source render `empty`/`unavailable`, không 500/stack trace/raw HTML. |

### 8.2 Browser acceptance

Dùng Playwright trên Chrome thật, không chỉ unit test:

1. Login bằng fixture accounts đại diện cho từng role; không dựa tên production như `IamSALES` nếu fixture không có.
2. Mở index, verify base stylesheet/sidebar/theme toggle/search/semantic landmarks.
3. Check visible KPI/list/funnel match actor scope và không có global data cho Sales.
4. Mở deep link cấm từ URL; verify backend enforcement.
5. Snapshot 375/768/1440px ở light/dark; tab qua sidebar, CTA, filter/link; check focus and overflow.
6. Check console errors và screenshot regression trước/sau.

### Definition of Done cho Phase 3 Sales

- `iamsales`/manager fixture render shell hoàn chỉnh, không content raw/vỡ grid.
- Chỉ scoped own/co-owned Deals, allowed Leads và authorized links xuất hiện.
- Funnel stage động, currency-safe, zero/empty state đúng.
- Không có Smart Reply, telemetry, RAG, HITL hoặc action target giả.
- Django regression + role/deep-link tests + Chrome matrix pass với evidence đính kèm release.

---

## 9. Rủi ro và rollback

| Rủi ro | Phòng ngừa | Rollback |
| --- | --- | --- |
| Role resolver đổi UI cho multi-role user | Explicit precedence unit matrix; canary fixture. | `ROLE_DASHBOARD_ENABLED=False`, trả về `admin/index.html` cũ. |
| Dashboard lệch scope Admin | Tách shared helper + parity test trước dashboard data. | Disable module/context; Admin queryset giữ behavior cũ. |
| Cross-department cache leak | No cache Phase 1; cache key/invalidation review sau measurement. | Flush namespace/disable cache, không migration. |
| Template override phá CSS/sidebar | Baseline screenshot + retain base blocks/`available_apps`. | Roll back template/static deploy, không sửa permission. |
| UI hứa AI chưa có | State matrix `unavailable`; status page vẫn Planned/TARGET. | Remove target card; không sửa published status nếu chưa có evidence. |
| Chart diễn giải sai | Stat/list first; metric definition/currency/window required; table fallback. | Hide chart/module, giữ drill-down Admin data. |

---

## 10. Quyết định cần chốt trước từng capability TARGET

1. Owner của KPI target sales và currency conversion source/as-of rule.
2. Định nghĩa win-rate denominator/window và source timestamp audit được.
3. Chief/superoperator policy cho aggregate cross-department, đặc biệt dữ liệu currency/PII.
4. Từng proposal action: risk class, authorized approver, immutable evidence, idempotency key, ledger/recovery contract.
5. Measurement contract trước khi đặt SLO cho telemetry, forecast, RAG, inbox hoặc VoIP.

**Kết luận:** Bắt đầu bằng Dashboard Django Admin read-only, scope-safe và screenshot-verified. AI/HITL/GraphRAG/telemetry là capability tương lai có gate riêng, không phải placeholder hành động trong dashboard hiện tại.




---

<a id="source-docs-roadmap-ai_adoption_roadmap-md"></a>

## 📄 Phần Tài Liệu: `docs/roadmap/ai_adoption_roadmap.md`

# LỘ TRÌNH VÀ ĐẶC TẢ TÍCH HỢP MULTI-AI-AGENT CHO DJANGO CRM

Tài liệu này đóng vai trò là "Master Blueprint" (Bản đồ quy hoạch tổng thể) cho quá trình nâng cấp nền tảng `crm-with-multi-agent-system` từ một ứng dụng Django truyền thống sang hệ thống Multi-AI-Agent phân cấp.

## 1. Tóm Tắt Điều Hành (Executive Summary)

Mục tiêu của dự án là đưa LLM vào tự động hóa và hỗ trợ nghiệp vụ CRM (Quản lý Yêu cầu, Bán hàng, Công việc, Tri thức, Tổng đài) mà không phá vỡ tính ổn định của hệ thống hiện tại. Triết lý thiết kế cốt lõi là **"Tự chủ trong ranh giới đóng" (Bounded Autonomy)**:

- **LLM Runtime (LangGraph Sidecar)** chỉ đóng vai trò là "Động cơ Đề xuất" (Proposal Engine), vận hành hoàn toàn phi trạng thái đối với dữ liệu CRM.
- **Django Control Plane** giữ vai trò "Động cơ Quyết định" (Decision Engine), nắm giữ toàn quyền quản lý DB, xác thực, phân quyền (Agent 0 - Deterministic Policy), và thực thi dữ liệu (Execution Ledger).
- **Kiến trúc Multi-Agent**: Không sử dụng mô hình bầy đàn tự do (Autonomous Swarm). Áp dụng cấu trúc phân cấp (Hierarchical/Star Topology) với Router tiền định, các Worker độc lập và không gian nháp (scratchpad) tách biệt để ngăn chặn ô nhiễm ngữ cảnh (Context Drift).

## 2. Giả Định và Thông Tin Cần Làm Rõ

- **Hạ tầng hiện tại**: Đang chạy SQLite (Dev), chuẩn bị dịch chuyển lên PostgreSQL 17 + pgvector. Django MVT đang chuyển dịch dần sang Next.js App Router (Frontend) và API nội bộ.
- **Xác thực**: Giả định sử dụng JWT/Session có kiểm soát RBAC qua Django.
- **Hệ thống bất đồng bộ**: Cần chốt sử dụng Celery/Redis hay một Message Queue khác (Kafka) để điều phối giữa Django và LangGraph Sidecar.

## 3. Phân Tích Hiện Trạng Hệ Thống Django

### 3.1 Phương Pháp Khảo Sát Codebase (Discovery Protocol)

Trước khi chọn use case, thực hiện 4 bước khảo sát có hệ thống:

#### Bước 1 — Liệt kê toàn bộ Model và quan hệ

```bash
python manage.py show_urls | grep -v admin   # DRF/Django REST endpoints
python manage.py graph_models --all -o models.png   # quan hệ ERD tổng thể
```

Xác định: entity nào có trường `status`/`state` (candidate cho Agent đề xuất chuyển trạng thái), entity nào có text field dài (candidate cho RAG/summarization).

#### Bước 2 — Phân tích tần suất thao tác thủ công

Kiểm tra log hoặc hỏi người dùng nghiệp vụ: thao tác nào lặp lại nhiều nhất, tốn thời gian nhất, dễ sai nhất? Đây là nơi Agent tạo giá trị cao nhất.

#### Bước 3 — Đánh giá mức độ rủi ro ghi dữ liệu

| Cấp độ | Mô tả | Xử lý Agent |
| :--- | :--- | :--- |
| **Read-only** | Chỉ đọc, không thay đổi | Agent tự do trả lời |
| **Draft/Low-risk** | Tạo bản nháp, gán nhãn | Agent đề xuất, không cần duyệt |
| **Write/High-risk** | Chuyển trạng thái Deal, gửi email | Agent tạo `ActionProposal`, bắt buộc Human Approval |
| **Irreversible** | Xóa bản ghi, gửi mail hàng loạt | Agent chỉ chuẩn bị dữ liệu, user tự bấm gửi |

#### Bước 4 — Kiểm tra chất lượng dữ liệu cho RAG

Với Knowledge Base (`help_paragraph`): đếm số bản ghi, độ dài trung bình, tần suất cập nhật. Nếu < 100 bản ghi hoặc lỗi thời > 6 tháng, RAG sẽ cho kết quả kém — cần làm sạch trước.

Dự án hiện có các module lõi: CRM (Lead, Deal, Request), Common (UserProfile, Reminder), Help (Knowledge Base), Massmail, VoIP, Tasks, Analytics.

| Module/Chức năng | Phù hợp AI Agent? | Mức độ ưu tiên | Vai trò Agent Đề xuất | Rủi ro chính |
| :--- | :--- | :--- | :--- | :--- |
| **Help (Paragraph)** | Rất cao | P0 | Agent 2 (Knowledge): Trả lời câu hỏi có trích dẫn | Hallucination, sai chính sách. |
| **CRM (Request/Deal)** | Cao | P1 | Agent 3 (Operations): Đề xuất chuyển trạng thái, khử trùng lặp | Ghi đè dữ liệu, sai luồng Approval. |
| **CRM (Sales)** | Cao | P1 | Agent 4 (Sales Intel): Chấm điểm Lead, Draft phản hồi | Rò rỉ dữ liệu chéo giữa các phòng ban. |
| **Tasks / Memo** | Cao | P1 | Agent 5 (Task): Tạo draft memo, bóc tách việc từ chat | Gán nhầm người phụ trách, spam task. |
| **Chat Nội bộ** | Trung bình | P2 | Agent 6 (Copilot): Hỗ trợ nhân viên trực tiếp | Ô nhiễm ngữ cảnh nếu chat quá dài. |
| **VoIP Webhook** | Trung bình | P3 | Agent 7 (VoIP): Bóc băng ghi âm (Deferred) | Độ trễ lớn, PII trong băng ghi âm. |
| **Massmail** | Thấp | P3 | Agent 8 (Marketing): Draft nội dung, phân khúc (Deferred) | Gửi nhầm mail hàng loạt (Cần HITL chặt). |

## 4. Lộ Trình Nâng Cấp 4 Giai Đoạn

Lộ trình tổng thể tuân thủ nguyên tắc **Incremental & Non-Breaking** — mỗi giai đoạn phải chạy được độc lập, hệ thống cũ vẫn hoạt động bình thường nếu Agent tạm ngưng.

```text
No Agent  →  Single Agent (Read-only)  →  Domain Agents (Bounded Write)  →  Multi-Agent (Coordinated)
   ↑                                                                              ↑
 Sử dụng hệ thống                                                          Star Topology + HITL
 như bình thường                                                             cho mọi thay đổi
```

| Phase | Tên | Đặc điểm | Tiêu chí thoát |
| :--- | :--- | :--- | :--- |
| **0** | Foundation | Chưa có agent. Chỉ dựng Control Plane, schema, RBAC. | `AgentRun` model chạy được, Agent 0 reject được quyền sai. |
| **1** | Single Agent (Read-Only) | 1 agent duy nhất (Agent 2 Knowledge), chỉ đọc, không ghi. | Agent 2 trả lời với citation chính xác > 80% test case. |
| **2** | Domain Agents (Bounded Write) | Thêm Agent 3, 4, 5, 6 — mỗi agent thuộc 1 domain, ghi qua `ActionProposal` + Human Approval. | User duyệt đề xuất thành công, không ghi đè dữ liệu ngoài ý muốn. |
| **3** | Multi-Agent Coordinated | Star Router, Evaluator, Deferred Agents (VoIP/Massmail) chạy Celery. | Agent phối hợp 1 task phức tạp, chuyển context giữa các domain an toàn. |

### Giai đoạn 0: Chuẩn bị Nền tảng (Control Plane Foundation)

- **Mục tiêu**: Xây dựng móng vững chắc trên Django, đảm bảo mọi ranh giới an toàn.
- **Công việc**:
  - Migrate từ SQLite sang PostgreSQL 17.
  - Chuẩn hóa hệ thống Authentication/RBAC.
  - Xây dựng model `AgentRun`, `ActionProposal`, `ToolInvocation` (Execution Ledger).
  - Implement **Agent 0 (Deterministic Policy Engine)** bằng Python để thẩm định quyền.
- **Rủi ro**: Thiết kế schema không hỗ trợ tính lũy nghiệm (Idempotency).

### Giai đoạn 1: Triển khai Agent Đầu Tiên (Read-Only)

- **Mục tiêu**: Khởi chạy LLM Sidecar (LangGraph) và Agent 2 (Knowledge).
- **Công việc**:
  - Dựng LangGraph Sidecar (Python/FastAPI) kết nối qua gRPC/Internal REST.
  - Tích hợp pgvector cho bảng `help_paragraph`.
  - Triển khai Agent 2 truy xuất tri thức nội bộ (GraphRAG-lite).
  - Áp dụng Human-in-the-Loop cho việc đánh giá chất lượng câu trả lời.
- **Tiêu chí**: Agent 2 trả về kết quả có Source Evidence ID chính xác.

### Giai đoạn 2: Multi-Agent Vận Hành (Bounded Operations)

- **Mục tiêu**: Đưa Agent 3, 4, 5, 6 vào hoạt động tạo đề xuất (ActionProposal).
- **Công việc**:
  - Mở rộng Tool Registry trên Django (Tool chuyển deal, tool tạo task).
  - Triển khai Star Topology Router tại Sidecar.
  - Tích hợp UX/UI: Modal duyệt đề xuất, Hiển thị trạng thái (Thinking, Executing).
- **Tiêu chí**: Agent sinh đề xuất đúng schema, Django chặn được đề xuất sai quyền, User bấm duyệt thành công.

### Giai đoạn 3: Tối Ưu Hóa & Deferred Agents (Deferred / Async)

- **Mục tiêu**: Đưa Agent 7 (VoIP) và Agent 8 (Massmail) vào luồng bất đồng bộ.
- **Công việc**:
  - Tích hợp Celery cho các Agent xử lý lâu (bóc băng âm thanh, tạo phân khúc bulk).
  - Thiết lập Evaluator Agent (Semantic) chấm điểm chất lượng tự động.
  - Áp dụng Token Circuit Breaker và Latency Budget.

## 5. Kiến Trúc Đề Xuất

**Phương án Chọn: Django Control Plane + LLM Sidecar (LangGraph) + Postgres Checkpointer.**

```text
[ Client (Next.js / Django MVT) ]
               │ (JWT / Roles)
               ▼
[ Django Backend (Control Plane) ] ──(Ghi/Đọc)──> [ PostgreSQL CRM DB ]
  ├─ Policy Engine (Agent 0)
  ├─ Execution Ledger & ACL
  └─ Context Sanitizer (Lọc PII)
               │ (Authenticated DTO / gRPC / HTTP)
               ▼
[ LLM Sidecar (LangGraph Runtime) ] ──(Chỉ lưu State)──> [ PG Checkpointer DB ]
  ├─ Star Router
  ├─ Independent Scratchpads (Agents 2-8)
  └─ Evaluator/Critic (Content Quality only)
```

- **Ưu điểm**: Phân lập hoàn toàn rủi ro bảo mật (Zero DB Access for LLM). Khả năng mở rộng Sidecar độc lập.
- **Nhược điểm**: Cần thiết lập giao thức liên lạc (Contract) chặt chẽ giữa 2 hệ thống.

So sánh 3 phương án trước khi chốt:

| Tiêu chí | A. Django Monolith (agent chạy trong process) | B. Django + AI Service (Sidecar) | C. Django + AI Service + Celery/Redis + pgvector |
| :--- | :--- | :--- | :--- |
| Độ phức tạp | Thấp nhất | Trung bình | Cao nhất |
| Không phá vỡ hệ thống | ❌ LLM chậm block worker Django | ✅ Tách process | ✅ Tách process + queue |
| Bảo mật (LLM chạm DB) | ❌ Cùng DB connection | ✅ Zero DB access | ✅ Zero DB access |
| Scale độc lập LLM | ❌ | ✅ | ✅ |
| Phù hợp giai đoạn | Prototype nội bộ ≤ 1 agent | Phase 1 (Agent 2) | Phase 2-3 (Multi-Agent) |

Kết luận: bắt đầu **B** ngay từ Phase 1 (Sidecar vẫn 1 process FastAPI nhỏ, không cần Celery), nâng lên **C** khi có nhiều agent + task dài. **CẤM A** cho production — request Django bị block khi LLM treo.

## 6. Backend / API Checklist

- [ ] Xây dựng bảng `AgentRun` (UUID, status, budget) và `ActionProposal` (chờ duyệt).
- [ ] Xây dựng bảng `ToolInvocation` lưu khóa lũy nghiệm `(run_id, tool_call_id)`.
- [ ] Viết **Agent 0 (Deterministic Policy Engine)** để validate DTO và cấp quyền.
- [ ] Endpoint `/api/ai/runs`: Khởi tạo Run.
- [ ] Endpoint `/api/ai/runs/{run_id}/resume`: Resume sau khi Human duyệt. Bắt buộc trích xuất `actor` từ JWT, không lấy từ body.
- [ ] Cấu hình Celery cho các tác vụ Agent quá 30s.
- [ ] **Rate Limit**: Giới hạn request/hour/user. SDK/LangGraph SDK có sẵn:

  ```python
  # settings.py
  AI_RATE_LIMIT_PER_USER = 30  # requests per hour
  AI_RATE_LIMIT_BURST = 5      # requests per minute
  ```

  Triển khai qua Django middleware hoặc Redis-based token bucket.
- [ ] **Timeout/Retry**:

  ```python
  # ai_gateway/tasks.py
  @shared_task(bind=True, time_limit=120, soft_time_limit=110)
  def run_agent_task(self, run_id: str):
      try:
          agent_run = AgentRun.objects.get(id=run_id)
          result = execute_agent_graph(agent_run)  # LangGraph entrypoint
          agent_run.status = "COMPLETED"
          agent_run.result = result
      except SoftTimeLimitExceeded:
          agent_run.status = "NEEDS_ATTENTION"
          agent_run.error = "Timeout after 110s"
      except Exception as e:
          agent_run.status = "FAILED"
          agent_run.error = str(e)
          raise self.retry(exc=e, countdown=60, max_retries=2)
  ```

  ⚠️ **CẤM retry mù**: chỉ retry khi idempotent và error là transient (connection timeout, 503). Nếu mutation đã diễn ra → không retry, chuyển `NEEDS_ATTENTION`.
- [ ] **Agent Gateway** — Django view xử lý request/response, validate, gọi task:

  ```python
  # ai_gateway/views.py
  @permission_classes([IsAuthenticated])
  @api_view(['POST'])
  def create_agent_run(request):
      serializer = AgentRunSerializer(data=request.data)
      serializer.is_valid(raise_exception=True)
      agent_run = serializer.save(user=request.user, status="PENDING")
      # Policy Engine check
      if not policy_engine.can_start_run(request.user, agent_run):
          return Response(status=status.HTTP_403_FORBIDDEN)
      run_agent_task.delay(str(agent_run.id))
      return Response(AgentRunSerializer(agent_run).data, status=201)
  ```

- [ ] **Idempotency** — mỗi `ToolInvocation` có khóa `(run_id, tool_call_id)`. duplicate tool call bị từ chối:

  ```python
  # models.py
  class ToolInvocation(models.Model):
      run = models.ForeignKey(AgentRun, on_delete=models.CASCADE)
      tool_call_id = models.CharField(max_length=255)
      class Meta:
          constraints = [
              models.UniqueConstraint(fields=['run', 'tool_call_id'], name='unique_tool_call')
          ]
  ```

## 7. Frontend / UX Checklist

- [ ] Hiển thị trạng thái đa dạng: *Idle, Thinking (pulsing), Proposing, Waiting Approval, Executing, Error*.
- [ ] **Human-in-the-Loop Modal**: Hiển thị rõ dữ liệu chuẩn bị thay đổi (Diff view) và yêu cầu bấm Approve/Reject.
- [ ] **Citation/Provenance**: Mọi dữ liệu do Agent 2, 4 sinh ra phải có link click được về bản ghi gốc.
- [ ] Tách stream `Thought` (Collapsible) và stream `Answer` (Main UI).
- [ ] **Chat Panel**: Khung chat cố định, nhập bằng Enter (Shift+Enter xuống dòng), tự scroll xuống tin mới nhất, giữ draft khi refresh (localStorage/sessionStorage).
- [ ] **History Panel**: Danh sách các Run trước (PENDING / COMPLETED / NEEDS_ATTENTION / REJECTED), click vào xem toàn bộ Thought trace + ToolInvocations + kết quả. Đây là bằng chứng audit bắt buộc khi tranh chấp dữ liệu.
- [ ] **Error/Retry UX**: Nếu `NEEDS_ATTENTION` → hiển thị rõ "Hành động chưa hoàn tất, liên hệ quản trị" (CẤM tự retry). Nếu `FAILED` (transient) → hiển thị nút "Thử lại" duy nhất, không auto-retry nhiều lần.
- [ ] **Accessibility**: ARIA live region cho stream cập nhật (`aria-live="polite"`), focus trap trong Approval Modal, mã màu kèm icon (không chỉ màu đỏ/xanh), touch target ≥ 44px, đủ contrast (WCAG AA).

## 8. Database Checklist

- [ ] Tách biệt hoàn toàn DB/Schema của CRM và DB của LangGraph Checkpointer.
- [ ] Cấm LLM Sidecar gọi trực tiếp ORM của Django. Mọi read/write phải qua Internal API.
- [ ] Chế độ Soft-Delete và Retention policy 30 ngày cho các bản nháp (ActionProposal) bị reject.
- [ ] Trạng thái `NEEDS_ATTENTION` — fallback / timeout giữa chừng (CẤM retry mù).
- [ ] Model `AgentSession` — nhóm nhiều `AgentRun` theo conversation:

  ```python
  class AgentSession(models.Model):
      user = models.ForeignKey(User, on_delete=models.CASCADE)
      created_at = models.DateTimeField(auto_now_add=True)
      ended_at = models.DateTimeField(null=True, blank=True)
  ```

- [ ] Model `AgentMessage` — lưu user input và Agent output (có role enum):

  ```python
  class AgentMessage(models.Model):
      session = models.ForeignKey(AgentSession, on_delete=models.CASCADE, related_name='messages')
      role = models.CharField(max_length=10, choices=[('user', 'User'), ('assistant', 'Assistant'), ('tool', 'Tool')])
      content = models.TextField()
      created_at = models.DateTimeField(auto_now_add=True)
  ```

- [ ] Model `AuditLog` — bất biến, không xóa, ghi lại mọi thao tác duyệt/từ chối/thực thi:

  ```python
  class AuditLog(models.Model):
      actor = models.ForeignKey(User, on_delete=models.PROTECT)
      action = models.CharField(max_length=50)   # e.g., "APPROVE_PROPOSAL", "EXECUTE_TOOL"
      target_type = models.CharField(max_length=50)  # model name, e.g., "crm.Deal"
      target_id = models.CharField(max_length=255)
      detail = models.JSONField(default=dict)
      ip = models.GenericIPAddressField(null=True)
      timestamp = models.DateTimeField(auto_now_add=True)
  ```

- [ ] **Vector Store**: PostgreSQL `pgvector` extension gắn vào `help_paragraph` — index bằng `vector_cosine_ops`:

  ```sql
  CREATE EXTENSION IF NOT EXISTS vector;
  CREATE INDEX ON help_paragraph USING hnsw (embedding vector_cosine_ops);
  ```

- [ ] **Index tối thiểu**: `AgentRun(user, status)`, `ToolInvocation(run_id)`, `AgentProposal(status, created_at)`, `AgentMessage(session_id)`.

## 9. AI Service (Sidecar) Checklist

- [ ] **Định tuyến (Routing)**: Supervisor nhận Context DTO -> chuyển việc cho 1 Worker duy nhất. Cấm Swarm/A2A tự do.
- [ ] **Chống Ô nhiễm Ngữ cảnh**: Cấp Scratchpad độc lập cho từng Worker.
- [ ] **Evaluator (Critic)**: Dùng LLM đánh giá chất lượng văn phong, chính tả, độ dài. (Không đánh giá quyền bảo mật).
- [ ] **Max Iterations**: Giới hạn đệ quy cứng trong đồ thị (vd: max 10 steps).
- [ ] **Prompt Registry**: Mỗi agent có file versioned (`prompts/agent_2_v1.2.md`), load qua `langchain.hub` hoặc custom `PromptLoader`. Mọi thay đổi prompt phải qua Git PR, có eval set đi kèm. CẤM hard-code prompt trong code.
- [ ] **Tool Registry**: Danh sách tool mỗi agent được khai báo ở 1 nơi, kèm JSON Schema cho input. Agent chỉ được gọi tool có trong registry:

  ```python
  # ai_gateway/registry.py
  TOOL_REGISTRY = {
      "agent_2_knowledge": ["vector_search_paragraph", "get_product_info"],
      "agent_3_operations": ["propose_deal_stage", "merge_requests", "list_open_deals"],
  }
  ```

- [ ] **Memory**:
  - **Short-term**: lưu trong `AgentSession` (giới hạn 20 message gần nhất, trượt cửa sổ).
  - **Long-term**: vector DB với user preference (consent của user trước).
  - **Scratchpad**: tách biệt theo Worker, không share giữa Agent 2 và 3.
- [ ] **Observability**: Tích hợp LangSmith/LangFuse để trace từng node, log token usage, latency, error. Dashboard cảnh báo khi `P95 latency > 5s` hoặc `token/run > 15k`.
- [ ] **Fallback Chain**: Nếu LLM chính lỗi (rate limit, timeout) → tự động chuyển sang model phụ (vd: GPT-4o → Claude Sonnet). Nếu cả chain fail → trả "Tôi không thể xử lý yêu cầu này, vui lòng liên hệ hỗ trợ" + tạo ticket thủ công.
- [ ] **Context Window Guard**: Trước khi gọi LLM, kiểm tra tổng token ước lượng. Nếu > 80% context window → tóm tắt phần cũ hoặc reject request với thông báo rõ.

## 10. Security & Guardrails Checklist

- [ ] **Chống Indirect Prompt Injection**: Lọc/Masking mọi PII, HTML, mã độc từ mô tả của khách hàng trước khi đưa vào context.
- [ ] **Cấm LLM-Evaluating-LLM cho Bảo mật**: Phê duyệt quyền phải bằng Code Python (Agent 0).
- [ ] Nguyên tắc Đặc quyền Tối thiểu (Least Privilege) cấp ở mức Record, không cấp ở mức Bảng.

## 11. Evaluation Checklist

| Metric | Ý nghĩa | Ngưỡng |
| :--- | :--- | :--- |
| **Proposal Acceptance Rate** | Tỷ lệ đề xuất được duyệt không cần sửa | > 85% |
| **Correction Edit Distance** | Mức độ user phải sửa lại draft của Agent | < 15% |
| **Fallback Rate** | Tỷ lệ Agent đầu hàng, chuyển human | < 20% |
| **Latency (Sync)** | Trễ tới token đầu tiên (Chat/Copilot) | < 1.5s |

## 12. Mẫu Agent Card Định Hướng

| Thuộc tính | Agent 3 (Operations) | Agent 2 (Knowledge) |
| :--- | :--- | :--- |
| **Mục đích** | Đề xuất hành động nghiệp vụ (Deal, Request) | Trả lời câu hỏi nội quy, sản phẩm |
| **Phạm vi** | `crm.Deal`, `crm.Request` | `help.Paragraph`, `crm.Product` |
| **Tools allowed** | `propose_deal_stage`, `merge_requests` | `vector_search_paragraph` |
| **Dữ liệu được GHI** | TẠO BẢN NHÁP (`ActionProposal`) | KHÔNG |
| **Human Approval** | **BẮT BUỘC** (Trừ phân loại nhãn thấp) | KHÔNG YÊU CẦU |
| **Rủi ro** | Chuyển sai trạng thái Deal -> Sai doanh thu | Hallucination (Sinh thông tin giả) |

Template chuẩn khi định nghĩa 1 Agent mới (điền đủ 9 trường trước khi code):

```yaml
agent_card:
  id: agent_N_ten_ngan_gon          # slug duy nhất, dùng làm key trong TOOL_REGISTRY
  version: 1.0                      # tăng khi thay đổi prompt/tools
  mục_đích: |                       # 1 câu: agent giải quyết vấn đề gì cho user
  phạm_vi_models: []                # whitelist model Django được đọc (vd: ["crm.Deal"])
  tools_allowed: []                 # whitelist tool trong TOOL_REGISTRY
  quyền_ghi: none | proposal | direct   # direct bị cấm ở Phase 1-2
  human_approval: bắt_buộc | tùy_chọn | không
  budget:                           # ngắt an toàn
    max_tokens_per_run: 15000
    max_iterations: 10
    timeout_seconds: 120
  fallback:                         # hành vi khi lỗi chain
    on_llm_error: chuyển_model_phụ | trả_lỗi_user
    on_timeout: NEEDS_ATTENTION
```

## 13. Danh Sách Tài Liệu Đã & Cần Cập Nhật

- [x] `docs/roadmap/ai_adoption_roadmap.md` (Tài liệu này - Master Plan).
- [x] `docs/multi_agent_crm_upgrade_specification.md` (Kiến trúc Django - Sidecar).
- [x] `docs/langgraph_sidecar_execution.md` (Đặc tả runtime LLM).
- [x] `docs/agents/README.md` (Topology Agent 0-8).
- [x] `docs/api/ai_ingress_api.md` (Đặc tả Internal API).
- [x] `docs/frontend/ai_ux_guidelines.md` (Đặc tả UI Component).

## 14. Roadmap Triển Khai (30-60-90-180 Days)

- **30 ngày đầu (Foundation)**: Setup Postgres 17, viết Django Agent 0 (Policy Engine), dựng model `AgentRun`, `ActionProposal`.
- **60 ngày tiếp (Agent 2)**: Deploy LangGraph Sidecar, RAG Pipeline cho `help_paragraph`. Trả về kết quả đầu tiên trên UI.
- **90 ngày tiếp (Agent 3, 4, 5, 6)**: Mở rộng Tool Registry, đưa luồng Proposal-Approval vào Deal/Request. Tích hợp Generative UI.
- **6 tháng (Deferred Agents & Scale)**: Triển khai Agent 7 (VoIP) và Agent 8 (Massmail) qua Celery. Giám sát LangSmith.

## 15. Anti-Patterns Cần Tránh

| # | Anti-Pattern | Hậu quả | Cách tránh |
| :--- | :--- | :--- | :--- |
| 1 | **"AI all-in-one" — nhồi tất cả vào 1 mega-agent** | Prompt dài > 10k token, hallucination tăng, khó debug | 1 agent = 1 domain. tách rõ scope + tool. |
| 2 | **LLM có quyền ghi trực tiếp vào DB** | LLM inject SQL sai hoặc delete nhầm | LLM chỉ sinh proposal JSON. Django validate + thực thi. |
| 3 | **Chạy agent trên cùng Django process** | Block request khác khi LLM nghĩ 10s+ | Celery task async. Django chỉ trả run_id, frontend poll/SSE. |
| 4 | **Không giới hạn context window** | API trả error 400 do vượt token limit | ContextWindowGuard kiểm tra trước khi gọi LLM. |
| 5 | **Retry mù khi mutation đã xảy ra** | Duplicate tool calls, ghi đè dữ liệu | Khóa lũy nghiệp `(run_id, tool_call_id)`. FAIL → NEEDS_ATTENTION, không retry. |
| 6 | **Share scratchpad giữa các agent** | Agent 2 thấy thông tin nhạy cảm của Agent 3 | mỗi agent có scratchpad riêng, không cross-read. |
| 7 | **Prompt hard-code trong Python files** | Không review được, không version được, dễ drift | Prompt ở `prompts/` folder, version theo Git, PR kèm eval set. |
| 8 | **Không có audit log** | Không trace được ai approve proposal nào, khi nào | Bảng `AuditLog` bất biến, ghi mọi action từ user và system. |
| 9 | **"Self-healing" agent tự fix lỗi** | Agent loop vô hạn khi context corrupt | Max iterations = 10. Nếu hết budget → trả kết quả partial + warning. |
| 10 | **Chạy production chưa có eval set** | Không biết prompt mới tốt hơn hay tệ hơn | Mỗi prompt version đi kèm eval set. Chạy eval trước khi merge PR. |
| 11 | **Người dùng không biết agent đang làm gì** | Mất trust, sợ hệ thống "tự động hóa" | Thought trace visible (collapsible), status indicator rõ ràng, explanation cho mọi action. |

## 16. Câu Hỏi Cần Làm Rõ Với Đội Dự Án

1. **SSO/Identity**: Hệ thống có dự kiến dùng Keycloak/Auth0 để cấp JWT, hay dùng Session Auth truyền thống của Django?
2. **Ngân sách LLM**: Ưu tiên tốc độ (Gemini 1.5 Flash / Claude Haiku) cho Worker, hay ưu tiên logic sâu (GPT-4o / Claude Opus) bất chấp chi phí?
3. **Queue System**: Đã có sẵn cluster Redis/Celery đủ mạnh cho các task dài hạn chưa?



---
