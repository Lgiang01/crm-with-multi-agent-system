---
phase: 7
title: "Nền tảng Tri thức và Truy xuất Cục bộ Phân tầng (Knowledge Foundation and Staged Local Retrieval)"
status: pending
priority: P2
effort: "5-7d"
dependencies: [4]
personas: [administrator, operator, sales, chief]
release_gate: "độ sai lệch ACL/trích dẫn bằng 0 và chính xác một con trỏ hoạt động duy nhất cho mỗi phạm vi"
---

# Phase 07: Nền tảng Tri thức và Truy xuất Cục bộ Phân tầng (Knowledge Foundation and Staged Local Retrieval)

## Tổng quan (Overview)

Xây dựng hệ thống GraphRAG-lite cục bộ có lọc danh sách kiểm soát quyền truy cập (ACL) từ các nguồn dữ liệu `Paragraph` và `Product` đã được phê duyệt. Riêng phase này nắm giữ toàn quyền về schema chỉ mục, cơ chế chuyển tiếp con trỏ (promotion), thẩm quyền trích dẫn và phương án quay lui.

## Kết quả đạt được cho người dùng (User Outcome)

Chưa mở giao diện làm việc hàng ngày cho nhân viên; Admin có thể kiểm soát và quản trị trạng thái của chỉ mục. Người dùng về sau sẽ nhận được câu trả lời kèm trích dẫn nguồn hoặc thông báo không có câu trả lời, tuyệt đối không bao giờ nhận được dữ liệu riêng tư toàn cục hoặc dữ liệu chưa được cấp quyền.

---

## Tóm lược Gói thực thi Giai đoạn I (Stage I Execution Packet)
- **Kết quả đầu ra (Outcome):** Truy xuất cục bộ có bộ lọc ACL trên nguồn dữ liệu hợp lệ help.Paragraph và crm.Product, đảm bảo có trích dẫn nguồn và tuân thủ fail-closed.
- **Điều kiện tiên quyết (Prerequisite):** Phase 01, 03, 04 hoàn thành.
- **Ranh giới kiến trúc (Boundary):** Global denylist tuyệt đối loại trừ Deal, Payment, Contact, private email/chat, VoIP transcripts và audit thô. Django áp dụng ACL trước khi xếp hạng vector; sidecar chỉ nhận DTO evidence an toàn.
- **Khối lượng công việc (Work):** Lập manifest → Chunk/hash → Đưa entity/relation vào staging → Tạo embeddings → Kiểm định staging gate → Thăng cấp con trỏ active-pointer nguyên tử bằng CAS; hỗ trợ duyệt quan hệ 1–2 hop; tái thẩm định revision nguồn và access label khi trả lời; phát invalidation event ngay khi quyền hiển thị hoặc revision đổi.
- **Cổng nghiệm thu (Gate):** Test chặn ACL, loại trừ 100% draft/unverified, bảo đảm citation integrity, thu hồi nguồn tức thì, chống xung đột active pointer race, rollback chỉ mục và golden retrieval test pass.
- **Cơ chế Rollback:** Trỏ scope quay lại phiên bản chỉ mục hợp lệ trước đó; không xóa run evidence cũ.

---

## Yêu cầu cốt lõi (Requirements)

- Chỉ áp dụng truy xuất cục bộ (local retrieval) kết hợp duyệt đồ thị từ 1 đến 2 bước (1–2 hop traversal); không dùng Global / Leiden / DRIFT.
- Lọc quyền truy cập (ACL) trước khi xếp hạng (ranking); tái xác thực trích dẫn nguồn ngay sau khi truy xuất.
- Duy trì chính xác duy nhất một con trỏ (pointer) hoạt động cho mỗi phạm vi, áp dụng cơ chế khóa dòng có điều kiện khi chuyển tiếp (promote) hoặc quay lui (rollback).

## Cơ sở dữ liệu và Chỉ mục (Database and Index)

- Lưu trữ chunks/entities/relations trên PostgreSQL/pgvector kèm theo model nguồn / ID / revision / mã băm / nhãn truy cập / lượt chạy chỉ mục.
- Ghim cố định nhà cung cấp embedding / model / số chiều vector (dimension) / chuẩn hóa / độ đo khoảng cách (distance metric).
- Mọi thay đổi về model / số chiều / độ đo khoảng cách bắt buộc phải tạo phiên bản và đánh chỉ mục lại toàn bộ (full reindex).
- Chỉ nạp các bản sửa đổi `Paragraph` hợp lệ về nhóm / ngôn ngữ / không phải bản nháp (`draft=False`) / đã xác minh (`verification_required=False`) và phạm vi `Product` được cấp quyền.

