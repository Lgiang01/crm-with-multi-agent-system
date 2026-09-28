---
phase: 2
title: "Trích xuất Service và Đảm bảo Tính tương đương Toàn bộ Câu lệnh (Service Extraction Full Command Parity)"
status: pending
priority: P1
effort: "5-8d"
dependencies: [1]
personas: [administrator, operator, sales, chief, task_employee]
release_gate: "tính tương đương hoàn toàn giữa tác động Admin/non-Admin và kiểm tra hồi quy phân quyền/đồng thời"
---

# Phase 02: Trích xuất Service và Đảm bảo Tính tương đương Toàn bộ Câu lệnh (Service Extraction Full Command Parity)

## Tổng quan (Overview)

Trích xuất các domain command có khả năng tái sử dụng cho Request, Deal và Task từ các luồng Django Admin hiện có đang hoạt động ổn định mà không làm thay đổi hành vi CRM hiển thị cho người dùng. Phase này thiết lập ranh giới thay đổi dữ liệu (mutation boundary) duy nhất được hỗ trợ cho toàn bộ hệ thống trong tương lai.

## Kết quả đạt được cho người dùng (User Outcome)

Người dùng Admin hiện tại tiếp tục duy trì quy trình làm việc giống hệt, trong khi các câu lệnh nghiệp vụ được đóng gói thành các service an toàn, độc lập, có thể kiểm thử và sẵn sàng cho tầng điều khiển quản trị (governance execution) gọi thực thi về sau.

---

## Tóm lược Gói thực thi Giai đoạn I (Stage I Execution Packet)
- **Kết quả đầu ra (Outcome):** Admin và non-Admin dùng chung domain operation đã được đo kiểm đặc tính hoàn chỉnh; chưa kích hoạt công cụ cho agent.
- **Điều kiện tiên quyết (Prerequisite):** Phase 01 hoàn thành trước mọi chuyển đổi phụ thuộc cơ chế khóa (locking) của PostgreSQL.
- **Ranh giới kiến trúc (Boundary):** Bóc tách các thao tác Request/Deal/Task khỏi ModelAdmin; service nhận actor/context được suy ra từ máy chủ (server-derived), không nhận quyền hạn ngầm định.
- **Khối lượng công việc (Work):** Xây dựng ma trận câu lệnh/tác động cho save_model, save_related, form/button intent, M2M/tệp đính kèm, thông báo, email links và non-Admin ingress; viết characterisation tests rồi chuyển đổi từng câu lệnh.
- **Cổng nghiệm thu (Gate):** Admin regression và parity snapshot pass; Deal transition tuyệt đối không tự suy diễn thanh toán; Task bảo toàn tính bất biến parent/subtask.
- **Cơ chế Rollback:** Chuyển caller quay lại Admin cũ nếu ma trận tác động bị lệch; giữ service cô lập, không cho agent gọi trước khi qua gate.

---

## Yêu cầu cốt lõi (Requirements)

- Tuyệt đối không bao giờ để lộ công cụ ORM tổng quát, câu lệnh SQL thô hoặc công cụ gọi trực tiếp `ModelAdmin`.
- Trích xuất toàn bộ câu lệnh hoàn chỉnh, không chỉ cắt rời các đoạn mã `save_model`.
- Việc chuyển đổi các service có cơ chế khóa (locking) bắt buộc phải đợi bằng chứng kiểm thử đồng thời trên PostgreSQL từ Phase 01.

## Ma trận Câu lệnh & Tác động (Command/Effect Matrix)

Trước khi thực hiện thay đổi mã nguồn, bắt buộc công bố một ma trận chi tiết cho từng câu lệnh bao gồm:

| Bề mặt tương tác | Danh mục tác động bắt buộc (Required effect inventory) |
| --- | --- |
| `RequestAdmin` | `save_model`, `save_related`, các nút bấm trên form, các trường owner/deal/contact/lead/company, danh mục sản phẩm, liên kết CrmEmail, thông báo hệ thống |
| `DealAdmin` | Hành vi stage/workflow/closing, các khoản thanh toán (payments), sản phẩm của request, thay đổi người phụ trách (owner), quan hệ M2M/tệp đính kèm, `save_related` |
| Task Admin | Trạng thái công việc cha/con (parent/subtask), người tham gia, tệp đính kèm, liên kết memo, thông báo, tự động đóng (auto-close) |
| Non-Admin ingress | Request tạo từ biểu mẫu web (form), Request tạo từ email, luồng IMAP/import email |

## Backend và Tầng Domain (Backend and Domain)

- Tạo các module: `crm/services/requests.py`, `crm/services/deals.py`, `tasks/services/tasks.py`.
- Đầu vào của service nhận actor/context tường minh và nạp lại bản ghi từ database. Quyền hạn được kiểm tra **theo từng câu lệnh cụ thể**, không dùng một hàm kiểm tra chung chung:

| Nhóm câu lệnh | Quy tắc phân quyền tái sử dụng |
|---|---|
| Request/Deal/Đối tác (Counterparty) | `clarify_permission`: chief/superoperator/superuser; operator cùng phòng ban; owner/co-owner nếu được hỗ trợ |
| Task/Memo | Quy tắc Task hiện hành: chief/task-operator/superuser; owner/co-owner; người tham gia chịu trách nhiệm đơn lẻ nếu Admin hiện tại cho phép |
| Release/Index | Chỉ dành cho superoperator/superuser; chính sách control-plane riêng biệt |

- Các câu lệnh bắt buộc bọc trong `transaction.atomic`; cơ chế khóa bản ghi phải được kiểm nghiệm trên PostgreSQL.
- Thao tác chuyển đổi Request phải kiểm tra: phiên bản sửa đổi (revision) hiện tại, trạng thái chờ (`pending=True`), chưa từng được chuyển đổi trước đó và caller có idempotency/ledger hợp lệ.
- Các câu lệnh của Deal tuyệt đối không bao giờ tự động suy diễn việc đã thu tiền từ đề xuất chuyển giai đoạn (stage) hoặc đóng deal (close).

## Cơ sở dữ liệu (Database)

Chưa tạo các model cho AI agent ở phase này. Chỉ thêm các ràng buộc/migration bổ trợ cho service cần thiết để bảo toàn nguyên vẹn hành vi hiện tại. Tuyệt đối không thêm các trường phòng ban hoặc độ ưu tiên giả định vào Task.

## Sidecar và AI Agent (Sidecar and Agent)

**Không áp dụng (N/A) cho phase này.** Các service phải được trích xuất và đo kiểm đặc tính hoàn chỉnh trước khi bất kỳ LLM hay sidecar nào được phép đề xuất hoặc thực thi hành động CRM. Không kích hoạt route AI, gọi model hay đăng ký công cụ nào.

## Backend API và Phạm vi Agent (Backend API and Agent Scope)

**Public API không áp dụng (N/A):** Phase này không cung cấp public/persona API. Các service là các ranh giới câu lệnh nội bộ (internal command boundaries) ban đầu chỉ được gọi thông qua các adapter Admin hiện hữu.

**AI Agent không áp dụng (N/A):** Không có cấu hình sidecar, model hay đăng ký tool nào được kích hoạt trước khi tính tương đương câu lệnh được nghiệm thu.

## Giao diện & Trải nghiệm người dùng (UI/UX)

Giao diện Django Admin hiện tại vẫn là giao diện chính. Từng câu lệnh trích xuất chỉ được kết nối lại với action/form Admin gốc sau khi toàn bộ bài kiểm tra hành vi trước/sau (before/after) đã vượt qua thành công. Không thêm bất kỳ UI AI mới nào.

## Hợp đồng Sự kiện và Ghi log (Event and Log Contract)

