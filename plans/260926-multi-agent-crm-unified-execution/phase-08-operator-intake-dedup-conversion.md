---
phase: 8
title: "Tiếp nhận, Khử trùng lặp và Chuyển đổi Yêu cầu cho Operator (Operator Intake Dedup and Conversion)"
status: pending
priority: P1
effort: "8-12d"
dependencies: [5, 6]
personas: [operator, sales, chief]
release_gate: "chứng minh chế độ shadow/draft không gây thay đổi dữ liệu kèm kiểm tra đồng thời/tương đương chuyển đổi có khóa an toàn"
---

# Phase 08: Tiếp nhận, Khử trùng lặp và Chuyển đổi Yêu cầu cho Operator (Operator Intake Dedup and Conversion)

## Tổng quan (Overview)

Cung cấp quy trình tiếp nhận an toàn cho Operator: các luồng tiếp nhận Request từ biểu mẫu và email hiện có tiếp tục giữ vai trò nguồn chân lý có thẩm quyền, sidecar thực hiện xếp hạng các ứng viên tiềm năng và một câu lệnh duy nhất được khóa chặt sẽ xử lý bất kỳ chuyển đổi nào đã được phê duyệt.

## Kết quả đạt được cho người dùng (User Outcome)

Operator xem xét kỹ lưỡng các lý do trùng khớp và sự khác biệt (diff) của chuyển đổi, phê duyệt đúng một lần duy nhất và thấy kết quả kiểm toán cuối cùng. Tuyệt đối không có hành động tự động đính kèm / hợp nhất / chuyển đổi trong lần phát hành ban đầu.

---

## Tóm lược Gói thực thi Giai đoạn I (Stage I Execution Packet)
- **Kết quả đầu ra (Outcome):** Agent 3 trả về đề xuất khử trùng lặp (dedup) và chuyển đổi (conversion proposal) kèm đầy đủ bằng chứng; tuyệt đối không tự mutate Request, Contact, Lead hay Deal.
- **Điều kiện tiên quyết (Prerequisite):** Phase 02–05 hoàn thành.
- **Ranh giới kiến trúc (Boundary):** Logic exact matching hiện có nắm quyền quyết định cuối cùng; vector rank chỉ là candidate list. Query plan NLQ chỉ là allowlisted aggregate description, không phải SQL/ORM/Python thực thi tùy tiện.
- **Khối lượng công việc (Work):** DTO ngữ cảnh được phân quyền bởi Django; proposal schemas cho tác vụ trùng lặp, chuyển đổi và non-terminal stage; ánh xạ công cụ tĩnh tới extracted services; tích hợp kiểm tra policy, evidence và idempotency.
- **Cổng nghiệm thu (Gate):** Test chứng minh no-source-mutation, chặn thao tác xuyên scope, chống claim trùng lặp chuyển đổi, từ chối aggregate lạ, và chỉ ghi sau khi có approval chính thức.
- **Cơ chế Rollback:** Vô hiệu hóa tool release; bảo lưu proposal/evidence, không chạy compensation mutation.

---

## Yêu cầu cốt lõi (Requirements)

- Chỉ tiếp nhận qua các nguồn biểu mẫu / email hiện có; không thêm adapter webhook hay nhà cung cấp mới.
- Thao tác gửi biểu mẫu Admin cũ và phê duyệt quản trị mới cùng chia sẻ một câu lệnh/sổ cái duy nhất được khóa an toàn khi ở chế độ phê duyệt.
- Quá trình nâng cấp từ Shadow → Draft → Approval phải dựa trên các ngưỡng nghiệm thu nhóm thử nghiệm (cohort) được đo lường cụ thể.

## API

| Route | Kết quả |
| --- | --- |
| `GET /operator/requests/{id}/intake` | Trạng thái / ngữ cảnh Request theo phạm vi |
| `POST /operator/requests/{id}/dedup-proposals` | DTO ứng viên ở chế độ shadow / draft |
| `POST /operator/requests/{id}/conversion-proposals` | Chỉ tạo đề xuất (proposal) |
| Quản trị approve / reject | Kết quả kết thúc nguyên tử |

Tuyệt đối không cung cấp endpoint hợp nhất (merge) dữ liệu tổng quát.

## Tầng Domain và Cơ sở dữ liệu (Domain and Database)

Lưu trữ phiên bản revision của Request; kiểm tra quyền truy cập/revision của ứng viên được chọn; mã băm dữ liệu đầu vào đã chuẩn hóa; lý do/độ tin cậy; khóa chặn trường hợp đã có Deal; các khóa định danh proposal / tool-call / ledger. Tái xác thực Request và ứng viên được chọn ngay lập tức trước khi nhận quyền thực thi (claim).

