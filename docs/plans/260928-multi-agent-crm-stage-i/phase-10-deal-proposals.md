# Phase 10 — Đề Xuất Cơ Hội Bán Hàng Có Khả Năng Giải Trình (Explainable Deal Proposals)

**Kết quả (Outcome):** Agent 3 và Agent 4 có thể soạn nháp các đề xuất Deal có giới hạn ở các giai đoạn trung gian; thao tác ghi nghiệp vụ vẫn bắt buộc phải thông qua chính sách và phê duyệt từ con người.

- **Điều kiện tiên quyết (Prerequisite):** Hoàn thành Phase 02–05, 08–09.
- **Ranh giới (Boundary):** Dữ liệu Deal/giai đoạn/chủ thể/bằng chứng được tải hoàn toàn từ phía máy chủ. Các thao tác chuyển trạng thái thắng/thua (won/lost), thanh toán, thay đổi số tiền, gửi thông tin ra ngoài, xóa/gộp bản ghi đều bị nghiêm cấm hoặc bắt buộc phải có quy trình phê duyệt riêng biệt nằm ngoài gói bàn giao này.
- **Nội dung công việc (Work):** Xây dựng payload đề xuất xác định (deterministic) kèm nguồn gốc/yếu tố phân tích/phiên bản tài liệu; ánh xạ chính sách; định tuyến phê duyệt tới service Deal đã bóc tách; liên kết mã tương quan giữa sổ cái/outbox và hiển thị kết quả.
- **Chốt kiểm soát (Gate):** Vượt qua các bài kiểm thử: chính sách giai đoạn so với chốt deal, từ chối truy cập chéo phòng ban, phê duyệt trùng lặp, thiếu bằng chứng, trạng thái mơ hồ sau khi ghi, tương đương hành vi Admin và cấm tự suy diễn thanh toán.
- **Cơ chế khôi phục (Rollback):** Vô hiệu hóa phiên bản phát hành/cấu hình; đối soát bất kỳ trường hợp `NEEDS_ATTENTION` nào; tuyệt đối không tự động thử lại các hiệu ứng một cách mù quáng.

Tài liệu tham khảo: [Hợp đồng Deal Agent 3](../../agents/agent_3_operations.md), [Chính sách Agent 4](../../agents/agent_4_sales_intelligence.md).
