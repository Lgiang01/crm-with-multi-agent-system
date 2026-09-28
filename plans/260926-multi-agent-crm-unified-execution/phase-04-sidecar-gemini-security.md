---
phase: 4
title: "Sidecar, Nhà cung cấp Gemini và Bảo mật Dịch vụ (Sidecar, Gemini Provider and Service Security)"
status: pending
priority: P1
effort: "4-6d"
dependencies: [3]
personas: [administrator, operator, sales, chief, task_employee]
release_gate: "người phụ trách bảo mật phê duyệt bằng chứng xác thực/thu hồi/egress/quyền riêng tư và chứng minh không có tác động CRM khi gặp sự cố"
---

# Phase 04: Sidecar, Nhà cung cấp Gemini và Bảo mật Dịch vụ (Sidecar, Gemini Provider and Service Security)

## Tổng quan (Overview)

Triển khai sidecar chạy LangGraph/Gemini độc lập trên server chỉ dành cho các tác vụ đọc / tạo bản nháp / đề xuất (read/draft/proposal) có cấu trúc. Sidecar tuyệt đối không có quyền truy cập cơ sở dữ liệu CRM, ORM, Admin hay session của Django.

## Kết quả đạt được cho người dùng (User Outcome)

AI có thể suy luận trên ngữ cảnh tối thiểu được cấp phép nhưng tuyệt đối không thể tự ý thực thi hành động kinh doanh. Đội ngũ vận hành (Ops) có thể thu hồi thông tin xác thực của sidecar và ngắt định tuyến ngay lập tức khi phát hiện rủi ro.

---

## Tóm lược Gói thực thi Giai đoạn I (Stage I Execution Packet)
- **Kết quả đầu ra (Outcome):** Sidecar thực thi các đồ thị đọc dữ liệu và lập đề xuất (graph read/proposal) an toàn, hoàn toàn không truy cập CRM DB, ORM hay ModelAdmin.
- **Điều kiện tiên quyết (Prerequisite):** Phase 03 hoàn thành.
- **Ranh giới kiến trúc (Boundary):** Django gửi DTO đã khử PII, có phiên bản và mang thread_id = AgentRun UUID; sidecar chỉ trả về kết quả/proposal tuân thủ schema nghiêm ngặt. Tuyến điều hướng năng lực nằm trong allowlist Django cấp.
- **Khối lượng công việc (Work):** Xác thực dịch vụ audience-bound, có hạn dùng, chống replay; adapter kết nối provider; từ chối DTO chứa trường lạ; kho checkpoint đặc quyền tối thiểu tách biệt; quy định retention; allowlist kết nối ra ngoài; phân loại sự cố crash.
- **Cấu trúc Đồ thị (Graph Architecture):** StateGraph phẳng: route → knowledge/operations/sales → submit proposal → wait human → render. Tuyệt đối không dùng supervisor lồng nhau, swarm hay node thực thi tool trực tiếp.
- **Cổng nghiệm thu (Gate):** Thu hồi chứng thư, chặn egress trái phép, khử PII, từ chối schema cũ, kiểm chứng không truy cập CRM DB, tự khôi phục sau sự cố; chỉ gọi interrupt() sau khi Django đã lưu bền vững proposal.
- **Cơ chế Rollback:** Vô hiệu hóa release/client route; checkpoint không được phép replay mutation.

---

## Yêu cầu cốt lõi (Requirements)

- Người phụ trách bảo mật (Security owner) có tên cụ thể chấp thuận bằng chứng xác thực (auth), thu hồi (revoke), kiểm soát kết nối ra ngoài (egress) và bảo vệ quyền riêng tư (privacy).
- Trường dữ liệu lạ hoặc thừa trong DTO bắt buộc phải dừng xử lý ngay lập tức (fail-closed).
- Toàn bộ cam kết về quyền riêng tư / thời hạn lưu trữ / khu vực địa lý / thỏa thuận xử lý dữ liệu (DPA) của nhà cung cấp AI phải được xác minh trước khi nạp ngữ cảnh production nhạy cảm.

