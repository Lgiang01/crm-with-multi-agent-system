---
phase: 12
title: "Phân tích Dữ liệu Điều hành có Phạm vi (Scoped Executive Analytics)"
status: pending
priority: P2
effort: "5-8d"
dependencies: [5, 6]
personas: [chief, administrator]
release_gate: "các fixture tổng hợp trong danh sách cho phép khớp chính xác 100% và không tồn tại đường dẫn xuất dòng/ghi/truy vấn thô"
---

# Phase 12: Phân tích Dữ liệu Điều hành có Phạm vi (Scoped Executive Analytics)

## Tổng quan (Overview)

Cung cấp khả năng phân tích dữ liệu chỉ ở mức tổng hợp (aggregate-only) bằng ngôn ngữ tự nhiên với các kế hoạch truy vấn (query plans) đã được xác thực, phạm vi do máy chủ suy luận, mốc thời gian dữ liệu và trạng thái từ chối trả lời (no-answer). Tuyệt đối không cho phép xuất dữ liệu chi tiết từng dòng (row export) hay thực hiện bất kỳ thao tác ghi nghiệp vụ nào.

## Kết quả đạt được cho người dùng (User Outcome)

Chief, Superoperator hoặc Superuser được cấp quyền đặt câu hỏi tổng hợp đã được duyệt và nhận về kết quả dạng chỉ số (metric) / bảng (table) / biểu đồ (chart) kèm phương án thay thế dạng bảng dễ tiếp cận, hiển thị rõ phạm vi, nguồn dữ liệu và thời điểm làm mới. "Executive" chỉ là một nhãn định danh persona, không tự cấp thêm bất kỳ quyền hạn runtime nào.

## Yêu cầu cốt lõi (Requirements)

- Các vai trò ban đầu được phép sử dụng là các nhóm hiện có: `chiefs`, `superoperators` và `superuser`; không tạo thêm nhóm Executive mới trong phase này.
- Giới thiệu một bộ phân giải phạm vi phân tích dữ liệu chuyên biệt (dedicated analytics scope resolver); tuyệt đối không nhận `?department=`, phòng ban trong session hay phòng ban trong body làm dữ liệu đầu vào phân quyền. Bộ phân giải sẽ suy luận tập hợp phòng ban được phép từ tư cách thành viên nhóm-phòng ban của actor đã xác thực và chính sách quyền toàn cục tường minh. Phòng ban được yêu cầu chỉ là một ứng viên bộ lọc (filter candidate) và sẽ bị từ chối nếu không thuộc tập hợp đã phân giải; phạm vi toàn cục chỉ cho phép khi có quyền Superoperator/Superuser rõ ràng.
- Mọi route đều phải suy luận lại phạm vi thông qua bộ phân giải này tại thời điểm nhận request.
- LLM chỉ trả về kế hoạch truy vấn (query plan); Django tự xác thực và thực thi kế hoạch tổng hợp nằm trong danh mục cho phép (allowlist).
- Tuyệt đối không cho phép chạy SQL thô, ORM có thể thực thi, chỉ định phạm vi phòng ban tùy tiện hay xuất dữ liệu mức độ dòng.
- Mức dung sai sai lệch số liệu so với báo cáo fixture bằng 0.

## API và Cơ sở dữ liệu (API and Database)

| Route | Kết quả |
| --- | --- |
| `POST /analytics/query-plans` | Đề xuất kế hoạch truy vấn đã xác thực |
| `POST /analytics/query` | Kết quả tổng hợp có phạm vi |
| `POST /analytics/saved-queries` | Chỉ lưu metadata thuộc sở hữu người dùng |

Sử dụng các proxy model của analytics hiện có làm điểm kết nối nguồn. Lưu trữ mã băm truy vấn, kế hoạch đã xác thực, phạm vi actor, mốc thời gian dữ liệu, metadata phản hồi/release; mặc định không lưu câu hỏi nhạy cảm thô. Cache có phạm vi, ngắn hạn và có thể vô hiệu hóa được.

## Sidecar

Gemini chuyển câu hỏi thành DTO `AnalyticsQueryPlan`; tuyệt đối không bao giờ thực thi truy vấn cơ sở dữ liệu. Câu hỏi không được hỗ trợ sẽ tạo ra yêu cầu làm rõ hoặc từ chối trả lời (no-answer).