## API và Agent

Service truy xuất nội bộ chỉ trả về các bằng chứng đã được cấp quyền; sidecar chỉ nhận được DTO bằng chứng này chứ không có quyền truy cập trực tiếp vào cơ sở dữ liệu. Nguồn tài liệu bị thiếu, cũ hoặc bị thu hồi quyền sẽ tạo ra kết quả từ chối trả lời (no-answer).

## Giao diện & Trải nghiệm người dùng (UI/UX)

Chỉ có giao diện chỉ đọc cho Admin để xem các lượt chạy chỉ mục / trạng thái con trỏ, kết quả xác thực và hành động quay lui dành riêng cho việc quản trị release/chỉ mục có thẩm quyền.

## Hợp đồng Sự kiện và Ghi log (Event and Log Contract)

- **Admin UI:** Xem lượt chạy chỉ mục, mở xác thực phân tầng, yêu cầu chuyển tiếp/quay lui; chỉ ghi nhận đo lường truy cập UI, tuyệt đối không ghi nội dung văn bản nguồn.
- **Django / Index Worker:** Là bên phát giao dịch và chủ sở hữu duy nhất đối với tính hợp lệ của nguồn, tạo chỉ mục phân tầng, xác thực, chuyển tiếp/quay lui, tái kiểm tra trích dẫn và từ chối ACL; chỉ bên sở hữu này mới có quyền ghi trạng thái chỉ mục, audit và outbox.
- **AI / Sidecar:** Chỉ trả về các quan sát provider/DTO không có thẩm quyền, trạng thái suy giảm chất lượng và phân loại ẩn danh; không thể ghi trạng thái chỉ mục, con trỏ hay audit. Chỉ chứa tham chiếu/mã băm nguồn, không chứa văn bản nguồn.

Tất cả các bên phát sự kiện đều lan truyền đầy đủ correlation / causation / trace chuẩn tắc.

## Kế hoạch kiểm thử (Test Plan)

- Unit: Tính hợp lệ của nguồn, schema trích dẫn, định dạng phản hồi không có câu trả lời (no-answer).
- Integration: Lọc ACL trước khi xếp hạng, lọc nhóm/ngôn ngữ/bản nháp/xác minh, thu hồi nguồn tài liệu, suy giảm dịch vụ của provider, chuyển tiếp/quay lui đồng thời với cơ chế khóa dòng.
- Migration: Đánh chỉ mục lại khi đổi model/số chiều vector và tính duy nhất của con trỏ theo phạm vi.
- Security: Tuyệt đối không để lộ dữ liệu Deal / Payment / Contact / email riêng tư / tin nhắn chat vào kho ngữ liệu toàn cục.
- Eval: Các bộ fixture chuẩn (golden fixtures) có phiên bản kèm theo bản sửa đổi nguồn / actor được cấp quyền / ID trích dẫn.

## Tiêu chí Release (Release Gate)

Mức dung sai sai lệch giữa ACL và trích dẫn bằng 0; tầng chỉ mục bị lỗi tuyệt đối không được đưa vào phục vụ; các thao tác chuyển tiếp đồng thời chỉ tạo ra duy nhất một con trỏ hoạt động cho mỗi phạm vi.

## Phương án Quay lui (Rollback)

Quay lui con trỏ phạm vi có điều kiện; bảo tồn nguyên vẹn các bằng chứng chỉ mục bất biến.

---

## Chi tiết gói thực thi (Detailed Execution Packet)

### Tính hợp lệ của nguồn và Lược đồ dữ liệu (Source eligibility & schema)

Hiện thực adapter nguồn rõ ràng cho `help.Paragraph` (khả năng hiển thị theo nhóm, ngôn ngữ, cờ `draft`, cờ `verification_required`) và `crm.Product` (phạm vi theo phòng ban/cơ sở). Tuyệt đối không suy luận trạng thái phát hành từ template hay cờ giao diện. Một bản kê khai phân tầng (staged manifest) ghi nhận model nguồn / pk / revision / mã băm nội dung / nhãn truy cập, mốc thời gian trích xuất, phạm vi và lý do loại trừ. Toàn bộ nội dung Deal, Payment, Contact, email riêng tư, chat, bản ghi âm cuộc gọi và log kiểm toán thô đều bị đưa vào danh sách đen (denylist), cấm nạp vào kho ngữ liệu toàn cục.

