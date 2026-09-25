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