## Giao diện & Trải nghiệm người dùng (UI/UX)

Không gian làm việc Executive trên SPA: ô nhập câu hỏi, các gợi ý, huy hiệu phạm vi/kỳ báo cáo, giải thích kế hoạch, chỉ số/bảng/biểu đồ kèm phương án thay thế dạng bảng cho người khuyết tật, các trạng thái: từ chối trả lời / giới hạn phạm vi / dữ liệu cũ (stale-data).

## Hợp đồng Sự kiện và Ghi log (Events and Logs)

- **BFF / UI:** Câu hỏi / kế hoạch / kết quả / từ chối chỉ là dữ liệu đo lường đọc/xem có gắn correlation ID.
- **Django Analytics Executor:** Là bên sở hữu giao dịch duy nhất đối với các sự kiện: kế hoạch đã xác thực, kết quả tổng hợp, vô hiệu hóa cache và audit/outbox; kết quả phân giải phạm vi và mốc thời gian dữ liệu được ghi nhận đầy đủ.
- **Sidecar:** Chỉ trả về các quan sát schema/model/làm rõ/từ chối trả lời không có thẩm quyền; không thể ghi trạng thái audit, cache hay outbox của analytics.

## Kế hoạch kiểm thử (Test Plan)

- Unit: Cụm từ / kỳ báo cáo / danh sách cho phép / trạng thái bảng biểu đồ.
- Contract: Phiên bản DTO và sự kiện cho kế hoạch và kết quả.
- Integration: Từ chối phạm vi, trường lạ, chặn SQL thô/ORM/xuất dòng, cache cũ, vô hiệu hóa cache, sự cố sidecar/Django trả về no-answer.
- Security: Giả mạo actor trên BFF / không khớp phạm vi token, từ chối người không phải chief/superoperator/superuser, từ chối phòng ban tùy tiện trong session/query/body, từ chối phòng ban ngoài phạm vi thành viên và từ chối quyền toàn cục không hợp lệ.
- E2E: Câu hỏi → kế hoạch → kết quả/từ chối trả lời, phương án thay thế bằng phím/bảng cho biểu đồ, kiểm thử responsive 375/768/1440.

## Tiêu chí Release (Release Gate)

Báo cáo fixture có phiên bản và tập dữ liệu seed khớp chính xác 100% với các giá trị kỳ vọng; chỉ tổng hợp số liệu, tuyệt đối không xuất ra ngoài hay ghi dữ liệu.

## Phương án Quay lui (Rollback)

Vô hiệu hóa route/UI và hủy bỏ cache có phạm vi; cơ sở dữ liệu CRM giữ nguyên không đổi.

---

## Chi tiết gói thực thi (Detailed Execution Packet)

### Kế hoạch Truy vấn trong Danh sách Cho phép (Allowlisted query plan)

Định nghĩa một registry các chỉ số tổng hợp có phiên bản dựa trên các điểm kết nối proxy/admin của analytics hiện có: số lượng Deal / Request / Lead có phạm vi, số lượng/giá trị phễu giai đoạn, tổng các khoản Payment đã nhận theo loại tiền tệ/khoảng thời gian, tóm tắt nguồn lead và tỷ lệ chuyển đổi, lý do đóng deal và số lượng Task quá hạn/đang hoạt động ở những nơi ngữ nghĩa nguồn đã rõ ràng. Mỗi chỉ số phải khai báo rõ ràng queryset nguồn, các chiều/bộ lọc được phép, múi giờ, hành vi tiền tệ, quy tắc xử lý mẫu số rỗng/bằng 0 và quyền hạn bắt buộc.

Sidecar phân tích ngôn ngữ tự nhiên thành một `AnalyticsQueryPlan` bị giới hạn nghiêm ngặt (chỉ số, kỳ báo cáo, các chiều, ứng viên bộ lọc, tùy chọn biểu đồ/bảng). Django từ chối các chỉ số/trường lạ, SQL/ORM có thể thực thi, xuất dòng dữ liệu, `department_id` tùy tiện, quy đổi tiền tệ không hỗ trợ và các mốc ngày mơ hồ. Bộ phân giải phạm vi chạy trên từng request; phòng ban được yêu cầu chỉ là ứng viên bộ lọc nằm trong tập hợp đã phân giải của actor, và phạm vi toàn cục yêu cầu quyền Superoperator/Superuser rõ ràng.

