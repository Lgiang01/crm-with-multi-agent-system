# Cẩm Nang Dành Cho Quản Trị Viên Hệ Thống CRM

Quản trị viên (CRM Administrator) đóng vai trò nòng cốt bảo đảm hệ thống vận hành trơn tru, bảo mật và hỗ trợ giải quyết vướng mắc cho các phòng ban nghiệp vụ.

---

## 1. Cổng Quản Trị (ADMIN Site)
Cổng Quản trị cấp cao dành riêng cho Quản trị viên và Lập trình viên để cấu hình các thiết lập hệ thống sâu. Đối với các thao tác người dùng thông thường, khuyến nghị quản trị viên nên thao tác trực tiếp trên giao diện CRM thông thường để hiểu rõ trải nghiệm của nhân viên.

---

## 2. Quản Trị Người Dùng & Phân Quyền
- Cung cấp đường link đăng nhập và thông tin tài khoản cho nhân sự mới.
- Gán đúng các nhóm vai trò nghiệp vụ (như `managers`, `operators`, `co-workers`) và gán phòng ban trực thuộc.
- Cấu hình tài khoản email công vụ cho nhân viên kinh doanh để kích hoạt tính năng gửi thư và đồng bộ hóa tự động.

---

## 3. Khuyến Cáo An Toàn: Vô Hiệu Hóa Thay Vì Xóa Tài Khoản
**Tuyệt đối không nên xóa vĩnh viễn tài khoản người dùng** trong CRM khi nhân viên nghỉ việc vì các lý do an toàn dữ liệu:
- **Mất dấu vết kiểm toán (Audit Trail)**: Xóa tài khoản sẽ xóa sạch lịch sử người thực hiện các giao dịch, email và công việc trong quá khứ.
- **Toàn vẹn dữ liệu**: Có thể gây đứt gãy liên kết dữ liệu mồ côi (orphaned data) của các khách hàng và hợp đồng cũ.
- **Giải pháp chuẩn mực**: Chỉ cần **Vô hiệu hóa (Deactivate)** tài khoản (bỏ tích chọn `Active`). Tài khoản bị khóa đăng nhập nhưng toàn bộ lịch sử chăm sóc khách hàng và doanh số quá khứ vẫn được bảo toàn nguyên vẹn.

---

## 4. Tra Cứu Lịch Sử Đối Tượng Đã Bị Xóa
Khi cần phục hồi hoặc kiểm tra thông tin của một đối tượng bị người dùng vô tình xóa, quản trị viên có thể tra cứu vết kiểm toán tại:  
`(ADMIN) Trang chủ › Administration › Log entries`

---

## 5. Chuyển Giao Khách Hàng Hàng Loạt (Mass Transfer)
Khi có sự thay đổi nhân sự kinh doanh, quản trị viên có thể sử dụng tính năng **Hành động hàng loạt (Actions)** trên danh sách Công ty để chuyển toàn bộ khách hàng và các người liên hệ trực thuộc sang cho nhân viên kinh doanh mới tiếp quản chỉ trong một thao tác.
