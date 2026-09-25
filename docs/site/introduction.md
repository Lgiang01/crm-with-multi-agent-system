## Giới Thiệu Tổng Quan Giao Diện & Trải Nghiệm CRM

📈 Hệ thống **[crm-with-multi-agent-system](https://github.com/NotJimmy97/crm-with-multi-agent-system/){target="_blank"}** cung cấp bộ công cụ quản trị mạnh mẽ:
- **Phân hệ Quản lý công việc (Tasks)** cho toàn thể nhân sự và quy trình Tờ trình nội bộ (Office Memo).
- **Phân hệ CRM lõi** để quản lý dữ liệu khách hàng, cơ hội bán hàng và tiếp thị email đa kênh.
- **Phân hệ Phân tích (Analytics)** cung cấp báo cáo phễu bán hàng và phân tích doanh thu chuyên sâu cho Ban Giám đốc.

Quy trình bán hàng càng phức tạp và đòi hỏi nhiều sự phối hợp, giá trị mà CRM mang lại càng vượt trội.

### Giao Diện Web Đa Thiết Bị
Hệ thống là ứng dụng web tương thích hoàn toàn trên máy tính để bàn, máy tính bảng và điện thoại thông minh qua trình duyệt web.

### Hệ Thống Trợ Giúp & Chú Giải Ngữ Cảnh
Để giúp người dùng làm quen nhanh nhất:
- Mọi nút bấm, biểu tượng đều có chú giải (tooltips) xuất hiện khi rê chuột qua:
  ![Ảnh minh họa tooltip](https://github.com/NotJimmy97/crm-with-multi-agent-system/raw/main/docs/site/img/crm_tooltip_screenshot.png)
- Biểu tượng <span style="vertical-align: baseline"><img src="../icons/question-mark.svg" alt="Dấu hỏi" width="25" height="25"></span> ở góc trên bên phải của mọi trang sẽ mở trực tiếp tài liệu hướng dẫn nghiệp vụ của trang đó.

---

### Khái Niệm Đối Tượng Dữ Liệu (Objects) Trong CRM
Mọi dữ liệu trong hệ thống đều được quản lý dưới dạng các **Đối tượng (Objects)**: [Công việc (Task)](tasks_section.md#tasks), [Tờ trình (Memo)](tasks_section.md#memos), [Tiềm năng (Lead)](operator_and_sales_manager_roles.md#lead-object), [Cơ hội (Deal)](guide_for_sales_manager.md#deal-object), Email, Khách hàng...

Người dùng có thể sở hữu 4 quyền hạn cơ bản trên từng đối tượng:
- *Thêm (Add)*
- *Sửa (Change)*
- *Xóa (Delete)*
- *Xem (View)*

Các quyền này có thể mang tính chất động. *Ví dụ:* Người tạo Tờ trình luôn có quyền xem, nhưng sẽ bị khóa quyền sửa/xóa sau khi tờ trình đã được cấp quản lý duyệt.

### Định Danh Mã Số (ID) & Liên Kết Đối Tượng
- Mọi đối tượng đều có một mã số **ID** duy nhất hiển thị trên trang chi tiết. Bạn có thể tìm nhanh đối tượng bằng cách gõ `ID` kèm số hiệu (ví dụ: `ID1234`) vào ô tìm kiếm.
- Các đối tượng liên kết chặt chẽ với nhau: một Tờ trình có thể gắn với một Công việc và các tệp đính kèm.

### Lịch Sử Thay Đổi Dữ Liệu (History)
Mọi thao tác chỉnh sửa đều được hệ thống ghi nhận vết kiểm toán (Audit Trail). Bằng cách nhấn nút **"LỊCH SỬ" (HISTORY)** ở góc trên trang chi tiết, bạn có thể kiểm tra ai đã sửa thông tin gì, vào thời điểm nào.

### Đối Tượng Tệp Đính Kèm (Files)
📎 Các đối tượng (Deal, Task, Memo, Email) đều hỗ trợ đính kèm tệp tin. Tệp tin được quản lý khoa học dưới dạng đối tượng tham chiếu, giúp tối ưu dung lượng lưu trữ trên máy chủ và tránh nhân bản dữ liệu thừa.
