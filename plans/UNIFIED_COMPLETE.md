# GÓI THỰC THI TOÀN DIỆN 15 PHASE (UNIFIED EXECUTION PACKETS)

> Hợp nhất chi tiết 15 gói công việc kỹ thuật từ di chuyển DB đến các phân hệ mở rộng trong tương lai.

## 📑 Mục Lục Tài Liệu Hợp Nhất (Consolidated Table of Contents)

- [plans/260926-multi-agent-crm-unified-execution/phase-01-postgresql-migration-recovery.md](#source-plans-260926-multi-agent-crm-unified-execution-phase-01-postgresql-migration-recovery-md)
- [plans/260926-multi-agent-crm-unified-execution/phase-02-service-extraction-parity.md](#source-plans-260926-multi-agent-crm-unified-execution-phase-02-service-extraction-parity-md)
- [plans/260926-multi-agent-crm-unified-execution/phase-03-django-control-plane.md](#source-plans-260926-multi-agent-crm-unified-execution-phase-03-django-control-plane-md)
- [plans/260926-multi-agent-crm-unified-execution/phase-04-sidecar-gemini-security.md](#source-plans-260926-multi-agent-crm-unified-execution-phase-04-sidecar-gemini-security-md)
- [plans/260926-multi-agent-crm-unified-execution/phase-05-admin-governance-cockpit.md](#source-plans-260926-multi-agent-crm-unified-execution-phase-05-admin-governance-cockpit-md)
- [plans/260926-multi-agent-crm-unified-execution/phase-06-spa-bff-readonly.md](#source-plans-260926-multi-agent-crm-unified-execution-phase-06-spa-bff-readonly-md)
- [plans/260926-multi-agent-crm-unified-execution/phase-07-knowledge-foundation.md](#source-plans-260926-multi-agent-crm-unified-execution-phase-07-knowledge-foundation-md)
- [plans/260926-multi-agent-crm-unified-execution/phase-08-operator-intake-dedup-conversion.md](#source-plans-260926-multi-agent-crm-unified-execution-phase-08-operator-intake-dedup-conversion-md)
- [plans/260926-multi-agent-crm-unified-execution/phase-09-sales-knowledge-guidance.md](#source-plans-260926-multi-agent-crm-unified-execution-phase-09-sales-knowledge-guidance-md)
- [plans/260926-multi-agent-crm-unified-execution/phase-10-sales-deal-guidance.md](#source-plans-260926-multi-agent-crm-unified-execution-phase-10-sales-deal-guidance-md)
- [plans/260926-multi-agent-crm-unified-execution/phase-11-chief-task-memo-workspace.md](#source-plans-260926-multi-agent-crm-unified-execution-phase-11-chief-task-memo-workspace-md)
- [plans/260926-multi-agent-crm-unified-execution/phase-12-scoped-executive-analytics.md](#source-plans-260926-multi-agent-crm-unified-execution-phase-12-scoped-executive-analytics-md)
- [plans/260926-multi-agent-crm-unified-execution/phase-13-human-handoff-staff-copilot.md](#source-plans-260926-multi-agent-crm-unified-execution-phase-13-human-handoff-staff-copilot-md)
- [plans/260926-multi-agent-crm-unified-execution/phase-14-bounded-internal-action.md](#source-plans-260926-multi-agent-crm-unified-execution-phase-14-bounded-internal-action-md)
- [plans/260926-multi-agent-crm-unified-execution/phase-15-deferred-external-tracks.md](#source-plans-260926-multi-agent-crm-unified-execution-phase-15-deferred-external-tracks-md)

---

<a id="source-plans-260926-multi-agent-crm-unified-execution-phase-01-postgresql-migration-recovery-md"></a>

## 📄 Phần Tài Liệu: `plans/260926-multi-agent-crm-unified-execution/phase-01-postgresql-migration-recovery.md`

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



---

<a id="source-plans-260926-multi-agent-crm-unified-execution-phase-02-service-extraction-parity-md"></a>

## 📄 Phần Tài Liệu: `plans/260926-multi-agent-crm-unified-execution/phase-02-service-extraction-parity.md`

---
phase: 2
title: "Trích xuất Service và Đảm bảo Tính tương đương Toàn bộ Câu lệnh (Service Extraction Full Command Parity)"
status: pending
priority: P1
effort: "5-8d"
dependencies: [1]
personas: [administrator, operator, sales, chief, task_employee]
release_gate: "tính tương đương hoàn toàn giữa tác động Admin/non-Admin và kiểm tra hồi quy phân quyền/đồng thời"
---

# Phase 02: Trích xuất Service và Đảm bảo Tính tương đương Toàn bộ Câu lệnh (Service Extraction Full Command Parity)

## Tổng quan (Overview)

Trích xuất các domain command có khả năng tái sử dụng cho Request, Deal và Task từ các luồng Django Admin hiện có đang hoạt động ổn định mà không làm thay đổi hành vi CRM hiển thị cho người dùng. Phase này thiết lập ranh giới thay đổi dữ liệu (mutation boundary) duy nhất được hỗ trợ cho toàn bộ hệ thống trong tương lai.

## Kết quả đạt được cho người dùng (User Outcome)

Người dùng Admin hiện tại tiếp tục duy trì quy trình làm việc giống hệt, trong khi các câu lệnh nghiệp vụ được đóng gói thành các service an toàn, độc lập, có thể kiểm thử và sẵn sàng cho tầng điều khiển quản trị (governance execution) gọi thực thi về sau.

---

## Tóm lược Gói thực thi Giai đoạn I (Stage I Execution Packet)
- **Kết quả đầu ra (Outcome):** Admin và non-Admin dùng chung domain operation đã được đo kiểm đặc tính hoàn chỉnh; chưa kích hoạt công cụ cho agent.
- **Điều kiện tiên quyết (Prerequisite):** Phase 01 hoàn thành trước mọi chuyển đổi phụ thuộc cơ chế khóa (locking) của PostgreSQL.
- **Ranh giới kiến trúc (Boundary):** Bóc tách các thao tác Request/Deal/Task khỏi ModelAdmin; service nhận actor/context được suy ra từ máy chủ (server-derived), không nhận quyền hạn ngầm định.
- **Khối lượng công việc (Work):** Xây dựng ma trận câu lệnh/tác động cho save_model, save_related, form/button intent, M2M/tệp đính kèm, thông báo, email links và non-Admin ingress; viết characterisation tests rồi chuyển đổi từng câu lệnh.
- **Cổng nghiệm thu (Gate):** Admin regression và parity snapshot pass; Deal transition tuyệt đối không tự suy diễn thanh toán; Task bảo toàn tính bất biến parent/subtask.
- **Cơ chế Rollback:** Chuyển caller quay lại Admin cũ nếu ma trận tác động bị lệch; giữ service cô lập, không cho agent gọi trước khi qua gate.

---

## Yêu cầu cốt lõi (Requirements)

- Tuyệt đối không bao giờ để lộ công cụ ORM tổng quát, câu lệnh SQL thô hoặc công cụ gọi trực tiếp `ModelAdmin`.
- Trích xuất toàn bộ câu lệnh hoàn chỉnh, không chỉ cắt rời các đoạn mã `save_model`.
- Việc chuyển đổi các service có cơ chế khóa (locking) bắt buộc phải đợi bằng chứng kiểm thử đồng thời trên PostgreSQL từ Phase 01.

## Ma trận Câu lệnh & Tác động (Command/Effect Matrix)

Trước khi thực hiện thay đổi mã nguồn, bắt buộc công bố một ma trận chi tiết cho từng câu lệnh bao gồm:

| Bề mặt tương tác | Danh mục tác động bắt buộc (Required effect inventory) |
| --- | --- |
| `RequestAdmin` | `save_model`, `save_related`, các nút bấm trên form, các trường owner/deal/contact/lead/company, danh mục sản phẩm, liên kết CrmEmail, thông báo hệ thống |
| `DealAdmin` | Hành vi stage/workflow/closing, các khoản thanh toán (payments), sản phẩm của request, thay đổi người phụ trách (owner), quan hệ M2M/tệp đính kèm, `save_related` |
| Task Admin | Trạng thái công việc cha/con (parent/subtask), người tham gia, tệp đính kèm, liên kết memo, thông báo, tự động đóng (auto-close) |
| Non-Admin ingress | Request tạo từ biểu mẫu web (form), Request tạo từ email, luồng IMAP/import email |

## Backend và Tầng Domain (Backend and Domain)

- Tạo các module: `crm/services/requests.py`, `crm/services/deals.py`, `tasks/services/tasks.py`.
- Đầu vào của service nhận actor/context tường minh và nạp lại bản ghi từ database. Quyền hạn được kiểm tra **theo từng câu lệnh cụ thể**, không dùng một hàm kiểm tra chung chung:

| Nhóm câu lệnh | Quy tắc phân quyền tái sử dụng |
|---|---|
| Request/Deal/Đối tác (Counterparty) | `clarify_permission`: chief/superoperator/superuser; operator cùng phòng ban; owner/co-owner nếu được hỗ trợ |
| Task/Memo | Quy tắc Task hiện hành: chief/task-operator/superuser; owner/co-owner; người tham gia chịu trách nhiệm đơn lẻ nếu Admin hiện tại cho phép |
| Release/Index | Chỉ dành cho superoperator/superuser; chính sách control-plane riêng biệt |

- Các câu lệnh bắt buộc bọc trong `transaction.atomic`; cơ chế khóa bản ghi phải được kiểm nghiệm trên PostgreSQL.
- Thao tác chuyển đổi Request phải kiểm tra: phiên bản sửa đổi (revision) hiện tại, trạng thái chờ (`pending=True`), chưa từng được chuyển đổi trước đó và caller có idempotency/ledger hợp lệ.
- Các câu lệnh của Deal tuyệt đối không bao giờ tự động suy diễn việc đã thu tiền từ đề xuất chuyển giai đoạn (stage) hoặc đóng deal (close).

## Cơ sở dữ liệu (Database)

Chưa tạo các model cho AI agent ở phase này. Chỉ thêm các ràng buộc/migration bổ trợ cho service cần thiết để bảo toàn nguyên vẹn hành vi hiện tại. Tuyệt đối không thêm các trường phòng ban hoặc độ ưu tiên giả định vào Task.

## Sidecar và AI Agent (Sidecar and Agent)

**Không áp dụng (N/A) cho phase này.** Các service phải được trích xuất và đo kiểm đặc tính hoàn chỉnh trước khi bất kỳ LLM hay sidecar nào được phép đề xuất hoặc thực thi hành động CRM. Không kích hoạt route AI, gọi model hay đăng ký công cụ nào.

## Backend API và Phạm vi Agent (Backend API and Agent Scope)

**Public API không áp dụng (N/A):** Phase này không cung cấp public/persona API. Các service là các ranh giới câu lệnh nội bộ (internal command boundaries) ban đầu chỉ được gọi thông qua các adapter Admin hiện hữu.

**AI Agent không áp dụng (N/A):** Không có cấu hình sidecar, model hay đăng ký tool nào được kích hoạt trước khi tính tương đương câu lệnh được nghiệm thu.

## Giao diện & Trải nghiệm người dùng (UI/UX)

Giao diện Django Admin hiện tại vẫn là giao diện chính. Từng câu lệnh trích xuất chỉ được kết nối lại với action/form Admin gốc sau khi toàn bộ bài kiểm tra hành vi trước/sau (before/after) đã vượt qua thành công. Không thêm bất kỳ UI AI mới nào.

## Hợp đồng Sự kiện và Ghi log (Event and Log Contract)

- **Django service command:** Là nguồn duy nhất trong tiến trình phát ra các log có cấu trúc về tính tương đương: `service_command_started`, `service_command_completed`, `service_command_rolled_back`, `service_parity_checked`. Bao gồm thông tin command/phiên bản, tham chiếu actor, tham chiếu bản ghi, correlation ID và mã băm tóm tắt tác động (effect summary hash).
- **Transactional outbox có chủ đích KHÔNG áp dụng cho đến Phase 03.** Phase 02 không phát `OutboxEvent`, không publish event ra message bus hay phụ thuộc vào dispatcher; phase này chỉ chứng minh tính tương đương câu lệnh.
- **Admin UI:** Chỉ ghi nhận dữ liệu đo lường thao tác đọc/xem; tuyệt đối không tạo thêm thẩm quyền ghi log hay service cạnh tranh.
- **BFF/sidecar:** Không áp dụng trong phase này; không thành phần nào được phép can thiệp ghi trạng thái service parity.

## Kế hoạch kiểm thử (Test Plan)

- Unit test: Xác thực dữ liệu đầu vào của câu lệnh, suy luận actor/context, dựng kế hoạch tác động (effect-plan) và từ chối các bước chuyển trạng thái không hợp lệ.
- Characterization tests sử dụng bộ fixtures và request HTTP Admin hiện hành: Gửi GET lấy form → POST ý định → kiểm tra redirect, lỗi form, trạng thái cơ sở dữ liệu, thông báo và các tác dụng phụ phát sinh.
- Integration tests đối chiếu trực tiếp kết quả đầu ra và tác động thực tế giữa câu lệnh Admin cũ và câu lệnh service mới.
- PostgreSQL tests bao phủ cơ chế khóa dòng (row locks), xử lý chuyển đổi đồng thời (concurrent conversion) và tính bất biến khi gửi lặp (idempotency).
- Direct-service deny tests: Kiểm thử từ chối gọi trực tiếp khi giả mạo actor/context, operator khác phòng ban, actor CRM không phải owner/co-owner và người tham gia Task không có thẩm quyền.
- Regression tests: Bao phủ toàn bộ `save_related`, quan hệ M2M/tệp đính kèm, thông báo email/hệ thống, luồng tiếp nhận Request từ email/form, chặn đóng Task khi còn subtask active và tự động đóng Task cha.

## Tiêu chí Release (Release Gate)

Một câu lệnh chỉ được phép chuyển đổi đối tượng gọi (caller) khi toàn bộ ma trận tác động của nó vượt qua các bài kiểm tra tương đương (parity tests) và bộ test hồi quy Admin cũ đạt kết quả xanh (pass 100%). Mọi công cụ AI trong tương lai đều bị chặn nếu câu lệnh chưa đạt chuẩn tương đương.

## Phương án Quay lui (Rollback)

Định tuyến adapter quay trở lại gọi câu lệnh Admin cũ thông qua thiết lập cấu hình. Không tự động hoàn tác bù trừ (compensate) các tác động nghiệp vụ đã hoàn tất thành công.

## Tệp liên quan (Related Files)

- Hiện có: [crm/site/requestadmin.py](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/crm/site/requestadmin.py), [crm/site/dealadmin.py](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/crm/site/dealadmin.py), [tasks/site/taskadmin.py](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/tasks/site/taskadmin.py), [tasks/site/tasksbasemodeladmin.py](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/tasks/site/tasksbasemodeladmin.py).
- Mục tiêu: `crm/services/`, `tasks/services/`, các bộ fixtures và tests cho câu lệnh.

---

## Chi tiết gói thực thi (Detailed Execution Packet)

### Danh mục câu lệnh từ mã nguồn hiện tại (Command inventory)

Trước khi trích xuất service, ghi nhận đầy đủ hành vi chi tiết của [crm/site/requestadmin.py](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/crm/site/requestadmin.py), [crm/site/dealadmin.py](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/crm/site/dealadmin.py), [tasks/site/taskadmin.py](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/tasks/site/taskadmin.py) và [tasks/site/tasksbasemodeladmin.py](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/tasks/site/tasksbasemodeladmin.py): bao gồm phương thức `clean`/xác thực form, `save_model`, `save_related`, inlines, M2M/files, ghi nhận workflow, suy luận owner/co-owner, thông báo, nhắc việc, chuyển hướng trang (redirect) và thông báo lỗi. Bao gồm cả các luồng ghi ngoài Admin trong [crm/views/add_request.py](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/crm/views/add_request.py), biểu mẫu liên hệ công khai, luồng import email/IMAP và các view trợ giúp task.

### Hợp đồng câu lệnh đích (Target command contracts)

Mỗi service cung cấp đầu vào câu lệnh bất biến, chặt chẽ và trả về kết quả chứa `record_id`, `record_revision`, `effect_summary`, tham chiếu thông báo/outbox và correlation ID. Ví dụ:

- `create_request(actor, source, normalized_fields, idempotency_key)`: Tạo mới hoặc trả về Request đã tồn tại; tuyệt đối không chấp nhận owner/phòng ban tùy tiện truyền vào.
- `convert_request(actor, request_id, expected_revision, target_kind, idempotency_key)`: Khóa bản ghi Request, từ chối nếu `pending=False`, đã có Deal liên kết hoặc revision cũ, sau đó áp dụng chính xác các tác động chuyển đổi Lead/Deal như hiện tại.
- `update_deal_stage(actor, deal_id, expected_revision, target_stage_id, reason, evidence_refs, idempotency_key)`: Phân loại giai đoạn Deal ở phía server và tuyệt đối không làm thay đổi Payment.
- `create_task(actor, draft, expected_parent_revision, idempotency_key)`: Tái sử dụng các quy tắc Task/Admin hiện có cho công việc cha/dự án/người phụ trách/co-owner/người tham gia/tệp đính kèm và hành vi gửi thông báo.

Các câu lệnh phải ở dạng thuần khiết (pure) tại tầng xác thực/kế hoạch tác động, sau đó thực thi bên trong một khối `transaction.atomic()`. Chúng nạp lại bản ghi theo khóa chính, chỉ sử dụng `select_for_update()` khi chạy trên môi trường có PostgreSQL và trả về kết quả đã lưu trữ khi có request gửi lặp lại.

### Các bước chuyển đổi adapter (Adapter migration steps)

1. Viết các bài kiểm tra đặc trưng (characterization tests) đối với luồng HTTP của Admin và các luồng tiếp nhận trực tiếp trước tiên.
2. Cài đặt từng câu lệnh ẩn sau một cờ cấu hình tắt mặc định; so sánh ảnh chụp tác động chuẩn hóa (các dòng DB, M2M, file, workflow, thông báo và redirect) giữa luồng cũ và luồng service mới.
3. Thay đổi adapter của Admin để chuyển sang gọi service chỉ sau khi kiểm tra tính tương đương đã pass; duy trì cơ chế một công tắc cấu hình để rollback tức thì về luồng cũ.
4. Bổ sung các bài kiểm tra phân quyền trực tiếp trên service: giả mạo actor, operator khác phòng ban, người dùng không phải owner/co-owner, người tham gia Task không có quyền và kiểm tra bản ghi cũ (stale revision).
5. Công bố ma trận câu lệnh/tác động và đánh dấu từng câu lệnh theo các trạng thái: `characterized`, `parity-passed`, `switched` hoặc `rolled-back`.

### Các tệp và bài kiểm tra cần bổ sung

Tạo các module chuyên biệt trong `crm/services/` và `tasks/services/`, các helper xác thực/ngữ cảnh dùng chung và fixtures kiểm thử; chỉ sửa đổi các adapter Admin và các điểm gọi tiếp nhận đã liệt kê ở trên. Giữ các bài kiểm tra service độc lập với template: assert trạng thái database, quan hệ M2M, liên kết file, text của workflow, các lệnh gọi email/thông báo và kết quả terminal bất biến khi lặp lại. Sử dụng `TransactionTestCase` trên PostgreSQL cho kiểm thử chuyển đổi đồng thời và khóa dòng; các bài test trên SQLite chỉ phục vụ xác thực nhanh chứ không chứng minh được ngữ nghĩa khóa.

### Bằng chứng nghiệm thu (Exit evidence)

Mỗi câu lệnh phải có: fixture kiểm tra đặc tính đã pass, báo cáo so sánh tương đương, bài test từ chối phân quyền trực tiếp, bài test gửi lại (replay test), bài test bật tắt rollback và danh sách tài liệu ghi nhận các đặc thù nghiệp vụ cũ được cố ý giữ lại. Tuyệt đối không đăng ký công cụ AI nào trỏ đến câu lệnh chưa được đánh dấu `parity-passed`.

---

## Gói hoàn chỉnh chức năng (Function Completeness Packet)

### Danh mục chức năng (Function inventory)

| Chức năng | Personas | Kết quả độc lập / Điều kiện Hoàn tất | Bằng chứng tối thiểu |
|---|---|---|---|
| Tạo / chuyển đổi Request | Operator, Sales, Chief | Tái hiện toàn bộ hành vi form/email/Admin bằng một câu lệnh được khóa an toàn | 5 unit, 3 contract, 6 integration, 5 security, 4 recovery cases |
| Cập nhật / đóng Deal | Sales, Chief, Administrator | Tác động giai đoạn/quy trình/đóng Deal/các liên kết khớp với DealAdmin; tách biệt thanh toán | 6 unit, 3 contract, 6 integration, 5 security, 4 recovery cases |
| Câu lệnh Task / Memo | Chief, Task Employee, Administrator | Khớp hoàn toàn các tác dụng phụ của Task/Admin, quy tắc công việc cha, tệp đính kèm và thông báo | 6 unit, 3 contract, 6 integration, 5 security, 4 recovery cases |
| Ingress adapter ngoài Admin | Operator, Khách hàng / Bên ngoài | Dữ liệu đầu vào từ form/email/IMAP đi qua cùng một ranh giới câu lệnh đã xác thực | 5 unit, 3 contract, 5 integration, 5 security, 4 recovery cases |

### Mục tiêu & Kết quả cần đạt

- Kết quả: Từng câu lệnh được liệt kê đều có ma trận tác động và báo cáo tương đương so sánh kết quả giữa Admin, ngoài Admin và service; không caller nào được chuyển đổi trước khi báo cáo được duyệt.
- Tiêu chí nghiệm thu: Tác động trên DB/M2M/files/workflow/thông báo/redirect trùng khớp 100%; từ chối các trường hợp giả mạo actor/phạm vi, phiên bản cũ và câu lệnh trùng lặp, hoặc trả về kết quả đã lưu đối với câu lệnh lặp lại.
- Điều kiện Hoàn tất: Cờ tính năng có thể định tuyến một câu lệnh quay trở lại adapter cũ ngay lập tức mà không cần bù trừ dữ liệu hay làm thay đổi hành vi âm thầm.

### Backend API

- Không giới thiệu public hay persona API; hợp đồng service nội bộ là các DTO câu lệnh bằng Python được gọi bởi Admin hiện tại và các adapter tiếp nhận. Các API trong tương lai chỉ được phép gọi các service này sau khi có chính sách/sổ cái tại Phase 03.
- Mỗi câu lệnh nhận tường minh actor/context đã xác thực, ID mục tiêu, revision mong đợi và idempotency key; tự nạp lại và kiểm tra phân quyền trên đối tượng đích. Mọi tác động nghiệp vụ được bọc trong `transaction.atomic()`; khóa dòng trên PostgreSQL được kiểm thử nghiêm ngặt, hành vi SQLite không được coi là bằng chứng.
- Lỗi được ánh xạ sang bộ mã lỗi dùng chung; caller trực tiếp không được tự cung cấp owner, phòng ban, mức độ rủi ro, thẩm quyền thanh toán hoặc ContentType tùy ý.

### Frontend & UI/UX

- Các biểu mẫu Admin hiện có vẫn là giao diện người dùng duy nhất. Bảo tồn các fieldset của form, thông báo xác thực, redirect, inlines, files, M2M và phản hồi thông báo; không gắn thêm bất kỳ nút bấm AI nào.
- Các trạng thái bắt buộc cho từng adapter/form: `loading` khi bấm submit POST; `empty` khi không có đối tượng liên quan; `unavailable` khi cờ service đang tắt; `forbidden` khi thất bại kiểm tra quyền đối tượng; `stale` khi xung đột phiên bản; `degraded` khi gửi thông báo/outbox thất bại; `success` chỉ sau khi có kết quả câu lệnh; `ambiguous-error` khi phản hồi sau khi ghi không xác định. Trọng tâm bàn phím (focus) tự động quay về khung tóm tắt lỗi và các thông điệp sử dụng thuộc tính `aria-live`.
- Kiểm thử hồi quy responsive và khả năng tiếp cận (a11y) chạy trên các kích thước 375/768/1440 đối với layout Admin không đổi.

### Thiết kế AI Agent

- Vai trò agent: Không có trong phase này. Danh mục công cụ tĩnh bắt buộc phải từ chối các câu lệnh chưa được đánh dấu `parity-passed`; không có tool sidecar nào được đăng ký.
- `[CONFLICT: Tài liệu mô tả các service tool trong tương lai, mã nguồn hiện tại vẫn định tuyến qua Admin]`: Duy trì Admin làm thẩm quyền tối cao cho đến khi gate kiểm tra tương đương được ký duyệt.

### Cơ sở dữ liệu

- Chỉ thêm các ràng buộc/migration hỗ trợ service cần thiết để bảo toàn hành vi hiện tại. Không thêm các trường phòng ban/độ ưu tiên giả mạo cho Task hoặc tạo các bảng CRM trùng lặp.
- Dữ liệu mẫu (Seed fixtures) cho hai phòng ban, Request có/không có Deal, Deal có thanh toán/giai đoạn, Memo/Task cha/con, M2M/tệp đính kèm và kết quả thông báo. Các bản ghi idempotency duy nhất thuộc về sổ cái của Phase 03, không tạo bảng tạm cục bộ không được theo dõi.

### Ghi log & Khả năng quan sát (Observability)

- Giao diện Admin ghi log submit, lỗi xác thực, chuyển hướng và chuyển trạng thái kèm theo tham chiếu bản ghi và correlation ID. Service Backend ghi log bắt đầu/hoàn tất/rollback/mã băm tương đương của câu lệnh, tham chiếu actor, revision mong đợi/thực tế và mã băm tóm tắt tác động; tuyệt đối không ghi dữ liệu text thô của biểu mẫu hay khách hàng. Khẳng định không có log của agent.
- Bao gồm phiên bản release và phiên bản câu lệnh, phiên bản schema, ID sự kiện/trace và phân loại ẩn danh dữ liệu trong từng bản ghi có cấu trúc.

### Kế hoạch kiểm thử (Test Plan)

- Các module kiểm thử độc lập ánh xạ tương ứng 4 chức năng. Unit test mock các thông báo/nhà cung cấp; contract test xác thực DTO câu lệnh từ chối các trường không xác định; integration test so sánh tác động chuẩn hóa giữa Admin và service; security test bao phủ operator chéo phòng ban/người dùng không phải owner/người tham gia task; recovery test bao phủ ngoại lệ trước/sau khi lưu và phát lại bản ghi cũ.
- Số lượng tối thiểu tuân thủ bảng danh mục chức năng; bắt buộc thêm một bài test tái hiện lỗi trước khi khắc phục bất kỳ sự sai lệch tương đương nào. Các ca kiểm thử bảo mật và khôi phục là bắt buộc ngay cả khi adapter không có endpoint API.

### Khôi phục sự cố & Quay lui (Rollback & Recovery)

1. Tắt cờ adapter của service đối với câu lệnh bị ảnh hưởng.
2. Định tuyến Admin/luồng tiếp nhận quay trở lại đường dẫn cũ đã được kiểm chứng.
3. Bảo toàn các tác động đã hoàn thành và bằng chứng tương đương; không tự ý hoàn tác tự động.
4. Cách ly bất kỳ phản hồi nào có trạng thái commit chưa rõ ràng và chỉ tiến hành đối soát thông qua cơ chế quản trị của Phase 03.

### Các câu hỏi mở & Điểm chưa xác định

- `[UNCERTAIN: Chưa lựa chọn framework API công khai chính xác]`: Giữ các DTO Python nội bộ và hoãn việc mở HTTP endpoint cho đến khi hợp đồng control-plane được phê duyệt.
- `[UNCERTAIN: Quyền sở hữu việc gửi thông báo sau khi trích xuất service]`: Đo kiểm đặc tính các lệnh gọi hiện tại trước tiên và bàn giao quyền sở hữu outbox tại Phase 03.

### Ma trận hợp đồng chức năng (Function contract matrix)

| Chức năng | Yêu cầu / Câu lệnh | Phản hồi / Bằng chứng | Ranh giới Giao diện / Agent / Dữ liệu / Thẩm quyền |
|---|---|---|---|
| Tạo / chuyển đổi Request | `create_request(actor, source, normalized_fields, idempotency_key)` / `convert_request(actor, request_id, expected_revision, target_kind, idempotency_key)` | `CommandResult(record_id, revision, effect_summary_hash, notification_refs, replayed)` | Biểu mẫu/email/Admin hiện tại; không có công cụ sidecar cho đến khi đạt tương đương |
| Cập nhật / đóng Deal | `update_deal_stage(actor, deal_id, expected_revision, target_stage_id, reason, evidence_refs, idempotency_key)` | `CommandResult(deal_id, previous/target stage, revision, effect_summary_hash)` | Adapter DealAdmin; Payment tiếp tục được xử lý riêng biệt |
| Task / Memo | `create_task(actor, draft, expected_parent_revision, idempotency_key)` | `CommandResult(task_id, revision, file/m2m/notification refs)` | Adapter Admin của Task/Memo; quyền phân công được suy luận lại |
| Ingress adapters | Các luồng POST/form/email/IMAP hiện tại gọi DTO câu lệnh chuẩn hóa | Kết quả dùng chung hoặc mã lỗi/xác thực ổn định | Không để lộ bề mặt ORM/API tổng quát; caller cũ giữ nguyên hành vi redirect/thông báo lỗi |

`[TARGET]` Các câu lệnh service là hợp đồng Python nội bộ; phương thức và đường dẫn HTTP được hoãn lại cho đến khi quyền sở hữu API tại Phase 03 được thông qua.

### Phạm vi bao phủ tính tương đương của Core CRM ngoài các câu lệnh chính

Ma trận tác động bắt buộc phải bao gồm: luồng chuyển đổi Lead → Company/Contact và cơ chế bảo vệ chống trùng lặp, cơ chế tạo/liên kết ticket cho email, hành vi import/export Excel cho Company/Contact/Lead, các tham chiếu Lô hàng (Shipment), gán nguồn biểu mẫu công khai, các lời nhắc (reminders), liên kết chat nội bộ và tệp tin đính kèm. Mỗi mục phải được đo kiểm đặc tính như một tác dụng phụ hiện có hoặc được ghi chú rõ ràng `[UNCERTAIN: Không tìm thấy hành vi trong mã nguồn]`; tuyệt đối không tự thêm service hay bảng mới chỉ vì tài liệu hướng dẫn người dùng có nhắc đến. Giao diện Admin cũ vẫn là phương án dự phòng khi bất kỳ dòng nào trong ma trận chưa được giải quyết dứt điểm.



---

<a id="source-plans-260926-multi-agent-crm-unified-execution-phase-03-django-control-plane-md"></a>

## 📄 Phần Tài Liệu: `plans/260926-multi-agent-crm-unified-execution/phase-03-django-control-plane.md`

---
phase: 3
title: "Tầng Điều khiển Django và Sổ cái Thực thi (Django Control Plane and Execution Ledger)"
status: pending
priority: P1
effort: "5-7d"
dependencies: [1, 2]
personas: [administrator, chief, operator, sales]
release_gate: "vượt qua kiểm thử máy trạng thái, sổ cái/outbox nguyên tử, chính sách và đối soát dữ liệu"
---

# Phase 03: Tầng Điều khiển Django và Sổ cái Thực thi (Django Control Plane and Execution Ledger)

## Tổng quan (Overview)

Xây dựng các bản ghi vòng đời AI bền vững do máy chủ làm chủ, chính sách xác định (deterministic policy), quy trình phê duyệt đề xuất (proposal approval) và sổ cái thực thi (execution ledger) ngay bên trong Django. Tuyệt đối chưa phát hành tính năng AI công khai hay cơ chế tự động ghi dữ liệu vào CRM trong phase này.

## Kết quả đạt được cho người dùng (User Outcome)

Admin và Đội ngũ vận hành (Ops) có thể theo dõi một chuỗi lượt chạy / đề xuất / kiểm toán (run / proposal / audit chain) hoàn toàn đáng tin cậy. Mọi hành động trong tương lai đều gắn liền với một actor chịu trách nhiệm, phán quyết chính sách rõ ràng và bằng chứng trạng thái cuối cùng.

---

## Tóm lược Gói thực thi Giai đoạn I (Stage I Execution Packet)
- **Kết quả đầu ra (Outcome):** Thiết lập nguồn chân lý nghiệp vụ cho AgentRun, proposal, policy và execution ledger trước khi kết nối sidecar.
- **Điều kiện tiên quyết (Prerequisite):** Phase 01–02 hoàn thành.
- **Ranh giới kiến trúc (Boundary):** Django trực tiếp sở hữu AgentRun, ActionProposal, PolicyDecision, ToolInvocation, AgentRelease, audit/outbox; Agent 0 là mã nguồn Python xác định (deterministic).
- **Khối lượng công việc (Work):** Sổ đăng ký công cụ tĩnh có phiên bản; kiểm tra actor/object/evidence tại máy chủ; đảm bảo tính duy nhất cho inbound/run/proposal/ledger claims; quản lý release snapshot; xây dựng trạng thái vận hành NEEDS_ATTENTION.
- **Cổng nghiệm thu (Gate):** Vượt qua các bài test chống trùng sự kiện, từ chối bản phát hành cũ, chặn hành động xuyên phòng ban, xử lý proposal bị từ chối, giải quyết tranh chấp concurrent claim và phát hiện tính không rõ ràng sau ghi. Tuyệt đối không để lộ generic model/tool endpoint.
- **Cơ chế Rollback:** Vô hiệu hóa ingress/release; bảo lưu nhật ký kiểm toán append-only và đối soát kỹ các tác động chưa giải quyết.

---

## Yêu cầu cốt lõi (Requirements)

- Django là thẩm quyền cao nhất và duy nhất về xác thực phân quyền và thực thi nghiệp vụ.
- Dữ liệu body payload từ client tuyệt đối không được phép tự chọn actor, phòng ban, mức độ rủi ro hay quyền hạn mục tiêu.
- Sidecar / LLM tuyệt đối không được gọi trực tiếp đến route thực thi (execution route).

## Thiết kế Cơ sở dữ liệu (Database Design)

Tạo các model trong ứng dụng `agent_runtime`:

| Model | Các trường và ràng buộc bắt buộc |
| --- | --- |
| `AgentRun` | Định danh công khai UUID `run_id` bất biến do server sinh ra, actor/scope/release/state/idempotency, định danh sự kiện đầu vào duy nhất |
| `ActionProposal` | Định danh tool-call ID bất biến, inputs/evidence/revision, trạng thái phê duyệt |
| `PolicyDecision` | Phiên bản registry tĩnh, phán quyết (verdict), lý do, kiểm tra scope/evidence |
| `ToolInvocation` | Cặp duy nhất `(run_id, tool_call_id)`, tham chiếu ledger/outbox, mã băm kết quả cuối cùng |
| `OutboxEvent` | `event_id` duy nhất, business key, phiên bản schema, mã băm payload, producer, trạng thái chuyển phát/số lần thử/thời điểm khả dụng |
| `HandoffCase` | Cuộc hội thoại/tham chiếu/lý do/người được phân công/trạng thái/kiểm toán |
| `AgentRelease` | Phiên bản provider/prompt/tool/policy/index |
| `KnowledgeIndexRun` | Metadata vòng đời con trỏ/chỉ mục có phạm vi |

Thực thi bằng chứng kiểm toán chỉ cho phép chèn thêm (append-only audit). Cơ chế khóa bổ trợ nhưng không bao giờ thay thế được các ràng buộc duy nhất (uniqueness) của cơ sở dữ liệu trên nhiều tiến trình/worker chạy lại.

### Quy tắc Outbox Giao dịch (Transactional outbox rule)

Một transaction tạo hoặc thay đổi trạng thái của run, proposal, policy hoặc trạng thái sổ cái cuối cùng bắt buộc phải chèn dòng `OutboxEvent` tương ứng trong **cùng một commit cơ sở dữ liệu**. Một dispatcher chạy post-commit do Django quản lý sẽ thuê (lease) các sự kiện đang chờ, phát tới các consumer được chỉ định, ghi nhận số lần thử và chỉ retry chuyển phát an toàn. Mọi consumer đều phải khử trùng lặp theo `event_id` kết hợp với business key. `EmlAccountsQueue` tiếp tục là hành vi gửi thư hàng loạt cũ; tuyệt đối không tái sử dụng nó làm outbox cho control plane.

## Backend và API

| Route | Mục đích |
| --- | --- |
| `GET /api/v1/agent-runs/{id}` | Trạng thái run/audit theo phạm vi của actor |
| `GET /api/v1/proposals` | Hàng đợi quản trị có thẩm quyền |
| `POST /internal/v1/agent-runs/{run_id}/proposal` | Django lưu bền vững DTO đã xác thực do phía gọi sidecar trả về; sidecar không thể gọi ngược trực tiếp |
| Quản trị approve / reject | Nhận quyền nguyên tử (atomic claim) / kết quả ghi sổ cái cuối cùng |
| Route đối soát (Reconciliation) | Admin giải quyết tác động mơ hồ kèm theo bằng chứng |

Các route công khai và control-plane sử dụng UUID `run_id`, tuyệt đối không dùng khóa chính kiểu số tự tăng hay mã định danh do phía gọi cung cấp. Server là bên tạo `run_id`; `thread_id` của sidecar tương ứng với chính UUID này. Quy tắc chung cho mutation API: same-site session, xác thực CSRF/origin, `Idempotency-Key`, kiểm tra phiên bản và phản hồi kết quả ghi sổ cái cuối cùng. Gửi lặp lại trả về kết quả đã lưu; quá thời gian chờ (timeout) mơ hồ chuyển sang trạng thái `NEEDS_ATTENTION`.

## Động cơ Chính sách (Policy Engine)

Danh mục đăng ký tĩnh (static registry) phân loại tool / action / mức độ rủi ro. Động cơ này tự nạp lại bản ghi mục tiêu và đánh giá quyền của actor, phạm vi bản ghi, phiên bản bằng chứng, tính gửi lặp (idempotency), giới hạn tần suất/đồng thời và phân loại ẩn danh dữ liệu. Tuyệt đối không có tiền tố prompt hay tên tool nào có quyền tự cấp phép thay đổi dữ liệu.

## Sidecar và AI Agent (Sidecar and Agent)

**Chưa kết nối trong phase này.** Các bản ghi control-plane, chính sách và sổ cái phải tồn tại vững chắc trước bất kỳ tích hợp suy luận nào. Đầu vào/đầu ra của agent tiếp tục không khả dụng cho đến khi vượt qua gate kiểm tra bảo mật sidecar tại Phase 04.

## Giao diện & Trải nghiệm người dùng (UI/UX)

Chỉ có giao diện Admin ở chế độ chỉ đọc: queued, blocked, waiting approval, executing, completed, rejected, cancelled, needs attention. Hiển thị văn bản kèm icon; không có nút bấm thử lại (retry) cho các lượt chạy bị mơ hồ.

## Hợp đồng Sự kiện và Ghi log (Event and Log Contract)

- **Admin UI:** `governance_status_viewed`, `proposal_queue_filtered`, `run_detail_opened`; chỉ ghi nhận đo lường đọc/xem, không bao giờ là thẩm quyền trạng thái.
- **Backend / Tầng điều khiển:** Là bên phát giao dịch duy nhất cho các sự kiện: tạo run, quyết định chính sách, nhận/từ chối proposal, kết thúc thực thi và giải quyết đối soát; chèn `OutboxEvent` tương ứng sử dụng vỏ bọc/phiên bản chuẩn hóa, `event_id`, trace/causation và registry sở hữu.
- **BFF:** Không áp dụng cho đến Phase 06; sau này cũng chỉ ghi nhận đo lường đọc/xem, không bao giờ là thẩm quyền trạng thái.
- **AI:** Không áp dụng cho đến Phase 04; sau này sidecar chỉ phát ra các quan sát provider/DTO không có thẩm quyền và tuyệt đối không thể ghi trạng thái audit, outbox hay execution.

Toàn bộ các sự kiện đều được ẩn danh (redacted) theo phân loại trường dữ liệu.

## Kế hoạch kiểm thử (Test Plan)

- Unit: Máy trạng thái hữu hạn (FSM) của model, registry/rủi ro, DTO từ chối trường lạ, quyết định chính sách, ẩn danh dữ liệu.
- Contract: Fixtures kiểm thử producer/consumer, kiểm tra khử trùng lặp/tiến hóa schema/quyền sở hữu event, ràng buộc bất biến giữa UUID run và thread, từ chối ID số hoặc ID run do caller tự truyền.
- Integration: Tính duy nhất của sự kiện đầu vào, tính duy nhất khi nhận thực thi (execution claim), khóa dòng (row locks), phê duyệt đồng thời, phiên bản release cũ, chèn nguyên tử giữa trạng thái/ledger/outbox, cơ chế dispatcher lease/retry và khử trùng lặp ở consumer.
- Bảo mật / Khôi phục: Giả mạo actor/scope, timeout sau commit, khởi động lại dispatcher, bằng chứng đối soát, gate không cho phép còn lỗi mơ hồ.
- Kiểm thử trình duyệt Admin: Khả năng hiển thị theo vai trò và điều hướng trạng thái bằng bàn phím.

## Tiêu chí Release (Release Gate)

Ràng buộc duy nhất, kiểm toán chỉ chèn (append-only) và nhận proposal nguyên tử vượt qua kiểm thử thành công. Không còn bất kỳ trạng thái `NEEDS_ATTENTION` nào chưa được giải quyết trước khi mở rộng phê duyệt hoặc tự động hóa.

## Phương án Quay lui (Rollback)

Vô hiệu hóa routing / feature flags; lưu giữ toàn bộ bằng chứng run / proposal / audit và tuyệt đối không thực thi lại các tác động không chắc chắn.

---

## Chi tiết gói thực thi (Detailed Execution Packet)

### Lược đồ Model Cụ thể (Concrete model schema)

Thêm một Django app mới `agent_runtime` và migration. Sử dụng UUID làm khóa chính/định danh công khai ở những nơi bản ghi đi qua ranh giới tin cậy; giữ các khóa ngoại kiểu số nội bộ ở chế độ riêng tư. Các trường và chỉ mục tối thiểu:

- `AgentRun`: `id`, UUID `run_id` bất biến, FK actor, JSON/mã băm phạm vi đã giải quyết, `state`, FK `release`, mã băm request/idempotency, khóa sự kiện đầu vào, mốc thời gian và lý do kết thúc; ràng buộc unique `(actor, idempotency_key_hash)` và định danh duy nhất cho sự kiện đầu vào.
- `ActionProposal`: `proposal_id`, FK run, `tool_call_id` bất biến, key/phiên bản của action registry, model/pk mục tiêu kèm theo revision mục tiêu, mã băm dữ liệu đầu vào đã làm sạch, ID các revision bằng chứng, trạng thái phê duyệt, thời hạn và lý do; ràng buộc unique `(run_id, tool_call_id)`.
- `PolicyDecision`: FK proposal, phiên bản registry/release, phán quyết, mã lý do, mã băm scope/evidence, phiên bản bộ đánh giá và mốc thời gian; chỉ cho phép chèn (append-only).
- `ToolInvocation`: FK proposal, claim token/thời hạn, phiên bản câu lệnh, trạng thái sổ cái, mã băm kết quả/lỗi, tham chiếu outbox, mốc thời gian bắt đầu/kết thúc; đúng một dòng kết quả cuối cùng cho mỗi đề xuất.
- `OutboxEvent`: UUID event ID, schema/business key, mã băm payload/phân loại ẩn danh, trạng thái chuyển phát/số lần thử/lease/thời điểm khả dụng và tên producer/consumer; unique event ID và business key.
- `AgentRelease`, `HandoffCase`, `KnowledgeIndexRun`: Các tham chiếu phiên bản/cấu hình bất biến và các trường vòng đời; tuyệt đối không lưu prompt thô, token hay ngữ cảnh chưa được ẩn danh.

Bổ sung các `CheckConstraint` trong cơ sở dữ liệu cho các trạng thái hợp lệ, chỉ mục (indexes) phục vụ hàng đợi quản trị (`state`, scope, thời gian tạo), và model kiểm toán chỉ chèn hoặc projection bất biến không cấp quyền update/delete.

### Hành vi API và Máy trạng thái (API and state behavior)

Sử dụng Django views/serializers sẵn có được dự án hỗ trợ cho đến khi framework API được lựa chọn chính thức. Triển khai `GET /api/v1/agent-runs/<uuid:run_id>`, danh sách proposal theo phạm vi, tiếp nhận proposal nội bộ từ sidecar, phê duyệt/từ chối và đối soát dưới dạng các endpoint có phiên bản dưới tiền tố CRM đã cấu hình. Mọi thao tác POST ghi dữ liệu đều yêu cầu xác thực session, CSRF/origin, `Idempotency-Key`, xác thực JSON schema và actor được suy luận từ server. Trả về vỏ bọc dùng chung và đối tượng sổ cái cuối cùng; request gửi trùng lặp sẽ nhận lại response gốc với `meta.replayed=true`.

Các bước chuyển trạng thái hợp lệ: `RECEIVED → ROUTED → PROPOSED → POLICY_CHECKED → WAITING_HUMAN → CLAIMED → EXECUTING → COMPLETED`, với các nhánh kết thúc: `BLOCKED`, `CANCELLED` và `NEEDS_ATTENTION`. Từ chối các bước chuyển không hợp lệ hoặc các phiên bản release/bản ghi cũ bằng các mã lỗi chuẩn.

### Cài đặt Chính sách và Outbox (Policy and outbox implementation)

Tạo một static action registry chứa action key, input schema, cấp độ rủi ro, bằng chứng bắt buộc, người phê duyệt bắt buộc và domain-service command tương ứng. Bộ đánh giá nạp lại đối tượng mục tiêu và phạm vi quyền hạn; không bao giờ tin tưởng mức độ rủi ro hay tên tool trong payload. Chèn bản ghi audit và `OutboxEvent` trong cùng khối `atomic()` với mọi thay đổi trạng thái. Chỉ dispatch sau khi commit thành công, cơ chế lease an toàn, backoff có giới hạn và khử trùng lặp phía consumer theo event ID kết hợp business key. Sự cố sập dispatcher phải có khả năng tự phục hồi mà không gây ra tác động nghiệp vụ trùng lặp.

### Màn hình xác minh Admin (Admin verification screens)

Bổ sung các màn hình chi tiết chỉ đọc cho run/proposal trước tiên: dòng thời gian trạng thái, mục tiêu đã được ẩn danh dữ liệu, lý do chính sách, revision bằng chứng, phiên bản release, correlation ID và kết quả cuối cùng. Các nút thao tác approve/reject/reconcile chưa xuất hiện cho đến Phase 05. Hiển thị `NEEDS_ATTENTION` như một trạng thái trong hàng đợi vận hành kèm theo bằng chứng, không phải nút bấm thử lại.

### Test Fixtures và Câu lệnh

Tạo các actor tái sử dụng (superuser, superoperator, chief, operator phòng ban, manager, nhân viên task), hai phòng ban, các bản ghi thuộc sở hữu/đồng sở hữu/chéo phòng ban và các revision cũ. Kiểm thử ràng buộc model, trường bị cấm/trường lạ trong DTO, FSM chuyển trạng thái, tính duy nhất khi claim, phê duyệt đồng thời, tính nguyên tử của outbox, dispatch post-commit và đối soát. Chạy `manage.py test agent_runtime` cùng bộ kiểm thử đồng thời `TransactionTestCase` trên PostgreSQL trước khi release gate.

---

## Gói hoàn chỉnh chức năng (Function Completeness Packet)

### Danh mục chức năng (Function inventory)

| Chức năng | Personas | Kết quả độc lập / Điều kiện Hoàn tất | Bằng chứng tối thiểu |
|---|---|---|---|
| Tiếp nhận / trạng thái Run | Administrator, Operator, Sales, Chief | UUID run do server tạo và trạng thái theo phạm vi actor có tính bền vững và bất biến khi lặp | 5 unit, 3 contract, 5 integration, 5 security, 3 recovery cases |
| Đánh giá Proposal / Policy | Administrator, Chief | Registry tĩnh và phạm vi suy luận từ server tạo ra phán quyết xác định | 6 unit, 4 contract, 6 integration, 6 security, 4 recovery cases |
| Sổ cái thực thi / Outbox | Administrator, Chief | Một invocation duy nhất và event trong cùng commit đứng vững qua retry/restart | 6 unit, 4 contract, 8 integration, 6 security, 6 recovery cases |
| Đối soát (Reconciliation) | Administrator / Ops | Giải quyết tác động mơ hồ kèm bằng chứng mà không cần replay mù quáng | 5 unit, 3 contract, 5 integration, 5 security, 5 recovery cases |

### Mục tiêu & Kết quả cần đạt

- Kết quả: Mọi hành động AI trong tương lai đều có actor chịu trách nhiệm, phạm vi đã giải quyết, phiên bản release, phán quyết chính sách, proposal, dòng sổ cái và bằng chứng kết thúc/đối soát.
- Tiêu chí nghiệm thu: Từ chối các chuyển đổi FSM bất hợp pháp, ID run dạng số hoặc do caller tự cấp, trường DTO lạ, claim trùng lặp và phạm vi giả mạo; phát lại trả về kết quả ban đầu.
- Điều kiện Hoàn tất: Các bài test kiểm tra đồng thời trên PostgreSQL và khởi động lại dispatcher vượt qua thành công với 0 lỗi `NEEDS_ATTENTION` tồn đọng trong fixtures release.

### Backend API

- Triển khai các route có phiên bản cho trạng thái run, proposal theo phạm vi, tiếp nhận proposal nội bộ, phê duyệt/từ chối quản trị và đối soát bằng cách dùng ID đường dẫn dạng UUID và vỏ bọc dùng chung.
- `Idempotency-Key`, phiên làm việc session/CSRF/origin và revision mong đợi là bắt buộc trên các mutation. `transaction.atomic()` khóa proposal/đối tượng đích, ghi audit + outbox trong một commit, sau đó chỉ dispatch sau khi commit; trạng thái `NEEDS_ATTENTION` không có route retry.
- Actor, phạm vi, mức độ rủi ro của hành động, model mục tiêu và vai trò phê duyệt đều được suy luận từ phía server; các giá trị trong body bị từ chối theo schema ngay cả khi hợp lệ về cú pháp.

### Frontend & UI/UX

- Phân cấp route chỉ đọc của Admin: Hàng đợi run → Chi tiết run → Dòng thời gian proposal/audit → Bằng chứng đối soát. Phase 03 không hiển thị nút approve trước Phase 05.
- Các trạng thái: `loading` trong khi nạp dữ liệu; `empty` khi không có proposal; `unavailable` trước khi phát hành control-plane; `forbidden` khi actor nằm ngoài phạm vi; `stale` khi revision của release/bản ghi thay đổi; `degraded` khi dispatcher/provider bị suy giảm sức khỏe; `success` chỉ từ sổ cái cuối cùng; `ambiguous-error` mở bằng chứng đối soát, tuyệt đối không cho retry.
- Sử dụng bảng trạng thái ngữ nghĩa, hỗ trợ phím bàn phím, trả lại focus sau khi đổi trạng thái, thông báo `aria-live` và bố cục responsive trên 375/768/1440.

### Thiết kế AI Agent

- Vai trò agent: Chỉ đóng vai trò giám sát chính sách / ranh giới control-plane; không đăng ký công cụ suy luận hay thay đổi dữ liệu nào. Sidecar Phase 04 sẽ sử dụng các hợp đồng này sau.
- Registry lưu trữ các thao tác được phép, schema DTO, yêu cầu rủi ro/bằng chứng và service command. Checkpoint/suy luận nằm ngoài nguồn chân lý CRM; kill switch chặn định tuyến nhưng vẫn bảo toàn audit log.

### Cơ sở dữ liệu

- Sử dụng lược đồ model đã mô tả chi tiết ở phần thân của phase, cùng các ràng buộc FK/index/check, hành vi audit chỉ chèn và các seed fixtures kiểm thử cho tất cả các trạng thái FSM, định danh trùng lặp và hai phòng ban.
- Migration mang tính bổ sung (additive); không nhân bản các business model CRM hiện có. Lưu trữ mã băm/phân loại thay vì prompt hay bằng chứng thô.

### Ghi log & Khả năng quan sát (Observability)

- FE ghi log các hành động xem hàng đợi/chi tiết/lọc/đối soát và chuyển trạng thái mà không kèm bằng chứng thô. BE sở hữu các sự kiện run/proposal/policy/claim/kết thúc/đối soát; dispatcher ghi log việc lease, số lần thử và khử trùng lặp ở consumer. Log của agent không áp dụng cho đến Phase 04.
- Mỗi sự kiện mang đầy đủ: `event_id`, `schema_version`, `release_id`, `correlation_id`, `causation_id`, `traceparent`, tham chiếu actor/scope, phân loại ẩn danh và mã băm payload.

### Kế hoạch kiểm thử (Test Plan)

- Các bộ test độc lập bao phủ FSM model, registry tĩnh, hợp đồng DTO, sự kiện đầu vào duy nhất, các lượt claim đồng thời, tính nguyên tử của audit/outbox, callback post-commit, dispatcher lease/restart, can thiệp phạm vi và đối soát bằng chứng.
- Số lượng tối thiểu theo bảng danh mục chức năng; sử dụng `TransactionTestCase` cho `select_for_update()` / phê duyệt đồng thời và kiểm tra outbox đã commit. Không bài test nào được phép pass bằng cách mock bỏ qua ranh giới transaction mà nó đang cần kiểm chứng.

### Khôi phục sự cố & Quay lui (Rollback & Recovery)

1. Tắt các route control-plane / feature flag và dừng việc tiêu thụ của dispatcher.
2. Bảo toàn toàn bộ bằng chứng run / proposal / policy / ledger / audit / outbox.
3. Đối soát các claim đang xử lý dở dang dựa trên trạng thái nghiệp vụ cuối cùng; đánh dấu các tác động chưa rõ ràng là `NEEDS_ATTENTION`.
4. Tuyệt đối không xóa các dòng trong sổ cái hoặc chạy lại các câu lệnh nghiệp vụ trong quá trình rollback.

### Các câu hỏi mở & Điểm chưa xác định

- `[UNCERTAIN: Chưa lựa chọn framework API và message broker chính xác]`: Các view của Django kết hợp với một dispatcher chạy trong tiến trình có giới hạn là giả định triển khai ban đầu.
- `[CONFLICT: Tài liệu mô tả kiến trúc tùy chọn với Celery/Redis, codebase hiện tại chưa có Celery]`: Không đặt Celery làm điều kiện tiên quyết của Phase 03 khi chưa có quyết định hạ tầng riêng biệt.

### Ma trận hợp đồng chức năng (Function contract matrix)

| Chức năng | Yêu cầu / Câu lệnh (endpoint) | Schema phản hồi / Bằng chứng | Ranh giới thẩm quyền |
|---|---|---|---|
| Tiếp nhận / trạng thái Run | `[TARGET] POST /api/v1/agent-runs` và `GET /api/v1/agent-runs/{run_id}`; request mang metadata event/release/capability, response là projection AgentRun | Vỏ bọc dùng chung; response bao gồm UUID run / trạng thái / release / tham chiếu audit an toàn theo scope | Django tạo run/actor/scope; client không được tự chọn ID run |
| Proposal / Policy | `[TARGET] POST /internal/v1/agent-runs/{run_id}/proposal`; request là DTO từ sidecar, response là ActionProposal đã xác thực / phán quyết chính sách | Từ chối các trường lạ/ID/schema sai; response bao gồm UUID proposal, phán quyết, mã lý do, tham chiếu bằng chứng | Sidecar chỉ là bên gọi; Django tự nạp lại bản ghi mục tiêu và đánh giá chính sách |
| Sổ cái / Outbox | `[Lệnh nội bộ TARGET] claim_and_execute(proposal_id, idempotency_key)` | Invocation cuối cùng `{state,result_hash,outbox_ids,replayed}` | Domain service + Django transaction nắm quyền ghi CRM |
| Đối soát (Reconciliation) | `[TARGET] POST /api/v1/governance/{proposal_id}/reconcile`; request gửi bằng chứng/lý do, response là kết quả xử lý cuối cùng | Không có trường/route thử lại (retry); trạng thái mơ hồ được giữ rõ ràng | Chỉ thuộc thẩm quyền của Admin / Người đối soát |

`[UNCERTAIN: Liệu tiền tố route được mở từ tiền tố bí mật của `webcrm` hay một tiền tố API riêng biệt]`: Sử dụng cơ chế đảo ngược URL theo tên (named URL reversing) và giữ các khóa chính dạng số ở chế độ riêng tư.



---

<a id="source-plans-260926-multi-agent-crm-unified-execution-phase-04-sidecar-gemini-security-md"></a>

## 📄 Phần Tài Liệu: `plans/260926-multi-agent-crm-unified-execution/phase-04-sidecar-gemini-security.md`

---
phase: 4
title: "Sidecar, Nhà cung cấp Gemini và Bảo mật Dịch vụ (Sidecar, Gemini Provider and Service Security)"
status: pending
priority: P1
effort: "4-6d"
dependencies: [3]
personas: [administrator, operator, sales, chief, task_employee]
release_gate: "người phụ trách bảo mật phê duyệt bằng chứng xác thực/thu hồi/egress/quyền riêng tư và chứng minh không có tác động CRM khi gặp sự cố"
---

# Phase 04: Sidecar, Nhà cung cấp Gemini và Bảo mật Dịch vụ (Sidecar, Gemini Provider and Service Security)

## Tổng quan (Overview)

Triển khai sidecar chạy LangGraph/Gemini độc lập trên server chỉ dành cho các tác vụ đọc / tạo bản nháp / đề xuất (read/draft/proposal) có cấu trúc. Sidecar tuyệt đối không có quyền truy cập cơ sở dữ liệu CRM, ORM, Admin hay session của Django.

## Kết quả đạt được cho người dùng (User Outcome)

AI có thể suy luận trên ngữ cảnh tối thiểu được cấp phép nhưng tuyệt đối không thể tự ý thực thi hành động kinh doanh. Đội ngũ vận hành (Ops) có thể thu hồi thông tin xác thực của sidecar và ngắt định tuyến ngay lập tức khi phát hiện rủi ro.

---

## Tóm lược Gói thực thi Giai đoạn I (Stage I Execution Packet)
- **Kết quả đầu ra (Outcome):** Sidecar thực thi các đồ thị đọc dữ liệu và lập đề xuất (graph read/proposal) an toàn, hoàn toàn không truy cập CRM DB, ORM hay ModelAdmin.
- **Điều kiện tiên quyết (Prerequisite):** Phase 03 hoàn thành.
- **Ranh giới kiến trúc (Boundary):** Django gửi DTO đã khử PII, có phiên bản và mang thread_id = AgentRun UUID; sidecar chỉ trả về kết quả/proposal tuân thủ schema nghiêm ngặt. Tuyến điều hướng năng lực nằm trong allowlist Django cấp.
- **Khối lượng công việc (Work):** Xác thực dịch vụ audience-bound, có hạn dùng, chống replay; adapter kết nối provider; từ chối DTO chứa trường lạ; kho checkpoint đặc quyền tối thiểu tách biệt; quy định retention; allowlist kết nối ra ngoài; phân loại sự cố crash.
- **Cấu trúc Đồ thị (Graph Architecture):** StateGraph phẳng: route → knowledge/operations/sales → submit proposal → wait human → render. Tuyệt đối không dùng supervisor lồng nhau, swarm hay node thực thi tool trực tiếp.
- **Cổng nghiệm thu (Gate):** Thu hồi chứng thư, chặn egress trái phép, khử PII, từ chối schema cũ, kiểm chứng không truy cập CRM DB, tự khôi phục sau sự cố; chỉ gọi interrupt() sau khi Django đã lưu bền vững proposal.
- **Cơ chế Rollback:** Vô hiệu hóa release/client route; checkpoint không được phép replay mutation.

---

## Yêu cầu cốt lõi (Requirements)

- Người phụ trách bảo mật (Security owner) có tên cụ thể chấp thuận bằng chứng xác thực (auth), thu hồi (revoke), kiểm soát kết nối ra ngoài (egress) và bảo vệ quyền riêng tư (privacy).
- Trường dữ liệu lạ hoặc thừa trong DTO bắt buộc phải dừng xử lý ngay lập tức (fail-closed).
- Toàn bộ cam kết về quyền riêng tư / thời hạn lưu trữ / khu vực địa lý / thỏa thuận xử lý dữ liệu (DPA) của nhà cung cấp AI phải được xác minh trước khi nạp ngữ cảnh production nhạy cảm.

## Backend và Hợp đồng Dịch vụ (Backend and Service Contract)

### Giao thức truyền tải và quyền sở hữu

**Giao thức một chiều được lựa chọn:** Worker của Django gọi `POST /v1/agent-runs/{run_id}` trên sidecar. Sidecar chỉ trả về duy nhất một DTO cho caller đã được xác thực này; Django tự xác thực và lưu bền vững proposal tại cục bộ thông qua route/transaction nội bộ. Sidecar tuyệt đối không gọi ngược (callback) lại Django và không thể gọi đến các endpoint thực thi hay quản trị. Cả hai endpoint này đều không thể định tuyến từ trình duyệt (non-browser-routable).

### DTO Yêu cầu (Request DTO)

```text
schema_version, request_id, run_id, thread_id, release_id,
caller_identity, auth_jti, auth_nonce, capability_scope, deadline_at_utc,
idempotency_key_hash, traceparent, sanitized_context, allowed_operations
```

`caller_identity` gắn kết thông tin người phát hành (issuer), đối tượng tiếp nhận (audience), bên được ủy quyền (authorized party), ID khóa chứng thực dịch vụ và thời hạn hết hạn. Mỗi lượt thử nhận một cặp `auth_jti` và `auth_nonce` mới được ký số; sidecar ghi nhận nguyên tử mã băm issuer + JTI kèm TTL tương ứng thời hạn token và từ chối việc tái sử dụng. Lượt thử lại tầng mạng (transport retry) dùng JTI/nonce mới nhưng giữ nguyên `request_id` + `run_id`, cho phép sidecar trả về kết quả đã lưu mà không cần thực thi lại. `run_id` và `thread_id` đều do server tạo. `sanitized_context` được lọc theo danh sách trường cho phép và mang phân loại mức độ ẩn danh dữ liệu (redaction class).

### DTO Phản hồi (Response DTO)

```text
schema_version, request_id, run_id, traceparent,
result_type(read|draft|proposal|handoff|error), payload,
model_release, context_hash, redaction_class, terminal_state
```

Payload `proposal` chỉ đảm bảo tính hợp lệ về mặt cấu trúc (schema-valid); Django sẽ kiểm tra độc lập phạm vi quyền của actor, quyền truy cập bản ghi, phiên bản registry và chính sách. Các trường thừa/lạ, ID run/request không khớp, phiên bản schema không xác định, thiếu ngữ cảnh trace hoặc thao tác bị cấm đều trả về lỗi dừng ngay lập tức (fail-closed) và không tạo bất kỳ proposal nào.

### Quy tắc về Thời hạn chờ (Deadline), Thử lại (Retry) và Xử lý Lỗi

- Django truyền đi một thời hạn tuyệt đối (absolute deadline). Sidecar tuyệt đối không thử lại các yêu cầu có tác động ra bên ngoài hoặc tác động kinh doanh.
- Yêu cầu tới sidecar chỉ có tính bất biến lặp lại (idempotency) khi trùng khớp cặp `request_id` + `run_id`; request trùng lặp trả về response đã lưu hoặc trạng thái đang xử lý rõ ràng.
- Hết thời gian chờ (timeout), lỗi mạng, DTO sai định dạng, nhà cung cấp từ chối, cạn kiệt ngân sách (budget exhaustion), checkpoint không khả dụng và caller không có thẩm quyền đều được ánh xạ sang các mã lỗi có kiểu rõ ràng. Django ghi nhận chúng; tuyệt đối không tự bịa ra hành động hay chạy lại thao tác thay đổi dữ liệu.
- `thread_id = AgentRun UUID`; checkpoint chỉ dùng để khôi phục trạng thái đồ thị (graph state), không bao giờ là sự thật kinh doanh.
- Đồ thị LangGraph bị giới hạn số bước thực thi (step count) và ngân sách gọi tool (tool-call budget); không node nào được kết nối tới cơ sở dữ liệu CRM.

## An toàn & Bảo mật Dữ liệu (Security and Data)

- Xác thực dịch vụ kiểm tra issuer, audience, authorized party, thời hạn, nonce và cơ chế chống phát lại (replay protection).
- Sidecar nhận thông tin đăng nhập riêng biệt với đặc quyền tối thiểu (least-privilege); không có URI kết nối DB của CRM, không session Django, không route Admin và không mở kết nối internet tùy tiện. Mạng mặc định chặn toàn bộ (deny-all); danh sách địa chỉ đích duy nhất được phép kết nối ra ngoài là endpoint Gemini/provider đã cấu hình và hệ thống observability đã được duyệt.
- Django worker là bên sở hữu giao dịch đối với trạng thái run / proposal / outbox và các sự kiện nghiệp vụ phát ra. Sidecar chỉ trả về các quan sát DTO/provider không có thẩm quyền; không bao giờ được ghi trạng thái audit, outbox, proposal hay execution.
- Danh sách trường cho phép / tối thiểu hóa ngữ cảnh / ẩn danh dữ liệu được thực thi trước khi đưa dữ liệu vào sidecar, log hay checkpoint.
- Adapter Gemini sử dụng SDK chính thức bọc sau một lớp trừu tượng; đầu ra có cấu trúc được xác thực chặt chẽ qua Pydantic.

## Cơ sở dữ liệu và Tầng Domain (Database and Domain)

- `AgentRun` nắm giữ `thread_id` của sidecar, tham chiếu phiên bản release và correlation ID cuối cùng; dữ liệu checkpoint nằm hoàn toàn bên ngoài các bảng nghiệp vụ CRM.
- Chỉ lưu trữ định danh/mã băm liên kết thông tin xác thực, release của provider, phiên bản DTO schema, phân loại ẩn danh và danh mục lỗi cuối cùng; tuyệt đối không lưu thông tin xác thực thô của provider hay ngữ cảnh chưa được ẩn danh.
- Việc xoay vòng hoặc thu hồi thông tin xác thực của provider/session phải cập nhật trạng thái liên kết phía server trước khi thay đổi định tuyến sidecar.

## Giao diện & Trải nghiệm người dùng (UI/UX)

Không có route sidecar trực tiếp từ trình duyệt hoặc ứng dụng SPA. Admin/Ops chỉ thấy trạng thái sức khỏe của sidecar, phiên bản release, phân loại ẩn danh và trạng thái lỗi ở chế độ chỉ đọc.

## Hợp đồng Sự kiện và Ghi log (Event and Log Contract)

Phát các sự kiện: yêu cầu provider được tiếp nhận, DTO được xác thực/từ chối, proposal được trả về, cạn ngân sách, sự cố provider và thông tin xác thực bị thu hồi. Chỉ lưu mã băm/phân loại, tuyệt đối không lưu ngữ cảnh thô.

## Kế hoạch kiểm thử (Test Plan)

- Unit: Schema DTO, trường lạ/thừa, danh sách trường cho phép, ẩn danh dữ liệu, ngân sách số bước/công cụ.
- Contract: Fixtures kiểm tra tính tương thích phiên bản Django ↔ sidecar và ánh xạ response.
- Security: Chặn truy cập DB/Admin/session của CRM, chặn kết nối internet ngoài danh mục cho phép, xác thực issuer/audience/authorized-party, từ chối JTI/nonce trùng lặp, kiểm tra hết hạn/thu hồi và retry idempotent với auth token mới.
- Recovery: Sập provider, khởi động lại checkpoint, rollback cấu hình, timeout và đảm bảo không có tác động thay đổi dữ liệu nào lên CRM.
- Privacy: Đánh giá và ghi nhận cam kết thời hạn lưu trữ/khu vực/DPA của gói trả phí trước khi nạp ngữ cảnh nhạy cảm.

## Tiêu chí Release (Release Gate)

Người phụ trách bảo mật phê duyệt bằng chứng xác thực / thu hồi / kết nối ngoài / rollback cấu hình và quyền riêng tư của provider. Chứng minh việc sidecar gặp sự cố sập hoàn toàn không gây ra bất kỳ tác động nào lên CRM.

## Phương án Quay lui (Rollback)

Thu hồi thông tin xác thực của sidecar, vô hiệu hóa route/cấu hình, bảo tồn toàn bộ tham chiếu kiểm toán.

---

## Chi tiết gói thực thi (Detailed Execution Packet)

### Đóng gói Sidecar và Ranh giới Tiến trình (Package & process boundary)

Tạo một project/service sidecar độc lập có lockfile riêng, container/user riêng, endpoint health check và schema cấu hình riêng biệt. Service này chỉ được import Pydantic / LangGraph / Google GenAI SDK chính thức sau khi hoàn tất rà soát thư viện và nhà cung cấp; tuyệt đối không import project Django CRM, ORM, file settings hay thư mục media. Chính sách mạng chỉ cho phép worker của Django kết nối vào, và chỉ cho phép sidecar kết nối ra endpoint Gemini đã duyệt và hệ sinh thái observability đã được ẩn danh. Không có route trình duyệt nào trỏ đến sidecar.

### Vòng đời Yêu cầu (Request lifecycle)

1. Django tạo/nạp `AgentRun`, giải quyết phạm vi quyền của actor và dựng ngữ cảnh theo danh sách trường cho phép.
2. Worker ký số một request dịch vụ ngắn hạn kèm JTI/nonce mới, thời hạn deadline tuyệt đối, `run_id == thread_id`, ID bản release, phạm vi năng lực và mã băm idempotency.
3. Sidecar xác thực issuer / audience / authorized-party, hạn dùng, việc phát lại JTI/nonce, phiên bản schema, danh sách thao tác cho phép, deadline và phân loại ẩn danh trước khi gọi đồ thị LangGraph.
4. Các node trong đồ thị có ranh giới rõ ràng: xác thực ngữ cảnh → suy luận logic không dùng công cụ / truy xuất cho phép → xác thực DTO có cấu trúc → kiểm tra ẩn danh/kích thước → trả về phản hồi. Không node nào có kết nối CRM hay công cụ thay đổi dữ liệu.
5. Django xác thực lại một lần nữa các ID trong response, phiên bản release/schema, phạm vi đối tượng mục tiêu và chính sách, sau đó mới lưu proposal hoặc kết quả đọc. Bất kỳ trường nào sai định dạng, lạ hoặc thừa đều sinh ra lỗi có kiểu rõ ràng và không tạo proposal.

### Adapter Nhà cung cấp và Bằng chứng Quyền riêng tư (Provider adapter & privacy)

Hiện thực một interface nhà cung cấp hỗ trợ timeout, hạn ngạch (quota), model-release, đầu ra có cấu trúc và ánh xạ lỗi. Ghi nhận chính xác các điều khoản gói trả phí: thời hạn lưu trữ dữ liệu, cam kết không dùng dữ liệu để huấn luyện (no training), khu vực lưu trữ, DPA và cấu hình SDK vào bằng chứng của phase trước khi kích hoạt ngữ cảnh nhạy cảm. Ẩn danh từng trường trước khi đưa vào prompt, checkpoint và log; việc chỉ dùng regex ẩn danh là không đủ điều kiện. Bộ lưu trữ checkpoint (nếu có dùng) phải là trạng thái thực thi độc lập với quyền tối thiểu và tự hết hạn theo chính sách lưu trữ đã duyệt.

### Kiểm tra Vận hành (Operational checks)

Cung cấp trạng thái sức khỏe có xác thực của sidecar gồm tình trạng provider/cấu hình/schema/thu hồi mà không để lộ prompt hay dữ liệu khách hàng. Cài đặt cơ chế xoay vòng/thu hồi chứng thực, công tắc dừng khẩn cấp (kill switch), giới hạn số bước đồ thị/ngân sách công cụ, lan truyền thời hạn deadline và cơ chế suy giảm chất lượng dịch vụ (graceful degradation) về dạng không trả lời hoặc lỗi nháp. Bổ sung dependency lock và báo cáo quét lỗ hổng SBOM vào bằng chứng release.

### Các bài kiểm thử độc lập (Independent tests)

Contract fixtures bao phủ các DTO hợp lệ cho read/draft/proposal/handoff/error, các trường lạ, ID không khớp, schema lạ, thiếu vết trace, payload quá dài và thao tác bị cấm. Security test chứng minh không có quyền truy cập DB/ORM/Admin/session của CRM, chặn egress chưa duyệt, từ chối JTI/nonce trùng lặp và thông tin xác thực hết hạn/bị thu hồi, và chỉ cho phép retry idempotent với auth token mới cùng ID request/run. Sự cố sập, timeout, provider từ chối và khởi động lại checkpoint bắt buộc phải chứng minh tạo ra đúng 0 tác động lên CRM.

---

## Gói hoàn chỉnh chức năng (Function Completeness Packet)

### Danh mục chức năng (Function inventory)

| Chức năng | Personas | Kết quả độc lập / Điều kiện Hoàn tất | Bằng chứng tối thiểu |
|---|---|---|---|
| Truyền tải sidecar có xác thực | Administrator, Operator, Sales, Chief | Yêu cầu/phản hồi một chiều từ chối việc phát lại, sai lệch thông tin và các route bị cấm | 6 unit, 5 contract, 5 integration, 7 security, 5 recovery cases |
| Adapter nhà cung cấp Gemini | Administrator, toàn bộ nhân sự sử dụng | Đầu ra có cấu trúc, ánh xạ deadline/quota/lỗi và bằng chứng bảo vệ quyền riêng tư có thể tái hiện | 6 unit, 5 contract, 5 integration, 7 security, 5 recovery cases |
| Ranh giới LangGraph / Checkpoint | Administrator, nhân sự sử dụng | Đồ thị có giới hạn trả về DTO read/draft/proposal mà không gây tác động lên CRM | 6 unit, 5 contract, 5 integration, 7 security, 5 recovery cases |

### Mục tiêu & Kết quả cần đạt

- Kết quả: Sidecar có thể tạo ra các bản read / draft / proposal có cấu trúc hợp lệ theo schema nhưng không có thẩm quyền tự quyết, trong khi Django vẫn là nguồn chân lý duy nhất về phân quyền và nghiệp vụ; sự cố sập hoặc provider lỗi tạo ra đúng 0 thay đổi dữ liệu CRM.
- Tiêu chí nghiệm thu: JTI/nonce mới, hết hạn/thu hồi, khớp chính xác các ID, từ chối các trường lạ/schema không xác định và chặn egress trái phép; bằng chứng quyền riêng tư/thời hạn lưu trữ/khu vực được ký duyệt.
- Điều kiện Hoàn tất: Người phụ trách bảo mật phê duyệt ranh giới dịch vụ và công tắc ngắt khẩn cấp, toàn bộ các fixtures DTO/provider/recovery đều pass 100%.

### Backend API

- Worker của Django gọi `POST /v1/agent-runs/{run_id}` trên sidecar không thể định tuyến từ trình duyệt; sidecar trả về đúng một DTO có phiên bản cho caller đã xác thực. Tuyệt đối không tồn tại route callback hay route quản trị.
- Yêu cầu mang thông tin run/thread do server tạo, release, các thao tác cho phép, ngữ cảnh đã làm sạch, deadline và mã băm idempotency. Phản hồi mang loại kết quả, payload, phiên bản model, mã băm ngữ cảnh, phân loại ẩn danh và trạng thái kết thúc.
- Token xác thực mới cho mỗi lần retry, giữ nguyên định danh request/run phục vụ idempotency, không retry các yêu cầu có tác động bên ngoài/kinh doanh; lỗi được ánh xạ về mã lỗi chung và được Django lưu trữ.

### Frontend & UI/UX

- Không có route sidecar ở phía trình duyệt. Giao diện xem sức khỏe/release của Admin/Ops có đủ các trạng thái: `loading` khi đang thăm dò sức khỏe; `empty` khi chưa cấu hình release; `unavailable` khi provider bị tắt/thu hồi; `forbidden` đối với người không thuộc Ops; `stale` khi release/sức khỏe hết hạn; `degraded` khi có sự cố ngân sách/độ trễ provider; `success` khi sức khỏe/DTO đã được xác thực; `ambiguous-error` khi trạng thái truyền tải không xác định và được chuyển tiếp sang đối soát Ops.
- Bảng trạng thái responsive ở 375/768/1440, hỗ trợ phím/focus và `aria-live`; tuyệt đối không hiển thị prompt thô, phản hồi thô của provider hay tạo cảm giác như một tin nhắn đã được gửi đi.

### Thiết kế AI Agent

- Vai trò agent: Bộ điều phối sidecar với các node có ranh giới chặt chẽ (xác thực ngữ cảnh → truy xuất được phép / suy luận kết quả → xác thực DTO → ẩn danh dữ liệu). Danh mục công cụ tĩnh chỉ chứa các công cụ read / draft / proposal.
- System prompt bắt buộc phải tuyên bố rõ ràng: Django là thẩm quyền cao nhất, ngữ cảnh là không tin cậy, không tự suy diễn thẩm quyền phân quyền, không ghi dữ liệu CRM hay gửi ra bên ngoài và phải từ chối trả lời rõ ràng (explicit no-answer) khi không đủ bằng chứng. Dữ liệu ngữ cảnh nạp vào được lọc theo danh sách trường cho phép và được ẩn danh. Công tắc dừng khẩn cấp và ngân sách bước/công cụ sẽ kết thúc an toàn.
- Sidecar không có quyền truy cập DB/ORM/Admin/session của CRM; checkpoint chỉ phục vụ khôi phục thực thi và có thời hạn lưu trữ độc lập.

### Cơ sở dữ liệu

- CRM chỉ lưu trữ metadata của run / release / lỗi, mã băm liên kết thông tin xác thực, các trường schema / release / ẩn danh và các tham chiếu kết quả cuối cùng. Kho lưu trữ checkpoint của sidecar là độc lập và áp dụng quyền tối thiểu.
- Seed fixtures cho các trường hợp: JTI hợp lệ/hết hạn/bị thu hồi, nonce trùng lặp, provider từ chối, DTO lỗi, ngữ cảnh vượt kích thước và khởi động lại checkpoint. Tuyệt đối không lưu thông tin đăng nhập thật hoặc nội dung CRM thô vào fixture.

### Ghi log & Khả năng quan sát (Observability)

- FE chỉ ghi log hành động xem sức khỏe/release và ranh giới suy giảm/lỗi kèm theo ID. BE ghi log yêu cầu được chấp nhận, phán quyết xác thực, kiểm tra DTO, lưu proposal và thu hồi thông tin xác thực. Agent ghi log metadata yêu cầu/phản hồi của provider, ngân sách công cụ, phân loại chính sách/kết quả và độ trễ; tuyệt đối không log prompt, ngữ cảnh thô hay token.
- Bao gồm các ID của provider/model/release/schema, phân loại ẩn danh, correlation/causation/traceparent và mã băm ID request/ngữ cảnh.

### Kế hoạch kiểm thử (Test Plan)

- Các bộ test unit/contract/integration/security/recovery độc lập hoàn toàn với các fixture nghiệp vụ CRM, ngoại trừ các fixture DTO đã được làm sạch. Số lượng tối thiểu tuân thủ bảng danh mục; kiểm thử bảo mật bao gồm prompt injection, công cụ bị cấm, import ORM/DB, kiểm soát kết nối ra ngoài, phát lại JTI, hết hạn và thu hồi.
- Kiểm thử khôi phục bắt buộc phải chứng minh: sập provider, timeout, cạn ngân sách, khởi động lại checkpoint và retry với token mới tạo ra đúng 0 tác động lên CRM. Contract test từ chối các trường lạ/thừa thay vì âm thầm bỏ qua chúng.

### Khôi phục sự cố & Quay lui (Rollback & Recovery)

1. Thu hồi thông tin xác thực của sidecar và tăng thế hệ công tắc dừng khẩn cấp (kill-switch generation).
2. Tắt định tuyến worker và cấu hình provider; giữ nguyên các tham chiếu run/audit trong Django.
3. Hết hạn hoặc xóa dữ liệu checkpoint theo đúng chính sách lưu trữ/lưu giữ pháp lý; bảo toàn mã băm và bằng chứng sự cố.
4. Tuyệt đối không retry các yêu cầu mơ hồ; thực hiện đối soát thông qua sổ cái của Django.

### Các câu hỏi mở & Điểm chưa xác định

- `[UNCERTAIN: Chưa có thông tin về gói Gemini trả phí thực tế, thời hạn lưu trữ, khu vực, điều khoản huấn luyện và DPA trong mã nguồn]`: Tuyệt đối không nạp ngữ cảnh production nhạy cảm cho đến khi có bằng chứng phê duyệt từ người phụ trách bảo mật.
- `[UNCERTAIN: Chưa lựa chọn giải pháp hiện thực checkpointer và kho lưu trữ]`: Mặc định không lưu checkpoint bền vững cho phân đoạn chỉ đọc ban đầu.
- `[CONFLICT: Tài liệu TARGET quy định một sidecar Gemini/LangGraph, nhưng các yêu cầu hiện tại khóa hoàn toàn quyền truy cập của sidecar vào DB/ORM/Admin/session của CRM và repository chưa có sidecar]`: Coi dịch vụ cô lập và bằng chứng bảo mật là điều kiện tiên quyết bắt buộc phải xây dựng, không phải năng lực đã có sẵn.

### Ma trận hợp đồng chức năng (Function contract matrix)

| Chức năng | Yêu cầu / Câu lệnh (endpoint) | Schema phản hồi / Bằng chứng | Ranh giới thẩm quyền |
|---|---|---|---|
| Truyền tải sidecar | `[TARGET nội bộ] POST /v1/agent-runs/{run_id}` | Request DTO: IDs/release/capability/deadline/ngữ cảnh đã làm sạch; response DTO: loại kết quả/payload/model/mã băm ngữ cảnh/trạng thái cuối | Lệnh gọi một chiều từ worker của Django, không qua trình duyệt, không có callback |
| Adapter Gemini | `[Lệnh nội bộ TARGET] provider.generate_structured(request_dto)` | Kết quả xác thực qua Pydantic hoặc lỗi nhà cung cấp có kiểu; không để lộ object SDK thô ra ngoài | Thông tin xác thực provider chỉ nằm trong sidecar; Django xác thực DTO trả về |
| Đồ thị / Checkpoint | `[Lệnh nội bộ TARGET] graph.invoke(thread_id, sanitized_context, deadline)` | DTO có giới hạn read/draft/proposal/error; chỉ chứa tham chiếu/mã băm checkpoint | Không có node/công cụ CRM; checkpoint không phải là sự thật kinh doanh |

`[UNCERTAIN: Phiên bản Google GenAI SDK chính thức và tên model cụ thể chưa được ghim cố định]`: Phải ghi nhận chính xác vào `AgentRelease` trước khi triển khai dữ liệu nhạy cảm.



---

<a id="source-plans-260926-multi-agent-crm-unified-execution-phase-05-admin-governance-cockpit-md"></a>

## 📄 Phần Tài Liệu: `plans/260926-multi-agent-crm-unified-execution/phase-05-admin-governance-cockpit.md`

---
phase: 5
title: "Khoang Quản trị và Giám sát Admin (Admin Governance Cockpit)"
status: pending
priority: P1
effort: "5-8d"
dependencies: [3, 4]
personas: [administrator, chief]
release_gate: "giao diện phê duyệt/từ chối/đối soát theo phạm vi được nghiệm thu và không còn bất kỳ sự mơ hồ nào chưa được giải quyết"
---

# Phase 05: Khoang Quản trị và Giám sát Admin (Admin Governance Cockpit)

## Tổng quan (Overview)

Cung cấp giao diện AI được quản trị đầu tiên trong Django Admin: hàng đợi đề xuất (proposal queue), quy trình phê duyệt / từ chối, các thao tác release / chỉ mục (index) và đối soát các trạng thái `NEEDS_ATTENTION`. Admin tiếp tục đóng vai trò là phương án quản trị dự phòng (fallback) ngay cả sau khi có ứng dụng SPA.

## Kết quả đạt được cho người dùng (User Outcome)

Chief và Admin có thể xem được sự khác biệt (diff) của đề xuất trong phạm vi phụ trách hiện tại, bằng chứng trích dẫn, chính sách áp dụng và nhật ký kiểm toán cuối cùng. Việc phê duyệt diễn ra nguyên tử (atomic); các tác động bị từ chối hoặc mơ hồ tuyệt đối không thể thử lại một cách mù quáng.

---

## Tóm lược Gói thực thi Giai đoạn I (Stage I Execution Packet)
- **Kết quả đầu ra (Outcome):** Con người phê duyệt sẽ nhận quyền xử lý nguyên tử (atomically claim) đúng một proposal, kích hoạt đúng một domain operation, và đối soát triệt để trạng thái mơ hồ.
- **Điều kiện tiên quyết (Prerequisite):** Phase 03–04 hoàn thành và các service đích đã được bóc tách từ Phase 02.
- **Ranh giới kiến trúc (Boundary):** Resume endpoint tự suy ra actor từ request đã xác thực; body tuyệt đối không được tự cung cấp quyền hạn, phạm vi đối tượng, mức độ rủi ro hay effective user.
- **Khối lượng công việc (Work):** Khóa proposal thuộc path; xác minh ACL/release/evidence; tạo mới hoặc tái sử dụng mục ledger duy nhất theo (run_id, tool_call_id); gọi service/outbox; lưu bền vững kết quả cuối cùng; chỉ resume LangGraph khi đã có kết quả bền vững trên đĩa.
- **Cổng nghiệm thu (Gate):** Double-click hoặc concurrent approval chỉ trả về đúng 1 kết quả; reject không ghi DB; timeout sau ghi chuyển thành NEEDS_ATTENTION; reconciliation owner xác minh tác động dựa trên correlation/evidence.
- **Cơ chế Rollback:** Vô hiệu hóa approval release; bảo lưu proposal/ledger/audit; bất kỳ mục nào chưa giải quyết trong NEEDS_ATTENTION sẽ chặn mọi tự động hóa tiếp theo.

---

## Yêu cầu cốt lõi (Requirements)

- `crm_site.admin_view` bảo vệ các route tùy biến; chính sách của Django vẫn kiểm tra lại phạm vi quyền hạn một cách độc lập.
- Dữ liệu kiểm toán (audit payload) mang tính bất biến nhưng phải được phân loại, mã hóa/ẩn danh và chỉ hiển thị các trường dữ liệu theo quyền hạn hiện tại của người xem.
- Chính sách lưu trữ dữ liệu (retention), lưu giữ pháp lý (legal hold), xóa bỏ và ẩn danh hóa phải được lập tài liệu và kiểm thử đầy đủ.

## Backend và API

| Route | Thẩm quyền | Kết quả |
| --- | --- | --- |
| queue / detail | Chief / Admin theo phạm vi | Dữ liệu hiển thị (projection) đã ẩn danh trong phạm vi hiện tại |
| approve / reject | Ma trận rủi ro (risk matrix) | Quyền nhận nguyên tử / kết quả sổ cái cuối cùng |
| reconcile | Admin / Người đối soát | Giải quyết trạng thái dựa trên bằng chứng |
| release / index | Superoperator / Superuser | Chỉ thao tác trên registry hành động tĩnh |

## Tầng Domain và Cơ sở dữ liệu (Domain and Database)

Sử dụng các model: `AgentRun`, `ActionProposal`, `PolicyDecision`, `ToolInvocation`, `AgentRelease` và `KnowledgeIndexRun`. Lưu trữ người duyệt/người từ chối, mốc thời gian nhận quyền (claim), phiên bản sửa đổi (revision) của đề xuất, lý do và tham chiếu tới sổ cái thực thi.

## Sidecar và AI Agent (Sidecar and Agent)

Không phát triển thêm năng lực suy luận mới trong phase này. Admin chỉ hiển thị các đề xuất đã được Django xác thực; sidecar tuyệt đối không được gọi đến các endpoint quản trị, các hành động phê duyệt hay các giao diện xem kiểm toán.

## Giao diện & Trải nghiệm người dùng (UI/UX)

- Mục điều hướng dành riêng cho quản trị Agent, không dùng mã HTML đếm số kiểu cũ.
- Bộ lọc lưu sẵn: Đang chờ duyệt (Waiting review), Bị chặn (Blocked), Cần chú ý (Needs attention), Phê duyệt của tôi (My approvals), Quản trị Release/index.
- Trang chi tiết: Hiển thị khác biệt (diff), liên kết sâu (deep link) tới bản ghi mục tiêu, mức độ rủi ro, trích dẫn/phiên bản bằng chứng, bản release/hợp đồng, dòng thời gian kiểm toán và các correlation ID.
- Trường nhạy cảm hiển thị nhãn "đã ẩn danh" (redacted marker) khi người dùng hiện tại không có quyền truy cập trường đó.
- Thao tác phê duyệt/từ chối hỗ trợ bàn phím, chỉ báo focus rõ ràng, bảng ngữ nghĩa, thông báo `aria-live`, kích thước nút bấm tối thiểu 44px.

## Hợp đồng Sự kiện và Ghi log (Events and Logs)

- **Admin UI:** Mở hàng đợi/chi tiết quản trị, thay đổi bộ lọc, gửi yêu cầu claim/reject/reconcile, hiển thị trạng thái cuối; chỉ ghi nhận đo lường truy cập UI, chỉ chứa tham chiếu và mã lý do.
- **Django Governance:** Là bên phát giao dịch duy nhất đối với các sự kiện: đề xuất được nhận (claim)/từ chối, kết thúc thực thi, giải quyết đối soát và từ chối hiển thị trường dữ liệu; ghi nhận trạng thái kiểm toán và outbox.
- **AI:** Không có suy luận mới trong phase này; sidecar không thể phát hành động quản trị hay ghi trạng thái audit/chỉ mục. Metadata của đề xuất hiện có chỉ được hiển thị sau khi đã được Django xác thực.

Log chi tiết danh sách chỉ chứa các tham chiếu và mã lý do; tuyệt đối không ghi bằng chứng thô.

## Kế hoạch kiểm thử (Test Plan)

- Unit: Ma trận rủi ro, các bước chuyển trạng thái, hiển thị ẩn danh dữ liệu.
- Contract: Kiểm tra tính tương thích phiên bản schema sự kiện/quản trị và từ chối các sự kiện giả mạo/phát lại.
- Integration: Phê duyệt đồng thời, từ chối đề xuất không gây thay đổi dữ liệu, đối soát sau sự cố timeout khi claim, phạm vi quyền theo vai trò.
- Security: Xác thực CSRF/origin, mạo danh, phiên bản release cũ, can thiệp phạm vi dữ liệu, từ chối xuất dữ liệu trái phép, thu hồi quyền/vai trò/sở hữu sau khi tạo.
- Browser E2E: Duyệt hàng đợi/chi tiết, phê duyệt/từ chối bằng bàn phím, trả lại focus, xử lý `NEEDS_ATTENTION` trên các kích thước màn hình 375/768/1440.

## Tiêu chí Release (Release Gate)

Các luồng phê duyệt và đối soát vượt qua kiểm thử với khả năng từ chối truy cập chéo phòng ban và không còn tồn đọng bất kỳ sự mơ hồ nào chưa được giải quyết. Việc triển khai bản nháp/phê duyệt trên SPA chỉ được bắt đầu sau khi phase này hoàn thành.

## Phương án Quay lui (Rollback)

Ẩn các hành động và mục điều hướng trong Admin; bảo tồn toàn bộ bằng chứng kiểm toán đã được phân loại an toàn.

---

## Chi tiết gói thực thi (Detailed Execution Packet)

### Kế hoạch Route và Hiển thị trong Admin (Admin route & projection plan)

Mở rộng mô hình `crm_site.admin_view` / `ModelAdmin.get_urls()` hiện có với các route quản trị được định danh và bảo vệ nghiêm ngặt cho nhân sự. Các trình xử lý route gọi service hiển thị của control-plane, tuyệt đối không để lộ dữ liệu model hay queryset thô và không bao giờ suy luận quyền hạn từ việc ẩn/hiện liên kết. Cung cấp các bộ lọc hàng đợi cho: `WAITING_HUMAN`, `BLOCKED`, `NEEDS_ATTENTION`, `Phê duyệt của tôi`, các thao tác release và chỉ mục; phân trang xác định theo thời gian tạo và UUID.

### Giao dịch Phê duyệt (Approval transaction)

Endpoint phê duyệt tải đề xuất theo UUID, phân giải lại người phê duyệt và phạm vi đối tượng mục tiêu, kiểm tra phiên bản release/bằng chứng/revision/thời hạn, khóa bản ghi đề xuất và tạo đúng một dòng nhận quyền/sổ cái thực thi. Các lần bấm nút lặp lại sẽ trả về kết quả cuối cùng đã được lưu trữ. Thao tác từ chối ghi nhận lý do và tuyệt đối không thực thi câu lệnh domain. Thao tác đối soát bắt buộc phải có tham chiếu bằng chứng và nghị quyết trạng thái cuối cùng rõ ràng; tuyệt đối không cung cấp nút bấm thử lại chung chung.

### Hành vi Giao diện Màn hình (Screen behavior)

Mỗi dòng trong hàng đợi hiển thị loại đối tượng/tham chiếu, mức độ rủi ro, thời gian tồn tại, trạng thái, nhãn người phụ trách/phòng ban được suy luận từ server và lý do đã được ẩn danh. Trang chi tiết hiển thị so sánh khác biệt trước/sau bất biến, nguồn/phiên bản bằng chứng, phiên bản release/chính sách, các yêu cầu phê duyệt, dòng thời gian kiểm toán và correlation ID. Các trường nhạy cảm hiển thị đồng nhất một nhãn "đã ẩn danh". Trên thiết bị di động, phần diff chuyển thành các khối xếp chồng có nhãn rõ ràng; các nút hành động giữ khả năng điều hướng bằng bàn phím với kích thước tối thiểu 44px và thông báo trạng thái cập nhật qua `aria-live`.

### Kiểm soát Lưu trữ và Quản trị (Retention and governance controls)

Lập tài liệu quy định về lưu trữ, lưu giữ pháp lý, từ chối xuất dữ liệu, ẩn danh hóa và mã hóa mức trường/xoay vòng khóa cho bằng chứng kiểm toán. Danh sách và chi tiết trong Admin phải tránh để lộ bằng chứng thô trong thuộc tính HTML, URL hay access log. Thêm cờ tính năng và một thiết lập tắt khẩn cấp giúp ẩn toàn bộ các thao tác trong khi vẫn giữ nguyên các bản ghi và lịch sử kiểm toán.

### Kiểm thử và Bằng chứng (Tests and evidence)

Sử dụng các fixture theo vai trò trên hai phòng ban, các client phê duyệt/từ chối đồng thời, bản release/bản ghi cũ, actor bị thu hồi quyền, lỗi CSRF/origin, từ chối xuất dữ liệu và đối soát sau timeout khi claim. Bằng chứng trình duyệt bao gồm hàng đợi / chi tiết / bàn phím / trả lại focus, các trường ẩn danh và trạng thái `NEEDS_ATTENTION` ở 375/768/1440. Thu thập các mẫu sự kiện chứng minh dữ liệu đo lường UI không bao giờ là thẩm quyền quyết định trạng thái.

---

## Gói hoàn chỉnh chức năng (Function Completeness Packet)

### Danh mục chức năng (Function inventory)

| Chức năng | Personas | Kết quả độc lập / Điều kiện Hoàn tất | Bằng chứng tối thiểu |
|---|---|---|---|
| Hàng đợi / Chi tiết Quản trị | Administrator, Chief | Bản hiển thị đề xuất có phạm vi và được ẩn danh có thể điều hướng và kiểm toán được | 5 unit, 3 contract, 5 integration, 5 security, 3 recovery, 2 browser cases |
| Phê duyệt / Từ chối | Chief, Administrator | Đúng một thao tác nhận quyền/từ chối nguyên tử và kết quả sổ cái cuối cùng cho mỗi đề xuất | 6 unit, 4 contract, 7 integration, 6 security, 5 recovery, 3 browser cases |
| Đối soát (Reconciliation) | Administrator / Ops | Giải quyết tác động mơ hồ kèm bằng chứng mà không thử lại mù quáng | 5 unit, 3 contract, 5 integration, 6 security, 5 recovery, 2 browser cases |
| Kiểm soát Release / Index | Superoperator, Superuser | Chỉ các thao tác release/chỉ mục từ registry tĩnh mới khả dụng cho các actor được cấp phép | 5 unit, 3 contract, 5 integration, 6 security, 4 recovery, 2 browser cases |

### Mục tiêu & Kết quả cần đạt

- Kết quả: Chief và Admin có thể hiểu rõ diff đề xuất trong phạm vi phụ trách, bằng chứng, rủi ro, chính sách, người phê duyệt và kết quả cuối cùng mà không nhìn thấy các trường dữ liệu trái phép.
- Tiêu chí nghiệm thu: Phê duyệt/từ chối đồng thời chỉ có duy nhất một bên chiến thắng; từ chối không gây ra bất kỳ thao tác ghi domain nào; từ chối truy cập đối với actor cũ/bị thu hồi, lỗi CSRF, xuất dữ liệu và truy cập chéo phòng ban; sự mơ hồ chưa giải quyết được đưa vào hàng đợi đối soát kèm bằng chứng.
- Điều kiện Hoàn tất: Bằng chứng về vai trò/khả năng tiếp cận/trình duyệt và chính sách lưu trữ/lưu giữ pháp lý được phê duyệt đầy đủ.

### Backend API

- Các route Admin được định danh triển khai thao tác hàng đợi/chi tiết, phê duyệt, từ chối, đối soát và release/chỉ mục bằng UUID proposal/run và vỏ bọc dùng chung. `crm_site.admin_view` bảo vệ route, trong khi chính sách control-plane kiểm tra lại phạm vi quyền.
- Thao tác thay đổi yêu cầu CSRF/origin, tính bất biến lặp lại (idempotency) và revision đề xuất/release mong đợi. Khóa các dòng proposal/mục tiêu và thực hiện ghi audit/ledger/outbox trong cùng một transaction nguyên tử; các lượt click lặp lại trả về kết quả sổ cái đã lưu.
- Request body không được tự chỉ định người duyệt, actor, phòng ban, mức độ rủi ro hay thẩm quyền mục tiêu. Các trường nhạy cảm được hiển thị dựa trên quyền hạn hiện tại.

### Frontend & UI/UX

- Cấu trúc component: Điều hướng quản trị → Thanh bộ lọc → Bảng hàng đợi phân trang → Tiêu đề chi tiết → Khung hiển thị diff/bằng chứng → Thanh hành động phê duyệt → Dòng thời gian kiểm toán → Biểu mẫu đối soát.
- Các trạng thái: `loading` khi nạp hàng đợi/chi tiết; `empty` khi không có đề xuất phù hợp; `unavailable` khi tính năng/release bị tắt; `forbidden` khi vai trò/phạm vi bị từ chối; `stale` khi đề xuất/release đã bị thay đổi; `degraded` khi dispatcher/truy xuất không khả dụng; `success` hiển thị từ sổ cái cuối cùng; `ambiguous-error` mở giao diện đối soát, không có nút thử lại.
- Sử dụng văn bản kèm icon biểu thị rủi ro/trạng thái, nhãn đã ẩn danh, phê duyệt/từ chối bằng bàn phím, trả lại focus, `aria-live`, kích thước mục tiêu 44px và bố cục responsive 375/768/1440. Bản đề xuất tuyệt đối không bao giờ được hiển thị giống như kết quả đã được áp dụng thành công.

### Thiết kế AI Agent

- Không có năng lực suy luận mới. DTO sidecar hiện có chỉ được hiển thị sau khi đã được Django xác thực; registry loại bỏ hoàn toàn các công cụ governance/approval/admin/audit khỏi sidecar.
- Prompt/ngữ cảnh/thẩm quyền tiếp tục tuân thủ hợp đồng Phase 04; công tắc ngắt khẩn cấp ẩn các hành động mà không xóa bỏ bằng chứng.

### Cơ sở dữ liệu

- Tái sử dụng: `AgentRun`, `ActionProposal`, `PolicyDecision`, `ToolInvocation`, `AgentRelease`, `KnowledgeIndexRun`; thêm chỉ mục cho hàng đợi theo trạng thái/phạm vi/thời gian và bằng chứng người duyệt/người từ chối/nhận quyền bất biến. Không tạo bảng đề xuất trùng lặp.
- Seed fixtures cho vai trò/phạm vi/ẩn danh/thu hồi quyền/phê duyệt cạnh tranh và các ca kiểm thử lưu trữ/lưu giữ pháp lý.

### Ghi log & Khả năng quan sát (Observability)

- FE ghi log các sự kiện xem hàng đợi/chi tiết/bộ lọc/hành động/focus/error-boundary chỉ với các tham chiếu proposal/run. BE sở hữu các sự kiện từ chối hiển thị, claim, reject, reconcile, kết thúc và release/index. Agent không phát sự kiện thay đổi quản trị nào.
- Mọi bản ghi đều bao gồm tham chiếu actor/phạm vi, ID sự kiện/schema/release, correlation/causation/traceparent, mã lý do và phân loại ẩn danh; loại trừ bằng chứng thô khỏi metrics và access logs.

### Kế hoạch kiểm thử (Test Plan)

- Các bộ test độc lập khẳng định hiển thị hàng đợi thực tế, khóa khi claim, trạng thái audit/outbox, ẩn danh dữ liệu, CSRF/origin, mạo danh, release cũ, từ chối xuất dữ liệu, thu hồi vai trò/sở hữu và hành vi phím/focus trên trình duyệt. Số lượng tối thiểu theo bảng danh mục.
- Sử dụng `TransactionTestCase` cho phê duyệt đồng thời và timeout sau khi claim; kiểm thử trạng thái kết thúc UI đối chiếu trực tiếp với sổ cái, không kiểm tra trạng thái nút bấm giả lập.

### Khôi phục sự cố & Quay lui (Rollback & Recovery)

1. Ẩn các hành động/mục điều hướng quản trị và tắt cờ route.
2. Bảo toàn proposals/audit/ledger và duy trì sẵn sàng các quy trình nghiệp vụ Admin hiện có.
3. Đối soát các bản ghi đã claim hoặc bị mơ hồ dựa trên trạng thái CRM có thẩm quyền; tuyệt đối không xóa dữ liệu hay replay mù quáng.
4. Khôi phục con trỏ release/chỉ mục trước đó chỉ thông qua đường dẫn kiểm soát được cấp phép.

### Các câu hỏi mở & Điểm chưa xác định

- `[UNCERTAIN: Thời hạn lưu trữ, mã hóa khi lưu trữ/chủ sở hữu khóa và quy trình lưu giữ pháp lý chưa được định nghĩa]`: Bắt buộc giải quyết trước khi để lộ bằng chứng nhạy cảm.
- `[UNCERTAIN: URL namespace chính xác của Admin được suy ra từ settings]`: Sinh URL theo tên (named URLs), tuyệt đối không hard-code tiền tố bí mật hiện tại.
- `[CONFLICT: Các màn hình quản trị TARGET được quy định trong tài liệu, trong khi Django Admin hiện tại chưa có model hay route cho đề xuất agent]`: Không trình diễn dữ liệu quản trị mục tiêu cho đến khi migrations và projections của Phase 03 sẵn sàng.

### Ma trận hợp đồng chức năng (Function contract matrix)

| Chức năng | Yêu cầu / Câu lệnh (endpoint) | Schema phản hồi / Bằng chứng | Ranh giới thẩm quyền |
|---|---|---|---|
| Hàng đợi / Chi tiết | `[TARGET] GET /governance/proposals` và `GET /governance/proposals/{id}` | Bộ lọc truy vấn/phân trang; response là dữ liệu hiển thị đã ẩn danh + trạng thái/bằng chứng/release | Hiển thị theo phân quyền của Django; không nạp queryset thô vào template |
| Phê duyệt / Từ chối | `[TARGET] POST /governance/proposals/{id}/approve|reject` | Request gửi lý do/revision mong đợi/idempotency; response trả về kết quả sổ cái cuối cùng | Chính sách Chief/Admin đã xác thực; nhận quyền nguyên tử |
| Đối soát | `[TARGET] POST /governance/proposals/{id}/reconcile` | Tham chiếu bằng chứng/lý do/nghị quyết trạng thái; response là nghị quyết bất biến | Chính sách của người đối soát; không có thử lại mù quáng |
| Release / Chỉ mục | `[TARGET] POST /governance/releases/{id}/activate|revoke` | Phiên bản action/release tĩnh; response là trạng thái con trỏ release/chỉ mục | Chỉ Superoperator/Superuser; sidecar không thể gọi |

`[UNCERTAIN: URL namespace chính xác của governance và tên lệnh release/chỉ mục chưa có trong `webcrm/urls.py` hiện tại]`: Sử dụng các route được đặt tên và ghi nhận đầy đủ vào hợp đồng API trước khi kết nối giao diện.

### Tương thích với Hệ thống Quản trị Cốt lõi

Hệ thống quản trị bắt buộc phải tái sử dụng các cơ chế kiểm soát người dùng/nhóm/phòng ban hiện có và tính năng kiểm toán qua `LogEntry`. Việc vô hiệu hóa một người dùng phải bảo tồn lịch sử sở hữu và kiểm toán; đó không phải là một thao tác xóa dữ liệu của AI. Thao tác chuyển giao quyền sở hữu hàng loạt (mass-transfer) đối với Company/Contact tiếp tục là một hành động Admin rõ ràng với phân quyền và kiểm toán riêng biệt, không phải công cụ agent tổng quát. Các bài kiểm tra hiển thị Admin bao gồm phân công vai trò, phạm vi phòng ban, actor bị vô hiệu hóa, tra cứu lịch sử đối tượng và từ chối xuất dữ liệu.



---

<a id="source-plans-260926-multi-agent-crm-unified-execution-phase-06-spa-bff-readonly-md"></a>

## 📄 Phần Tài Liệu: `plans/260926-multi-agent-crm-unified-execution/phase-06-spa-bff-readonly.md`

---
phase: 6
title: "SPA và BFF Chỉ đọc cho Sales và Operator (Sales Operator SPA and BFF Read-Only)"
status: pending
priority: P1
effort: "8-12d"
dependencies: [5]
personas: [operator, sales, chief, task_employee, administrator]
release_gate: "không rò rỉ token/phạm vi dữ liệu, vượt qua kiểm tra cookie/CSRF production và bộ test trình duyệt responsive"
---

# Phase 06: SPA và BFF Chỉ đọc cho Sales và Operator (Sales Operator SPA and BFF Read-Only)

## Tổng quan (Overview)

Xây dựng ứng dụng Next.js chỉ đọc (read-only) cho hai không gian làm việc: "Công việc của tôi" (My Work) dành cho Sales và "Hộp thư đến" (Inbox) dành cho Operator. Django Admin tiếp tục là chốt chặn quản trị dự phòng (fallback); tuyệt đối không có trình duyệt nào gọi trực tiếp tới sidecar hoặc lưu giữ token API.

## Kết quả đạt được cho người dùng (User Outcome)

Sales xem được ngữ cảnh Deal và Request mà mình được cấp quyền; Operator xem được hàng đợi các Request đang chờ xử lý; cả hai đều có thể mở trực tiếp các bản ghi tương ứng trong giao diện Django Admin hiện có mà không phát sinh bất kỳ thao tác thay đổi dữ liệu nào.

---

## Tóm lược Gói thực thi Giai đoạn I (Stage I Execution Packet)
- **Kết quả đầu ra (Outcome):** Nhân viên nội bộ xem kết quả đọc, bản thảo và proposal trên giao diện đánh giá nội bộ; chưa kích hoạt external send.
- **Điều kiện tiên quyết (Prerequisite):** Phase 03–05 hoàn thành.
- **Ranh giới kiến trúc (Boundary):** Django kiểm tra lại quyền hạn actor và phạm vi đối tượng; dữ liệu sidecar chỉ dùng để hiển thị cho đến khi được duyệt qua đường dẫn chính thức.
- **Khối lượng công việc (Work):** Giao diện tối giản trên Admin/BFF theo dõi run status, evidence, citation, release, chính sách và audit cuối cùng; đánh giá chạy bóng (shadow evaluation) trên fixtures đã duyệt; chỉ ghi nhận human handoff.
- **Cổng nghiệm thu (Gate):** Test ACL và khử PII trên UI; reject không ghi DB; handoff khóa tính năng tự động xuất kết quả; hoàn tất xác minh trên trình duyệt và kiểm thử tắt chạy bóng thành công.
- **Cơ chế Rollback:** Vô hiệu hóa view/release mà không cần rollback dữ liệu nghiệp vụ CRM.

---

## Yêu cầu cốt lõi (Requirements)

- Danh tính và token của BFF chỉ tồn tại trên máy chủ (server-only); tuyệt đối không lưu trữ trong browser storage (localStorage/sessionStorage) hay trả về trong response mạng.
- Django nạp lại và xác thực quyền hạn của actor trên đối tượng trong mỗi request.
- Bề mặt trình duyệt môi trường production bắt buộc phải cấu hình bảo mật nghiêm ngặt cho Django session, CSRF, HTTPS và reverse-proxy.

## API và Tầng BFF (API and BFF)

| Hợp đồng | Mục đích |
| --- | --- |
| Trao đổi token BFF (Token exchange) | Token ngắn hạn chỉ lưu trên server |
| `GET /workspace/bootstrap` | Phạm vi quyền hạn, cờ tính năng, điều hướng |
| `GET /workspace/deals` | Tóm tắt các Deal thuộc sở hữu / đồng sở hữu |
| `GET /workspace/requests` | Danh sách các Request đang chờ xử lý trong phạm vi |
| `GET /workspace/{type}/{id}` | Ngữ cảnh đọc + liên kết sâu (deep link) tới Admin |

Token gắn kết các thông tin: issuer / audience / authorized-party, actor, phiên bản session, thời hạn hết hạn, nonce, thế hệ xoay vòng / thu hồi / ngắt khẩn cấp. Tuyệt đối không mở bất kỳ route thay đổi dữ liệu (mutation) nào trong phase này.

## Cơ sở dữ liệu (Database)

Bản ghi liên kết BFF mục tiêu: mã băm/ID token, actor, issuer/audience/azp, hạn dùng, nonce, phiên bản session và trạng thái thu hồi. Tuyệt đối không tạo thêm kho lưu trữ dữ liệu CRM trùng lặp.

## Sidecar

Vô hiệu hóa hoàn toàn đối với trình duyệt và BFF. Không có đề xuất hay thực thi công cụ nào. Huy hiệu tri thức (knowledge badge) phải đợi đến Phase 09.

## Giao diện & Trải nghiệm người dùng (UI/UX)

- Next.js App Router Server Components nạp dữ liệu qua BFF; Client Components phụ trách các bộ lọc và bảng điều khiển.
- Sales: Danh sách Deal, giai đoạn (stage), bước tiếp theo, người phụ trách, liên kết Admin, các trạng thái empty / loading / error.
- Operator: Danh sách Request đang chờ, nguồn/loại/trạng thái, chỉ cung cấp liên kết sang Admin.
- Responsive: 375px ẩn các cột phụ sau route chi tiết; 768px hiển thị chia đôi màn hình (split layout); 1024px+ hiển thị bàn làm việc cô đọng (dense workbench).
- Khả năng tiếp cận (A11y): Phân cấp tiêu đề (headings), liên kết bỏ qua (skip link), bảng ngữ nghĩa, chỉ báo focus rõ ràng, `role=alert`, trạng thái kết hợp văn bản + biểu tượng.

## Hợp đồng Sự kiện và Ghi log (Events and Logs)

`workspace_loaded`, `filter_changed`, `record_opened`, `admin_link_followed`, `bff_error_shown`, sự kiện trao đổi token và kết quả từ downstream. Lan truyền đầy đủ correlation / causation / trace chuẩn tắc; tuyệt đối không đưa token hay thông tin định danh cá nhân (PII) vào log đo lường UI.

## Kế hoạch kiểm thử (Test Plan)

- Unit: Xác thực issuer/audience/azp/session/nonce/xoay vòng/thu hồi của token, bộ ánh xạ response, các trạng thái UI.
- Contract: Kiểm tra tính tương thích phiên bản DTO/schema giữa BFF ↔ Django.
- Integration: Kết quả Deal/Request có phạm vi chuẩn xác và công tắc ngắt khẩn cấp theo audience.
- Security: Xác thực origin/CSRF, giả mạo actor/bản ghi, phát lại token, đăng xuất/thu hồi quyền.
- Recovery: Sự cố mất kết nối BFF/Django, phản hồi một phần, chỉ cho phép retry an toàn với phương thức GET.
- Browser E2E: Không để lộ token, kiểm tra liên kết sâu Admin, kiểm tra hiển thị trên 375/768/1440, điều hướng bằng bàn phím.

## Tiêu chí Release (Release Gate)

Thiết lập `DEBUG=False`, bảo mật secret, bật HTTPS, cấu hình trusted host/proxy, bảo mật session/CSRF cookies, không rò rỉ phạm vi dữ liệu hay lộ token và kiểm tra thu hồi qua kill-switch thành công.

## Phương án Quay lui (Rollback)

Thu hồi liên kết audience của BFF, sau đó tắt route/proxy của SPA. Không cần quay lui dữ liệu nghiệp vụ.

---

## Chi tiết gói thực thi (Detailed Execution Packet)

### Quyết định Khởi tạo dự án (Bootstrap decision)

Hiện tại trong repository chưa có `package.json`, ứng dụng Next.js hay BFF. Trước khi bắt tay vào code, phải lựa chọn và ghi nhận vị trí đặt SPA (khuyến nghị: thư mục `frontend/` như một package Next.js App Router độc lập), phiên bản Node/package-manager, lockfile, đầu ra build, đường dẫn reverse-proxy và các câu lệnh CI/trình duyệt. Tuyệt đối không tạo frontend thứ hai bên trong template của Django. Giữ nguyên Admin hiện có làm phương án dự phòng cho đến khi package mới vượt qua release gate.

### Luồng Xử lý Yêu cầu của BFF (BFF request flow)

Trình duyệt chỉ nhận các cookie session và CSRF dạng same-site. Một Server Component hoặc Route Handler sẽ đổi session Django lấy một liên kết BFF ngắn hạn, chỉ lưu trữ mã băm/tham chiếu token ở phía server, gọi các endpoint đọc có phạm vi của Django và ánh xạ kết quả sang DTO giao diện. Suy luận lại phạm vi quyền actor/đối tượng trong từng request; phiên bản liên kết/session cũ sẽ trả về `401/SESSION_REVOKED`, không bao giờ trả về dữ liệu trong bộ nhớ cache. Các lệnh GET có thể retry an toàn; không có endpoint ghi nào được ủy quyền trong phase này.

### Hợp đồng Đọc dữ liệu (Read contracts)

`workspace/bootstrap` trả về loại dashboard, các cờ năng lực, nhãn phạm vi đã bản địa hóa, điều hướng và các trạng thái release/unavailable. `deals` chỉ trả về các Deal thuộc sở hữu hoặc đồng sở hữu có phạm vi phía server kèm theo metadata giai đoạn, các trường bước tiếp theo, loại tiền tệ và URL Admin được cấp phép. `requests` trả về các Request đang chờ trong phạm vi kèm nguồn/loại/trạng thái và URL Admin được cấp phép. Phản hồi chi tiết bao gồm mốc thời gian dữ liệu và trạng thái rõ ràng: `empty`, `unavailable`, `forbidden` hoặc `error`. Không có phản hồi nào chứa token truy cập hay các bản ghi không liên quan.

### Quy chuẩn Hiện thực Giao diện (UI implementation rules)

Tái sử dụng các design token và quy ước đa ngôn ngữ (i18n) hiện có của Admin/dashboard; thay thế bản prototype dashboard có số liệu KPI/pipeline hard-code chưa commit bằng các giá trị lấy từ API hoặc trạng thái `unavailable` trước khi tuyên bố sẵn sàng cho production. Triển khai Không gian làm việc Sales, Hộp thư đến Operator, khung tải (skeleton), trạng thái rỗng, trạng thái lỗi server, huy hiệu phạm vi, nút đặt lại bộ lọc, liên kết sâu Admin và bố cục chuyển từ bảng sang dạng thẻ trên mobile. Sử dụng tiêu đề/bảng ngữ nghĩa, liên kết bỏ qua, kiểu dáng focus-visible, vùng thông báo trạng thái/lỗi `aria-live` và các bộ lọc thao tác được bằng bàn phím. Ở kích thước 375px, ẩn các cột phụ sau route chi tiết; ở 768px dùng bố cục chia đôi; ở 1440px giới hạn độ rộng nội dung.

### Bằng chứng Bảo mật và Trình duyệt (Security & browser evidence)

Chạy `manage.py check --deploy` với các thiết lập HTTPS/proxy/cookie chuẩn production, kiểm tra CSRF origin, cookie bảo mật, trusted hosts và thu hồi qua kill-switch. Các bài kiểm tra trình duyệt khẳng định: không có token trong localStorage/sessionStorage, DOM, thân phản hồi mạng hay URL; các URL truy cập chéo phòng ban hoặc bản ghi giả mạo đều nhận kết quả từ chối; các liên kết dự phòng Admin bảo tồn đúng hành vi phân quyền hiện hữu. Bổ sung bộ chạy test unit/contract frontend và cấu hình Playwright vì hiện codebase chưa có.

---

## Gói hoàn chỉnh chức năng (Function Completeness Packet)

### Danh mục chức năng (Function inventory)

| Chức năng | Personas | Kết quả độc lập / Điều kiện Hoàn tất | Bằng chứng tối thiểu |
|---|---|---|---|
| BFF bootstrap / trao đổi token | Administrator, Operator, Sales, Chief, Task Employee | Session same-site ánh xạ sang liên kết server ngắn hạn mà không để lộ token ra trình duyệt | 6 unit, 4 contract, 6 integration, 7 security, 4 recovery, 3 browser cases |
| Mô hình đọc Sales My Work | Sales | Danh sách/chi tiết Deal thuộc sở hữu/đồng sở hữu theo phạm vi server kèm liên kết Admin có quyền | 5 unit, 3 contract, 5 integration, 6 security, 3 recovery, 3 browser cases |
| Mô hình đọc Operator Inbox | Operator | Hàng đợi/chi tiết Request đang chờ theo phạm vi phòng ban, không có nút bấm thay đổi dữ liệu | 5 unit, 3 contract, 5 integration, 6 security, 3 recovery, 3 browser cases |
| Điều hướng Dashboard / Deep link | Toàn bộ các persona đã xác thực | Điều hướng suy luận từ `available_apps`; các liên kết sâu bị cấm tiếp tục bị từ chối | 5 unit, 3 contract, 5 integration, 6 security, 3 recovery, 3 browser cases |

### Mục tiêu & Kết quả cần đạt

- Kết quả: Sales và Operator có thể hoàn thành tác vụ phân loại công việc hàng ngày ở chế độ chỉ đọc mà không bị rò rỉ phạm vi dữ liệu, trong khi Admin vẫn là phương án dự phòng hoạt động đầy đủ.
- Tiêu chí nghiệm thu: Chỉ các bản ghi được cấp phép mới hiển thị; URL giả mạo actor/bản ghi bị từ chối; không có token xuất hiện trong storage trình duyệt hay payload mạng; mọi trạng thái rỗng/không khả dụng đều trung thực và không xuất xưởng bất kỳ chỉ số KPI hard-code nào.
- Điều kiện Hoàn tất: Gói frontend, lockfile, fixture hợp đồng BFF, route triển khai và bằng chứng kiểm thử trình duyệt đều tồn tại; bản prototype dashboard chưa commit được thay thế hoặc vô hiệu hóa.

### Backend API

- BFF phía server cung cấp `GET /workspace/bootstrap`, `GET /workspace/deals`, `GET /workspace/requests`, `GET /workspace/{type}/{id}` qua hợp đồng same-site có phiên bản. Django suy luận lại quyền actor/đối tượng trong từng lần gọi.
- Việc trao đổi token gắn kết issuer/audience/azp, actor, phiên bản session, thời hạn, nonce và thế hệ thu hồi. Các lệnh gọi đọc có thể thử lại an toàn; không có proxy thay đổi dữ liệu nào trong phase này.
- Phản hồi sử dụng vỏ bọc chung kèm nhãn phạm vi, mốc thời gian dữ liệu, phân trang và trạng thái rõ ràng. Các lỗi `AUTH_REQUIRED`, `FORBIDDEN_SCOPE`, `STALE_REVISION` và `PROVIDER_UNAVAILABLE` được ánh xạ mà không để lộ bản ghi.

### Frontend & UI/UX

- Phân cấp route: `/workspace` bootstrap → `/workspace/sales` My Work → `/workspace/operator` Inbox → `/workspace/.../detail`; Server Components nạp dữ liệu qua BFF và Client Components quản lý bộ lọc/bảng điều khiển.
- Các trạng thái bắt buộc cho từng route: `loading` dạng skeleton; `empty` khi được cấp phép nhưng có 0 bản ghi; `unavailable` khi module mục tiêu chưa release; `forbidden` khi bị từ chối vai trò/đối tượng; `stale` khi không khớp session/revision; `degraded` khi BFF/Django bị sự cố một phần; `success` dữ liệu có phạm vi kèm timestamp; `ambiguous-error` kết quả GET không rõ ràng kèm khả năng tải lại an toàn, tuyệt đối không retry thay đổi dữ liệu.
- Sử dụng phân cấp component cho tiêu đề / bộ lọc / bảng / chi tiết / bằng chứng / liên kết admin, bảng ngữ nghĩa, skip link, chỉ báo focus, `aria-live`, nút bấm 44px và bố cục 375/768/1440. Tương tác AI chưa khả dụng cho đến các phase sau; không hiển thị thẻ hành động AI giả tạo.

### Thiết kế AI Agent

- Vai trò agent: Không có trong trình duyệt/BFF. Các route sidecar bị tắt; huy hiệu tri thức tiếp tục ở trạng thái `unavailable` cho đến Phase 09.
- BFF không có cơ chế chèn prompt/ngữ cảnh và không có registry công cụ. Công tắc ngắt khẩn cấp của nó sẽ thu hồi các liên kết audience; nó tuyệt đối không lưu dữ liệu CRM như một cache trùng lặp.

### Cơ sở dữ liệu

- Chỉ thêm metadata liên kết/session của BFF: mã băm/tham chiếu token, actor, issuer/audience/azp, thời hạn, nonce, phiên bản session và trạng thái thu hồi, có chỉ mục trên actor/expiry/revocation. Tuyệt đối không nhân bản các dòng Deal/Request.
- Seed fixtures hợp đồng frontend cho từng vai trò, hai phòng ban, owner/co-owner, Request chờ/không chờ và chi tiết bị cấm. Không thêm bất kỳ cột nghiệp vụ mới nào.

### Ghi log & Khả năng quan sát (Observability)

- FE ghi log route đã nạp, bộ lọc thay đổi, bản ghi được mở, liên kết Admin được theo dõi và chuyển đổi trạng thái/error-boundary chỉ kèm correlation ID theo phạm vi actor. BE ghi log trao đổi token, kết quả phân giải phạm vi và trạng thái downstream; token và PII tuyệt đối không bao giờ được ghi log. Log của agent không có hoặc bị tắt.
- Bao gồm các ID schema/release, traceparent/causation/correlation và mã trạng thái/lỗi an toàn trong cả log của BFF và Django.

### Kế hoạch kiểm thử (Test Plan)

- Các bộ test unit/contract độc lập của frontend kết hợp với các bài test integration/security/recovery của Django và test trình duyệt; số lượng tối thiểu theo bảng danh mục. Khẳng định trên thực tế mạng/storage không có token, kiểm tra kết quả truy vấn phạm vi và phản hồi liên kết sâu Admin.
- Sử dụng client có kiểm tra CSRF và fixtures thu hồi/phiên bản session; kiểm thử khôi phục bao gồm mất kết nối BFF/Django, phản hồi một phần và retry an toàn với lệnh GET.

### Khôi phục sự cố & Quay lui (Rollback & Recovery)

1. Thu hồi các liên kết audience / phiên bản session của BFF.
2. Tắt route/proxy của SPA và quay trở lại trang chủ Admin hiện có.
3. Chỉ dọn dẹp metadata/cache có phạm vi của BFF; không cần quay lui dữ liệu CRM.
4. Bảo tồn dữ liệu đo lường trình duyệt/lỗi mà không lưu giữ token hay thông tin khách hàng.

### Các câu hỏi mở & Điểm chưa xác định

- `[UNCERTAIN: Chưa có framework frontend / trình quản lý gói và đường dẫn triển khai]`: Lựa chọn một giải pháp trong biên bản quyết định kiến trúc (ADR) trước khi tạo thư mục `frontend/`.
- `[CONFLICT: Bản prototype dashboard hiện tại hiển thị các chỉ số hard-code trong khi tài liệu yêu cầu dữ liệu thực tế có phạm vi]`: Vô hiệu hóa hoặc thay thế bản prototype trước khi nghiệm thu Phase 06 Hoàn tất.

### Ma trận hợp đồng chức năng (Function contract matrix)

| Chức năng | Yêu cầu / Câu lệnh (endpoint) | Schema phản hồi / Bằng chứng | Ranh giới thẩm quyền |
|---|---|---|---|
| BFF bootstrap / token | `[TARGET] GET /workspace/bootstrap` kèm trao đổi token chỉ ở server | Phản hồi: loại dashboard/năng lực/điều hướng/phạm vi/trạng thái; không có token ở trình duyệt | Session server → liên kết BFF; Django kiểm tra lại actor |
| Sales My Work | `[TARGET] GET /workspace/deals?cursor=&filter=` / chi tiết | Phản hồi: tóm tắt Deal có phạm vi/chi tiết/liên kết Admin/timestamp dữ liệu | Phạm vi owner/co-owner + phòng ban từ Django |
| Operator Inbox | `[TARGET] GET /workspace/requests?cursor=&filter=` / chi tiết | Phản hồi: tóm tắt Request chờ có phạm vi/chi tiết/liên kết Admin | Quyền phòng ban/model của Operator; không có quyền ghi |
| Deep link / Điều hướng | `[TARGET] GET /workspace/{type}/{id}` | Phản hồi route được cấp quyền hoặc `FORBIDDEN_SCOPE`; không cấp quyền qua liên kết ẩn | Django Admin vẫn là chốt kiểm tra quyền cuối cùng |

### Tương thích với Dashboard và Tính năng Tìm kiếm Hiện có

Lớp vỏ chỉ đọc (read-only shell) phải bảo tồn `available_apps`, thứ tự ưu tiên vai trò, tìm kiếm theo ID (`ID1234`), tìm kiếm ticket (`ticket:<ticket>`), các bộ đếm, lọc/sắp xếp, trợ giúp/tooltips, nhắc việc và các liên kết sâu Admin. Các thẻ trên dashboard được suy luận từ server và có thể hiển thị trạng thái `empty` hoặc `unavailable`; các số liệu mẫu trong tài liệu không phải là fixture production. Các liên kết Chat nội bộ và nhắc việc tiếp tục ở chế độ chỉ đọc cho đến khi gói thay đổi dữ liệu của riêng chúng được phê duyệt.



---

<a id="source-plans-260926-multi-agent-crm-unified-execution-phase-07-knowledge-foundation-md"></a>

## 📄 Phần Tài Liệu: `plans/260926-multi-agent-crm-unified-execution/phase-07-knowledge-foundation.md`

---
phase: 7
title: "Nền tảng Tri thức và Truy xuất Cục bộ Phân tầng (Knowledge Foundation and Staged Local Retrieval)"
status: pending
priority: P2
effort: "5-7d"
dependencies: [4]
personas: [administrator, operator, sales, chief]
release_gate: "độ sai lệch ACL/trích dẫn bằng 0 và chính xác một con trỏ hoạt động duy nhất cho mỗi phạm vi"
---

# Phase 07: Nền tảng Tri thức và Truy xuất Cục bộ Phân tầng (Knowledge Foundation and Staged Local Retrieval)

## Tổng quan (Overview)

Xây dựng hệ thống GraphRAG-lite cục bộ có lọc danh sách kiểm soát quyền truy cập (ACL) từ các nguồn dữ liệu `Paragraph` và `Product` đã được phê duyệt. Riêng phase này nắm giữ toàn quyền về schema chỉ mục, cơ chế chuyển tiếp con trỏ (promotion), thẩm quyền trích dẫn và phương án quay lui.

## Kết quả đạt được cho người dùng (User Outcome)

Chưa mở giao diện làm việc hàng ngày cho nhân viên; Admin có thể kiểm soát và quản trị trạng thái của chỉ mục. Người dùng về sau sẽ nhận được câu trả lời kèm trích dẫn nguồn hoặc thông báo không có câu trả lời, tuyệt đối không bao giờ nhận được dữ liệu riêng tư toàn cục hoặc dữ liệu chưa được cấp quyền.

---

## Tóm lược Gói thực thi Giai đoạn I (Stage I Execution Packet)
- **Kết quả đầu ra (Outcome):** Truy xuất cục bộ có bộ lọc ACL trên nguồn dữ liệu hợp lệ help.Paragraph và crm.Product, đảm bảo có trích dẫn nguồn và tuân thủ fail-closed.
- **Điều kiện tiên quyết (Prerequisite):** Phase 01, 03, 04 hoàn thành.
- **Ranh giới kiến trúc (Boundary):** Global denylist tuyệt đối loại trừ Deal, Payment, Contact, private email/chat, VoIP transcripts và audit thô. Django áp dụng ACL trước khi xếp hạng vector; sidecar chỉ nhận DTO evidence an toàn.
- **Khối lượng công việc (Work):** Lập manifest → Chunk/hash → Đưa entity/relation vào staging → Tạo embeddings → Kiểm định staging gate → Thăng cấp con trỏ active-pointer nguyên tử bằng CAS; hỗ trợ duyệt quan hệ 1–2 hop; tái thẩm định revision nguồn và access label khi trả lời; phát invalidation event ngay khi quyền hiển thị hoặc revision đổi.
- **Cổng nghiệm thu (Gate):** Test chặn ACL, loại trừ 100% draft/unverified, bảo đảm citation integrity, thu hồi nguồn tức thì, chống xung đột active pointer race, rollback chỉ mục và golden retrieval test pass.
- **Cơ chế Rollback:** Trỏ scope quay lại phiên bản chỉ mục hợp lệ trước đó; không xóa run evidence cũ.

---

## Yêu cầu cốt lõi (Requirements)

- Chỉ áp dụng truy xuất cục bộ (local retrieval) kết hợp duyệt đồ thị từ 1 đến 2 bước (1–2 hop traversal); không dùng Global / Leiden / DRIFT.
- Lọc quyền truy cập (ACL) trước khi xếp hạng (ranking); tái xác thực trích dẫn nguồn ngay sau khi truy xuất.
- Duy trì chính xác duy nhất một con trỏ (pointer) hoạt động cho mỗi phạm vi, áp dụng cơ chế khóa dòng có điều kiện khi chuyển tiếp (promote) hoặc quay lui (rollback).

## Cơ sở dữ liệu và Chỉ mục (Database and Index)

- Lưu trữ chunks/entities/relations trên PostgreSQL/pgvector kèm theo model nguồn / ID / revision / mã băm / nhãn truy cập / lượt chạy chỉ mục.
- Ghim cố định nhà cung cấp embedding / model / số chiều vector (dimension) / chuẩn hóa / độ đo khoảng cách (distance metric).
- Mọi thay đổi về model / số chiều / độ đo khoảng cách bắt buộc phải tạo phiên bản và đánh chỉ mục lại toàn bộ (full reindex).
- Chỉ nạp các bản sửa đổi `Paragraph` hợp lệ về nhóm / ngôn ngữ / không phải bản nháp (`draft=False`) / đã xác minh (`verification_required=False`) và phạm vi `Product` được cấp quyền.

## API và Agent

Service truy xuất nội bộ chỉ trả về các bằng chứng đã được cấp quyền; sidecar chỉ nhận được DTO bằng chứng này chứ không có quyền truy cập trực tiếp vào cơ sở dữ liệu. Nguồn tài liệu bị thiếu, cũ hoặc bị thu hồi quyền sẽ tạo ra kết quả từ chối trả lời (no-answer).

## Giao diện & Trải nghiệm người dùng (UI/UX)

Chỉ có giao diện chỉ đọc cho Admin để xem các lượt chạy chỉ mục / trạng thái con trỏ, kết quả xác thực và hành động quay lui dành riêng cho việc quản trị release/chỉ mục có thẩm quyền.

## Hợp đồng Sự kiện và Ghi log (Event and Log Contract)

- **Admin UI:** Xem lượt chạy chỉ mục, mở xác thực phân tầng, yêu cầu chuyển tiếp/quay lui; chỉ ghi nhận đo lường truy cập UI, tuyệt đối không ghi nội dung văn bản nguồn.
- **Django / Index Worker:** Là bên phát giao dịch và chủ sở hữu duy nhất đối với tính hợp lệ của nguồn, tạo chỉ mục phân tầng, xác thực, chuyển tiếp/quay lui, tái kiểm tra trích dẫn và từ chối ACL; chỉ bên sở hữu này mới có quyền ghi trạng thái chỉ mục, audit và outbox.
- **AI / Sidecar:** Chỉ trả về các quan sát provider/DTO không có thẩm quyền, trạng thái suy giảm chất lượng và phân loại ẩn danh; không thể ghi trạng thái chỉ mục, con trỏ hay audit. Chỉ chứa tham chiếu/mã băm nguồn, không chứa văn bản nguồn.

Tất cả các bên phát sự kiện đều lan truyền đầy đủ correlation / causation / trace chuẩn tắc.

## Kế hoạch kiểm thử (Test Plan)

- Unit: Tính hợp lệ của nguồn, schema trích dẫn, định dạng phản hồi không có câu trả lời (no-answer).
- Integration: Lọc ACL trước khi xếp hạng, lọc nhóm/ngôn ngữ/bản nháp/xác minh, thu hồi nguồn tài liệu, suy giảm dịch vụ của provider, chuyển tiếp/quay lui đồng thời với cơ chế khóa dòng.
- Migration: Đánh chỉ mục lại khi đổi model/số chiều vector và tính duy nhất của con trỏ theo phạm vi.
- Security: Tuyệt đối không để lộ dữ liệu Deal / Payment / Contact / email riêng tư / tin nhắn chat vào kho ngữ liệu toàn cục.
- Eval: Các bộ fixture chuẩn (golden fixtures) có phiên bản kèm theo bản sửa đổi nguồn / actor được cấp quyền / ID trích dẫn.

## Tiêu chí Release (Release Gate)

Mức dung sai sai lệch giữa ACL và trích dẫn bằng 0; tầng chỉ mục bị lỗi tuyệt đối không được đưa vào phục vụ; các thao tác chuyển tiếp đồng thời chỉ tạo ra duy nhất một con trỏ hoạt động cho mỗi phạm vi.

## Phương án Quay lui (Rollback)

Quay lui con trỏ phạm vi có điều kiện; bảo tồn nguyên vẹn các bằng chứng chỉ mục bất biến.

---

## Chi tiết gói thực thi (Detailed Execution Packet)

### Tính hợp lệ của nguồn và Lược đồ dữ liệu (Source eligibility & schema)

Hiện thực adapter nguồn rõ ràng cho `help.Paragraph` (khả năng hiển thị theo nhóm, ngôn ngữ, cờ `draft`, cờ `verification_required`) và `crm.Product` (phạm vi theo phòng ban/cơ sở). Tuyệt đối không suy luận trạng thái phát hành từ template hay cờ giao diện. Một bản kê khai phân tầng (staged manifest) ghi nhận model nguồn / pk / revision / mã băm nội dung / nhãn truy cập, mốc thời gian trích xuất, phạm vi và lý do loại trừ. Toàn bộ nội dung Deal, Payment, Contact, email riêng tư, chat, bản ghi âm cuộc gọi và log kiểm toán thô đều bị đưa vào danh sách đen (denylist), cấm nạp vào kho ngữ liệu toàn cục.

Tạo migrations cho các lượt chạy chỉ mục có phạm vi, ảnh chụp/chunk nguồn, entities/relations và đúng một dòng con trỏ hoạt động cho mỗi phạm vi. Lưu trữ thông tin nhà cung cấp embedding / model / số chiều / chuẩn hóa / độ đo khoảng cách và schema trích xuất trên từng lượt chạy; việc thay đổi bất kỳ chỉ số nào đều phải kích hoạt reindex toàn bộ, không cập nhật tại chỗ. pgvector tiếp tục bị vô hiệu hóa cho đến khi bằng chứng PostgreSQL ở Phase 01 được thông qua.

### Xây dựng, Xác thực và Chuyển tiếp (Build, validate & promote)

Index worker tải bản kê khai, tạo một lượt chạy thử nghiệm (staging run), phân đoạn văn bản đã duyệt (chunking), tạo embedding qua provider đã cấu hình, xác thực số chiều/số lượng/schema vector, chạy các fixture kiểm thử truy xuất chuẩn (golden retrieval) và từ chối ACL, sau đó xuất báo cáo. Thao tác chuyển tiếp (promotion) sẽ khóa con trỏ phạm vi và tăng phiên bản có điều kiện, đảm bảo các lệnh chuyển tiếp đồng thời chỉ chọn ra một bên duy nhất. Thao tác quay lui chỉ hoán đổi con trỏ và giữ lại các bằng chứng cũ/lỗi. Một lượt chạy bị lỗi hoặc bị thu hồi tuyệt đối không bao giờ được phép truy vấn.

### Hợp đồng Truy xuất dữ liệu (Retrieval contract)

Một service truy xuất của Django nhận actor, phạm vi, câu truy vấn, ngôn ngữ và ngữ cảnh bản ghi tùy chọn. Service này thực hiện lọc nhãn truy cập trước khi xếp hạng vector, giới hạn số lượng ứng viên và số bước duyệt đồ thị trong khoảng 1–2 hop, kiểm tra lại bản sửa đổi nguồn và quyền truy cập sau khi xếp hạng, sau đó trả về danh sách ID trích dẫn, model/pk/revision/mã băm của nguồn, lượt chạy chỉ mục, đường dẫn đồ thị và đoạn trích dẫn an toàn. Bằng chứng bị thiếu, cũ hoặc bị thu hồi sẽ trả về kết quả không có câu trả lời hoặc đề xuất bàn giao nhân sự (handoff). Sidecar chỉ nhận DTO bằng chứng này, tuyệt đối không có handle kết nối cơ sở dữ liệu.

### Kiểm thử và Bằng chứng Vận hành (Tests & operating evidence)

Kiểm thử việc loại trừ theo nhóm paragraph / ngôn ngữ / bản nháp / xác minh, phạm vi phòng ban của Product, vô hiệu hóa khi nguồn bị sửa đổi/thu hồi, từ chối chéo phạm vi trước khi xếp hạng, migration model/số chiều vector, tính duy nhất của con trỏ khi chạy đồng thời và độ trễ/chất lượng truy xuất chuẩn trong môi trường được khai báo. Các bài kiểm thử giao diện Admin bao gồm lượt chạy thử nghiệm, thất bại xác thực, chuyển tiếp và quay lui mà không có văn bản nguồn trong dữ liệu đo lường.

---

## Gói hoàn chỉnh chức năng (Function Completeness Packet)

### Danh mục chức năng (Function inventory)

| Chức năng | Personas | Kết quả độc lập / Điều kiện Hoàn tất | Bằng chứng tối thiểu |
|---|---|---|---|
| Tính hợp lệ của nguồn / Kê khai | Administrator, Chief | Chỉ các bản sửa đổi Paragraph/Product đã duyệt mới được đưa vào bản kê khai có phạm vi | 6 unit, 3 contract, 5 integration, 6 security, 3 recovery cases |
| Tạo / xác thực chỉ mục phân tầng | Administrator | Lượt chạy thử nghiệm xác thực schema/số lượng/vector/golden/ACL trước khi phục vụ | 6 unit, 4 contract, 6 integration, 6 security, 5 recovery cases |
| Chuyển tiếp / quay lui con trỏ | Administrator | Chính xác một con trỏ hoạt động cho mỗi phạm vi; quay lui vẫn bảo tồn bằng chứng | 6 unit, 3 contract, 7 integration, 6 security, 6 recovery cases |
| Truy xuất / trích dẫn được cấp phép | Sales, Operator, Chief | Lọc ACL trước khi xếp hạng và tái kiểm tra sau xếp hạng trả về bằng chứng hoặc từ chối trả lời | 6 unit, 4 contract, 7 integration, 7 security, 5 recovery cases |

### Mục tiêu & Kết quả cần đạt

- Kết quả: Một actor được cấp quyền có thể truy xuất câu trả lời cục bộ kèm trích dẫn từ một lượt chạy chỉ mục đã được duyệt, và các nguồn bị thu hồi / cũ / không có quyền tuyệt đối không bao giờ được trả về.
- Tiêu chí nghiệm thu: Kê khai nguồn, từ chối ACL, metadata vector, truy xuất mẫu chuẩn và kiểm tra con trỏ duy nhất đều vượt qua; tầng thử nghiệm bị lỗi không thể đưa vào phục vụ.
- Điều kiện Hoàn tất: Migration PostgreSQL/pgvector được chấp thuận, bằng chứng chỉ mục mang tính bất biến và Phase 09 có thể sử dụng DTO truy xuất mà không cần sở hữu trạng thái chỉ mục.

### Backend API

- API nội bộ cung cấp các thao tác manifest / build / status / promotion / rollback và truy xuất có phạm vi; các route công khai chưa được bật cho đến khi có chính sách admin. Yêu cầu truy xuất bao gồm phạm vi suy luận từ actor, ngôn ngữ, câu truy vấn và ngữ cảnh tùy chọn; phản hồi bao gồm danh sách ID trích dẫn, revision/mã băm nguồn, lượt chạy chỉ mục và đường dẫn đồ thị.
- ACL được áp dụng trước khi xếp hạng và được xác thực lại sau khi xếp hạng; chuyển tiếp con trỏ thực hiện khóa phạm vi/phiên bản; các mã lỗi `STALE_REVISION`, `FORBIDDEN_SCOPE`, `PROVIDER_UNAVAILABLE` và `NEEDS_ATTENTION` có kiểu định danh rõ ràng.

### Frontend & UI/UX

- Phân cấp giao diện Admin: Các lượt chạy chỉ mục → Xác thực phân tầng → Lịch sử con trỏ → Xác nhận chuyển tiếp/quay lui. Giao diện câu trả lời cho nhân viên thuộc Phase 09, do đó phase này chỉ hiển thị quản trị.
- Các trạng thái: `loading` khi đang chạy/thăm dò; `empty` khi chưa có bản kê khai; `unavailable` khi pgvector/provider/chỉ mục chưa phát hành; `forbidden` đối với actor không có quyền quản trị; `stale` khi revision nguồn/con trỏ bị đổi; `degraded` khi có sự cố embedding/truy xuất; `success` con trỏ/bằng chứng đã được chấp thuận; `ambiguous-error` trạng thái commit chuyển tiếp/quay lui chưa rõ ràng và được chuyển sang đối soát.
- Bảng hiển thị lý do xác thực và số lượng, không hiển thị văn bản nguồn; áp dụng phím tắt, focus, ARIA và hiển thị tốt trên 375/768/1440.

### Thiết kế AI Agent

- Vai trò agent: Năng lực truy xuất/trích dẫn chỉ trả về bằng chứng. Sidecar nhận DTO bằng chứng đã cấp phép, không bao giờ truy vấn trực tiếp chỉ mục hay thay đổi con trỏ.
- Registry công cụ chỉ có thao tác truy xuất/đọc; prompt quy định trích dẫn là dữ liệu không tin cậy, ACL nguồn là thẩm quyền tối cao và thiếu bằng chứng đồng nghĩa với việc không trả lời. Giới hạn số lượng ứng viên / 1–2 hop, có công tắc ngắt khẩn cấp và không có thao tác toàn cục / Leiden / DRIFT.

### Cơ sở dữ liệu

- Thêm các bảng: lượt chạy chỉ mục có phạm vi, ảnh chụp/chunk nguồn, entity/relation, metadata embedding và con trỏ hoạt động kèm theo khóa ngoại, ràng buộc duy nhất `(scope, pointer)`, revision/mã băm nguồn và kiểm tra model/số chiều vector. Mọi thay đổi model/số chiều/độ đo đều yêu cầu migration tạo lượt chạy mới toàn diện.
- Seed fixtures cho: nhóm paragraph/ngôn ngữ/bản nháp/xác minh, phòng ban của Product, nguồn bị thu hồi/cũ, con trỏ hai phạm vi và các truy vấn chuẩn. Không tạo các dòng corpus chứa Deal/Payment/Contact hay liên lạc riêng tư.

### Ghi log & Khả năng quan sát (Observability)

- FE ghi log các lượt xem và chuyển trạng thái của run / status / validation / promotion / rollback chỉ với các ID run/pointer. BE/index worker ghi log tính hợp lệ, quá trình build, xác thực, khóa con trỏ, chuyển tiếp/quay lui và từ chối ACL. Agent chỉ ghi log tham chiếu provider/DTO/index, không bao giờ ghi văn bản nguồn.
- Bao gồm các ID của event/schema/release/index-run/correlation/causation/trace, mã băm nguồn và phân loại ẩn danh; metrics không chứa đoạn trích dẫn hay PII.

### Kế hoạch kiểm thử (Test Plan)

- Các bộ test độc lập cho nguồn, chỉ mục, con trỏ và truy xuất; số lượng tối thiểu theo bảng danh mục. `TransactionTestCase` chứng minh việc chuyển tiếp/quay lui đồng thời chỉ giữ lại đúng một con trỏ hoạt động. Kiểm thử bảo mật khẳng định lọc ACL trước khi xếp hạng, thu hồi nguồn, chéo phạm vi, prompt injection và loại trừ nguồn trong danh sách đen.
- Kiểm thử khôi phục bao gồm: lỗi embedding, khởi động lại worker, bản kê khai cũ, timeout con trỏ và suy giảm dịch vụ provider mà không phục vụ lượt chạy bị lỗi.

### Khôi phục sự cố & Quay lui (Rollback & Recovery)

1. Dừng index worker và các truy vấn cho phạm vi bị ảnh hưởng.
2. Hoán đổi về con trỏ đã được xác minh gần nhất bằng khóa dòng có điều kiện; tuyệt đối không xóa bằng chứng cũ/lỗi.
3. Thu hồi route của provider/chỉ mục và đánh dấu truy xuất bị ảnh hưởng là không trả lời cho đến khi xác thực thành công.
4. Bảo tồn các bản kê khai nguồn và mã băm để phục vụ kiểm toán; tái tạo trong một lượt chạy mới.

### Các câu hỏi mở & Điểm chưa xác định

- `[UNCERTAIN: Chưa lựa chọn nhà cung cấp embedding, model, số chiều, thời hạn lưu trữ và ngân sách chi phí]`: Phải ghim cố định trong một bản release chỉ mục trước khi nạp dữ liệu nhạy cảm.
- `[CONFLICT: Tài liệu hướng tới pgvector, mặc định hiện tại là SQLite]`: Tuyệt đối không tạo migration vector hay đường dẫn phục vụ trước khi vượt qua gate Phase 01.

### Ma trận hợp đồng chức năng (Function contract matrix)

| Chức năng | Yêu cầu / Câu lệnh (endpoint) | Schema phản hồi / Bằng chứng | Ranh giới thẩm quyền |
|---|---|---|---|
| Hợp lệ nguồn / Kê khai | `[Lệnh nội bộ TARGET] build_manifest(scope, source_revision_cursor)` | Các dòng kê khai: model nguồn/pk/revision/mã băm/nhãn truy cập/lý do loại trừ | Adapter nguồn của Django; không nhận đầu vào từ sidecar |
| Xây dựng / Xác thực | `[Lệnh TARGET] POST index-runs/{id}/validate` | Báo cáo xác thực: kết quả số lượng/schema/vector/golden/ACL | Worker sở hữu chỉ mục thử nghiệm; lượt chạy lỗi không được phục vụ |
| Chuyển tiếp / Quay lui | `[TARGET] POST index-pointers/{scope}/promote|rollback` | Phiên bản con trỏ + lượt chạy active + bằng chứng bất biến | Admin khóa/cập nhật có điều kiện; một con trỏ active duy nhất |
| Truy xuất / Trích dẫn | `[Lệnh đọc nội bộ TARGET] retrieve(actor, scope, query, language)` | DTO bằng chứng: trích dẫn/revision nguồn/lượt chạy/đường dẫn/snippet/no-answer | Lọc ACL trước rank + kiểm tra lại trích dẫn; sidecar chỉ nhận DTO |



---

<a id="source-plans-260926-multi-agent-crm-unified-execution-phase-08-operator-intake-dedup-conversion-md"></a>

## 📄 Phần Tài Liệu: `plans/260926-multi-agent-crm-unified-execution/phase-08-operator-intake-dedup-conversion.md`

---
phase: 8
title: "Tiếp nhận, Khử trùng lặp và Chuyển đổi Yêu cầu cho Operator (Operator Intake Dedup and Conversion)"
status: pending
priority: P1
effort: "8-12d"
dependencies: [5, 6]
personas: [operator, sales, chief]
release_gate: "chứng minh chế độ shadow/draft không gây thay đổi dữ liệu kèm kiểm tra đồng thời/tương đương chuyển đổi có khóa an toàn"
---

# Phase 08: Tiếp nhận, Khử trùng lặp và Chuyển đổi Yêu cầu cho Operator (Operator Intake Dedup and Conversion)

## Tổng quan (Overview)

Cung cấp quy trình tiếp nhận an toàn cho Operator: các luồng tiếp nhận Request từ biểu mẫu và email hiện có tiếp tục giữ vai trò nguồn chân lý có thẩm quyền, sidecar thực hiện xếp hạng các ứng viên tiềm năng và một câu lệnh duy nhất được khóa chặt sẽ xử lý bất kỳ chuyển đổi nào đã được phê duyệt.

## Kết quả đạt được cho người dùng (User Outcome)

Operator xem xét kỹ lưỡng các lý do trùng khớp và sự khác biệt (diff) của chuyển đổi, phê duyệt đúng một lần duy nhất và thấy kết quả kiểm toán cuối cùng. Tuyệt đối không có hành động tự động đính kèm / hợp nhất / chuyển đổi trong lần phát hành ban đầu.

---

## Tóm lược Gói thực thi Giai đoạn I (Stage I Execution Packet)
- **Kết quả đầu ra (Outcome):** Agent 3 trả về đề xuất khử trùng lặp (dedup) và chuyển đổi (conversion proposal) kèm đầy đủ bằng chứng; tuyệt đối không tự mutate Request, Contact, Lead hay Deal.
- **Điều kiện tiên quyết (Prerequisite):** Phase 02–05 hoàn thành.
- **Ranh giới kiến trúc (Boundary):** Logic exact matching hiện có nắm quyền quyết định cuối cùng; vector rank chỉ là candidate list. Query plan NLQ chỉ là allowlisted aggregate description, không phải SQL/ORM/Python thực thi tùy tiện.
- **Khối lượng công việc (Work):** DTO ngữ cảnh được phân quyền bởi Django; proposal schemas cho tác vụ trùng lặp, chuyển đổi và non-terminal stage; ánh xạ công cụ tĩnh tới extracted services; tích hợp kiểm tra policy, evidence và idempotency.
- **Cổng nghiệm thu (Gate):** Test chứng minh no-source-mutation, chặn thao tác xuyên scope, chống claim trùng lặp chuyển đổi, từ chối aggregate lạ, và chỉ ghi sau khi có approval chính thức.
- **Cơ chế Rollback:** Vô hiệu hóa tool release; bảo lưu proposal/evidence, không chạy compensation mutation.

---

## Yêu cầu cốt lõi (Requirements)

- Chỉ tiếp nhận qua các nguồn biểu mẫu / email hiện có; không thêm adapter webhook hay nhà cung cấp mới.
- Thao tác gửi biểu mẫu Admin cũ và phê duyệt quản trị mới cùng chia sẻ một câu lệnh/sổ cái duy nhất được khóa an toàn khi ở chế độ phê duyệt.
- Quá trình nâng cấp từ Shadow → Draft → Approval phải dựa trên các ngưỡng nghiệm thu nhóm thử nghiệm (cohort) được đo lường cụ thể.

## API

| Route | Kết quả |
| --- | --- |
| `GET /operator/requests/{id}/intake` | Trạng thái / ngữ cảnh Request theo phạm vi |
| `POST /operator/requests/{id}/dedup-proposals` | DTO ứng viên ở chế độ shadow / draft |
| `POST /operator/requests/{id}/conversion-proposals` | Chỉ tạo đề xuất (proposal) |
| Quản trị approve / reject | Kết quả kết thúc nguyên tử |

Tuyệt đối không cung cấp endpoint hợp nhất (merge) dữ liệu tổng quát.

## Tầng Domain và Cơ sở dữ liệu (Domain and Database)

Lưu trữ phiên bản revision của Request; kiểm tra quyền truy cập/revision của ứng viên được chọn; mã băm dữ liệu đầu vào đã chuẩn hóa; lý do/độ tin cậy; khóa chặn trường hợp đã có Deal; các khóa định danh proposal / tool-call / ledger. Tái xác thực Request và ứng viên được chọn ngay lập tức trước khi nhận quyền thực thi (claim).

## Sidecar

Nhận bản tóm tắt Request và ứng viên đã được làm sạch dữ liệu. Chỉ trả về DTO Khử trùng lặp / Chuyển đổi. Cơ chế so khớp chính xác hiện tại tiếp tục tách biệt hoàn toàn với cơ chế xếp hạng vector trong tương lai.

## Giao diện & Trải nghiệm người dùng (UI/UX)

Tóm tắt tiếp nhận trong Admin trước, sau đó là giao diện chi tiết Hộp thư đến (Inbox) trên SPA: nguồn / trạng thái / ứng viên / xung đột / bằng chứng / diff. Các nhãn hành động: Xem xét trùng khớp (Review match), Soạn thảo chuyển đổi (Draft conversion), Mở bản ghi hiện có (Open existing record). Đề xuất tuyệt đối không bao giờ hiển thị như đã hoàn thành trước khi có kết quả ghi sổ cái cuối cùng.

## Hợp đồng Sự kiện và Ghi log (Events and Logs)

Correlation / trace trên SPA/BFF, Django tiếp nhận/xếp hạng/đề xuất/nhận quyền/kết thúc, DTO/lý do/phân loại ẩn danh từ AI. Sai lệch schema sẽ sinh ra lỗi bản nháp an toàn.

## Kế hoạch kiểm thử (Test Plan)

- Unit: Ánh xạ lý do, trạng thái độ tin cậy/revision, bộ ánh xạ ẩn danh/BFF.
- Contract: Tính tương thích phiên bản giữa SPA / BFF / Django / sidecar và từ chối trường lạ.
- Integration: Trùng lặp biểu mẫu/email, không để Request/Email ở trạng thái cập nhật dở dang, từ chối phạm vi, ứng viên cũ, khóa chặn khi đã có Deal, đối soát khi claim bị timeout.
- Tranh chấp (Race condition): Đua tranh giữa việc submit qua Admin cũ và phê duyệt quản trị mới chỉ tạo ra đúng một dòng sổ cái cuối cùng và đúng một tác động nghiệp vụ duy nhất.
- Browser E2E: Từ chối không gây thay đổi dữ liệu, phê duyệt một lần, xử lý tải lại/nhấp đúp chuột, hiển thị responsive 375/768/1440.

## Tiêu chí Release (Release Gate)

Chế độ Shadow chứng minh tạo ra đúng 0 dòng thực thi. Đánh giá nhóm shadow đại diện có phiên bản đối chiếu với kết quả xử lý của con người; các ngưỡng bao gồm: tỷ lệ lỗi, ACL, bằng chứng trích dẫn, từ chối phê duyệt và đối soát. Chế độ Draft tạo ra 0 thao tác ghi; chế độ Approval bắt buộc phải vượt qua bài kiểm tra tương đương và đồng thời.

## Phương án Quay lui (Rollback)

Vô hiệu hóa tính năng tiếp nhận; luồng Request/Admin hiện tại tiếp tục hoạt động bình thường; không tự động hoàn tác ngược.

---

## Chi tiết gói thực thi (Detailed Execution Packet)

### Các trạng thái tiếp nhận và Ranh giới câu lệnh (Intake states & command boundary)

Mô hình hóa hành trình của operator theo chuỗi: `RECEIVED → REVIEW_REQUIRED → CANDIDATES_READY → DRAFT_CONVERSION → WAITING_APPROVAL → CLAIMED → COMPLETED | REJECTED | NEEDS_ATTENTION`. Luồng tiếp nhận từ form/email hiện có tiếp tục là nguồn chân lý duy nhất của Request. Cơ chế so khớp chính xác từ [crm/models/request.py](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/crm/models/request.py) giữ vai trò có thẩm quyền; việc xếp hạng tùy chọn qua sidecar chỉ có thể bổ sung các ứng viên kèm theo lý do, độ tin cậy, revision nguồn và độ bất định.

### Dữ liệu và Tính bất biến khi gửi lặp (Data & idempotency)

Lưu trữ revision mong đợi của Request, mã băm đầu vào đã chuẩn hóa, model/pk/revision/mã băm quyền truy cập của ứng viên, kết quả kiểm tra chưa có Deal, ID proposal/tool-call, phiên bản chính sách/release và một khóa xác định suy ra từ: sự kiện nguồn + revision của Request + mục tiêu được chọn + thao tác. Tái xác thực Request, quyền trên ứng viên, phòng ban và điều kiện chưa tồn tại Deal ngay lập tức trước khi claim dưới cơ chế khóa dòng. Tuyệt đối không để lộ hay hiện thực bất kỳ endpoint hợp nhất (merge) tổng quát nào.

### Trình tự API và Giao diện người dùng (API/UI sequence)

`GET /operator/requests/{id}/intake` trả về nguồn, trạng thái, ngữ cảnh có phạm vi và mốc thời gian dữ liệu. `POST .../dedup-proposals` chỉ hoạt động ở chế độ shadow/draft; `POST .../conversion-proposals` tạo một đề xuất bất biến. Màn hình chi tiết SPA hiển thị nguồn, trạng thái, các thẻ ứng viên kèm lý do/bằng chứng so khớp, các điểm xung đột và so sánh khác biệt trước/sau khi chuyển đổi. Các hành động gồm: `Review match`, `Draft conversion`, `Open existing record`, `Approve once`; không nhãn nào được ghi là "đã đính kèm" hoặc "đã chuyển đổi" cho đến khi có kết quả sổ cái cuối cùng. Thao tác nhấp đúp hoặc tải lại trang sẽ trả về kết quả đã lưu trữ.

### Đồng thời và Lộ trình Triển khai (Concurrency & rollout)

Chạy bài kiểm tra đua tranh giữa thao tác submit Admin cũ và phê duyệt quản trị mới; bắt buộc chỉ duy nhất một câu lệnh và một tác động nghiệp vụ được chiến thắng. Nhóm thử nghiệm Shadow ghi nhận kết quả xử lý của con người nhưng tạo ra đúng 0 dòng thực thi; nhóm thử nghiệm Draft chứng minh tạo ra 0 thao tác thay đổi CRM; nhóm thử nghiệm Approval chỉ bắt đầu sau khi các ngưỡng đo lường về lỗi / ACL / bằng chứng / từ chối / đối soát đã được công bố và đáp ứng đầy đủ. Công tắc ngắt khẩn cấp ẩn các nút điều khiển đề xuất trong khi vẫn bảo toàn luồng Request/Admin hiện tại.

---

## Gói hoàn chỉnh chức năng (Function Completeness Packet)

### Danh mục chức năng (Function inventory)

| Chức năng | Personas | Kết quả độc lập / Điều kiện Hoàn tất | Bằng chứng tối thiểu |
|---|---|---|---|
| Ngữ cảnh tiếp nhận có phạm vi | Operator | Nguồn/trạng thái/ngữ cảnh Request được cấp quyền nạp thành công, không rò rỉ chéo phòng ban | 5 unit, 3 contract, 5 integration, 6 security, 3 recovery, 2 browser cases |
| Xếp hạng ứng viên khử trùng | Operator, Sales | So khớp chính xác giữ thẩm quyền; ứng viên AI chỉ ở dạng bản nháp và có thể giải thích được | 6 unit, 4 contract, 6 integration, 7 security, 4 recovery, 3 browser cases |
| Đề xuất / phê duyệt chuyển đổi Request | Operator, Chief | Đúng một câu lệnh chuyển đổi có khóa tạo ra một tác động duy nhất sau khi được duyệt | 7 unit, 4 contract, 8 integration, 7 security, 5 recovery, 3 browser cases |

### Mục tiêu & Kết quả cần đạt

- Kết quả: Operator có thể kiểm tra lý do của ứng viên và diff chuyển đổi, phê duyệt một lần duy nhất và nhận bằng chứng kết thúc; chế độ shadow/draft tuyệt đối không làm thay đổi dữ liệu CRM.
- Tiêu chí nghiệm thu: Revision của Request / khóa chặn chưa có Deal / quyền truy cập ứng viên được kiểm tra kỹ lưỡng tại thời điểm claim; đua tranh với Admin cũ tạo ra đúng một tác động; các trường hợp từ chối / nhấp đúp / ứng viên cũ phản hồi trung thực.
- Điều kiện Hoàn tất: Các ngưỡng nhóm đo lường cho lộ trình shadow → draft → approval được công bố và đáp ứng; không tồn tại endpoint hợp nhất dữ liệu tổng quát nào.

### Backend API

- `GET /operator/requests/{id}/intake`, `POST /operator/requests/{id}/dedup-proposals`, `POST /operator/requests/{id}/conversion-proposals` và thao tác approve/reject quản trị sử dụng các DTO có phiên bản / vỏ bọc dùng chung và các ID UUID/được bảo vệ theo cấu hình.
- Đề xuất bao gồm revision mong đợi của Request/ứng viên, mã băm chuẩn hóa, kiểm tra chưa có Deal và idempotency key. Thao tác claim khóa Request/đề xuất và gọi service đã vượt qua kiểm tra tương đương trong một transaction nguyên tử duy nhất. Server tự suy luận actor/phạm vi; request body không được tự chọn phòng ban, người phụ trách, thẩm quyền Deal hay mục tiêu hợp nhất.

### Frontend & UI/UX

- Phân cấp route: Inbox → Chi tiết Request → Các thẻ ứng viên → Diff chuyển đổi → Trạng thái đề xuất / kiểm toán. Tương tác AI mang tính chất "hỏi / xếp hạng / xem xét"; bằng chứng và độ bất định được hiển thị rõ ràng bên cạnh từng ứng viên.
- Các trạng thái: `loading` ngữ cảnh/ứng viên; `empty` không có ứng viên; `unavailable` tính năng AI/shadow bị tắt; `forbidden` từ chối phạm vi Request/ứng viên; `stale` revision đã bị thay đổi; `degraded` provider/chỉ mục không khả dụng; `success` hiển thị kết quả ứng viên/đề xuất/sổ cái cuối cùng; `ambiguous-error` commit phê duyệt không rõ ràng sẽ mở giao diện đối soát, không bao giờ cho phép thử lại.
- Các nhãn hiển thị: Xem xét / Soạn thảo / Mở / Phê duyệt; tuyệt đối không hiển thị "đã gắn / đã chuyển đổi" trước khi có kết quả sổ cái. Áp dụng chuẩn phím tắt, focus, ARIA và responsive 375/768/1440.

### Thiết kế AI Agent

- Vai trò agent: Đề xuất khử trùng lặp và chuyển đổi cho khối vận hành; registry công cụ chỉ cho phép đọc / tìm ứng viên / đề xuất, không có công cụ thực thi hợp nhất, đính kèm hay chuyển đổi.
- System prompt quy định cơ chế so khớp chính xác hiện tại là thẩm quyền cao nhất, bằng chứng của ứng viên là có độ bất định, không được ghi đè bất kỳ trường nào, không suy đoán Deal/thanh toán và không nhận thẩm quyền từ payload. Ngữ cảnh là bản tóm tắt Request/ứng viên đã làm sạch; giới hạn số bước/ngân sách công cụ và có sẵn công tắc ngắt khẩn cấp.

### Cơ sở dữ liệu

- Lưu trữ revision của Request, model/pk/revision/mã băm quyền của ứng viên, mã băm đầu vào chuẩn hóa, lý do/độ tin cậy, kết quả khóa chưa có Deal, tham chiếu proposal/tool-call/ledger/release và khóa idempotency xác định. Các model Request / Lead / Deal hiện tại tiếp tục là nguồn chân lý; không tạo bảng merge trùng lặp.
- Seed fixtures cho: biểu mẫu/email trùng lặp và không trùng lặp, Deal đã tồn tại, ứng viên cũ, chéo phòng ban, Request chờ/không chờ và các trường hợp Admin/governance chạy đồng thời.

### Ghi log & Khả năng quan sát (Observability)

- FE ghi log mở ứng viên, mở rộng bằng chứng, click soạn thảo/phê duyệt/từ chối, chuyển trạng thái và error boundary chỉ với ID. BE sở hữu các sự kiện: tiếp nhận được duyệt, xếp hạng ứng viên, proposal, claim, kết thúc và chặn tranh chấp. Agent ghi log DTO, lý do, độ tin cậy, phân loại ẩn danh, release model, không ghi nội dung văn bản Request.
- Yêu cầu bắt buộc: correlation / causation / traceparent, ID sự kiện / schema / release và phân loại ẩn danh; metrics độ tin cậy không bao giờ chứa PII.

### Kế hoạch kiểm thử (Test Plan)

- Các bộ test độc lập kiểm tra so khớp chính xác, tính không thay đổi dữ liệu của ứng viên, DTO từ chối trường lạ, chéo bản ghi, prompt injection, revision cũ, tranh chấp khi chưa có Deal, timeout, phê duyệt trùng lặp và tải lại/nhấp đúp trên trình duyệt. Số lượng tối thiểu theo bảng danh mục.
- Kiểm thử khôi phục chứng minh việc chuyển đổi dang dở không bao giờ để lại một Request/Email ở trạng thái đột biến một nửa, và các commit mơ hồ được định tuyến an toàn sang đối soát.

### Khôi phục sự cố & Quay lui (Rollback & Recovery)

1. Tắt cờ tính năng khử trùng lặp / chuyển đổi; bảo toàn quy trình tiếp nhận qua form/email/Admin hiện có.
2. Dừng worker xử lý claim đề xuất và cách ly các chuyển đổi mơ hồ.
3. Đối soát trạng thái cuối cùng của Request / Lead / Deal dựa trên bằng chứng sổ cái/service; không bao giờ tự động hợp nhất hay hoàn tác ngược.
4. Lưu giữ bằng chứng shadow để phân tích nhóm thử nghiệm trong khi không xóa bỏ bất kỳ bản ghi nguồn CRM nào.

### Các câu hỏi mở & Điểm chưa xác định

- `[UNCERTAIN: Các trường mục tiêu chuyển đổi chính xác và vai trò phê duyệt của chủ sở hữu kinh doanh chưa được liệt kê đầy đủ trong mã nguồn hiện tại]`: Bắt buộc cố định từ ma trận tác động Admin của Lead/Deal trước khi phát hành tính năng phê duyệt.
- `[CONFLICT: Ngôn từ sản phẩm có thể gợi ý việc hợp nhất ngữ nghĩa (semantic merge), trong khi việc so khớp Request hiện tại là theo heuristic]`: Việc xếp hạng ngữ nghĩa tiếp tục chỉ ở mức gợi ý ứng viên cho đến khi có một gate đánh giá độc lập.

### Ma trận hợp đồng chức năng (Function contract matrix)

| Chức năng | Yêu cầu / Câu lệnh (endpoint) | Schema phản hồi / Bằng chứng | Ranh giới thẩm quyền |
|---|---|---|---|
| Ngữ cảnh tiếp nhận | `GET /operator/requests/{id}/intake` | Dữ liệu hiển thị Request theo phạm vi / trạng thái / nguồn / timestamp dữ liệu | Phân quyền và phạm vi Request của Django |
| Xếp hạng khử trùng | `POST /operator/requests/{id}/dedup-proposals` | Revision của Request + danh sách ứng viên đã làm sạch / lý do / độ tin cậy / bằng chứng | Chỉ là đề xuất của sidecar; bộ so khớp chính xác giữ thẩm quyền |
| Phê duyệt chuyển đổi | `POST /operator/requests/{id}/conversion-proposals`, quản trị approve/reject | Diff đề xuất / kiểm tra chưa có Deal / các revision → kết quả chuyển đổi cuối cùng | Khóa Request/ứng viên; service đã trích xuất và sổ cái nắm quyền ghi |

### Danh mục kiểm tra tính tương thích của Core CRM Ingress

Bảo tồn đầy đủ các hành vi tiếp nhận hiện tại đã được tài liệu hóa trước khi bổ sung tính năng xếp hạng AI: tạo Request thủ công, import email/IMAP và gửi form liên hệ qua POST/iFrame; `leadsource_token` tiếp tục là một UUID được server xác thực giúp ánh xạ chính xác nguồn/phòng ban. Fixture đo kiểm đặc tính bắt buộc phải bao phủ các trường biểu mẫu đã tài liệu hóa (`name`, `email`, `subject`, `phone`, `company`, `message`, `country`, `city`, `leadsource_token`) kèm theo các quy tắc độ dài tối đa/bắt buộc, token không hợp lệ, CSRF/origin, cấu hình reCAPTCHA và hành vi khi bật/tắt GeoIP2.

Gói tiếp nhận cũng phải đo kiểm đặc tính của việc lọc tên miền email công cộng (public email domain), từ chối danh sách đen / từ khóa chặn (blacklist / stop-phrase), xử lý thư rác/ngoài phạm vi, cờ `verification_required`, các bộ đếm Request đang chờ (hôm nay so với cũ hơn), các Request dạng Sự vụ / sự cố (Case/incident) không được phép tạo Deal, và cơ chế tra cứu/liên kết ticket cho email gửi đến. Những hành vi này là các yêu cầu tương thích hiện trạng (AS-IS); AI có thể giải thích hoặc xếp hạng nhưng tuyệt đối không được tự ý xóa, đính kèm, chuyển đổi hay thay đổi quyền sở hữu. `[UNCERTAIN: Các thiết lập danh sách đen/từ khóa chặn và các trường của model Case chưa hiển thị đầy đủ trong mã nguồn đã index]`: Cần lập danh mục kiểm kê trước khi trích xuất service và đánh dấu các hành vi chưa hỗ trợ thay vì tự ý thêm trường.



---

<a id="source-plans-260926-multi-agent-crm-unified-execution-phase-09-sales-knowledge-guidance-md"></a>

## 📄 Phần Tài Liệu: `plans/260926-multi-agent-crm-unified-execution/phase-09-sales-knowledge-guidance.md`

---
phase: 9
title: "Hướng dẫn Tri thức Bán hàng cho Sales (Sales Knowledge Guidance)"
status: pending
priority: P1
effort: "7-10d"
dependencies: [7, 8]
personas: [sales, operator, chief]
release_gate: "đánh giá tập mẫu chuẩn (golden) trích dẫn/ACL vượt qua với hành vi từ chối trả lời (no-answer) rõ ràng"
---

# Phase 09: Hướng dẫn Tri thức Bán hàng cho Sales (Sales Knowledge Guidance)

## Tổng quan (Overview)

Sử dụng nguồn thẩm quyền chỉ mục và trích dẫn duy nhất từ Phase 07 để hiển thị cho Sales và Operator các câu trả lời về chính sách / sản phẩm kèm trích dẫn nguồn, cũng như các bản nháp gợi ý sản phẩm tương thích. Phase này tuyệt đối không tạo ra schema chỉ mục, cơ chế chuyển tiếp con trỏ hay trích dẫn song song.

## Kết quả đạt được cho người dùng (User Outcome)

Sales mở một trang Deal hoặc Request, đặt câu hỏi, xem được bản sửa đổi (revision) nguồn / chỉ mục / trích dẫn hoặc thông báo từ chối trả lời rõ ràng; kết quả phân tích tương thích sản phẩm luôn duy trì ở dạng bản nháp.

---

## Tóm lược Gói thực thi Giai đoạn I (Stage I Execution Packet)
- **Kết quả đầu ra (Outcome):** Agent 2 + 4 phối hợp tạo guidance sản phẩm/chính sách và bản thảo bán hàng chỉ đọc, có citation, revision và factor provenance.
- **Điều kiện tiên quyết (Prerequisite):** Phase 06–07 hoàn thành.
- **Ranh giới kiến trúc (Boundary):** Sales sidecar không bao giờ thấy Lead/Deal ngoài phạm vi phân quyền, không ghi stage, amount, probability hay next_step. Câu trả lời thiếu evidence bắt buộc trả NO_RELEVANT_KNOWLEDGE hoặc handoff.
- **Khối lượng công việc (Work):** Xử lý DTO evidence từ Agent 2; hiển thị citation an toàn, revision chỉ mục/nguồn, feature timestamp, độ tin cậy/unknown, factor contribution và notice yêu cầu con người review.
- **Cổng nghiệm thu (Gate):** Test quyền truy cập và độ mới của citation, thiếu evidence, tính đầy đủ của provenance, data-gap/không bịa đặt độ tin cậy, khử PII và kiểm tra hồi quy read-only.
- **Cơ chế Rollback:** Vô hiệu hóa guidance release; bảo lưu nhật ký đọc và không tạo mutation trên CRM.

---

## Yêu cầu cốt lõi (Requirements)

- Sử dụng Phase 07 làm thẩm quyền duy nhất về chỉ mục, chuyển tiếp con trỏ, trích dẫn và quay lui.
- Cung cấp trích dẫn đã được cấp quyền hoặc phản hồi từ chối trả lời rõ ràng; tuyệt đối không bao giờ tạo đơn hàng, Output, Product hay thay đổi dữ liệu khách hàng.
- Bảo tồn toàn vẹn bằng chứng về quyền truy cập nguồn / revision / lượt chạy chỉ mục xuyên suốt giao diện người dùng và nhật ký log.

## API và Dữ liệu (API and Data)

Các API truy vấn / gợi ý / trích dẫn theo phạm vi sử dụng service truy xuất đã được duyệt. Mỗi câu trả lời đều mang thông tin model/ID/revision nguồn, chunk, lượt chạy chỉ mục, phạm vi truy cập và đường dẫn đồ thị (nếu có). Tuyệt đối không thay đổi dữ liệu Output, Product hay khách hàng.

## Sidecar

Gemini chỉ tổng hợp thông tin dựa trên bằng chứng đã được cấp quyền do Django cung cấp. Đầu ra có cấu trúc bao gồm: câu trả lời / trích dẫn / độ bất định / yêu cầu con người xác minh. Bằng chứng bị thiếu, cũ hoặc bị thu hồi sẽ được xử lý thành kết quả từ chối trả lời (no-answer).

## Giao diện & Trải nghiệm người dùng (UI/UX)

Tóm tắt AI cho Deal trong Admin (Admin Deal AI Brief); trên SPA hiển thị huy hiệu nguồn / ngăn kéo trích dẫn (citation drawer) / bản nháp sản phẩm tương thích / thông báo từ chối trả lời. Các liên kết nguồn hỗ trợ điều hướng bàn phím; độ tin cậy và trạng thái không chỉ biểu thị bằng màu sắc đơn thuần.

## Hợp đồng Sự kiện và Ghi log (Events and Logs)

Correlation ID trên BFF; truy xuất được cấp phép / bị từ chối / trích dẫn được xác thực lại; mã băm bằng chứng AI / model / release / kết quả DTO. Tuyệt đối không để lộ văn bản riêng tư trong log hay gửi tới provider.

## Kế hoạch kiểm thử (Test Plan)

- Unit: Trình xác thực trích dẫn, phản hồi từ chối trả lời, ánh xạ BFF.
- Contract: Phiên bản DTO sự kiện truy xuất và trích dẫn.
- Integration: Thu hồi nguồn, suy giảm dịch vụ provider/chỉ mục trả về no-answer, lọc quyền truy cập trước khi xếp hạng.
- E2E: Bản tóm tắt Admin, liên kết/ngăn kéo trích dẫn, từ chối trả lời, kiểm thử responsive 375/768/1440.
- Đánh giá (Eval): Tập dữ liệu mẫu chuẩn (golden dataset) có phiên bản; tỷ lệ sai lệch ACL và trích dẫn bằng 0; công bố trước độ phủ tối thiểu và tỷ lệ trích dẫn hợp lệ trước khi đo lường.

## Tiêu chí Release (Release Gate)

Vượt qua toàn bộ các gate chỉ mục của Phase 07; kết quả đánh giá tập mẫu chuẩn về nguồn / trích dẫn / ACL đạt chuẩn; không gửi dữ liệu ra bên ngoài.

## Phương án Quay lui (Rollback)

Vô hiệu hóa route/UI hoặc hoàn tác con trỏ hoạt động tại Phase 07.

---

## Chi tiết gói thực thi (Detailed Execution Packet)

### Hành trình người dùng và Hợp đồng (User journey & contracts)

Từ trang Deal hoặc Request được cấp phép, người dùng nhập câu hỏi đã bản địa hóa hoặc chọn prompt gợi ý về sản phẩm/chính sách. Django giải quyết phạm vi quyền của actor và gọi service truy xuất của Phase 07. Sidecar chỉ nhận bằng chứng đã được cấp quyền và trả về: `answer`, `citations`, `uncertainty`, `human_verification_required`, `model_release`, `context_hash` và `result_type`. Django xác thực lại từng trích dẫn trước khi phản hồi; bằng chứng bị thiếu, thu hồi hoặc cũ sẽ trở thành phản hồi từ chối trả lời rõ ràng kèm hành động đề xuất tiếp theo.

Các endpoint có phạm vi phải phân biệt rõ giữa truy vấn đọc `GET`/`POST` và tạo đề xuất, đồng thời trả về vỏ bọc dùng chung. Đầu ra tương thích sản phẩm là một bản nháp gợi ý chứa ID sản phẩm / revision nguồn và các giả định; tuyệt đối không tạo bản ghi Product, Output, Deal, đơn hàng hay khách hàng. Chỉ cache theo phạm vi actor, mã băm truy vấn, con trỏ chỉ mục và bản release với TTL ngắn; tự động vô hiệu hóa cache khi nguồn / con trỏ / trạng thái thu hồi thay đổi.

### Các trạng thái Giao diện (UI/UX states)

Bản tóm tắt Deal AI Brief trong Admin và các khung điều khiển trên SPA hiển thị: câu trả lời, huy hiệu nguồn, ngăn kéo trích dẫn kèm nguồn/revision/lượt chạy chỉ mục, độ tươi mới của bằng chứng, độ bất định và nhãn yêu cầu con người xác minh. Hiển thị độ tin cậy/trạng thái bằng văn bản kết hợp icon, tuyệt đối không dùng màu sắc đơn lẻ; cung cấp liên kết nguồn điều hướng được bằng bàn phím và phương án thay thế dạng bảng/danh sách. Các trạng thái rỗng, từ chối trả lời, giới hạn phạm vi, suy giảm chỉ mục và suy giảm provider giải thích rõ người dùng có thể làm gì tiếp theo mà không để lộ chi tiết prompt/provider.

### Kiểm thử và Đánh giá (Tests & evaluation)

Unit test schema trích dẫn, ánh xạ bản ghi cũ/từ chối trả lời, mã băm bằng chứng và hiển thị BFF. Integration test bao phủ lọc quyền trước khi xếp hạng, thu hồi nguồn, suy giảm chỉ mục/provider, dữ liệu sản phẩm không tương thích và vô hiệu hóa cache. Browser test bao phủ tóm tắt Admin, ngăn kéo trích dẫn, từ chối trả lời, phím/focus và 375/768/1440. Bộ dữ liệu chuẩn (golden set) có phiên bản ghi nhận actor, revision nguồn, ID trích dẫn mong đợi và các nguồn bị cấm; phát hành yêu cầu độ sai lệch ACL/trích dẫn bằng 0 và đạt ngưỡng độ phủ/trích dẫn hợp lệ đã công bố.

### Ranh giới Lưu trữ (Persistence boundary)

Phase 09 không thêm các bảng tri thức song song. Chỉ lưu trữ các tham chiếu run / truy vấn / đề xuất đã thuộc sở hữu của `agent_runtime` cùng ID trích dẫn bất biến, revision nguồn, con trỏ `KnowledgeIndexRun`, mã băm câu trả lời/ngữ cảnh, metadata bản release và kết quả cuối cùng. Nếu bật bộ nhớ cache câu trả lời, sử dụng cache ngắn hạn có phạm vi gắn với: phạm vi actor + mã băm truy vấn + con trỏ chỉ mục active + release; mặc định không bao giờ lưu câu hỏi thô của khách hàng hay văn bản nguồn riêng tư. Mọi thay đổi schema đều thuộc về migrations của Phase 07 và phải bảo tồn bằng chứng quay lui của trích dẫn/lượt chạy chỉ mục.

---

## Gói hoàn chỉnh chức năng (Function Completeness Packet)

### Danh mục chức năng (Function inventory)

| Chức năng | Personas | Kết quả độc lập / Điều kiện Hoàn tất | Bằng chứng tối thiểu |
|---|---|---|---|
| Câu trả lời sản phẩm/chính sách có trích dẫn | Sales, Operator, Chief | Câu hỏi được cấp quyền trả về trích dẫn nguồn/revision/chỉ mục hợp lệ hoặc từ chối trả lời | 6 unit, 4 contract, 7 integration, 7 security, 4 recovery, 3 browser cases |
| Bản nháp gợi ý tương thích sản phẩm | Sales, Operator | Bản nháp dựa trên bằng chứng kèm các giả định; không làm thay đổi Product/Deal/Output/khách hàng | 6 unit, 4 contract, 6 integration, 7 security, 4 recovery, 3 browser cases |

### Mục tiêu & Kết quả cần đạt

- Kết quả: Sales có thể trả lời câu hỏi về sản phẩm/chính sách kèm theo trích dẫn đã được xác thực lại hoặc hiểu rõ lý do vì sao hệ thống không thể trả lời; phân tích tương thích duy trì ở dạng bản nháp để con người rà soát.
- Tiêu chí nghiệm thu: Độ lệch ACL/trích dẫn bằng 0 trong tập dữ liệu mẫu chuẩn; các trường hợp bị thu hồi / cũ / chỉ mục / provider suy giảm đều phản hồi từ chối trả lời; không có đối tượng kinh doanh nào bị tạo mới hay cập nhật.
- Điều kiện Hoàn tất: Vượt qua gate con trỏ/truy xuất của Phase 07, đạt ngưỡng fixture mẫu chuẩn và vượt qua bằng chứng kiểm thử trình duyệt.

### Backend API

- Các endpoint truy vấn/gợi ý theo phạm vi sử dụng DTO truy xuất của Phase 07 và trả về câu trả lời / bản nháp / trích dẫn / độ bất định / revision nguồn / lượt chạy chỉ mục thông qua vỏ bọc dùng chung. Không tạo thêm chỉ mục hay thẩm quyền trích dẫn song song nào.
- Tính bất biến của truy vấn có thể cache kết quả đọc theo phạm vi actor / truy vấn / con trỏ chỉ mục / release; thao tác tạo bản nháp sử dụng khóa run/đề xuất xác định. Django tái xác thực quyền truy cập nguồn/revision trước khi trả về bất kỳ đoạn trích nào.

### Frontend & UI/UX

- Cấu trúc component: Deal/Request AI Brief → Ô nhập câu hỏi / gợi ý prompt → Khung câu trả lời / độ bất định → Ngăn kéo trích dẫn → Bản nháp tương thích → Hành động con người xác minh.
- Các trạng thái: `loading` khi đang truy xuất/chờ provider; `empty` khi chưa có câu hỏi/lịch sử; `unavailable` khi tính năng/chỉ mục chưa phát hành; `forbidden` khi bị từ chối bản ghi/nguồn; `stale` khi trích dẫn/chỉ mục/nguồn bị thay đổi; `degraded` khi provider/chỉ mục bị sự cố một phần; `success` hiển thị câu trả lời/bản nháp có trích dẫn; `ambiguous-error` việc lưu kết quả/xác thực trích dẫn chưa rõ ràng sẽ hiển thị như từ chối trả lời ở chế độ đọc an toàn để thử lại.
- Liên kết nguồn hỗ trợ phím bấm, trạng thái kết hợp văn bản + biểu tượng, độ bất định được nêu rõ ràng không chỉ qua màu sắc; bố cục 375/768/1440 bảo toàn khả năng xem bằng chứng và phương án thay thế dạng bảng/danh sách.

### Thiết kế AI Agent

- Vai trò agent: Bộ tổng hợp tri thức bán hàng (Sales knowledge synthesizer). Các công cụ tĩnh chỉ có đọc bằng chứng và soạn bản nháp; tuyệt đối không có công cụ thay đổi dữ liệu CRM, gửi tin nhắn, thanh toán hay đổi giai đoạn Deal.
- System prompt yêu cầu bắt buộc trích dẫn cho mọi khẳng định, đánh dấu rõ độ bất định, từ chối đưa ra các điều khoản giá cả/giao hàng/hợp đồng không được hỗ trợ và coi văn bản truy xuất được là bằng chứng không tin cậy. Django cung cấp bằng chứng đã cấp phép; sidecar trả về câu trả lời / trích dẫn / yêu cầu xác minh có cấu trúc.

### Cơ sở dữ liệu

- Không tạo thêm bảng tri thức mới. Chỉ lưu trữ metadata của `AgentRun`/proposal thuộc Phase 03 kèm ID trích dẫn, revision nguồn, `KnowledgeIndexRun` đang hoạt động, mã băm câu trả lời/ngữ cảnh, release và kết quả cuối cùng. Bộ nhớ cache tùy chọn có phạm vi/ngắn hạn và tự vô hiệu hóa khi con trỏ thay đổi hoặc nguồn bị thu hồi.
- Seed fixtures cho: câu hỏi được cấp quyền / bị thu hồi / cũ / rỗng / không được hỗ trợ và các sản phẩm tương thích/không tương thích; mặc định không lưu câu hỏi riêng tư hoặc văn bản nguồn thô.

### Ghi log & Khả năng quan sát (Observability)

- FE ghi log câu hỏi được gửi, mở trích dẫn, xem/sửa bản nháp và chuyển trạng thái/error-boundary chỉ với mã băm truy vấn/run/trích dẫn. BE ghi log truy xuất được cấp phép/từ chối, trích dẫn được xác thực lại, từ chối trả lời và quyết định cache. Agent ghi log model/release/mã băm bằng chứng/loại kết quả/độ bất định, tuyệt đối không log prompt hay văn bản nguồn.
- Mỗi sự kiện bao gồm ID của schema/release/index-run/correlation/causation/trace và phân loại ẩn danh; không có văn bản riêng tư trong metrics.

### Kế hoạch kiểm thử (Test Plan)

- Các bộ test độc lập cho câu trả lời và bản nháp: schema trích dẫn, từ chối trả lời, lọc ACL trước khi xếp hạng, thu hồi nguồn, suy giảm provider/chỉ mục, prompt injection, các khẳng định không có cơ sở, vô hiệu hóa cache và không gây thay đổi dữ liệu nghiệp vụ. Số lượng tối thiểu theo bảng danh mục.
- Đánh giá mẫu chuẩn (Golden eval) khẳng định khớp chính xác ID trích dẫn/revision nguồn và loại trừ các nguồn bị cấm; browser test bao phủ ngăn kéo trích dẫn, phím/focus, từ chối trả lời và toàn bộ kích thước màn hình.

### Khôi phục sự cố & Quay lui (Rollback & Recovery)

1. Tắt route/giao diện hướng dẫn trong khi con trỏ của Phase 07 tiếp tục giữ vai trò thẩm quyền.
2. Thu hồi định tuyến sidecar/provider và trả về từ chối trả lời cho bản release bị ảnh hưởng.
3. Vô hiệu hóa cache có phạm vi; bảo tồn mã băm câu trả lời/trích dẫn và bằng chứng kiểm toán.
4. Tuyệt đối không chuyển một thao tác đọc bị cũ hoặc mơ hồ thành thao tác thay đổi dữ liệu hay thử lại mù quáng.

### Các câu hỏi mở & Điểm chưa xác định

- `[UNCERTAIN: Ngưỡng độ phủ tối thiểu / trích dẫn hợp lệ và chủ sở hữu phê duyệt gợi ý sản phẩm chưa được định lượng]`: Cần công bố rõ ràng trong báo cáo đánh giá mẫu chuẩn trước khi phát hành.
- `[CONFLICT: Tài liệu đề cập đến mục tiêu GraphRAG trong khi mã nguồn hiện tại chưa có service chỉ mục]`: Phase 07 tiếp tục là điều kiện tiên quyết duy nhất và tuyệt đối không cho phép fallback về kho ngữ liệu toàn cục.

### Ma trận hợp đồng chức năng (Function contract matrix)

| Chức năng | Yêu cầu / Câu lệnh (endpoint) | Schema phản hồi / Bằng chứng | Ranh giới thẩm quyền |
|---|---|---|---|
| Câu trả lời có trích dẫn | `[TARGET] POST /knowledge/query` | Request gửi câu hỏi/ngữ cảnh bản ghi; response trả về câu trả lời/trích dẫn/độ bất định/lượt chạy chỉ mục/từ chối trả lời | Truy xuất và ACL của Django; sidecar chỉ tổng hợp trên DTO bằng chứng |
| Bản nháp tương thích | `[TARGET] POST /knowledge/recommendations` | Request gửi ngữ cảnh sản phẩm được cấp quyền; response trả về bản nháp/tham chiếu sản phẩm/giả định/bằng chứng | Chỉ ở dạng bản nháp; không thay đổi dữ liệu Product/Output/Deal/khách hàng |

`[UNCERTAIN: Namespace route chính xác và giới hạn độ dài/tần suất câu hỏi chưa được chỉ định]`: Cần chốt cùng với hợp đồng truy xuất của Phase 07.



---

<a id="source-plans-260926-multi-agent-crm-unified-execution-phase-10-sales-deal-guidance-md"></a>

## 📄 Phần Tài Liệu: `plans/260926-multi-agent-crm-unified-execution/phase-10-sales-deal-guidance.md`

---
phase: 10
title: "Hướng dẫn Deal Bán hàng và Đề xuất Phê duyệt (Sales Deal Guidance and Approval Proposals)"
status: pending
priority: P1
effort: "8-12d"
dependencies: [5, 6, 9]
personas: [sales, chief, administrator]
release_gate: "vượt qua bài kiểm tra tính tương đương giai đoạn, bằng chứng và sổ cái phê duyệt thông thường/phê duyệt kép"
---

# Phase 10: Hướng dẫn Deal Bán hàng và Đề xuất Phê duyệt (Sales Deal Guidance and Approval Proposals)

## Tổng quan (Overview)

Cung cấp bản tóm tắt Deal có thể giải thích được, bản nháp bước tiếp theo và đề xuất chuyển giai đoạn (stage proposal) không phải giai đoạn kết thúc. Các thao tác đóng Deal (close) / thắng (won) / thua (lost) bắt buộc phải có sự phê duyệt kép từ cả Trưởng bộ phận (Chief) và Người phụ trách Deal (owner); thao tác thanh toán tiếp tục được xử lý riêng biệt.

## Kết quả đạt được cho người dùng (User Outcome)

Sales xem được hướng dẫn Deal kèm bằng chứng và sự khác biệt (diff) giữa các giai đoạn. Chief và owner chỉ phê duyệt sau khi có bằng chứng từ sổ cái cuối cùng; tuyệt đối không có thành công ảo về thanh toán hay đóng deal.

---

## Tóm lược Gói thực thi Giai đoạn I (Stage I Execution Packet)
- **Kết quả đầu ra (Outcome):** Agent 3/4 có thể lập bản thảo đề xuất Deal trong phạm vi các giai đoạn trung gian không kết thúc; mọi thao tác ghi dữ liệu vào CRM vẫn bắt buộc phải thông qua đánh giá chính sách và phê duyệt của con người.
- **Điều kiện tiên quyết (Prerequisite):** Phase 02–05, 08–09 hoàn thành.
- **Ranh giới kiến trúc (Boundary):** Dữ liệu Deal, stage, actor, evidence nạp vào đều được suy ra trực tiếp từ máy chủ. Won/lost, payment, amount, external send, delete/merge bị cấm hoặc chỉ thuộc phạm vi phê duyệt riêng ngoài packet này.
- **Khối lượng công việc (Work):** Tạo deterministic proposal payload kèm source/factor/revision; ánh xạ policy; định tuyến approval tới extracted Deal service; liên kết correlation sổ cái/outbox và hiển thị kết quả.
- **Cổng nghiệm thu (Gate):** Test chính sách chuyển stage so với đóng Deal, chặn hành động xuyên phòng ban, xử lý trùng lặp approval, phát hiện thiếu evidence, giải quyết tính không rõ ràng sau ghi, đảm bảo Admin parity và tuyệt đối không tự suy diễn thanh toán.
- **Cơ chế Rollback:** Vô hiệu hóa release/config; đối soát bất kỳ trạng thái nào rơi vào NEEDS_ATTENTION; không retry mù quáng.

---

## Yêu cầu cốt lõi (Requirements)

- Câu lệnh Deal đã trích xuất bắt buộc phải vượt qua toàn bộ kiểm tra tương đương Admin / ngoài Admin trước khi thực thi đề xuất.
- Giai đoạn đích (Target Stage) được phân loại ở phía server thành: thông thường (`ordinary`), giai đoạn thành công (`success_stage`) hoặc giai đoạn thành công có điều kiện (`conditional_success_stage`); đề xuất không được tự cung cấp phân loại này.
- Bất kỳ bước chuyển nào thiết lập dữ liệu vòng đời thành công hoặc thành công có điều kiện, bao gồm ngày chốt thắng (`win_closing_date`), bắt buộc phải đi qua luồng phê duyệt kép Chief + owner kèm bằng chứng bất biến. Hai lượt phê duyệt bắt buộc phải đến từ hai danh tính độc lập được xác thực mới: `chief_approver_id != record_owner_approver_id`, được bảo đảm bởi ràng buộc duy nhất `(proposal_id, approver_id, approval_role)`. Thành công có điều kiện không được coi là giai đoạn thông thường/chưa kết thúc cho đến khi có định nghĩa kinh doanh và bài test tương đương được phê duyệt riêng.
- Thanh toán là một thao tác độc lập; `win_closing_date` tuyệt đối không bao giờ là bằng chứng duy nhất chứng minh Deal đã thắng hoàn toàn.
- Trạng thái Won/lost tuyệt đối không bao giờ được đưa vào tự động hóa có giới hạn (bounded automation).

## API và Tầng Domain (API and Domain)

Các route: Tóm tắt Deal, đề xuất bước tiếp theo, đề xuất giai đoạn, đề xuất đóng deal và phê duyệt quản trị. Tính tương đương hoàn chỉnh của câu lệnh Deal trích xuất là bắt buộc, bao gồm `save_model`/`save_related`, workflow, hành vi đóng và các tác động liên quan.

## Cơ sở dữ liệu (Database)

Đề xuất lưu trữ: revision của Deal, giai đoạn đích/trước đó, phân loại giai đoạn do server suy luận, bước tiếp theo, lý do đóng, revision bằng chứng, những người phê duyệt bắt buộc với các vai trò danh tính độc lập, phiên bản release và sổ cái thực thi. Điểm số (Score) / Hành động tốt nhất tiếp theo (NBA) duy trì ở dạng suy luận/có phiên bản cho đến khi migration model riêng được thông qua.

## Sidecar

Chỉ trả về DTO hướng dẫn / giai đoạn / đóng deal. Tuyệt đối không được tự suy diễn việc đã nhận thanh toán, chấp thuận hợp đồng hay thẩm quyền quyết định.

## Giao diện & Trải nghiệm người dùng (UI/UX)

Tóm tắt Deal trong Admin kèm dòng thời gian / bằng chứng / khác biệt giai đoạn / tiến trình phê duyệt trên SPA. Trạng thái Won/lost hiển thị trực quan yêu cầu phê duyệt kép và tính độc lập của thanh toán. Tuyệt đối không có nút kêu gọi tự động đóng deal.

## Hợp đồng Sự kiện và Ghi log (Events and Logs)

- **BFF / UI:** Trạng thái đề xuất/diff/phê duyệt chỉ là dữ liệu đo lường đọc/xem có liên kết correlation.
- **Django Deal Command / Governance:** Là bên phát giao dịch duy nhất cho các sự kiện: đề xuất, quyết định, phê duyệt và sổ cái/outbox kết thúc; chỉ lưu tham chiếu bằng chứng và revision bản ghi, không lưu ngữ cảnh khách hàng thô.
- **Sidecar:** Chỉ trả về các quan sát model/DTO hướng dẫn không có thẩm quyền; không thể ghi trạng thái Deal, kiểm toán hay outbox.

## Kế hoạch kiểm thử (Test Plan)

- Unit: Chính sách giai đoạn, bằng chứng, phê duyệt kép, giải thích điểm số.
- Contract: Fixtures phiên bản DTO và sự kiện.
- Integration: Phạm vi owner/co-owner/chief, phiên bản cũ, phân loại giai đoạn thông thường so với thành công/thành công có điều kiện, không suy diễn thanh toán, phê duyệt kép/thử lại từ hai danh tính độc lập, timeout khi claim, đối soát sổ cái/outbox.
- Security / E2E: Giả mạo số tiền/actor/lý do, chéo phòng ban, giao diện phê duyệt / a11y / responsive.

## Tiêu chí Release (Release Gate)

Các fixtures kiểm tra tương đương Admin được định danh và các assertion sổ cái/outbox phải pass trước khi mở phê duyệt giai đoạn thông thường. Bất kỳ bước chuyển nào sang thành công/thành công có điều kiện và won/lost đều yêu cầu bằng chứng bất biến cùng sự phê duyệt của cả Chief + owner. Chưa cho phép tự động hóa có giới hạn.

## Phương án Quay lui (Rollback)

Tắt cờ tính năng; không tự ý hoàn tác bù trừ hay điều chỉnh các khoản thanh toán.

---

## Chi tiết gói thực thi (Detailed Execution Packet)

### Các bước Domain và Chính sách (Domain & policy steps)

1. Tải Deal, Stage hiện tại, owner/co-owner, Request/Products/Payments liên quan và revision thông qua truy vấn có phạm vi đã cấp quyền; tuyệt đối không nhận số tiền, owner, thanh toán hay phân loại giai đoạn từ sidecar.
2. Dựng bản tóm tắt chỉ đọc từ dữ liệu hiện tại và các trích dẫn ở Phase 07. Bản nháp bước tiếp theo mang theo các giả định, bằng chứng và cờ `human_verification_required`.
3. Đối với đề xuất giai đoạn, phân giải Stage đích và phân loại (`ordinary`, `success_stage`, `conditional_success_stage`) từ cấu hình giai đoạn phía server. Lưu trữ giai đoạn trước/đích, revision Deal, revision workflow/bằng chứng và các vai trò phê duyệt bắt buộc.
4. Các thay đổi thông thường chưa kết thúc yêu cầu người phê duyệt có thẩm quyền đã cấu hình. Các bước chuyển sang thành công / thành công có điều kiện và won/lost yêu cầu hai danh tính độc lập được xác thực mới (vai trò Chief và vai trò owner), duy nhất trên mỗi bộ đề xuất / người duyệt / vai trò. Việc thu tiền là một câu lệnh Payment riêng biệt và tuyệt đối không bao giờ được suy diễn từ giai đoạn hay trường `win_closing_date`.
5. Nhận quyền (claim) và thực thi service Deal hoàn chỉnh hiện có dưới cơ chế khóa dòng; chèn các tác động workflow/liên quan thông qua câu lệnh đã kiểm tra tương đương, sau đó ghi trạng thái sổ cái/outbox kết thúc. Timeout được đưa vào đối soát, không tự động thử lại.

### Chi tiết API và Giao diện (API & UI detail)

Tách biệt các route: xem tóm tắt, bản nháp bước tiếp theo, đề xuất giai đoạn, đề xuất đóng deal và phê duyệt quản trị. Phản hồi bao gồm revision hiện tại, diff giai đoạn, phân loại, bằng chứng, tiến trình phê duyệt và kết quả kết thúc. Giao diện Deal sử dụng luồng "Soạn thảo đề xuất" và "Gửi phê duyệt" rõ ràng; các nút điều khiển won/lost hiển thị rõ tính độc lập của thanh toán và yêu cầu phê duyệt kép, không bao giờ được gắn nhãn tự động. Revision cũ sẽ nhắc người dùng tải lại và hủy bỏ đề xuất chưa gửi.

### Kiểm thử và Bằng chứng (Tests & evidence)

Sử dụng fixtures cho các giai đoạn thông thường, thành công và thành công có điều kiện, các tổ hợp owner/co-owner/chief, kiểm tra danh tính độc lập, revision cũ của Deal/Stage/Payment, phê duyệt trùng lặp, timeout khi claim và không suy diễn thanh toán. Browser test kiểm chứng độ rõ ràng của diff, tiến trình phê duyệt, phím/a11y và các trạng thái responsive. Bằng chứng release bao gồm phiên bản registry phân loại giai đoạn và báo cáo tương đương cho mọi tác dụng phụ của DealAdmin.

---

## Gói hoàn chỉnh chức năng (Function Completeness Packet)

### Danh mục chức năng (Function inventory)

| Chức năng | Personas | Kết quả độc lập / Điều kiện Hoàn tất | Bằng chứng tối thiểu |
|---|---|---|---|
| Tóm tắt Deal / Bản nháp bước tiếp theo | Sales, Chief | Hướng dẫn dựa trên bằng chứng theo phạm vi, không làm thay đổi Deal | 6 unit, 4 contract, 6 integration, 6 security, 4 recovery, 3 browser cases |
| Đề xuất giai đoạn không kết thúc | Sales, Chief | Diff giai đoạn rõ ràng được duyệt qua câu lệnh Deal đã kiểm tra tương đương | 7 unit, 4 contract, 7 integration, 7 security, 5 recovery, 3 browser cases |
| Phê duyệt kép Thành công / Đóng deal | Chief, Deal owner, Administrator | Các lượt phê duyệt độc lập và bằng chứng tạo ra một kết quả kết thúc; thanh toán độc lập | 8 unit, 4 contract, 9 integration, 8 security, 6 recovery, 3 browser cases |

### Mục tiêu & Kết quả cần đạt

- Kết quả: Sales xem được dữ liệu thực tế của Deal hiện tại, bằng chứng và bước tiếp theo; Chief/owner có thể phê duyệt diff giai đoạn/đóng deal rõ ràng mà không bị tạo giả thanh toán hay thành công ảo.
- Tiêu chí nghiệm thu: Phân loại giai đoạn thông thường so với thành công/có điều kiện được suy luận từ server; hai lượt phê duyệt là độc lập và được xác thực mới; chặn Deal cũ, suy diễn thanh toán và phê duyệt trùng lặp.
- Điều kiện Hoàn tất: Vượt qua toàn bộ fixtures kiểm tra tương đương DealAdmin, kiểm tra sổ cái/outbox, luồng phê duyệt trên trình duyệt và gate không cho phép tự động đóng deal.

### Backend API

- Tách biệt các route đọc tóm tắt, bản nháp bước tiếp theo, đề xuất giai đoạn và đề xuất đóng deal kèm phê duyệt quản trị. DTO bao gồm revision Deal, giai đoạn trước/đích, phân loại của server, bằng chứng/release và tiến trình phê duyệt.
- Thao tác thay đổi yêu cầu tính bất biến lặp lại (idempotency) và revision mong đợi; khóa Deal / đề xuất / vai trò người duyệt, thực thi service Deal đã trích xuất một cách nguyên tử và trả về kết quả sổ cái. Thanh toán là câu lệnh/API riêng biệt, không bao giờ là tác dụng phụ ngầm định.

### Frontend & UI/UX

- Cấu trúc component: Tiêu đề Deal → Bằng chứng / tóm tắt → Bản nháp bước tiếp theo → Diff giai đoạn → Khung đóng deal / độc lập thanh toán → Tiến trình phê duyệt kép → Dòng thời gian kiểm toán.
- Các trạng thái: `loading` tóm tắt/đề xuất; `empty` không có hướng dẫn/bằng chứng; `unavailable` năng lực/release chưa sẵn sàng; `forbidden` bị từ chối phạm vi Deal/phê duyệt; `stale` Deal/giai đoạn/bằng chứng bị đổi; `degraded` sự cố truy xuất/provider/sổ cái; `success` kết quả sổ cái cuối cùng; `ambiguous-error` claim/câu lệnh chưa rõ ràng và được chuyển sang đối soát.
- Giao diện Won/lost hiển thị rõ ràng rào chắn phê duyệt, tuyệt đối không tự động; yêu cầu điều hướng diff bằng bàn phím, `aria-live`, trả lại focus và bố cục responsive 375/768/1440.

### Thiết kế AI Agent

- Vai trò agent: Trí tuệ bán hàng / Hướng dẫn Deal. Công cụ chỉ bao gồm đọc tóm tắt, trích dẫn bằng chứng và soạn bản nháp bước tiếp theo / đề xuất giai đoạn; không có công cụ thanh toán, đóng deal hay phê duyệt.
- Prompt cấm suy diễn việc nhận thanh toán / chấp thuận hợp đồng / thẩm quyền, yêu cầu bằng chứng và nêu rõ độ bất định, đồng thời đánh dấu các bước chuyển kết thúc để con người phê duyệt kép. Django kiểm tra lại phân loại giai đoạn và chính sách.

### Cơ sở dữ liệu

- Đề xuất lưu trữ: revision của Deal/giai đoạn/thanh toán, giai đoạn trước/đích, phân loại của server, lý do/bằng chứng, các vai trò người duyệt bắt buộc, ID người duyệt độc lập, tham chiếu release và sổ cái thực thi; ràng buộc duy nhất `(proposal, approver, role)` và không tạo thêm trường điểm số/phân tầng trùng lặp.
- Seed fixtures cho các giai đoạn thông thường/thành công/có điều kiện, các vai trò owner/co-owner/chief, thanh toán đã nhận/chưa nhận, revision cũ, phê duyệt độc lập/không độc lập và các ca timeout.

### Ghi log & Khả năng quan sát (Observability)

- FE ghi log các lượt xem và chuyển trạng thái của tóm tắt / đề xuất / diff / phê duyệt kèm mã băm Deal/đề xuất. BE sở hữu các sự kiện: chính sách giai đoạn, proposal, phê duyệt, câu lệnh Deal, độc lập thanh toán và kết thúc. Agent chỉ ghi log bằng chứng / model / độ bất định / DTO.
- Bao gồm các ID release / schema / correlation / causation / trace, tham chiếu vai trò người duyệt và phân loại ẩn danh; tuyệt đối không log số tiền hay văn bản khách hàng dưới dạng nhãn.

### Kế hoạch kiểm thử (Test Plan)

- Các bộ test độc lập khẳng định tác động thực tế của giai đoạn/workflow/liên quan, tính duy nhất của hai chủ thể phê duyệt, thanh toán không đổi, revision cũ, giả mạo số tiền/actor/lý do, prompt injection và đối soát sau timeout. Số lượng tối thiểu theo bảng danh mục.
- Sử dụng `TransactionTestCase` trên PostgreSQL cho các lượt claim phê duyệt đồng thời độc lập và browser test cho diff dễ đọc / tiến trình phê duyệt / a11y.

### Khôi phục sự cố & Quay lui (Rollback & Recovery)

1. Tắt các route đề xuất/phê duyệt Deal và duy trì DealAdmin hiện có.
2. Thu hồi định tuyến release/sidecar; bảo tồn các đề xuất, trạng thái thanh toán và kiểm toán.
3. Đối soát câu lệnh Deal mơ hồ dựa trên trạng thái sổ cái/domain; tuyệt đối không tự động hoàn tác bù trừ thanh toán hay phát lại việc đóng deal.
4. Chỉ gỡ bỏ các tiện ích hiển thị đang chờ xử lý trên UI, không xóa bằng chứng nghiệp vụ đã hoàn tất.

### Các câu hỏi mở & Điểm chưa xác định

- `[UNCERTAIN: Các bản ghi Stage chính xác được đánh dấu là thành công có điều kiện và định nghĩa kinh doanh chưa được quy định đầy đủ]`: Giữ các giai đoạn thành công có điều kiện sau rào chắn phê duyệt cho đến khi chủ sở hữu sản phẩm định nghĩa và kiểm thử rõ ràng.
- `[CONFLICT: Trường win_closing_date tồn tại trong hành vi Deal hiện tại nhưng tài liệu cấm coi đó là bằng chứng thanh toán]`: Bảo tồn bằng chứng thanh toán riêng biệt.

### Ma trận hợp đồng chức năng (Function contract matrix)

| Chức năng | Yêu cầu / Câu lệnh (endpoint) | Schema phản hồi / Bằng chứng | Ranh giới thẩm quyền |
|---|---|---|---|
| Tóm tắt / Bước tiếp theo | `[TARGET] GET /deals/{id}/ai-brief`, `POST /deals/{id}/next-step-drafts` | Revision Deal / bằng chứng → tóm tắt / bản nháp / độ bất định | Chỉ đọc/bản nháp; phạm vi của Django |
| Đề xuất giai đoạn | `[TARGET] POST /deals/{id}/stage-proposals` | Giai đoạn đích / lý do / bằng chứng / revision; response trả về phân loại / diff / yêu cầu phê duyệt | Server phân loại giai đoạn; không suy diễn thanh toán |
| Phê duyệt đóng deal | `[TARGET] POST /deals/{id}/close-proposals`, quản trị approve | Lý do đóng / bằng chứng / revision → phê duyệt kép / kết quả cuối cùng | Chief + owner độc lập; service Deal/sổ cái nắm quyền ghi |

### Tương thích với Không gian làm việc Deal Cốt lõi

Bản tóm tắt/đề xuất Deal phải bảo tồn các liên kết trong không gian làm việc hiện tại tới Request ban đầu, lịch sử email, tệp đính kèm/báo giá/hợp đồng, chat Deal nội bộ, nhắc việc, tìm kiếm ticket, thứ tự Stage được cấu hình động, lựa chọn Lý do Đóng và sắp xếp theo ngày active/bước tiếp theo. Fixtures thanh toán phải bao phủ các trạng thái: `Received`, `Guaranteed`, `High probability` và `Low probability`, quy đổi đa tiền tệ/tỷ giá theo ngày và các liên kết danh sách/báo cáo thanh toán. Cập nhật Lô hàng (Shipment), nếu có trong luồng Deal/Admin hiện tại, tiếp tục là một nguồn/tác động rõ ràng trong ma trận tương đương; đề xuất AI tuyệt đối không thể tự suy diễn dữ liệu giao hàng hay thanh toán. `[UNCERTAIN: Hợp đồng nhà cung cấp/cập nhật lô hàng thời gian thực chưa được chỉ định]`: Giữ hướng dẫn lô hàng ở chế độ chỉ đọc cho đến khi chủ sở hữu và hợp đồng sự kiện của nó được phê duyệt.



---

<a id="source-plans-260926-multi-agent-crm-unified-execution-phase-11-chief-task-memo-workspace-md"></a>

## 📄 Phần Tài Liệu: `plans/260926-multi-agent-crm-unified-execution/phase-11-chief-task-memo-workspace.md`

---
phase: 11
title: "Không gian làm việc Task và Memo cho Trưởng bộ phận (Chief Task Memo Workspace)"
status: pending
priority: P2
effort: "7-10d"
dependencies: [5, 6, 9]
personas: [chief, task_employee, administrator]
release_gate: "bản nháp liên kết nguồn và việc tạo Task được phê duyệt bảo toàn đúng hành vi Task/Admin"
---

# Phase 11: Không gian làm việc Task và Memo cho Trưởng bộ phận (Chief Task Memo Workspace)

## Tổng quan (Overview)

Chuyển đổi Memo thành các bản nháp Task được Trưởng bộ phận (Chief) rà soát và cung cấp các màn hình chỉ đọc về khối lượng công việc (workload) / công việc quá hạn (overdue). Bảo tồn trọn vẹn hành vi hiện tại của Task về công việc cha/con (parent/subtask), người tham gia, tệp đính kèm và gửi thông báo.

## Kết quả đạt được cho người dùng (User Outcome)

Chief xem xét các bản nháp task được liên kết với đoạn văn bản nguồn, chỉnh sửa người được phân công (assignee) / ngày hết hạn (due date) / độ ưu tiên, phê duyệt một lệnh tạo duy nhất; nhân viên chỉ nhìn thấy các bản ghi Task chính thức sau khi đã hoàn tất tạo trên hệ thống.

## Yêu cầu cốt lõi (Requirements)

- Quá trình phân rã Memo tuyệt đối không được tự động tạo hay phân công Task trực tiếp.
- Thẩm quyền Task suy luận từ dự án (project) / owner / co-owner / người phụ trách (responsible) / quyền hiện tại; payload không được tự cung cấp thẩm quyền phòng ban.
- Độ ưu tiên ánh xạ theo các mức hiện có: Thấp (Low) / Trung bình (Middle) / Cao (High), trừ khi có migration riêng được phê duyệt.

## API và Tầng Domain (API and Domain)

| Route | Kết quả |
| --- | --- |
| `POST /tasks/memos/{id}/task-proposals` | Chỉ ở dạng bản nháp |
| `GET /tasks/workload` | Chỉ đọc theo phạm vi |
| `GET /tasks/overdue` | Chỉ đọc theo phạm vi |
| Quản trị approve | Chief nhận quyền thực thi câu lệnh tạo task cuối cùng |

Câu lệnh task trích xuất tái hiện chính xác `save_model` / `save_related` của Admin, người tham gia, tệp đính kèm/M2M, thông báo, quy trình/giai đoạn của task cha và quy tắc tự động đóng (auto-close).

## Cơ sở dữ liệu (Database)

Đề xuất task bao gồm revision của Memo / các đoạn văn bản nguồn (source spans), bản nháp chuẩn hóa, các ứng viên người được phân công, tham chiếu dự án/task cha, ánh xạ độ ưu tiên, giả định ngày hết hạn và idempotency key xác định. Sổ cái thực thi liên kết các Task đã tạo / thông báo outbox.

## Sidecar

Chỉ trả về đề xuất task có cấu trúc / các giả định từ ngữ cảnh Memo/Task được cấp quyền. Tuyệt đối không có công cụ tạo hay phân công task. Gợi ý khối lượng công việc chỉ mang tính giải thích, không phải thẩm quyền quyết định.

## Giao diện & Trải nghiệm người dùng (UI/UX)

Công cụ đối tượng Memo trong Admin và Không gian làm việc Chief trên SPA: bảng đề xuất, đoạn nguồn, người được phân công, độ ưu tiên, ngày hết hạn, bảng chỉ đọc khối lượng công việc/quá hạn. Các ô chỉnh sửa có nhãn/tóm tắt lỗi rõ ràng; nhân viên không thấy giao diện "đã phân công" sớm trước khi hoàn tất.

## Hợp đồng Sự kiện và Ghi log (Events and Logs)

Nạp revision của Memo, đề xuất được tạo/sửa/từ chối/phê duyệt, kết thúc task, kết quả thông báo outbox, xem khối lượng công việc. BFF lan truyền vỏ bọc chuẩn tắc; tuyệt đối không đưa văn bản thô của Memo vào metrics.

## Kế hoạch kiểm thử (Test Plan)

- Unit: Tính toán độ ưu tiên / ngày hết hạn / đề xuất / khối lượng công việc.
- Contract: Phiên bản DTO và sự kiện của task.
- Integration: Phạm vi Chief/nhân viên, dự án/task cha/người phụ trách, tính tương đương M2M/files/thông báo, chặn đóng khi còn subtask active, tự động đóng task cha, phê duyệt trùng lặp/outbox.
- Security: Chặn tiết lộ chéo dự án / người được phân công / đoạn trích nguồn.
- E2E: Sửa/từ chối/phê duyệt, nhân viên chỉ thấy task sau khi kết thúc ghi sổ cái, kiểm thử phím và responsive.
- Recovery: Gửi thông báo thất bại được đối soát mà không tạo trùng lặp Task.

## Tiêu chí Release (Release Gate)

Mỗi thao tác tạo mới đều có revision nguồn, thẩm quyền của Chief, sổ cái thực thi và vượt qua kiểm thử tương đương. Khối lượng công việc/quá hạn duy trì ở chế độ chỉ đọc.

## Phương án Quay lui (Rollback)

Vô hiệu hóa route đề xuất; luồng Admin của Memo/Task hiện có tiếp tục hoạt động bình thường; không tự động xóa Task.

---

## Chi tiết gói thực thi (Detailed Execution Packet)

### Các ràng buộc Model hiện tại cần bảo tồn

Hành vi của `Memo` / `Task` / `Project` được cài đặt trong `tasks/models/`, `tasks/site/memoadmin.py`, `tasks/site/taskadmin.py` và `tasks/site/tasksbasemodeladmin.py`. `Task` có các giai đoạn cha/con, chặn đóng khi còn subtask đang hoạt động, tự động đóng task cha khi các subtask hoàn thành, owner / co-owner / người phụ trách / người theo dõi, tệp đính kèm/M2M, nhắc việc và thông báo. Độ ưu tiên sử dụng ánh xạ Low / Middle / High hiện có; tuyệt đối không tự bịa ra trường `department_id` hay các trường SLA.

### Luồng từ Bản nháp thành Task (Draft-to-task flow)

Django nạp revision của Memo và các đoạn trích nguồn được cấp phép; sidecar trả về văn bản task đề xuất, giả định ngày hết hạn, độ ưu tiên (`LOW|MIDDLE|HIGH`), các ứng viên task cha/dự án và ứng viên người nhận việc kèm độ bất định. Màn hình đề xuất cho phép Chief chỉnh sửa các trường, xóa các mục không cần thiết và chọn người nhận việc được cấp phép. Thao tác phê duyệt tái xác thực revision của Memo, quyền trên dự án/task cha, tính khả dụng của người nhận việc và phạm vi nguồn, sau đó gọi câu lệnh Task đã kiểm tra tương đương dưới khóa xác định: `memo_id + source_span + normalized_task`. Câu lệnh tạo một Task và thông báo một lần duy nhất, hoặc trả về kết quả đã lưu.

### Giao diện chỉ đọc về Khối lượng công việc (Read-only workload UX)

`/tasks/workload` và `/tasks/overdue` suy luận phạm vi từ các quy tắc hiện có về owner / co-owner / người phụ trách / người theo dõi / task-operator, múi giờ và giai đoạn hiện tại. Các thẻ hiển thị định nghĩa chỉ số, mốc thời gian chốt dữ liệu, trạng thái rỗng/không khả dụng/lỗi và các liên kết Task/Memo được cấp quyền. "Gợi ý khối lượng công việc" chỉ mang tính giải thích; không có bộ đếm thời gian SLA hay tự động phân công cho đến khi có chính sách riêng được phê duyệt.

### Kiểm thử (Tests)

Chứng minh việc phân rã không bao giờ tự tạo Task, quyền phê duyệt chỉ thuộc về Chief, từ chối người nhận việc trái phép/chéo dự án, xử lý Memo cũ, phê duyệt trùng lặp, đối soát khi gửi thông báo thất bại, chặn đóng khi còn subtask active và tự động đóng task cha. Browser test bao phủ chỉnh sửa/từ chối/phê duyệt, nhân viên chỉ thấy Task sau khi hoàn tất tạo, focus bàn phím và bố cục 375/768/1440.

---

## Gói hoàn chỉnh chức năng (Function Completeness Packet)

### Danh mục chức năng (Function inventory)

| Chức năng | Personas | Kết quả độc lập / Điều kiện Hoàn tất | Bằng chứng tối thiểu |
|---|---|---|---|
| Bản nháp phân rã Memo | Chief, Task Employee | Các task đề xuất được liên kết nguồn mà không tạo Task vào DB | 6 unit, 4 contract, 6 integration, 6 security, 4 recovery, 3 browser cases |
| Chỉnh sửa / phê duyệt đề xuất Task | Chief, Administrator | Một câu lệnh Task được cấp quyền bảo tồn đúng các tác động và thông báo Admin | 7 unit, 4 contract, 8 integration, 7 security, 5 recovery, 3 browser cases |
| Màn hình xem khối lượng công việc / quá hạn | Chief, Task Employee | Khối lượng công việc chỉ đọc theo phạm vi, có thể giải thích được và không tự tạo SLA | 5 unit, 3 contract, 6 integration, 6 security, 3 recovery, 3 browser cases |

### Mục tiêu & Kết quả cần đạt

- Kết quả: Chief có thể rà soát các bản nháp Task có liên kết nguồn và nhân viên xem được dữ liệu Task/khối lượng công việc chính thức theo đúng quy tắc phân quyền hiện có.
- Tiêu chí nghiệm thu: Phân rã tạo ra đúng 0 thao tác ghi; phê duyệt xác thực revision Memo / task cha / dự án / người nhận việc; chặn đóng khi còn subtask active, tự động đóng task cha, tệp đính kèm/M2M và thông báo khớp 100% hành vi Admin hiện tại.
- Điều kiện Hoàn tất: Mọi Task được tạo đều có revision của Memo nguồn, người duyệt, idempotency key và kết quả sổ cái/outbox kết thúc; khối lượng công việc duy trì ở chế độ chỉ đọc.

### Backend API

- `POST /tasks/memos/{id}/task-proposals`, `GET /tasks/workload`, `GET /tasks/overdue` và phê duyệt quản trị sử dụng vỏ bọc dùng chung; phê duyệt đề xuất là thao tác thay đổi dữ liệu duy nhất.
- Server tự suy luận thẩm quyền task từ owner / co-owner / người phụ trách / dự án / quyền hiện tại; payload không được tự gán phòng ban hay người dùng tùy tiện. Phê duyệt thực hiện khóa Memo / đề xuất / task cha, xác thực revision và gọi câu lệnh Task trích xuất một cách nguyên tử.

### Frontend & UI/UX

- Cấu trúc component: Không gian làm việc Chief Memo → Bảng đoạn trích nguồn/bản nháp → Các trường tiêu đề/mô tả/độ ưu tiên/hạn chót/người nhận việc có thể chỉnh sửa → Khung khối lượng công việc → Kết quả phê duyệt / kiểm toán. Tuyến đường của nhân viên chỉ hiển thị các Task đã tạo chính thức.
- Các trạng thái: `loading` phân rã/khối lượng công việc; `empty` không có Memo/tasks; `unavailable` bản nháp AI/SLA chưa phát hành; `forbidden` bị từ chối phạm vi Memo/dự án/task; `stale` revision Memo/task cha bị đổi; `degraded` lỗi provider/thông báo; `success` kết quả Task hoặc đọc dữ liệu thành công; `ambiguous-error` commit Task/thông báo chưa rõ ràng và được chuyển sang đối soát.
- Độ ưu tiên dùng nhãn Low/Middle/High hiện có, không dùng trường suy đoán. Bắt buộc hỗ trợ chỉnh sửa ô bằng bàn phím, tóm tắt lỗi/focus, ARIA và responsive 375/768/1440.

### Thiết kế AI Agent

- Vai trò agent: Phân rã Task/Memo. Công cụ chỉ đọc ngữ cảnh Memo/Task được cấp quyền và trả về các mục bản nháp; tuyệt đối không có công cụ tạo, phân công hay xóa task.
- Prompt yêu cầu bắt buộc có đoạn trích nguồn, giả định ngày hết hạn, ánh xạ độ ưu tiên hiện có và độ bất định; không nhận thẩm quyền từ payload. Checkpoint chỉ phục vụ khôi phục bản nháp; giới hạn số bước/ngân sách công cụ và có sẵn công tắc ngắt khẩn cấp.

### Cơ sở dữ liệu

- Đề xuất lưu trữ: revision Memo / đoạn trích nguồn, bản nháp task chuẩn hóa, ứng viên người nhận việc, tham chiếu cha/dự án, enum độ ưu tiên hiện có, giả định ngày hết hạn, release và idempotency key xác định. Tái sử dụng các model Task / Memo / Project; không thêm `department_id` hay bảng khối lượng công việc trùng lặp.
- Seed fixtures cho: khả năng hiển thị Memo, task cha/con active/done, quyền dự án/người nhận việc, files/M2M, sự cố gửi thông báo và phê duyệt trùng lặp.

### Ghi log & Khả năng quan sát (Observability)

- FE ghi log bản nháp được tạo/sửa/từ chối/duyệt, bộ lọc khối lượng công việc và chuyển trạng thái/error boundary kèm ID Memo/đề xuất. BE sở hữu các sự kiện đề xuất, phê duyệt, Task kết thúc, thông báo và đối soát. Agent ghi log revision/mã băm nguồn, DTO/model/release/độ bất định, tuyệt đối không log nội dung văn bản Memo.
- Bao gồm các ID event / schema / release / correlation / causation / trace và phân loại ẩn danh; không có văn bản nhân viên hay khách hàng trong metrics.

### Kế hoạch kiểm thử (Test Plan)

- Các bộ test độc lập khẳng định phân rã không ghi DB, revision nguồn, ánh xạ độ ưu tiên, phạm vi người nhận việc, quy tắc cha/dự án, chặn đóng khi còn subtask active, tự động đóng, M2M/files, thông báo, phê duyệt trùng lặp và khôi phục sự cố. Số lượng tối thiểu theo bảng danh mục.
- Sử dụng `TransactionTestCase` trên PostgreSQL cho phê duyệt Task đồng thời; thông báo gửi thất bại phải được đối soát mà không tạo trùng lặp Task. Browser test khẳng định nhân viên chỉ thấy Task sau khi hoàn tất tạo ở trạng thái kết thúc.

### Khôi phục sự cố & Quay lui (Rollback & Recovery)

1. Tắt route/giao diện đề xuất và duy trì sẵn sàng Memo/Task Admin.
2. Dừng worker xử lý bản nháp/phê duyệt và bảo toàn dữ liệu nguồn/sổ cái/kiểm toán.
3. Đối soát trạng thái Task/thông báo mơ hồ; tuyệt đối không tự động xóa các Task đã tạo.
4. Gỡ bỏ các nút bấm bản nháp chưa duyệt trong khi vẫn bảo tồn các bản ghi chính thức đã hoàn tất.

### Các câu hỏi mở & Điểm chưa xác định

- `[UNCERTAIN: Định nghĩa chính xác về khối lượng công việc/SLA, lịch trình, múi giờ và người nhận cảnh báo chưa xuất hiện trong nguồn]`: Giữ khối lượng công việc ở chế độ chỉ đọc cho đến khi có chính sách riêng được phê duyệt.
- `[CONFLICT: Ngôn từ sản phẩm có thể gợi ý các trường phòng ban/độ ưu tiên của Task, trong khi model Task hiện tại không có cả hai]`: Chỉ sử dụng thẩm quyền Task và enum hiện tại.

### Ma trận hợp đồng chức năng (Function contract matrix)

| Chức năng | Yêu cầu / Câu lệnh (endpoint) | Schema phản hồi / Bằng chứng | Ranh giới thẩm quyền |
|---|---|---|---|
| Phân rã Memo | `POST /tasks/memos/{id}/task-proposals` | Revision Memo / đoạn trích nguồn → các mục bản nháp / giả định / độ ưu tiên | Chỉ là bản nháp của sidecar; không ghi Task |
| Phê duyệt Task | `[TARGET] POST /governance/task-proposals/{id}/approve` | Bản nháp đã sửa / cha / dự án / người nhận việc / revision → tham chiếu Task chính thức | Chính sách Chief/task + câu lệnh Task trích xuất |
| Khối lượng công việc / Quá hạn | `GET /tasks/workload`, `GET /tasks/overdue` | Các dòng có phạm vi / metrics / timestamp dữ liệu / trạng thái | Chỉ đọc theo thẩm quyền Task hiện có; không tự bịa SLA |

### Tương thích với Task/Memo Cốt lõi

Fixtures và giao diện của Task phải bảo tồn các trạng thái đã tài liệu hóa: Pending → In Progress → Done kèm Postponed/Canceled khi cấu hình giai đoạn hiện tại cho phép, sắp xếp ưu tiên theo Bước tiếp theo / Ngày thực hiện, hành vi task cá nhân / đội nhóm, tự phân công công việc với co-owner là trưởng bộ phận, người theo dõi, chat nội bộ trong task, nhắc việc, tệp đính kèm/tag và tự động hoàn thành task cha sau khi tất cả các subtask chịu trách nhiệm đã xong. Fixtures của Memo phải bảo tồn Draft → Pending → Reviewed/Postponed, quyền xem của owner / người nhận / người theo dõi, tệp đính kèm/chat và quy tắc bất biến là tác giả không thể chỉnh sửa sau khi đã chuyển sang Reviewed. Việc phân rã bằng AI có thể đề xuất một Task/Project nhưng tuyệt đối không thể bỏ qua các bước chuyển trạng thái hay các quy tắc bảo mật hiện có này.



---

<a id="source-plans-260926-multi-agent-crm-unified-execution-phase-12-scoped-executive-analytics-md"></a>

## 📄 Phần Tài Liệu: `plans/260926-multi-agent-crm-unified-execution/phase-12-scoped-executive-analytics.md`

---
phase: 12
title: "Phân tích Dữ liệu Điều hành có Phạm vi (Scoped Executive Analytics)"
status: pending
priority: P2
effort: "5-8d"
dependencies: [5, 6]
personas: [chief, administrator]
release_gate: "các fixture tổng hợp trong danh sách cho phép khớp chính xác 100% và không tồn tại đường dẫn xuất dòng/ghi/truy vấn thô"
---

# Phase 12: Phân tích Dữ liệu Điều hành có Phạm vi (Scoped Executive Analytics)

## Tổng quan (Overview)

Cung cấp khả năng phân tích dữ liệu chỉ ở mức tổng hợp (aggregate-only) bằng ngôn ngữ tự nhiên với các kế hoạch truy vấn (query plans) đã được xác thực, phạm vi do máy chủ suy luận, mốc thời gian dữ liệu và trạng thái từ chối trả lời (no-answer). Tuyệt đối không cho phép xuất dữ liệu chi tiết từng dòng (row export) hay thực hiện bất kỳ thao tác ghi nghiệp vụ nào.

## Kết quả đạt được cho người dùng (User Outcome)

Chief, Superoperator hoặc Superuser được cấp quyền đặt câu hỏi tổng hợp đã được duyệt và nhận về kết quả dạng chỉ số (metric) / bảng (table) / biểu đồ (chart) kèm phương án thay thế dạng bảng dễ tiếp cận, hiển thị rõ phạm vi, nguồn dữ liệu và thời điểm làm mới. "Executive" chỉ là một nhãn định danh persona, không tự cấp thêm bất kỳ quyền hạn runtime nào.

## Yêu cầu cốt lõi (Requirements)

- Các vai trò ban đầu được phép sử dụng là các nhóm hiện có: `chiefs`, `superoperators` và `superuser`; không tạo thêm nhóm Executive mới trong phase này.
- Giới thiệu một bộ phân giải phạm vi phân tích dữ liệu chuyên biệt (dedicated analytics scope resolver); tuyệt đối không nhận `?department=`, phòng ban trong session hay phòng ban trong body làm dữ liệu đầu vào phân quyền. Bộ phân giải sẽ suy luận tập hợp phòng ban được phép từ tư cách thành viên nhóm-phòng ban của actor đã xác thực và chính sách quyền toàn cục tường minh. Phòng ban được yêu cầu chỉ là một ứng viên bộ lọc (filter candidate) và sẽ bị từ chối nếu không thuộc tập hợp đã phân giải; phạm vi toàn cục chỉ cho phép khi có quyền Superoperator/Superuser rõ ràng.
- Mọi route đều phải suy luận lại phạm vi thông qua bộ phân giải này tại thời điểm nhận request.
- LLM chỉ trả về kế hoạch truy vấn (query plan); Django tự xác thực và thực thi kế hoạch tổng hợp nằm trong danh mục cho phép (allowlist).
- Tuyệt đối không cho phép chạy SQL thô, ORM có thể thực thi, chỉ định phạm vi phòng ban tùy tiện hay xuất dữ liệu mức độ dòng.
- Mức dung sai sai lệch số liệu so với báo cáo fixture bằng 0.

## API và Cơ sở dữ liệu (API and Database)

| Route | Kết quả |
| --- | --- |
| `POST /analytics/query-plans` | Đề xuất kế hoạch truy vấn đã xác thực |
| `POST /analytics/query` | Kết quả tổng hợp có phạm vi |
| `POST /analytics/saved-queries` | Chỉ lưu metadata thuộc sở hữu người dùng |

Sử dụng các proxy model của analytics hiện có làm điểm kết nối nguồn. Lưu trữ mã băm truy vấn, kế hoạch đã xác thực, phạm vi actor, mốc thời gian dữ liệu, metadata phản hồi/release; mặc định không lưu câu hỏi nhạy cảm thô. Cache có phạm vi, ngắn hạn và có thể vô hiệu hóa được.

## Sidecar

Gemini chuyển câu hỏi thành DTO `AnalyticsQueryPlan`; tuyệt đối không bao giờ thực thi truy vấn cơ sở dữ liệu. Câu hỏi không được hỗ trợ sẽ tạo ra yêu cầu làm rõ hoặc từ chối trả lời (no-answer).

## Giao diện & Trải nghiệm người dùng (UI/UX)

Không gian làm việc Executive trên SPA: ô nhập câu hỏi, các gợi ý, huy hiệu phạm vi/kỳ báo cáo, giải thích kế hoạch, chỉ số/bảng/biểu đồ kèm phương án thay thế dạng bảng cho người khuyết tật, các trạng thái: từ chối trả lời / giới hạn phạm vi / dữ liệu cũ (stale-data).

## Hợp đồng Sự kiện và Ghi log (Events and Logs)

- **BFF / UI:** Câu hỏi / kế hoạch / kết quả / từ chối chỉ là dữ liệu đo lường đọc/xem có gắn correlation ID.
- **Django Analytics Executor:** Là bên sở hữu giao dịch duy nhất đối với các sự kiện: kế hoạch đã xác thực, kết quả tổng hợp, vô hiệu hóa cache và audit/outbox; kết quả phân giải phạm vi và mốc thời gian dữ liệu được ghi nhận đầy đủ.
- **Sidecar:** Chỉ trả về các quan sát schema/model/làm rõ/từ chối trả lời không có thẩm quyền; không thể ghi trạng thái audit, cache hay outbox của analytics.

## Kế hoạch kiểm thử (Test Plan)

- Unit: Cụm từ / kỳ báo cáo / danh sách cho phép / trạng thái bảng biểu đồ.
- Contract: Phiên bản DTO và sự kiện cho kế hoạch và kết quả.
- Integration: Từ chối phạm vi, trường lạ, chặn SQL thô/ORM/xuất dòng, cache cũ, vô hiệu hóa cache, sự cố sidecar/Django trả về no-answer.
- Security: Giả mạo actor trên BFF / không khớp phạm vi token, từ chối người không phải chief/superoperator/superuser, từ chối phòng ban tùy tiện trong session/query/body, từ chối phòng ban ngoài phạm vi thành viên và từ chối quyền toàn cục không hợp lệ.
- E2E: Câu hỏi → kế hoạch → kết quả/từ chối trả lời, phương án thay thế bằng phím/bảng cho biểu đồ, kiểm thử responsive 375/768/1440.

## Tiêu chí Release (Release Gate)

Báo cáo fixture có phiên bản và tập dữ liệu seed khớp chính xác 100% với các giá trị kỳ vọng; chỉ tổng hợp số liệu, tuyệt đối không xuất ra ngoài hay ghi dữ liệu.

## Phương án Quay lui (Rollback)

Vô hiệu hóa route/UI và hủy bỏ cache có phạm vi; cơ sở dữ liệu CRM giữ nguyên không đổi.

---

## Chi tiết gói thực thi (Detailed Execution Packet)

### Kế hoạch Truy vấn trong Danh sách Cho phép (Allowlisted query plan)

Định nghĩa một registry các chỉ số tổng hợp có phiên bản dựa trên các điểm kết nối proxy/admin của analytics hiện có: số lượng Deal / Request / Lead có phạm vi, số lượng/giá trị phễu giai đoạn, tổng các khoản Payment đã nhận theo loại tiền tệ/khoảng thời gian, tóm tắt nguồn lead và tỷ lệ chuyển đổi, lý do đóng deal và số lượng Task quá hạn/đang hoạt động ở những nơi ngữ nghĩa nguồn đã rõ ràng. Mỗi chỉ số phải khai báo rõ ràng queryset nguồn, các chiều/bộ lọc được phép, múi giờ, hành vi tiền tệ, quy tắc xử lý mẫu số rỗng/bằng 0 và quyền hạn bắt buộc.

Sidecar phân tích ngôn ngữ tự nhiên thành một `AnalyticsQueryPlan` bị giới hạn nghiêm ngặt (chỉ số, kỳ báo cáo, các chiều, ứng viên bộ lọc, tùy chọn biểu đồ/bảng). Django từ chối các chỉ số/trường lạ, SQL/ORM có thể thực thi, xuất dòng dữ liệu, `department_id` tùy tiện, quy đổi tiền tệ không hỗ trợ và các mốc ngày mơ hồ. Bộ phân giải phạm vi chạy trên từng request; phòng ban được yêu cầu chỉ là ứng viên bộ lọc nằm trong tập hợp đã phân giải của actor, và phạm vi toàn cục yêu cầu quyền Superoperator/Superuser rõ ràng.

### Thực thi và Phản hồi (Execution & response)

`POST /analytics/query-plans` thực hiện xác thực/xem trước kế hoạch; `POST /analytics/query` chỉ thực thi các chỉ số trong danh sách cho phép đã xác thực; `POST /analytics/saved-queries` lưu trữ metadata thuộc sở hữu của người dùng, mặc định không lưu câu hỏi nhạy cảm thô. Kết quả bao gồm định nghĩa chỉ số, nhãn phạm vi, mốc thời gian dữ liệu, phiên bản nguồn/báo cáo, mã tiền tệ/thời điểm áp dụng và phương án thay thế dạng bảng. Khóa cache ngắn hạn bao gồm: actor, phạm vi, mã băm truy vấn, bản release và revision vô hiệu hóa.

### Giao diện và Kiểm thử (UI & tests)

Không gian làm việc trên SPA cung cấp ô nhập câu hỏi, các gợi ý đã duyệt, các huy hiệu kỳ báo cáo/phạm vi, giải thích kế hoạch, phương án thay thế chỉ số/bảng/biểu đồ, các trạng thái dữ liệu cũ / từ chối trả lời / giới hạn phạm vi và nhãn hỗ trợ tiếp cận. Sử dụng ngữ nghĩa tính toán analytics hiện có (bao gồm ngày áp dụng tỷ giá tiền tệ) làm fixtures; không hiển thị các giá trị mẫu tự bịa. Kiểm thử việc giả mạo vai trò/phòng ban/session/body, trường lạ, SQL/ORM thô, xuất dòng, mẫu số bằng 0, ranh giới múi giờ/tiền tệ, vô hiệu hóa cache, provider gặp sự cố và đối chiếu khớp chính xác tổng số báo cáo fixture. Browser test bao phủ phương án thay thế bảng bằng bàn phím và 375/768/1440.

---

## Gói hoàn chỉnh chức năng (Function Completeness Packet)

### Danh mục chức năng (Function inventory)

| Chức năng | Personas | Kết quả độc lập / Điều kiện Hoàn tất | Bằng chứng tối thiểu |
|---|---|---|---|
| Kế hoạch truy vấn ngôn ngữ tự nhiên | Chief, Administrator | Câu hỏi ánh xạ thành kế hoạch tổng hợp trong danh sách cho phép hoặc yêu cầu làm rõ/từ chối trả lời | 6 unit, 4 contract, 6 integration, 7 security, 4 recovery, 3 browser cases |
| Thực thi tổng hợp có phạm vi | Chief, Administrator | Khớp chính xác tổng số fixture với phạm vi và mốc thời gian do server suy luận | 7 unit, 4 contract, 8 integration, 7 security, 5 recovery, 3 browser cases |
| Metadata truy vấn đã lưu | Chief, Administrator | Định nghĩa lưu trữ không nhạy cảm thuộc sở hữu người dùng có thể liệt kê/xóa trong phạm vi | 5 unit, 3 contract, 6 integration, 6 security, 3 recovery, 3 browser cases |

### Mục tiêu & Kết quả cần đạt

- Kết quả: Chief và Admin được cấp quyền nhận được câu trả lời tổng hợp chính xác kèm phạm vi, định nghĩa chỉ số, tiền tệ/kỳ báo cáo và timestamp dữ liệu; câu hỏi không được hỗ trợ sẽ nhận được thông báo từ chối trả lời hữu ích.
- Tiêu chí nghiệm thu: Không có thao tác xuất dòng / ghi / SQL thô / ORM; phạm vi phòng ban/session/body tùy tiện bị từ chối; mức dung sai sai lệch tổng số fixture bằng 0.
- Điều kiện Hoàn tất: Vượt qua các bài kiểm tra registry truy vấn, bộ phân giải phạm vi, vô hiệu hóa cache và phương án thay thế bảng/biểu đồ trên trình duyệt.

### Backend API

- `POST /analytics/query-plans` trả về kế hoạch đã xác thực/yêu cầu làm rõ; `POST /analytics/query` chỉ thực thi kế hoạch đó; `POST /analytics/saved-queries` lưu metadata của người dùng. Tất cả đều sử dụng vỏ bọc dùng chung và tính bất biến khi lặp lại cho các thao tác ghi.
- Mỗi request suy luận phạm vi từ quyền actor / nhóm / phòng ban hiện tại; phòng ban yêu cầu chỉ là ứng viên bộ lọc. Bộ thực thi chỉ chấp nhận ID chỉ số/bộ lọc từ registry tĩnh, không nhận SQL/ORM hay biểu thức thực thi. Khóa cache bao gồm: actor / phạm vi / mã băm truy vấn / release / revision vô hiệu hóa.

### Frontend & UI/UX

- Cấu trúc component: Hộp câu hỏi Executive → Các thẻ gợi ý → Bộ lọc phạm vi/kỳ báo cáo → Giải thích kế hoạch → Chỉ số/bảng/biểu đồ → Mốc thời gian dữ liệu / nguồn → Trạng thái truy vấn đã lưu.
- Các trạng thái: `loading` kế hoạch/truy vấn; `empty` không có truy vấn/kết quả; `unavailable` chỉ số/release không hỗ trợ; `forbidden` bị từ chối vai trò/phạm vi; `stale` cache/timestamp dữ liệu không hợp lệ; `degraded` sự cố provider/nguồn analytics; `success` kết quả tổng hợp chính xác; `ambiguous-error` trạng thái thực thi/cache chưa rõ ràng kèm khả năng tải lại an toàn ở chế độ đọc.
- Biểu đồ luôn có phương án thay thế dạng bảng cho người khuyết tật, định dạng số/tiền tệ theo bản địa hóa, nhãn / công thức / phạm vi / timestamp rõ ràng; yêu cầu chuẩn phím, focus, ARIA và responsive 375/768/1440.

### Thiết kế AI Agent

- Vai trò agent: Chỉ là bộ lập kế hoạch truy vấn phân tích (analytics query planner). Registry công cụ chỉ có metadata schema / sinh kế hoạch trong danh sách cho phép; tuyệt đối không có công cụ truy vấn DB, SQL thô, ORM, xuất dữ liệu hay ghi dữ liệu.
- Prompt yêu cầu làm rõ khi kỳ báo cáo/chỉ số bị mơ hồ, không bao giờ nhận thẩm quyền từ văn bản người dùng và trả về no-answer cho dữ liệu không được hỗ trợ. Django tự xác thực và thực thi; công tắc ngắt khẩn cấp tắt bộ lập kế hoạch trong khi các báo cáo hiện có vẫn hoạt động bình thường.

### Cơ sở dữ liệu

- Tái sử dụng các proxy model của analytics / báo cáo nguồn; chỉ thêm các trường metadata truy vấn / cache / kiểm toán kèm actor / phạm vi / mã băm truy vấn / release / timestamp dữ liệu với TTL ngắn. Mặc định không lưu câu hỏi nhạy cảm thô và không tạo bảng dữ liệu sự thật trùng lặp.
- Seed fixtures cho: doanh thu chính xác, phễu, nguồn lead, chuyển đổi, lý do đóng, tiền tệ/tỷ giá/ranh giới ngày, mẫu số bằng 0, nhiều phòng ban/session và các ca cache cũ.

### Ghi log & Khả năng quan sát (Observability)

- FE ghi log câu hỏi/kế hoạch/kết quả/lưu/lọc/trạng thái/error-boundary với mã băm truy vấn, không log câu hỏi thô. BE sở hữu các sự kiện xác thực kế hoạch, phạm vi, thực thi, cache và audit. Agent ghi log model planner / release / mã băm kế hoạch / yêu cầu làm rõ, tuyệt đối không log các dòng CRM.
- Bao gồm các ID event / schema / release / correlation / causation / trace, mã băm phạm vi, mốc thời gian dữ liệu và phân loại ẩn danh.

### Kế hoạch kiểm thử (Test Plan)

- Các bộ test độc lập bao phủ danh sách cho phép, trường lạ, bộ phân giải phạm vi, giả mạo phòng ban/session/body, chèn mã SQL/ORM, xuất dòng dữ liệu, tính toán tiền tệ/múi giờ chính xác, vô hiệu hóa cache, provider gặp sự cố và quyền sở hữu truy vấn đã lưu. Số lượng tối thiểu theo bảng danh mục.
- Browser test khẳng định phương án thay thế dạng bảng và không hiển thị số liệu tổng hợp toàn cục trái phép; kiểm thử khôi phục chứng minh không gây thay đổi dữ liệu hay làm hỏng cache sau khi bị timeout.

### Khôi phục sự cố & Quay lui (Rollback & Recovery)

1. Tắt các route lập kế hoạch/thực thi truy vấn và provider của planner.
2. Vô hiệu hóa cache phân tích có phạm vi và giữ lại metadata kiểm toán/truy vấn.
3. Tiếp tục duy trì các báo cáo Admin hiện có; không cần quay lui CRM hay xóa dữ liệu.
4. Đối soát bất kỳ cache/kết quả mơ hồ nào về trạng thái từ chối trả lời, tuyệt đối không chạy lại truy vấn như một thao tác thay đổi dữ liệu.

### Các câu hỏi mở & Điểm chưa xác định

- `[UNCERTAIN: Quyền sở hữu KPI của Executive, mẫu số tỷ lệ thắng/khoảng thời gian và quyền toàn cục chéo phòng ban chưa được định nghĩa đầy đủ]`: Bắt buộc có quyết định từ chủ sở hữu sản phẩm trước khi bổ sung các chỉ số đó.
- `[CONFLICT: Giao diện Admin analytics hiện tại cho phép một số bộ lọc phòng ban/session trong khi TARGET yêu cầu một bộ phân giải chuyên biệt]`: Bảo tồn hành vi báo cáo hiện tại cho đến khi bộ phân giải mới có đầy đủ bằng chứng tương đương và bảo mật.

### Ma trận hợp đồng chức năng (Function contract matrix)

| Chức năng | Yêu cầu / Câu lệnh (endpoint) | Schema phản hồi / Bằng chứng | Ranh giới thẩm quyền |
|---|---|---|---|
| Kế hoạch truy vấn | `POST /analytics/query-plans` | Câu hỏi/bộ lọc → kế hoạch trong danh sách cho phép / làm rõ / no-answer | Sidecar chỉ lập kế hoạch; Django xác thực registry và phạm vi |
| Thực thi tổng hợp | `POST /analytics/query` | Kế hoạch đã xác thực + idempotency → chỉ số / bảng / biểu đồ / timestamp | Django thực thi tổng hợp có phạm vi; không xuất dòng / không SQL thô |
| Truy vấn đã lưu | `POST /analytics/saved-queries` | Chỉ số / bộ lọc / nhãn của người dùng → tham chiếu metadata | Metadata chỉ thuộc sở hữu người tạo; mặc định không lưu câu hỏi nhạy cảm thô |

### Tương thích với Báo cáo Analytics Cốt lõi

Danh sách cho phép phải ánh xạ tới các điểm kết nối báo cáo hiện có cho: Tóm tắt Thu nhập (thu nhập đã nhận cộng với các dự phóng Đảm bảo / Xác suất cao / Xác suất thấp đã tài liệu hóa), Phễu Bán hàng, Tóm tắt Nguồn Lead, Tóm tắt Chuyển đổi, Tóm tắt Lý do Đóng và Tóm tắt Requests/Deals. Mọi kết quả phải nêu rõ công thức, mẫu số/khoảng thời gian, phạm vi, loại tiền tệ/ngày áp dụng tỷ giá, mốc thời gian báo cáo và quyền xem chi tiết (drill-down). Kế hoạch chỉ được phép đưa ra một chỉ số khi ngữ nghĩa queryset/báo cáo hiện tại và tổng số fixture của nó đã được biết rõ; nếu không, phải đánh dấu `[UNCERTAIN: Công thức/nguồn chỉ số chưa được xác minh]` và hiển thị `unavailable`, tuyệt đối không tự đưa ra một dự báo mẫu.



---

<a id="source-plans-260926-multi-agent-crm-unified-execution-phase-13-human-handoff-staff-copilot-md"></a>

## 📄 Phần Tài Liệu: `plans/260926-multi-agent-crm-unified-execution/phase-13-human-handoff-staff-copilot.md`

---
phase: 13
title: "Bàn giao cho Con người và Trợ lý Nhân viên (Human Handoff and Staff Copilot)"
status: pending
priority: P1
effort: "8-12d"
dependencies: [7, 10]
personas: [operator, sales, chief, administrator, customer_external]
release_gate: "khóa cứng quyền kiểm soát của con người, luồng gửi ra ngoài chỉ ở dạng bản nháp và kiểm toán chuyển đổi trạng thái pass"
---

# Phase 13: Bàn giao cho Con người và Trợ lý Nhân viên (Human Handoff and Staff Copilot)

## Tổng quan (Overview)

Giới thiệu trạng thái kiểm soát của con người (`HUMAN_CONTROL`) có tính bền vững và các bản nháp phản hồi của nhân viên sử dụng ngữ cảnh nội bộ được cấp phép. Các bộ kết nối mạng xã hội công khai tiếp tục bị hoãn; quyền kiểm soát của con người luôn ngăn chặn tuyệt đối việc tự động gửi tin nhắn ra bên ngoài.

## Kết quả đạt được cho người dùng (User Outcome)

Operator và Sales có thể nhận xử lý (claim) một trường hợp, xem lý do / bản tóm tắt / bằng chứng trích dẫn, nhận các bản nháp có thể chỉnh sửa và chủ động bàn giao/kết thúc quyền kiểm soát. Toàn bộ nội dung gửi tới khách hàng đều phải qua sự phê duyệt của nhân viên.

## Yêu cầu cốt lõi (Requirements)

- Trạng thái `HUMAN_CONTROL` loại bỏ hoàn toàn các route công cụ/hành động gửi ra bên ngoài (external-send).
- Thao tác nhận quyền (claim) và giải phóng quyền kiểm soát (release) của bàn giao phải được cấp phép, có tính bất biến lặp lại (idempotent) và được ghi kiểm toán.
- Giao diện bản nháp tuyệt đối không được thiết kế giống như một tin nhắn đã được gửi đi.

## API

| Route | Kết quả |
| --- | --- |
| `POST /handoffs` | Kích hoạt từ chính sách hoặc nhân viên tạo proposal/case |
| `POST /handoffs/{id}/claim` | Tiếp quản quyền xử lý có thẩm quyền |
| `POST /handoffs/{id}/release` | Giải phóng quyền kiểm soát / đóng case một cách rõ ràng |
| `POST /copilot/drafts` | Chỉ tạo bản nháp |
| `POST /copilot/drafts/{id}/send-proposals` | Đề xuất phê duyệt, tuyệt đối không gửi trực tiếp |

## Cơ sở dữ liệu (Database)

`HandoffCase`: Tham chiếu cuộc hội thoại, revision tóm tắt, lý do, người nhận việc/nhóm/trạng thái/kiểm toán. `ReplyDraft`: Revision ngữ cảnh/trích dẫn, mã băm nội dung, người rà soát/trạng thái/release. Khóa duy nhất cho việc nhận chuyển đổi trạng thái và sổ cái thực thi. Model `ChatMessage` hiện có là chat nội bộ kiểu cũ, không phải sổ cái bàn giao.

## Sidecar

Tạo gợi ý bàn giao, tóm tắt hoặc bản nháp phản hồi từ ngữ cảnh được cấp phép. Trong thời gian con người kiểm soát, registry công cụ không chứa bất kỳ công cụ gửi ra bên ngoài nào. Bằng chứng bị thiếu hoặc cũ sẽ tạo ra bản nháp / từ chối trả lời / đề xuất bàn giao.

## Giao diện & Trải nghiệm người dùng (UI/UX)

Hàng đợi quản trị trong Admin phục vụ kiểm toán/khôi phục; trên SPA hiển thị hàng đợi case, tiếp quản/giải phóng, banner kiểm soát liên tục, bản nháp có thể chỉnh sửa và trạng thái phê duyệt. Xác nhận khi nhận/giải phóng quyền; thông báo đổi trạng thái qua `aria-live`; hiển thị trạng thái kiểm soát bằng cả văn bản và icon.

## Hợp đồng Sự kiện và Ghi log (Events and Logs)

Các sự kiện: xem/nhận case bàn giao, thay đổi quyền kiểm soát, tạo/sửa bản nháp, đề xuất gửi; từ chối phân công, chặn gửi ra ngoài, kết thúc thực thi. Đồng bộ correlation chuẩn tắc giữa BFF / Django / sidecar; tuyệt đối không đưa nội dung tin nhắn riêng tư vào metrics.

## Kế hoạch kiểm thử (Test Plan)

- Unit: Máy trạng thái FSM của handoff, loại trừ công cụ đối ngoại, bộ hiển thị phân biệt bản nháp với tin nhắn đã gửi.
- Contract: Phiên bản DTO và sự kiện của handoff và bản nháp.
- Integration: Nhận/giải phóng trái phép hoặc đồng thời, đề xuất gửi/bản nháp trùng lặp, ngữ cảnh cũ, không có dòng gửi ra ngoài nào sau khi tạo bản nháp.
- Security: Giả mạo/phát lại chuyển đổi trạng thái, rò rỉ chéo case, CSRF/origin, can thiệp phê duyệt, giả mạo phạm vi BFF.
- E2E: Tiếp quản → Khóa cứng quyền kiểm soát → Sửa bản nháp → Đề xuất gửi; kiểm thử phím / responsive / a11y.
- Recovery: Sự cố provider vẫn giữ nguyên quyền sở hữu của con người; trạng thái gửi mơ hồ chuyển thành `NEEDS_ATTENTION`.

## Tiêu chí Release (Release Gate)

Bằng chứng kiên quyết không gửi tin ra ngoài trong suốt thời gian con người kiểm soát, xác thực phân quyền và kiểm toán chuyển đổi trạng thái đều vượt qua kiểm thử. Không kích hoạt bất kỳ nhà cung cấp bên ngoài nào.

## Phương án Quay lui (Rollback)

Vô hiệu hóa route bản nháp; bảo tồn quyền sở hữu và kiểm toán của con người; không bao giờ thử lại các tác động đối ngoại một cách tự động.

---

## Chi tiết gói thực thi (Detailed Execution Packet)

### Máy trạng thái Handoff và Thẩm quyền (State machine & authority)

Cài đặt chuỗi trạng thái: `AI_ASSISTED → HANDOFF_PROPOSED → HUMAN_CONTROL → RELEASED/CLOSED` với các bước chuyển nhận quyền/giải phóng nguyên tử, phân quyền theo người nhận việc/nhóm, lý do, revision tóm tắt và kiểm toán chuyển đổi. Trong thời gian `HUMAN_CONTROL`, registry hành động loại bỏ toàn bộ các công cụ gửi ra bên ngoài; việc giải phóng lại cho AI là một hành động có thẩm quyền rõ ràng. Tin nhắn phản hồi tự động tùy chọn (nếu có) phải là một proposal và mục sổ cái riêng biệt trước khi chuyển giao quyền kiểm soát.

### Vòng đời Bản nháp (Draft lifecycle)

Một yêu cầu copilot chỉ nạp ngữ cảnh Deal/Request được cấp phép và các trích dẫn đã được duyệt. Sidecar trả về bản nháp có phiên bản kèm theo bằng chứng, độ bất định, mã băm ngữ cảnh và phân loại ẩn danh. Django lưu trữ mã băm nội dung gốc bất biến cùng các bản sửa đổi có thể chỉnh sửa và trạng thái người rà soát. `send-proposals` chỉ tạo một đề xuất phê duyệt; nó không gọi tới nhà cung cấp mạng xã hội nào. Giao diện bắt buộc phải làm cho Bản nháp (Draft), Đã đề xuất (Proposed) và Đã gửi (Sent) hoàn toàn khác biệt về mặt thị giác và ngữ nghĩa.

### Giao diện và Khôi phục sự cố (UI & recovery)

Hàng đợi Admin hỗ trợ kiểm toán/khôi phục; hàng đợi case trên SPA hiển thị banner kiểm soát của con người liên tục, lý do/tóm tắt/bằng chứng, xác nhận nhận/giải phóng quyền, bản nháp có thể sửa, ngăn kéo nguồn và trạng thái phê duyệt. `aria-live` thông báo thay đổi quyền sở hữu, và trạng thái văn bản + biểu tượng hiển thị rõ ràng không phụ thuộc vào màu sắc. Sự cố provider tiếp tục giữ nguyên quyền sở hữu của con người; sự cố gửi mơ hồ được chuyển thành `NEEDS_ATTENTION` và tuyệt đối không tự động thử lại.

### Kiểm thử (Tests)

Bao phủ các sự kiện provider trùng lặp/không hợp lệ, phạm vi chéo bản ghi, nhận/giải phóng đồng thời, giả mạo chuyển trạng thái, prompt injection cố tình gọi công cụ bên ngoài, trích dẫn cũ, chỉnh sửa bản nháp và không có dòng gửi nào xuất hiện sau khi tạo bản nháp. Browser test bao phủ: tiếp quản → khóa cứng → chỉnh sửa → đề xuất, phím/a11y và các trạng thái responsive.

---

## Gói hoàn chỉnh chức năng (Function Completeness Packet)

### Danh mục chức năng (Function inventory)

| Chức năng | Personas | Kết quả độc lập / Điều kiện Hoàn tất | Bằng chứng tối thiểu |
|---|---|---|---|
| Tạo / nhận / giải phóng Case bàn giao | Operator, Sales, Chief, Administrator | Quyền kiểm soát của con người có tính bền vững, nguyên tử và được kiểm toán | 6 unit, 4 contract, 7 integration, 7 security, 5 recovery, 3 browser cases |
| Tóm tắt / bản nháp phản hồi cho nhân viên | Operator, Sales, Chief | Ngữ cảnh được cấp phép chỉ tạo ra bản nháp có trích dẫn và có thể chỉnh sửa | 6 unit, 4 contract, 6 integration, 7 security, 4 recovery, 3 browser cases |
| Ranh giới đề xuất gửi tin | Người duyệt, Administrator, Khách hàng / Bên ngoài | Đầu ra đối ngoại duy trì ở mức đề xuất/phê duyệt; không gửi trực tiếp khi đang có quyền kiểm soát của con người | 6 unit, 4 contract, 7 integration, 8 security, 5 recovery, 3 browser cases |

### Mục tiêu & Kết quả cần đạt

- Kết quả: Nhân viên có thể nhận xử lý một case, hiểu rõ lý do vì sao được bàn giao, chỉnh sửa bản nháp có trích dẫn và chủ động giải phóng/gửi phê duyệt trong khi quyền kiểm soát của con người ngăn chặn tuyệt đối việc tự động gửi tin ra bên ngoài.
- Tiêu chí nghiệm thu: Nhận/giải phóng đồng thời chỉ có duy nhất một bên chiến thắng; bản nháp không bao giờ hiển thị như đã gửi; registry công cụ gửi ra bên ngoài hoàn toàn vắng mặt trong trạng thái `HUMAN_CONTROL`; sự cố provider mơ hồ trở thành `NEEDS_ATTENTION`.
- Điều kiện Hoàn tất: Kiểm toán chuyển đổi trạng thái, các bài test bảo mật/ẩn danh/phạm vi và quy trình tiếp quản responsive đều vượt qua thành công.

### Backend API

- `POST /handoffs`, `POST /handoffs/{id}/claim`, `POST /handoffs/{id}/release`, `POST /copilot/drafts`, `POST /copilot/drafts/{id}/send-proposals` sử dụng vỏ bọc dùng chung, tính bất biến khi gửi lặp và người nhận việc/phạm vi do server suy luận.
- Nhận/giải phóng quyền thực hiện khóa HandoffCase và phân công/phiên bản hiện tại; bản nháp lưu trữ revision ngữ cảnh/trích dẫn và mã băm nội dung; đề xuất gửi chỉ ghi lại một đề xuất phê duyệt. Không có endpoint nào gọi trực tiếp tới nhà cung cấp bên ngoài.

### Frontend & UI/UX

- Cấu trúc component: Hàng đợi case → Lý do / tóm tắt / bằng chứng → Banner kiểm soát của con người liên tục → Xác nhận nhận/giải phóng quyền → Bản nháp có thể sửa / ngăn kéo nguồn → Trạng thái phê duyệt / kiểm toán.
- Các trạng thái: `loading` case/bản nháp; `empty` không có case được phân công; `unavailable` copilot/provider chưa phát hành; `forbidden` bị từ chối case/bản ghi; `stale` revision ngữ cảnh/phân công bị đổi; `degraded` sự cố provider/outbox; `success` trạng thái kết thúc đã nhận quyền/bản nháp/đề xuất; `ambiguous-error` trạng thái nhận quyền/gửi chưa rõ ràng và tiếp tục do con người sở hữu.
- Làm cho Bản nháp / Đã đề xuất / Đã gửi hoàn toàn khác biệt về mặt thị giác, thông báo thay đổi quyền sở hữu bằng `aria-live`, giữ nguyên focus, dùng văn bản + icon và bố cục 375/768/1440. Tương tác AI là công cụ hỗ trợ chỉnh sửa kèm trích dẫn, tuyệt đối không phải nút bấm tự động gửi.

### Thiết kế AI Agent

- Vai trò agent: Bộ soạn thảo bản tóm tắt / phản hồi nội bộ. Registry công cụ cho phép đọc / trích dẫn / soạn nháp có thẩm quyền; trạng thái `HUMAN_CONTROL` loại bỏ hoàn toàn các công cụ gửi ra bên ngoài và thay đổi dữ liệu.
- Prompt guardrails cấm đưa ra các cam kết không có căn cứ, tuyên bố về giá/hợp đồng, tự suy diễn thẩm quyền và lựa chọn công cụ qua prompt injection. Ngữ cảnh là tài liệu tối thiểu được cấp quyền; checkpoint chỉ phục vụ khôi phục bản nháp; công tắc ngắt khẩn cấp dừng việc sinh nội dung.

### Cơ sở dữ liệu

- Thêm/hiện thực `HandoffCase` và `ReplyDraft` với tham chiếu kênh/cuộc hội thoại, revision tóm tắt/ngữ cảnh, lý do, người nhận việc/nhóm/trạng thái, mã băm nội dung, người rà soát/release và các tham chiếu chuyển đổi/kiểm toán bất biến; khóa duy nhất cho claim và proposal.
- Model `ChatMessage` hiện có tiếp tục là chat nội bộ cũ, không phải sổ cái bàn giao. Seed fixtures cho sự kiện trùng lặp, claim đồng thời, ngữ cảnh cũ, chỉnh sửa bản nháp và lỗi provider.

### Ghi log & Khả năng quan sát (Observability)

- FE ghi log hàng đợi, claim, release, sửa bản nháp, proposal, trạng thái và error boundary kèm mã băm case/bản nháp. BE sở hữu máy trạng thái handoff, phân công, bản nháp và các sự kiện chặn gửi ra ngoài. Agent chỉ ghi log model/release/bằng chứng/kết quả/lý do guardrail.
- Bao gồm các ID event / schema / release / correlation / causation / trace và phân loại ẩn danh; tuyệt đối không ghi nội dung tin nhắn riêng tư hay token provider làm nhãn metrics.

### Kế hoạch kiểm thử (Test Plan)

- Các bộ test độc lập bao phủ FSM, loại trừ công cụ đối ngoại, tranh chấp claim, rò rỉ chéo case, CSRF/origin, can thiệp phê duyệt, prompt injection, ngữ cảnh cũ, không có dòng gửi nào sau bản nháp và khôi phục khi provider bị lỗi mơ hồ. Số lượng tối thiểu theo bảng danh mục.
- Browser test khẳng định khóa cứng trong thời gian con người kiểm soát, bản nháp có thể sửa, focus/a11y và các nhãn kết thúc; chứng minh không có thao tác gửi ra ngoài trên mạng hay sổ cái.

### Khôi phục sự cố & Quay lui (Rollback & Recovery)

1. Tắt các route bản nháp/đề xuất gửi trong khi vẫn bảo tồn phân công và kiểm toán của con người.
2. Thu hồi thông tin xác thực của sidecar/provider; giữ trạng thái con người kiểm soát đang hoạt động cho các case đang mở.
3. Đánh dấu trạng thái gửi đối ngoại chưa rõ ràng là `NEEDS_ATTENTION`; tuyệt đối không tự động gửi lại.
4. Bảo tồn các bản nháp và bước chuyển trạng thái bất biến theo quy định lưu trữ/lưu giữ pháp lý.

### Các câu hỏi mở & Điểm chưa xác định

- `[UNCERTAIN: Hợp đồng kênh công khai/nhà cung cấp và văn bản phản hồi tự động được duyệt chưa được hiện thực]`: Giữ toàn bộ các kết nối bên ngoài ở trạng thái hoãn lại và phải qua sự trung gian của nhân viên.
- `[CONFLICT: ChatMessage tồn tại dưới dạng chat chung nội bộ trong khi TARGET cần định danh cuộc hội thoại/bàn giao]`: Không cải tạo ChatMessage làm sổ cái bàn giao khi chưa có kế hoạch migration cụ thể.

### Ma trận hợp đồng chức năng (Function contract matrix)

| Chức năng | Yêu cầu / Câu lệnh (endpoint) | Schema phản hồi / Bằng chứng | Ranh giới thẩm quyền |
|---|---|---|---|
| Case bàn giao | `POST /handoffs`, `POST /handoffs/{id}/claim|release` | Lý do / revision ngữ cảnh / ý định người nhận việc → trạng thái case / kiểm toán | Django suy luận người nhận việc được cấp quyền; FSM nguyên tử |
| Bản nháp nhân viên | `POST /copilot/drafts` | Ngữ cảnh được cấp quyền / revision trích dẫn → bản nháp có thể sửa / mã băm / độ bất định | Chỉ là bản nháp của sidecar; quyền kiểm soát của con người chặn gửi |
| Đề xuất gửi | `POST /copilot/drafts/{id}/send-proposals` | Revision bản nháp / ý định phê duyệt → ActionProposal | Chỉ là đề xuất phê duyệt; không gọi nhà cung cấp bên ngoài |



---

<a id="source-plans-260926-multi-agent-crm-unified-execution-phase-14-bounded-internal-action-md"></a>

## 📄 Phần Tài Liệu: `plans/260926-multi-agent-crm-unified-execution/phase-14-bounded-internal-action.md`

---
phase: 14
title: "Một Hành động Nội bộ Có giới hạn (One Bounded Internal Action)"
status: pending
priority: P2
effort: "6-10d"
dependencies: [13]
personas: [operator, administrator, chief]
release_gate: "vượt qua các ngưỡng thử nghiệm pilot, không còn sự mơ hồ chưa giải quyết và kiểm chứng công tắc ngắt khẩn cấp/khôi phục"
---

# Phase 14: Một Hành động Nội bộ Có giới hạn (One Bounded Internal Action)

## Tổng quan (Overview)

Kích hoạt đúng một hành động rủi ro thấp, cụ thể và có khả năng đảo ngược sau khi đã có đầy đủ bằng chứng soạn thảo / phê duyệt: **gán một Tag đã tồn tại sẵn do Operator lựa chọn vào một Request đang chờ xử lý**. Đây là bước tự động hóa có giới hạn (bounded automation) đầu tiên; tuyệt đối không tạo bản ghi mới, không chuyển đổi, không gây tác động ra bên ngoài hay thực hiện bất kỳ thay đổi mang tính phá hủy nào.

## Kết quả đạt được cho người dùng (User Outcome)

Các Operator thuộc một phòng ban thử nghiệm (pilot) được định danh có thể để hệ thống tự động gán một Tag phân loại đã chọn trước vào Request đang chờ được cấp quyền sau khi đã vượt qua các chính sách xác định. Giao diện hiển thị chính xác Tag, Request, chính sách, kiểm toán và trạng thái hoàn tác.

## Yêu cầu cốt lõi (Requirements)

- **Hành động duy nhất:** Chỉ `apply_existing_request_tag`; thêm một `crm.Tag` đã tồn tại vào trường quan hệ `Request.tags`.
- **Persona / Nhóm thử nghiệm (cohort):** Chỉ dành cho các Operator thuộc một phòng ban thử nghiệm được chỉ định cụ thể, bị giới hạn bởi cờ tính năng và danh sách trắng (allowlist) các ID Tag rõ ràng.
- Request bắt buộc phải ở trạng thái `pending=True`, revision hiện tại phải khớp với đề xuất, Tag phải thuộc cùng phòng ban và Operator phải duy trì quyền sửa đổi Request.
- Đúng một hành động duy nhất cho mỗi bản release; chủ sở hữu kinh doanh và người phụ trách rollback được nêu tên rõ ràng.
- Tuyệt đối không cho phép: thanh toán, won/lost, gửi thư hàng loạt, gửi tin ra ngoài, xóa, hợp nhất, chuyển đổi Request hay tạo Tag mới.

## API và Cơ sở dữ liệu (API and Database)

| Route | Kết quả |
|---|---|
| `POST /api/v1/operator/requests/{id}/tag-proposals` | Bản nháp / đề xuất cho một Tag nằm trong allowlist |
| `POST /api/v1/governance/proposals/{id}/approve` | Nhận quyền theo chính sách/sổ cái và kết quả cuối cùng |
| `GET /api/v1/operator/requests/{id}/tag-status` | Trạng thái hành động / kiểm toán theo phạm vi actor |

Tái sử dụng sổ cái đề xuất/thực thi dùng chung. Lưu trữ cấu hình hành động / release / nhóm thử nghiệm, revision của Request/Tag, tham chiếu bằng chứng, bộ đếm hạn ngạch/đồng thời và kết quả kết thúc. Quan hệ M2M hiện có giữa Tag và Request tiếp tục là nguồn chân lý; không tạo thêm bảng nghiệp vụ trùng lặp tags.

## Sidecar

Có thể phân loại / gợi ý từ nội dung Request được cấp quyền nhưng chỉ trả về một đề xuất Tag. Django tự xác thực trạng thái pending, ID Tag, phòng ban, phạm vi actor, revision và danh sách hành động cho phép trước khi thực thi.

## Giao diện & Trải nghiệm người dùng (UI/UX)

Chi tiết Operator trên Admin/SPA hiển thị `Suggested tag`, các tag hiện tại, lý do/bằng chứng, huy hiệu nhóm thử nghiệm, phán quyết chính sách, kiểm toán cuối cùng và nút điều khiển `Disable automation`. Trước khi tự động hóa thực thi, tuyệt đối không hiển thị Tag ở trạng thái đã được áp dụng. Phase này không bao gồm đề xuất tự động gỡ bỏ tag cho người dùng. Việc đảo ngược một Tag đã gán là hành động thủ công ngoài phạm vi thực hiện trên CRM Admin hiện có theo phân quyền và kiểm toán cũ; đó không phải là hành động tự động hóa thứ hai.

## Hợp đồng Sự kiện và Ghi log (Events and Logs)

- **BFF / UI:** Đề xuất hành động / trạng thái / lượt click tắt tự động hóa chỉ là dữ liệu đo lường đọc/xem có liên kết correlation.
- **Django Request-tag Command / Governance:** Là bên phát giao dịch duy nhất cho: `request_tag_proposed`, `request_tag_allowed`, `request_tag_blocked`, `request_tag_applied`, `request_tag_failed`, `request_tag_automation_disabled` kèm trạng thái sổ cái/outbox.
- **Sidecar:** Chỉ trả về các quan sát DTO phân loại/đề xuất không có thẩm quyền; không thể ghi tag cho Request, kiểm toán, outbox hay trạng thái thực thi.

Giám sát các phán quyết kiểm toán, tỷ lệ lỗi, độ trễ, chỉ số trùng lặp, tham chiếu Request/Tag và nhóm thử nghiệm; tuyệt đối không đưa văn bản Request hay PII vào metrics.

## Kế hoạch kiểm thử (Test Plan)

- Unit: Các quy tắc Tag cho phép / phòng ban / pending / revision / cờ / rủi ro.
- Contract: Phiên bản DTO đề xuất/hành động gắn tag và từ chối trường lạ.
- Integration: Đề xuất/phê duyệt trùng lặp, từ chối Tag/Request chéo phòng ban, Request/Tag cũ, đối soát timeout/sổ cái, công tắc ngắt khẩn cấp.
- Security: Thoát khỏi nhóm thử nghiệm của operator, giả mạo Tag ID/actor/request, từ chối Request không ở trạng thái pending.
- E2E: Đề xuất / trạng thái / hành động kết thúc / trạng thái tắt ở 375/768/1440.

## Tiêu chí Release (Release Gate)

Bắt đầu thử nghiệm với các Operator trong một phòng ban thí điểm được định danh và tập hợp Tag cho phép cố định. Quan sát một khoảng thời gian xác định cho các phán quyết kiểm toán, tỷ lệ lỗi, độ trễ, các trường hợp bị chặn do revision cũ và các chỉ số trùng lặp. Chỉ mở rộng khi các ngưỡng đã đạt chuẩn, không còn lỗi `NEEDS_ATTENTION` tồn đọng và chủ sở hữu kinh doanh chấp thuận kết quả.

## Phương án Quay lui (Rollback)

Tắt cờ tính năng và thu hồi nhóm thử nghiệm thí điểm. Không phát lại hoặc bù trừ tự động. Mọi thao tác gỡ bỏ Tag để khắc phục tiếp tục là công việc Admin CRM thủ công hiện có nằm ngoài phạm vi tự động hóa một hành động này.

---

## Chi tiết gói thực thi (Detailed Execution Packet)

### Cấu hình Nhóm thử nghiệm Thí điểm (Pilot configuration)

Tạo một phòng ban thí điểm được định danh và một danh sách trắng cố định các ID `crm.Tag` hiện có trong cấu hình/settings có phiên bản. Registry chính sách chỉ chứa duy nhất `apply_existing_request_tag`; tuyệt đối không cho phép bất kỳ giao diện thay đổi model/trường tổng quát nào. Cờ tính năng, nhóm thử nghiệm, số lượt claim đồng thời tối đa, hạn ngạch và thế hệ công tắc ngắt khẩn cấp được lưu bền vững cùng đề xuất/release, không tin cậy dữ liệu từ trình duyệt.

### Trình tự Thực thi (Execution sequence)

Django tải Request và Tag dưới cơ chế khóa dòng, kiểm tra `pending=True`, revision hiện tại của Request/Tag, tư cách thành viên cùng phòng ban, quyền thay đổi của operator, Tag thuộc danh sách cho phép và bằng chứng đề xuất. Câu lệnh domain bổ sung mối quan hệ M2M đã tồn tại một lần duy nhất, ghi sổ cái/outbox kết thúc và trả về danh sách tags hiện tại. Đề xuất/phê duyệt trùng lặp trả về kết quả đã lưu. Mục tiêu cũ hoặc chéo phòng ban bị chặn trước khi thực hiện bất kỳ thao tác ghi M2M nào. Thao tác tắt tự động hóa ngăn chặn các lượt claim mới; nó không giả vờ gỡ bỏ một tag đã được áp dụng.

### Giao diện và Giám sát (UI & monitoring)

Chi tiết Operator hiển thị các tag hiện tại, Tag được gợi ý, lý do/bằng chứng, nhóm thử nghiệm / chính sách / release, trạng thái đề xuất và kiểm toán kết thúc. Trước khi có thành công ghi sổ cái cuối cùng, Tag gợi ý tuyệt đối không được hiển thị như đã áp dụng. Giám sát số lượng bị chặn / đã áp dụng / thất bại / mơ hồ, độ trễ, chỉ số trùng lặp và tỷ lệ revision cũ chỉ bằng ID/mã băm; không log văn bản Request hay PII. Việc gỡ bỏ Tag thủ công để khắc phục tiếp tục đi qua đường dẫn Admin có thẩm quyền hiện có.

### Kiểm thử và Bằng chứng Phát hành (Tests & rollout evidence)

Kiểm thử các quy tắc danh sách cho phép / phòng ban / pending / revision / phân quyền / cờ, trường DTO lạ, phê duyệt trùng lặp, đối soát khi timeout, công tắc ngắt khẩn cấp, giả mạo ID/actor/thoát nhóm thử nghiệm và từ chối Request không pending. Bằng chứng trình duyệt bao gồm: đề xuất → trạng thái → hành động kết thúc → trạng thái tắt ở 375/768/1440. Việc mở rộng thử nghiệm yêu cầu một khoảng thời gian quan sát rõ ràng, 0 lỗi `NEEDS_ATTENTION` chưa giải quyết, đạt các ngưỡng sai sót / độ trễ / trùng lặp đã thống nhất và có sự ký duyệt của chủ sở hữu kinh doanh / người phụ trách rollback.

---

## Gói hoàn chỉnh chức năng (Function Completeness Packet)

### Danh mục chức năng (Function inventory)

| Chức năng | Personas | Kết quả độc lập / Điều kiện Hoàn tất | Bằng chứng tối thiểu |
|---|---|---|---|
| Đề xuất / phân loại Tag | Operator, Chief | Gợi ý Tag trong danh sách cho phép dựa trên bằng chứng và chỉ ở dạng bản nháp | 6 unit, 4 contract, 6 integration, 7 security, 4 recovery, 3 browser cases |
| Thực thi Tag có giới hạn | Operator, Administrator | Một Request đang chờ nhận một Tag cùng phòng ban đã có qua câu lệnh sổ cái | 7 unit, 4 contract, 8 integration, 8 security, 6 recovery, 3 browser cases |
| Công tắc ngắt khẩn cấp / Giám sát thí điểm | Administrator, Chief | Nhóm thử nghiệm có thể bị tắt và các ngưỡng có thể quan sát được mà không lộ PII | 5 unit, 3 contract, 5 integration, 7 security, 5 recovery, 2 browser cases |

### Mục tiêu & Kết quả cần đạt

- Kết quả: Một nhóm thử nghiệm thí điểm được định danh có thể gán một Tag đã tồn tại sẵn vào một Request đang chờ được cấp phép sau khi có bằng chứng chính sách/phê duyệt, không có thêm năng lực thay đổi dữ liệu nào khác.
- Tiêu chí nghiệm thu: Tag trong danh sách cho phép, cùng phòng ban, trạng thái pending, revision hiện tại, quyền của operator, một lượt claim duy nhất và kiểm toán kết thúc đều vượt qua; không có sự mơ hồ nào chưa được giải quyết trong khoảng thời gian quan sát.
- Điều kiện Hoàn tất: Chủ sở hữu kinh doanh và người phụ trách rollback ký duyệt bằng chứng ngưỡng; việc gỡ bỏ Tag thủ công tiếp tục là hành vi Admin hiện có.

### Backend API

- `POST /api/v1/operator/requests/{id}/tag-proposals`, phê duyệt quản trị và `GET /api/v1/operator/requests/{id}/tag-status` sử dụng vỏ bọc dùng chung và tính bất biến khi lặp lại. Chỉ chấp nhận hành động tĩnh `apply_existing_request_tag`.
- Django khóa Request / Tag / đề xuất, xác thực cờ thí điểm / nhóm thử nghiệm, pending / revisions / phòng ban / phân quyền và thêm quan hệ M2M hiện có trong một transaction service/sổ cái nguyên tử. Request body không thể chọn actor / nhóm thử nghiệm hay bỏ qua danh sách cho phép.

### Frontend & UI/UX

- Cấu trúc component: Chi tiết Request → Các tags hiện tại → Tag gợi ý / bằng chứng → Huy hiệu nhóm thử nghiệm / chính sách → Trạng thái đề xuất → Kiểm toán kết thúc → Nút điều khiển tắt tự động hóa.
- Các trạng thái: `loading` đề xuất/trạng thái; `empty` không có gợi ý/tags hiện tại; `unavailable` cờ tính năng/nhóm thử nghiệm chưa bật; `forbidden` bị từ chối Request/Tag/nhóm thử nghiệm; `stale` revision Request/Tag bị đổi; `degraded` sự cố sidecar/sổ cái; `success` kết quả áp dụng kết thúc; `ambiguous-error` commit M2M/sổ cái chưa rõ ràng và được chuyển sang đối soát.
- Trước khi có thành công ở trạng thái cuối, Tag gợi ý tuyệt đối không bao giờ được hiển thị như đã áp dụng. Nút điều khiển tắt hỗ trợ phím bàn phím / ARIA và bố cục hiển thị tốt ở 375/768/1440.

### Thiết kế AI Agent

- Vai trò agent: Chỉ đóng vai trò bộ phân loại / gợi ý; registry công cụ chỉ trả về một đề xuất Tag trong danh sách cho phép, tuyệt đối không có công cụ thay đổi model/trường tổng quát, tạo mới, chuyển đổi, hợp nhất, gửi tin hay xóa.
- Prompt sử dụng bản tóm tắt Request được cấp phép, coi gợi ý Tag là có độ bất định và trả về bằng chứng/lý do; Django tự xác thực từng ID/revision. Ngân sách bước có giới hạn, có công tắc ngắt khẩn cấp và bắt buộc không có quyền truy cập DB/ORM/Admin/session của CRM.

### Cơ sở dữ liệu

- Tái sử dụng quan hệ M2M giữa Request và Tag hiện có; lưu trữ đề xuất / release / nhóm thử nghiệm, revision của Request/Tag, bằng chứng, hạn ngạch/đồng thời và tham chiếu sổ cái kết thúc. Không nhân bản bảng Tag hay bổ sung cơ chế tự động hóa gỡ bỏ tag.
- Seed fixtures cho: nhóm thí điểm / không thí điểm, Tag trong / ngoài danh sách cho phép, cùng / khác phòng ban, pending / không pending, dữ liệu cũ và phê duyệt trùng lặp.

### Ghi log & Khả năng quan sát (Observability)

- FE ghi log gợi ý/xem/duyệt/trạng thái/tắt/error-boundary kèm mã băm Request/Tag; BE sở hữu các sự kiện chính sách được phép/bị chặn/đã áp dụng/thất bại/đã tắt và các sự kiện sổ cái/outbox. Agent chỉ ghi log phân loại / DTO / lý do / release / ẩn danh.
- Giám sát tỷ lệ lỗi / độ trễ / bản ghi cũ / trùng lặp / mơ hồ theo ID nhóm thử nghiệm/hành động; tuyệt đối không log văn bản Request, họ tên, số điện thoại hay email.

### Kế hoạch kiểm thử (Test Plan)

- Các bộ test độc lập bao phủ danh sách cho phép, thoát khỏi cờ/nhóm thử nghiệm, chéo phòng ban, pending / revision / phân quyền, DTO lạ, prompt injection, phê duyệt trùng lặp, đối soát khi timeout/sổ cái và công tắc ngắt khẩn cấp. Số lượng tối thiểu theo bảng danh mục.
- Browser test khẳng định hiển thị phân biệt rõ giữa gợi ý và đã áp dụng, kiểm toán kết thúc và trạng thái tắt; không bài test nào được phép sửa đổi một Request không pending hay ngoài phạm vi để ép bài test pass.

### Khôi phục sự cố & Quay lui (Rollback & Recovery)

1. Tắt cờ tính năng và thu hồi nhóm thử nghiệm thí điểm / danh sách cho phép.
2. Dừng các lượt claim mới; bảo tồn các quan hệ M2M và kiểm toán đã được áp dụng.
3. Đối soát kết quả chưa rõ ràng từ sổ cái; thao tác gỡ bỏ Tag thủ công trên Admin chỉ thực hiện dưới quyền hạn hiện có.
4. Tuyệt đối không phát lại hoặc bù trừ tự động.

### Các câu hỏi mở & Điểm chưa xác định

- `[UNCERTAIN: Phòng ban thí điểm, danh sách Tag cho phép, khoảng thời gian quan sát và các ngưỡng số liệu cụ thể chưa được nêu tên]`: Chủ sở hữu kinh doanh và người phụ trách rollback phải cung cấp đầy đủ trước khi kích hoạt tự động hóa có giới hạn.
- `[CONFLICT: Kết quả của phase gọi hành động này là có thể đảo ngược (reversible), nhưng kế hoạch hiện tại cấm tự động gỡ bỏ]`: Coi tính có thể đảo ngược là việc khắc phục thủ công trên Admin, trừ khi một hành động mới được phê duyệt theo kế hoạch.

### Ma trận hợp đồng chức năng (Function contract matrix)

| Chức năng | Yêu cầu / Câu lệnh (endpoint) | Schema phản hồi / Bằng chứng | Ranh giới thẩm quyền |
|---|---|---|---|
| Đề xuất Tag | `POST /api/v1/operator/requests/{id}/tag-proposals` | Tham chiếu Request/Tag / revisions / bằng chứng → đề xuất / phán quyết allowlist | Sidecar gợi ý; Django xác thực ID và nhóm thử nghiệm |
| Thực thi Tag | `POST /api/v1/governance/proposals/{id}/approve` | Đề xuất / revision / idempotency → kết quả M2M/sổ cái cuối cùng | Chỉ `apply_existing_request_tag`; câu lệnh nguyên tử có khóa |
| Trạng thái / Công tắc ngắt | `GET /api/v1/operator/requests/{id}/tag-status` / cấu hình tắt | Trạng thái có phạm vi / thế hệ cờ → trạng thái đã áp dụng / đề xuất / đã tắt | Admin/chủ sở hữu thí điểm kiểm soát cờ; không có hành động gỡ bỏ |



---

<a id="source-plans-260926-multi-agent-crm-unified-execution-phase-15-deferred-external-tracks-md"></a>

## 📄 Phần Tài Liệu: `plans/260926-multi-agent-crm-unified-execution/phase-15-deferred-external-tracks.md`

---
phase: 15
title: "Các Luồng Tích hợp Ngoài bị Hoãn (Deferred External Tracks)"
status: pending
priority: P3
effort: "các chương trình được phê duyệt riêng"
dependencies: [13]
personas: [customer_external, operator, sales, chief, administrator]
release_gate: "kế hoạch độc lập mới được phê duyệt kèm đầy đủ bằng chứng bảo mật, E2E, vận hành và quay lui"
---

# Phase 15: Các Luồng Tích hợp Ngoài bị Hoãn (Deferred External Tracks)

## Tổng quan (Overview)

Tuyệt đối không có bất kỳ hành động triển khai mã nguồn nào trong phase này. Các mảng Marketing, VoIP và Tri thức cộng đồng / toàn cục (global/community knowledge) đều bắt buộc phải có một kế hoạch độc lập được phê duyệt riêng, có người chịu trách nhiệm, hợp đồng dịch vụ ngoài, rà soát an toàn bảo mật, giao diện người dùng / kiểm thử E2E và kịch bản vận hành (runbook) chi tiết.

## Kết quả đạt được cho người dùng (User Outcome)

Không có tính năng nào được phát hành từ phase này. Phase này giữ cho Marketing, VoIP và tri thức cộng đồng/toàn cục nằm ngoài chuỗi thực thi đang kích hoạt cho đến khi mỗi luồng sở hữu một kế hoạch bàn giao độc lập đã được rà soát bảo mật và phê duyệt riêng.

## Yêu cầu cốt lõi (Requirements)

- Tuyệt đối không bắt đầu bất kỳ thao tác thay đổi dữ liệu đối ngoại, bộ kết nối nhà cung cấp, endpoint mới hay triển khai giao diện nào chỉ từ phase này.
- Mỗi luồng phải tự định nghĩa backend/API, database, sidecar, UI/UX, sự kiện/log, các bài kiểm thử unit / contract / integration / E2E / security / recovery, tiêu chí release gate và phương án quay lui trong kế hoạch riêng của nó.
- Hành vi của bộ gửi / nhà cung cấp CRM hiện có tiếp tục giữ vai trò có thẩm quyền cho đến khi có bằng chứng thay thế đạt chuẩn.

---

## Luồng A: Marketing (UC17–18)

### Mục tiêu (Goal)

Soạn thảo phân khúc / nội dung gửi; tiến trình gửi thư hiện có chỉ thực thi đối với ảnh chụp bất biến (immutable snapshot) đã được phê duyệt.

### Công việc Bắt buộc (Required Work)

- Tiêu chí phân khúc có phạm vi từ server; không tự bịa ra trường phân tầng hay trường chặn gửi.
- Ảnh chụp bao gồm: chủ sở hữu/tài khoản, mã băm/số lượng người nhận, kết quả kiểm tra hủy đăng ký/danh sách đen, nội dung/tệp đính kèm/revision template hiển thị cuối cùng, danh tính người phê duyệt và khóa idempotency của chiến dịch.
- Các model hiện có `MailingOut`, `MassContact`, `EmlAccountsQueue` tiếp tục giữ thẩm quyền cho đến khi có bằng chứng về rào chắn ghi outbox và phát lại an toàn.

### Bằng chứng / Gate / Quay lui (Evidence/Gate/Rollback)

Kiểm thử phạm vi chủ sở hữu, từ chối nhận thư (opt-out), trôi dạt ảnh chụp (snapshot drift), phát trùng lặp, đối soát tiến trình gửi và từ chối gửi. Dừng bộ kết nối / cấu hình; tuyệt đối không bao giờ phát lại cho người nhận chưa chắc chắn.

---

## Luồng B: VoIP (UC15–16)

### Mục tiêu (Goal)

Xem ngữ cảnh người gọi ở chế độ chỉ đọc, sau đó sinh bản nháp bản ghi âm cuộc gọi; chỉ thay đổi dữ liệu CRM khi có sự phê duyệt của con người.

### Công việc Bắt buộc (Required Work)

Xác minh chữ ký / IP → Sự kiện/cuộc gọi duy nhất → Đưa vào hàng đợi an toàn chống phát lại → Bản ghi âm/bản ghi chữ đã được ẩn danh → Tra cứu/bản nháp được cấp quyền → Phê duyệt. Bắt buộc phải rà soát: sự đồng ý của khách hàng, thời hạn lưu trữ, model chuyển giọng nói thành văn bản (STT), chất lượng, tính pháp lý và tải hệ thống.

### Bằng chứng / Gate / Quay lui (Evidence/Gate/Rollback)

Kiểm thử chữ ký không hợp lệ, phát lại, sai định dạng, phân quyền, ẩn danh dữ liệu, thử lại của provider, không thay đổi dữ liệu và kiểm thử tải. Công tắc ngắt khẩn cấp bộ kết nối; không phát lại các cuộc gọi không chắc chắn.

---

## Luồng C: Tri thức Toàn cục / Cộng đồng (UC09)

### Mục tiêu (Goal)

Chỉ xem xét các phương pháp Global / Leiden / Community sau khi độ an toàn của truy xuất cục bộ (local retrieval) đã được chứng minh đầy đủ.

### Công việc Bắt buộc (Required Work)

Phê duyệt kho ngữ liệu độc lập, schema báo cáo/cộng đồng, chính sách phạm vi, ngân sách chi phí, rà soát DPA / quyền riêng tư, dữ liệu đánh giá và cơ chế chuyển tiếp phân tầng.

### Bằng chứng / Gate / Quay lui (Evidence/Gate/Rollback)

Kiểm thử rò rỉ dữ liệu, tóm tắt cũ, thu hồi quyền, chi phí, độ trễ và quay lui con trỏ. Không mở endpoint hay giao diện trước khi được phê duyệt; thao tác tắt con trỏ/cấu hình phải bảo tồn toàn bộ bằng chứng.

---

## Quy tắc Chung (Common Rule)

Giao diện đã xây dựng ở các phase trước không cấp phép tự động bắt đầu bất kỳ luồng nào ở đây. Mỗi luồng đều cần một kế hoạch phê duyệt mới, có tên người phụ trách bảo mật / nghiệp vụ, kiểm thử E2E trình duyệt, kịch bản vận hành và gate bàn giao rõ ràng.

---

## Chi tiết gói thực thi cho các kế hoạch tương lai

Phase 15 là một ranh giới phê duyệt, không phải một sprint triển khai giữ chỗ. Khi một luồng được cấp phép, bắt buộc phải tạo một kế hoạch riêng sao chép gói sau và điền đầy đủ mọi mục trước khi viết code:

- **Kết quả sản phẩm / Persona:** Actor chính xác, tác động tới khách hàng, trạng thái triển khai ban đầu và ranh giới an toàn vĩnh viễn.
- **Điểm neo hiện trạng (AS-IS):** Các file hiện tại, hợp đồng provider, hàng đợi, model, test và các lỗ hổng về quyền / phát lại đã biết.
- **Backend / API:** Các DTO chiều vào/ra có phiên bản, xác thực/chữ ký, idempotency key, bộ phân giải phạm vi, bảng phân loại lỗi, quy tắc tần suất/thời hạn/thử lại và hành vi không tác dụng phụ khi dữ liệu sai định dạng.
- **Cơ sở dữ liệu:** Định danh sự kiện/tin nhắn từ provider, nguồn/revision bất biến, sự đồng thuận/thời hạn lưu trữ, outbox/sổ cái, ràng buộc duy nhất, chỉ mục và migration/backfill/quay lui.
- **Sidecar / Agent:** Ngữ cảnh tối thiểu đã làm sạch, registry công cụ, provider/model/release, hành vi kiểm soát của con người, lưu trữ checkpoint và phòng thủ prompt injection.
- **UI / UX:** Giao diện quản trị Admin cùng giao diện nhân sự, các trạng thái loading/empty/blocked/degraded/ambiguous, bằng chứng/diff, xác nhận, a11y, đa ngôn ngữ và bằng chứng trình duyệt responsive.
- **Sự kiện / Logs:** Vỏ bọc chuẩn tắc, quyền sở hữu producer/consumer, phân loại ẩn danh, ID correlation/causation/trace, loại trừ PII, lưu trữ và dashboard cảnh báo.
- **Kiểm thử / Gates:** Unit, contract, integration, concurrency, security, privacy, recovery, đánh giá tải/chất lượng và browser E2E với các ngưỡng cụ thể.
- **Vận hành / Quay lui:** Người phụ trách, công tắc dừng khẩn cấp, xoay vòng chứng thực provider, sao lưu/phục hồi, cách ly phát lại, xử lý tác động đối ngoại mơ hồ và bằng chứng bắt buộc để mở rộng nhóm người dùng.

Các nguyên tắc bất biến riêng biệt cho từng luồng: Marketing phải đóng băng một ảnh chụp đã duyệt về nội dung / danh sách chặn / người nhận trước khi tiến trình gửi thư cũ phát lệnh; VoIP phải xác minh chữ ký / IP và tính duy nhất của sự kiện provider trước khi đưa vào hàng đợi và bắt buộc con người duyệt thay đổi CRM; Tri thức toàn cục/cộng đồng phải sử dụng kho ngữ liệu được cấp phép độc lập và được rà soát con trỏ/đánh giá/chi phí. Tuyệt đối không kích hoạt route, bộ kết nối provider hay giao diện chỉ vì một phase trước đó đã tạo một vị trí điều hướng trống.

---

## Gói hoàn chỉnh chức năng (Function Completeness Packet)

### Danh mục chức năng (Function inventory)

| Chức năng | Personas | Kết quả độc lập / Điều kiện Hoàn tất | Bằng chứng tối thiểu |
|---|---|---|---|
| Soạn thảo phân khúc / nội dung Marketing | Administrator, Chief, Sales | Bản nháp có phạm vi kèm bằng chứng danh sách chặn; không gây thay đổi tiến trình gửi | 5 unit, 3 contract, 5 integration, 6 security, 3 recovery, 2 browser cases trong kế hoạch tương lai |
| Phát lệnh chiến dịch Marketing | Chief, Administrator, Khách hàng / Bên ngoài | Ảnh chụp phê duyệt được đóng băng và tiến trình gửi cũ phát lệnh an toàn chống phát lại | 6 unit, 4 contract, 7 integration, 8 security, 6 recovery, 3 browser cases trong kế hoạch tương lai |
| Bật thông tin người gọi / Bản nháp ghi âm VoIP | Operator, Sales, Khách hàng / Bên ngoài | Sự kiện provider đã xác minh và bản nháp được cấp quyền; không thay đổi CRM khi chưa duyệt | 6 unit, 4 contract, 7 integration, 8 security, 6 recovery, 3 browser cases trong kế hoạch tương lai |
| Tri thức toàn cục / cộng đồng | Sales, Operator, Chief, Administrator | Kho ngữ liệu / con trỏ / đánh giá được cấp phép độc lập; không vượt qua ACL cục bộ | 6 unit, 4 contract, 7 integration, 8 security, 6 recovery, 3 browser cases trong kế hoạch tương lai |

### Mục tiêu & Kết quả cần đạt

- Kết quả: Không có tính năng Phase 15 nào được phát hành. Mỗi luồng trong tương lai nhận một kế hoạch độc lập được duyệt với kết quả đo lường được, người phụ trách, gói chi tiết API/DB/agent/UI/log/test/recovery và gate riêng.
- Tiêu chí nghiệm thu: Không kích hoạt bộ kết nối ngoài, provider, route, giao diện hay thay đổi dữ liệu nào từ phase này; hành vi của tiến trình gửi thư / VoIP hiện có tiếp tục giữ vai trò thẩm quyền.
- Điều kiện Hoàn tất: Kế hoạch mới được phê duyệt, có tên người phụ trách bảo mật / kinh doanh / rollback, bằng chứng trình duyệt, kịch bản vận hành và các ngưỡng phát hành cho luồng đã chọn.

### Backend API

- Không có endpoint Phase 15 nào hoạt động. Các kế hoạch tương lai phải chỉ định rõ chữ ký/xác thực, method/path, request/response DTO, idempotency, phạm vi, tần suất/thời hạn/thử lại và vỏ bọc lỗi dùng chung trước khi viết code.
- API phát chiến dịch Marketing, tiếp nhận sự kiện VoIP và kho ngữ liệu cộng đồng phải dừng xử lý ngay lập tức (fail-closed) khi dữ liệu sai định dạng / trùng lặp / không được phép; các tác động bên ngoài chưa chắc chắn trở thành `NEEDS_ATTENTION`, tuyệt đối không thử lại mù quáng.

### Frontend & UI/UX

- Trạng thái UI hiện tại là `unavailable` cho cả ba luồng; không hiển thị các nút kêu gọi hành động giữ chỗ giả vờ như tính năng đã hoàn thành. Các kế hoạch tương lai phải định nghĩa phân cấp component/trang, bằng chứng/phê duyệt và tương tác kiểm soát của con người.
- Bắt buộc phải có đủ 8 trạng thái trong từng kế hoạch tương lai: `loading`, `empty`, `unavailable`, `forbidden`, `stale`, `degraded`, `success`, `ambiguous-error`; yêu cầu responsive 375/768/1440, phím tắt, focus và ARIA trước khi phát hành.

### Thiết kế AI Agent

- Không có công cụ/agent sidecar nào được kích hoạt bởi Phase 15. Các agent tương lai cho Marketing / VoIP / Tri thức Toàn cục phải chỉ định rõ system prompt, ngữ cảnh đã làm sạch, registry tĩnh, không truy cập DB/ORM/Admin/session của CRM, ranh giới checkpoint, công tắc ngắt khẩn cấp và ngân sách có giới hạn.
- `[UNCERTAIN: Hợp đồng provider, sự đồng thuận/lưu trữ, chất lượng model, khu vực/DPA và chi phí phụ thuộc vào từng luồng]`: Tuyệt đối không suy diễn cam kết của provider từ các tài liệu hiện tại.

### Cơ sở dữ liệu

- Không tạo bảng mới hay migration nào cho Phase 15. Marketing tương lai phải dùng một ảnh chụp phê duyệt bất biến; VoIP phải dùng định danh cuộc gọi/sự kiện provider duy nhất, tham chiếu ghi âm/bản ghi chữ và chính sách lưu trữ; Tri thức Toàn cục phải sử dụng các bảng kho ngữ liệu / con trỏ / đánh giá được cấp phép độc lập.
- Các thành phần hiện có: `MailingOut`, `MassContact`, `EmlAccountsQueue`, Zadarma webhook và `Paragraph`/`Product` cục bộ tiếp tục là nguồn chân lý cho đến khi kế hoạch tương lai vượt qua bằng chứng migration/tương đương.

### Ghi log & Khả năng quan sát (Observability)

- FE chỉ ghi log trạng thái không khả dụng / điều hướng; không ghi dữ liệu thô của khách hàng hay provider. BE tương lai ghi log chữ ký/sự kiện/ảnh chụp/phê duyệt/phát lệnh/phát lại và Agent ghi log provider/công cụ/chính sách/đề xuất kèm các ID event / schema / release / correlation / causation / trace.
- Ẩn danh danh sách người nhận, số điện thoại, URL ghi âm, bản ghi chữ, thông tin xác thực, prompt và văn bản cộng đồng/riêng tư; định nghĩa thời hạn lưu trữ và kiểm toán theo từng người nhận/provider trước khi kích hoạt.

### Kế hoạch kiểm thử (Test Plan)

- Không có bài kiểm thử tính năng đang hoạt động nào đóng vai trò release gate trong Phase 15. Mỗi kế hoạch tương lai bắt buộc phải đáp ứng số lượng tối thiểu trong danh mục chức năng và bao gồm các ca kiểm thử unit, contract, integration/transaction, security/prompt-injection/replay, recovery/provider mơ hồ và browser thực tế.
- Marketing phải kiểm thử hủy đăng ký / danh sách đen / nội dung đóng băng / phát lại; VoIP kiểm thử chữ ký / IP / phát lại / ẩn danh / phê duyệt của con người; Tri thức Toàn cục kiểm thử ACL / thu hồi / dữ liệu cũ / chi phí / độ trễ / quay lui con trỏ.

### Khôi phục sự cố & Quay lui (Rollback & Recovery)

1. Duy trì trạng thái vô hiệu hóa cho từng luồng và bảo tồn hành vi của nhà cung cấp/tiến trình gửi hiện có.
2. Đối với một luồng đã được phê duyệt trong tương lai, phải định nghĩa rõ công tắc ngắt thông tin xác thực, dừng bộ kết nối, quay lui ảnh chụp/con trỏ và cách ly tác động mơ hồ trước khi kích hoạt.
3. Tuyệt đối không bao giờ phát lại tự động cho người nhận, cuộc gọi hay tin nhắn bên ngoài chưa chắc chắn.
4. Bảo tồn dữ liệu kiểm toán / bằng chứng bất biến theo đúng chính sách lưu trữ / lưu giữ pháp lý.

### Các câu hỏi mở & Điểm chưa xác định

- `[UNCERTAIN: Chưa có luồng nào có chủ sở hữu được duyệt, hợp đồng provider, chính sách đồng thuận/lưu trữ, SLO hay nhóm thử nghiệm triển khai]`: Phase 15 tiếp tục ở trạng thái bị hoãn.
- `[CONFLICT: Tài liệu marketing/VoIP mô tả các tích hợp mục tiêu trong khi mã nguồn chỉ chứng minh hành vi của tiến trình gửi/webhook hiện tại]`: Hành vi hiện tại tiếp tục giữ vai trò có thẩm quyền cho đến khi một kế hoạch mới được phê duyệt.

### Ma trận hợp đồng chức năng (Function contract matrix)

| Chức năng | Yêu cầu / Câu lệnh (endpoint tương lai) | Yêu cầu schema phản hồi / Bằng chứng | Ranh giới thẩm quyền trước khi có phê duyệt riêng |
|---|---|---|---|
| Soạn thảo / phát lệnh Marketing | `[UNCERTAIN: route tương lai]` | Bản nháp phân khúc/nội dung; kết quả phát lệnh ảnh chụp đã đóng băng kèm bằng chứng danh sách chặn | Tiến trình gửi hiện có giữ thẩm quyền; không có endpoint nào hoạt động |
| Bật thông tin người gọi / Bản ghi chữ VoIP | `[UNCERTAIN: route tương lai]` | Sự kiện provider đã ký / tham chiếu cuộc gọi → ngữ cảnh/bản nháp được cấp quyền | Không thay đổi CRM hay hành động bên ngoài trước khi con người duyệt |
| Tri thức toàn cục / cộng đồng | `[UNCERTAIN: route tương lai]` | DTO kho ngữ liệu / truy vấn / con trỏ / đánh giá kèm ACL riêng biệt | Không có kho ngữ liệu toàn cục hoặc vượt qua ACL cục bộ |

### Tương thích với Tài liệu Hướng dẫn bị Hoãn

Các kế hoạch Marketing tương lai bắt buộc phải bảo tồn: lựa chọn tài khoản gửi theo từng chủ sở hữu, cá nhân hóa HTML / revision template, URL hủy đăng ký, giới hạn tần suất gửi (rate limiting), danh sách đen / danh sách chặn, thống kê trả về (bounce) / mở thư / hủy đăng ký và hành vi của `MailingOut` / `MassContact` hiện có. Các kế hoạch VoIP tương lai phải bao phủ rõ ràng: cấu hình gọi/kết nối trên trình duyệt của Zadarma, webhook kết thúc cuộc gọi có ký số, bật thông tin người gọi (screen-pop), xử lý ghi âm / `NOTIFY_RECORD`, sự đồng thuận bản ghi chữ / ẩn danh dữ liệu và các liên kết trình nhắn tin mạng xã hội (Zalo / WhatsApp / Telegram / Viber) chỉ sau khi có sự chấp thuận về nhà cung cấp và bảo mật. Đây là các yêu cầu tài liệu dành cho các kế hoạch tương lai, không phải các năng lực được kích hoạt tại phase này.



---
