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
