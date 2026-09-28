---
phase: 11
title: "Không gian làm việc Task và Memo cho Trưởng bộ phận (Chief Task Memo Workspace)"
status: pending
priority: P2
effort: "7-10d"
dependencies: [5, 6, 9]
personas: [chief, task_employee, administrator]
release_gate: "bản nháp liên kết nguồn và việc tạo Task được phê duyệt bảo toàn đúng hành vi Task/Admin"
---

# Phase 11: Không gian làm việc Task và Memo cho Trưởng bộ phận (Chief Task Memo Workspace)

## Tổng quan (Overview)

Chuyển đổi Memo thành các bản nháp Task được Trưởng bộ phận (Chief) rà soát và cung cấp các màn hình chỉ đọc về khối lượng công việc (workload) / công việc quá hạn (overdue). Bảo tồn trọn vẹn hành vi hiện tại của Task về công việc cha/con (parent/subtask), người tham gia, tệp đính kèm và gửi thông báo.

## Kết quả đạt được cho người dùng (User Outcome)

Chief xem xét các bản nháp task được liên kết với đoạn văn bản nguồn, chỉnh sửa người được phân công (assignee) / ngày hết hạn (due date) / độ ưu tiên, phê duyệt một lệnh tạo duy nhất; nhân viên chỉ nhìn thấy các bản ghi Task chính thức sau khi đã hoàn tất tạo trên hệ thống.

## Yêu cầu cốt lõi (Requirements)

- Quá trình phân rã Memo tuyệt đối không được tự động tạo hay phân công Task trực tiếp.
- Thẩm quyền Task suy luận từ dự án (project) / owner / co-owner / người phụ trách (responsible) / quyền hiện tại; payload không được tự cung cấp thẩm quyền phòng ban.
- Độ ưu tiên ánh xạ theo các mức hiện có: Thấp (Low) / Trung bình (Middle) / Cao (High), trừ khi có migration riêng được phê duyệt.

## API và Tầng Domain (API and Domain)

| Route | Kết quả |
| --- | --- |
| `POST /tasks/memos/{id}/task-proposals` | Chỉ ở dạng bản nháp |
| `GET /tasks/workload` | Chỉ đọc theo phạm vi |
| `GET /tasks/overdue` | Chỉ đọc theo phạm vi |
| Quản trị approve | Chief nhận quyền thực thi câu lệnh tạo task cuối cùng |

Câu lệnh task trích xuất tái hiện chính xác `save_model` / `save_related` của Admin, người tham gia, tệp đính kèm/M2M, thông báo, quy trình/giai đoạn của task cha và quy tắc tự động đóng (auto-close).

## Cơ sở dữ liệu (Database)

Đề xuất task bao gồm revision của Memo / các đoạn văn bản nguồn (source spans), bản nháp chuẩn hóa, các ứng viên người được phân công, tham chiếu dự án/task cha, ánh xạ độ ưu tiên, giả định ngày hết hạn và idempotency key xác định. Sổ cái thực thi liên kết các Task đã tạo / thông báo outbox.

## Sidecar

Chỉ trả về đề xuất task có cấu trúc / các giả định từ ngữ cảnh Memo/Task được cấp quyền. Tuyệt đối không có công cụ tạo hay phân công task. Gợi ý khối lượng công việc chỉ mang tính giải thích, không phải thẩm quyền quyết định.

## Giao diện & Trải nghiệm người dùng (UI/UX)

Công cụ đối tượng Memo trong Admin và Không gian làm việc Chief trên SPA: bảng đề xuất, đoạn nguồn, người được phân công, độ ưu tiên, ngày hết hạn, bảng chỉ đọc khối lượng công việc/quá hạn. Các ô chỉnh sửa có nhãn/tóm tắt lỗi rõ ràng; nhân viên không thấy giao diện "đã phân công" sớm trước khi hoàn tất.

## Hợp đồng Sự kiện và Ghi log (Events and Logs)

Nạp revision của Memo, đề xuất được tạo/sửa/từ chối/phê duyệt, kết thúc task, kết quả thông báo outbox, xem khối lượng công việc. BFF lan truyền vỏ bọc chuẩn tắc; tuyệt đối không đưa văn bản thô của Memo vào metrics.

## Kế hoạch kiểm thử (Test Plan)

