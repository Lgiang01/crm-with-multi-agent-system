---
phase: 9
title: "Hướng dẫn Tri thức Bán hàng cho Sales (Sales Knowledge Guidance)"
status: pending
priority: P1
effort: "7-10d"
dependencies: [7, 8]
personas: [sales, operator, chief]
release_gate: "đánh giá tập mẫu chuẩn (golden) trích dẫn/ACL vượt qua với hành vi từ chối trả lời (no-answer) rõ ràng"
---

# Phase 09: Hướng dẫn Tri thức Bán hàng cho Sales (Sales Knowledge Guidance)

## Tổng quan (Overview)

Sử dụng nguồn thẩm quyền chỉ mục và trích dẫn duy nhất từ Phase 07 để hiển thị cho Sales và Operator các câu trả lời về chính sách / sản phẩm kèm trích dẫn nguồn, cũng như các bản nháp gợi ý sản phẩm tương thích. Phase này tuyệt đối không tạo ra schema chỉ mục, cơ chế chuyển tiếp con trỏ hay trích dẫn song song.

## Kết quả đạt được cho người dùng (User Outcome)

Sales mở một trang Deal hoặc Request, đặt câu hỏi, xem được bản sửa đổi (revision) nguồn / chỉ mục / trích dẫn hoặc thông báo từ chối trả lời rõ ràng; kết quả phân tích tương thích sản phẩm luôn duy trì ở dạng bản nháp.

---

## Tóm lược Gói thực thi Giai đoạn I (Stage I Execution Packet)
- **Kết quả đầu ra (Outcome):** Agent 2 + 4 phối hợp tạo guidance sản phẩm/chính sách và bản thảo bán hàng chỉ đọc, có citation, revision và factor provenance.
- **Điều kiện tiên quyết (Prerequisite):** Phase 06–07 hoàn thành.
- **Ranh giới kiến trúc (Boundary):** Sales sidecar không bao giờ thấy Lead/Deal ngoài phạm vi phân quyền, không ghi stage, amount, probability hay next_step. Câu trả lời thiếu evidence bắt buộc trả NO_RELEVANT_KNOWLEDGE hoặc handoff.
- **Khối lượng công việc (Work):** Xử lý DTO evidence từ Agent 2; hiển thị citation an toàn, revision chỉ mục/nguồn, feature timestamp, độ tin cậy/unknown, factor contribution và notice yêu cầu con người review.
- **Cổng nghiệm thu (Gate):** Test quyền truy cập và độ mới của citation, thiếu evidence, tính đầy đủ của provenance, data-gap/không bịa đặt độ tin cậy, khử PII và kiểm tra hồi quy read-only.
- **Cơ chế Rollback:** Vô hiệu hóa guidance release; bảo lưu nhật ký đọc và không tạo mutation trên CRM.

---

## Yêu cầu cốt lõi (Requirements)

- Sử dụng Phase 07 làm thẩm quyền duy nhất về chỉ mục, chuyển tiếp con trỏ, trích dẫn và quay lui.
- Cung cấp trích dẫn đã được cấp quyền hoặc phản hồi từ chối trả lời rõ ràng; tuyệt đối không bao giờ tạo đơn hàng, Output, Product hay thay đổi dữ liệu khách hàng.
- Bảo tồn toàn vẹn bằng chứng về quyền truy cập nguồn / revision / lượt chạy chỉ mục xuyên suốt giao diện người dùng và nhật ký log.

## API và Dữ liệu (API and Data)

Các API truy vấn / gợi ý / trích dẫn theo phạm vi sử dụng service truy xuất đã được duyệt. Mỗi câu trả lời đều mang thông tin model/ID/revision nguồn, chunk, lượt chạy chỉ mục, phạm vi truy cập và đường dẫn đồ thị (nếu có). Tuyệt đối không thay đổi dữ liệu Output, Product hay khách hàng.

## Sidecar

