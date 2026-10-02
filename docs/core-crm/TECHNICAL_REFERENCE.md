# TÀI LIỆU KỸ THUẬT PHÂN HỆ CRM NỀN TẢNG (CORE CRM REFERENCE)

> Hợp nhất tổng quan kiến trúc, hướng dẫn triển khai Production và chi tiết các ứng dụng lõi của Django CRM monolith.

## 📑 Mục Lục Tài Liệu Hợp Nhất (Consolidated Table of Contents)

- [docs/core-crm/README.md](#source-docs-core-crm-README-md)
- [docs/core-crm/crm_system_overview.md](#source-docs-core-crm-crm_system_overview-md)
- [docs/core-crm/installation_and_configuration_guide.md](#source-docs-core-crm-installation_and_configuration_guide-md)
- [docs/core-crm/crm_app_features.md](#source-docs-core-crm-crm_app_features-md)
- [docs/core-crm/django-crm_task_features.md](#source-docs-core-crm-django-crm_task_features-md)
- [docs/core-crm/django-crm_memo_features.md](#source-docs-core-crm-django-crm_memo_features-md)
- [docs/core-crm/django-crm_analytics_app_overview.md](#source-docs-core-crm-django-crm_analytics_app_overview-md)

---

<a id="source-docs-core-crm-README-md"></a>

## 📄 Phần Tài Liệu: `docs/core-crm/README.md`

# 🏛️ Tài Liệu Phân Hệ CRM Nền Tảng (Core CRM Platform)

> **Phân loại trạng thái: AS-IS Documentation**  
> Thư mục này tập hợp toàn bộ tài liệu đặc tả, hướng dẫn vận hành và cẩm nang triển khai của **nền tảng CRM nguyên khối (Monolith Django-CRM)** hiện hữu. Đây là tầng dữ liệu và nghiệp vụ chân lý (*Business Truth*) mà Hệ sinh thái Multi-Agent AI vận hành xung quanh.

---

## 🗺️ Bản Đồ Tài Liệu CRM Nền Tảng

Hệ thống tài liệu được phân chia thành 3 nhóm chuyên biệt:

```text
docs/core-crm/
├── README.md                                 # Bản đồ điều hướng tài liệu CRM nền tảng (Tệp này)
├── crm_system_overview.md                    # Tổng quan nền tảng, cơ chế lọc, phân quyền & tìm kiếm
├── installation_and_configuration_guide.md   # Cẩm nang cài đặt chi tiết trên môi trường Linux/Production
├── django-crm_user_guide.md                  # Cẩm nang người dùng cuối toàn diện cho các vai trò
└── [Tài liệu phân hệ chuyên sâu]:
    ├── crm_app_features.md                   # Phân hệ CRM lõi (Requests, Leads, Deals, Payments, Shipments)
    ├── django-crm_task_features.md           # Phân hệ Công việc (Tasks, Subtasks, Projects, Phân cấp)
    ├── django-crm_memo_features.md           # Phân hệ Tờ trình nội bộ (Office Memos & Resolutions)
    └── django-crm_analytics_app_overview.md  # Phân hệ Báo cáo (Funnel, Doanh thu & Ảnh chụp định kỳ)
```

---

## 📚 Nhóm 1: Tổng Quan & Hướng Dẫn Vận Hành Hệ Thống

| Tài Liệu | Nội Dung Chính | Đối Tượng Phù Hợp |
|:---|:---|:---:|
| **[Tổng Quan Hệ Thống CRM](crm_system_overview.md)** | Bức tranh tổng thể về CRM: cơ chế phân quyền vai trò (RBAC), thanh lọc đa tầng bên phải, tìm kiếm định danh theo mã ID/Ticket, khung chat trao đổi nội bộ gắn liền Deal/Task. | Toàn bộ nhân sự & Quản trị viên |
| **[Hướng Dẫn Cài Đặt & Cấu Hình](installation_and_configuration_guide.md)** | Hướng dẫn triển khai môi trường máy chủ chuẩn Production: cài đặt dependencies, cấu hình PostgreSQL, NGINX Reverse Proxy, Gunicorn Daemon, và bảo mật hệ thống. | Quản trị viên Hệ thống / DevOps |
| **[Cẩm Nang Người Dùng Toàn Diện](django-crm_user_guide.md)** | Hướng dẫn thao tác thực hành từng bước trên giao diện Web: tạo yêu cầu, chuyển đổi cơ hội, phân công công việc, xuất dữ liệu và đổi mật khẩu. | Nhân viên Kinh doanh & Điều phối viên |

---

## ⚙️ Nhóm 2: Chi Tiết Các Phân Hệ Nghiệp Vụ Cốt Lõi

Dưới đây là các tài liệu mô tả chi tiết từng Django App nền tảng trong mã nguồn:

### 1. [Phân Hệ CRM Lõi (crm_app_features.md)](crm_app_features.md)
* **Ứng dụng Django**: `crm/`
* **Đối tượng nghiệp vụ**: `Request`, `Lead`, `Contact`, `Company`, `Deal`, `Product`, `Payment`, `Shipment`.
* **Năng lực cốt lõi**:
  - Tiếp nhận Yêu cầu thương mại tự động từ Web form / Email; bộ lọc loại trừ tên miền email miễn phí.
  - Vòng đời Cơ hội bán hàng (Deals): di chuyển qua các giai đoạn, quản lý lý do đóng deal (Won/Lost).
  - Quản lý Báo giá, Đa tiền tệ với tỷ giá tự động và kiểm soát các đợt thanh toán (Payments).
  - Lệnh đóng gói và giao hàng (Shipments).

### 2. [Phân Hệ Quản Lý Công Việc (django-crm_task_features.md)](django-crm_task_features.md)
* **Ứng dụng Django**: `tasks/`
* **Đối tượng nghiệp vụ**: `Task`, `Project`, `TaskStage`.
* **Năng lực cốt lõi**:
  - Quản lý công việc đa cấp: Nhiệm vụ chính và danh sách công việc con (Subtasks).
  - Ràng buộc đóng việc: Công việc con đang hoạt động sẽ chặn đóng công việc cha; hoàn thành toàn bộ công việc con có thể tự động đóng công việc cha.
  - Phân quyền theo người chịu trách nhiệm, người phối hợp và dự án liên kết.

### 3. [Phân Hệ Tờ Trình & Nghị Quyết Nội Bộ (django-crm_memo_features.md)](django-crm_memo_features.md)
* **Ứng dụng Django**: `tasks/`
* **Đối tượng nghiệp vụ**: `Memo`, `Resolution`.
* **Năng lực cốt lõi**:
  - Quy trình Tờ trình điện tử (Office Memo): Nhân viên lập đề xuất ngân sách, chính sách hoặc kiến nghị.
  - Quy trình phê duyệt phân cấp: Cấp quản lý xem xét, ban hành Nghị quyết phê duyệt hoặc từ chối.
  - Lưu trữ lịch sử quyết định bất biến phục vụ công tác thanh tra và kiểm toán nội bộ.

### 4. [Phân Hệ Báo Cáo & Phân Tích Dữ Liệu (django-crm_analytics_app_overview.md)](django-crm_analytics_app_overview.md)
* **Ứng dụng Django**: `analytics/`
* **Đối tượng nghiệp vụ**: `RequestStat`, `DealStat`, `IncomeStat`, `SalesFunnel`, `ConversionStat`, `IncomeStatSnapshot`.
* **Năng lực cốt lõi**:
  - Báo cáo Phễu bán hàng (Sales Funnel) và phân tích tỷ lệ chuyển đổi qua từng giai đoạn.
  - Tổng quan thu nhập (Income Summary): Phân loại doanh thu theo xác suất (Đảm bảo, Xác suất cao, Xác suất thấp).
  - Cơ chế Chụp ảnh doanh thu định kỳ (Snapshots): Đóng băng dữ liệu doanh số tại thời điểm cuối tháng để so sánh tăng trưởng chu kỳ.

---

## 🔗 Liên Kết Đến Kiến Trúc Nâng Cấp Multi-Agent AI (TARGET)

Khi nghiên cứu kiến trúc hiện đại hóa AI của hệ thống, vui lòng tham khảo các tài liệu mục tiêu:

- 📋 **[Đặc Tả Nâng Cấp Tổng Thể Multi-Agent](../multi_agent_crm_upgrade_specification.md)**: Kiến trúc phân tầng Control Plane và LLM Sidecar.
- 🔄 **[Modules, Dataflows & Contracts](../modules_and_dataflows.md)**: Luồng chuyển dịch dữ liệu từ AS-IS sang TARGET.
- 👥 **[Personas & Acceptance Gates](../personas_and_use_cases.md)**: Ma trận 18 ca sử dụng và các cổng an toàn.
- 🤖 **[Bản Đồ 9 AI Agent Chuyên Biệt](../agents/README.md)**: Đặc tả chi tiết từng Agent từ Agent 0 đến Agent 8.



---

<a id="source-docs-core-crm-crm_system_overview-md"></a>

## 📄 Phần Tài Liệu: `docs/core-crm/crm_system_overview.md`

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



---

<a id="source-docs-core-crm-installation_and_configuration_guide-md"></a>

## 📄 Phần Tài Liệu: `docs/core-crm/installation_and_configuration_guide.md`

# Hướng Dẫn Cài Đặt & Cấu Hình crm-with-multi-agent-system

## Mục Lục

- [1. Giới thiệu tổng quan](#1-gioi-thieu-tong-quan)
- [2. Cài đặt dự án](#2-cai-dat-du-an)
  - [Sao chép mã nguồn (Clone repository)](#sao-chep-ma-nguon-clone-repository)
  - [Cài đặt các gói phụ thuộc](#cai-dat-cac-goi-phu-thuoc)
- [3. Cấu hình thiết lập hệ thống (Settings)](#3-cau-hinh-thiet-lap-he-thong-settings)
  - [Cấu hình cơ sở dữ liệu (DATABASES)](#cau-hinh-co-so-du-lieu-databases)
  - [Cấu hình máy chủ thư điện tử (EMAIL_HOST)](#cau-hinh-may-chu-thu-dien-tu-email_host)
  - [Cấu hình quản trị viên (ADMINS)](#cau-hinh-quan-tri-vien-admins)
- [4. Kiểm thử hệ thống và cơ sở dữ liệu](#4-kiem-thu-he-thong-va-co-so-du-lieu)
- [5. Nạp dữ liệu khởi tạo mặc định](#5-nap-du-lieu-khoi-tao-mac-dinh)
- [6. Khởi chạy CRM trên máy chủ phát triển](#6-khoi-chay-crm-tren-may-chu-phat-trien)
- [7. Truy cập cổng CRM và cổng Quản trị](#7-truy-cap-cong-crm-va-cong-quan-tri)
- [8. Khai báo tên miền CRM](#8-khai-bao-ten-mien-crm)
- [9. Cập nhật phần mềm CRM](#9-cap-nhat-phan-mem-crm)
- [10. Bản địa hóa và dịch giao diện đa ngôn ngữ](#10-ban-dia-hoa-va-dich-giao-dien-da-ngon-ngu)
- [11. Hệ thống trợ giúp tích hợp](#11-he-thong-tro-giup-tich-hop)
- [12. Thêm và quản lý người dùng](#12-them-va-quan-ly-nguoi-dung)
  - [Quyền hạn đối tượng](#quyen-han-doi-tuong)
  - [Các nhóm vai trò (Roles)](#cac-nhom-vai-tro-roles)
  - [Phòng ban (Departments)](#phong-ban-departments)
- [13. Thiết lập tiếp nhận yêu cầu thương mại](#13-thiet-lap-tiep-nhan-yeu-cau-thuong-mai)
  - [Nguồn tiếp nhận tiềm năng (Lead Sources)](#nguon-tiep-nhan-tiem-nang-lead-sources)
  - [Tích hợp biểu mẫu liên hệ Website](#tich-hop-bieu-mau-lien-he-website)
  - [Bảo vệ bằng Google reCAPTCHA v3](#bao-ve-bang-google-recaptcha-v3)
  - [Định vị địa lý đối tác bằng IP (GeoIP2)](#dinh-vi-dia-ly-doi-tac-bang-ip-geoip2)
- [14. Cấu hình tài khoản email nhân viên](#14-cau-hinh-tai-khoan-email-nhan-vien)
- [15. Ứng dụng khách IMAP4 và xác thực OAuth 2.0](#15-ung-dung-khach-imap4-va-xac-thuc-oauth-20)
- [16. Danh mục sản phẩm & dịch vụ](#16-danh-muc-san-pham--dich-vu)
- [17. Quản lý tiền tệ và tỷ giá](#17-quan-ly-tien-te-va-ty-gia)
- [18. Email Marketing hàng loạt (Massmail)](#18-email-marketing-hang-loat-massmail)
- [19. Tổng đài thoại VoIP và tin nhắn đa kênh](#19-tong-dai-thoai-voip-va-tin-nhan-da-kenh)

---

## 1. Giới Thiệu Tổng Quan

**[crm-with-multi-agent-system](https://github.com/NotJimmy97/crm-with-multi-agent-system/)** là nền tảng Quản trị Quan hệ Khách hàng mã nguồn mở với giao diện web trực quan. Hệ thống được xây dựng trên nền tảng Django Admin và ngôn ngữ Python 3.12+, tích hợp kiến trúc Multi-Agent AI 9 Agent chuyên biệt.

Dự án bao gồm 4 phân hệ chính:
- **CÔNG VIỆC (TASKS)**: Quản lý công việc phân cấp, dự án và tờ trình nội bộ (Memos).
- **CRM LÕI (CRM)**: Quản trị chu trình bán hàng từ Yêu cầu (Request), Tiềm năng (Lead), Khách hàng, Cơ hội (Deal) đến Thanh toán và Giao hàng.
- **PHÂN TÍCH (ANALYTICS)**: Báo cáo phễu bán hàng (Sales Funnel), dự báo thu nhập và chuyển đổi doanh số.
- **TIẾP THỊ EMAIL (MASS MAIL)**: Gửi email marketing tự động theo hạn ngạch an toàn.

---

## 2. Cài Đặt Dự Án

### Yêu cầu môi trường
- Python 3.10+ (khuyến nghị Python 3.12 trở lên)
- Hệ quản trị CSDL: PostgreSQL 14+, MySQL 8.0.11+ hoặc SQLite (phát triển thử nghiệm)

### Sao chép mã nguồn (Clone repository)
```bash
git clone https://github.com/NotJimmy97/crm-with-multi-agent-system.git
cd crm-with-multi-agent-system
```

### Cài đặt các gói phụ thuộc
Khởi tạo và kích hoạt môi trường ảo:
```bash
# Linux / macOS
python3 -m venv .venv
source .venv/bin/activate

# Windows
py -m venv .venv
.venv\Scripts\activate
```

Cài đặt danh sách thư viện từ `requirements.txt`:
```bash
pip install -U pip
pip install -r requirements.txt
```

---

## 3. Cấu Hình Thiết Lập Hệ Thống (Settings)

Tệp cấu hình chính đặt tại: `webcrm/settings.py`.  
Khuyến nghị lưu cấu hình ghi đè môi trường cục bộ trong `webcrm/local_settings.py`.

### Cấu hình cơ sở dữ liệu (DATABASES)
Cấu hình tham số kết nối PostgreSQL hoặc MySQL:
```python
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': 'crm_db',
        'USER': 'crm_user',
        'PASSWORD': 'your_secure_password',
        'HOST': 'localhost',
        'PORT': '5432',
    }
}
```

### Cấu hình máy chủ thư điện tử (EMAIL_HOST)
Khai báo cổng SMTP để hệ thống gửi thông báo và email nghiệp vụ:
```python
EMAIL_HOST = 'smtp.gmail.com'
EMAIL_PORT = 587
EMAIL_USE_TLS = True
EMAIL_HOST_USER = 'your_company@gmail.com'
EMAIL_HOST_PASSWORD = 'your_app_password'
```

### Cấu hình danh sách Quản trị viên (ADMINS)
```python
ADMINS = [
    ("Jimmy", "nhattunguyen97@gmail.com"),
]
```

---

## 4. Kiểm Thử Hệ Thống và Cơ Sở Dữ Liệu

Chạy bộ unit test tích hợp sẵn (~90% độ bao phủ mã nguồn):
```bash
python manage.py test tests/ --noinput
```

---

## 5. Nạp Dữ Liệu Khởi Tạo Mặc Định

Áp dụng cấu trúc bảng CSDL và nạp dữ liệu ban đầu:
```bash
python manage.py migrate
python manage.py createsuperuser
```

---

## 6. Khởi Chạy CRM Trên Máy Chủ Phát Triển

```bash
python manage.py runserver
```
CRM sẽ lắng nghe tại `http://127.0.0.1:8000`.

---

## 7. Truy Cập Cổng CRM và Cổng Quản Trị

- **Cổng CRM cho người dùng nghiệp vụ & nhân viên kinh doanh**:  
  `http://127.0.0.1:8000/vi/123/` (sử dụng tài khoản nhân viên)
- **Cổng Quản trị dành cho Superuser**:  
  `http://127.0.0.1:8000/vi/456-admin/` (sử dụng tài khoản superuser)

---

## 8. Khai Báo Tên Miền CRM

1. Trong trang Admin: `Sites > Sites`, thêm site và khai báo tên miền chính xác.
2. Trong `webcrm/settings.py`, thêm tên miền vào danh sách `ALLOWED_HOSTS`.

---

## 9. Cập Nhật Phần Mềm CRM

1. Tách cấu hình riêng vào `webcrm/local_settings.py`.
2. Kéo mã nguồn mới từ Git.
3. Chạy lệnh migrate: `python manage.py migrate --settings=webcrm.local_settings`
4. Thu thập static files: `python manage.py collectstatic --noinput --settings=webcrm.local_settings`

---

## 10. Bản Địa Hóa và Dịch Giao Diện Đa Ngôn Ngữ

Hệ thống hỗ trợ hơn 20 ngôn ngữ qua hệ thống `gettext`. Để cập nhật bản dịch:
```bash
python manage.py makemessages -l vi
python manage.py compilemessages
```

---

## 11. Hệ Thống Trợ Giúp Tích Hợp

- Chú giải công cụ (Tooltip) tự động bật khi rê chuột qua biểu tượng.
- Biểu tượng dấu hỏi `(?)` tại góc phải điều hướng đến tài liệu nghiệp vụ chi tiết của từng trang.

---

## 12. Thêm và Quản Lý Người Dùng

Phân quyền chặt chẽ theo 4 quyền: Thêm, Xem, Sửa, Xóa và các nhóm vai trò nghiệp vụ:
- `chiefs`: Ban Giám đốc
- `managers`: Nhân viên Kinh doanh
- `operators`: Nhân viên Tiếp nhận yêu cầu
- `co-workers`: Nhân sự nội bộ làm việc với Công việc (Tasks)
- `task_operators`: Điều phối viên Công việc
- `accountants`: Kế toán viên

Tạo phòng ban tại `(ADMIN) Home > Common > Departments` để phân nhóm nhân sự tự động.

---

## 13. Thiết Lập Tiếp Nhận Yêu Cầu Thương Mại

- **Tiếp nhận tự động qua POST API**: Endpoint `/vi/add-request/`
- **Nhúng Form qua iFrame**: `https://<domain>/vi/contact-form/<uuid>/`
- **Google reCAPTCHA v3**: Cấu hình `GOOGLE_RECAPTCHA_SITE_KEY` và `GOOGLE_RECAPTCHA_SECRET_KEY`
- **GeoIP2 Geolocation**: Đặt CSDL MaxMind vào `media/geodb/` và bật `GEOIP = True`

---

## 14. Cấu Hình Tài Khoản Email Nhân Viên

Tại `(ADMIN) Home > Mass mail > Email Accounts`:
- Đánh dấu `Main` cho tài khoản gửi thư chính của nhân viên.
- Đánh dấu `Massmail` nếu dùng cho gửi chiến dịch tiếp thị.
- Đánh dấu `Do import` để hệ thống tự động quét và nhập thư từ khách hàng.

---

## 15. Ứng Dụng Khách IMAP4 và Xác Thực OAuth 2.0

Hỗ trợ đồng bộ thư 2 chiều tự động qua IMAP4 và giao thức bảo mật OAuth 2.0 hiện đại đối với Gmail và Microsoft 365.

---

## 16. Danh Mục Sản Phẩm & Dịch Vụ

- `(ADMIN) Home > Crm > Product categories`: Khởi tạo cây danh mục sản phẩm.
- `(ADMIN) Home > Crm > Products`: Khai báo giá bán, thuế suất, phân loại hàng hóa hoặc dịch vụ.

---

## 17. Quản Lý Tiền Tệ và Tỷ Giá

Hỗ trợ giao dịch đa tiền tệ. Cấu hình dịch vụ cập nhật tỷ giá tự động qua backend trong `crm/backends/` và biến cấu hình `LOAD_RATE_BACKEND`.

---

## 18. Email Marketing Hàng Loạt (Massmail)

Chiến dịch tiếp thị email hàng loạt tự động, kiểm soát hạn ngạch gửi theo giờ tránh rơi vào Blacklist của các nhà cung cấp dịch vụ thư tín.

---

## 19. Tổng Đài Thoại VoIP và Tin Nhắn Đa Kênh

Tích hợp tổng đài thoại IP Zadarma (`voip/settings.py`) hỗ trợ gọi trực tiếp từ CRM và kết nối tin nhắn nhanh qua Zalo, WhatsApp, Telegram.



---

<a id="source-docs-core-crm-crm_app_features-md"></a>

## 📄 Phần Tài Liệu: `docs/core-crm/crm_app_features.md`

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



---

<a id="source-docs-core-crm-django-crm_task_features-md"></a>

## 📄 Phần Tài Liệu: `docs/core-crm/django-crm_task_features.md`

# Hướng Dẫn Chi Tiết Tính Năng Phân Hệ Quản Lý Công Việc (Tasks)

Phân hệ **Quản lý công việc (Tasks)** trong hệ thống [crm-with-multi-agent-system](https://github.com/NotJimmy97/crm-with-multi-agent-system) giúp tối ưu hóa công tác giao việc, theo dõi tiến độ và cộng tác nội bộ một cách chặt chẽ và minh bạch.  
Hệ thống hỗ trợ cả công việc cá nhân lẫn công việc nhóm liên phòng ban, tích hợp sâu vào quy trình dự án và cơ chế thông báo tức thời.

---

## 1. Các Tính Năng Cốt Lõi

### Khởi Tạo Công Việc (Task Creation)

- Người dùng có thể tự tạo công việc cho chính mình hoặc nhận công việc được giao từ cấp quản lý/trưởng bộ phận.
- Cho phép chia nhỏ công việc chính thành nhiều **Công việc con (Subtasks)** để phân công cho từng cá nhân phụ trách.
- Liên kết công việc với **Dự án (Project)** để quản lý bức tranh tổng thể.
- Đính kèm tệp tin tài liệu và gắn thẻ (Tags) phân loại giúp quản lý khoa học.

#### Các bước tạo một công việc mới:
1. Truy cập vào mục **"Công việc" (Tasks)** từ menu điều hướng chính.
2. Nhấn nút **"Thêm công việc"** và điền các thông tin:
   - Tên công việc, mô tả chi tiết, hạn hoàn thành (Due date), mức độ ưu tiên (Cao / Trung bình / Thấp).
   - Chọn người chịu trách nhiệm chính (Responsible/Executor) hoặc phân công cho cả nhóm.
   - Thêm người theo dõi (Subscribers) và đính kèm các tài liệu liên quan.
   - Nhấn Lưu: hệ thống sẽ tự động gửi thông báo đến các thành viên liên quan.

---

### Phân Định Vai Trò Trong Công Việc (Task Roles)

- **Người tạo & Đồng sở hữu (Owners & Co-Owners)**: Người lập công việc và các cấp quản lý (mặc định trưởng bộ phận là co-owner) có toàn quyền chỉnh sửa và phê duyệt.
- **Người chịu trách nhiệm (Responsible / Executors)**: Cá nhân trực tiếp nhận nhiệm vụ và thực thi công việc đến khi hoàn tất.
- **Người theo dõi (Subscribers)**: Các bên liên quan nhận thông báo khi có cập nhật tiến độ hoặc bình luận mới.
- **Điều phối viên (Task Operators)**: Quản trị viên phân hệ có quyền giám sát và can thiệp điều phối toàn diện.

---

### Trạng Thái & Giai Đoạn Công Việc (Statuses & Stages)

- Công việc di chuyển qua các trạng thái rõ ràng:  
  **Chờ thực hiện (Pending)** ➔ **Đang tiến hành (In Progress)** ➔ **Đã hoàn thành (Completed)** ➔ **Tạm hoãn (Postponed)** ➔ **Đã hủy (Canceled)**.
- Trạng thái có thể cập nhật thủ công bởi người thực hiện hoặc tự động chuyển đổi dựa trên tiến độ hoàn thành của các công việc con (Subtasks).

---

### Thông Báo & Khung Chat Trao Đổi

- **Thông báo tự động:**
  - Mọi thành viên tham gia nhận thông báo qua chuông hệ thống CRM và Email khi có bất kỳ thay đổi trạng thái, giao việc mới hoặc hoàn tất công việc.
- **Khung Chat nội bộ:**
  - Tích hợp tính năng nhắn tin và trao đổi tài liệu trực tiếp gắn liền với từng công việc.
  - Nhấp vào nút **"Tin nhắn+"** để mở khung thảo luận chuyên biệt.

---

### Bộ Lọc, Sắp Xếp & Gắn Thẻ (Tags)

- **Bộ lọc thông minh:** Nằm ở thanh bên phải, hỗ trợ lọc nhanh theo Trạng thái, Độ ưu tiên, Phòng ban và Hạn hoàn thành.
- **Quy tắc sắp xếp:** Mặc định theo ngày tạo, nhưng khuyến nghị sắp xếp theo **"Ngày bước tiếp theo" (Next Step Date)** để ưu tiên xử lý các việc gấp trong ngày.
- **Thẻ phân loại (Tags):** Gắn nhãn nhận diện (ví dụ: `Họp Giao Ban`, `Dự Án Q3`, `Khẩn Cấp`) giúp gom nhóm dữ liệu nhanh chóng.

---

## 2. Tính Năng Nâng Cao

1. **Công Việc Con (Subtasks) & Phối Hợp Nhóm:**
   - Trong một công việc nhóm lớn, mỗi nhân sự tự tạo công việc con của mình.
   - Khi tất cả các công việc con hoàn thành, công việc chính sẽ tự động được cập nhật tiến độ tương ứng.
2. **Hệ Thống Nhắc Việc Cá Nhân (Reminders):**
   - Đặt lịch hẹn nhắc nhở cá nhân trước giờ họp hoặc trước thời hạn chót nộp báo cáo.
3. **Trường "Hành Động Tiếp Theo" (Next Step & Step Date):**
   - Nhập hành động cụ thể cần làm tiếp theo và ngày thực hiện. Hệ thống sẽ tự động lưu vào trường Lịch sử tiến trình (Workflow History) và đưa công việc lên vị trí ưu tiên trong danh sách công việc hàng ngày.

---

## 3. Khuyến Nghị Thực Hành Tốt Nhất (Best Practices)

- **Chuyển giao việc miệng thành Task**: Khi nhận chỉ đạo qua điện thoại hoặc trao đổi trực tiếp, hãy lập ngay Task trên CRM để lưu vết minh bạch và có căn cứ đánh giá hiệu quả công việc.
- **Cập nhật tiến độ thường xuyên**: Luôn thay đổi trạng thái sang "Đang tiến hành" khi bắt tay làm và ghi chú bước tiếp theo để cấp quản lý nắm bắt mà không cần hỏi dồn.
- **Đóng Task đúng chuẩn**: Khi hoàn thành, luôn bấm nút xác nhận hoàn tất để hệ thống gửi lời cảm ơn/thông báo đến người giao việc và đưa task ra khỏi danh sách đang chờ.



---

<a id="source-docs-core-crm-django-crm_memo_features-md"></a>

## 📄 Phần Tài Liệu: `docs/core-crm/django-crm_memo_features.md`

# Tính Năng Tờ Trình Nội Bộ (Office Memo) trong crm-with-multi-agent-system

Trong hệ thống [crm-with-multi-agent-system](https://github.com/NotJimmy97/crm-with-multi-agent-system), **Tờ trình (Office Memo)** là phương tiện giao tiếp hành chính chính thức bằng văn bản nội bộ.  
Tờ trình cho phép nhân viên gửi đề xuất, báo cáo tiến độ hoặc xin ý kiến chỉ đạo lên Trưởng phòng hoặc Ban Giám đốc công ty để xem xét và ra quyết định. Ngoài ra, người dùng cũng có thể tạo tờ trình cho chính mình như một danh sách công việc cần theo dõi (To-Do List).

---

## 1. Vai Trò & Phân Quyền Truy Cập (Roles & Access Control)

Người dùng tham gia xử lý một tờ trình dưới 3 vai trò chính:

### Người tạo (Owner / Author)
Nhân sự khởi tạo tờ trình, có quyền soạn thảo nội dung ban đầu, đính kèm tài liệu và gửi đi phê duyệt.

### Người nhận (Recipient)
Cấp quản lý trực tiếp hoặc Ban Giám đốc nhận tờ trình để xem xét, cho ý kiến chỉ đạo, phê duyệt hoặc giao việc cụ thể (tạo Task).

### Người theo dõi (Subscriber)
Những nhân sự liên quan được thêm vào để nắm bắt thông tin. Họ có quyền xem nội dung và tham gia thảo luận trong khung chat nhưng không được phép chỉnh sửa văn bản.

---

## 2. Các Trạng Thái Của Tờ Trình (Memo States)

Một tờ trình sẽ luân chuyển qua 4 trạng thái nghiệp vụ:

1. **Bản nháp (Draft)**:  
   Đang trong quá trình soạn thảo, chỉ duy nhất người tạo (và Quản trị viên hệ thống) nhìn thấy. Ở trạng thái này chưa có bất kỳ thông báo nào được gửi đi.
2. **Chờ xem xét (Pending)**:  
   Đã được gửi đến người nhận nhưng cấp quản lý chưa mở ra xem xét hoặc chưa đưa ra ý kiến phản hồi.
3. **Đã xem xét / Đã phê duyệt (Reviewed)**:  
   Người nhận đã xem xét nội dung, đưa ra phản hồi hoặc đã chỉ đạo chuyển hóa tờ trình thành các công việc (Tasks) hoặc dự án (Projects) cụ thể.
4. **Tạm hoãn (Postponed)**:  
   Tờ trình đã được tiếp nhận nhưng được đánh dấu tạm hoãn để bổ sung thêm dữ liệu hoặc chờ thời điểm phù hợp để quyết định.

---

## 3. Tính Riêng Tư & Bảo Mật (Visibility)

Chỉ những người có liên quan trực tiếp đến tờ trình (Người tạo, Người nhận, Người theo dõi) và Quản trị viên CRM mới có quyền truy cập xem nội dung. Điều này đảm bảo tính bảo mật nghiêm ngặt cho các đề xuất nhạy cảm về tài chính hoặc nhân sự.

---

## 4. Khởi Tạo & Biên Tập Tờ Trình

### Các bước tạo mới:
1. Vào phân hệ **Công việc (Tasks)** từ thanh menu chính.
2. Nhấn nút **"Thêm mới" (+)** và chọn loại đối tượng **"Tờ trình" (Memo)**.
3. Điền tiêu đề, tóm tắt nội dung, chọn Người nhận phê duyệt, thêm Người theo dõi (nếu cần) và đính kèm các văn bản/hợp đồng dự thảo.
4. *Lưu ý:* Người dùng cũng có thể tạo nhanh một Tờ trình trực tiếp từ bên trong một Cơ hội (Deal), khi đó Tờ trình sẽ tự động liên kết với Deal đó.

### Biên tập tờ trình:
- Khi tờ trình còn ở trạng thái Bản nháp hoặc Chờ xem xét, người tạo có thể bổ sung nội dung hoặc thay đổi tài liệu đính kèm.
- **Quy tắc bất biến:** Một khi Tờ trình đã được Người nhận xem xét và chuyển sang trạng thái *Reviewed*, Người tạo sẽ **bị khóa quyền chỉnh sửa** để đảm bảo tính pháp lý của văn bản.

---

## 5. Thảo Luận & Chuyển Hóa Thành Công Việc (Collaboration & Task Creation)

- **Khung Chat Tờ Trình:** Các bên tham gia có thể trao đổi trực tiếp, nêu thắc mắc và gửi thêm tài liệu bổ sung ngay dưới tờ trình.
- **Tự động tạo Task/Project từ Memo:**  
  Sau khi duyệt, cấp quản lý có thể nhấn nút **"Tạo công việc"** ngay trên giao diện tờ trình. Công việc mới sẽ tự động liên kết với tờ trình gốc, giúp nhân viên cấp dưới nắm rõ bối cảnh và yêu cầu chỉ đạo từ ban giám đốc.
- **Theo dõi tiến độ trực quan:**  
  Trong danh sách tờ trình, hệ thống hiển thị biểu tượng trạng thái màu sắc của các công việc phát sinh từ tờ trình đó, giúp lãnh đạo theo dõi sát sao việc thực thi quyết định của mình.



---

<a id="source-docs-core-crm-django-crm_analytics_app_overview-md"></a>

## 📄 Phần Tài Liệu: `docs/core-crm/django-crm_analytics_app_overview.md`

# Tổng Quan Phân Hệ Phân Tích & Báo Cáo Thống Kê (Analytics)

Phân hệ **Phân tích (Analytics)** trong nền tảng [crm-with-multi-agent-system](https://github.com/NotJimmy97/crm-with-multi-agent-system) là công cụ đắc lực cung cấp góc nhìn chuyên sâu và đa chiều về toàn bộ hoạt động kinh doanh của doanh nghiệp.  
Phân hệ này đặc biệt quan trọng đối với Ban Giám đốc và các Trưởng phòng kinh doanh, giúp chuyển hóa dữ liệu vận hành thô thành các báo cáo trực quan để ra quyết định chiến lược dựa trên dữ liệu thực tế (Data-driven Decision Making).

Nền tảng Django kết hợp cùng cơ sở dữ liệu quan hệ đảm bảo việc tổng hợp, tính toán các chỉ số tài chính và phễu chuyển đổi diễn ra nhanh chóng, chính xác và có độ bảo mật cao.

---

## 1. Các Báo Cáo Phân Tích Trọng Yếu

[<img src="https://github.com/NotJimmy97/crm-with-multi-agent-system/raw/main/docs/pics/income_summary_thumbnail.png" alt="Báo cáo phân tích CRM" align="right" width="190px" style="float: right"/>](https://github.com/NotJimmy97/crm-with-multi-agent-system/blob/main/docs/pics/income_summary_screenshot.png)

### 1.1. Báo Cáo Tổng Hợp Doanh Thu (Income Summary Report)
- Hiển thị chi tiết dòng tiền thực thu trong tháng hiện tại theo từng Cơ hội (Deal), danh mục sản phẩm và khối lượng thanh toán.
- **Dự báo doanh thu tương lai**: Cung cấp bức tranh dự báo dòng tiền cho tháng hiện tại và 2 tháng tiếp theo, phân loại theo 3 mức độ xác thực:
  - *Thanh toán đảm bảo (Guaranteed)*
  - *Xác suất cao (High probability)*
  - *Xác suất thấp (Low probability)*
- **Biểu đồ so sánh trực quan**:
  - Doanh thu 12 tháng gần nhất
  - So sánh cùng kỳ năm trước
  - Doanh thu tích lũy 12 tháng liên tục

### 1.2. Báo Cáo Phễu Bán Hàng (Sales Funnel Report)
- Mô hình hóa trực quan từng giai đoạn của đường ống bán hàng từ lúc tiếp nhận Yêu cầu ➔ Đánh giá Tiềm năng ➔ Báo giá ➔ Đàm phán ➔ Ký hợp đồng.
- Giúp lãnh đạo nhận diện chính xác "điểm nghẽn" (bottlenecks) - nơi các cơ hội thường xuyên bị rơi rụng nhiều nhất để kịp thời điều chỉnh kỹ năng của đội ngũ sales.

### 1.3. Báo Cáo Nguồn Khách Hàng Tiềm Năng (Lead Source Summary)
- Đánh giá hiệu quả sinh lời của từng kênh tiếp thị (Quảng cáo số, Website, Giới thiệu truyền miệng, Triển lãm hội chợ, Mạng xã hội).
- Giúp doanh nghiệp tối ưu hóa ngân sách tiếp thị vào những kênh mang lại tỷ lệ chuyển đổi cao nhất.

### 1.4. Báo Cáo Tỷ Lệ Chuyển Đổi (Conversion Summary)
- Theo dõi xuyên suốt tỷ lệ chuyển hóa từ một Yêu cầu sơ bộ thành một Đơn hàng/Hợp đồng thành công, đo lường năng lực chốt deal của từng nhân viên kinh doanh.

### 1.5. Báo Cáo Lý Do Thất Bại & Đóng Deal (Closing Reason Summary)
- Thống kê nguyên nhân các deal bị hủy hoặc thua đối thủ (ví dụ: Giá cao hơn đối thủ, Thiếu tính năng, Khách hàng dời ngân sách sang năm sau).
- Cung cấp dữ liệu quý giá cho bộ phận Phát triển Sản phẩm và Chính sách giá.

### 1.6. Báo Cáo Tổng Hợp Yêu Cầu & Cơ Hội (Requests & Deals Summary)
- Tổng hợp số lượng, trạng thái, cơ cấu giá trị và danh mục hàng hóa/dịch vụ của toàn bộ các giao dịch đang diễn ra trong hệ thống.

---

## 2. Phân Quyền Truy Cập Báo Cáo

- Mặc định, chỉ Ban Giám đốc công ty, Trưởng phòng kinh doanh và Quản trị viên hệ thống (Superuser) mới được phân quyền truy cập vào phân hệ Analytics.
- Mọi báo cáo đều kết hợp song song giữa bảng số liệu chi tiết và biểu đồ trực quan, hỗ trợ xuất dữ liệu ra file phục vụ các cuộc họp giao ban định kỳ.

---

## 3. Tích Hợp Đồng Bộ Thời Gian Thực

- Phân hệ Analytics tự động trích xuất và tính toán dữ liệu trực tiếp từ các phân hệ CRM, Tasks và Massmail. Mọi giao dịch hoặc thanh toán mới phát sinh đều được phản ánh ngay lập tức trên dashboard quản trị.
- Người dùng có thể tùy biến khoảng thời gian xem báo cáo (theo tháng, quý, năm hoặc khoảng ngày tùy chọn) phù hợp với chu kỳ tài chính của doanh nghiệp.



---