- Unit: Tính toán độ ưu tiên / ngày hết hạn / đề xuất / khối lượng công việc.
- Contract: Phiên bản DTO và sự kiện của task.
- Integration: Phạm vi Chief/nhân viên, dự án/task cha/người phụ trách, tính tương đương M2M/files/thông báo, chặn đóng khi còn subtask active, tự động đóng task cha, phê duyệt trùng lặp/outbox.
- Security: Chặn tiết lộ chéo dự án / người được phân công / đoạn trích nguồn.
- E2E: Sửa/từ chối/phê duyệt, nhân viên chỉ thấy task sau khi kết thúc ghi sổ cái, kiểm thử phím và responsive.
- Recovery: Gửi thông báo thất bại được đối soát mà không tạo trùng lặp Task.

## Tiêu chí Release (Release Gate)

Mỗi thao tác tạo mới đều có revision nguồn, thẩm quyền của Chief, sổ cái thực thi và vượt qua kiểm thử tương đương. Khối lượng công việc/quá hạn duy trì ở chế độ chỉ đọc.

## Phương án Quay lui (Rollback)

Vô hiệu hóa route đề xuất; luồng Admin của Memo/Task hiện có tiếp tục hoạt động bình thường; không tự động xóa Task.

---

## Chi tiết gói thực thi (Detailed Execution Packet)

### Các ràng buộc Model hiện tại cần bảo tồn

Hành vi của `Memo` / `Task` / `Project` được cài đặt trong `tasks/models/`, `tasks/site/memoadmin.py`, `tasks/site/taskadmin.py` và `tasks/site/tasksbasemodeladmin.py`. `Task` có các giai đoạn cha/con, chặn đóng khi còn subtask đang hoạt động, tự động đóng task cha khi các subtask hoàn thành, owner / co-owner / người phụ trách / người theo dõi, tệp đính kèm/M2M, nhắc việc và thông báo. Độ ưu tiên sử dụng ánh xạ Low / Middle / High hiện có; tuyệt đối không tự bịa ra trường `department_id` hay các trường SLA.

### Luồng từ Bản nháp thành Task (Draft-to-task flow)

Django nạp revision của Memo và các đoạn trích nguồn được cấp phép; sidecar trả về văn bản task đề xuất, giả định ngày hết hạn, độ ưu tiên (`LOW|MIDDLE|HIGH`), các ứng viên task cha/dự án và ứng viên người nhận việc kèm độ bất định. Màn hình đề xuất cho phép Chief chỉnh sửa các trường, xóa các mục không cần thiết và chọn người nhận việc được cấp phép. Thao tác phê duyệt tái xác thực revision của Memo, quyền trên dự án/task cha, tính khả dụng của người nhận việc và phạm vi nguồn, sau đó gọi câu lệnh Task đã kiểm tra tương đương dưới khóa xác định: `memo_id + source_span + normalized_task`. Câu lệnh tạo một Task và thông báo một lần duy nhất, hoặc trả về kết quả đã lưu.

### Giao diện chỉ đọc về Khối lượng công việc (Read-only workload UX)

`/tasks/workload` và `/tasks/overdue` suy luận phạm vi từ các quy tắc hiện có về owner / co-owner / người phụ trách / người theo dõi / task-operator, múi giờ và giai đoạn hiện tại. Các thẻ hiển thị định nghĩa chỉ số, mốc thời gian chốt dữ liệu, trạng thái rỗng/không khả dụng/lỗi và các liên kết Task/Memo được cấp quyền. "Gợi ý khối lượng công việc" chỉ mang tính giải thích; không có bộ đếm thời gian SLA hay tự động phân công cho đến khi có chính sách riêng được phê duyệt.

### Kiểm thử (Tests)

Chứng minh việc phân rã không bao giờ tự tạo Task, quyền phê duyệt chỉ thuộc về Chief, từ chối người nhận việc trái phép/chéo dự án, xử lý Memo cũ, phê duyệt trùng lặp, đối soát khi gửi thông báo thất bại, chặn đóng khi còn subtask active và tự động đóng task cha. Browser test bao phủ chỉnh sửa/từ chối/phê duyệt, nhân viên chỉ thấy Task sau khi hoàn tất tạo, focus bàn phím và bố cục 375/768/1440.

---

## Gói hoàn chỉnh chức năng (Function Completeness Packet)

### Danh mục chức năng (Function inventory)

| Chức năng | Personas | Kết quả độc lập / Điều kiện Hoàn tất | Bằng chứng tối thiểu |
|---|---|---|---|
| Bản nháp phân rã Memo | Chief, Task Employee | Các task đề xuất được liên kết nguồn mà không tạo Task vào DB | 6 unit, 4 contract, 6 integration, 6 security, 4 recovery, 3 browser cases |
| Chỉnh sửa / phê duyệt đề xuất Task | Chief, Administrator | Một câu lệnh Task được cấp quyền bảo tồn đúng các tác động và thông báo Admin | 7 unit, 4 contract, 8 integration, 7 security, 5 recovery, 3 browser cases |
| Màn hình xem khối lượng công việc / quá hạn | Chief, Task Employee | Khối lượng công việc chỉ đọc theo phạm vi, có thể giải thích được và không tự tạo SLA | 5 unit, 3 contract, 6 integration, 6 security, 3 recovery, 3 browser cases |

