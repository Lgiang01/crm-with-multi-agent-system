# Phase 01 — PostgreSQL 16, pgvector và Phục hồi Writer

**Kết quả đầu ra (Outcome):** Cơ sở dữ liệu đích PostgreSQL được diễn tập và kiểm chứng độc lập; chưa triển khai môi trường thực thi cho AI agent (agent runtime).

- **Điều kiện tiên quyết (Prerequisite):** Kiểm kê toàn bộ dữ liệu SQLite hiện có, xác định người chịu trách nhiệm phê duyệt chuyển đổi/quay lui (cutover/rollback), và vị trí lưu trữ bản sao lưu.
- **Ranh giới kiến trúc (Boundary):** Tách biệt rạch ròi các vai trò: ứng dụng vận hành (application), dịch vụ di chuyển (migration) và quy trình sao lưu (backup); extension `pgvector` phải được kích hoạt thông qua migration chính thức của Django, tuyệt đối không chạy lệnh DDL ad-hoc trực tiếp trên môi trường production.
- **Khối lượng công việc (Work):** Tạo bản chụp snapshot bất biến → Diễn tập import dữ liệu → Kiểm tra tính toàn vẹn số dòng / bản ghi / mã băm checksum nội dung / khóa ngoại (FK) / bộ đếm sequence / phân quyền nhóm → Diễn tập khôi phục trên môi trường cô lập → Diễn tập quy trình dừng, làm ráo, dựng hàng rào chặn ghi (writer stop/drain/fence), lưu vị trí con trỏ (cursor) và phát lại (replay) cho các luồng IMAP, gửi thư hàng loạt (massmail), điện thoại VoIP, Django Admin và các biểu mẫu công khai.
- **Cổng nghiệm thu (Gate):** Vượt qua toàn bộ bộ kiểm thử tích hợp trên PostgreSQL, có bằng chứng khôi phục dữ liệu thành công (restore proof), migration `pgvector` có khả năng đảo ngược (reversible), bằng chứng các luồng ghi đã ngừng hoạt động hoàn toàn (writer-quiescence evidence); các luồng gửi ra bên ngoài chỉ được kích hoạt lại sau khi đã xác thực cơ sở dữ liệu đích và ký biên bản chấp thuận thời gian rollback.
- **Cơ chế Rollback (Rollback):** Quay lui về hệ thống cũ hoặc khôi phục dữ liệu theo quyết định của người phụ trách; lưu trữ đầy đủ bằng chứng đối soát, tuyệt đối không kết hợp việc chuyển đổi DB chung với đợt phát hành AI agent.

Tài liệu tham khảo: [Cổng di chuyển cơ sở dữ liệu chuẩn](../../docs/multi_agent_crm_upgrade_specification.md#7-migration-and-deployment).
