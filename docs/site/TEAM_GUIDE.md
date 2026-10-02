# CẨM NANG CỘNG TÁC ĐỘI NGŨ & TRUYỀN THÔNG (TEAM COLLABORATION GUIDE)

> Hợp nhất quản lý công việc phân cấp, email marketing hàng loạt, tổng đài thoại VoIP và bản địa hóa giao diện.

## 📑 Mục Lục Tài Liệu Hợp Nhất (Consolidated Table of Contents)

- [docs/site/tasks_section.md](#source-docs-site-tasks_section-md)
- [docs/site/newsletter_mailing.md](#source-docs-site-newsletter_mailing-md)
- [docs/site/voip_and_messengers.md](#source-docs-site-voip_and_messengers-md)
- [docs/site/translate_django_crm.md](#source-docs-site-translate_django_crm-md)

---

<a id="source-docs-site-tasks_section-md"></a>

## 📄 Phần Tài Liệu: `docs/site/tasks_section.md`

## Hướng Dẫn Sử Dụng Phân Hệ CÔNG VIỆC (Dành Cho Toàn Bộ Nhân Sự)

Phân hệ **Quản lý công việc (TASKS)** trong hệ thống cho phép nhân sự toàn công ty xử lý công việc cá nhân, phối hợp nhóm, theo dõi dự án và lập Tờ trình nội bộ (Office Memo).  
Các thành viên tham gia sẽ nhận thông báo thời gian thực trên CRM và qua Email khi có bất kỳ cập nhật nào.

!!! Important "Bảo mật thông tin"
    Chỉ những nhân sự có vai trò được chỉ định trong công việc (Người tạo, Người thực hiện, Người theo dõi) và Ban Giám đốc mới có quyền truy cập vào nội dung công việc. Các nhân sự khác sẽ không thấy công việc đó.

---

### Khung Chat Trao Đổi Trong Công Việc
<span style="vertical-align: baseline"><img src="../icons/chat-left-text.svg" alt="Biểu tượng Chat" width="25"></span> Mỗi công việc đều tích hợp sẵn một khung chat riêng biệt. Các thành viên có thể thảo luận tiến độ, gửi thắc mắc và chia sẻ tài liệu trực tiếp. Nhấn nút **"Tin nhắn +"** để gửi trao đổi mới.

### Lịch Nhắc Việc Cá Nhân (Reminders)
<span style="vertical-align: baseline"><img src="../icons/alarm.svg" alt="Chuông nhắc việc" width="25"></span> Trong mỗi công việc hoặc cơ hội, bạn có thể cài đặt nhắc việc cá nhân. Bạn chọn chính xác ngày giờ hệ thống sẽ hiển thị chuông cảnh báo và gửi email nhắc nhở.

### Quản Trị Công Việc (Tasks)
- **Công việc cá nhân & Công việc nhóm**: Khi giao việc cho nhiều nhân sự chịu trách nhiệm cùng lúc, công việc trở thành việc nhóm (được đánh dấu màu sắc nổi bật trong danh sách).
- **Quy trình làm việc nhóm**:
  - Các nhân viên nhận việc tự tạo công việc con (Subtasks) cho chính mình hoặc cho đồng đội.
  - Hệ thống tự động đánh dấu công việc chính là "Hoàn thành" khi toàn bộ người phụ trách đã hoàn tất các công việc con của họ.
- **Trạng thái công việc**:
  - *Chờ thực hiện (Pending)*
  - *Đang tiến hành (In Progress)*
  - *Đã hoàn thành (Done)*
  - *Đã hủy (Canceled)*
- **Tự giao việc cho chính mình**: Khi nhân viên tự lập việc cho bản thân, hệ thống tự động gán Trưởng phòng làm đồng sở hữu (Co-owner), giúp lãnh đạo luôn nắm bắt được khối lượng công việc hàng ngày của nhân viên.

### Tờ Trình Nội Bộ (Office Memos)
- Nhân viên gửi Tờ trình lên Trưởng phòng hoặc Ban Giám đốc để xin ý kiến chỉ đạo hoặc phê duyệt ngân sách.
- Trạng thái Tờ trình: **Bản nháp (Draft)** ➔ **Chờ xem xét (Pending)** ➔ **Đã xem xét (Reviewed)** ➔ **Tạm hoãn (Postponed)**.
- Khi người nhận đánh dấu *Reviewed*, người tạo không thể sửa nội dung được nữa.
- Cấp quản lý có thể nhấn nút **"Tạo công việc"** ngay từ Tờ trình để giao việc cho cấp dưới thực hiện ý kiến chỉ đạo. Trạng thái công việc sinh ra từ Tờ trình sẽ được hiển thị bằng màu sắc trực quan ngay trên danh sách tờ trình.



---

<a id="source-docs-site-newsletter_mailing-md"></a>

## 📄 Phần Tài Liệu: `docs/site/newsletter_mailing.md`

## Tiếp Thị Email Hàng Loạt (Mass Mail)

Phân hệ **Massmail** được thiết kế chuyên biệt cho các chiến dịch Email Marketing tự động, gửi bản tin định kỳ hoặc thông báo cập nhật sản phẩm tới tập khách hàng lớn.

### Các Tính Năng Nổi Bật
- **Gửi thư đại diện**: Email được gửi ra từ chính hòm thư của nhân viên kinh doanh phụ trách khách hàng đó, tạo cảm giác thân thiết và tăng tỷ lệ mở thư (Open Rate).
- **Kiểm soát hạn ngạch thông minh (Rate Limiting)**: Tự động chia nhỏ số lượng thư gửi theo từng giờ để bảo vệ uy tín tên miền gửi, tránh rơi vào danh sách đen (Blacklist) của các bộ lọc thư rác (Spam filters).
- **Mẫu thư chuyên nghiệp (HTML Templates)**: Hỗ trợ chèn các thẻ cá nhân hóa tên khách hàng, tên công ty và liên kết hủy đăng ký (Unsubscribe) bắt buộc theo luật chống thư rác.
- **Thống kê chiến dịch**: Theo dõi số lượng thư gửi thành công, thư bị trả về (Bounce) và số lượt hủy đăng ký.



---

<a id="source-docs-site-voip_and_messengers-md"></a>

## 📄 Phần Tài Liệu: `docs/site/voip_and_messengers.md`

## Tổng Đài Thoại VoIP & Nhắn Tin Đa Kênh

### Tích Hợp Tổng Đài Thoại VoIP (Zadarma PBX)
Ứng dụng cho phép nhân viên thực hiện cuộc gọi trực tiếp từ trình duyệt trên giao diện CRM và tiếp nhận cuộc gọi vào:
- Tích hợp sẵn với nhà cung cấp dịch vụ VoIP **ZADARMA** (và dễ dàng mở rộng sang các tổng đài SIP khác).
- Cấu hình khóa xác thực `SECRET_ZADARMA_KEY` và `SECRET_ZADARMA` trong `voip/settings.py`.
- Khởi tạo đối tượng kết nối máy nhánh (Connection) cho từng nhân viên tại:  
  `(ADMIN) Trang chủ > Voip > Connections`

### Tích Hợp Tin Nhắn Đa Kênh (Social Messengers)
Hệ thống cho phép gửi tin nhắn nhanh tới số điện thoại của khách hàng thông qua các ứng dụng nhắn tin phổ biến như **Zalo**, **WhatsApp**, **Telegram**, **Viber** chỉ với 1 cú nhấp chuột.



---

<a id="source-docs-site-translate_django_crm-md"></a>

## 📄 Phần Tài Liệu: `docs/site/translate_django_crm.md`

## Dịch Giao Diện CRM Sang Các Ngôn Ngữ Khác

Hệ thống hỗ trợ cơ chế đa ngôn ngữ (i18n) hoàn chỉnh của Django, cho phép người dùng tùy chọn ngôn ngữ hiển thị giao diện:
- Danh sách ngôn ngữ được kích hoạt trong biến `LANGUAGES` và ngôn ngữ mặc định `LANGUAGE_CODE` tại tệp `webcrm/settings.py`.

### Thêm Bản Dịch Ngôn Ngữ Mới
1. Thêm mã ngôn ngữ vào danh sách `LANGUAGES` (ví dụ tiếng Nhật `ja`, tiếng Đức `de`).
2. Chạy lệnh tạo tệp thông điệp bản dịch:
   ```bash
   python manage.py makemessages -l ja
   ```
3. Mở tệp bản dịch `locale/ja/LC_MESSAGES/django.po` để dịch các chuỗi văn bản.
4. Biên dịch tệp ngôn ngữ sang nhị phân:
   ```bash
   python manage.py compilemessages
   ```
5. Khởi động lại máy chủ CRM để áp dụng ngôn ngữ mới.



---
