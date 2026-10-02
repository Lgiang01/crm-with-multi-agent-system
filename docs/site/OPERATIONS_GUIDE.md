# HƯỚNG DẪN TIẾP NHẬN YÊU CẦU & VẬN HÀNH HỆ THỐNG (OPERATIONS GUIDE)

> Hợp nhất cập nhật phần mềm, thiết lập form nhận yêu cầu, cấu hình email nhân viên và trình khách IMAP4.

## 📑 Mục Lục Tài Liệu Hợp Nhất (Consolidated Table of Contents)

- [docs/site/updating_crm_software.md](#source-docs-site-updating_crm_software-md)
- [docs/site/setting_up_adding_requests.md](#source-docs-site-setting_up_adding_requests-md)
- [docs/site/setting_up_email_accounts.md](#source-docs-site-setting_up_email_accounts-md)
- [docs/site/imap4_protocol_client.md](#source-docs-site-imap4_protocol_client-md)

---

<a id="source-docs-site-updating_crm_software-md"></a>

## 📄 Phần Tài Liệu: `docs/site/updating_crm_software.md`

## Cập Nhật Phần Mềm CRM

Hệ thống mã nguồn mở **crm-with-multi-agent-system** liên tục được tối ưu hóa, nâng cấp các phân hệ AI Agent và sửa lỗi.  
Để đảm bảo hệ thống vận hành ổn định, bạn nên tuân thủ quy trình cập nhật chuẩn mực sau:

### 1. Tách Biệt Cấu Hình Cá Nhân Hóa (local_settings.py)
Để tránh bị ghi đè các cấu hình riêng khi kéo mã nguồn mới về, hãy lưu cấu hình riêng vào tệp `webcrm/local_settings.py`. Trong tệp này, thêm dòng:
```python
from .settings import *
# Khai báo các thiết lập ghi đè riêng của bạn ở đây
```
Khi khởi chạy hệ thống, chỉ định tệp cấu hình này:
```bash
python manage.py runserver --settings=webcrm.local_settings
```

### 2. Áp Dụng Migration Cho Cơ Sở Dữ Liệu
Mỗi bản phát hành mới có thể bổ sung các bảng hoặc trường dữ liệu mới. Luôn chạy lệnh áp dụng migration:
```bash
python manage.py migrate --settings=webcrm.local_settings
```

### 3. Thu Thập Tệp Tĩnh (Static Files)
Trên máy chủ sản xuất, sau khi cập nhật mã nguồn cần chạy lệnh thu thập static files:
```bash
python manage.py collectstatic --noinput --settings=webcrm.local_settings
```

!!! Tip "Mẹo thực hành"
    Luôn ghi chú rõ ràng các đoạn code mà bạn tự sửa đổi hoặc mở rộng. Điều này giúp việc giải quyết xung đột (conflict) khi merge phiên bản mới diễn ra nhanh chóng và an toàn.



---

<a id="source-docs-site-setting_up_adding_requests-md"></a>

## 📄 Phần Tài Liệu: `docs/site/setting_up_adding_requests.md`

# Thiết Lập Tiếp Nhận Yêu Cầu Thương Mại (Commercial Requests)

Trong hệ thống **[crm-with-multi-agent-system](https://github.com/NotJimmy97/crm-with-multi-agent-system/){target="_blank"}**, bạn có thể tiếp nhận và thêm các Yêu cầu thương mại (Request objects) theo 3 phương thức: **Thủ công**, **Bán tự động** và **Tự động hoàn toàn**.

- **Chế độ thủ công**: Nhấn nút **"Thêm yêu cầu"** tại menu:  
  `Trang chủ > Crm > Requests` và điền thông tin từ cuộc gọi hoặc gặp gỡ trực tiếp.
- **Chế độ tự động**: Tiếp nhận trực tiếp dữ liệu biểu mẫu từ website, landing page hoặc chatbot đa kênh của công ty.
- **Chế độ bán tự động**: Nhân viên bán hàng hoặc điều phối viên nhập trực tiếp email khách hàng gửi vào hòm thư cá nhân vào CRM qua tính năng đồng bộ.

---

### Nguồn Tiếp Nhận Tiềm Năng (Lead Sources)

Truy cập: `(ADMIN) Trang chủ > Crm > Lead Sources`  
Mỗi Yêu cầu (Request), Tiềm năng (Lead), Người liên hệ (Contact) và Công ty (Company) đều được gắn với một "Nguồn tiếp nhận" (Lead Source) để phục vụ đo lường hiệu quả tiếp thị.  
Mỗi nguồn tiếp nhận được định danh bằng một chuỗi mã UUID duy nhất, được sinh tự động khi tạo mới.

Hệ thống cung cấp sẵn các nguồn mẫu như: *Website công ty*, *Triển lãm*, *Giới thiệu đối tác*, *Mạng xã hội*... Mỗi nguồn có thể gán riêng cho từng phòng ban.

---

### Tích Hợp Biểu Mẫu Liên Hệ Từ Website (Contact Forms)

Hệ thống hỗ trợ 2 cách tiếp nhận dữ liệu từ website vào CRM:

#### 1. Gửi Dữ Liệu Qua Yêu Cầu POST (API)
Biểu mẫu trên website của bạn có thể gửi dữ liệu trực tiếp đến CRM qua phương thức HTTP POST với các trường thông tin:

| Tên trường (Form Field) | Kiểu dữ liệu & Ràng buộc | Mô tả thông tin |
|:---|:---|:---|
| `name` | CharField (tối đa 200 ký tự, bắt buộc) | Họ tên người gửi yêu cầu |
| `email` | EmailField (tối đa 254 ký tự, bắt buộc) | Địa chỉ email liên hệ |
| `subject` | CharField (tối đa 200 ký tự, bắt buộc) | Tiêu đề yêu cầu / Sản phẩm quan tâm |
| `phone` | CharField (tối đa 200 ký tự, bắt buộc) | Số điện thoại liên hệ |
| `company` | CharField (tối đa 200 ký tự, bắt buộc) | Tên công ty / tổ chức của khách hàng |
| `message` | TextField | Nội dung chi tiết yêu cầu |
| `country` | CharField (tối đa 40 ký tự) | Tên quốc gia |
| `city` | CharField (tối đa 40 ký tự) | Tên thành phố |
| `leadsource_token` | UUIDField (bắt buộc, input ẩn) | Mã UUID của nguồn tiếp nhận tương ứng |

- **Địa chỉ URL tiếp nhận POST request**:  
  `https://<tên_miền_CRM>/<mã_ngôn_ngữ>/add-request/`

#### 2. Nhúng Biểu Mẫu CRM Qua iFrame
Bạn chỉ cần nhúng một đoạn mã iFrame đơn giản vào mã HTML của trang web:

```html
<iframe src="https://<tên_miền_CRM>/vi/contact-form/<uuid>/" style="width: 600px; height: 450px; border: none;"></iframe>
```
*(Trong đó `<uuid>` là mã UUID của Lead Source tương ứng).*

#### Kích Hoạt Bảo Vệ Chống Spam Bằng Google reCAPTCHA v3
Để kích hoạt tính năng chống spam tự động, khai báo thông số trong tệp settings:
```python
GOOGLE_RECAPTCHA_SITE_KEY = "<khóa_công_khai_site_key>"
GOOGLE_RECAPTCHA_SECRET_KEY = "<khóa_bí_mật_secret_key>"
```

#### Tự Động Định Vị Quốc Gia & Thành Phố Bằng IP (GeoIP2)
Hệ thống tích hợp thư viện GeoIP2 để tự động xác định vị trí địa lý của khách hàng gửi form:
1. Tải cơ sở dữ liệu miễn phí từ MaxMind (`GeoLite2-Country.mmdb` và `GeoLite2-City.mmdb`) và lưu vào thư mục `media/geodb/`.
2. Đặt `GEOIP = True` trong tệp cấu hình.



---

<a id="source-docs-site-setting_up_email_accounts-md"></a>

## 📄 Phần Tài Liệu: `docs/site/setting_up_email_accounts.md`

## Cấu Hình Tài Khoản Email Nhân Viên

Truy cập: `(ADMIN) Trang chủ > Mass mail > Email Accounts`

Tài khoản hòm thư cần được thiết lập cho các nhân sự giữ vai trò "Điều phối viên" (Operator) và "Nhân viên kinh doanh" (Sales Manager).  
Việc thiết lập này mang lại các lợi ích nghiệp vụ:

- Nhân viên có thể gửi email trao đổi với khách hàng trực tiếp từ giao diện CRM dưới danh nghĩa hòm thư công vụ cá nhân.
- CRM tự động đồng bộ và ghép các email trao đổi bên ngoài vào đúng hồ sơ Cơ hội (Deal) nhờ mã Ticket.
- Cho phép nhân viên nhập trực tiếp các yêu cầu từ email vào hệ thống CRM chỉ với 1 click.
- Hỗ trợ gửi email marketing hàng loạt đại diện bởi chính tài khoản của nhân viên kinh doanh phụ trách khách hàng đó.

---

### Ý Nghĩa Các Trường Thiết Lập

- **"Chính" (Main)**:  
  Một nhân viên có thể sở hữu nhiều tài khoản hòm thư, nhưng email gửi từ CRM sẽ mặc định sử dụng tài khoản được tích chọn là "Chính".
- **"Dùng cho Massmail" (Massmail)**:  
  Tích chọn nếu cho phép hệ thống sử dụng tài khoản này để gửi các chiến dịch email marketing hàng loạt theo hạn ngạch.
- **"Cho phép nhập thư" (Do import)**:  
  Cần bật cho các hòm thư kinh doanh hoặc hòm thư tiếp nhận ghi trên website công ty để hệ thống quét và phát hiện các yêu cầu mới.
- **"Mật khẩu ứng dụng" (Email app password)**:  
  Đối với các dịch vụ bảo mật 2 lớp như Google Workspace hay Microsoft 365, cần tạo và điền "Mật khẩu ứng dụng" (App Password) chuyên biệt thay vì mật khẩu hòm thư chính.
- **Khu vực "Thông tin dịch vụ" (Service information)**:  
  Hiển thị thống kê hoạt động gửi nhận và số lượng email đã đồng bộ của tài khoản.
- **Khu vực "Thông tin bổ sung" (Additional information)**:  
  Khai báo chủ sở hữu tài khoản (Owner) và phòng ban trực thuộc.



---

<a id="source-docs-site-imap4_protocol_client-md"></a>

## 📄 Phần Tài Liệu: `docs/site/imap4_protocol_client.md`

## Ứng Dụng Khách Giao Thức IMAP4 & Xác Thực OAuth2

Hệ thống **[crm-with-multi-agent-system](https://github.com/NotJimmy97/crm-with-multi-agent-system/){target="_blank"}** sử dụng ứng dụng khách giao thức IMAP4 để đồng bộ, xem, nhập và quản lý thư điện tử trực tiếp từ máy chủ email của nhà cung cấp dịch vụ.

### Cơ Chế Đồng Bộ IMAP4
- Hệ thống định kỳ kết nối tới máy chủ IMAP để quét các thư mới.
- Tự động nhận diện mã Ticket định dạng đặc biệt trong tiêu đề thư (ví dụ: `[#tWRMaat3n8Y]`) để phân loại chính xác thư vào hồ sơ Cơ hội (Deal) hoặc Yêu cầu (Request) tương ứng.

### Cấu Hình Xác Thực Hai Lớp OAuth 2.0 (Gmail / Microsoft 365)
Đối với các nhà cung cấp hòm thư yêu cầu xác thực bảo mật OAuth2 hiện đại:
1. Đăng ký ứng dụng trên Google Cloud Console hoặc Azure Portal để nhận **Client ID** và **Client Secret**.
2. Khai báo các khóa xác thực trong cấu hình `webcrm/settings.py`.
3. Nhấn nút "Nhận mã thông báo OAuth2" trên giao diện tài khoản email trong CRM để hoàn tất liên kết bảo mật an toàn mà không cần lưu trữ mật khẩu gốc.



---