### Mục tiêu & Kết quả cần đạt

- Kết quả: Chief có thể rà soát các bản nháp Task có liên kết nguồn và nhân viên xem được dữ liệu Task/khối lượng công việc chính thức theo đúng quy tắc phân quyền hiện có.
- Tiêu chí nghiệm thu: Phân rã tạo ra đúng 0 thao tác ghi; phê duyệt xác thực revision Memo / task cha / dự án / người nhận việc; chặn đóng khi còn subtask active, tự động đóng task cha, tệp đính kèm/M2M và thông báo khớp 100% hành vi Admin hiện tại.
- Điều kiện Hoàn tất: Mọi Task được tạo đều có revision của Memo nguồn, người duyệt, idempotency key và kết quả sổ cái/outbox kết thúc; khối lượng công việc duy trì ở chế độ chỉ đọc.

### Backend API

- `POST /tasks/memos/{id}/task-proposals`, `GET /tasks/workload`, `GET /tasks/overdue` và phê duyệt quản trị sử dụng vỏ bọc dùng chung; phê duyệt đề xuất là thao tác thay đổi dữ liệu duy nhất.
- Server tự suy luận thẩm quyền task từ owner / co-owner / người phụ trách / dự án / quyền hiện tại; payload không được tự gán phòng ban hay người dùng tùy tiện. Phê duyệt thực hiện khóa Memo / đề xuất / task cha, xác thực revision và gọi câu lệnh Task trích xuất một cách nguyên tử.

### Frontend & UI/UX

- Cấu trúc component: Không gian làm việc Chief Memo → Bảng đoạn trích nguồn/bản nháp → Các trường tiêu đề/mô tả/độ ưu tiên/hạn chót/người nhận việc có thể chỉnh sửa → Khung khối lượng công việc → Kết quả phê duyệt / kiểm toán. Tuyến đường của nhân viên chỉ hiển thị các Task đã tạo chính thức.
- Các trạng thái: `loading` phân rã/khối lượng công việc; `empty` không có Memo/tasks; `unavailable` bản nháp AI/SLA chưa phát hành; `forbidden` bị từ chối phạm vi Memo/dự án/task; `stale` revision Memo/task cha bị đổi; `degraded` lỗi provider/thông báo; `success` kết quả Task hoặc đọc dữ liệu thành công; `ambiguous-error` commit Task/thông báo chưa rõ ràng và được chuyển sang đối soát.
- Độ ưu tiên dùng nhãn Low/Middle/High hiện có, không dùng trường suy đoán. Bắt buộc hỗ trợ chỉnh sửa ô bằng bàn phím, tóm tắt lỗi/focus, ARIA và responsive 375/768/1440.

### Thiết kế AI Agent

- Vai trò agent: Phân rã Task/Memo. Công cụ chỉ đọc ngữ cảnh Memo/Task được cấp quyền và trả về các mục bản nháp; tuyệt đối không có công cụ tạo, phân công hay xóa task.
- Prompt yêu cầu bắt buộc có đoạn trích nguồn, giả định ngày hết hạn, ánh xạ độ ưu tiên hiện có và độ bất định; không nhận thẩm quyền từ payload. Checkpoint chỉ phục vụ khôi phục bản nháp; giới hạn số bước/ngân sách công cụ và có sẵn công tắc ngắt khẩn cấp.

### Cơ sở dữ liệu

- Đề xuất lưu trữ: revision Memo / đoạn trích nguồn, bản nháp task chuẩn hóa, ứng viên người nhận việc, tham chiếu cha/dự án, enum độ ưu tiên hiện có, giả định ngày hết hạn, release và idempotency key xác định. Tái sử dụng các model Task / Memo / Project; không thêm `department_id` hay bảng khối lượng công việc trùng lặp.
- Seed fixtures cho: khả năng hiển thị Memo, task cha/con active/done, quyền dự án/người nhận việc, files/M2M, sự cố gửi thông báo và phê duyệt trùng lặp.

### Ghi log & Khả năng quan sát (Observability)