- **Django service command:** Là nguồn duy nhất trong tiến trình phát ra các log có cấu trúc về tính tương đương: `service_command_started`, `service_command_completed`, `service_command_rolled_back`, `service_parity_checked`. Bao gồm thông tin command/phiên bản, tham chiếu actor, tham chiếu bản ghi, correlation ID và mã băm tóm tắt tác động (effect summary hash).
- **Transactional outbox có chủ đích KHÔNG áp dụng cho đến Phase 03.** Phase 02 không phát `OutboxEvent`, không publish event ra message bus hay phụ thuộc vào dispatcher; phase này chỉ chứng minh tính tương đương câu lệnh.
- **Admin UI:** Chỉ ghi nhận dữ liệu đo lường thao tác đọc/xem; tuyệt đối không tạo thêm thẩm quyền ghi log hay service cạnh tranh.
- **BFF/sidecar:** Không áp dụng trong phase này; không thành phần nào được phép can thiệp ghi trạng thái service parity.

## Kế hoạch kiểm thử (Test Plan)

- Unit test: Xác thực dữ liệu đầu vào của câu lệnh, suy luận actor/context, dựng kế hoạch tác động (effect-plan) và từ chối các bước chuyển trạng thái không hợp lệ.
- Characterization tests sử dụng bộ fixtures và request HTTP Admin hiện hành: Gửi GET lấy form → POST ý định → kiểm tra redirect, lỗi form, trạng thái cơ sở dữ liệu, thông báo và các tác dụng phụ phát sinh.
- Integration tests đối chiếu trực tiếp kết quả đầu ra và tác động thực tế giữa câu lệnh Admin cũ và câu lệnh service mới.
- PostgreSQL tests bao phủ cơ chế khóa dòng (row locks), xử lý chuyển đổi đồng thời (concurrent conversion) và tính bất biến khi gửi lặp (idempotency).
- Direct-service deny tests: Kiểm thử từ chối gọi trực tiếp khi giả mạo actor/context, operator khác phòng ban, actor CRM không phải owner/co-owner và người tham gia Task không có thẩm quyền.
- Regression tests: Bao phủ toàn bộ `save_related`, quan hệ M2M/tệp đính kèm, thông báo email/hệ thống, luồng tiếp nhận Request từ email/form, chặn đóng Task khi còn subtask active và tự động đóng Task cha.

## Tiêu chí Release (Release Gate)

Một câu lệnh chỉ được phép chuyển đổi đối tượng gọi (caller) khi toàn bộ ma trận tác động của nó vượt qua các bài kiểm tra tương đương (parity tests) và bộ test hồi quy Admin cũ đạt kết quả xanh (pass 100%). Mọi công cụ AI trong tương lai đều bị chặn nếu câu lệnh chưa đạt chuẩn tương đương.

## Phương án Quay lui (Rollback)

Định tuyến adapter quay trở lại gọi câu lệnh Admin cũ thông qua thiết lập cấu hình. Không tự động hoàn tác bù trừ (compensate) các tác động nghiệp vụ đã hoàn tất thành công.

## Tệp liên quan (Related Files)

- Hiện có: [crm/site/requestadmin.py](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/crm/site/requestadmin.py), [crm/site/dealadmin.py](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/crm/site/dealadmin.py), [tasks/site/taskadmin.py](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/tasks/site/taskadmin.py), [tasks/site/tasksbasemodeladmin.py](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/tasks/site/tasksbasemodeladmin.py).
- Mục tiêu: `crm/services/`, `tasks/services/`, các bộ fixtures và tests cho câu lệnh.

---

## Chi tiết gói thực thi (Detailed Execution Packet)

### Danh mục câu lệnh từ mã nguồn hiện tại (Command inventory)

