# Hướng Dẫn Cài Đặt & Cấu Hình crm-with-multi-agent-system

## Mục Lục

- [1. Giới thiệu tổng quan](#1-gioi-thieu-tong-quan)
- [2. Cài đặt dự án](#2-cai-dat-du-an)
  - [Sao chép mã nguồn (Clone repository)](#sao-chep-ma-nguon-clone-repository)
  - [Cài đặt các gói phụ thuộc](#cai-dat-cac-goi-phu-thuoc)
- [3. Cấu hình thiết lập hệ thống (Settings)](#3-cau-hinh-thiet-lap-he-thong-settings)
  - [Cấu hình cơ sở dữ liệu (DATABASES)](#cau-hinh-co-so-du-lieu-databases)
  - [Cấu hình máy chủ thư điện tử (EMAIL_HOST)](#cau-hinh-may-chu-thu-dien-tu-email_host)
  - [Cấu hình quản trị viên (ADMINS)](#cau-hinh-quan-tri-vien-admins)
- [4. Kiểm thử hệ thống và cơ sở dữ liệu](#4-kiem-thu-he-thong-va-co-so-du-lieu)
- [5. Nạp dữ liệu khởi tạo mặc định](#5-nap-du-lieu-khoi-tao-mac-dinh)
- [6. Khởi chạy CRM trên máy chủ phát triển](#6-khoi-chay-crm-tren-may-chu-phat-trien)
- [7. Truy cập cổng CRM và cổng Quản trị](#7-truy-cap-cong-crm-va-cong-quan-tri)
- [8. Khai báo tên miền CRM](#8-khai-bao-ten-mien-crm)
- [9. Cập nhật phần mềm CRM](#9-cap-nhat-phan-mem-crm)
- [10. Bản địa hóa và dịch giao diện đa ngôn ngữ](#10-ban-dia-hoa-va-dich-giao-dien-da-ngon-ngu)
- [11. Hệ thống trợ giúp tích hợp](#11-he-thong-tro-giup-tich-hop)
- [12. Thêm và quản lý người dùng](#12-them-va-quan-ly-nguoi-dung)
  - [Quyền hạn đối tượng](#quyen-han-doi-tuong)
  - [Các nhóm vai trò (Roles)](#cac-nhom-vai-tro-roles)
  - [Phòng ban (Departments)](#phong-ban-departments)
- [13. Thiết lập tiếp nhận yêu cầu thương mại](#13-thiet-lap-tiep-nhan-yeu-cau-thuong-mai)
  - [Nguồn tiếp nhận tiềm năng (Lead Sources)](#nguon-tiep-nhan-tiem-nang-lead-sources)
  - [Tích hợp biểu mẫu liên hệ Website](#tich-hop-bieu-mau-lien-he-website)
  - [Bảo vệ bằng Google reCAPTCHA v3](#bao-ve-bang-google-recaptcha-v3)
  - [Định vị địa lý đối tác bằng IP (GeoIP2)](#dinh-vi-dia-ly-doi-tac-bang-ip-geoip2)
- [14. Cấu hình tài khoản email nhân viên](#14-cau-hinh-tai-khoan-email-nhan-vien)
- [15. Ứng dụng khách IMAP4 và xác thực OAuth 2.0](#15-ung-dung-khach-imap4-va-xac-thuc-oauth-20)
- [16. Danh mục sản phẩm & dịch vụ](#16-danh-muc-san-pham--dich-vu)
- [17. Quản lý tiền tệ và tỷ giá](#17-quan-ly-tien-te-va-ty-gia)
- [18. Email Marketing hàng loạt (Massmail)](#18-email-marketing-hang-loat-massmail)
- [19. Tổng đài thoại VoIP và tin nhắn đa kênh](#19-tong-dai-thoai-voip-va-tin-nhan-da-kenh)

---

## 1. Giới Thiệu Tổng Quan

**[crm-with-multi-agent-system](https://github.com/NotJimmy97/crm-with-multi-agent-system/)** là nền tảng Quản trị Quan hệ Khách hàng mã nguồn mở với giao diện web trực quan. Hệ thống được xây dựng trên nền tảng Django Admin và ngôn ngữ Python 3.12+, tích hợp kiến trúc Multi-Agent AI 9 Agent chuyên biệt.

Dự án bao gồm 4 phân hệ chính:
- **CÔNG VIỆC (TASKS)**: Quản lý công việc phân cấp, dự án và tờ trình nội bộ (Memos).
- **CRM LÕI (CRM)**: Quản trị chu trình bán hàng từ Yêu cầu (Request), Tiềm năng (Lead), Khách hàng, Cơ hội (Deal) đến Thanh toán và Giao hàng.
- **PHÂN TÍCH (ANALYTICS)**: Báo cáo phễu bán hàng (Sales Funnel), dự báo thu nhập và chuyển đổi doanh số.
- **TIẾP THỊ EMAIL (MASS MAIL)**: Gửi email marketing tự động theo hạn ngạch an toàn.

---

## 2. Cài Đặt Dự Án

### Yêu cầu môi trường
- Python 3.10+ (khuyến nghị Python 3.12 trở lên)
- Hệ quản trị CSDL: PostgreSQL 14+, MySQL 8.0.11+ hoặc SQLite (phát triển thử nghiệm)

### Sao chép mã nguồn (Clone repository)
```bash
git clone https://github.com/NotJimmy97/crm-with-multi-agent-system.git
cd crm-with-multi-agent-system
```

### Cài đặt các gói phụ thuộc
Khởi tạo và kích hoạt môi trường ảo:
```bash
# Linux / macOS
python3 -m venv .venv
source .venv/bin/activate

# Windows
py -m venv .venv
.venv\Scripts\activate
```

Cài đặt danh sách thư viện từ `requirements.txt`:
```bash
pip install -U pip
pip install -r requirements.txt
```

---

## 3. Cấu Hình Thiết Lập Hệ Thống (Settings)

Tệp cấu hình chính đặt tại: `webcrm/settings.py`.  
Khuyến nghị lưu cấu hình ghi đè môi trường cục bộ trong `webcrm/local_settings.py`.

### Cấu hình cơ sở dữ liệu (DATABASES)
Cấu hình tham số kết nối PostgreSQL hoặc MySQL:
```python
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': 'crm_db',
        'USER': 'crm_user',
        'PASSWORD': 'your_secure_password',
        'HOST': 'localhost',
        'PORT': '5432',
    }
}
```

### Cấu hình máy chủ thư điện tử (EMAIL_HOST)
Khai báo cổng SMTP để hệ thống gửi thông báo và email nghiệp vụ:
```python
EMAIL_HOST = 'smtp.gmail.com'
EMAIL_PORT = 587
EMAIL_USE_TLS = True
EMAIL_HOST_USER = 'your_company@gmail.com'
EMAIL_HOST_PASSWORD = 'your_app_password'
```

### Cấu hình danh sách Quản trị viên (ADMINS)
```python
ADMINS = [
    ("Jimmy", "nhattunguyen97@gmail.com"),
]
```

---

## 4. Kiểm Thử Hệ Thống và Cơ Sở Dữ Liệu

Chạy bộ unit test tích hợp sẵn (~90% độ bao phủ mã nguồn):
```bash
python manage.py test tests/ --noinput
```

---

## 5. Nạp Dữ Liệu Khởi Tạo Mặc Định

Áp dụng cấu trúc bảng CSDL và nạp dữ liệu ban đầu:
```bash
python manage.py migrate
python manage.py createsuperuser
```

---

## 6. Khởi Chạy CRM Trên Máy Chủ Phát Triển

```bash
python manage.py runserver
```
CRM sẽ lắng nghe tại `http://127.0.0.1:8000`.

---

## 7. Truy Cập Cổng CRM và Cổng Quản Trị

- **Cổng CRM cho người dùng nghiệp vụ & nhân viên kinh doanh**:  
  `http://127.0.0.1:8000/vi/123/` (sử dụng tài khoản nhân viên)
- **Cổng Quản trị dành cho Superuser**:  
  `http://127.0.0.1:8000/vi/456-admin/` (sử dụng tài khoản superuser)

---

## 8. Khai Báo Tên Miền CRM

1. Trong trang Admin: `Sites > Sites`, thêm site và khai báo tên miền chính xác.
2. Trong `webcrm/settings.py`, thêm tên miền vào danh sách `ALLOWED_HOSTS`.

---

## 9. Cập Nhật Phần Mềm CRM

1. Tách cấu hình riêng vào `webcrm/local_settings.py`.
2. Kéo mã nguồn mới từ Git.
3. Chạy lệnh migrate: `python manage.py migrate --settings=webcrm.local_settings`
4. Thu thập static files: `python manage.py collectstatic --noinput --settings=webcrm.local_settings`

---

## 10. Bản Địa Hóa và Dịch Giao Diện Đa Ngôn Ngữ

Hệ thống hỗ trợ hơn 20 ngôn ngữ qua hệ thống `gettext`. Để cập nhật bản dịch:
```bash
python manage.py makemessages -l vi
python manage.py compilemessages
```

---

## 11. Hệ Thống Trợ Giúp Tích Hợp

- Chú giải công cụ (Tooltip) tự động bật khi rê chuột qua biểu tượng.
- Biểu tượng dấu hỏi `(?)` tại góc phải điều hướng đến tài liệu nghiệp vụ chi tiết của từng trang.

---

## 12. Thêm và Quản Lý Người Dùng

Phân quyền chặt chẽ theo 4 quyền: Thêm, Xem, Sửa, Xóa và các nhóm vai trò nghiệp vụ:
- `chiefs`: Ban Giám đốc
- `managers`: Nhân viên Kinh doanh
- `operators`: Nhân viên Tiếp nhận yêu cầu
- `co-workers`: Nhân sự nội bộ làm việc với Công việc (Tasks)
- `task_operators`: Điều phối viên Công việc
- `accountants`: Kế toán viên

Tạo phòng ban tại `(ADMIN) Home > Common > Departments` để phân nhóm nhân sự tự động.

---

## 13. Thiết Lập Tiếp Nhận Yêu Cầu Thương Mại

- **Tiếp nhận tự động qua POST API**: Endpoint `/vi/add-request/`
- **Nhúng Form qua iFrame**: `https://<domain>/vi/contact-form/<uuid>/`
- **Google reCAPTCHA v3**: Cấu hình `GOOGLE_RECAPTCHA_SITE_KEY` và `GOOGLE_RECAPTCHA_SECRET_KEY`
- **GeoIP2 Geolocation**: Đặt CSDL MaxMind vào `media/geodb/` và bật `GEOIP = True`

---

## 14. Cấu Hình Tài Khoản Email Nhân Viên

Tại `(ADMIN) Home > Mass mail > Email Accounts`:
- Đánh dấu `Main` cho tài khoản gửi thư chính của nhân viên.
- Đánh dấu `Massmail` nếu dùng cho gửi chiến dịch tiếp thị.
- Đánh dấu `Do import` để hệ thống tự động quét và nhập thư từ khách hàng.

---

## 15. Ứng Dụng Khách IMAP4 và Xác Thực OAuth 2.0

Hỗ trợ đồng bộ thư 2 chiều tự động qua IMAP4 và giao thức bảo mật OAuth 2.0 hiện đại đối với Gmail và Microsoft 365.

---

## 16. Danh Mục Sản Phẩm & Dịch Vụ

- `(ADMIN) Home > Crm > Product categories`: Khởi tạo cây danh mục sản phẩm.
- `(ADMIN) Home > Crm > Products`: Khai báo giá bán, thuế suất, phân loại hàng hóa hoặc dịch vụ.

---

## 17. Quản Lý Tiền Tệ và Tỷ Giá

Hỗ trợ giao dịch đa tiền tệ. Cấu hình dịch vụ cập nhật tỷ giá tự động qua backend trong `crm/backends/` và biến cấu hình `LOAD_RATE_BACKEND`.

---

## 18. Email Marketing Hàng Loạt (Massmail)

Chiến dịch tiếp thị email hàng loạt tự động, kiểm soát hạn ngạch gửi theo giờ tránh rơi vào Blacklist của các nhà cung cấp dịch vụ thư tín.

---

## 19. Tổng Đài Thoại VoIP và Tin Nhắn Đa Kênh

Tích hợp tổng đài thoại IP Zadarma (`voip/settings.py`) hỗ trợ gọi trực tiếp từ CRM và kết nối tin nhắn nhanh qua Zalo, WhatsApp, Telegram.