Tạo migrations cho các lượt chạy chỉ mục có phạm vi, ảnh chụp/chunk nguồn, entities/relations và đúng một dòng con trỏ hoạt động cho mỗi phạm vi. Lưu trữ thông tin nhà cung cấp embedding / model / số chiều / chuẩn hóa / độ đo khoảng cách và schema trích xuất trên từng lượt chạy; việc thay đổi bất kỳ chỉ số nào đều phải kích hoạt reindex toàn bộ, không cập nhật tại chỗ. pgvector tiếp tục bị vô hiệu hóa cho đến khi bằng chứng PostgreSQL ở Phase 01 được thông qua.

### Xây dựng, Xác thực và Chuyển tiếp (Build, validate & promote)

Index worker tải bản kê khai, tạo một lượt chạy thử nghiệm (staging run), phân đoạn văn bản đã duyệt (chunking), tạo embedding qua provider đã cấu hình, xác thực số chiều/số lượng/schema vector, chạy các fixture kiểm thử truy xuất chuẩn (golden retrieval) và từ chối ACL, sau đó xuất báo cáo. Thao tác chuyển tiếp (promotion) sẽ khóa con trỏ phạm vi và tăng phiên bản có điều kiện, đảm bảo các lệnh chuyển tiếp đồng thời chỉ chọn ra một bên duy nhất. Thao tác quay lui chỉ hoán đổi con trỏ và giữ lại các bằng chứng cũ/lỗi. Một lượt chạy bị lỗi hoặc bị thu hồi tuyệt đối không bao giờ được phép truy vấn.

### Hợp đồng Truy xuất dữ liệu (Retrieval contract)

Một service truy xuất của Django nhận actor, phạm vi, câu truy vấn, ngôn ngữ và ngữ cảnh bản ghi tùy chọn. Service này thực hiện lọc nhãn truy cập trước khi xếp hạng vector, giới hạn số lượng ứng viên và số bước duyệt đồ thị trong khoảng 1–2 hop, kiểm tra lại bản sửa đổi nguồn và quyền truy cập sau khi xếp hạng, sau đó trả về danh sách ID trích dẫn, model/pk/revision/mã băm của nguồn, lượt chạy chỉ mục, đường dẫn đồ thị và đoạn trích dẫn an toàn. Bằng chứng bị thiếu, cũ hoặc bị thu hồi sẽ trả về kết quả không có câu trả lời hoặc đề xuất bàn giao nhân sự (handoff). Sidecar chỉ nhận DTO bằng chứng này, tuyệt đối không có handle kết nối cơ sở dữ liệu.

### Kiểm thử và Bằng chứng Vận hành (Tests & operating evidence)

Kiểm thử việc loại trừ theo nhóm paragraph / ngôn ngữ / bản nháp / xác minh, phạm vi phòng ban của Product, vô hiệu hóa khi nguồn bị sửa đổi/thu hồi, từ chối chéo phạm vi trước khi xếp hạng, migration model/số chiều vector, tính duy nhất của con trỏ khi chạy đồng thời và độ trễ/chất lượng truy xuất chuẩn trong môi trường được khai báo. Các bài kiểm thử giao diện Admin bao gồm lượt chạy thử nghiệm, thất bại xác thực, chuyển tiếp và quay lui mà không có văn bản nguồn trong dữ liệu đo lường.

---

## Gói hoàn chỉnh chức năng (Function Completeness Packet)

### Danh mục chức năng (Function inventory)

| Chức năng | Personas | Kết quả độc lập / Điều kiện Hoàn tất | Bằng chứng tối thiểu |
|---|---|---|---|
| Tính hợp lệ của nguồn / Kê khai | Administrator, Chief | Chỉ các bản sửa đổi Paragraph/Product đã duyệt mới được đưa vào bản kê khai có phạm vi | 6 unit, 3 contract, 5 integration, 6 security, 3 recovery cases |
| Tạo / xác thực chỉ mục phân tầng | Administrator | Lượt chạy thử nghiệm xác thực schema/số lượng/vector/golden/ACL trước khi phục vụ | 6 unit, 4 contract, 6 integration, 6 security, 5 recovery cases |
| Chuyển tiếp / quay lui con trỏ | Administrator | Chính xác một con trỏ hoạt động cho mỗi phạm vi; quay lui vẫn bảo tồn bằng chứng | 6 unit, 3 contract, 7 integration, 6 security, 6 recovery cases |
| Truy xuất / trích dẫn được cấp phép | Sales, Operator, Chief | Lọc ACL trước khi xếp hạng và tái kiểm tra sau xếp hạng trả về bằng chứng hoặc từ chối trả lời | 6 unit, 4 contract, 7 integration, 7 security, 5 recovery cases |