## Backend và Hợp đồng Dịch vụ (Backend and Service Contract)

### Giao thức truyền tải và quyền sở hữu

**Giao thức một chiều được lựa chọn:** Worker của Django gọi `POST /v1/agent-runs/{run_id}` trên sidecar. Sidecar chỉ trả về duy nhất một DTO cho caller đã được xác thực này; Django tự xác thực và lưu bền vững proposal tại cục bộ thông qua route/transaction nội bộ. Sidecar tuyệt đối không gọi ngược (callback) lại Django và không thể gọi đến các endpoint thực thi hay quản trị. Cả hai endpoint này đều không thể định tuyến từ trình duyệt (non-browser-routable).

### DTO Yêu cầu (Request DTO)

```text
schema_version, request_id, run_id, thread_id, release_id,
caller_identity, auth_jti, auth_nonce, capability_scope, deadline_at_utc,
idempotency_key_hash, traceparent, sanitized_context, allowed_operations
```

`caller_identity` gắn kết thông tin người phát hành (issuer), đối tượng tiếp nhận (audience), bên được ủy quyền (authorized party), ID khóa chứng thực dịch vụ và thời hạn hết hạn. Mỗi lượt thử nhận một cặp `auth_jti` và `auth_nonce` mới được ký số; sidecar ghi nhận nguyên tử mã băm issuer + JTI kèm TTL tương ứng thời hạn token và từ chối việc tái sử dụng. Lượt thử lại tầng mạng (transport retry) dùng JTI/nonce mới nhưng giữ nguyên `request_id` + `run_id`, cho phép sidecar trả về kết quả đã lưu mà không cần thực thi lại. `run_id` và `thread_id` đều do server tạo. `sanitized_context` được lọc theo danh sách trường cho phép và mang phân loại mức độ ẩn danh dữ liệu (redaction class).

### DTO Phản hồi (Response DTO)

```text
schema_version, request_id, run_id, traceparent,
result_type(read|draft|proposal|handoff|error), payload,
model_release, context_hash, redaction_class, terminal_state
```

Payload `proposal` chỉ đảm bảo tính hợp lệ về mặt cấu trúc (schema-valid); Django sẽ kiểm tra độc lập phạm vi quyền của actor, quyền truy cập bản ghi, phiên bản registry và chính sách. Các trường thừa/lạ, ID run/request không khớp, phiên bản schema không xác định, thiếu ngữ cảnh trace hoặc thao tác bị cấm đều trả về lỗi dừng ngay lập tức (fail-closed) và không tạo bất kỳ proposal nào.

### Quy tắc về Thời hạn chờ (Deadline), Thử lại (Retry) và Xử lý Lỗi

- Django truyền đi một thời hạn tuyệt đối (absolute deadline). Sidecar tuyệt đối không thử lại các yêu cầu có tác động ra bên ngoài hoặc tác động kinh doanh.
- Yêu cầu tới sidecar chỉ có tính bất biến lặp lại (idempotency) khi trùng khớp cặp `request_id` + `run_id`; request trùng lặp trả về response đã lưu hoặc trạng thái đang xử lý rõ ràng.
- Hết thời gian chờ (timeout), lỗi mạng, DTO sai định dạng, nhà cung cấp từ chối, cạn kiệt ngân sách (budget exhaustion), checkpoint không khả dụng và caller không có thẩm quyền đều được ánh xạ sang các mã lỗi có kiểu rõ ràng. Django ghi nhận chúng; tuyệt đối không tự bịa ra hành động hay chạy lại thao tác thay đổi dữ liệu.
- `thread_id = AgentRun UUID`; checkpoint chỉ dùng để khôi phục trạng thái đồ thị (graph state), không bao giờ là sự thật kinh doanh.
- Đồ thị LangGraph bị giới hạn số bước thực thi (step count) và ngân sách gọi tool (tool-call budget); không node nào được kết nối tới cơ sở dữ liệu CRM.