### Thực thi và Phản hồi (Execution & response)

`POST /analytics/query-plans` thực hiện xác thực/xem trước kế hoạch; `POST /analytics/query` chỉ thực thi các chỉ số trong danh sách cho phép đã xác thực; `POST /analytics/saved-queries` lưu trữ metadata thuộc sở hữu của người dùng, mặc định không lưu câu hỏi nhạy cảm thô. Kết quả bao gồm định nghĩa chỉ số, nhãn phạm vi, mốc thời gian dữ liệu, phiên bản nguồn/báo cáo, mã tiền tệ/thời điểm áp dụng và phương án thay thế dạng bảng. Khóa cache ngắn hạn bao gồm: actor, phạm vi, mã băm truy vấn, bản release và revision vô hiệu hóa.

### Giao diện và Kiểm thử (UI & tests)

Không gian làm việc trên SPA cung cấp ô nhập câu hỏi, các gợi ý đã duyệt, các huy hiệu kỳ báo cáo/phạm vi, giải thích kế hoạch, phương án thay thế chỉ số/bảng/biểu đồ, các trạng thái dữ liệu cũ / từ chối trả lời / giới hạn phạm vi và nhãn hỗ trợ tiếp cận. Sử dụng ngữ nghĩa tính toán analytics hiện có (bao gồm ngày áp dụng tỷ giá tiền tệ) làm fixtures; không hiển thị các giá trị mẫu tự bịa. Kiểm thử việc giả mạo vai trò/phòng ban/session/body, trường lạ, SQL/ORM thô, xuất dòng, mẫu số bằng 0, ranh giới múi giờ/tiền tệ, vô hiệu hóa cache, provider gặp sự cố và đối chiếu khớp chính xác tổng số báo cáo fixture. Browser test bao phủ phương án thay thế bảng bằng bàn phím và 375/768/1440.

---

## Gói hoàn chỉnh chức năng (Function Completeness Packet)

### Danh mục chức năng (Function inventory)

| Chức năng | Personas | Kết quả độc lập / Điều kiện Hoàn tất | Bằng chứng tối thiểu |
|---|---|---|---|
| Kế hoạch truy vấn ngôn ngữ tự nhiên | Chief, Administrator | Câu hỏi ánh xạ thành kế hoạch tổng hợp trong danh sách cho phép hoặc yêu cầu làm rõ/từ chối trả lời | 6 unit, 4 contract, 6 integration, 7 security, 4 recovery, 3 browser cases |
| Thực thi tổng hợp có phạm vi | Chief, Administrator | Khớp chính xác tổng số fixture với phạm vi và mốc thời gian do server suy luận | 7 unit, 4 contract, 8 integration, 7 security, 5 recovery, 3 browser cases |
| Metadata truy vấn đã lưu | Chief, Administrator | Định nghĩa lưu trữ không nhạy cảm thuộc sở hữu người dùng có thể liệt kê/xóa trong phạm vi | 5 unit, 3 contract, 6 integration, 6 security, 3 recovery, 3 browser cases |

### Mục tiêu & Kết quả cần đạt

- Kết quả: Chief và Admin được cấp quyền nhận được câu trả lời tổng hợp chính xác kèm phạm vi, định nghĩa chỉ số, tiền tệ/kỳ báo cáo và timestamp dữ liệu; câu hỏi không được hỗ trợ sẽ nhận được thông báo từ chối trả lời hữu ích.
- Tiêu chí nghiệm thu: Không có thao tác xuất dòng / ghi / SQL thô / ORM; phạm vi phòng ban/session/body tùy tiện bị từ chối; mức dung sai sai lệch tổng số fixture bằng 0.
- Điều kiện Hoàn tất: Vượt qua các bài kiểm tra registry truy vấn, bộ phân giải phạm vi, vô hiệu hóa cache và phương án thay thế bảng/biểu đồ trên trình duyệt.

