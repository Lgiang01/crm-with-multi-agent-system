# Phase 10 — Đề xuất Thỏa thuận có Giải trình (Explainable Deal Proposals)

**Kết quả đầu ra (Outcome):** Agent 3 và Agent 4 có thể lập bản thảo đề xuất Deal trong phạm vi các giai đoạn trung gian không kết thúc; mọi thao tác ghi dữ liệu vào CRM vẫn bắt buộc phải thông qua đánh giá chính sách và phê duyệt của con người.

- **Điều kiện tiên quyết (Prerequisite):** Hoàn thành Phase 02, Phase 03, Phase 04, Phase 05, Phase 08 và Phase 09.
- **Ranh giới kiến trúc (Boundary):** Dữ liệu Deal, giai đoạn, tác nhân và bằng chứng nạp vào đều được suy ra trực tiếp từ máy chủ. Các thao tác đánh dấu Deal thành công/thất bại (won/lost), ghi nhận thanh toán, chỉnh sửa số tiền lớn, gửi thư ra bên ngoài, xóa hoặc hợp nhất dữ liệu tuyệt đối bị cấm hoặc chỉ được thực hiện ngoài gói công việc này với sự phê duyệt riêng.
- **Khối lượng công việc (Work):** Tạo payload đề xuất có tính xác định (deterministic) kèm mã nguồn, yếu tố căn cứ và phiên bản sửa đổi; ánh xạ chính sách thẩm định; định tuyến phê duyệt tới service của Deal đã bóc tách từ Phase 02; liên kết mã tương quan sổ cái/hộp thư gửi ra và hiển thị kết quả cho người dùng.
- **Cổng nghiệm thu (Gate):** Vượt qua các bài kiểm thử: chính sách chuyển giai đoạn so với đóng Deal, ngăn chặn hành động xuyên phòng ban, xử lý trùng lặp yêu cầu phê duyệt, phát hiện thiếu bằng chứng, xử lý tính không rõ ràng sau ghi, đảm bảo tính tương đương với Django Admin và tuyệt đối không tự ý suy diễn việc đã thanh toán.
- **Cơ chế Rollback (Rollback):** Vô hiệu hóa phiên bản phát hành hoặc cấu hình; đối soát bất kỳ trạng thái nào rơi vào `NEEDS_ATTENTION`; tuyệt đối không thử lại các tác động nghiệp vụ một cách mù quáng.

Tài liệu tham khảo: [Hợp đồng Deal của Agent 3](../../docs/agents/agent_3_operations.md), [Chính sách Agent 4](../../docs/agents/agent_4_sales_intelligence.md).