## Sidecar

Nhận bản tóm tắt Request và ứng viên đã được làm sạch dữ liệu. Chỉ trả về DTO Khử trùng lặp / Chuyển đổi. Cơ chế so khớp chính xác hiện tại tiếp tục tách biệt hoàn toàn với cơ chế xếp hạng vector trong tương lai.

## Giao diện & Trải nghiệm người dùng (UI/UX)

Tóm tắt tiếp nhận trong Admin trước, sau đó là giao diện chi tiết Hộp thư đến (Inbox) trên SPA: nguồn / trạng thái / ứng viên / xung đột / bằng chứng / diff. Các nhãn hành động: Xem xét trùng khớp (Review match), Soạn thảo chuyển đổi (Draft conversion), Mở bản ghi hiện có (Open existing record). Đề xuất tuyệt đối không bao giờ hiển thị như đã hoàn thành trước khi có kết quả ghi sổ cái cuối cùng.

## Hợp đồng Sự kiện và Ghi log (Events and Logs)

Correlation / trace trên SPA/BFF, Django tiếp nhận/xếp hạng/đề xuất/nhận quyền/kết thúc, DTO/lý do/phân loại ẩn danh từ AI. Sai lệch schema sẽ sinh ra lỗi bản nháp an toàn.

## Kế hoạch kiểm thử (Test Plan)

- Unit: Ánh xạ lý do, trạng thái độ tin cậy/revision, bộ ánh xạ ẩn danh/BFF.
- Contract: Tính tương thích phiên bản giữa SPA / BFF / Django / sidecar và từ chối trường lạ.
- Integration: Trùng lặp biểu mẫu/email, không để Request/Email ở trạng thái cập nhật dở dang, từ chối phạm vi, ứng viên cũ, khóa chặn khi đã có Deal, đối soát khi claim bị timeout.
- Tranh chấp (Race condition): Đua tranh giữa việc submit qua Admin cũ và phê duyệt quản trị mới chỉ tạo ra đúng một dòng sổ cái cuối cùng và đúng một tác động nghiệp vụ duy nhất.
- Browser E2E: Từ chối không gây thay đổi dữ liệu, phê duyệt một lần, xử lý tải lại/nhấp đúp chuột, hiển thị responsive 375/768/1440.

## Tiêu chí Release (Release Gate)

Chế độ Shadow chứng minh tạo ra đúng 0 dòng thực thi. Đánh giá nhóm shadow đại diện có phiên bản đối chiếu với kết quả xử lý của con người; các ngưỡng bao gồm: tỷ lệ lỗi, ACL, bằng chứng trích dẫn, từ chối phê duyệt và đối soát. Chế độ Draft tạo ra 0 thao tác ghi; chế độ Approval bắt buộc phải vượt qua bài kiểm tra tương đương và đồng thời.

## Phương án Quay lui (Rollback)

Vô hiệu hóa tính năng tiếp nhận; luồng Request/Admin hiện tại tiếp tục hoạt động bình thường; không tự động hoàn tác ngược.

---

## Chi tiết gói thực thi (Detailed Execution Packet)

### Các trạng thái tiếp nhận và Ranh giới câu lệnh (Intake states & command boundary)

Mô hình hóa hành trình của operator theo chuỗi: `RECEIVED → REVIEW_REQUIRED → CANDIDATES_READY → DRAFT_CONVERSION → WAITING_APPROVAL → CLAIMED → COMPLETED | REJECTED | NEEDS_ATTENTION`. Luồng tiếp nhận từ form/email hiện có tiếp tục là nguồn chân lý duy nhất của Request. Cơ chế so khớp chính xác từ [crm/models/request.py](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/crm/models/request.py) giữ vai trò có thẩm quyền; việc xếp hạng tùy chọn qua sidecar chỉ có thể bổ sung các ứng viên kèm theo lý do, độ tin cậy, revision nguồn và độ bất định.

### Dữ liệu và Tính bất biến khi gửi lặp (Data & idempotency)

Lưu trữ revision mong đợi của Request, mã băm đầu vào đã chuẩn hóa, model/pk/revision/mã băm quyền truy cập của ứng viên, kết quả kiểm tra chưa có Deal, ID proposal/tool-call, phiên bản chính sách/release và một khóa xác định suy ra từ: sự kiện nguồn + revision của Request + mục tiêu được chọn + thao tác. Tái xác thực Request, quyền trên ứng viên, phòng ban và điều kiện chưa tồn tại Deal ngay lập tức trước khi claim dưới cơ chế khóa dòng. Tuyệt đối không để lộ hay hiện thực bất kỳ endpoint hợp nhất (merge) tổng quát nào.

