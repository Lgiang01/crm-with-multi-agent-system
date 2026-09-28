# Phase 06 — Không Gian Làm Việc Nhân Sự Chỉ Đọc (Read-Only Staff Workspace)

**Kết quả (Outcome):** Nhân sự nhìn thấy kết quả đọc/bản nháp/đề xuất trong giao diện xem xét nội bộ; tuyệt đối chưa có tính năng gửi ra bên ngoài.

- **Điều kiện tiên quyết (Prerequisite):** Hoàn thành Phase 03–05.
- **Ranh giới (Boundary):** Django kiểm tra lại phạm vi chủ thể/đối tượng; dữ liệu đầu ra của sidecar chỉ hiển thị thuần túy cho đến khi luồng phê duyệt chấp thuận.
- **Nội dung công việc (Work):** Xây dựng giao diện Admin/BFF tối thiểu để hiển thị trạng thái lượt chạy, bằng chứng, trích dẫn, phiên bản phát hành, phán quyết chính sách và nhật ký kiểm toán cuối; đánh giá chạy ngầm (shadow evaluation) dựa trên bộ dữ liệu mẫu (fixtures) đã phê duyệt; chỉ ghi nhận bản ghi bàn giao cho con người (human handoff record).
- **Chốt kiểm soát (Gate):** Vượt qua kiểm thử UI về ACL/khử PII, từ chối đề xuất không ghi dữ liệu, bàn giao nhân sự khóa tự động xuất kết quả, xác thực trình duyệt và kiểm thử tắt chế độ chạy ngầm.
- **Cơ chế khôi phục (Rollback):** Vô hiệu hóa giao diện xem/phiên bản phát hành mà không cần khôi phục dữ liệu nghiệp vụ.

Tài liệu tham khảo: [Bất biến bàn giao Agent 6](../../agents/agent_6_omnichannel_copilot.md).