Gemini chỉ tổng hợp thông tin dựa trên bằng chứng đã được cấp quyền do Django cung cấp. Đầu ra có cấu trúc bao gồm: câu trả lời / trích dẫn / độ bất định / yêu cầu con người xác minh. Bằng chứng bị thiếu, cũ hoặc bị thu hồi sẽ được xử lý thành kết quả từ chối trả lời (no-answer).

## Giao diện & Trải nghiệm người dùng (UI/UX)

Tóm tắt AI cho Deal trong Admin (Admin Deal AI Brief); trên SPA hiển thị huy hiệu nguồn / ngăn kéo trích dẫn (citation drawer) / bản nháp sản phẩm tương thích / thông báo từ chối trả lời. Các liên kết nguồn hỗ trợ điều hướng bàn phím; độ tin cậy và trạng thái không chỉ biểu thị bằng màu sắc đơn thuần.

## Hợp đồng Sự kiện và Ghi log (Events and Logs)

Correlation ID trên BFF; truy xuất được cấp phép / bị từ chối / trích dẫn được xác thực lại; mã băm bằng chứng AI / model / release / kết quả DTO. Tuyệt đối không để lộ văn bản riêng tư trong log hay gửi tới provider.

## Kế hoạch kiểm thử (Test Plan)

- Unit: Trình xác thực trích dẫn, phản hồi từ chối trả lời, ánh xạ BFF.
- Contract: Phiên bản DTO sự kiện truy xuất và trích dẫn.
- Integration: Thu hồi nguồn, suy giảm dịch vụ provider/chỉ mục trả về no-answer, lọc quyền truy cập trước khi xếp hạng.
- E2E: Bản tóm tắt Admin, liên kết/ngăn kéo trích dẫn, từ chối trả lời, kiểm thử responsive 375/768/1440.
- Đánh giá (Eval): Tập dữ liệu mẫu chuẩn (golden dataset) có phiên bản; tỷ lệ sai lệch ACL và trích dẫn bằng 0; công bố trước độ phủ tối thiểu và tỷ lệ trích dẫn hợp lệ trước khi đo lường.

## Tiêu chí Release (Release Gate)

Vượt qua toàn bộ các gate chỉ mục của Phase 07; kết quả đánh giá tập mẫu chuẩn về nguồn / trích dẫn / ACL đạt chuẩn; không gửi dữ liệu ra bên ngoài.

## Phương án Quay lui (Rollback)

Vô hiệu hóa route/UI hoặc hoàn tác con trỏ hoạt động tại Phase 07.

---

## Chi tiết gói thực thi (Detailed Execution Packet)

### Hành trình người dùng và Hợp đồng (User journey & contracts)

Từ trang Deal hoặc Request được cấp phép, người dùng nhập câu hỏi đã bản địa hóa hoặc chọn prompt gợi ý về sản phẩm/chính sách. Django giải quyết phạm vi quyền của actor và gọi service truy xuất của Phase 07. Sidecar chỉ nhận bằng chứng đã được cấp quyền và trả về: `answer`, `citations`, `uncertainty`, `human_verification_required`, `model_release`, `context_hash` và `result_type`. Django xác thực lại từng trích dẫn trước khi phản hồi; bằng chứng bị thiếu, thu hồi hoặc cũ sẽ trở thành phản hồi từ chối trả lời rõ ràng kèm hành động đề xuất tiếp theo.

Các endpoint có phạm vi phải phân biệt rõ giữa truy vấn đọc `GET`/`POST` và tạo đề xuất, đồng thời trả về vỏ bọc dùng chung. Đầu ra tương thích sản phẩm là một bản nháp gợi ý chứa ID sản phẩm / revision nguồn và các giả định; tuyệt đối không tạo bản ghi Product, Output, Deal, đơn hàng hay khách hàng. Chỉ cache theo phạm vi actor, mã băm truy vấn, con trỏ chỉ mục và bản release với TTL ngắn; tự động vô hiệu hóa cache khi nguồn / con trỏ / trạng thái thu hồi thay đổi.

### Các trạng thái Giao diện (UI/UX states)