### Trình tự API và Giao diện người dùng (API/UI sequence)

`GET /operator/requests/{id}/intake` trả về nguồn, trạng thái, ngữ cảnh có phạm vi và mốc thời gian dữ liệu. `POST .../dedup-proposals` chỉ hoạt động ở chế độ shadow/draft; `POST .../conversion-proposals` tạo một đề xuất bất biến. Màn hình chi tiết SPA hiển thị nguồn, trạng thái, các thẻ ứng viên kèm lý do/bằng chứng so khớp, các điểm xung đột và so sánh khác biệt trước/sau khi chuyển đổi. Các hành động gồm: `Review match`, `Draft conversion`, `Open existing record`, `Approve once`; không nhãn nào được ghi là "đã đính kèm" hoặc "đã chuyển đổi" cho đến khi có kết quả sổ cái cuối cùng. Thao tác nhấp đúp hoặc tải lại trang sẽ trả về kết quả đã lưu trữ.

### Đồng thời và Lộ trình Triển khai (Concurrency & rollout)

Chạy bài kiểm tra đua tranh giữa thao tác submit Admin cũ và phê duyệt quản trị mới; bắt buộc chỉ duy nhất một câu lệnh và một tác động nghiệp vụ được chiến thắng. Nhóm thử nghiệm Shadow ghi nhận kết quả xử lý của con người nhưng tạo ra đúng 0 dòng thực thi; nhóm thử nghiệm Draft chứng minh tạo ra 0 thao tác thay đổi CRM; nhóm thử nghiệm Approval chỉ bắt đầu sau khi các ngưỡng đo lường về lỗi / ACL / bằng chứng / từ chối / đối soát đã được công bố và đáp ứng đầy đủ. Công tắc ngắt khẩn cấp ẩn các nút điều khiển đề xuất trong khi vẫn bảo toàn luồng Request/Admin hiện tại.

---

## Gói hoàn chỉnh chức năng (Function Completeness Packet)

### Danh mục chức năng (Function inventory)

| Chức năng | Personas | Kết quả độc lập / Điều kiện Hoàn tất | Bằng chứng tối thiểu |
|---|---|---|---|
| Ngữ cảnh tiếp nhận có phạm vi | Operator | Nguồn/trạng thái/ngữ cảnh Request được cấp quyền nạp thành công, không rò rỉ chéo phòng ban | 5 unit, 3 contract, 5 integration, 6 security, 3 recovery, 2 browser cases |
| Xếp hạng ứng viên khử trùng | Operator, Sales | So khớp chính xác giữ thẩm quyền; ứng viên AI chỉ ở dạng bản nháp và có thể giải thích được | 6 unit, 4 contract, 6 integration, 7 security, 4 recovery, 3 browser cases |
| Đề xuất / phê duyệt chuyển đổi Request | Operator, Chief | Đúng một câu lệnh chuyển đổi có khóa tạo ra một tác động duy nhất sau khi được duyệt | 7 unit, 4 contract, 8 integration, 7 security, 5 recovery, 3 browser cases |

### Mục tiêu & Kết quả cần đạt

- Kết quả: Operator có thể kiểm tra lý do của ứng viên và diff chuyển đổi, phê duyệt một lần duy nhất và nhận bằng chứng kết thúc; chế độ shadow/draft tuyệt đối không làm thay đổi dữ liệu CRM.
- Tiêu chí nghiệm thu: Revision của Request / khóa chặn chưa có Deal / quyền truy cập ứng viên được kiểm tra kỹ lưỡng tại thời điểm claim; đua tranh với Admin cũ tạo ra đúng một tác động; các trường hợp từ chối / nhấp đúp / ứng viên cũ phản hồi trung thực.
- Điều kiện Hoàn tất: Các ngưỡng nhóm đo lường cho lộ trình shadow → draft → approval được công bố và đáp ứng; không tồn tại endpoint hợp nhất dữ liệu tổng quát nào.

### Backend API

