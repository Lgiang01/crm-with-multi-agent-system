# Agent 1 — Tiếp nhận và điều phối sidecar (Ingress and sidecar coordination)

## Trạng thái (Status)

**MỤC TIÊU (TARGET) — chưa triển khai.** Các route hiện tại là các URL Django/Admin thông thường; chưa có router Ninja hoặc runtime LangGraph: `webcrm/urls.py:14`.

## Mục đích (Purpose)

Django tiếp nhận các sự kiện webhook/UI đã được xác thực, tạo trạng thái bền vững trên control-plane, sau đó gọi LLM sidecar độc lập thông qua một hợp đồng có phiên bản và được xác thực (authenticated versioned contract). Đây là tầng điều phối, không phải là dịch vụ ủy quyền cho LLM.

## Điểm nối tích hợp HIỆN TRẠNG (AS-IS integration seams)

- Các route website/contact và app: `webcrm/urls.py:14`.
- Luồng tạo/chuyển đổi Request trên Admin: `crm/site/requestadmin.py:256`.
- Quyền hạn hiện có: `crm/utils/clarify_permission.py:6`.
- Trích xuất vai trò người dùng hiện có: `common/utils/usermiddleware.py:74`.

## Vòng đời MỤC TIÊU (TARGET lifecycle)

```text
tiếp nhận sự kiện → xác nhận tính lũy nghiệm (idempotency claim) → AgentRun → sidecar đọc / tạo đề xuất
→ Quyết định chính sách (PolicyDecision) → đề xuất được lưu bền vững
→ từ chối | xác nhận phê duyệt nguyên tử (atomic approval claim) → domain service
→ hoàn tất (completed) | cần chú ý (needs_attention)
```

Tính duy nhất của sự kiện gửi đến (inbound event) phải nhận biết được nhà cung cấp (provider-aware), ví dụ `(channel, provider_event_id)`; chỉ dùng hash của sự kiện là không đủ khi đã biết ngữ nghĩa phát lại (replay semantics) của nhà cung cấp. Sidecar chỉ nhận một run/thread ID ẩn danh (opaque), phạm vi năng lực được cấp phép, phiên bản release/tool, context đã được làm sạch và deadline thời gian xử lý.

## Phê duyệt và tiếp tục (Approval and resume)

Đường dẫn request phê duyệt nắm giữ run ID. Django trích xuất người phê duyệt từ session/token và nạp đề xuất ở phía server. Hành vi bắt buộc:

1. Xác minh run đang ở trạng thái chờ (pending) và đề xuất thuộc về run trong path;
2. Xác thực quyền của người phê duyệt đối với hành động trong đề xuất và bản ghi tương ứng;
3. Dùng `select_for_update` / cập nhật có điều kiện để xác nhận quyền sở hữu duy nhất cho đúng một đề xuất;
4. Tạo mới hoặc tái sử dụng sổ cái thực thi duy nhất `(run_id, tool_call_id)`;
5. Thực thi qua domain service / outbox;
6. Trả về kết quả cuối cùng đã lưu khi có retry hoặc double-click.

Lỗi timeout không thể chứng minh thao tác ghi có được commit hay không. Đánh dấu hiệu ứng mơ hồ là `NEEDS_ATTENTION`, bảo toàn correlation/evidence và không tự động chạy lại.

## Ranh giới LangGraph (LangGraph boundary)

LangGraph là runtime sidecar, không phải supervisor của Django. Stage I dùng một `StateGraph` phẳng với capability do Agent 1 allowlist: `knowledge` (Agent 2), `operations` (Agent 3) hoặc `sales` (Agent 4). Agent 0 policy và Agent 1 ingress/run ownership nằm ngoài graph; graph không tự chọn agent/tool và không có node CRM execution.

Sidecar nhận `run_id`, `thread_id = AgentRun UUID`, capability, release/tool version, context đã làm sạch, evidence DTO và deadline. Nó chỉ trả read result, draft, proposal, handoff request hoặc lỗi schema-valid. Django kiểm schema/version/tool, lưu proposal, rồi mới gọi policy. Mọi field lạ, release cũ, tool cấm hoặc context chưa làm sạch đều bị từ chối.

Nếu dùng `interrupt()`, graph phải compile với checkpointer bền vững, backend được setup trước, least-privilege state store tách CRM DB và retention được ghi nhận. Pause chỉ xảy ra sau khi proposal đã được Django lưu bền vững. Resume endpoint phải lock/claim proposal và chạy domain service trước; sau đó mới gọi `Command(resume=terminal_result)`. `interrupt()` chạy lại node khi resume nên node pause không được tạo proposal, gửi request hay tạo tác dụng phụ trước interrupt.

Checkpoint không phải nguồn chân lý nghiệp vụ; `AgentRun`, `ActionProposal`, `PolicyDecision` và ledger Django mới là nguồn chân lý. Crash sau proposal chỉ truy vấn Django theo run/proposal ID; timeout sau write thành `NEEDS_ATTENTION`, không retry mù.

## Các route ban đầu (Initial routes)

| Hợp đồng (Contract) | Năng lực ban đầu (Initial capability) |
|---|---|
| Inbound acceptance (Tiếp nhận đầu vào) | Tạo run bền vững và lũy nghiệm (idempotent) |
| Context request (Yêu cầu context) | Chỉ đọc, phân phạm vi và đã làm sạch |
| Proposal submission (Gửi đề xuất) | Xác thực schema, không tự thực thi |
| Approve/reject (Duyệt / từ chối) | Xác nhận quyền xử lý nguyên tử được cấp phép |
| Status (Trạng thái) | Xem run / audit theo phạm vi tác nhân |

Các kết nối tiếp nhận từ bên ngoài và tự động hóa hướng tới khách hàng được tạm hoãn. Bắt đầu với các request chạy bóng (shadow) chỉ đọc / nội bộ.

## Các bài test bắt buộc (Required tests)

- Trùng lặp sự kiện đầu vào (duplicate inbound event);
- Lệch tác nhân / run (actor/run mismatch);
- Phê duyệt đồng thời hai lần (concurrent double approval);
- Khôi phục sau sự cố sập sidecar / khôi phục checkpoint;
- Từ chối đề xuất / release đã lỗi thời;
- Timeout sau thao tác domain;
- Sidecar không thể yêu cầu tool bị cấm hoặc context chưa làm sạch.

## Tài liệu tham khảo (References)

- [Vòng đời tổng thể (Master lifecycle)](../multi_agent_crm_upgrade_specification.md#41-lifecycle)
- [Hướng dẫn LangGraph sidecar](../langgraph_sidecar_execution.md)
- [Agent 2 GraphRAG-lite](agent_2_graphrag_knowledge.md)
- [Engine chính sách (Policy engine)](agent_0_supervisor.md)