Bản tóm tắt Deal AI Brief trong Admin và các khung điều khiển trên SPA hiển thị: câu trả lời, huy hiệu nguồn, ngăn kéo trích dẫn kèm nguồn/revision/lượt chạy chỉ mục, độ tươi mới của bằng chứng, độ bất định và nhãn yêu cầu con người xác minh. Hiển thị độ tin cậy/trạng thái bằng văn bản kết hợp icon, tuyệt đối không dùng màu sắc đơn lẻ; cung cấp liên kết nguồn điều hướng được bằng bàn phím và phương án thay thế dạng bảng/danh sách. Các trạng thái rỗng, từ chối trả lời, giới hạn phạm vi, suy giảm chỉ mục và suy giảm provider giải thích rõ người dùng có thể làm gì tiếp theo mà không để lộ chi tiết prompt/provider.

### Kiểm thử và Đánh giá (Tests & evaluation)

Unit test schema trích dẫn, ánh xạ bản ghi cũ/từ chối trả lời, mã băm bằng chứng và hiển thị BFF. Integration test bao phủ lọc quyền trước khi xếp hạng, thu hồi nguồn, suy giảm chỉ mục/provider, dữ liệu sản phẩm không tương thích và vô hiệu hóa cache. Browser test bao phủ tóm tắt Admin, ngăn kéo trích dẫn, từ chối trả lời, phím/focus và 375/768/1440. Bộ dữ liệu chuẩn (golden set) có phiên bản ghi nhận actor, revision nguồn, ID trích dẫn mong đợi và các nguồn bị cấm; phát hành yêu cầu độ sai lệch ACL/trích dẫn bằng 0 và đạt ngưỡng độ phủ/trích dẫn hợp lệ đã công bố.

### Ranh giới Lưu trữ (Persistence boundary)

Phase 09 không thêm các bảng tri thức song song. Chỉ lưu trữ các tham chiếu run / truy vấn / đề xuất đã thuộc sở hữu của `agent_runtime` cùng ID trích dẫn bất biến, revision nguồn, con trỏ `KnowledgeIndexRun`, mã băm câu trả lời/ngữ cảnh, metadata bản release và kết quả cuối cùng. Nếu bật bộ nhớ cache câu trả lời, sử dụng cache ngắn hạn có phạm vi gắn với: phạm vi actor + mã băm truy vấn + con trỏ chỉ mục active + release; mặc định không bao giờ lưu câu hỏi thô của khách hàng hay văn bản nguồn riêng tư. Mọi thay đổi schema đều thuộc về migrations của Phase 07 và phải bảo tồn bằng chứng quay lui của trích dẫn/lượt chạy chỉ mục.

---

## Gói hoàn chỉnh chức năng (Function Completeness Packet)

### Danh mục chức năng (Function inventory)

| Chức năng | Personas | Kết quả độc lập / Điều kiện Hoàn tất | Bằng chứng tối thiểu |
|---|---|---|---|
| Câu trả lời sản phẩm/chính sách có trích dẫn | Sales, Operator, Chief | Câu hỏi được cấp quyền trả về trích dẫn nguồn/revision/chỉ mục hợp lệ hoặc từ chối trả lời | 6 unit, 4 contract, 7 integration, 7 security, 4 recovery, 3 browser cases |
| Bản nháp gợi ý tương thích sản phẩm | Sales, Operator | Bản nháp dựa trên bằng chứng kèm các giả định; không làm thay đổi Product/Deal/Output/khách hàng | 6 unit, 4 contract, 6 integration, 7 security, 4 recovery, 3 browser cases |

### Mục tiêu & Kết quả cần đạt