- `GET /operator/requests/{id}/intake`, `POST /operator/requests/{id}/dedup-proposals`, `POST /operator/requests/{id}/conversion-proposals` và thao tác approve/reject quản trị sử dụng các DTO có phiên bản / vỏ bọc dùng chung và các ID UUID/được bảo vệ theo cấu hình.
- Đề xuất bao gồm revision mong đợi của Request/ứng viên, mã băm chuẩn hóa, kiểm tra chưa có Deal và idempotency key. Thao tác claim khóa Request/đề xuất và gọi service đã vượt qua kiểm tra tương đương trong một transaction nguyên tử duy nhất. Server tự suy luận actor/phạm vi; request body không được tự chọn phòng ban, người phụ trách, thẩm quyền Deal hay mục tiêu hợp nhất.

### Frontend & UI/UX

- Phân cấp route: Inbox → Chi tiết Request → Các thẻ ứng viên → Diff chuyển đổi → Trạng thái đề xuất / kiểm toán. Tương tác AI mang tính chất "hỏi / xếp hạng / xem xét"; bằng chứng và độ bất định được hiển thị rõ ràng bên cạnh từng ứng viên.
- Các trạng thái: `loading` ngữ cảnh/ứng viên; `empty` không có ứng viên; `unavailable` tính năng AI/shadow bị tắt; `forbidden` từ chối phạm vi Request/ứng viên; `stale` revision đã bị thay đổi; `degraded` provider/chỉ mục không khả dụng; `success` hiển thị kết quả ứng viên/đề xuất/sổ cái cuối cùng; `ambiguous-error` commit phê duyệt không rõ ràng sẽ mở giao diện đối soát, không bao giờ cho phép thử lại.
- Các nhãn hiển thị: Xem xét / Soạn thảo / Mở / Phê duyệt; tuyệt đối không hiển thị "đã gắn / đã chuyển đổi" trước khi có kết quả sổ cái. Áp dụng chuẩn phím tắt, focus, ARIA và responsive 375/768/1440.

### Thiết kế AI Agent

- Vai trò agent: Đề xuất khử trùng lặp và chuyển đổi cho khối vận hành; registry công cụ chỉ cho phép đọc / tìm ứng viên / đề xuất, không có công cụ thực thi hợp nhất, đính kèm hay chuyển đổi.
- System prompt quy định cơ chế so khớp chính xác hiện tại là thẩm quyền cao nhất, bằng chứng của ứng viên là có độ bất định, không được ghi đè bất kỳ trường nào, không suy đoán Deal/thanh toán và không nhận thẩm quyền từ payload. Ngữ cảnh là bản tóm tắt Request/ứng viên đã làm sạch; giới hạn số bước/ngân sách công cụ và có sẵn công tắc ngắt khẩn cấp.

### Cơ sở dữ liệu

- Lưu trữ revision của Request, model/pk/revision/mã băm quyền của ứng viên, mã băm đầu vào chuẩn hóa, lý do/độ tin cậy, kết quả khóa chưa có Deal, tham chiếu proposal/tool-call/ledger/release và khóa idempotency xác định. Các model Request / Lead / Deal hiện tại tiếp tục là nguồn chân lý; không tạo bảng merge trùng lặp.
- Seed fixtures cho: biểu mẫu/email trùng lặp và không trùng lặp, Deal đã tồn tại, ứng viên cũ, chéo phòng ban, Request chờ/không chờ và các trường hợp Admin/governance chạy đồng thời.

### Ghi log & Khả năng quan sát (Observability)

- FE ghi log mở ứng viên, mở rộng bằng chứng, click soạn thảo/phê duyệt/từ chối, chuyển trạng thái và error boundary chỉ với ID. BE sở hữu các sự kiện: tiếp nhận được duyệt, xếp hạng ứng viên, proposal, claim, kết thúc và chặn tranh chấp. Agent ghi log DTO, lý do, độ tin cậy, phân loại ẩn danh, release model, không ghi nội dung văn bản Request.
- Yêu cầu bắt buộc: correlation / causation / traceparent, ID sự kiện / schema / release và phân loại ẩn danh; metrics độ tin cậy không bao giờ chứa PII.

### Kế hoạch kiểm thử (Test Plan)

- Các bộ test độc lập kiểm tra so khớp chính xác, tính không thay đổi dữ liệu của ứng viên, DTO từ chối trường lạ, chéo bản ghi, prompt injection, revision cũ, tranh chấp khi chưa có Deal, timeout, phê duyệt trùng lặp và tải lại/nhấp đúp trên trình duyệt. Số lượng tối thiểu theo bảng danh mục.
- Kiểm thử khôi phục chứng minh việc chuyển đổi dang dở không bao giờ để lại một Request/Email ở trạng thái đột biến một nửa, và các commit mơ hồ được định tuyến an toàn sang đối soát.

