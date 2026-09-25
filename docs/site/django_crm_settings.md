## Cấu Hình Cài Đặt Django CRM

Cấu hình dự án nằm trong tệp `webcrm/settings.py` (*xem trực tiếp trên [GitHub](https://github.com/NotJimmy97/crm-with-multi-agent-system/blob/main/webcrm/settings.py){target="_blank"}*).

!!! Important "Quy tắc cú pháp"
    Cú pháp trong tệp cấu hình phải tuân thủ nghiêm ngặt chuẩn ngôn ngữ [<img src="../icons/python-logo.svg" alt="python logo" width="30" height="30"> Python](https://www.python.org/){target="_blank"}.

Tệp cấu hình được chia thành hai phần chính:
- **Cấu hình chuẩn của Django Framework** (danh sách chi tiết tại [Tài liệu chính thức của Django](https://docs.djangoproject.com/en/dev/ref/settings/){target="_blank"}).
- **Cấu hình riêng của hệ thống CRM**: Được giải thích chi tiết trong phần bình luận trực tiếp bên cạnh từng tham số.

Phần lớn các tham số cấu hình có thể giữ nguyên giá trị mặc định cho môi trường phát triển (Development). Khi đưa lên máy chủ sản xuất (Production), cần điều chỉnh các tham số kết nối cơ sở dữ liệu `DATABASES`, cấu hình gửi thư `EMAIL_HOST` và thông tin quản trị viên `ADMINS`.

### Cấu Hình Cơ Sở Dữ Liệu (DATABASES)

Khai báo thông số kết nối CSDL trong biến `DATABASES`. Tài khoản người dùng cơ sở dữ liệu cần được cấp quyền tạo và xóa bảng để phục vụ việc chạy migration và kiểm thử tự động.

#### Cấu hình MySQL
<img src="../icons/mysql_logo.svg" alt="mysql logo" width="30" height="30"> Đối với MySQL, khuyến nghị:
- Thiết lập bảng múi giờ (timezone table).
- Đặt bảng mã mở rộng:
  - Bảng mã (charset): `utf8mb4`
  - So chiếu (collation): `utf8mb4_general_ci`
- Nếu gặp lỗi tổng hợp dữ liệu khi chạy test, điều chỉnh `sql_mode` chứa `ONLY_FULL_GROUP_BY`.

#### Cấu hình PostgreSQL
<img src="../icons/postgresql_logo.svg" alt="postgresql logo" width="30" height="30"> Đối với PostgreSQL:
- Cài đặt gói kết nối:
  ```bash
  pip install psycopg[binary]
  ```
- Cấu hình múi giờ sang `'UTC'` (khi `USE_TZ = True`).
- Thiết lập mức độ cô lập giao dịch: `default_transaction_isolation: 'read committed'`.

### Cấu Hình Máy Chủ Gửi Thư (EMAIL_HOST)

Hệ thống cần máy chủ SMTP để gửi thông báo công việc và triển khai chiến dịch email marketing:
- `EMAIL_HOST`: Địa chỉ máy chủ SMTP (ví dụ: `smtp.gmail.com`).
- `EMAIL_PORT`: Cổng kết nối (thường là 587 cho TLS hoặc 465 cho SSL).
- `EMAIL_HOST_USER`: Tên đăng nhập hòm thư hệ thống.
- `EMAIL_HOST_PASSWORD`: Mật khẩu ứng dụng (App Password).
- `EMAIL_USE_TLS` hoặc `EMAIL_USE_SSL`: Đặt `True` tương ứng với phương thức mã hóa.

### Danh Sách Quản Trị Viên (ADMINS)

Khai báo danh sách người nhận thông báo khẩn cấp khi hệ thống gặp sự cố mã lỗi 500:

```python
ADMINS = [
    ("Jimmy", "nhattunguyen97@gmail.com"),
]
```
