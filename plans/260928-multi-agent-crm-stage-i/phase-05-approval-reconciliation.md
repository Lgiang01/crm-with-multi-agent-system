# Phase 05 — Phê duyệt, Kiểm toán và Đối soát (Approval, Audit & Reconciliation)

**Kết quả đầu ra (Outcome):** Con người thực hiện phê duyệt sẽ nhận quyền xử lý nguyên tử (atomically claim) đúng một đề xuất, kích hoạt thực thi đúng một thao tác nghiệp vụ domain, và đối soát triệt để mọi trạng thái mơ hồ.

- **Điều kiện tiên quyết (Prerequisite):** Hoàn thành Phase 03, Phase 04 và các service đích đã được bóc tách từ Phase 02.
- **Ranh giới kiến trúc (Boundary):** Endpoint tiếp tục quy trình (`resume`) tự động suy ra danh tính tác nhân từ yêu cầu đã xác thực; phần thân yêu cầu (body) tuyệt đối không được phép tự cung cấp quyền hạn, phạm vi đối tượng đích, mức độ rủi ro hay người dùng ủy quyền.
- **Khối lượng công việc (Work):** Khóa bản ghi đề xuất thuộc quyền sở hữu của đường dẫn xử lý; xác minh danh sách kiểm soát quyền (ACL), trạng thái phát hành và bằng chứng kiểm chứng; tạo mới hoặc tái sử dụng mục sổ cái duy nhất theo cặp `(run_id, tool_call_id)`; gọi service nghiệp vụ và ghi nhận outbox; lưu bền vững kết quả cuối cùng; chỉ kích hoạt tiếp tục LangGraph (`resume`) khi đã có kết quả bền vững được ghi nhận trên đĩa.
- **Cổng nghiệm thu (Gate):** Xử lý bấm đúp (double-click) hoặc nhiều yêu cầu phê duyệt đồng thời chỉ trả về đúng một kết quả duy nhất; thao tác từ chối (reject) tuyệt đối không ghi dữ liệu vào CRM; nếu xảy ra timeout sau khi đã ghi dữ liệu, trạng thái phải chuyển thành `NEEDS_ATTENTION`; người chịu trách nhiệm đối soát sẽ xác minh tác động thực tế dựa trên mã tương quan (correlation) và bằng chứng lưu lại.
- **Cơ chế Rollback (Rollback):** Vô hiệu hóa tính năng phát hành phê duyệt; bảo lưu toàn bộ đề xuất, sổ cái và nhật ký kiểm toán; bất kỳ mục nào chưa giải quyết trong danh sách cần chú ý (`NEEDS_ATTENTION`) sẽ tự động chặn mọi hoạt động tự động hóa tiếp theo.

Tài liệu tham khảo: [Quy trình phê duyệt và tiếp tục của Agent 1](../../docs/agents/agent_1_orchestrator.md).
