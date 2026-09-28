---
phase: 1
title: "Di chuyển sang PostgreSQL và Khôi phục Writer"
status: completed
priority: P1
effort: "3-5d"
dependencies: []
personas: [administrator, operator, sales, chief, task_employee, customer_external]
release_gate: "restore rehearsal + writer fence + PostgreSQL regression + rollback-window sign-off"
---

# Phase 01: Di chuyển sang PostgreSQL và Khôi phục Writer (PostgreSQL Migration and Writer Recovery)

## Tổng quan (Overview)

Chuyển đổi cơ sở dữ liệu CRM từ SQLite hiện tại sang PostgreSQL 16 thông qua quy trình chuyển đổi hệ thống (cutover) có diễn tập và có khả năng đảo ngược (reversible). Chỉ kích hoạt extension `pgvector` sau khi đã chứng minh được tính đúng đắn của dữ liệu quan hệ (relational correctness) và khả năng phục hồi dữ liệu (recovery proof).

## Kết quả đạt được cho người dùng (User Outcome)

Admin / Đội ngũ vận hành (Ops) có thể vận hành hệ thống CRM trên hệ thống đích PostgreSQL có khả năng phục hồi mà không làm mất Requests (Yêu cầu), Deals (Thỏa thuận), Tasks (Công việc), trạng thái thư (mail state), tệp tin, phân quyền, hay các sự kiện ghi (writer events).

---

## Tóm lược Gói thực thi Giai đoạn I (Stage I Execution Packet)
- **Kết quả đầu ra (Outcome):** Cơ sở dữ liệu đích PostgreSQL được diễn tập và kiểm chứng riêng; chưa triển khai môi trường thực thi cho AI agent.
- **Điều kiện tiên quyết (Prerequisite):** Kiểm kê toàn bộ dữ liệu SQLite hiện có, xác định người chịu trách nhiệm phê duyệt cutover/rollback và vị trí lưu trữ bản sao lưu.
- **Ranh giới kiến trúc (Boundary):** Tách biệt rạch ròi các vai trò application/migration/backup; pgvector kích hoạt qua migration chính thức, không chạy DDL ad-hoc trên production.
- **Khối lượng công việc (Work):** Snapshot → Import rehearsal → Kiểm tra tính toàn vẹn dòng/bản ghi/checksum/FK/sequence/phân quyền → Khôi phục cô lập (isolated restore) → Dừng, làm ráo và dựng hàng rào chặn ghi (writer stop/drain/fence/cursor/replay) cho IMAP, massmail, VoIP, Admin và inbound.
- **Cổng nghiệm thu (Gate):** Bộ test tích hợp PostgreSQL pass, restore proof tồn tại, migration pgvector đảo ngược được, bằng chứng ráo luồng ghi (writer-quiescence evidence); các luồng gửi ngoại vi chỉ bật lại sau khi target validation đạt chuẩn và có sign-off rollback-window.
- **Cơ chế Rollback:** Quay lui/khôi phục theo quyết định của decision owner; lưu trữ đầy đủ bằng chứng, tuyệt đối không ghép cutover DB chung với rollout AI.

---

## Yêu cầu cốt lõi & Quy chuẩn Bất biến (Core Invariants & Requirements)

1. **Driver cơ sở dữ liệu & Dependencies:**
   - Sử dụng `psycopg[binary]==3.2.5` (hỗ trợ native trên Django 6.0+).
   - Pin cùng phiên bản `psycopg[binary]==3.2.5` trong cả [requirements.txt](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/requirements.txt) và `install_requires` trong [setup.cfg](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/setup.cfg).
   - **Tuyệt đối không** thêm `psycopg2-binary` hay `pgvector-python` ở giai đoạn này (`pgvector-python` để dành cho Phase 07).