Trước khi trích xuất service, ghi nhận đầy đủ hành vi chi tiết của [crm/site/requestadmin.py](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/crm/site/requestadmin.py), [crm/site/dealadmin.py](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/crm/site/dealadmin.py), [tasks/site/taskadmin.py](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/tasks/site/taskadmin.py) và [tasks/site/tasksbasemodeladmin.py](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/tasks/site/tasksbasemodeladmin.py): bao gồm phương thức `clean`/xác thực form, `save_model`, `save_related`, inlines, M2M/files, ghi nhận workflow, suy luận owner/co-owner, thông báo, nhắc việc, chuyển hướng trang (redirect) và thông báo lỗi. Bao gồm cả các luồng ghi ngoài Admin trong [crm/views/add_request.py](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/crm/views/add_request.py), biểu mẫu liên hệ công khai, luồng import email/IMAP và các view trợ giúp task.

### Hợp đồng câu lệnh đích (Target command contracts)

Mỗi service cung cấp đầu vào câu lệnh bất biến, chặt chẽ và trả về kết quả chứa `record_id`, `record_revision`, `effect_summary`, tham chiếu thông báo/outbox và correlation ID. Ví dụ:

- `create_request(actor, source, normalized_fields, idempotency_key)`: Tạo mới hoặc trả về Request đã tồn tại; tuyệt đối không chấp nhận owner/phòng ban tùy tiện truyền vào.
- `convert_request(actor, request_id, expected_revision, target_kind, idempotency_key)`: Khóa bản ghi Request, từ chối nếu `pending=False`, đã có Deal liên kết hoặc revision cũ, sau đó áp dụng chính xác các tác động chuyển đổi Lead/Deal như hiện tại.
- `update_deal_stage(actor, deal_id, expected_revision, target_stage_id, reason, evidence_refs, idempotency_key)`: Phân loại giai đoạn Deal ở phía server và tuyệt đối không làm thay đổi Payment.
- `create_task(actor, draft, expected_parent_revision, idempotency_key)`: Tái sử dụng các quy tắc Task/Admin hiện có cho công việc cha/dự án/người phụ trách/co-owner/người tham gia/tệp đính kèm và hành vi gửi thông báo.

Các câu lệnh phải ở dạng thuần khiết (pure) tại tầng xác thực/kế hoạch tác động, sau đó thực thi bên trong một khối `transaction.atomic()`. Chúng nạp lại bản ghi theo khóa chính, chỉ sử dụng `select_for_update()` khi chạy trên môi trường có PostgreSQL và trả về kết quả đã lưu trữ khi có request gửi lặp lại.

### Các bước chuyển đổi adapter (Adapter migration steps)

1. Viết các bài kiểm tra đặc trưng (characterization tests) đối với luồng HTTP của Admin và các luồng tiếp nhận trực tiếp trước tiên.
2. Cài đặt từng câu lệnh ẩn sau một cờ cấu hình tắt mặc định; so sánh ảnh chụp tác động chuẩn hóa (các dòng DB, M2M, file, workflow, thông báo và redirect) giữa luồng cũ và luồng service mới.
3. Thay đổi adapter của Admin để chuyển sang gọi service chỉ sau khi kiểm tra tính tương đương đã pass; duy trì cơ chế một công tắc cấu hình để rollback tức thì về luồng cũ.
4. Bổ sung các bài kiểm tra phân quyền trực tiếp trên service: giả mạo actor, operator khác phòng ban, người dùng không phải owner/co-owner, người tham gia Task không có quyền và kiểm tra bản ghi cũ (stale revision).
5. Công bố ma trận câu lệnh/tác động và đánh dấu từng câu lệnh theo các trạng thái: `characterized`, `parity-passed`, `switched` hoặc `rolled-back`.

### Các tệp và bài kiểm tra cần bổ sung

Tạo các module chuyên biệt trong `crm/services/` và `tasks/services/`, các helper xác thực/ngữ cảnh dùng chung và fixtures kiểm thử; chỉ sửa đổi các adapter Admin và các điểm gọi tiếp nhận đã liệt kê ở trên. Giữ các bài kiểm tra service độc lập với template: assert trạng thái database, quan hệ M2M, liên kết file, text của workflow, các lệnh gọi email/thông báo và kết quả terminal bất biến khi lặp lại. Sử dụng `TransactionTestCase` trên PostgreSQL cho kiểm thử chuyển đổi đồng thời và khóa dòng; các bài test trên SQLite chỉ phục vụ xác thực nhanh chứ không chứng minh được ngữ nghĩa khóa.

