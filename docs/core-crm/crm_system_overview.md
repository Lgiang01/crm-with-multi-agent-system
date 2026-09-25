# Tổng Quan Hệ Thống crm-with-multi-agent-system

Nền tảng Quản trị Quan hệ Khách hàng [crm-with-multi-agent-system](https://github.com/NotJimmy97/crm-with-multi-agent-system/) được thiết kế nhằm tối ưu hóa toàn diện quy trình tương tác với khách hàng, tự động hóa các luồng công việc nội bộ và nâng cao năng lực ra quyết định dựa trên dữ liệu.  
Hệ thống tận dụng nền tảng Django vững chắc, kết hợp cùng kiến trúc Multi-Agent AI tự hành, giúp việc triển khai, tùy biến và mở rộng quy mô trở nên dễ dàng và nhanh chóng.

Dưới đây là bức tranh tổng quan toàn diện về các tính năng và năng lực cốt lõi của hệ thống:

---

## Các Tính Năng Nền Tảng của Gói Phần Mềm CRM

Phân hệ **CRM lõi** là trung tâm điều phối toàn bộ các hoạt động tiếp nhận yêu cầu thương mại, tương tác khách hàng và quy trình bán hàng.  
Các tính năng được thiết kế nhằm tinh gọn vận hành và cung cấp thông tin chi tiết hỗ trợ nhân viên kinh doanh, điều phối viên và ban quản trị.

### Phân Quyền & Vai Trò Người Dùng (Roles & Permissions)

- **Kiểm soát truy cập dựa trên vai trò (RBAC)**: Quyền truy cập vào từng phân hệ và từng đối tượng trong CRM được xác định dựa trên vai trò của người dùng. Các quyền hạn có thể là cố định hoặc động theo trạng thái nghiệp vụ.  
  *Ví dụ:* Người tạo Tờ trình (Memo) có quyền xem, nhưng sẽ bị khóa quyền sửa/xóa sau khi tờ trình đã được cấp trên duyệt.
- **Quản lý vai trò tùy chỉnh**: Quản trị viên có thể tạo mới các nhóm vai trò với bộ quyền chi tiết, đáp ứng chính xác cơ cấu tổ chức và phân cấp của doanh nghiệp.

### Bộ Lọc & Sắp Xếp Dữ Liệu Nâng Cao

- **Bảng điều khiển bộ lọc (Filter Panel)**: Nằm ở thanh bên phải của mọi trang danh sách đối tượng, cho phép lọc dữ liệu tức thì. Nhiều bộ lọc có giá trị mặc định thông minh (ví dụ: chỉ hiện các công việc đang hoạt động) và có thể lưu lại cho các phiên làm việc sau.
- **Sắp xếp đa tầng**: Ngoài việc sắp xếp nhanh theo tiêu đề cột, người dùng có thể áp dụng sắp xếp nhiều cấp độ cho các góc nhìn dữ liệu phức tạp.  
  *Ví dụ:* Sắp xếp công việc theo hạn hoàn thành (Due Date) trước, sau đó ưu tiên theo mức độ quan trọng (Priority).

### Định Danh Đối Tượng & Công Cụ Tìm Kiếm

- **Tìm kiếm theo mã ID**: Định vị đối tượng cực nhanh bằng cú pháp "ID" kèm số hiệu (ví dụ: `ID1234`).
- **Tìm kiếm theo Ticket**: Mọi Yêu cầu thương mại, Email, Cơ hội (Deal) đều sở hữu mã định danh Ticket duy nhất; người dùng có thể tra cứu nhanh bằng cú pháp `ticket:<mã_ticket>` (ví dụ: `ticket:tWRMaat3n8Y`).
- **Thuật toán liên kết tự động**: Hệ thống đối soát nhiều định danh (họ tên, email, số điện thoại) để tự động nhận diện và ghép nối yêu cầu mới với Công ty và Người liên hệ đã tồn tại trong cơ sở dữ liệu.

### Hệ Thống Tin Nhắn Nội Bộ (Internal Chat)

- Tích hợp khung trao đổi thông tin trực tiếp gắn liền với từng Deal hoặc Task, giúp đội ngũ cộng tác mượt mà mà không bị phân tán thông tin.

---

## Điều Hướng & Trải Nghiệm Người Dùng (UX)

- **Trang chủ Dashboard**: Hiển thị tổng quan các phân hệ chức năng tương ứng với quyền hạn của từng người dùng, đi kèm thông báo hệ thống và hoạt động gần nhất.
- **Chú giải công cụ (Tooltips) & Hướng dẫn sử dụng**: Tích hợp sẵn tài liệu hướng dẫn và chú giải ngữ cảnh khi rê chuột qua các biểu tượng, giúp người dùng mới làm quen nhanh chóng.
- **Hệ thống Nhắc việc (Reminders)**: Cho phép đặt lịch nhắc cá nhân cho các cuộc hẹn, thời hạn hợp đồng hoặc công việc quan trọng, liên kết trực tiếp với đối tượng trong CRM.

---

## Phân Hệ CRM Lõi (Core CRM Application)

Phân hệ CRM quản lý toàn bộ chu trình sống của khách hàng B2B/B2C thông qua các đối tượng nghiệp vụ chính: Yêu cầu (Request), Tiềm năng (Lead), Công ty (Company), Người liên hệ (Contact), Cơ hội (Deal), Sản phẩm (Product), Báo giá, Thanh toán (Payment) và Giao hàng (Shipment).

### Quản Lý Tiếp Nhận Yêu Cầu Thương Mại (Requests)

- Tự động tiếp nhận yêu cầu từ biểu mẫu website (Web Forms), Email hoặc tin nhắn mạng xã hội đa kênh (Zalo OA, Messenger, Telegram).
- Hỗ trợ nhập thủ công nhanh các yêu cầu phát sinh từ cuộc gọi tổng đài.
- Tự động liên kết Yêu cầu với Công ty, Lead hoặc Contact sẵn có; hỗ trợ kiểm tra và hoàn thiện thông tin còn thiếu.
- Bộ lọc tên miền email công cộng (Gmail, Yahoo, Outlook) giúp phân loại chuẩn xác giữa khách hàng doanh nghiệp và cá nhân.

### Quản Lý Tiềm Năng (Leads), Công Ty & Người Liên Hệ

- Tự động quét và phát hiện các Lead hoặc Công ty trùng lặp nhằm bảo toàn tính toàn vẹn của dữ liệu.
- Quy trình chuyển đổi linh hoạt từ Lead sang Công ty và Người liên hệ chính thức sau khi được thẩm định.
- Lưu trữ toàn bộ lịch sử tương tác, giao dịch, email và ghi chú liên quan.

### Quản Trị Vòng Đời Cơ Hội Bán Hàng (Deal Pipeline)

- Theo dõi tiến trình Cơ hội từ khâu mở deal đến khi chốt đơn thành công hoặc thất bại.
- Các giai đoạn (Stages) và lý do đóng deal (Closing Reasons) có thể tùy biến linh hoạt theo từng ngành nghề kinh doanh.
- Trực quan hóa tiến độ bằng biểu tượng trạng thái thời gian thực và tự động nhắc nhở hành động tiếp theo (Next Step).

### Xử Lý Đa Tiền Tệ & Quản Lý Thanh Toán

- Hỗ trợ quản lý nhiều loại tiền tệ cho các hợp đồng trong nước và quốc tế.
- Tự động đồng bộ tỷ giá hối đoái hoặc cho phép cập nhật thủ công.
- Theo dõi lịch sử thanh toán từng đợt trực tiếp từ Deal và đồng bộ tức thì vào báo cáo tài chính.

---

## Phân Hệ Công Việc & Tờ Trình (Tasks & Memos)

### Tờ Trình Nội Bộ (Office Memo)

- Bất kỳ nhân sự nào cũng có thể lập Tờ trình để xin ý kiến, đề xuất phương án hoặc xin phê duyệt ngân sách.
- Trạng thái Tờ trình: **Bản nháp (Draft)**, **Chờ duyệt (Pending)**, **Đã xem xét (Reviewed)**, **Tạm hoãn (Postponed)**.
- Người nhận tờ trình (Trưởng phòng/Ban Giám đốc) có thể trực tiếp phê duyệt hoặc giao việc (tạo Task) ngay từ nội dung tờ trình.
- Tự động thông báo qua hệ thống và email tới tất cả các bên liên quan.

### Quản Trị Công Việc (Task Management)

- Phân loại công việc cá nhân và công việc tập thể, hỗ trợ chia nhỏ thành các nhiệm vụ con (Subtasks).
- Cập nhật tiến độ qua các giai đoạn rõ ràng: "Chờ thực hiện", "Đang tiến hành", "Đã hoàn thành".
- Ghi nhận lịch sử hành động tiếp theo qua trường "Hành động tiếp theo" (Next Step) và "Ngày thực hiện" (Step Date).

---

## Tiếp Thị & Email Marketing Hàng Loạt (Massmail)

- Tích hợp email hai chiều qua giao thức chuẩn SMTP và IMAP4.
- Tự động chèn mã Ticket vào luồng email để đồng bộ thư phản hồi vào đúng hồ sơ Deal trong CRM.
- Hỗ trợ xác thực bảo mật hiện đại OAuth2 đối với Gmail và Microsoft 365.
- Triển khai chiến dịch email marketing hàng loạt có kiểm soát hạn ngạch gửi theo giờ để bảo vệ uy tín tên miền.

---

## Phân Hệ Báo Cáo Thống Kê & Phân Tích (Analytics)

- **Báo cáo tổng hợp doanh thu (Income Summary)**: Đánh giá doanh thu thực tế và dự báo dòng tiền dựa trên trạng thái thanh toán của các Deal.
- **Phễu bán hàng (Sales Funnel)**: Trực quan hóa tỷ lệ chuyển đổi qua từng giai đoạn của đường ống bán hàng, giúp phát hiện điểm nghẽn chuyển đổi.
- **Báo cáo nguồn tiềm năng (Lead Source Summary)**: Đo lường hiệu quả của từng kênh thu hút khách hàng (Website, Giới thiệu, Triển lãm, Mạng xã hội).
- **Báo cáo tỷ lệ chuyển đổi Lead**: Theo dõi hiệu suất xử lý của nhân viên kinh doanh.

---

## Triển Khai & Khả Năng Mở Rộng

- Kiến trúc dạng module chuẩn của Django, dễ dàng đóng gói và triển khai qua Docker hoặc máy chủ vật lý.
- Tương thích tốt với các hệ quản trị cơ sở dữ liệu phổ biến: PostgreSQL, MySQL, SQLite.
- Hỗ trợ đa ngôn ngữ hoàn chỉnh (bao gồm tiếng Việt và tiếng Anh).

---

*Để tìm hiểu chi tiết các thao tác thực hành, xin vui lòng tham khảo [Cẩm Nang Người Dùng](django-crm_user_guide.md).*
