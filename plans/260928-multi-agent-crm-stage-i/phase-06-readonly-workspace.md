# Phase 06 — Không gian làm việc Chỉ đọc cho Nhân viên (Read-Only Staff Workspace)

**Kết quả đầu ra (Outcome):** Nhân viên nội bộ có thể xem kết quả đọc dữ liệu, bản thảo và các đề xuất hành động trên giao diện đánh giá nội bộ; chưa kích hoạt tính năng gửi dữ liệu ra bên ngoài hệ thống (external send).

- **Điều kiện tiên quyết (Prerequisite):** Hoàn thành Phase 03, Phase 04 và Phase 05.
- **Ranh giới kiến trúc (Boundary):** Django kiểm tra lại quyền hạn của tác nhân và phạm vi đối tượng trước khi hiển thị; dữ liệu đầu ra từ sidecar hoàn toàn chỉ dùng để hiển thị cho đến khi được chấp thuận thông qua đường dẫn phê duyệt chính thức.
- **Khối lượng công việc (Work):** Xây dựng giao diện tối giản trên Django Admin hoặc BFF để theo dõi trạng thái lượt chạy (`run status`), bằng chứng kiểm chứng, trích dẫn tri thức, phiên bản phát hành, phán quyết chính sách và nhật ký kiểm toán cuối cùng; thực hiện đánh giá chạy bóng (shadow evaluation) dựa trên các bộ dữ liệu mẫu (fixtures) đã được phê duyệt; chỉ ghi nhận các trường hợp chuyển tiếp cho con người xử lý (human handoff).
- **Cổng nghiệm thu (Gate):** Vượt qua các bài kiểm thử giao diện về ACL và khử dữ liệu cá nhân (PII redaction); thao tác từ chối đảm bảo không ghi DB; khi chuyển giao cho con người thì phải khóa chức năng tự động xuất kết quả; hoàn tất xác minh trên trình duyệt và kiểm thử việc tắt tính năng chạy bóng thành công.
- **Cơ chế Rollback (Rollback):** Vô hiệu hóa giao diện hiển thị hoặc tính năng phát hành mà không làm ảnh hưởng hay phải khôi phục dữ liệu nghiệp vụ CRM.

Tài liệu tham khảo: [Tính bất biến khi bàn giao của Agent 6](../../docs/agents/agent_6_omnichannel_copilot.md).