### Mục tiêu & Kết quả cần đạt

- Kết quả: Một actor được cấp quyền có thể truy xuất câu trả lời cục bộ kèm trích dẫn từ một lượt chạy chỉ mục đã được duyệt, và các nguồn bị thu hồi / cũ / không có quyền tuyệt đối không bao giờ được trả về.
- Tiêu chí nghiệm thu: Kê khai nguồn, từ chối ACL, metadata vector, truy xuất mẫu chuẩn và kiểm tra con trỏ duy nhất đều vượt qua; tầng thử nghiệm bị lỗi không thể đưa vào phục vụ.
- Điều kiện Hoàn tất: Migration PostgreSQL/pgvector được chấp thuận, bằng chứng chỉ mục mang tính bất biến và Phase 09 có thể sử dụng DTO truy xuất mà không cần sở hữu trạng thái chỉ mục.

### Backend API

- API nội bộ cung cấp các thao tác manifest / build / status / promotion / rollback và truy xuất có phạm vi; các route công khai chưa được bật cho đến khi có chính sách admin. Yêu cầu truy xuất bao gồm phạm vi suy luận từ actor, ngôn ngữ, câu truy vấn và ngữ cảnh tùy chọn; phản hồi bao gồm danh sách ID trích dẫn, revision/mã băm nguồn, lượt chạy chỉ mục và đường dẫn đồ thị.
- ACL được áp dụng trước khi xếp hạng và được xác thực lại sau khi xếp hạng; chuyển tiếp con trỏ thực hiện khóa phạm vi/phiên bản; các mã lỗi `STALE_REVISION`, `FORBIDDEN_SCOPE`, `PROVIDER_UNAVAILABLE` và `NEEDS_ATTENTION` có kiểu định danh rõ ràng.

### Frontend & UI/UX

- Phân cấp giao diện Admin: Các lượt chạy chỉ mục → Xác thực phân tầng → Lịch sử con trỏ → Xác nhận chuyển tiếp/quay lui. Giao diện câu trả lời cho nhân viên thuộc Phase 09, do đó phase này chỉ hiển thị quản trị.
- Các trạng thái: `loading` khi đang chạy/thăm dò; `empty` khi chưa có bản kê khai; `unavailable` khi pgvector/provider/chỉ mục chưa phát hành; `forbidden` đối với actor không có quyền quản trị; `stale` khi revision nguồn/con trỏ bị đổi; `degraded` khi có sự cố embedding/truy xuất; `success` con trỏ/bằng chứng đã được chấp thuận; `ambiguous-error` trạng thái commit chuyển tiếp/quay lui chưa rõ ràng và được chuyển sang đối soát.
- Bảng hiển thị lý do xác thực và số lượng, không hiển thị văn bản nguồn; áp dụng phím tắt, focus, ARIA và hiển thị tốt trên 375/768/1440.

### Thiết kế AI Agent

- Vai trò agent: Năng lực truy xuất/trích dẫn chỉ trả về bằng chứng. Sidecar nhận DTO bằng chứng đã cấp phép, không bao giờ truy vấn trực tiếp chỉ mục hay thay đổi con trỏ.
- Registry công cụ chỉ có thao tác truy xuất/đọc; prompt quy định trích dẫn là dữ liệu không tin cậy, ACL nguồn là thẩm quyền tối cao và thiếu bằng chứng đồng nghĩa với việc không trả lời. Giới hạn số lượng ứng viên / 1–2 hop, có công tắc ngắt khẩn cấp và không có thao tác toàn cục / Leiden / DRIFT.

### Cơ sở dữ liệu

- Thêm các bảng: lượt chạy chỉ mục có phạm vi, ảnh chụp/chunk nguồn, entity/relation, metadata embedding và con trỏ hoạt động kèm theo khóa ngoại, ràng buộc duy nhất `(scope, pointer)`, revision/mã băm nguồn và kiểm tra model/số chiều vector. Mọi thay đổi model/số chiều/độ đo đều yêu cầu migration tạo lượt chạy mới toàn diện.
- Seed fixtures cho: nhóm paragraph/ngôn ngữ/bản nháp/xác minh, phòng ban của Product, nguồn bị thu hồi/cũ, con trỏ hai phạm vi và các truy vấn chuẩn. Không tạo các dòng corpus chứa Deal/Payment/Contact hay liên lạc riêng tư.

