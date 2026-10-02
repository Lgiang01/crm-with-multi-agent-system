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
