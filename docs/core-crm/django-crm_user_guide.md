# Cẩm Nang Người Dùng crm-with-multi-agent-system

## Mục Lục

- [1. Giới thiệu tổng quan giao diện](#1-gioi-thieu-tong-quan-giao-dien)
  - [Khái niệm đối tượng trong CRM](#khai-niem-doi-tuong-trong-crm)
  - [Lịch sử thay đổi đối tượng](#lich-su-thay-doi-doi-tuong)
  - [Tệp tin đính kèm](#tep-tin-dinh-kem)
- [2. Hướng dẫn phân hệ CÔNG VIỆC (Dành cho mọi nhân sự)](#2-huong-dan-phan-he-cong-viec-danh-cho-moi-nhan-su)
  - [Khung chat trao đổi](#khung-chat-trao-doi)
  - [Lịch nhắc việc (Reminders)](#lich-nhac-viec-reminders)
  - [Quản trị Công việc (Tasks & Subtasks)](#quan-tri-cong-viec-tasks--subtasks)
  - [Quy trình Tờ trình nội bộ (Office Memos)](#quy-trinh-to-trinh-noi-bo-office-memos)
- [3. Cẩm nang dành cho Ban Giám Đốc](#3-cam-nang-danh-cho-ban-giam-doc)
  - [Giám sát hoạt động liên phòng ban](#giam-sat-hoat-dong-lien-phong-ban)
  - [Phân hệ Báo cáo Phân tích (Analytics)](#phan-he-bao-cao-phan-tich-analytics)
  - [Báo cáo Tổng hợp Doanh thu & Dự báo dòng tiền](#bao-cao-tong-hop-doanh-thu--du-bao-dong-tien)
- [4. Hướng dẫn dành cho Điều phối viên & Nhân viên Kinh doanh](#4-huong-dan-danh-cho-dieu-phoi-vien--nhan-vien-kinh-doanh)
  - [Tiếp nhận và xử lý Yêu cầu thương mại (Requests)](#tiep-nhan-va-xu-ly-yeu-cau-thuong-mai-requests)
  - [Định vị địa lý đối tác bằng IP](#dinh-vi-dia-ly-doi-tac-bang-ip)
  - [Tra cứu đối tượng bằng mã Ticket](#tra-cuu-doi-tuong-bang-ma-ticket)
  - [Hồ sơ Công ty (Company) & Người liên hệ (Contact)](#ho-so-cong-ty-company--nguoi-lien-he-contact)
  - [Quản lý Tiềm năng (Lead)](#quan-ly-tiem-nang-lead)
- [5. Cẩm nang chuyên sâu dành cho Nhân viên Kinh doanh](#5-cam-nang-chuyen-sau-danh-cho-nhan-vien-kinh-doanh)
  - [Không gian làm việc Cơ hội bán hàng (Deal)](#khong-gian-lam-viec-co-hoi-ban-hang-deal)
  - [Đồng bộ luồng trao đổi Email](#dong-bo-luong-trao-doi-email)
  - [Theo dõi các đợt thanh toán (Payments)](#theo-doi-cac-dot-thanh-toan-payments)
  - [Quy tắc sắp xếp ưu tiên và Đóng Deal](#quy-tac-sap-xep-uu-tien-va-dong-deal)
- [6. Cẩm nang dành cho Quản trị viên CRM](#6-cam-nang-danh-cho-quan-tri-vien-crm)
  - [Quản trị người dùng & Phân quyền](#quan-tri-nguoi-dung--phan-quyen)
  - [Nguyên tắc vô hiệu hóa thay vì xóa tài khoản](#nguyen-tac-vo-hieu-hoa-thay-vi-xoa-tai-khoan)
  - [Chuyển giao khách hàng hàng loạt](#chuyen-giao-khach-hang-hang-loat)

---

## 1. Giới Thiệu Tổng Quan Giao Diện

Hệ thống **[crm-with-multi-agent-system](https://github.com/NotJimmy97/crm-with-multi-agent-system/)** vận hành hoàn toàn trên trình duyệt web, tương thích tối ưu trên máy tính cá nhân, máy tính bảng và điện thoại di động.

### Khái niệm đối tượng trong CRM
Mọi dữ liệu nghiệp vụ đều được quản lý dưới dạng các Đối tượng (Objects): Công việc, Tờ trình, Tiềm năng, Khách hàng, Cơ hội, Email, Thanh toán...  
Mỗi người dùng sở hữu bộ quyền nhất định (Xem, Thêm, Sửa, Xóa) trên từng đối tượng tùy theo vai trò được phân công.

### Lịch sử thay đổi đối tượng (History)
Nhấn nút **"LỊCH SỬ"** ở góc trên cùng của bất kỳ đối tượng nào để tra cứu nhật ký kiểm toán: ai đã thực hiện thay đổi, chỉnh sửa trường nào và vào thời gian nào.

### Tệp tin đính kèm
Hỗ trợ đính kèm tệp tin đa định dạng (PDF, DOCX, XLSX, hình ảnh) vào hồ sơ Công việc, Tờ trình và Cơ hội bán hàng.

---

## 2. Hướng Dẫn Phân Hệ CÔNG VIỆC (Dành Cho Mọi Nhân Sự)

### Khung chat trao đổi
Mỗi công việc hoặc tờ trình đều tích hợp khung chat riêng. Nhấn nút **"Tin nhắn +"** để gửi trao đổi, đính kèm tệp và nhắc nhở thành viên nhóm.

### Lịch nhắc việc (Reminders)
Nhấn vào biểu tượng chuông để thiết lập nhắc nhở cá nhân cho các cuộc hẹn hoặc hạn chót công việc.

### Quản trị Công việc (Tasks & Subtasks)
- **Công việc cá nhân**: Lập kế hoạch hàng ngày cho bản thân, cấp quản lý trực tiếp sẽ nắm được để hỗ trợ.
- **Công việc nhóm**: Giao việc cho nhiều người phụ trách; mỗi người tạo công việc con (Subtasks) của mình. Khi tất cả công việc con hoàn thành, công việc chính sẽ tự động đổi trạng thái sang "Hoàn thành".
- **Hành động tiếp theo (Next Step)**: Luôn điền hành động dự kiến và ngày thực hiện để hệ thống tự động đẩy công việc lên đầu danh sách ưu tiên.

### Quy trình Tờ trình nội bộ (Office Memos)
- Nhân viên lập Tờ trình để xin ý kiến chỉ đạo hoặc phê duyệt ngân sách.
- Khi người nhận (Trưởng phòng/Giám đốc) đánh dấu *Đã xem xét (Reviewed)*, tờ trình sẽ bị khóa sửa đổi để bảo toàn tính pháp lý.
- Cấp quản lý có thể nhấn nút **"Tạo công việc"** ngay trên Tờ trình để giao việc thực thi cho phòng ban.

---

## 3. Cẩm Nang Dành Cho Ban Giám Đốc

Ban Giám đốc có quyền giám sát toàn bộ hoạt động của doanh nghiệp thông qua 3 trụ cột:
1. **Theo dõi tiến độ Tờ trình & Dự án**: Phê duyệt đề xuất và nắm bắt tức thì tình hình thực thi.
2. **Kiểm soát đường ống bán hàng (Deals Pipeline)**: Giám sát các hợp đồng lớn và can thiệp kịp thời khi phát sinh vướng mắc.
3. **Phân hệ Phân tích & Báo cáo (Analytics)**:
   - **Báo cáo Thu nhập & Dự báo dòng tiền (Income Summary)**: Dự báo doanh thu 3 tháng tới dựa trên xác suất thanh toán của các Deal.
   - **Báo cáo Phễu bán hàng (Sales Funnel)**: Nhận diện điểm nghẽn chuyển đổi của đội ngũ kinh doanh.
   - **Báo cáo Nguồn khách hàng (Lead Sources)**: Đo lường chính xác hiệu quả sinh lời của các kênh marketing.

---

## 4. Hướng Dẫn Dành Cho Điều Phối Viên & Nhân Viên Kinh Doanh

### Tiếp nhận và xử lý Yêu cầu thương mại (Requests)
- Tiếp nhận form tự động từ website hoặc nhập từ email công ty vào CRM.
- Kiểm tra tính hợp lệ của thông tin, đối soát trùng lặp với CSDL sẵn có.
- Gán nhân viên kinh doanh phụ trách và nhấn **"Tạo Cơ hội" (Create Deal)**.

### Tra cứu đối tượng bằng mã Ticket
Mỗi yêu cầu và cơ hội đều sở hữu một mã Ticket duy nhất. Tìm kiếm nhanh trong thanh tìm kiếm bằng cú pháp: `ticket:<mã_ticket>`.

### Hồ sơ Công ty, Người liên hệ & Tiềm năng
- **Công ty (Company)**: Hồ sơ pháp nhân của đối tác, lưu trữ mã số thuế, địa chỉ và toàn bộ lịch sử mua hàng.
- **Người liên hệ (Contact)**: Cá nhân trực tiếp trao đổi công việc tại công ty đối tác.
- **Tiềm năng (Lead)**: Khách hàng mới cần liên hệ thẩm định trước khi chuyển đổi chính thức thành Công ty và Người liên hệ.

---

## 5. Cẩm Nang Chuyên Sâu Dành Cho Nhân Viên Kinh Doanh

### Không gian làm việc Cơ hội bán hàng (Deal)
Trong hồ sơ Deal, nhân viên kinh doanh:
- Xem toàn bộ nhu cầu của khách hàng và lịch sử trao đổi.
- Gửi/nhận email trực tiếp; mọi thư từ phản hồi từ khách hàng đều tự động đồng bộ vào Deal nhờ mã Ticket.
- Gọi điện VoIP hoặc kết nối Zalo/WhatsApp chỉ với 1 click.
- Đính kèm báo giá, hợp đồng dự thảo và biên bản nghiệm thu.

### Theo dõi các đợt thanh toán (Payments)
Ghi nhận từng đợt đặt cọc hoặc quyết toán với các trạng thái: Đã nhận, Đảm bảo, Xác suất cao, Xác suất thấp. Dữ liệu này tự động cập nhật vào Báo cáo tài chính của Ban Giám đốc.

### Quy tắc sắp xếp ưu tiên và Đóng Deal
- Sắp xếp theo **"Ngày bước tiếp theo" (Next Step Date)** để ưu tiên xử lý các deal gấp trong ngày.
- Khi kết thúc thương vụ, chọn **Lý do đóng deal** (Thành công hoặc Thất bại kèm lý do cụ thể) để hoàn tất quy trình.

---

## 6. Cẩm Nang Dành Cho Quản Trị Viên CRM

- **Quản trị tài khoản & Phân quyền**: Cấp tài khoản mới, gán đúng nhóm vai trò nghiệp vụ và phòng ban trực thuộc.
- **Nguyên tắc an toàn dữ liệu**: **Vô hiệu hóa (Deactivate)** tài khoản thay vì xóa vĩnh viễn khi nhân viên nghỉ việc để bảo toàn vết kiểm toán và lịch sử giao dịch.
- **Tra cứu vết đối tượng đã xóa**: Tra cứu tại `(ADMIN) Home > Administration > Log entries`.
- **Chuyển giao khách hàng hàng loạt**: Sử dụng tính năng Actions trên danh sách Công ty để bàn giao toàn bộ tệp khách hàng sang cho nhân viên mới tiếp quản.
