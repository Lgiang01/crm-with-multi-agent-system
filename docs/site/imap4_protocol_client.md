## Ứng Dụng Khách Giao Thức IMAP4 & Xác Thực OAuth2

Hệ thống **[crm-with-multi-agent-system](https://github.com/NotJimmy97/crm-with-multi-agent-system/){target="_blank"}** sử dụng ứng dụng khách giao thức IMAP4 để đồng bộ, xem, nhập và quản lý thư điện tử trực tiếp từ máy chủ email của nhà cung cấp dịch vụ.

### Cơ Chế Đồng Bộ IMAP4
- Hệ thống định kỳ kết nối tới máy chủ IMAP để quét các thư mới.
- Tự động nhận diện mã Ticket định dạng đặc biệt trong tiêu đề thư (ví dụ: `[#tWRMaat3n8Y]`) để phân loại chính xác thư vào hồ sơ Cơ hội (Deal) hoặc Yêu cầu (Request) tương ứng.

### Cấu Hình Xác Thực Hai Lớp OAuth 2.0 (Gmail / Microsoft 365)
Đối với các nhà cung cấp hòm thư yêu cầu xác thực bảo mật OAuth2 hiện đại:
1. Đăng ký ứng dụng trên Google Cloud Console hoặc Azure Portal để nhận **Client ID** và **Client Secret**.
2. Khai báo các khóa xác thực trong cấu hình `webcrm/settings.py`.
3. Nhấn nút "Nhận mã thông báo OAuth2" trên giao diện tài khoản email trong CRM để hoàn tất liên kết bảo mật an toàn mà không cần lưu trữ mật khẩu gốc.
