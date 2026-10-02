# Runbook Vận Hành Giai Đoạn 1 (PostgreSQL Migration)

Tài liệu hướng dẫn Operator thực hiện Cutover từ SQLite sang PostgreSQL an toàn bằng bộ công cụ Management Commands.

## Bước 1: Khởi động Rehearsal Environment
- Chạy lệnh: `docker-compose -f docker-compose.rehearsal.yml up -d`
- Kiểm tra container `pgvector/pgvector:0.8.6-pg16-bookworm` đang chạy và sẵn sàng nhận kết nối ở cổng 5432.

## Bước 2: Bật Writer Registry Fence (Khóa Ghi)
- Đặt biến môi trường: `export MIGRATION_FENCE_ENABLED=True`
- Khởi động lại (Restart) tiến trình Gunicorn/Django.
- **Kiểm tra (Verify):** Chạy lệnh `python manage.py check_migration_fence`.
  - Hệ thống sẽ chặn toàn bộ lệnh ghi mới. Các request Ghi sẽ được spool an toàn ra folder `media/ingress_spool/` và log lại tại `media/migration_evidence/fence_ingress.log`.

## Bước 3: Đóng băng SQLite (WAL Checkpoint)
- Chạy lệnh: `python manage.py migration_manifest`
- Hệ thống gọi `PRAGMA wal_checkpoint(TRUNCATE)` để xả toàn bộ dữ liệu tạm trên RAM (WAL) xuống ổ đĩa, đảm bảo ảnh chụp SQLite là mới nhất. Lệnh này cũng trích xuất manifest số lượng dòng (rows) của từng bảng.

## Bước 4: Thực thi Data Pipeline (Core Migration)
- Chạy lệnh: `python manage.py migrate_to_postgres`
- Quá trình này sẽ thực thi ngầm:
  1. `TRUNCATE TABLE ... CASCADE;` toàn bộ bảng trên Postgres (xóa data rác nếu có).
  2. `SET session_replication_role = 'replica';` (Tắt check khóa ngoại để chèn siêu tốc).
  3. Batch insert từng chunk 1000 records.
  4. Sync ID tự tăng (Sequence) bằng lệnh `setval()`.

## Bước 5: Thẩm định toàn vẹn dữ liệu
- Chạy lệnh: `python manage.py cutover_validate`
- Hệ thống so sánh tổng số bản ghi giữa SQLite Manifest và PostgreSQL. Nếu lệch, script sẽ báo lỗi.

## Bước 6: Mở Fence và Replay Dữ liệu
- Đặt biến môi trường: `export MIGRATION_TARGET=postgresql` và `export MIGRATION_FENCE_ENABLED=False`
- Chạy lệnh: `python manage.py replay_ingress_spool`
- Script quét thư mục `media/ingress_spool/`, khôi phục (replay) toàn bộ các Request POST/PUT đã bị kẹt trong thời gian chờ (downtime).
- Cuối cùng, chạy lệnh: `python manage.py writer_health` để xác thực hệ thống PostgreSQL đã sẵn sàng ghi dữ liệu mới bình thường.
