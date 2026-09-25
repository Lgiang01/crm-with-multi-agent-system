# Tổng Quan Chi Tiết Tính Năng Phân Hệ CRM

Phân hệ **CRM** trong hệ thống [crm-with-multi-agent-system](https://github.com/NotJimmy97/crm-with-multi-agent-system) là trung tâm quản trị toàn bộ các tương tác với khách hàng, yêu cầu thương mại và quy trình bán hàng.  
Các tính năng được thiết kế nhằm chuẩn hóa vận hành và cung cấp thông tin chuyên sâu cho nhân viên kinh doanh, điều phối viên và ban quản trị.  
Hệ thống tích hợp cơ chế phân quyền theo vai trò (RBAC), đảm bảo mỗi nhân sự chỉ tiếp cận dữ liệu thuộc phạm vi phụ trách. Dữ liệu từ phân hệ CRM được kết nối trực tiếp với phân hệ Phân tích (Analytics) để tạo các báo cáo phễu bán hàng, tổng quan thu nhập và tỷ lệ chuyển đổi.

---

## 1. Quản Lý Yêu Cầu Thương Mại (Commercial Requests)

- **Tiếp nhận & Xử lý tự động**:
  - Đối tượng Yêu cầu (Request) có thể được tạo tự động từ biểu mẫu website (Web Form), Email đến hoặc nhập thủ công vào hệ thống.
  - Mỗi yêu cầu mới sẽ nhận trạng thái "Chờ xử lý" (Pending) cho đến khi được nhân viên xác minh.
  - Khi lưu yêu cầu, hệ thống tự động quét cơ sở dữ liệu để tìm kiếm và liên kết với Công ty, Người liên hệ hoặc Lead tương ứng.
- **Xử lý yêu cầu không hợp lệ**:
  - Các yêu cầu rác (spam) hoặc nằm ngoài phạm vi kinh doanh của công ty sẽ được đánh dấu không liên quan và xóa bỏ để giữ sạch cơ sở dữ liệu.
- **Bộ lọc tên miền email công cộng**:
  - Tự động nhận diện và loại trừ các tên miền email miễn phí (Gmail, Yahoo, Outlook...) khi tự động gán công ty, tránh nhầm lẫn giữa khách hàng cá nhân và doanh nghiệp.
- **Bộ đếm yêu cầu**:
  - Bảng điều khiển hiển thị số lượng yêu cầu đang chờ xử lý, phân biệt rõ ràng giữa các yêu cầu nhận trong ngày hôm nay và các ngày trước đó.
- **Quản lý sự vụ hỗ trợ (Cases/Incidents)**:
  - Cho phép tiếp nhận và giải quyết các khiếu nại hoặc sự cố kỹ thuật từ khách hàng cũ mà không nhất thiết phải tạo một Deal bán hàng mới.
- **Định vị địa lý đối tác (Geolocation)**:
  - Tự động xác định Quốc gia và Thành phố của đối tác dựa trên địa chỉ IP gửi yêu cầu, giúp phân chia khu vực địa lý cho đội ngũ bán hàng phù hợp.
- **Danh sách đen & Cụm từ chặn (Blacklist & Stop Phrases)**:
  - Cho phép quản trị viên thiết lập danh sách tên công ty bị cấm và các cụm từ spam để tự động lọc bỏ yêu cầu rác.

---

## 2. Quản Lý Công Ty, Người Liên Hệ & Tiềm Năng (Companies, Contacts & Leads)

- **Quản lý Công ty & Người liên hệ**:
  - Khi tiếp nhận yêu cầu mới, hệ thống tự động kiểm tra xem công ty hoặc người liên hệ đã tồn tại trong CRM hay chưa. Nếu chưa có, hệ thống sẽ tự động tạo một **Tiềm năng (Lead)** mới.
- **Chuyển đổi Tiềm năng (Lead Conversion)**:
  - Sau khi nhân viên kinh doanh liên hệ và xác thực tiềm năng thành công, Lead có thể chuyển đổi thành Công ty và Người liên hệ chính thức chỉ với một thao tác.
  - Hệ thống kiểm tra đối soát chéo để loại bỏ triệt để nguy cơ trùng lặp thông tin.

---

## 3. Quản Trị Cơ Hội Bán Hàng (Deals Management)

- **Khởi tạo và Quản trị Cơ hội (Deals)**:
  - Cơ hội (Deal) được tạo ra từ một Yêu cầu đã xác thực và là không gian làm việc chính của nhân viên kinh doanh để theo đuổi thương vụ đến khi ký kết.
  - Mọi diễn biến đàm phán, email trao đổi, báo giá và ghi chú đều được lưu trữ trực tiếp trong hồ sơ Deal.
  - Hệ thống biểu tượng trực quan giúp nhận diện ngay trạng thái của Deal và hành động cần thực hiện tiếp theo.
- **Vòng đời của Cơ hội (Deal Lifecycle)**:
  - Các cơ hội di chuyển qua các giai đoạn (Stages) tùy chỉnh theo quy trình của doanh nghiệp (ví dụ: Khảo sát nhu cầu, Báo giá, Đàm phán, Đang giao hàng, Đã chốt).
  - Cấp quản lý dễ dàng nắm bắt tiến độ và kịp thời hỗ trợ nhân viên khi một thương vụ bị đình trệ.
- **Đóng Cơ hội (Closing a Deal)**:
  - Khi hoàn tất, Deal sẽ được đóng lại kèm theo việc chọn Lý do đóng (Closing Reason) từ danh mục có sẵn (ví dụ: Thành công - Won, Thua đối thủ, Giá quá cao, Khách hủy dự án).
  - Các Deal đã đóng sẽ tự động ẩn khỏi danh sách hoạt động chính nhưng vẫn lưu trong cơ sở dữ liệu phục vụ báo cáo và chăm sóc lại.
- **Sắp xếp mặc định**:
  - Các Deal mới được ưu tiên hiển thị ở trên cùng, đồng thời hỗ trợ sắp xếp theo "Ngày hành động tiếp theo" (Next Step Date) để nhân viên không bỏ sót lịch hẹn với khách hàng.

---

## 4. Xử Lý Tiền Tệ & Quản Lý Thanh Toán (Currencies & Payments)

- **Thiết lập Đa tiền tệ**:
  - Hỗ trợ giao dịch bằng nhiều loại ngoại tệ khác nhau (VND, USD, EUR...).
  - Cho phép cập nhật tỷ giá thủ công hoặc tích hợp dịch vụ tỷ giá tự động.
- **Tiền tệ Quốc gia & Tiền tệ Báo cáo Tiếp thị**:
  - Có thể cấu hình tiền tệ kế toán và tiền tệ báo cáo phân tích độc lập.
  - Mọi khoản thanh toán đều được tự động quy đổi theo tỷ giá tại thời điểm phát sinh để đảm bảo tính chính xác cho các báo cáo tài chính.
- **Theo dõi Thanh toán**:
  - Nhân viên có thể ghi nhận các đợt thanh toán (đặt cọc, thanh toán từng phần, tất toán) ngay trên trang chi tiết Deal hoặc từ danh sách Thanh toán chung.

---

## 5. Khả Năng Tích Hợp & Mở Rộng

- **Tích hợp Biểu mẫu Web (Web Forms)**:
  - Biểu mẫu nhúng website với lớp bảo vệ reCAPTCHA chống spam và tự động xác định vị trí địa lý của khách truy cập.
- **Đồng bộ Email hai chiều (SMTP / IMAP4)**:
  - Gửi và nhận email trực tiếp từ giao diện CRM.
  - Tự động đính kèm mã Ticket vào tiêu đề/nội dung thư để ghép chính xác email phản hồi vào hồ sơ Deal tương ứng.
  - Nút "Nhập thư" (Import email) cho phép kéo các email liên quan từ hòm thư cá nhân vào hệ thống.
- **Hỗ trợ Xuất/Nhập Excel (Excel Support)**:
  - Dễ dàng xuất và nhập danh sách Công ty, Người liên hệ và Lead bằng các tệp Excel định dạng `.xlsx`.

---

## 6. Quản Lý Giao Hàng (Shipments)

- Cho phép theo dõi tiến độ giao nhận hàng hóa theo từng hợp đồng hoặc đơn hàng.
- Trạng thái giao hàng được cập nhật thời gian thực và hiển thị trực tiếp cho nhân viên phụ trách deal.