### Khôi phục sự cố & Quay lui (Rollback & Recovery)

1. Tắt cờ tính năng khử trùng lặp / chuyển đổi; bảo toàn quy trình tiếp nhận qua form/email/Admin hiện có.
2. Dừng worker xử lý claim đề xuất và cách ly các chuyển đổi mơ hồ.
3. Đối soát trạng thái cuối cùng của Request / Lead / Deal dựa trên bằng chứng sổ cái/service; không bao giờ tự động hợp nhất hay hoàn tác ngược.
4. Lưu giữ bằng chứng shadow để phân tích nhóm thử nghiệm trong khi không xóa bỏ bất kỳ bản ghi nguồn CRM nào.

### Các câu hỏi mở & Điểm chưa xác định

- `[UNCERTAIN: Các trường mục tiêu chuyển đổi chính xác và vai trò phê duyệt của chủ sở hữu kinh doanh chưa được liệt kê đầy đủ trong mã nguồn hiện tại]`: Bắt buộc cố định từ ma trận tác động Admin của Lead/Deal trước khi phát hành tính năng phê duyệt.
- `[CONFLICT: Ngôn từ sản phẩm có thể gợi ý việc hợp nhất ngữ nghĩa (semantic merge), trong khi việc so khớp Request hiện tại là theo heuristic]`: Việc xếp hạng ngữ nghĩa tiếp tục chỉ ở mức gợi ý ứng viên cho đến khi có một gate đánh giá độc lập.

### Ma trận hợp đồng chức năng (Function contract matrix)

| Chức năng | Yêu cầu / Câu lệnh (endpoint) | Schema phản hồi / Bằng chứng | Ranh giới thẩm quyền |
|---|---|---|---|
| Ngữ cảnh tiếp nhận | `GET /operator/requests/{id}/intake` | Dữ liệu hiển thị Request theo phạm vi / trạng thái / nguồn / timestamp dữ liệu | Phân quyền và phạm vi Request của Django |
| Xếp hạng khử trùng | `POST /operator/requests/{id}/dedup-proposals` | Revision của Request + danh sách ứng viên đã làm sạch / lý do / độ tin cậy / bằng chứng | Chỉ là đề xuất của sidecar; bộ so khớp chính xác giữ thẩm quyền |
| Phê duyệt chuyển đổi | `POST /operator/requests/{id}/conversion-proposals`, quản trị approve/reject | Diff đề xuất / kiểm tra chưa có Deal / các revision → kết quả chuyển đổi cuối cùng | Khóa Request/ứng viên; service đã trích xuất và sổ cái nắm quyền ghi |

### Danh mục kiểm tra tính tương thích của Core CRM Ingress

Bảo tồn đầy đủ các hành vi tiếp nhận hiện tại đã được tài liệu hóa trước khi bổ sung tính năng xếp hạng AI: tạo Request thủ công, import email/IMAP và gửi form liên hệ qua POST/iFrame; `leadsource_token` tiếp tục là một UUID được server xác thực giúp ánh xạ chính xác nguồn/phòng ban. Fixture đo kiểm đặc tính bắt buộc phải bao phủ các trường biểu mẫu đã tài liệu hóa (`name`, `email`, `subject`, `phone`, `company`, `message`, `country`, `city`, `leadsource_token`) kèm theo các quy tắc độ dài tối đa/bắt buộc, token không hợp lệ, CSRF/origin, cấu hình reCAPTCHA và hành vi khi bật/tắt GeoIP2.

Gói tiếp nhận cũng phải đo kiểm đặc tính của việc lọc tên miền email công cộng (public email domain), từ chối danh sách đen / từ khóa chặn (blacklist / stop-phrase), xử lý thư rác/ngoài phạm vi, cờ `verification_required`, các bộ đếm Request đang chờ (hôm nay so với cũ hơn), các Request dạng Sự vụ / sự cố (Case/incident) không được phép tạo Deal, và cơ chế tra cứu/liên kết ticket cho email gửi đến. Những hành vi này là các yêu cầu tương thích hiện trạng (AS-IS); AI có thể giải thích hoặc xếp hạng nhưng tuyệt đối không được tự ý xóa, đính kèm, chuyển đổi hay thay đổi quyền sở hữu. `[UNCERTAIN: Các thiết lập danh sách đen/từ khóa chặn và các trường của model Case chưa hiển thị đầy đủ trong mã nguồn đã index]`: Cần lập danh mục kiểm kê trước khi trích xuất service và đánh dấu các hành vi chưa hỗ trợ thay vì tự ý thêm trường.
