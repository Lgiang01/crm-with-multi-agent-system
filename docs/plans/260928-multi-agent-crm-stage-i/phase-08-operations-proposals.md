# Phase 08 — Đề Xuất Vận Hành Nghiệp Vụ (Operations Proposals)

**Kết quả (Outcome):** Agent 3 trả về đề xuất khử trùng lặp (dedup) và chuyển đổi (conversion) kèm bằng chứng; tuyệt đối không tự ý thay đổi Request/Contact/Lead/Deal.

- **Điều kiện tiên quyết (Prerequisite):** Hoàn thành Phase 02–05.
- **Ranh giới (Boundary):** Quy tắc so khớp chính xác (exact matching) hiện hữu giữ quyền quyết định cuối cùng; xếp hạng vector chỉ đóng vai trò danh sách ứng viên (candidate list). Kế hoạch truy vấn ngôn ngữ tự nhiên NLQ chỉ là mô tả tổng hợp trong danh sách cho phép (allowlisted aggregate description), tuyệt đối không phải là mã SQL/ORM/Python thực thi trực tiếp.
- **Nội dung công việc (Work):** Xây dựng DTO ngữ cảnh được phân quyền bởi Django; schema đề xuất cho phát hiện trùng lặp/chuyển đổi/giai đoạn trung gian; ánh xạ các công cụ tĩnh tới các service đã bóc tách; tích hợp chính sách/bằng chứng/tính bất biến.
- **Chốt kiểm soát (Gate):** Vượt qua các bài kiểm thử: không tự ý sửa đổi dữ liệu nguồn, từ chối truy cập vượt phạm vi quyền, xử lý tranh chấp chuyển đổi trùng lặp, từ chối hàm tổng hợp không xác định, xác nhận chỉ đề xuất và chờ phê duyệt.
- **Cơ chế khôi phục (Rollback):** Vô hiệu hóa phiên bản phát hành công cụ; lưu giữ nguyên vẹn đề xuất và bằng chứng, không thực hiện các thao tác biến đổi bù trừ tự động.

Tài liệu tham khảo: [Agent 3 Vận hành Nghiệp vụ](../../agents/agent_3_operations.md).
