# CHIẾN LƯỢC, RUNBOOK & ĐẶC TẢ DI CHUYỂN POSTGRESQL ZERO-DOWNTIME

> Hợp nhất quyết định kiến trúc ADR-001, Runbook vận hành cutover 6 bước và đặc tả hàng rào ghi Writer Fence.

## 📑 Mục Lục Tài Liệu Hợp Nhất (Consolidated Table of Contents)

- [docs/migration/ADR-001-PostgreSQL-Migration-Strategy.md](#source-docs-migration-ADR-001-PostgreSQL-Migration-Strategy-md)
- [docs/migration/Phase1-Runbook.md](#source-docs-migration-Phase1-Runbook-md)
- [docs/migration/Writer-Registry-Spec.md](#source-docs-migration-Writer-Registry-Spec-md)

---

<a id="source-docs-migration-ADR-001-PostgreSQL-Migration-Strategy-md"></a>

## 📄 Phần Tài Liệu: `docs/migration/ADR-001-PostgreSQL-Migration-Strategy.md`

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



---

<a id="source-docs-migration-Phase1-Runbook-md"></a>

## 📄 Phần Tài Liệu: `docs/migration/Phase1-Runbook.md`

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



---

<a id="source-docs-migration-Writer-Registry-Spec-md"></a>

## 📄 Phần Tài Liệu: `docs/migration/Writer-Registry-Spec.md`

# Đặc tả Writer Registry & Migration Fence

## Tổng quan
Để đạt được Zero-Downtime Migration (hoặc Graceful Degradation) mà không làm người dùng gặp lỗi 500 khi DB đang bảo trì, hệ thống thiết lập một cơ chế gọi là "Writer Fence". Khi biến môi trường `MIGRATION_FENCE_ENABLED=True`, toàn bộ các luồng ghi (Writers) tự động đóng băng và chuyển sang chế độ Spooling (ghi nháp ra đĩa).

## Nguyên lý Spooling
Thay vì cho API ném ra lỗi Database Connection, hàm `common.utils.fence.audit_fence_rejection()` sẽ được kích hoạt:
- Log text được lưu vào: `media/migration_evidence/fence_ingress.log`
- Data JSON của request (bao gồm context user, path, payload) được lưu vào: `media/ingress_spool/{uuid}.json`

## Danh sách 8 Cổng Fence Chính (Đã được Audit)
Quá trình Audit mã nguồn ghi nhận các vị trí sau đã gắn cờ chặn `if getattr(settings, 'MIGRATION_FENCE_ENABLED', False):`:

1. **`crm/apps.py` (Signals)**: Chặn các receiver tự động update thông tin (như cập nhật trạng thái Deal).
2. **`massmail/apps.py` (Signals)**: Chặn hàng đợi gửi email.
3. **`analytics/apps.py` (Signals)**: Chặn ghi log hành vi hệ thống nội bộ.
4. **`common/apps.py` (Signals)**: Chặn ghi log chung.
5. **`common/utils/usermiddleware.py`**: Interceptor cấp cao (Middleware). Chặn triệt để mọi request có phương thức Ghi (POST/PUT/PATCH/DELETE) vào database.
6. **`common/views/select_emails_import.py`**: Chặn luồng import tệp CSV lớn (batch writes).
7. **`crm/views/add_request.py`**: Chặn luồng tạo yêu cầu báo giá mới từ khách hàng ngoài.
8. **`voip/views/voipwebhook.py`**: Chặn webhook tổng đài gọi vào để ghi file/bản ghi âm.

## Onboarding Developer Mới (Guardrails)
**Quy tắc:**
- Không bao giờ viết thẳng vào DB trong quá trình di chuyển (Phase 1) mà không bọc Fence.
- Nếu bạn tạo một Controller/View Ghi mới trong tương lai, luồng đó bắt buộc phải nằm dưới sự giám sát của `UserMiddleware`, hoặc phải tự bọc hàm `is_migration_fence_active()` trước khi gọi `.save()`.



---
