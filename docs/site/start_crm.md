# Khởi Chạy CRM Bằng Máy Chủ Tích Hợp

!!! Note "Lưu ý an toàn"
    Không sử dụng máy chủ thử nghiệm tích hợp này cho môi trường vận hành thực tế (Production) có kết nối ra Internet công cộng.  
    Máy chủ này chỉ phục vụ cho việc phát triển, kiểm thử trên máy tính cá nhân hoặc trong mạng nội bộ (Intranet).

Máy chủ tích hợp chỉ hoạt động khi cờ cấu hình `DEBUG = True` (mặc định trong tệp settings).

## Chạy CRM trên máy cục bộ (localhost)

```bash
python manage.py runserver
```

Khi đó, CRM sẽ lắng nghe tại địa chỉ `http://127.0.0.1:8000` (localhost cổng 8000).  
*Lưu ý:* Nếu bạn mở thẳng trang gốc `http://127.0.0.1:8000/`, hệ thống sẽ trả về lỗi hoặc chuyển hướng an toàn. Địa chỉ truy cập chính xác được mô tả chi tiết tại mục [Truy cập giao diện CRM và trang Quản trị](#truy-cap-giao-dien-crm-va-trang-quan-tri) dưới đây.

Trong quá trình khởi động, bạn có thể thấy thông báo log:  
`Another instance is already running, quitting.`  
Đây là hành vi hoàn toàn bình thường. Hệ thống CRM tự động phát hiện và ngăn chặn việc khởi chạy trùng lặp các tiến trình nền độc lập để bảo đảm toàn vẹn dữ liệu.

## Chạy CRM trên địa chỉ IP và Cổng mạng nội bộ cụ thể

Nếu cần cung cấp quyền truy cập CRM cho các máy tính khác trong mạng nội bộ (mạng LAN/Intranet), hãy chỉ định địa chỉ IP card mạng của máy chủ và cổng mong muốn:

```bash
python manage.py runserver 192.168.1.100:8000
```

*(Trước khi chạy, hãy đảm bảo bạn đã [khai báo tên miền / IP](#khai-bao-ten-mien-hoac-dia-chi-ip-crm) trong cấu hình `ALLOWED_HOSTS`).*

## Truy Cập Giao Diện CRM và Trang Quản Trị

Hệ thống phân tách thành hai cổng truy cập riêng biệt:

1. **Cổng CRM dành cho nhân viên kinh doanh & người dùng nghiệp vụ**:  
   `http://127.0.0.1:8000/vi/123/`  
   Định dạng URL:  
   `<địa_chỉ_host>/<MÃ_NGÔN_NGỮ>/<SECRET_CRM_PREFIX>`  
   *(Sử dụng tài khoản nhân viên kinh doanh / operator để đăng nhập)*.

2. **Cổng Quản trị dành cho Quản trị viên hệ thống (Superuser)**:  
   `http://127.0.0.1:8000/vi/456-admin`  
   Định dạng URL:  
   `<địa_chỉ_host>/<MÃ_NGÔN_NGỮ>/<SECRET_ADMIN_PREFIX>`  
   *(Sử dụng tài khoản superuser để đăng nhập)*.

Người dùng không có quyền quản trị tối cao khi cố tình truy cập vào trang Quản trị sẽ tự động bị chuyển hướng về cổng CRM thông thường.  
Các giá trị `SECRET_CRM_PREFIX` và `SECRET_ADMIN_PREFIX` có thể tùy biến bảo mật trong tệp `webcrm/settings.py`.

## Khai Báo Tên Miền hoặc Địa Chỉ IP CRM

Mặc định hệ thống được cấu hình cho tên miền `localhost` (`127.0.0.1`).  
Để hoạt động trên tên miền hoặc IP khác, cần thực hiện:

1. Trong trang Quản trị (Superuser):  
   `(ADMIN) Trang chủ > Sites > Sites`: Thêm site CRM và khai báo tên miền chính xác.
2. Trong tệp cấu hình `webcrm/settings.py`:
   - Thêm tên miền/IP vào danh sách `ALLOWED_HOSTS`.
   - Cập nhật số định danh trong tham số `SITE_ID` tương ứng.

## Hệ Thống Trợ Giúp Tích Hợp Sẵn

Hầu hết các nút bấm và biểu tượng trong CRM đều có chú giải hiển thị khi rê chuột qua:

![Ảnh minh họa tooltip](img/crm_tooltip_screenshot.png)

Góc trên bên phải của các trang nghiệp vụ có biểu tượng <span style="vertical-align: baseline"><img src="../icons/question-mark.svg" alt="Dấu hỏi" width="25" height="25"></span> dẫn thẳng tới tài liệu hướng dẫn chi tiết của tính năng đó.