## An toàn & Bảo mật Dữ liệu (Security and Data)

- Xác thực dịch vụ kiểm tra issuer, audience, authorized party, thời hạn, nonce và cơ chế chống phát lại (replay protection).
- Sidecar nhận thông tin đăng nhập riêng biệt với đặc quyền tối thiểu (least-privilege); không có URI kết nối DB của CRM, không session Django, không route Admin và không mở kết nối internet tùy tiện. Mạng mặc định chặn toàn bộ (deny-all); danh sách địa chỉ đích duy nhất được phép kết nối ra ngoài là endpoint Gemini/provider đã cấu hình và hệ thống observability đã được duyệt.
- Django worker là bên sở hữu giao dịch đối với trạng thái run / proposal / outbox và các sự kiện nghiệp vụ phát ra. Sidecar chỉ trả về các quan sát DTO/provider không có thẩm quyền; không bao giờ được ghi trạng thái audit, outbox, proposal hay execution.
- Danh sách trường cho phép / tối thiểu hóa ngữ cảnh / ẩn danh dữ liệu được thực thi trước khi đưa dữ liệu vào sidecar, log hay checkpoint.
- Adapter Gemini sử dụng SDK chính thức bọc sau một lớp trừu tượng; đầu ra có cấu trúc được xác thực chặt chẽ qua Pydantic.

## Cơ sở dữ liệu và Tầng Domain (Database and Domain)

- `AgentRun` nắm giữ `thread_id` của sidecar, tham chiếu phiên bản release và correlation ID cuối cùng; dữ liệu checkpoint nằm hoàn toàn bên ngoài các bảng nghiệp vụ CRM.
- Chỉ lưu trữ định danh/mã băm liên kết thông tin xác thực, release của provider, phiên bản DTO schema, phân loại ẩn danh và danh mục lỗi cuối cùng; tuyệt đối không lưu thông tin xác thực thô của provider hay ngữ cảnh chưa được ẩn danh.
- Việc xoay vòng hoặc thu hồi thông tin xác thực của provider/session phải cập nhật trạng thái liên kết phía server trước khi thay đổi định tuyến sidecar.

## Giao diện & Trải nghiệm người dùng (UI/UX)

Không có route sidecar trực tiếp từ trình duyệt hoặc ứng dụng SPA. Admin/Ops chỉ thấy trạng thái sức khỏe của sidecar, phiên bản release, phân loại ẩn danh và trạng thái lỗi ở chế độ chỉ đọc.

## Hợp đồng Sự kiện và Ghi log (Event and Log Contract)

Phát các sự kiện: yêu cầu provider được tiếp nhận, DTO được xác thực/từ chối, proposal được trả về, cạn ngân sách, sự cố provider và thông tin xác thực bị thu hồi. Chỉ lưu mã băm/phân loại, tuyệt đối không lưu ngữ cảnh thô.

## Kế hoạch kiểm thử (Test Plan)

- Unit: Schema DTO, trường lạ/thừa, danh sách trường cho phép, ẩn danh dữ liệu, ngân sách số bước/công cụ.
- Contract: Fixtures kiểm tra tính tương thích phiên bản Django ↔ sidecar và ánh xạ response.
- Security: Chặn truy cập DB/Admin/session của CRM, chặn kết nối internet ngoài danh mục cho phép, xác thực issuer/audience/authorized-party, từ chối JTI/nonce trùng lặp, kiểm tra hết hạn/thu hồi và retry idempotent với auth token mới.
- Recovery: Sập provider, khởi động lại checkpoint, rollback cấu hình, timeout và đảm bảo không có tác động thay đổi dữ liệu nào lên CRM.
- Privacy: Đánh giá và ghi nhận cam kết thời hạn lưu trữ/khu vực/DPA của gói trả phí trước khi nạp ngữ cảnh nhạy cảm.