### Bằng chứng nghiệm thu (Exit evidence)

Mỗi câu lệnh phải có: fixture kiểm tra đặc tính đã pass, báo cáo so sánh tương đương, bài test từ chối phân quyền trực tiếp, bài test gửi lại (replay test), bài test bật tắt rollback và danh sách tài liệu ghi nhận các đặc thù nghiệp vụ cũ được cố ý giữ lại. Tuyệt đối không đăng ký công cụ AI nào trỏ đến câu lệnh chưa được đánh dấu `parity-passed`.

---

## Gói hoàn chỉnh chức năng (Function Completeness Packet)

### Danh mục chức năng (Function inventory)

| Chức năng | Personas | Kết quả độc lập / Điều kiện Hoàn tất | Bằng chứng tối thiểu |
|---|---|---|---|
| Tạo / chuyển đổi Request | Operator, Sales, Chief | Tái hiện toàn bộ hành vi form/email/Admin bằng một câu lệnh được khóa an toàn | 5 unit, 3 contract, 6 integration, 5 security, 4 recovery cases |
| Cập nhật / đóng Deal | Sales, Chief, Administrator | Tác động giai đoạn/quy trình/đóng Deal/các liên kết khớp với DealAdmin; tách biệt thanh toán | 6 unit, 3 contract, 6 integration, 5 security, 4 recovery cases |
| Câu lệnh Task / Memo | Chief, Task Employee, Administrator | Khớp hoàn toàn các tác dụng phụ của Task/Admin, quy tắc công việc cha, tệp đính kèm và thông báo | 6 unit, 3 contract, 6 integration, 5 security, 4 recovery cases |
| Ingress adapter ngoài Admin | Operator, Khách hàng / Bên ngoài | Dữ liệu đầu vào từ form/email/IMAP đi qua cùng một ranh giới câu lệnh đã xác thực | 5 unit, 3 contract, 5 integration, 5 security, 4 recovery cases |

### Mục tiêu & Kết quả cần đạt

- Kết quả: Từng câu lệnh được liệt kê đều có ma trận tác động và báo cáo tương đương so sánh kết quả giữa Admin, ngoài Admin và service; không caller nào được chuyển đổi trước khi báo cáo được duyệt.
- Tiêu chí nghiệm thu: Tác động trên DB/M2M/files/workflow/thông báo/redirect trùng khớp 100%; từ chối các trường hợp giả mạo actor/phạm vi, phiên bản cũ và câu lệnh trùng lặp, hoặc trả về kết quả đã lưu đối với câu lệnh lặp lại.
- Điều kiện Hoàn tất: Cờ tính năng có thể định tuyến một câu lệnh quay trở lại adapter cũ ngay lập tức mà không cần bù trừ dữ liệu hay làm thay đổi hành vi âm thầm.

### Backend API

- Không giới thiệu public hay persona API; hợp đồng service nội bộ là các DTO câu lệnh bằng Python được gọi bởi Admin hiện tại và các adapter tiếp nhận. Các API trong tương lai chỉ được phép gọi các service này sau khi có chính sách/sổ cái tại Phase 03.
- Mỗi câu lệnh nhận tường minh actor/context đã xác thực, ID mục tiêu, revision mong đợi và idempotency key; tự nạp lại và kiểm tra phân quyền trên đối tượng đích. Mọi tác động nghiệp vụ được bọc trong `transaction.atomic()`; khóa dòng trên PostgreSQL được kiểm thử nghiêm ngặt, hành vi SQLite không được coi là bằng chứng.
- Lỗi được ánh xạ sang bộ mã lỗi dùng chung; caller trực tiếp không được tự cung cấp owner, phòng ban, mức độ rủi ro, thẩm quyền thanh toán hoặc ContentType tùy ý.

