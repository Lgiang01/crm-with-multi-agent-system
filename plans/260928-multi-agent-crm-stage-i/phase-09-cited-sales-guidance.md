# Phase 09 — Hướng dẫn Bán hàng có Trích dẫn (Cited Sales Guidance)

**Kết quả đầu ra (Outcome):** Agent 2 (Knowledge) và Agent 4 (Sales Intelligence) phối hợp tạo hướng dẫn chính sách / sản phẩm và bản thảo bán hàng chỉ đọc, có nguồn gốc trích dẫn, mã sửa đổi và bằng chứng rõ ràng (provenance).

- **Điều kiện tiên quyết (Prerequisite):** Hoàn thành Phase 06 và Phase 07.
- **Ranh giới kiến trúc (Boundary):** Sidecar của Sales tuyệt đối không bao giờ được nhìn thấy Lead hoặc Deal ngoài phạm vi phân quyền, và không được tự ý ghi giai đoạn (stage), số tiền (amount), xác suất (probability) hay bước tiếp theo (`next_step`). Khi câu trả lời tri thức thiếu bằng chứng bảo chứng, hệ thống bắt buộc phải trả về `NO_RELEVANT_KNOWLEDGE` hoặc yêu cầu chuyển tiếp chuyên viên (human handoff).
- **Khối lượng công việc (Work):** Xử lý DTO bằng chứng từ Agent 2; hiển thị các trích dẫn an toàn, mã sửa đổi chỉ mục/nguồn, dấu thời gian đặc trưng, trạng thái độ tin cậy/chưa xác định, tỷ trọng đóng góp của các yếu tố (factor contribution) và thông báo yêu cầu con người kiểm tra.
- **Cổng nghiệm thu (Gate):** Vượt qua toàn bộ kiểm thử: kiểm tra quyền truy cập và tính cập nhật của trích dẫn, xử lý đúng khi thiếu bằng chứng, tính đầy đủ của nguồn gốc dữ liệu, không bịa đặt độ tin cậy khi có khoảng trống dữ liệu (data-gap / no fabricated confidence), khử PII và kiểm tra hồi quy chế độ chỉ đọc.
- **Cơ chế Rollback (Rollback):** Vô hiệu hóa tính năng phát hành hướng dẫn bán hàng; bảo lưu nhật ký kiểm toán lượt đọc và tuyệt đối không tạo ra bất kỳ đột biến thay đổi dữ liệu nào trên CRM.

Tài liệu tham khảo: [Đặc tả Trí tuệ Bán hàng Agent 4](../../docs/agents/agent_4_sales_intelligence.md).