### Ghi log & Khả năng quan sát (Observability)

- FE ghi log các lượt xem và chuyển trạng thái của run / status / validation / promotion / rollback chỉ với các ID run/pointer. BE/index worker ghi log tính hợp lệ, quá trình build, xác thực, khóa con trỏ, chuyển tiếp/quay lui và từ chối ACL. Agent chỉ ghi log tham chiếu provider/DTO/index, không bao giờ ghi văn bản nguồn.
- Bao gồm các ID của event/schema/release/index-run/correlation/causation/trace, mã băm nguồn và phân loại ẩn danh; metrics không chứa đoạn trích dẫn hay PII.

### Kế hoạch kiểm thử (Test Plan)

- Các bộ test độc lập cho nguồn, chỉ mục, con trỏ và truy xuất; số lượng tối thiểu theo bảng danh mục. `TransactionTestCase` chứng minh việc chuyển tiếp/quay lui đồng thời chỉ giữ lại đúng một con trỏ hoạt động. Kiểm thử bảo mật khẳng định lọc ACL trước khi xếp hạng, thu hồi nguồn, chéo phạm vi, prompt injection và loại trừ nguồn trong danh sách đen.
- Kiểm thử khôi phục bao gồm: lỗi embedding, khởi động lại worker, bản kê khai cũ, timeout con trỏ và suy giảm dịch vụ provider mà không phục vụ lượt chạy bị lỗi.

### Khôi phục sự cố & Quay lui (Rollback & Recovery)

1. Dừng index worker và các truy vấn cho phạm vi bị ảnh hưởng.
2. Hoán đổi về con trỏ đã được xác minh gần nhất bằng khóa dòng có điều kiện; tuyệt đối không xóa bằng chứng cũ/lỗi.
3. Thu hồi route của provider/chỉ mục và đánh dấu truy xuất bị ảnh hưởng là không trả lời cho đến khi xác thực thành công.
4. Bảo tồn các bản kê khai nguồn và mã băm để phục vụ kiểm toán; tái tạo trong một lượt chạy mới.

### Các câu hỏi mở & Điểm chưa xác định

- `[UNCERTAIN: Chưa lựa chọn nhà cung cấp embedding, model, số chiều, thời hạn lưu trữ và ngân sách chi phí]`: Phải ghim cố định trong một bản release chỉ mục trước khi nạp dữ liệu nhạy cảm.
- `[CONFLICT: Tài liệu hướng tới pgvector, mặc định hiện tại là SQLite]`: Tuyệt đối không tạo migration vector hay đường dẫn phục vụ trước khi vượt qua gate Phase 01.

### Ma trận hợp đồng chức năng (Function contract matrix)

| Chức năng | Yêu cầu / Câu lệnh (endpoint) | Schema phản hồi / Bằng chứng | Ranh giới thẩm quyền |
|---|---|---|---|
| Hợp lệ nguồn / Kê khai | `[Lệnh nội bộ TARGET] build_manifest(scope, source_revision_cursor)` | Các dòng kê khai: model nguồn/pk/revision/mã băm/nhãn truy cập/lý do loại trừ | Adapter nguồn của Django; không nhận đầu vào từ sidecar |
| Xây dựng / Xác thực | `[Lệnh TARGET] POST index-runs/{id}/validate` | Báo cáo xác thực: kết quả số lượng/schema/vector/golden/ACL | Worker sở hữu chỉ mục thử nghiệm; lượt chạy lỗi không được phục vụ |
| Chuyển tiếp / Quay lui | `[TARGET] POST index-pointers/{scope}/promote|rollback` | Phiên bản con trỏ + lượt chạy active + bằng chứng bất biến | Admin khóa/cập nhật có điều kiện; một con trỏ active duy nhất |
| Truy xuất / Trích dẫn | `[Lệnh đọc nội bộ TARGET] retrieve(actor, scope, query, language)` | DTO bằng chứng: trích dẫn/revision nguồn/lượt chạy/đường dẫn/snippet/no-answer | Lọc ACL trước rank + kiểm tra lại trích dẫn; sidecar chỉ nhận DTO |