- FE ghi log bản nháp được tạo/sửa/từ chối/duyệt, bộ lọc khối lượng công việc và chuyển trạng thái/error boundary kèm ID Memo/đề xuất. BE sở hữu các sự kiện đề xuất, phê duyệt, Task kết thúc, thông báo và đối soát. Agent ghi log revision/mã băm nguồn, DTO/model/release/độ bất định, tuyệt đối không log nội dung văn bản Memo.
- Bao gồm các ID event / schema / release / correlation / causation / trace và phân loại ẩn danh; không có văn bản nhân viên hay khách hàng trong metrics.

### Kế hoạch kiểm thử (Test Plan)

- Các bộ test độc lập khẳng định phân rã không ghi DB, revision nguồn, ánh xạ độ ưu tiên, phạm vi người nhận việc, quy tắc cha/dự án, chặn đóng khi còn subtask active, tự động đóng, M2M/files, thông báo, phê duyệt trùng lặp và khôi phục sự cố. Số lượng tối thiểu theo bảng danh mục.
- Sử dụng `TransactionTestCase` trên PostgreSQL cho phê duyệt Task đồng thời; thông báo gửi thất bại phải được đối soát mà không tạo trùng lặp Task. Browser test khẳng định nhân viên chỉ thấy Task sau khi hoàn tất tạo ở trạng thái kết thúc.

### Khôi phục sự cố & Quay lui (Rollback & Recovery)

1. Tắt route/giao diện đề xuất và duy trì sẵn sàng Memo/Task Admin.
2. Dừng worker xử lý bản nháp/phê duyệt và bảo toàn dữ liệu nguồn/sổ cái/kiểm toán.
3. Đối soát trạng thái Task/thông báo mơ hồ; tuyệt đối không tự động xóa các Task đã tạo.
4. Gỡ bỏ các nút bấm bản nháp chưa duyệt trong khi vẫn bảo tồn các bản ghi chính thức đã hoàn tất.

### Các câu hỏi mở & Điểm chưa xác định

- `[UNCERTAIN: Định nghĩa chính xác về khối lượng công việc/SLA, lịch trình, múi giờ và người nhận cảnh báo chưa xuất hiện trong nguồn]`: Giữ khối lượng công việc ở chế độ chỉ đọc cho đến khi có chính sách riêng được phê duyệt.
- `[CONFLICT: Ngôn từ sản phẩm có thể gợi ý các trường phòng ban/độ ưu tiên của Task, trong khi model Task hiện tại không có cả hai]`: Chỉ sử dụng thẩm quyền Task và enum hiện tại.

### Ma trận hợp đồng chức năng (Function contract matrix)

| Chức năng | Yêu cầu / Câu lệnh (endpoint) | Schema phản hồi / Bằng chứng | Ranh giới thẩm quyền |
|---|---|---|---|
| Phân rã Memo | `POST /tasks/memos/{id}/task-proposals` | Revision Memo / đoạn trích nguồn → các mục bản nháp / giả định / độ ưu tiên | Chỉ là bản nháp của sidecar; không ghi Task |
| Phê duyệt Task | `[TARGET] POST /governance/task-proposals/{id}/approve` | Bản nháp đã sửa / cha / dự án / người nhận việc / revision → tham chiếu Task chính thức | Chính sách Chief/task + câu lệnh Task trích xuất |
| Khối lượng công việc / Quá hạn | `GET /tasks/workload`, `GET /tasks/overdue` | Các dòng có phạm vi / metrics / timestamp dữ liệu / trạng thái | Chỉ đọc theo thẩm quyền Task hiện có; không tự bịa SLA |

### Tương thích với Task/Memo Cốt lõi

Fixtures và giao diện của Task phải bảo tồn các trạng thái đã tài liệu hóa: Pending → In Progress → Done kèm Postponed/Canceled khi cấu hình giai đoạn hiện tại cho phép, sắp xếp ưu tiên theo Bước tiếp theo / Ngày thực hiện, hành vi task cá nhân / đội nhóm, tự phân công công việc với co-owner là trưởng bộ phận, người theo dõi, chat nội bộ trong task, nhắc việc, tệp đính kèm/tag và tự động hoàn thành task cha sau khi tất cả các subtask chịu trách nhiệm đã xong. Fixtures của Memo phải bảo tồn Draft → Pending → Reviewed/Postponed, quyền xem của owner / người nhận / người theo dõi, tệp đính kèm/chat và quy tắc bất biến là tác giả không thể chỉnh sửa sau khi đã chuyển sang Reviewed. Việc phân rã bằng AI có thể đề xuất một Task/Project nhưng tuyệt đối không thể bỏ qua các bước chuyển trạng thái hay các quy tắc bảo mật hiện có này.