### Backend API

- `POST /analytics/query-plans` trả về kế hoạch đã xác thực/yêu cầu làm rõ; `POST /analytics/query` chỉ thực thi kế hoạch đó; `POST /analytics/saved-queries` lưu metadata của người dùng. Tất cả đều sử dụng vỏ bọc dùng chung và tính bất biến khi lặp lại cho các thao tác ghi.
- Mỗi request suy luận phạm vi từ quyền actor / nhóm / phòng ban hiện tại; phòng ban yêu cầu chỉ là ứng viên bộ lọc. Bộ thực thi chỉ chấp nhận ID chỉ số/bộ lọc từ registry tĩnh, không nhận SQL/ORM hay biểu thức thực thi. Khóa cache bao gồm: actor / phạm vi / mã băm truy vấn / release / revision vô hiệu hóa.

### Frontend & UI/UX

- Cấu trúc component: Hộp câu hỏi Executive → Các thẻ gợi ý → Bộ lọc phạm vi/kỳ báo cáo → Giải thích kế hoạch → Chỉ số/bảng/biểu đồ → Mốc thời gian dữ liệu / nguồn → Trạng thái truy vấn đã lưu.
- Các trạng thái: `loading` kế hoạch/truy vấn; `empty` không có truy vấn/kết quả; `unavailable` chỉ số/release không hỗ trợ; `forbidden` bị từ chối vai trò/phạm vi; `stale` cache/timestamp dữ liệu không hợp lệ; `degraded` sự cố provider/nguồn analytics; `success` kết quả tổng hợp chính xác; `ambiguous-error` trạng thái thực thi/cache chưa rõ ràng kèm khả năng tải lại an toàn ở chế độ đọc.
- Biểu đồ luôn có phương án thay thế dạng bảng cho người khuyết tật, định dạng số/tiền tệ theo bản địa hóa, nhãn / công thức / phạm vi / timestamp rõ ràng; yêu cầu chuẩn phím, focus, ARIA và responsive 375/768/1440.

### Thiết kế AI Agent

- Vai trò agent: Chỉ là bộ lập kế hoạch truy vấn phân tích (analytics query planner). Registry công cụ chỉ có metadata schema / sinh kế hoạch trong danh sách cho phép; tuyệt đối không có công cụ truy vấn DB, SQL thô, ORM, xuất dữ liệu hay ghi dữ liệu.
- Prompt yêu cầu làm rõ khi kỳ báo cáo/chỉ số bị mơ hồ, không bao giờ nhận thẩm quyền từ văn bản người dùng và trả về no-answer cho dữ liệu không được hỗ trợ. Django tự xác thực và thực thi; công tắc ngắt khẩn cấp tắt bộ lập kế hoạch trong khi các báo cáo hiện có vẫn hoạt động bình thường.

### Cơ sở dữ liệu

- Tái sử dụng các proxy model của analytics / báo cáo nguồn; chỉ thêm các trường metadata truy vấn / cache / kiểm toán kèm actor / phạm vi / mã băm truy vấn / release / timestamp dữ liệu với TTL ngắn. Mặc định không lưu câu hỏi nhạy cảm thô và không tạo bảng dữ liệu sự thật trùng lặp.
- Seed fixtures cho: doanh thu chính xác, phễu, nguồn lead, chuyển đổi, lý do đóng, tiền tệ/tỷ giá/ranh giới ngày, mẫu số bằng 0, nhiều phòng ban/session và các ca cache cũ.

### Ghi log & Khả năng quan sát (Observability)

- FE ghi log câu hỏi/kế hoạch/kết quả/lưu/lọc/trạng thái/error-boundary với mã băm truy vấn, không log câu hỏi thô. BE sở hữu các sự kiện xác thực kế hoạch, phạm vi, thực thi, cache và audit. Agent ghi log model planner / release / mã băm kế hoạch / yêu cầu làm rõ, tuyệt đối không log các dòng CRM.
- Bao gồm các ID event / schema / release / correlation / causation / trace, mã băm phạm vi, mốc thời gian dữ liệu và phân loại ẩn danh.

### Kế hoạch kiểm thử (Test Plan)