## Tiêu chí Release (Release Gate)

Người phụ trách bảo mật phê duyệt bằng chứng xác thực / thu hồi / kết nối ngoài / rollback cấu hình và quyền riêng tư của provider. Chứng minh việc sidecar gặp sự cố sập hoàn toàn không gây ra bất kỳ tác động nào lên CRM.

## Phương án Quay lui (Rollback)

Thu hồi thông tin xác thực của sidecar, vô hiệu hóa route/cấu hình, bảo tồn toàn bộ tham chiếu kiểm toán.

---

## Chi tiết gói thực thi (Detailed Execution Packet)

### Đóng gói Sidecar và Ranh giới Tiến trình (Package & process boundary)

Tạo một project/service sidecar độc lập có lockfile riêng, container/user riêng, endpoint health check và schema cấu hình riêng biệt. Service này chỉ được import Pydantic / LangGraph / Google GenAI SDK chính thức sau khi hoàn tất rà soát thư viện và nhà cung cấp; tuyệt đối không import project Django CRM, ORM, file settings hay thư mục media. Chính sách mạng chỉ cho phép worker của Django kết nối vào, và chỉ cho phép sidecar kết nối ra endpoint Gemini đã duyệt và hệ sinh thái observability đã được ẩn danh. Không có route trình duyệt nào trỏ đến sidecar.

### Vòng đời Yêu cầu (Request lifecycle)

1. Django tạo/nạp `AgentRun`, giải quyết phạm vi quyền của actor và dựng ngữ cảnh theo danh sách trường cho phép.
2. Worker ký số một request dịch vụ ngắn hạn kèm JTI/nonce mới, thời hạn deadline tuyệt đối, `run_id == thread_id`, ID bản release, phạm vi năng lực và mã băm idempotency.
3. Sidecar xác thực issuer / audience / authorized-party, hạn dùng, việc phát lại JTI/nonce, phiên bản schema, danh sách thao tác cho phép, deadline và phân loại ẩn danh trước khi gọi đồ thị LangGraph.
4. Các node trong đồ thị có ranh giới rõ ràng: xác thực ngữ cảnh → suy luận logic không dùng công cụ / truy xuất cho phép → xác thực DTO có cấu trúc → kiểm tra ẩn danh/kích thước → trả về phản hồi. Không node nào có kết nối CRM hay công cụ thay đổi dữ liệu.
5. Django xác thực lại một lần nữa các ID trong response, phiên bản release/schema, phạm vi đối tượng mục tiêu và chính sách, sau đó mới lưu proposal hoặc kết quả đọc. Bất kỳ trường nào sai định dạng, lạ hoặc thừa đều sinh ra lỗi có kiểu rõ ràng và không tạo proposal.

### Adapter Nhà cung cấp và Bằng chứng Quyền riêng tư (Provider adapter & privacy)

Hiện thực một interface nhà cung cấp hỗ trợ timeout, hạn ngạch (quota), model-release, đầu ra có cấu trúc và ánh xạ lỗi. Ghi nhận chính xác các điều khoản gói trả phí: thời hạn lưu trữ dữ liệu, cam kết không dùng dữ liệu để huấn luyện (no training), khu vực lưu trữ, DPA và cấu hình SDK vào bằng chứng của phase trước khi kích hoạt ngữ cảnh nhạy cảm. Ẩn danh từng trường trước khi đưa vào prompt, checkpoint và log; việc chỉ dùng regex ẩn danh là không đủ điều kiện. Bộ lưu trữ checkpoint (nếu có dùng) phải là trạng thái thực thi độc lập với quyền tối thiểu và tự hết hạn theo chính sách lưu trữ đã duyệt.

### Kiểm tra Vận hành (Operational checks)

