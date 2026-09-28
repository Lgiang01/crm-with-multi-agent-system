# Agent 5 — Năng lực quản lý công việc và ghi chú (Task and memo capability)

## Trạng thái (Status)

**MỤC TIÊU (TARGET) — chưa triển khai.** Hiện chưa có task service, engine đo lường khối lượng công việc (workload engine) hay cron giám sát SLA. Model Task không có trường `department_id`; nó kế thừa từ `TaskBase` với các giá trị độ ưu tiên Low/Middle/High.

## Các điểm neo HIỆN TRẠNG (AS-IS anchors)

- Giai đoạn Task / hành vi hoạt động: `tasks/models/task.py:13`.
- Các subtask đang hoạt động sẽ chặn việc đóng task cha: `tasks/models/task.py:53`.
- Các subtask được giao đã hoàn thành có thể tự động đóng task cha: `tasks/models/task.py:78`.
- Các tác dụng phụ / thông báo trên Task Admin: `tasks/site/taskadmin.py:228`, `tasks/site/tasksbasemodeladmin.py:394`.

## Vai trò LangGraph

Agent 5 là node deferred chỉ trích xuất memo/task draft. Sidecar nhận source span và actor scope đã làm sạch, trả normalized task draft cùng provenance; không tạo Task, tự chọn assignee, đổi trạng thái parent hay gửi notification. Khi bật trong phase riêng, Django phải lưu proposal/policy trước approval interrupt và dùng idempotency key từ source được server xác thực.

## Năng lực ban đầu (Initial capability)

Việc bóc tách ghi chú (memo) hoặc văn bản **chỉ tạo bản nháp (draft only)**. Đầu ra mục tiêu bao gồm nội dung công việc đề xuất, giả định hạn chót (due date), ràng buộc khớp nối, phạm vi nguồn / phiên bản nguồn gốc (provenance span/source revision), độ ưu tiên được ánh xạ vào các giá trị hiện có `LOW`, `MIDDLE`, `HIGH`, và không tự ý gán quyền cho người thực hiện.

Việc tạo Task bắt buộc phải có sự xác nhận từ quản lý có thẩm quyền. Django trích xuất quyền hạn từ các quy tắc hiện có về dự án/task/chủ sở hữu (owner)/người chịu trách nhiệm (responsible)/đồng sở hữu (co-owner); không chấp nhận quyền hạn phòng ban chỉ vì payload client gửi lên.

## Hợp đồng tạo MỤC TIÊU (TARGET create contract)

- Phiên bản Memo/văn bản nguồn bất biến và các mục nháp đã chọn;
- Tác nhân trích xuất từ server cùng dự án/task cha được phép;
- Khóa lũy nghiệm tiền định: `memo_id + source_span + normalized_task`;
- Xác thực quyền hạn và tính khả dụng của người được giao việc;
- Ánh xạ enum độ ưu tiên hiện có;
- Hành vi transaction, sổ cái thực thi, thông báo / outbox;
- Agent tuyệt đối không có quyền xóa (no delete); việc hủy bỏ phải tuân theo quy trình nghiệp vụ tường minh trong tương lai.

## Khối lượng công việc và SLA (Workload and SLA)

Đầu ra về khối lượng công việc bắt đầu ở chế độ chỉ đọc và giải thích rõ định nghĩa của chỉ số. Hiện tại chưa có bộ đếm thời gian SLA. Bất kỳ cơ chế giám sát sắp đến hạn / quá hạn nào trong tương lai đều cần sự thống nhất về nguồn dữ liệu (`due_date`, `next_step_date`, trạng thái), người nhận, múi giờ, lịch trình, kênh cảnh báo, cơ chế triệt tiêu cảnh báo lặp (suppression) và chỉ số SLO có thể đo lường. Các mốc như "mỗi 30 phút" hay "24 giờ" là các lựa chọn chính sách mục tiêu, không phải hành vi hiện tại.

## Các bài test bắt buộc (Required tests)

- Việc bóc tách văn bản không được tự ý tạo task;
- Phê duyệt của quản lý chỉ tạo task đúng một lần ngay cả khi có các request đồng thời;
- Quy tắc task cha / dự án / người chịu trách nhiệm phải khớp chính xác với hành vi hiện tại;
- Ngăn chặn đóng task cha khi còn subtask hoạt động và test hồi quy tự động đóng task cha;
- Từ chối việc giao việc trái phép;
- Ghi nhận phiên bản memo nguồn;
- Kiểm thử lịch trình cảnh báo và triệt tiêu cảnh báo lặp trước khi kích hoạt tin nhắn SLA.

## Tài liệu tham khảo (References)

- [Hướng dẫn LangGraph sidecar](../langgraph_sidecar_execution.md)
- [Ranh giới luồng Task (Task flow boundary)](../modules_and_dataflows.md#53-tasks)
- [Các chốt chặn theo Use-case (Use-case gates)](../personas_and_use_cases.md)
