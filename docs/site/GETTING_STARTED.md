# HƯỚNG DẪN KHỞI ĐẦU & CÀI ĐẶT NHANH (GETTING STARTED)

> Hợp nhất giới thiệu chung, trải nghiệm người dùng, hướng dẫn cài đặt và khởi chạy máy chủ CRM.

## 📑 Mục Lục Tài Liệu Hợp Nhất (Consolidated Table of Contents)

- [docs/site/index.md](#source-docs-site-index-md)
- [docs/site/introduction.md](#source-docs-site-introduction-md)
- [docs/site/installation.md](#source-docs-site-installation-md)
- [docs/site/start_crm.md](#source-docs-site-start_crm-md)

---

<a id="source-docs-site-index-md"></a>

## 📄 Phần Tài Liệu: `docs/site/index.md`

# [<img src="img/django-crm_logo.png" alt="Ảnh chụp màn hình Django CRM" width="50px" align="center" style="float: center"/>](https://github.com/NotJimmy97/crm-with-multi-agent-system/){target="_blank"} Chào Mừng Đến Với Tài Liệu crm-with-multi-agent-system

**[crm-with-multi-agent-system](https://github.com/NotJimmy97/crm-with-multi-agent-system/){target="_blank"}** là ứng dụng Quản trị Quan hệ Khách hàng (CRM) mã nguồn mở với giao diện web hiện đại.  
Hệ thống CRM này được xây dựng trên nền tảng [Django Admin](https://docs.djangoproject.com/en/dev/ref/contrib/admin/){target="_blank"} vững chắc bằng ngôn ngữ lập trình [Python](https://www.python.org/){target="_blank"}. Kiến trúc Multi-Agent AI là lộ trình **TARGET**; xem [trạng thái bàn giao](ai-delivery-status.md) trước khi coi capability AI là đã triển khai.

[<img src="img/django-crm_deals_screenshot_2x1v2.png" alt="Ảnh chụp màn hình CRM Deals" align="center" style="float: center"/>](img/django-crm_deals_screenshot_2x1v2.png){target="_blank"}
<hr/>
<div align="center">
<a class="btn button" href="installation/">Cài đặt CRM</a>
<a class="btn button" href="introduction/">Cẩm nang người dùng</a>
</div><br>

Hệ thống cung cấp giải pháp CRM toàn diện và bao gồm các phân hệ ứng dụng cốt lõi sau:

- __CÔNG VIỆC (TASKS)__: Quản lý công việc phân cấp, dự án và quy trình tờ trình nội bộ (Memos).
- __CRM LÕI (CRM)__: Quản lý toàn diện yêu cầu thương mại (Requests), tiềm năng (Leads), người liên hệ, công ty, cơ hội bán hàng (Deals), sản phẩm, thanh toán.
- __PHÂN TÍCH (ANALYTICS)__: Phễu bán hàng (Sales Funnel), tổng quan thu nhập và 7 báo cáo kinh doanh chuyên sâu.
- __EMAIL TIẾP THỊ (MASS MAIL)__: Phân hệ gửi email marketing hàng loạt tự động với cơ chế kiểm soát hạn ngạch chống spam.

Phân hệ quản lý công việc sẵn sàng sử dụng ngay mà không đòi hỏi cấu hình phức tạp, cho phép từng cá nhân hoặc đội ngũ làm việc với các đối tượng:

- [Công việc (Tasks)](tasks_section.md#tasks) -> Công việc con (Subtasks)
- Dự án (Projects) -> Công việc -> Công việc con
- [Tờ trình (Memos)](tasks_section.md#memos) -> Dự án hoặc Công việc

Mỗi đối tượng trên đều được tích hợp sẵn:

- [<img src="icons/chat-left-text.svg" alt="Biểu tượng Chat" style="vertical-align: sub;" width="17" height="17"> Khung Chat nội bộ](tasks_section.md#chat-in-objects)
- <span style="vertical-align: baseline"><img src="icons/tags.svg" alt="Biểu tượng Tag" width="17" height="17"></span> Thẻ phân loại (Tags)
- <span style="vertical-align: baseline"><img src="icons/alarm.svg" alt="Biểu tượng Chuông" width="17" height="17"></span> Lịch nhắc việc (Reminders)
- [<img src="icons/paperclip.svg" alt="Biểu tượng Đính kèm" style="vertical-align: sub;" width="17" height="17"> Tệp đính kèm](introduction.md#file-object)

Hệ thống thông báo tức thời qua chuông thông báo CRM và Email luôn sẵn sàng. Mặc định mọi người dùng trong hệ thống đều có quyền truy cập phân hệ Công việc này.

Quyền truy cập vào các phân hệ CRM khác được kiểm soát chặt chẽ dựa trên [vai trò người dùng](adding_crm_users.md#user-groups-roles), ví dụ: [Nhân viên kinh doanh](guide_for_sales_manager.md), [Ban Giám đốc](guide_for_company_executives.md), [Quản trị viên](guide_for_crm_administrator.md).  
Để khai thác tối đa sức mạnh của hệ thống, bạn cần thiết lập tích hợp:

- Với các website hoặc cổng thông tin của công ty (nhận form yêu cầu).
- Với hòm thư công ty và hòm thư cá nhân của nhân viên bán hàng (đồng bộ email 2 chiều).
- Khi cần thiết:
    - Tích hợp dịch vụ cập nhật tỷ giá [tiền tệ](currencies.md) tự động.
    - Tích hợp dịch vụ tổng đài thoại VoIP (Zadarma PBX).



---

<a id="source-docs-site-introduction-md"></a>

## 📄 Phần Tài Liệu: `docs/site/introduction.md`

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



---

<a id="source-docs-site-installation-md"></a>

## 📄 Phần Tài Liệu: `docs/site/installation.md`

## Cài Đặt Phần Mềm CRM

Để triển khai phần mềm CRM, bạn cần cài đặt:
[<img src="../icons/python-logo.svg" alt="python logo" width="30" height="30"> Python](https://www.python.org/){target="_blank"} phiên bản 3.10 trở lên (khuyến nghị 3.12+).  
Để làm quen và thử nghiệm ban đầu, bạn có thể sử dụng cơ sở dữ liệu SQLite3 tích hợp sẵn (cấu hình mặc định), nhưng SQLite không phù hợp cho môi trường vận hành thực tế.  
Phần mềm CRM này được tối ưu hóa và tương thích hoàn toàn với các cơ sở dữ liệu cấp doanh nghiệp:

- [<img src="../icons/mysql_logo.svg" alt="mysql logo" width="30" height="30"> MySQL](https://www.mysql.com/){target="_blank"} phiên bản 8.0.11+
- [<img src="../icons/postgresql_logo.svg" alt="postgresql logo" width="30" height="30"> PostgreSQL](https://www.postgresql.org){target="_blank"} phiên bản 14+

Bạn có thể tải hoặc nhân bản mã nguồn dự án qua Git.

### Sao Chép Mã Nguồn (Clone Repository)

Để sao chép kho mã nguồn về máy tính hoặc máy chủ, hãy đảm bảo hệ thống đã cài đặt [Git](https://git-scm.com/downloads){target="_blank"}:

```bash
git clone https://github.com/NotJimmy97/crm-with-multi-agent-system.git
```

Thư mục dự án sẽ được tải về với tên `crm-with-multi-agent-system`.

### Tải Gói Mã Nguồn Nén (ZIP)

Bạn cũng có thể tải toàn bộ mã nguồn dưới dạng tệp nén ZIP và giải nén vào thư mục mong muốn:

<a class="btn button" href="https://github.com/NotJimmy97/crm-with-multi-agent-system/archive/refs/heads/main.zip" style="margin-left: 20%">Tải Gói Mã Nguồn CRM (.zip)</a>

### Cài Đặt Các Gói Phụ Thuộc (Requirements)

Khuyến nghị khởi tạo và kích hoạt môi trường ảo Python biệt lập:

| Thao tác | Linux / macOS                  | Windows (PowerShell/CMD)  |
|----------|--------------------------------|---------------------------|
| Khởi tạo | `python3 -m venv .venv`        | `py -m venv .venv`        |
| Kích hoạt| `source .venv/bin/activate`    | `.venv\Scripts\activate`  |

#### Cài đặt các thư viện cần thiết:

```bash
pip install -U pip
pip install -r requirements.txt
```

Nếu triển khai trên môi trường sản xuất (Production), cần cấu hình thêm Web Server chuyên dụng như [Nginx](https://nginx.org/) hoặc [Apache](https://httpd.apache.org/) kết hợp cùng Gunicorn hoặc uWSGI.

!!! Important "Lưu ý quan trọng"

    Hãy bấm **Star ⭐️** cho repository trên GitHub để ủng hộ sự phát triển của dự án:  
    Nhấn nút "Star" tại góc trên cùng bên phải của [GitHub Repository crm-with-multi-agent-system](https://github.com/NotJimmy97/crm-with-multi-agent-system/){target="_blank"}.



---

<a id="source-docs-site-start_crm-md"></a>

## 📄 Phần Tài Liệu: `docs/site/start_crm.md`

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



---
