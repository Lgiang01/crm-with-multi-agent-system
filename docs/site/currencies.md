## Quản Lý Tiền Tệ & Tỷ Giá Hối Đoái

<span style="font-size: 25px; color: #23949f">VND, USD, EUR, GBP, JPY...</span>

Hệ thống CRM hỗ trợ quản lý đa tiền tệ toàn diện cho các hoạt động thanh toán và báo cáo doanh thu tài chính.

### Thiết Lập Tiền Tệ Quốc Gia & Tiền Tệ Báo Cáo
- Doanh nghiệp có thể thiết lập đồng tiền cơ sở quốc gia (ví dụ: `VND`) và tiền tệ cho báo cáo phân tích tiếp thị (ví dụ: `USD`).
- Điều này cho phép Ban Giám đốc dễ dàng chuyển đổi góc nhìn báo cáo phân tích theo loại ngoại tệ mong muốn.

### Cập Nhật Tỷ Giá Tự Động
Người dùng có thể cập nhật tỷ giá thủ công hoặc cấu hình dịch vụ backend để tự động lấy tỷ giá hàng ngày từ Ngân hàng Trung ương hoặc các cổng tài chính:
- Tệp cấu hình backend đặt tại thư mục: `crm/backends/`
- Khai báo tên lớp backend trong biến cài đặt: `LOAD_RATE_BACKEND`
