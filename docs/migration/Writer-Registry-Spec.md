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