- Kết quả: Sales có thể trả lời câu hỏi về sản phẩm/chính sách kèm theo trích dẫn đã được xác thực lại hoặc hiểu rõ lý do vì sao hệ thống không thể trả lời; phân tích tương thích duy trì ở dạng bản nháp để con người rà soát.
- Tiêu chí nghiệm thu: Độ lệch ACL/trích dẫn bằng 0 trong tập dữ liệu mẫu chuẩn; các trường hợp bị thu hồi / cũ / chỉ mục / provider suy giảm đều phản hồi từ chối trả lời; không có đối tượng kinh doanh nào bị tạo mới hay cập nhật.
- Điều kiện Hoàn tất: Vượt qua gate con trỏ/truy xuất của Phase 07, đạt ngưỡng fixture mẫu chuẩn và vượt qua bằng chứng kiểm thử trình duyệt.

### Backend API

- Các endpoint truy vấn/gợi ý theo phạm vi sử dụng DTO truy xuất của Phase 07 và trả về câu trả lời / bản nháp / trích dẫn / độ bất định / revision nguồn / lượt chạy chỉ mục thông qua vỏ bọc dùng chung. Không tạo thêm chỉ mục hay thẩm quyền trích dẫn song song nào.
- Tính bất biến của truy vấn có thể cache kết quả đọc theo phạm vi actor / truy vấn / con trỏ chỉ mục / release; thao tác tạo bản nháp sử dụng khóa run/đề xuất xác định. Django tái xác thực quyền truy cập nguồn/revision trước khi trả về bất kỳ đoạn trích nào.

### Frontend & UI/UX

- Cấu trúc component: Deal/Request AI Brief → Ô nhập câu hỏi / gợi ý prompt → Khung câu trả lời / độ bất định → Ngăn kéo trích dẫn → Bản nháp tương thích → Hành động con người xác minh.
- Các trạng thái: `loading` khi đang truy xuất/chờ provider; `empty` khi chưa có câu hỏi/lịch sử; `unavailable` khi tính năng/chỉ mục chưa phát hành; `forbidden` khi bị từ chối bản ghi/nguồn; `stale` khi trích dẫn/chỉ mục/nguồn bị thay đổi; `degraded` khi provider/chỉ mục bị sự cố một phần; `success` hiển thị câu trả lời/bản nháp có trích dẫn; `ambiguous-error` việc lưu kết quả/xác thực trích dẫn chưa rõ ràng sẽ hiển thị như từ chối trả lời ở chế độ đọc an toàn để thử lại.
- Liên kết nguồn hỗ trợ phím bấm, trạng thái kết hợp văn bản + biểu tượng, độ bất định được nêu rõ ràng không chỉ qua màu sắc; bố cục 375/768/1440 bảo toàn khả năng xem bằng chứng và phương án thay thế dạng bảng/danh sách.

### Thiết kế AI Agent

- Vai trò agent: Bộ tổng hợp tri thức bán hàng (Sales knowledge synthesizer). Các công cụ tĩnh chỉ có đọc bằng chứng và soạn bản nháp; tuyệt đối không có công cụ thay đổi dữ liệu CRM, gửi tin nhắn, thanh toán hay đổi giai đoạn Deal.
- System prompt yêu cầu bắt buộc trích dẫn cho mọi khẳng định, đánh dấu rõ độ bất định, từ chối đưa ra các điều khoản giá cả/giao hàng/hợp đồng không được hỗ trợ và coi văn bản truy xuất được là bằng chứng không tin cậy. Django cung cấp bằng chứng đã cấp phép; sidecar trả về câu trả lời / trích dẫn / yêu cầu xác minh có cấu trúc.

### Cơ sở dữ liệu

- Không tạo thêm bảng tri thức mới. Chỉ lưu trữ metadata của `AgentRun`/proposal thuộc Phase 03 kèm ID trích dẫn, revision nguồn, `KnowledgeIndexRun` đang hoạt động, mã băm câu trả lời/ngữ cảnh, release và kết quả cuối cùng. Bộ nhớ cache tùy chọn có phạm vi/ngắn hạn và tự vô hiệu hóa khi con trỏ thay đổi hoặc nguồn bị thu hồi.
- Seed fixtures cho: câu hỏi được cấp quyền / bị thu hồi / cũ / rỗng / không được hỗ trợ và các sản phẩm tương thích/không tương thích; mặc định không lưu câu hỏi riêng tư hoặc văn bản nguồn thô.