### Frontend & UI/UX

- Các biểu mẫu Admin hiện có vẫn là giao diện người dùng duy nhất. Bảo tồn các fieldset của form, thông báo xác thực, redirect, inlines, files, M2M và phản hồi thông báo; không gắn thêm bất kỳ nút bấm AI nào.
- Các trạng thái bắt buộc cho từng adapter/form: `loading` khi bấm submit POST; `empty` khi không có đối tượng liên quan; `unavailable` khi cờ service đang tắt; `forbidden` khi thất bại kiểm tra quyền đối tượng; `stale` khi xung đột phiên bản; `degraded` khi gửi thông báo/outbox thất bại; `success` chỉ sau khi có kết quả câu lệnh; `ambiguous-error` khi phản hồi sau khi ghi không xác định. Trọng tâm bàn phím (focus) tự động quay về khung tóm tắt lỗi và các thông điệp sử dụng thuộc tính `aria-live`.
- Kiểm thử hồi quy responsive và khả năng tiếp cận (a11y) chạy trên các kích thước 375/768/1440 đối với layout Admin không đổi.

### Thiết kế AI Agent

- Vai trò agent: Không có trong phase này. Danh mục công cụ tĩnh bắt buộc phải từ chối các câu lệnh chưa được đánh dấu `parity-passed`; không có tool sidecar nào được đăng ký.
- `[CONFLICT: Tài liệu mô tả các service tool trong tương lai, mã nguồn hiện tại vẫn định tuyến qua Admin]`: Duy trì Admin làm thẩm quyền tối cao cho đến khi gate kiểm tra tương đương được ký duyệt.

### Cơ sở dữ liệu

- Chỉ thêm các ràng buộc/migration hỗ trợ service cần thiết để bảo toàn hành vi hiện tại. Không thêm các trường phòng ban/độ ưu tiên giả mạo cho Task hoặc tạo các bảng CRM trùng lặp.
- Dữ liệu mẫu (Seed fixtures) cho hai phòng ban, Request có/không có Deal, Deal có thanh toán/giai đoạn, Memo/Task cha/con, M2M/tệp đính kèm và kết quả thông báo. Các bản ghi idempotency duy nhất thuộc về sổ cái của Phase 03, không tạo bảng tạm cục bộ không được theo dõi.

### Ghi log & Khả năng quan sát (Observability)

- Giao diện Admin ghi log submit, lỗi xác thực, chuyển hướng và chuyển trạng thái kèm theo tham chiếu bản ghi và correlation ID. Service Backend ghi log bắt đầu/hoàn tất/rollback/mã băm tương đương của câu lệnh, tham chiếu actor, revision mong đợi/thực tế và mã băm tóm tắt tác động; tuyệt đối không ghi dữ liệu text thô của biểu mẫu hay khách hàng. Khẳng định không có log của agent.
- Bao gồm phiên bản release và phiên bản câu lệnh, phiên bản schema, ID sự kiện/trace và phân loại ẩn danh dữ liệu trong từng bản ghi có cấu trúc.

### Kế hoạch kiểm thử (Test Plan)

- Các module kiểm thử độc lập ánh xạ tương ứng 4 chức năng. Unit test mock các thông báo/nhà cung cấp; contract test xác thực DTO câu lệnh từ chối các trường không xác định; integration test so sánh tác động chuẩn hóa giữa Admin và service; security test bao phủ operator chéo phòng ban/người dùng không phải owner/người tham gia task; recovery test bao phủ ngoại lệ trước/sau khi lưu và phát lại bản ghi cũ.
- Số lượng tối thiểu tuân thủ bảng danh mục chức năng; bắt buộc thêm một bài test tái hiện lỗi trước khi khắc phục bất kỳ sự sai lệch tương đương nào. Các ca kiểm thử bảo mật và khôi phục là bắt buộc ngay cả khi adapter không có endpoint API.

