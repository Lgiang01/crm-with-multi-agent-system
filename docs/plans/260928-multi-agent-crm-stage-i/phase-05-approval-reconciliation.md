# Phase 05 — Phê Duyệt, Kiểm Toán và Đối Soát (Approval, Audit & Reconciliation)

**Kết quả (Outcome):** Phê duyệt từ con người nhận quyền xử lý nguyên tử một đề xuất (atomic claim), thực thi một thao tác nghiệp vụ và đối soát các trạng thái mơ hồ.

- **Điều kiện tiên quyết (Prerequisite):** Hoàn thành Phase 03–04 và đã bóc tách service mục tiêu.
- **Ranh giới (Boundary):** Endpoint tiếp tục chạy (resume endpoint) suy luận chủ thể từ yêu cầu đã xác thực; phần thân request (body) tuyệt đối không cung cấp quyền hạn, phạm vi mục tiêu, mức rủi ro hoặc người dùng hiệu lực.
- **Nội dung công việc (Work):** Khóa đề xuất thuộc luồng xử lý; xác minh ACL/phiên bản phát hành/bằng chứng; tạo mới hoặc tái sử dụng bản ghi sổ cái duy nhất `(run_id, tool_call_id)`; gọi service/outbox; lưu trữ kết quả cuối cùng (terminal result) bền vững; chỉ kích hoạt lại LangGraph sau khi đã có kết quả cuối cùng bền vững.
- **Chốt kiểm soát (Gate):** Thao tác click đúp/phê duyệt đồng thời chỉ thực thi và trả về một kết quả duy nhất; từ chối đề xuất sẽ không ghi dữ liệu; timeout sau khi ghi dữ liệu phải chuyển thành trạng thái `NEEDS_ATTENTION`; người phụ trách đối soát xác minh hiệu ứng dựa trên mã tương quan (correlation) và bằng chứng.
- **Cơ chế khôi phục (Rollback):** Vô hiệu hóa phiên bản phát hành phê duyệt; lưu giữ nguyên vẹn đề xuất/sổ cái/nhật ký kiểm toán; các trường hợp cần chú ý chưa được giải quyết sẽ chặn mọi quy trình tự động hóa tiếp theo.

Tài liệu tham khảo: [Phê duyệt/tiếp tục Agent 1](../../agents/agent_1_orchestrator.md).
