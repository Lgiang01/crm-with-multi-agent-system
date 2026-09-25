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