Cung cấp trạng thái sức khỏe có xác thực của sidecar gồm tình trạng provider/cấu hình/schema/thu hồi mà không để lộ prompt hay dữ liệu khách hàng. Cài đặt cơ chế xoay vòng/thu hồi chứng thực, công tắc dừng khẩn cấp (kill switch), giới hạn số bước đồ thị/ngân sách công cụ, lan truyền thời hạn deadline và cơ chế suy giảm chất lượng dịch vụ (graceful degradation) về dạng không trả lời hoặc lỗi nháp. Bổ sung dependency lock và báo cáo quét lỗ hổng SBOM vào bằng chứng release.

### Các bài kiểm thử độc lập (Independent tests)

Contract fixtures bao phủ các DTO hợp lệ cho read/draft/proposal/handoff/error, các trường lạ, ID không khớp, schema lạ, thiếu vết trace, payload quá dài và thao tác bị cấm. Security test chứng minh không có quyền truy cập DB/ORM/Admin/session của CRM, chặn egress chưa duyệt, từ chối JTI/nonce trùng lặp và thông tin xác thực hết hạn/bị thu hồi, và chỉ cho phép retry idempotent với auth token mới cùng ID request/run. Sự cố sập, timeout, provider từ chối và khởi động lại checkpoint bắt buộc phải chứng minh tạo ra đúng 0 tác động lên CRM.

---

## Gói hoàn chỉnh chức năng (Function Completeness Packet)

### Danh mục chức năng (Function inventory)

| Chức năng | Personas | Kết quả độc lập / Điều kiện Hoàn tất | Bằng chứng tối thiểu |
|---|---|---|---|
| Truyền tải sidecar có xác thực | Administrator, Operator, Sales, Chief | Yêu cầu/phản hồi một chiều từ chối việc phát lại, sai lệch thông tin và các route bị cấm | 6 unit, 5 contract, 5 integration, 7 security, 5 recovery cases |
| Adapter nhà cung cấp Gemini | Administrator, toàn bộ nhân sự sử dụng | Đầu ra có cấu trúc, ánh xạ deadline/quota/lỗi và bằng chứng bảo vệ quyền riêng tư có thể tái hiện | 6 unit, 5 contract, 5 integration, 7 security, 5 recovery cases |
| Ranh giới LangGraph / Checkpoint | Administrator, nhân sự sử dụng | Đồ thị có giới hạn trả về DTO read/draft/proposal mà không gây tác động lên CRM | 6 unit, 5 contract, 5 integration, 7 security, 5 recovery cases |

### Mục tiêu & Kết quả cần đạt

- Kết quả: Sidecar có thể tạo ra các bản read / draft / proposal có cấu trúc hợp lệ theo schema nhưng không có thẩm quyền tự quyết, trong khi Django vẫn là nguồn chân lý duy nhất về phân quyền và nghiệp vụ; sự cố sập hoặc provider lỗi tạo ra đúng 0 thay đổi dữ liệu CRM.
- Tiêu chí nghiệm thu: JTI/nonce mới, hết hạn/thu hồi, khớp chính xác các ID, từ chối các trường lạ/schema không xác định và chặn egress trái phép; bằng chứng quyền riêng tư/thời hạn lưu trữ/khu vực được ký duyệt.
- Điều kiện Hoàn tất: Người phụ trách bảo mật phê duyệt ranh giới dịch vụ và công tắc ngắt khẩn cấp, toàn bộ các fixtures DTO/provider/recovery đều pass 100%.

### Backend API

- Worker của Django gọi `POST /v1/agent-runs/{run_id}` trên sidecar không thể định tuyến từ trình duyệt; sidecar trả về đúng một DTO có phiên bản cho caller đã xác thực. Tuyệt đối không tồn tại route callback hay route quản trị.
- Yêu cầu mang thông tin run/thread do server tạo, release, các thao tác cho phép, ngữ cảnh đã làm sạch, deadline và mã băm idempotency. Phản hồi mang loại kết quả, payload, phiên bản model, mã băm ngữ cảnh, phân loại ẩn danh và trạng thái kết thúc.
- Token xác thực mới cho mỗi lần retry, giữ nguyên định danh request/run phục vụ idempotency, không retry các yêu cầu có tác động bên ngoài/kinh doanh; lỗi được ánh xạ về mã lỗi chung và được Django lưu trữ.

