# CẨM NANG NGHIỆP VỤ BÁN HÀNG & QUẢN TRỊ GIAO DỊCH (SALES GUIDE)

> Hợp nhất phối hợp vai trò Operator - Sales, hướng dẫn nhân viên kinh doanh, danh mục sản phẩm và tiền tệ.

## 📑 Mục Lục Tài Liệu Hợp Nhất (Consolidated Table of Contents)

- [docs/site/operator_and_sales_manager_roles.md](#source-docs-site-operator_and_sales_manager_roles-md)
- [docs/site/guide_for_sales_manager.md](#source-docs-site-guide_for_sales_manager-md)
- [docs/site/adding_products_and_services.md](#source-docs-site-adding_products_and_services-md)
- [docs/site/currencies.md](#source-docs-site-currencies-md)

---

<a id="source-docs-site-operator_and_sales_manager_roles-md"></a>

## 📄 Phần Tài Liệu: `docs/site/operator_and_sales_manager_roles.md`

## Hướng Dẫn Dành Cho Điều Phối Viên (Operator) & Nhân Viên Kinh Doanh

Trong mô hình vận hành của CRM, **Điều phối viên (Operator)** chịu trách nhiệm tiếp nhận, phân loại và xác thực ban đầu các Yêu cầu thương mại (Requests) gửi đến công ty. Trong các doanh nghiệp nhỏ, nhân viên kinh doanh có thể kiêm nhiệm luôn vai trò này.

---

### Quy Trình Xử Lý Yêu Cầu Thương Mại (Requests)

1. **Tiếp nhận yêu cầu**:
   - Yêu cầu gửi từ biểu mẫu website sẽ tự động tạo đối tượng trong CRM.
   - Yêu cầu gửi vào hòm thư công ty sẽ được điều phối viên nhập vào hệ thống bằng nút **"Nhập yêu cầu từ email"** tại trang `Trang chủ > Crm > Requests`.
   - Đối với cuộc gọi điện thoại, nhấn **"Thêm yêu cầu"** để nhập thủ công.

2. **Xác thực & Làm giàu dữ liệu**:
   - Yêu cầu mới nhận trạng thái "Chờ xử lý" (Pending) và nhận một mã **Ticket** duy nhất.
   - Kiểm tra tính đầy đủ của số điện thoại, email, địa chỉ công ty.
   - Hệ thống tự động so khớp thông tin để liên kết yêu cầu với Công ty hoặc Người liên hệ đã có trong CSDL (hiển thị tại mục "Quan hệ").

3. **Chuyển giao cho Nhân viên Kinh doanh (Tạo Deal)**:
   - Sau khi làm sạch dữ liệu, chọn Nhân viên kinh doanh phụ trách tại trường "Người sở hữu" (Owner).
   - Nhấn nút **"Tạo Cơ hội" (Create Deal)**.
   - Trạng thái "Pending" sẽ tự động được gỡ bỏ và nhân viên kinh doanh sẽ nhận được thông báo để bắt đầu liên hệ chăm sóc khách hàng.

---

### Quản Lý Công Ty, Người Liên Hệ & Tiềm Năng

- **Công ty (Company)**: Lưu trữ hồ sơ doanh nghiệp khách hàng, mã số thuế, địa chỉ, lịch sử giao dịch và danh sách người liên hệ trực thuộc.
- **Người liên hệ (Contact)**: Cá nhân làm việc tại công ty đối tác mà bạn trực tiếp liên hệ trao đổi.
- **Tiềm năng (Lead)**: Khách hàng tiềm năng chưa xác định rõ thông tin pháp nhân hoặc nhu cầu thực tế. Sau khi thẩm định, Lead có thể chuyển đổi thành Công ty và Người liên hệ chính thức.

---

### Tra Cứu Đối Tượng Bằng Mã Ticket
Mọi trao đổi qua email, yêu cầu và cơ hội đều mang mã Ticket. Để tra cứu nhanh trong thanh tìm kiếm, chỉ cần nhập:  
`ticket:<mã_ticket>` (ví dụ: `ticket:lzeH07E8aHI`).



---

<a id="source-docs-site-guide_for_sales_manager-md"></a>

## 📄 Phần Tài Liệu: `docs/site/guide_for_sales_manager.md`

## Cẩm Nang Nghiệp Vụ Dành Cho Nhân Viên Kinh Doanh (Sales Manager)

Cơ hội bán hàng (**Deal**) là không gian làm việc trung tâm của nhân viên kinh doanh để theo đuổi thương vụ từ khi nhận yêu cầu đến khi ký hợp đồng và thanh toán.

---

### Quản Trị Cơ Hội Bán Hàng (Deal)

Trong hồ sơ Deal, nhân viên kinh doanh có thể:
- Xem chi tiết yêu cầu gốc và lịch sử nhu cầu của khách hàng.
- <span style="vertical-align: baseline"><img src="../icons/envelope-check.svg" alt="Biểu tượng Email" width="17" height="17"></span> Gửi và nhận email trao đổi trực tiếp từ CRM; toàn bộ lịch sử thư từ sẽ tự động lưu vào Deal.
- Gọi điện thoại trực tiếp qua tổng đài VoIP hoặc mở nhanh ứng dụng Zalo/WhatsApp/Telegram.
- <span style="vertical-align: baseline"><img src="../icons/paperclip.svg" alt="Tệp đính kèm" width="17" height="17"></span> Lưu trữ các bản báo giá, hợp đồng dự thảo, biên bản nghiệm thu.
- <span style="vertical-align: baseline"><img src="../icons/chat-left-text.svg" alt="Chat" width="17" height="17"></span> Thảo luận với cấp quản lý trong khung chat nội bộ của Deal.
- <span style="vertical-align: baseline"><img src="../icons/alarm.svg" alt="Chuông" width="17" height="17"></span> Thiết lập lịch nhắc gọi lại hoặc gửi báo giá.

!!! Important "Nguyên tắc đồng bộ Email"
    Khi gửi thư từ CRM, hệ thống tự động gắn mã Ticket bí mật vào thư. Do đó, khách hàng trả lời thư sẽ tự động được kéo về đúng hồ sơ Deal. Khuyến nghị gửi ít nhất lá thư đầu tiên trực tiếp từ giao diện CRM.

---

### Quản Lý Các Khoản Thanh Toán (Payments)
Trong từng Deal, nhân viên kinh doanh tạo các bản ghi thanh toán tương ứng với từng đợt đặt cọc hoặc quyết toán. Mỗi khoản thanh toán có các trạng thái:
- **Đã nhận (Received)**: Tiền đã về tài khoản công ty.
- **Đảm bảo (Guaranteed)**: Khách hàng cam kết chuyển khoản theo hợp đồng.
- **Xác suất cao (High probability)**
- **Xác suất thấp (Low probability)**

Dữ liệu thanh toán này là cơ sở trực tiếp để hệ thống tạo báo cáo **Dự báo doanh thu (Income Summary)** cho Ban Giám đốc.

---

### Danh Sách Cơ Hội Bán Hàng & Quy Tắc Ưu Tiên
- Mặc định, chỉ các Deal đang hoạt động (Active) mới xuất hiện trong danh sách.
- **Sắp xếp thông minh**: Nhấn nút chuyển đổi sắp xếp theo **"Ngày bước tiếp theo" (Next Step Date)** để hệ thống đưa các Deal có lịch hẹn gấp lên đầu trang.
- **Đóng Deal (Closing)**: Khi thương vụ kết thúc, chọn Lý do đóng (Thành công - Won, hoặc Thất bại kèm lý do cụ thể) để đưa deal ra khỏi danh sách đang xử lý và cập nhật vào thống kê tỷ lệ chốt sale.



---

<a id="source-docs-site-adding_products_and_services-md"></a>

## 📄 Phần Tài Liệu: `docs/site/adding_products_and_services.md`

## Danh Mục Sản Phẩm & Hàng Hóa Dịch Vụ Công Ty

Hệ thống quản lý chặt chẽ danh mục hàng hóa, dịch vụ và sản phẩm để phục vụ việc tạo báo giá, theo dõi tồn kho và tính toán doanh số bán hàng.

### 1. Danh Mục Sản Phẩm (Product Categories)
Quản trị viên thiết lập cây danh mục phân loại sản phẩm tại:  
`(ADMIN) Trang chủ > Crm > Product categories`

### 2. Sản Phẩm & Dịch Vụ (Products)
Khai báo danh sách sản phẩm, giá bán tiêu chuẩn, thuế suất và phân loại hàng hóa/dịch vụ tại:  
`(ADMIN) Trang chủ > Crm > Products`  
*(Thao tác này cũng có thể được thực hiện hoặc bổ sung linh hoạt bởi nhân viên kinh doanh trong quá trình tạo Deal).*



---

<a id="source-docs-site-currencies-md"></a>

## 📄 Phần Tài Liệu: `docs/site/currencies.md`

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



---
