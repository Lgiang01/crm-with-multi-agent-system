# Phase 02 — Tương đương Dịch vụ Nghiệp vụ (Domain Service Parity)

**Kết quả (Outcome):** Các luồng Admin và ngoài Admin dùng chung một tầng thao tác nghiệp vụ (domain operation) đã qua kiểm thử hành vi; chưa kích hoạt công cụ cho agent.

- **Điều kiện tiên quyết (Prerequisite):** Hoàn thành Phase 01 trước mọi thao tác chuyển hướng phụ thuộc vào cơ chế khóa (locking) của PostgreSQL.
- **Ranh giới (Boundary):** Tách bạch các thao tác Request/Deal/Task ra khỏi `ModelAdmin`; tầng service nhận thông tin chủ thể/ngữ cảnh được suy luận từ phía máy chủ (server-derived), tuyệt đối không nhận quyền hạn ngầm định.
- **Nội dung công việc (Work):** Xây dựng ma trận lệnh/hiệu ứng tác động cho `save_model`, `save_related`, ý định từ form/nút bấm, quan hệ M2M/tệp đính kèm, thông báo, liên kết email và luồng dữ liệu ngoài Admin; viết bộ kiểm thử hành vi (characterisation tests) rồi lần lượt chuyển đổi từng lệnh.
- **Chốt kiểm soát (Gate):** Vượt qua kiểm thử hồi quy Admin và ảnh chụp tương đương hành vi (parity snapshot); chuyển đổi trạng thái Deal tuyệt đối không tự suy diễn thanh toán; Task phải duy trì bất biến công việc cha/con (parent/subtask invariant).
- **Cơ chế khôi phục (Rollback):** Chuyển các luồng gọi trở lại Admin cũ nếu phát hiện ma trận bị lệch; đảm bảo service không bị agent gọi trước khi vượt qua gate.

Tài liệu tham khảo: [Ranh giới Agent 3](../../agents/agent_3_operations.md).
