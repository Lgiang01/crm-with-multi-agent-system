# Phase 02 — Tính tương đương Dịch vụ Nghiệp vụ (Domain Service Parity)

**Kết quả đầu ra (Outcome):** Giao diện Django Admin và các luồng non-Admin dùng chung một tầng thao tác nghiệp vụ (domain operations) đã được đo kiểm đặc tính hoàn chỉnh; chưa kích hoạt các công cụ cho AI agent.

- **Điều kiện tiên quyết (Prerequisite):** Hoàn thành Phase 01 trước bất kỳ thao tác chuyển đổi nào phụ thuộc vào cơ chế khóa bản ghi (locking) của PostgreSQL.
- **Ranh giới kiến trúc (Boundary):** Bóc tách toàn bộ thao tác nghiệp vụ của Request (Yêu cầu), Deal (Thỏa thuận) và Task (Công việc) ra khỏi các lớp `ModelAdmin`; service nhận danh tính tác nhân (actor) và ngữ cảnh được suy ra từ phía máy chủ (server-derived), tuyệt đối không nhận quyền hạn ngầm định từ client.
- **Khối lượng công việc (Work):** Xây dựng ma trận câu lệnh/tác động (command/effect matrix) chi tiết cho các phương thức `save_model`, `save_related`, các nút bấm/ý định trên biểu mẫu, quan hệ nhiều-nhiều (M2M)/tệp đính kèm, thông báo hệ thống, liên kết email và các cổng nạp dữ liệu non-Admin; viết bộ kiểm thử đo kiểm đặc tính (characterisation tests) rồi chuyển đổi từng câu lệnh một cách tuần tự.
- **Cổng nghiệm thu (Gate):** Vượt qua toàn bộ bộ kiểm thử hồi quy của Django Admin và ảnh chụp đối chiếu tính tương đương (parity snapshot); thao tác chuyển đổi Deal tuyệt đối không tự động suy diễn việc thu tiền; thao tác Task phải bảo toàn nguyên vẹn tính bất biến của quan hệ công việc cha/con (parent/subtask).
- **Cơ chế Rollback (Rollback):** Chuyển các điểm gọi (callers) quay lại các lớp Admin cũ nếu ma trận tác động bị sai lệch; bảo lưu tầng service mới và tuyệt đối không để AI agent gọi tới trước khi vượt qua cổng nghiệm thu.

Tài liệu tham khảo: [Ranh giới kiến trúc Agent 3](../../docs/agents/agent_3_operations.md).
