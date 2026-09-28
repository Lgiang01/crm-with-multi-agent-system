# Phase 04 — Hợp đồng Sidecar LangGraph (LangGraph Sidecar Contract)

**Kết quả (Outcome):** Sidecar thực thi graph để đọc và đề xuất (read/proposal), tuyệt đối không kết nối trực tiếp đến CRM DB/ORM/ModelAdmin.

- **Điều kiện tiên quyết (Prerequisite):** Hoàn thành Phase 03.
- **Ranh giới (Boundary):** Django gửi DTO có phiên bản và đã được khử PII với `thread_id = AgentRun UUID`; sidecar chỉ trả về kết quả/đề xuất tuân thủ nghiêm ngặt schema. Định tuyến năng lực (capability route) dựa trên danh sách cho phép (allowlist) do Django cung cấp.
- **Nội dung công việc (Work):** Xác thực dịch vụ có gắn đối tượng sử dụng (audience-bound), có thời hạn và chống tấn công phát lại (replay-resistant); bộ điều hợp nhà cung cấp LLM; từ chối các trường lạ trong DTO; kho lưu trữ checkpoint riêng biệt với quyền hạn tối thiểu; chính sách lưu trữ dữ liệu (retention); danh sách cho phép luồng mạng ra của nhà cung cấp; phân loại sự cố (crash classification).
- **Cấu trúc đồ thị (Graph):** Đồ thị `StateGraph` phẳng: route → knowledge/operations/sales → submit proposal → wait human → render. Tuyệt đối không dùng node supervisor, swarm hay node tự thực thi công cụ.
- **Chốt kiểm soát (Gate):** Vượt qua các bài kiểm thử: thu hồi chứng thực, chặn luồng ra ngoài không hợp lệ, khử thông tin PII, từ chối schema cũ, xác nhận không có kết nối CRM DB, phục hồi sau sự cố; hàm `interrupt()` chỉ được gọi sau khi Django đã lưu trữ đề xuất hành động bền vững.
- **Cơ chế khôi phục (Rollback):** Vô hiệu hóa phiên bản phát hành/đường dẫn client; checkpoint không thể tự ý phát lại các thao tác thay đổi dữ liệu (mutation).

Tài liệu tham khảo: [Hướng dẫn thực thi LangGraph](../../langgraph_sidecar_execution.md).