- Các bộ test độc lập bao phủ danh sách cho phép, trường lạ, bộ phân giải phạm vi, giả mạo phòng ban/session/body, chèn mã SQL/ORM, xuất dòng dữ liệu, tính toán tiền tệ/múi giờ chính xác, vô hiệu hóa cache, provider gặp sự cố và quyền sở hữu truy vấn đã lưu. Số lượng tối thiểu theo bảng danh mục.
- Browser test khẳng định phương án thay thế dạng bảng và không hiển thị số liệu tổng hợp toàn cục trái phép; kiểm thử khôi phục chứng minh không gây thay đổi dữ liệu hay làm hỏng cache sau khi bị timeout.

### Khôi phục sự cố & Quay lui (Rollback & Recovery)

1. Tắt các route lập kế hoạch/thực thi truy vấn và provider của planner.
2. Vô hiệu hóa cache phân tích có phạm vi và giữ lại metadata kiểm toán/truy vấn.
3. Tiếp tục duy trì các báo cáo Admin hiện có; không cần quay lui CRM hay xóa dữ liệu.
4. Đối soát bất kỳ cache/kết quả mơ hồ nào về trạng thái từ chối trả lời, tuyệt đối không chạy lại truy vấn như một thao tác thay đổi dữ liệu.

### Các câu hỏi mở & Điểm chưa xác định

- `[UNCERTAIN: Quyền sở hữu KPI của Executive, mẫu số tỷ lệ thắng/khoảng thời gian và quyền toàn cục chéo phòng ban chưa được định nghĩa đầy đủ]`: Bắt buộc có quyết định từ chủ sở hữu sản phẩm trước khi bổ sung các chỉ số đó.
- `[CONFLICT: Giao diện Admin analytics hiện tại cho phép một số bộ lọc phòng ban/session trong khi TARGET yêu cầu một bộ phân giải chuyên biệt]`: Bảo tồn hành vi báo cáo hiện tại cho đến khi bộ phân giải mới có đầy đủ bằng chứng tương đương và bảo mật.

### Ma trận hợp đồng chức năng (Function contract matrix)

| Chức năng | Yêu cầu / Câu lệnh (endpoint) | Schema phản hồi / Bằng chứng | Ranh giới thẩm quyền |
|---|---|---|---|
| Kế hoạch truy vấn | `POST /analytics/query-plans` | Câu hỏi/bộ lọc → kế hoạch trong danh sách cho phép / làm rõ / no-answer | Sidecar chỉ lập kế hoạch; Django xác thực registry và phạm vi |
| Thực thi tổng hợp | `POST /analytics/query` | Kế hoạch đã xác thực + idempotency → chỉ số / bảng / biểu đồ / timestamp | Django thực thi tổng hợp có phạm vi; không xuất dòng / không SQL thô |
| Truy vấn đã lưu | `POST /analytics/saved-queries` | Chỉ số / bộ lọc / nhãn của người dùng → tham chiếu metadata | Metadata chỉ thuộc sở hữu người tạo; mặc định không lưu câu hỏi nhạy cảm thô |

### Tương thích với Báo cáo Analytics Cốt lõi

Danh sách cho phép phải ánh xạ tới các điểm kết nối báo cáo hiện có cho: Tóm tắt Thu nhập (thu nhập đã nhận cộng với các dự phóng Đảm bảo / Xác suất cao / Xác suất thấp đã tài liệu hóa), Phễu Bán hàng, Tóm tắt Nguồn Lead, Tóm tắt Chuyển đổi, Tóm tắt Lý do Đóng và Tóm tắt Requests/Deals. Mọi kết quả phải nêu rõ công thức, mẫu số/khoảng thời gian, phạm vi, loại tiền tệ/ngày áp dụng tỷ giá, mốc thời gian báo cáo và quyền xem chi tiết (drill-down). Kế hoạch chỉ được phép đưa ra một chỉ số khi ngữ nghĩa queryset/báo cáo hiện tại và tổng số fixture của nó đã được biết rõ; nếu không, phải đánh dấu `[UNCERTAIN: Công thức/nguồn chỉ số chưa được xác minh]` và hiển thị `unavailable`, tuyệt đối không tự đưa ra một dự báo mẫu.