### Khôi phục sự cố & Quay lui (Rollback & Recovery)

1. Tắt cờ adapter của service đối với câu lệnh bị ảnh hưởng.
2. Định tuyến Admin/luồng tiếp nhận quay trở lại đường dẫn cũ đã được kiểm chứng.
3. Bảo toàn các tác động đã hoàn thành và bằng chứng tương đương; không tự ý hoàn tác tự động.
4. Cách ly bất kỳ phản hồi nào có trạng thái commit chưa rõ ràng và chỉ tiến hành đối soát thông qua cơ chế quản trị của Phase 03.

### Các câu hỏi mở & Điểm chưa xác định

- `[UNCERTAIN: Chưa lựa chọn framework API công khai chính xác]`: Giữ các DTO Python nội bộ và hoãn việc mở HTTP endpoint cho đến khi hợp đồng control-plane được phê duyệt.
- `[UNCERTAIN: Quyền sở hữu việc gửi thông báo sau khi trích xuất service]`: Đo kiểm đặc tính các lệnh gọi hiện tại trước tiên và bàn giao quyền sở hữu outbox tại Phase 03.

### Ma trận hợp đồng chức năng (Function contract matrix)

| Chức năng | Yêu cầu / Câu lệnh | Phản hồi / Bằng chứng | Ranh giới Giao diện / Agent / Dữ liệu / Thẩm quyền |
|---|---|---|---|
| Tạo / chuyển đổi Request | `create_request(actor, source, normalized_fields, idempotency_key)` / `convert_request(actor, request_id, expected_revision, target_kind, idempotency_key)` | `CommandResult(record_id, revision, effect_summary_hash, notification_refs, replayed)` | Biểu mẫu/email/Admin hiện tại; không có công cụ sidecar cho đến khi đạt tương đương |
| Cập nhật / đóng Deal | `update_deal_stage(actor, deal_id, expected_revision, target_stage_id, reason, evidence_refs, idempotency_key)` | `CommandResult(deal_id, previous/target stage, revision, effect_summary_hash)` | Adapter DealAdmin; Payment tiếp tục được xử lý riêng biệt |
| Task / Memo | `create_task(actor, draft, expected_parent_revision, idempotency_key)` | `CommandResult(task_id, revision, file/m2m/notification refs)` | Adapter Admin của Task/Memo; quyền phân công được suy luận lại |
| Ingress adapters | Các luồng POST/form/email/IMAP hiện tại gọi DTO câu lệnh chuẩn hóa | Kết quả dùng chung hoặc mã lỗi/xác thực ổn định | Không để lộ bề mặt ORM/API tổng quát; caller cũ giữ nguyên hành vi redirect/thông báo lỗi |

`[TARGET]` Các câu lệnh service là hợp đồng Python nội bộ; phương thức và đường dẫn HTTP được hoãn lại cho đến khi quyền sở hữu API tại Phase 03 được thông qua.

### Phạm vi bao phủ tính tương đương của Core CRM ngoài các câu lệnh chính

Ma trận tác động bắt buộc phải bao gồm: luồng chuyển đổi Lead → Company/Contact và cơ chế bảo vệ chống trùng lặp, cơ chế tạo/liên kết ticket cho email, hành vi import/export Excel cho Company/Contact/Lead, các tham chiếu Lô hàng (Shipment), gán nguồn biểu mẫu công khai, các lời nhắc (reminders), liên kết chat nội bộ và tệp tin đính kèm. Mỗi mục phải được đo kiểm đặc tính như một tác dụng phụ hiện có hoặc được ghi chú rõ ràng `[UNCERTAIN: Không tìm thấy hành vi trong mã nguồn]`; tuyệt đối không tự thêm service hay bảng mới chỉ vì tài liệu hướng dẫn người dùng có nhắc đến. Giao diện Admin cũ vẫn là phương án dự phòng khi bất kỳ dòng nào trong ma trận chưa được giải quyết dứt điểm.