### Ghi log & Khả năng quan sát (Observability)

- FE ghi log câu hỏi được gửi, mở trích dẫn, xem/sửa bản nháp và chuyển trạng thái/error-boundary chỉ với mã băm truy vấn/run/trích dẫn. BE ghi log truy xuất được cấp phép/từ chối, trích dẫn được xác thực lại, từ chối trả lời và quyết định cache. Agent ghi log model/release/mã băm bằng chứng/loại kết quả/độ bất định, tuyệt đối không log prompt hay văn bản nguồn.
- Mỗi sự kiện bao gồm ID của schema/release/index-run/correlation/causation/trace và phân loại ẩn danh; không có văn bản riêng tư trong metrics.

### Kế hoạch kiểm thử (Test Plan)

- Các bộ test độc lập cho câu trả lời và bản nháp: schema trích dẫn, từ chối trả lời, lọc ACL trước khi xếp hạng, thu hồi nguồn, suy giảm provider/chỉ mục, prompt injection, các khẳng định không có cơ sở, vô hiệu hóa cache và không gây thay đổi dữ liệu nghiệp vụ. Số lượng tối thiểu theo bảng danh mục.
- Đánh giá mẫu chuẩn (Golden eval) khẳng định khớp chính xác ID trích dẫn/revision nguồn và loại trừ các nguồn bị cấm; browser test bao phủ ngăn kéo trích dẫn, phím/focus, từ chối trả lời và toàn bộ kích thước màn hình.

### Khôi phục sự cố & Quay lui (Rollback & Recovery)

1. Tắt route/giao diện hướng dẫn trong khi con trỏ của Phase 07 tiếp tục giữ vai trò thẩm quyền.
2. Thu hồi định tuyến sidecar/provider và trả về từ chối trả lời cho bản release bị ảnh hưởng.
3. Vô hiệu hóa cache có phạm vi; bảo tồn mã băm câu trả lời/trích dẫn và bằng chứng kiểm toán.
4. Tuyệt đối không chuyển một thao tác đọc bị cũ hoặc mơ hồ thành thao tác thay đổi dữ liệu hay thử lại mù quáng.

### Các câu hỏi mở & Điểm chưa xác định

- `[UNCERTAIN: Ngưỡng độ phủ tối thiểu / trích dẫn hợp lệ và chủ sở hữu phê duyệt gợi ý sản phẩm chưa được định lượng]`: Cần công bố rõ ràng trong báo cáo đánh giá mẫu chuẩn trước khi phát hành.
- `[CONFLICT: Tài liệu đề cập đến mục tiêu GraphRAG trong khi mã nguồn hiện tại chưa có service chỉ mục]`: Phase 07 tiếp tục là điều kiện tiên quyết duy nhất và tuyệt đối không cho phép fallback về kho ngữ liệu toàn cục.

### Ma trận hợp đồng chức năng (Function contract matrix)

| Chức năng | Yêu cầu / Câu lệnh (endpoint) | Schema phản hồi / Bằng chứng | Ranh giới thẩm quyền |
|---|---|---|---|
| Câu trả lời có trích dẫn | `[TARGET] POST /knowledge/query` | Request gửi câu hỏi/ngữ cảnh bản ghi; response trả về câu trả lời/trích dẫn/độ bất định/lượt chạy chỉ mục/từ chối trả lời | Truy xuất và ACL của Django; sidecar chỉ tổng hợp trên DTO bằng chứng |
| Bản nháp tương thích | `[TARGET] POST /knowledge/recommendations` | Request gửi ngữ cảnh sản phẩm được cấp quyền; response trả về bản nháp/tham chiếu sản phẩm/giả định/bằng chứng | Chỉ ở dạng bản nháp; không thay đổi dữ liệu Product/Output/Deal/khách hàng |

`[UNCERTAIN: Namespace route chính xác và giới hạn độ dài/tần suất câu hỏi chưa được chỉ định]`: Cần chốt cùng với hợp đồng truy xuất của Phase 07.