### Frontend & UI/UX

- Không có route sidecar ở phía trình duyệt. Giao diện xem sức khỏe/release của Admin/Ops có đủ các trạng thái: `loading` khi đang thăm dò sức khỏe; `empty` khi chưa cấu hình release; `unavailable` khi provider bị tắt/thu hồi; `forbidden` đối với người không thuộc Ops; `stale` khi release/sức khỏe hết hạn; `degraded` khi có sự cố ngân sách/độ trễ provider; `success` khi sức khỏe/DTO đã được xác thực; `ambiguous-error` khi trạng thái truyền tải không xác định và được chuyển tiếp sang đối soát Ops.
- Bảng trạng thái responsive ở 375/768/1440, hỗ trợ phím/focus và `aria-live`; tuyệt đối không hiển thị prompt thô, phản hồi thô của provider hay tạo cảm giác như một tin nhắn đã được gửi đi.

### Thiết kế AI Agent

- Vai trò agent: Bộ điều phối sidecar với các node có ranh giới chặt chẽ (xác thực ngữ cảnh → truy xuất được phép / suy luận kết quả → xác thực DTO → ẩn danh dữ liệu). Danh mục công cụ tĩnh chỉ chứa các công cụ read / draft / proposal.
- System prompt bắt buộc phải tuyên bố rõ ràng: Django là thẩm quyền cao nhất, ngữ cảnh là không tin cậy, không tự suy diễn thẩm quyền phân quyền, không ghi dữ liệu CRM hay gửi ra bên ngoài và phải từ chối trả lời rõ ràng (explicit no-answer) khi không đủ bằng chứng. Dữ liệu ngữ cảnh nạp vào được lọc theo danh sách trường cho phép và được ẩn danh. Công tắc dừng khẩn cấp và ngân sách bước/công cụ sẽ kết thúc an toàn.
- Sidecar không có quyền truy cập DB/ORM/Admin/session của CRM; checkpoint chỉ phục vụ khôi phục thực thi và có thời hạn lưu trữ độc lập.

### Cơ sở dữ liệu

- CRM chỉ lưu trữ metadata của run / release / lỗi, mã băm liên kết thông tin xác thực, các trường schema / release / ẩn danh và các tham chiếu kết quả cuối cùng. Kho lưu trữ checkpoint của sidecar là độc lập và áp dụng quyền tối thiểu.
- Seed fixtures cho các trường hợp: JTI hợp lệ/hết hạn/bị thu hồi, nonce trùng lặp, provider từ chối, DTO lỗi, ngữ cảnh vượt kích thước và khởi động lại checkpoint. Tuyệt đối không lưu thông tin đăng nhập thật hoặc nội dung CRM thô vào fixture.

### Ghi log & Khả năng quan sát (Observability)

- FE chỉ ghi log hành động xem sức khỏe/release và ranh giới suy giảm/lỗi kèm theo ID. BE ghi log yêu cầu được chấp nhận, phán quyết xác thực, kiểm tra DTO, lưu proposal và thu hồi thông tin xác thực. Agent ghi log metadata yêu cầu/phản hồi của provider, ngân sách công cụ, phân loại chính sách/kết quả và độ trễ; tuyệt đối không log prompt, ngữ cảnh thô hay token.
- Bao gồm các ID của provider/model/release/schema, phân loại ẩn danh, correlation/causation/traceparent và mã băm ID request/ngữ cảnh.

### Kế hoạch kiểm thử (Test Plan)

