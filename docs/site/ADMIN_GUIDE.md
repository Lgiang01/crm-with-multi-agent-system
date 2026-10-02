# CẨM NANG DÀNH CHO QUẢN TRỊ VIÊN HỆ THỐNG (ADMINISTRATOR GUIDE)

> Hợp nhất cấu hình thiết lập, quản lý phân quyền người dùng, hướng dẫn quản trị và đổi tên trường dữ liệu.

## 📑 Mục Lục Tài Liệu Hợp Nhất (Consolidated Table of Contents)

- [docs/site/django_crm_settings.md](#source-docs-site-django_crm_settings-md)
- [docs/site/adding_crm_users.md](#source-docs-site-adding_crm_users-md)
- [docs/site/guide_for_crm_administrator.md](#source-docs-site-guide_for_crm_administrator-md)
- [docs/site/renaming_crm_fields.md](#source-docs-site-renaming_crm_fields-md)

---

<a id="source-docs-site-django_crm_settings-md"></a>

## 📄 Phần Tài Liệu: `docs/site/django_crm_settings.md`

## Cấu Hình Cài Đặt Django CRM

Cấu hình dự án nằm trong tệp `webcrm/settings.py` (*xem trực tiếp trên [GitHub](https://github.com/NotJimmy97/crm-with-multi-agent-system/blob/main/webcrm/settings.py){target="_blank"}*).

!!! Important "Quy tắc cú pháp"
    Cú pháp trong tệp cấu hình phải tuân thủ nghiêm ngặt chuẩn ngôn ngữ [<img src="../icons/python-logo.svg" alt="python logo" width="30" height="30"> Python](https://www.python.org/){target="_blank"}.

Tệp cấu hình được chia thành hai phần chính:
- **Cấu hình chuẩn của Django Framework** (danh sách chi tiết tại [Tài liệu chính thức của Django](https://docs.djangoproject.com/en/dev/ref/settings/){target="_blank"}).
- **Cấu hình riêng của hệ thống CRM**: Được giải thích chi tiết trong phần bình luận trực tiếp bên cạnh từng tham số.

Phần lớn các tham số cấu hình có thể giữ nguyên giá trị mặc định cho môi trường phát triển (Development). Khi đưa lên máy chủ sản xuất (Production), cần điều chỉnh các tham số kết nối cơ sở dữ liệu `DATABASES`, cấu hình gửi thư `EMAIL_HOST` và thông tin quản trị viên `ADMINS`.

### Cấu Hình Cơ Sở Dữ Liệu (DATABASES)

Khai báo thông số kết nối CSDL trong biến `DATABASES`. Tài khoản người dùng cơ sở dữ liệu cần được cấp quyền tạo và xóa bảng để phục vụ việc chạy migration và kiểm thử tự động.

#### Cấu hình MySQL
<img src="../icons/mysql_logo.svg" alt="mysql logo" width="30" height="30"> Đối với MySQL, khuyến nghị:
- Thiết lập bảng múi giờ (timezone table).
- Đặt bảng mã mở rộng:
  - Bảng mã (charset): `utf8mb4`
  - So chiếu (collation): `utf8mb4_general_ci`
- Nếu gặp lỗi tổng hợp dữ liệu khi chạy test, điều chỉnh `sql_mode` chứa `ONLY_FULL_GROUP_BY`.

#### Cấu hình PostgreSQL
<img src="../icons/postgresql_logo.svg" alt="postgresql logo" width="30" height="30"> Đối với PostgreSQL:
- Cài đặt gói kết nối:
  ```bash
  pip install psycopg[binary]
  ```
- Cấu hình múi giờ sang `'UTC'` (khi `USE_TZ = True`).
- Thiết lập mức độ cô lập giao dịch: `default_transaction_isolation: 'read committed'`.

### Cấu Hình Máy Chủ Gửi Thư (EMAIL_HOST)

Hệ thống cần máy chủ SMTP để gửi thông báo công việc và triển khai chiến dịch email marketing:
- `EMAIL_HOST`: Địa chỉ máy chủ SMTP (ví dụ: `smtp.gmail.com`).
- `EMAIL_PORT`: Cổng kết nối (thường là 587 cho TLS hoặc 465 cho SSL).
- `EMAIL_HOST_USER`: Tên đăng nhập hòm thư hệ thống.
- `EMAIL_HOST_PASSWORD`: Mật khẩu ứng dụng (App Password).
- `EMAIL_USE_TLS` hoặc `EMAIL_USE_SSL`: Đặt `True` tương ứng với phương thức mã hóa.

### Danh Sách Quản Trị Viên (ADMINS)

Khai báo danh sách người nhận thông báo khẩn cấp khi hệ thống gặp sự cố mã lỗi 500:

```python
ADMINS = [
    ("Jimmy", "nhattunguyen97@gmail.com"),
]
```



---

<a id="source-docs-site-adding_crm_users-md"></a>

## 📄 Phần Tài Liệu: `docs/site/adding_crm_users.md`

## Thêm Người Dùng, Phân Quyền & Vai Trò Trong CRM

Quản trị viên cần nắm vững cơ chế phân quyền, nhóm vai trò và phòng ban trước khi tạo tài khoản cho nhân sự trong doanh nghiệp.

### Bốn Quyền Cơ Bản Trên Mọi Đối Tượng
Mỗi người dùng hoặc nhóm người dùng có 4 quyền hạn cơ bản trên từng đối tượng (Công việc, Cơ hội, Khách hàng...):
- **Thêm (Add / Create)**: Tạo mới bản ghi.
- **Xem (View)**: Xem thông tin chi tiết.
- **Sửa (Change / Edit)**: Chỉnh sửa dữ liệu.
- **Xóa (Delete)**: Xóa bản ghi khỏi hệ thống.

Hệ thống có thể thay đổi quyền động theo trạng thái của đối tượng. *Ví dụ:* Người dùng có quyền sửa email chung nhưng sẽ không thể sửa nội dung của một email đã nhận từ khách hàng.

### Các Nhóm Vai Trò Tiêu Chuẩn (User Groups / Roles)

| Mã vai trò | Tên vai trò | Phạm vi & Trách nhiệm nghiệp vụ |
|:---|:---|:---|
| `chiefs` | Ban Giám đốc | Quyền truy cập toàn bộ báo cáo phân tích, duyệt tờ trình, giám sát toàn diện |
| `managers` | Nhân viên Kinh doanh | Quản lý Yêu cầu (Request), Cơ hội (Deal), Khách hàng, Báo giá và Email |
| `operators` | Nhân viên Tiếp nhận | Tiếp nhận, xác thực ban đầu các yêu cầu thương mại gửi đến công ty |
| `superoperators` | Điều phối viên cấp cao | Quyền tiếp nhận và điều phối yêu cầu cho nhiều phòng kinh doanh khác nhau |
| `co-workers` | Thành viên nội bộ | Nhóm mặc định gán cho tất cả nhân sự để làm việc với phân hệ Công việc (Tasks) |
| `task_operators` | Điều phối viên Công việc | Quyền can thiệp, sửa đổi Tờ trình và Công việc do người khác tạo khi có sai sót |
| `accountants` | Kế toán viên | Quyền truy cập phân hệ Báo cáo Doanh thu, Thanh toán (Payment) và Tiền tệ |

### Phòng Ban (Departments)
Mỗi phòng ban được tạo tại:  
`(ADMIN) Trang chủ > Common > Departments`  
Khi tạo một phòng ban mới, một nhóm người dùng mang tên tương ứng sẽ tự động được tạo ra. Người dùng được gán vào phòng ban nào sẽ thuộc nhóm dữ liệu của phòng ban đó.

### Thao Tác Thêm Người Dùng Mới
1. Truy cập `(ADMIN) Trang chủ > Authentication and Authorization > Users`.
2. Nhấn **"Add User"**, nhập tên đăng nhập và mật khẩu ban đầu.
3. Trong trang chi tiết người dùng:
   - Điền Họ tên, Email công việc.
   - Tích chọn các **Nhóm vai trò (Groups)** phù hợp (ví dụ: `managers`, `co-workers` và phòng ban `Kinh doanh 1`).
   - Nếu là trưởng bộ phận, thêm vào nhóm `department heads`.
4. Nhấn **Lưu (Save)**.



---

<a id="source-docs-site-guide_for_crm_administrator-md"></a>

## 📄 Phần Tài Liệu: `docs/site/guide_for_crm_administrator.md`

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



---

<a id="source-docs-site-renaming_crm_fields-md"></a>

## 📄 Phần Tài Liệu: `docs/site/renaming_crm_fields.md`

## Đổi Tên Các Trường Hiển Thị Trong CRM

Nếu doanh nghiệp có nhu cầu đổi tên các thuật ngữ hoặc trường dữ liệu (ví dụ: đổi "Khách hàng" thành "Đối tác", "Tỉnh/Thành" thành "Khu vực"), bạn có thể thực hiện theo 2 cách an toàn mà không làm ảnh hưởng đến logic hệ thống:

1. **Sử dụng hệ thống bản dịch (Khuyến nghị)**:  
   Chỉnh sửa chuỗi văn bản tương ứng trong tệp bản dịch `django.po` của ngôn ngữ đang dùng mà không cần can thiệp vào mã nguồn Python.
2. **Thay đổi thuộc tính `verbose_name` trong Models**:  
   Ví dụ trong tệp `crm/models/base_contact.py`:
   ```python
   class BaseContact(models.Model):
       first_name = models.CharField(
           max_length=100,
           verbose_name="Tên gọi thân mật"  # Tùy biến nhãn hiển thị
       )
   ```
Cả hai cách trên đều bảo đảm tính toàn vẹn 100% của cơ sở dữ liệu và hoạt động của CRM.



---
