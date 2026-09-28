# Phase 01 — PostgreSQL 16, pgvector và Phục hồi Dữ liệu

**Kết quả (Outcome):** Mục tiêu PostgreSQL được diễn tập độc lập; chưa triển khai agent runtime.

- **Điều kiện tiên quyết (Prerequisite):** Kiểm kê toàn bộ dữ liệu SQLite, xác định nhân sự chịu trách nhiệm chuyển đổi/khôi phục (cutover/rollback owner), vị trí sao lưu an toàn.
- **Ranh giới (Boundary):** Phân tách độc lập các vai trò ứng dụng/migration/sao lưu; tích hợp pgvector thông qua migration bài bản, tuyệt đối không chạy DDL tùy tiện trên production.
- **Nội dung công việc (Work):** Tạo snapshot → diễn tập nhập dữ liệu (import rehearsal) → kiểm tra đối soát số dòng, checksum, khóa ngoại FK, sequence và quyền hạn → diễn tập khôi phục độc lập → diễn tập dừng ghi, xả hàng đợi, rào chắn dừng ghi (writer stop/drain/fence/cursor/replay) đối với IMAP, massmail, VoIP, Admin và các luồng dữ liệu vào.
- **Chốt kiểm soát (Gate):** Vượt qua toàn bộ bộ kiểm thử tích hợp PostgreSQL, bằng chứng phục hồi dữ liệu hoàn chỉnh, migration pgvector có khả năng đảo ngược (reversible), bằng chứng rào chắn dừng ghi (writer-quiescence); các kênh gửi thư/thông báo ra ngoài chỉ được kích hoạt lại sau khi kiểm chứng đạt chuẩn và có phê duyệt khung thời gian khôi phục.
- **Cơ chế khôi phục (Rollback):** Chuyển hướng/khôi phục lại theo quyết định của người phụ trách; lưu giữ toàn bộ bằng chứng, tuyệt đối không gộp chung đợt chuyển đổi DB với đợt phát hành AI.

Tài liệu tham khảo: [Chốt chặn migration tổng thể](../../multi_agent_crm_upgrade_specification.md#7-chuyển-đổi-cơ-sở-dữ-liệu-và-triển-khai-migration-and-deployment).