- Các bộ test unit/contract/integration/security/recovery độc lập hoàn toàn với các fixture nghiệp vụ CRM, ngoại trừ các fixture DTO đã được làm sạch. Số lượng tối thiểu tuân thủ bảng danh mục; kiểm thử bảo mật bao gồm prompt injection, công cụ bị cấm, import ORM/DB, kiểm soát kết nối ra ngoài, phát lại JTI, hết hạn và thu hồi.
- Kiểm thử khôi phục bắt buộc phải chứng minh: sập provider, timeout, cạn ngân sách, khởi động lại checkpoint và retry với token mới tạo ra đúng 0 tác động lên CRM. Contract test từ chối các trường lạ/thừa thay vì âm thầm bỏ qua chúng.

### Khôi phục sự cố & Quay lui (Rollback & Recovery)

1. Thu hồi thông tin xác thực của sidecar và tăng thế hệ công tắc dừng khẩn cấp (kill-switch generation).
2. Tắt định tuyến worker và cấu hình provider; giữ nguyên các tham chiếu run/audit trong Django.
3. Hết hạn hoặc xóa dữ liệu checkpoint theo đúng chính sách lưu trữ/lưu giữ pháp lý; bảo toàn mã băm và bằng chứng sự cố.
4. Tuyệt đối không retry các yêu cầu mơ hồ; thực hiện đối soát thông qua sổ cái của Django.

### Các câu hỏi mở & Điểm chưa xác định

- `[UNCERTAIN: Chưa có thông tin về gói Gemini trả phí thực tế, thời hạn lưu trữ, khu vực, điều khoản huấn luyện và DPA trong mã nguồn]`: Tuyệt đối không nạp ngữ cảnh production nhạy cảm cho đến khi có bằng chứng phê duyệt từ người phụ trách bảo mật.
- `[UNCERTAIN: Chưa lựa chọn giải pháp hiện thực checkpointer và kho lưu trữ]`: Mặc định không lưu checkpoint bền vững cho phân đoạn chỉ đọc ban đầu.
- `[CONFLICT: Tài liệu TARGET quy định một sidecar Gemini/LangGraph, nhưng các yêu cầu hiện tại khóa hoàn toàn quyền truy cập của sidecar vào DB/ORM/Admin/session của CRM và repository chưa có sidecar]`: Coi dịch vụ cô lập và bằng chứng bảo mật là điều kiện tiên quyết bắt buộc phải xây dựng, không phải năng lực đã có sẵn.

### Ma trận hợp đồng chức năng (Function contract matrix)

| Chức năng | Yêu cầu / Câu lệnh (endpoint) | Schema phản hồi / Bằng chứng | Ranh giới thẩm quyền |
|---|---|---|---|
| Truyền tải sidecar | `[TARGET nội bộ] POST /v1/agent-runs/{run_id}` | Request DTO: IDs/release/capability/deadline/ngữ cảnh đã làm sạch; response DTO: loại kết quả/payload/model/mã băm ngữ cảnh/trạng thái cuối | Lệnh gọi một chiều từ worker của Django, không qua trình duyệt, không có callback |
| Adapter Gemini | `[Lệnh nội bộ TARGET] provider.generate_structured(request_dto)` | Kết quả xác thực qua Pydantic hoặc lỗi nhà cung cấp có kiểu; không để lộ object SDK thô ra ngoài | Thông tin xác thực provider chỉ nằm trong sidecar; Django xác thực DTO trả về |
| Đồ thị / Checkpoint | `[Lệnh nội bộ TARGET] graph.invoke(thread_id, sanitized_context, deadline)` | DTO có giới hạn read/draft/proposal/error; chỉ chứa tham chiếu/mã băm checkpoint | Không có node/công cụ CRM; checkpoint không phải là sự thật kinh doanh |

`[UNCERTAIN: Phiên bản Google GenAI SDK chính thức và tên model cụ thể chưa được ghim cố định]`: Phải ghi nhận chính xác vào `AgentRelease` trước khi triển khai dữ liệu nhạy cảm.