2. **Cấu hình Cơ sở dữ liệu Fail-Closed ([webcrm/settings.py:27-45](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/webcrm/settings.py#L27-L45)):**
   - Chỉ sử dụng SQLite local làm fallback khi **toàn bộ** các biến môi trường PostgreSQL đều vắng mặt VÀ biến `MIGRATION_TARGET != 'postgresql'`.
   - Nếu có **bất kỳ biến nào** trong nhóm `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_HOST`, `POSTGRES_PORT` xuất hiện hoặc `MIGRATION_TARGET=postgresql`, Django bắt buộc phải kiểm tra đủ 100% cấu hình. Nếu thiếu bất kỳ tham số nào, hệ thống phải **dừng khởi động ngay lập tức (fail-closed)** bằng ngoại lệ `ImproperlyConfigured`, không bao giờ được âm thầm fallback về SQLite.

3. **Writer Registry đầy đủ (Bao phủ toàn bộ các luồng ghi):**
   Thay vì giới hạn cứng ở con số 7, hệ thống định nghĩa một danh mục luồng ghi toàn diện (Writer Registry) bắt buộc phải kiểm soát qua `MIGRATION_FENCE_ENABLED`:
   - **W1 (Admin Ingress):** Toàn bộ thao tác POST/Create/Update trên các giao diện Django Admin (`RequestAdmin`, `DealAdmin`, `TaskAdmin`, `MemoAdmin`,...).
   - **W2 (CRM Background Threads - [crm/apps.py:13-36](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/crm/apps.py#L13-L36)):** `CrmImapManager`, `ImportEmails`, `RestoreImapEmails`, `CreateEmailInquiry`.
   - **W3 (Rates Loader Thread - [crm/apps.py:31-36](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/crm/apps.py#L31-L36)):** Luồng cập nhật tỷ giá tự động `RatesLoader`.
   - **W4 (Massmail Sender Daemon - [massmail/apps.py:11-17](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/massmail/apps.py#L11-L17)):** Tiến trình nền gửi thư `SendMassmail`.
   - **W5 (Analytics Snapshot Thread - [analytics/apps.py:13-21](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/analytics/apps.py#L13-L21)):** Luồng chụp ảnh snapshot hàng tháng `MonthlySnapshotSaving`.
   - **W6 (Common Senders - [common/apps.py:13-26](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/common/apps.py#L13-L26)):** Luồng thông báo email `NotifEmailSender` và luồng nhắc việc `RemindersSender` ([common/utils/reminders_sender.py:37-104](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/common/utils/reminders_sender.py#L37-L104) - vừa ghi DB vừa gửi mail).
   - **W7 (UserMiddleware Automatic Triggers - [common/utils/usermiddleware.py:17-28](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/common/utils/usermiddleware.py#L17-L28)):** Các tác vụ chạy ngầm khi user đăng nhập (`iem.import_emails(request.user)` và `profile.save(update_fields=['messages'])`).
   - **W8 (Manual IMAP Actions - [common/views/select_emails_import.py:29-53](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/common/views/select_emails_import.py#L29-L53)):** Các thao tác thủ công delete, spam, seen, import email.
   - **W9 (Public Web Ingress):** Endpoint tạo request công khai `crm.views.add_request.add_request` và biểu mẫu `contact_form`.
   - **W10 (VoIP Ingress - [voip/views/voipwebhook.py:59-79](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/voip/views/voipwebhook.py#L59-L79)):** Webhook Zadarma VoIP (ghi `Deal`, cập nhật `Contact`/`Lead`, chuyển tiếp external).

4. **Giao thức Drain & Bằng chứng Bền vững (Durable Drain Protocol):**
   - Hàng đợi của IMAP/import nằm trong bộ nhớ RAM của tiến trình web cũ ([crm/utils/import_emails.py:52-135](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/crm/utils/import_emails.py#L52-L135), [crm/utils/restore_imap_emails.py:51-152](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/crm/utils/restore_imap_emails.py#L51-L152)), một lệnh `manage.py writer_health` mới độc lập **không thể** đọc trực tiếp RAM process khác.
   - **Giao thức chuẩn xác:**
     1. Chặn toàn bộ ingress từ reverse-proxy / gateway.
     2. Gửi tín hiệu dừng (SIGTERM) tới các worker/web processes; chờ tiến trình thoát và kiểm chứng PID/process tree đã chết hoàn toàn (`kill -0` trả về lỗi process không tồn tại).
     3. Lưu bền vững (persist) cursor/UID và trạng thái in-flight vào file bằng chứng trên đĩa (`media/migration_evidence/durable_cursors.json`).
     4. Chỉ khởi động lại môi trường khi biến môi trường `MIGRATION_FENCE_ENABLED=True` đã được kích hoạt.
     5. Lệnh `writer_health` xác nhận trạng thái ráo hàng đợi (`DRAINED`) bằng cách đọc các **bằng chứng bền vững trên đĩa** (PID check, file cursor), không phụ thuộc vào RAM queue.

5. **Quy chuẩn Snapshot & Manifest Bất biến:**
   - Lệnh `migration_manifest` bắt buộc nhận cờ `--source-db` SQLite rõ ràng (mặc định `crm_db`), mở kết nối `sqlite3` trực tiếp tới file nguồn (không thông qua Django default connection vì default có thể trỏ tới PostgreSQL).
   - Thực thi `PRAGMA wal_checkpoint(TRUNCATE);` và kiểm tra giá trị trả về xác nhận `busy == 0` (không còn lock, checkpoint hoàn tất, file WAL rỗng/xóa).
   - Tạo bản sao lưu SQLite bất biến `crm_db.snapshot.<timestamp>` (sử dụng SQLite Backup API hoặc copy nguyên vẹn sau checkpoint).
   - Tính mã băm SHA-256 trên chính tệp sao lưu bất biến `crm_db.snapshot.<timestamp>` (không băm WAL đã rỗng).
   - Quét cây thư mục `media/`, tính SHA-256 từng file cục bộ.
   - Xuất file `migration_manifest.json` chứa: SQLite snapshot SHA-256, cây SHA-256 của `media/`, thống kê `row_counts`, `max(id)` của từng bảng, trạng thái cursor/hàng đợi, **định danh người vận hành (operator identity) và mốc thời gian UTC (timestamp UTC)**. Không gọi là "ký số" vì chưa có hạ tầng khóa mật mã (KMS).

6. **Chiến lược Di chuyển Dữ liệu Duy nhất (Canonical Data Pipeline):**
   - Loại bỏ hoàn toàn phương án `dumpdata`/`loaddata` thông thường để tránh va chạm khóa chính/ràng buộc với các bản ghi được tự động sinh bởi `post_migrate` signal (`django_content_type`, `auth_permission`, `auth_group`).
   - Sử dụng một đường ống dữ liệu (Data Pipeline) chuẩn xác:
     1. Chạy `python manage.py migrate` trên PostgreSQL 16 sạch để tạo cấu trúc schema hoàn chỉnh.
     2. Dọn sạch các bản ghi auto-seeded: `TRUNCATE auth_permission, django_content_type, auth_group CASCADE;`.
     3. Mở kết nối psycopg tới PostgreSQL và thiết lập: `SET session_replication_role = 'replica';` (vô hiệu hóa tạm thời foreign key checks và triggers để import an toàn theo lô).
     4. Đọc tuần tự từng bảng từ SQLite snapshot và ghi trực tiếp sang PostgreSQL, giữ nguyên vẹn 100% Primary Keys, Foreign Keys, quan hệ Many-to-Many và Generic Relations.
     5. Khôi phục trạng thái ràng buộc: `SET session_replication_role = 'origin';`.

7. **Thực thi và Kiểm định Sequence (Execute & Assert Sequences):**
   - Lệnh `python manage.py sqlsequencereset` của Django chỉ in câu lệnh SQL ra stdout, không tự thực thi.
   - Command runner của hệ thống phải bắt output SQL từ lệnh này, trực tiếp thực thi nó trên kết nối PostgreSQL đích.
   - Ngay sau khi thực thi, bắt buộc chạy câu lệnh kiểm tra (assertion) trên tất cả các bảng có sequence:
     $$\text{assert } \text{nextval}(sequence) > \max(id)$$
     để đảm bảo không bao giờ xảy ra lỗi trùng lặp khóa chính khi mở lại luồng ghi.

8. **Chính sách HTTP 503 & Ingress Spool Ngoài DB:**
   - Khi rào chắn `MIGRATION_FENCE_ENABLED` hoạt động, phản hồi HTTP 503 **tuyệt đối không được ghi log vào cơ sở dữ liệu CRM**. Toàn bộ log kiểm toán phải ghi vào file log chuyên biệt trên đĩa (`fence_ingress.log`) hoặc access log của reverse-proxy.
   - **Chính sách Ingress:**
     - Web công khai (`contact_form`, `add_request`): Trả về HTTP 503 Service Unavailable kèm header `Retry-After: 300`.
     - Webhook Zadarma VoIP: Nhà cung cấp VoIP bên ngoài có thể không có cơ chế retry tin cậy khi nhận HTTP 503. Do đó, webhook view khi bị fence sẽ lưu nguyên vẹn payload vào hàng đợi bền vững trên ổ đĩa (`media/ingress_spool/voip_<timestamp>_<uuid>.json`) rồi mới phản hồi HTTP 200/503. Toàn bộ các file spool này sẽ được phát lại (controlled replay) sau khi cutover hoàn tất, đảm bảo cam kết zero lost events.

9. **Hạ tầng Diễn tập Docker Pinned:**
   - Docker image: `pgvector/pgvector:0.8.6-pg16-bookworm` (không dùng floating tag).
   - Bind cổng cục bộ: `127.0.0.1:5432:5432`.
   - Named volume: `crm_pg16_rehearsal_data`.
   - Healthcheck: `pg_isready -U postgres -d crm_db`.
   - Ghi nhận image digest cụ thể vào evidence report sau khi pull.

10. **Trình tự Kích hoạt Extension pgvector:**
    - Không chạy `CREATE EXTENSION IF NOT EXISTS vector;` và không cài thư viện vector client trước khi toàn bộ quá trình phục hồi dữ liệu quan hệ, sequence assertion và regression test suite pass 100%.

11. **Bộ 6 Management Commands Chuẩn:**
    - `check_migration_fence`: Thăm dò cờ môi trường và trạng thái chặn của toàn bộ Writer Registry.
    - `migration_manifest`: Nhận `--source-db`, thực hiện checkpoint WAL `busy=0`, tạo SQLite snapshot bất biến, quét cây `media/`, băm SHA-256 và xuất manifest kèm operator identity + UTC timestamp.
    - `writer_health`: Kiểm tra bằng chứng bền vững trên đĩa (PID, file cursor, queue depth = 0), xác nhận trạng thái `FENCED`/`DRAINED`.
    - `cutover_validate`: Đối chiếu chi tiết schema, số dòng từng bảng, sequence nextval > max(id) và FK integrity giữa SQLite snapshot và PostgreSQL target.
    - `restore_validate`: Xác minh khả năng phục hồi của bản sao lưu trong môi trường cô lập.
    - `cutback_decide`: Nhận tham số `--decision=PROCEED` hoặc `--decision=ABORT`, ghi log quyết định/bằng chứng quay lui. **Tuyệt đối không tự ý can thiệp hạ tầng mạng hay định tuyến traffic.**

---

## Kịch bản vận hành rào chắn ghi (Writer Fence Runbook)

```text
stop ingress (reverse proxy chặn lưu lượng vào)
  → graceful shutdown (dừng các tiến trình worker/web, kiểm chứng PID đã thoát)
  → persist state (ghi nhận cursor/UID và in-flight state vào durable storage)
  → fence on (bật MIGRATION_FENCE_ENABLED=True trên môi trường)
  → checkpoint & snapshot (PRAGMA wal_checkpoint(TRUNCATE) busy=0, tạo snapshot bất biến crm_db + băm cây media/ SHA-256)
  → export/import sang PostgreSQL 16 (chạy migrate -> truncate auto-seeded -> copy rows qua replica role)
  → sequence reset & assert (chạy SQL từ sqlsequencereset và assert nextval > max(id))
  → validate target (cutover_validate kiểm tra toàn vẹn FK, row counts, checksums)
  → rollback decision window (cutback_decide ghi nhận quyết định của rollback owner)
  → kích hoạt pgvector extension (CREATE EXTENSION vector)
  → controlled replay (phát lại các event từ spool/cursor bền vững)
  → resume ingress (mở lại lưu lượng mạng)
```

---

## Chi tiết gói thực thi (Detailed Execution Steps)

### Bước 0: Cập nhật Driver Dependency & Cấu hình Database Fail-Closed
1. Thêm `psycopg[binary]==3.2.5` vào [requirements.txt](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/requirements.txt) và [setup.cfg](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/setup.cfg). Không thêm `psycopg2-binary` hay `pgvector-python`.
2. Sửa [webcrm/settings.py](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/webcrm/settings.py): Hiện thực cơ chế cấu hình database fail-closed. Kiểm tra biến môi trường; nếu có cờ `MIGRATION_TARGET=postgresql` hoặc bất kỳ biến nào trong nhóm `POSTGRES_*` mà thiếu cấu hình cần thiết thì dừng ngay lập tức. Chỉ dùng SQLite khi toàn bộ vắng mặt.

### Bước 1: Khai báo Hạ tầng Diễn tập Docker Pinned
- Tạo file `docker-compose.rehearsal.yml` với image `pgvector/pgvector:0.8.6-pg16-bookworm`, bind `127.0.0.1:5432`, named volume `crm_pg16_rehearsal_data`, healthcheck `pg_isready`.
- Ghi nhận image digest cục bộ vào báo cáo diễn tập.

### Bước 2: Thiết kế & Cài đặt Toàn bộ Writer Registry Fence
1. Tạo module dùng chung `common/utils/fence.py` quản lý trạng thái rào chắn và đường dẫn ghi log kiểm toán ngoài database (`fence_ingress.log`).
2. Chèn guard kiểm tra `MIGRATION_FENCE_ENABLED` ở ngay đầu phương thức `ready()` của các app:
   - [crm/apps.py:13](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/crm/apps.py#L13) (IMAP manager, import, restore, rates loader)
   - [massmail/apps.py:11](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/massmail/apps.py#L11) (massmail sender)
   - [analytics/apps.py:13](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/analytics/apps.py#L13) (monthly snapshot saving)
   - [common/apps.py:13](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/common/apps.py#L13) (notification email sender, reminders sender)
3. Chèn guard vào [common/utils/usermiddleware.py:17](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/common/utils/usermiddleware.py#L17) chặn gọi `import_emails` và `profile.save`.
4. Chèn guard vào view [common/views/select_emails_import.py:29](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/common/views/select_emails_import.py#L29) chặn toàn bộ thao tác manual IMAP (delete/spam/seen/import).
5. Chèn guard vào view công khai [crm/views/add_request.py](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/crm/views/add_request.py) và `contact_form` trả về HTTP 503 kèm `Retry-After: 300` và ghi log ra file ngoài DB.
6. Chèn guard vào webhook [voip/views/voipwebhook.py:59](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/voip/views/voipwebhook.py#L59) ghi nhận payload vào file durable spool `media/ingress_spool/voip_*.json` trước khi phản hồi, chặn ghi DB và chặn forward ra ngoài.
7. Chèn middleware / ModelAdmin guard chặn các request POST trên Admin khi fence active.

### Bước 3: Hiện thực Bộ 6 Management Commands Chuẩn
Đặt tại thư mục `common/management/commands/`:
1. `check_migration_fence`: Quét kiểm tra trạng thái của toàn bộ các chốt thuộc Writer Registry.
2. `migration_manifest`: Nhận `--source-db`, thực hiện `PRAGMA wal_checkpoint(TRUNCATE)` trả `busy=0`, tạo snapshot SQLite bất biến, băm SHA-256 tệp snapshot, quét băm cây `media/`, trích xuất `count(*)` và `max(id)` của từng bảng, xuất manifest kèm thông tin operator identity và timestamp UTC.
3. `writer_health`: Kiểm tra các file bằng chứng bền vững trên đĩa (PID process đã tắt, file checkpoint cursor), xác nhận trạng thái `FENCED`/`DRAINED`.
4. `cutover_validate`: Đối chiếu chi tiết SQLite snapshot và PostgreSQL target; kiểm tra FK integrity và assert sequence next values.
5. `restore_validate`: Thử nghiệm phục hồi backup vào database độc lập.
6. `cutback_decide`: Ghi nhận quyết định quay lui hoặc tiếp tục ra file bằng chứng bàn giao cho operator.

### Bước 4: Xây dựng Đường ống Di chuyển Dữ liệu (Data Pipeline Runner)
- Hiện thực script/command data pipe:
  - Kết nối trực tiếp SQLite snapshot và PostgreSQL đích.
  - Chạy `migrate` trên PostgreSQL.
  - Truncate các bảng auto-seeded (`auth_permission`, `django_content_type`, `auth_group`).
  - Thiết lập `session_replication_role = 'replica'`.
  - Đọc và copy từng bảng dữ liệu.
  - Khôi phục `session_replication_role = 'origin'`.
  - Thực thi SQL sinh ra từ `sqlsequencereset`.
  - Chạy vòng lặp assert: kiểm tra `nextval` của từng sequence phải lớn hơn `MAX(id)` của bảng tương ứng.

### Bước 5: Diễn tập Chuyển đổi Toàn diện (Rehearsal Execution)
1. Kích hoạt quy trình: Chặn ingress → Shutdown web/worker process có kiểm chứng PID → Persist cursor state → Bật `MIGRATION_FENCE_ENABLED=True`.
2. Kiểm tra `writer_health` xác nhận ráo hàng đợi bền vững.
3. Chạy `migration_manifest` tạo snapshot SQLite bất biến và lưu manifest hash.
4. Chạy Data Pipeline nạp dữ liệu sang PostgreSQL 16 container.
5. Thực thi và assert sequence reset.
6. Chạy `cutover_validate` đối chiếu 100% dữ liệu.
7. Chạy toàn bộ regression test suite của CRM trên PostgreSQL 16.
8. Kích hoạt `CREATE EXTENSION IF NOT EXISTS vector;` trên PostgreSQL 16 sau khi test pass.
9. Diễn tập phát lại (controlled replay) các payload từ hàng đợi spool `media/ingress_spool/`.
10. Chạy `cutback_decide` tạo bằng chứng nghiệm thu hoàn tất diễn tập.
