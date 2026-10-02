# ADR-001: PostgreSQL Migration Strategy & Pipeline Design

## Status
- **Trạng thái:** Đã triển khai (Implemented - Phase 1)

## Context
Hệ thống CRM hiện tại lưu trữ trên SQLite, tuy nhiên để mở rộng cho AI Agent (Phase 2,3), hệ thống bắt buộc phải chuyển sang PostgreSQL 17 để tận dụng pgvector và khả năng xử lý concurrency.
Vấn đề lớn nhất khi chuyển đổi là **Downtime**. Các phương pháp truyền thống như `dumpdata`/`loaddata` (dùng JSON) rất chậm, làm tăng downtime lên tới nhiều giờ cho database GB+.

## Decision
1. **Sử dụng Data Pipeline trực tiếp (Psycopg3/sqlite3)** thay vì `dumpdata`/`loaddata`:
   - Mở connection SQLite và PostgreSQL đồng thời qua script `migrate_to_postgres.py`.
   - Sử dụng `FETCHMANY(1000)` để batching dữ liệu, insert thẳng vào Postgres.
2. **Chiến lược "Fail-Closed"**:
   - Ứng dụng sẽ raise `ImproperlyConfigured` thay vì fallback âm thầm về SQLite nếu thiếu biến môi trường cấu hình PostgreSQL.
3. **Cơ chế Writer Fence**:
   - Trong quá trình migrate, bật cờ `MIGRATION_FENCE_ENABLED=True`. Mọi tác vụ ghi (POST/PUT/DELETE) tại 8 writers chính sẽ bị giam lại và ghi log vào `ingress_spool` thay vì báo lỗi 500 cho user. Sau khi migrate xong, hệ thống chạy `replay_ingress_spool.py` để khôi phục.

## Consequences & Technical Insights (Context7 Backed)
- **Tối ưu Psycopg3**: Mặc dù Django 6.0 hỗ trợ connection pooling qua `OPTIONS: {"pool": True}`, nhưng theo tài liệu chính thức, tính năng này bắt buộc yêu cầu cài đặt package `psycopg-pool` hoặc `psycopg[pool]`. Hiện tại `requirements.txt` mới chỉ cài `psycopg[binary]==3.2.5`, nên pooling chưa được kích hoạt. Data pipeline đang dùng connection đơn luồng.
- **Tối ưu khóa ngoại**: Script sử dụng `SET session_replication_role = 'replica';` trước khi chèn dữ liệu để bypass foreign key checks tạm thời, giúp tăng tốc (Postgres documentation chứng nhận thao tác này an toàn trong transaction DDL/migration một lần).
- **Đồng bộ Sequences**: Data pipeline kết thúc bằng hàm `SELECT setval(..., coalesce(max(id), 1), coalesce(max(id), 0) > 0)`. Cách tính toán cờ `is_called` (tham số thứ 3) đảm bảo sequence tiếp theo sẽ chuẩn xác bằng `max + 1` (nếu table có dữ liệu) hoặc = `1` (nếu table rỗng).
- **SQLite WAL**: Kịch bản migration chuẩn hóa bắt buộc phải chạy `PRAGMA wal_checkpoint(TRUNCATE);` để xả toàn bộ Write-Ahead Log vào file DB chính của SQLite trước khi đọc, ngăn chặn tình trạng thất thoát dữ liệu vừa được chèn xong.

## Risks & Mitigations
- **Lock Contention**: Cấu hình PostgreSQL hiện chưa có connection pool thực thụ. **Mitigation:** Cần cài thêm `psycopg[pool]` ở bản cập nhật tiếp theo.
- **Lost writes**: User submit data lúc system đang migrate. **Mitigation:** Bật Writer Fence chặn từ vòng ngoài.
