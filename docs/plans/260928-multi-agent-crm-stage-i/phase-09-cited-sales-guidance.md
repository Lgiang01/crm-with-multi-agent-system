# Phase 09 — Chỉ Dẫn Bán Hàng Có Trích Dẫn (Cited Sales Guidance)

**Kết quả (Outcome):** Agent 2 và Agent 4 tạo ra các chỉ dẫn sản phẩm/chính sách và bản nháp bán hàng chỉ đọc, có đầy đủ nguồn gốc trích dẫn, phiên bản tài liệu và yếu tố cấu thành (citation/revision/factor provenance).

- **Điều kiện tiên quyết (Prerequisite):** Hoàn thành Phase 06–07.
- **Ranh giới (Boundary):** Sidecar bán hàng tuyệt đối không nhìn thấy Lead/Deal ngoài thẩm quyền, không tự ý ghi đè giai đoạn (stage), giá trị (amount), xác suất (probability) hoặc bước tiếp theo (`next_step`). Câu trả lời tri thức nếu thiếu bằng chứng bắt buộc phải trả về `NO_RELEVANT_KNOWLEDGE` hoặc kích hoạt bàn giao nhân sự (handoff).
- **Nội dung công việc (Work):** Tiếp nhận DTO bằng chứng từ Agent 2; hiển thị các trích dẫn an toàn, phiên bản chỉ mục/nguồn tài liệu, dấu thời gian đặc trưng, mức độ tin cậy/trạng thái chưa rõ, tỷ trọng đóng góp của từng yếu tố và lưu ý bắt buộc con người xem xét lại.
- **Chốt kiểm soát (Gate):** Vượt qua các bài kiểm thử: tính hợp lệ và độ mới của quyền truy cập trích dẫn, xử lý khi thiếu bằng chứng, tính đầy đủ của nguồn gốc dữ liệu, xử lý lỗ hổng dữ liệu/cấm ngụy tạo độ tin cậy ảo, khử thông tin PII và kiểm thử hồi quy chế độ chỉ đọc.
- **Cơ chế khôi phục (Rollback):** Vô hiệu hóa phiên bản phát hành chỉ dẫn bán hàng; lưu giữ nhật ký kiểm toán lượt đọc, tuyệt đối không tạo biến động dữ liệu CRM.

Tài liệu tham khảo: [Agent 4 Trí tuệ Bán hàng](../../agents/agent_4_sales_intelligence.md).
