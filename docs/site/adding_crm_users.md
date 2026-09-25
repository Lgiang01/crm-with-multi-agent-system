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
