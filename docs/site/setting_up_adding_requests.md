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
