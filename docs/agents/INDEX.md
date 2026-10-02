# Tô-pô năng lực Agent (Capability topology)

> **LƯU Ý**: Tài liệu phụ trợ. Xin vui lòng tham khảo bản quy hoạch tổng thể mới nhất tại [../roadmap/ai_adoption_roadmap.md](../roadmap/ai_adoption_roadmap.md) bao gồm lộ trình 4 giai đoạn, kiến trúc 4 trụ cột và checklist chuẩn hóa.

## Trạng thái (Status)

**Đặc tả MỤC TIÊU (TARGET) — chưa triển khai.** CRM hiện tại chưa có `agent_runtime`, LangGraph, Gemini SDK, Celery, Django Ninja, PostgreSQL/pgvector hoặc các domain service mục tiêu. Xem [Trạng thái bàn giao AI (AI delivery status)](../site/ai-delivery-status.md).

## Kiến trúc tô-pô (Topology)

```text
Django control plane
  Agent 0: chính sách / kiểm toán tiền định (deterministic policy/audit)
  Agent 1: điều phối ingress / run / proposal
            ↕ authenticated versioned contract
LLM sidecar
  Agent 2: truy xuất tri thức (knowledge retrieval)
  Agent 6: copilot hỗ trợ nhân viên / năng lực hội thoại (staff copilot/conversation)
  Agent 3: năng lực vận hành có giới hạn (bounded operations capability)
  Agent 4/5/7/8: các năng lực trì hoãn bên trong các node (deferred capabilities)
```

Django là nguồn chân lý nghiệp vụ (business truth). Sidecar không nắm giữ thông tin xác thực database CRM, quyền ORM hay truy cập ModelAdmin. Các năng lực không gọi trực tiếp lẫn nhau; sidecar trả về kết quả đọc có cấu trúc, bản nháp (draft), đề xuất (proposal), yêu cầu bàn giao (handoff request) hoặc báo lỗi.

## Hợp đồng LangGraph chung

Một `StateGraph` phẳng nhận capability allowlist từ Django, không dùng supervisor/swarm hay self-routing. Agent 0 (policy) và Agent 1 (ingress/run) thuộc Django control plane; Agent 2–4 là Stage I nodes `knowledge`, `operations`, `sales`; Agent 5–8 là routes deferred chỉ trả draft/proposal khi phase riêng mở gate. Checkpoint dùng `thread_id = AgentRun UUID`, chỉ khôi phục execution và không thay thế proposal, policy, approval hay ledger Django.

Xem [hướng dẫn LangGraph sidecar](../langgraph_sidecar_execution.md) và [canonical Stage I plan](../plans/260928-multi-agent-crm-stage-i/plan.md).
Xem [hướng dẫn LangGraph sidecar](../langgraph_sidecar_execution.md) và [kế hoạch chuẩn tắc Giai đoạn I](../../plans/260928-multi-agent-crm-stage-i/plan.md).

## Ma trận trạng thái (Status matrix)

| Thành phần (Component) | Trạng thái (Status) | Chế độ bàn giao ban đầu (Initial delivery mode) |
| --- | --- | --- |
| Agent 0 policy/audit | TARGET | Chặn/ghi nhận đề xuất; không biến đổi dữ liệu nghiệp vụ |
| Agent 1 run/sidecar coordinator | TARGET | Chế độ chạy bóng chỉ đọc (read-only shadow) |
| Agent 2 knowledge | TARGET | Hệ thống GraphRAG-lite: truy xuất cục bộ, duyệt đồ thị 1–2 hop, trích dẫn nguồn |
| Agent 3 operations | TARGET | Chỉ tạo đề xuất khử trùng lặp và workflow |
| Agent 4 sales intelligence | TARGET | Chỉ đọc giải thích và khuyến nghị |
| Agent 5 task capability | TARGET | Chỉ tạo bản nháp ghi chú/công việc (memo/task drafts) |
| Agent 6 copilot/handoff | TARGET | Bản nháp nội bộ; không gửi ra bên ngoài |
| Agent 7 VoIP | TARGET, Phase 3B | Tạm hoãn (deferred) |
| Agent 8 marketing | TARGET, sau này | Chỉ nháp / phê duyệt (draft/approval only) |

## Các chốt chặn chung (Shared gates)

1. Tác nhân đã xác thực (authenticated actor) và phân quyền bản ghi được trích xuất hoàn toàn ở phía server.
2. Phiên bản/schema của tool và mức rủi ro hành động được lấy từ registry tĩnh (static registry).
3. Mỗi mục trong sổ cái đề xuất/thực thi bền vững (execution ledger) sử dụng khóa duy nhất `(run_id, tool_call_id)`.
4. Bằng chứng bắt buộc (evidence) phải có ID nguồn/phiên bản bất biến (immutable source IDs/revisions).
5. Phê duyệt (approval) xác nhận quyền sở hữu một đề xuất nguyên tử (atomically); phát lại (replay) trả về kết quả đã lưu.
6. Hết thời gian chờ (timeout) sau thao tác biến đổi dữ liệu chưa chắc chắn sẽ chuyển sang trạng thái `NEEDS_ATTENTION`; tuyệt đối không thử lại mù quáng (no blind retry).
7. Thông tin định danh cá nhân (PII) được đưa vào danh sách trắng/loại bỏ (redacted) trước khi ghi log, checkpoint và đưa vào context của provider.
8. Các hành động rủi ro cao/bên ngoài/phá hủy dữ liệu không bao giờ được tự động hóa có giới hạn (never bounded-auto).

## Điểm nối CRM hiện tại (Existing CRM seams)

- Luồng Request: `crm/models/request.py:172`, `crm/site/requestadmin.py:256`.
- Luồng Deal: `crm/site/dealadmin.py:419`.
- Quy tắc Task: `tasks/models/task.py:53`, `tasks/models/task.py:78`.
- Nguồn tri thức: `help/models.py:89`, `crm/models/product.py:29`.
- Chat: `chat/models.py:12`.
- Bản ghi chất lượng: `quality/models/transaction_quality.py:30`.
- VoIP webhook: `voip/views/voipwebhook.py:22`.
- Massmail: `massmail/utils/sendmassmail.py:82`.

## Các Agent thành phần (Spokes)

- [Agent 0 — Chính sách (Policy)](agent_0_supervisor.md)
- [Agent 1 — Điều phối (Coordinator)](agent_1_orchestrator.md)
- [Agent 2 — Tri thức GraphRAG-lite (Knowledge)](agent_2_graphrag_knowledge.md)
- [Agent 3 — Vận hành (Operations)](agent_3_operations.md)
- [Agent 4 — Trí tuệ bán hàng (Sales Intelligence)](agent_4_sales_intelligence.md)
- [Agent 5 — Quản lý công việc (Task)](agent_5_task_management.md)
- [Agent 6 — Trợ lý Copilot (Copilot)](agent_6_omnichannel_copilot.md)
- [Agent 7 — Thoại VoIP (VoIP)](agent_7_voip_telephony.md)
- [Agent 8 — Tiếp thị (Marketing)](agent_8_marketing.md)
