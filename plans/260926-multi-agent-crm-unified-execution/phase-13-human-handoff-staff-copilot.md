---
phase: 13
title: "Bàn giao cho Con người và Trợ lý Nhân viên (Human Handoff and Staff Copilot)"
status: pending
priority: P1
effort: "8-12d"
dependencies: [7, 10]
personas: [operator, sales, chief, administrator, customer_external]
release_gate: "khóa cứng quyền kiểm soát của con người, luồng gửi ra ngoài chỉ ở dạng bản nháp và kiểm toán chuyển đổi trạng thái pass"
---

# Phase 13: Bàn giao cho Con người và Trợ lý Nhân viên (Human Handoff and Staff Copilot)

## Tổng quan (Overview)

Giới thiệu trạng thái kiểm soát của con người (`HUMAN_CONTROL`) có tính bền vững và các bản nháp phản hồi của nhân viên sử dụng ngữ cảnh nội bộ được cấp phép. Các bộ kết nối mạng xã hội công khai tiếp tục bị hoãn; quyền kiểm soát của con người luôn ngăn chặn tuyệt đối việc tự động gửi tin nhắn ra bên ngoài.

## Kết quả đạt được cho người dùng (User Outcome)

Operator và Sales có thể nhận xử lý (claim) một trường hợp, xem lý do / bản tóm tắt / bằng chứng trích dẫn, nhận các bản nháp có thể chỉnh sửa và chủ động bàn giao/kết thúc quyền kiểm soát. Toàn bộ nội dung gửi tới khách hàng đều phải qua sự phê duyệt của nhân viên.

## Yêu cầu cốt lõi (Requirements)

- Trạng thái `HUMAN_CONTROL` loại bỏ hoàn toàn các route công cụ/hành động gửi ra bên ngoài (external-send).
- Thao tác nhận quyền (claim) và giải phóng quyền kiểm soát (release) của bàn giao phải được cấp phép, có tính bất biến lặp lại (idempotent) và được ghi kiểm toán.
- Giao diện bản nháp tuyệt đối không được thiết kế giống như một tin nhắn đã được gửi đi.

## API

| Route | Kết quả |
| --- | --- |
| `POST /handoffs` | Kích hoạt từ chính sách hoặc nhân viên tạo proposal/case |
| `POST /handoffs/{id}/claim` | Tiếp quản quyền xử lý có thẩm quyền |
| `POST /handoffs/{id}/release` | Giải phóng quyền kiểm soát / đóng case một cách rõ ràng |
| `POST /copilot/drafts` | Chỉ tạo bản nháp |
| `POST /copilot/drafts/{id}/send-proposals` | Đề xuất phê duyệt, tuyệt đối không gửi trực tiếp |

## Cơ sở dữ liệu (Database)

`HandoffCase`: Tham chiếu cuộc hội thoại, revision tóm tắt, lý do, người nhận việc/nhóm/trạng thái/kiểm toán. `ReplyDraft`: Revision ngữ cảnh/trích dẫn, mã băm nội dung, người rà soát/trạng thái/release. Khóa duy nhất cho việc nhận chuyển đổi trạng thái và sổ cái thực thi. Model `ChatMessage` hiện có là chat nội bộ kiểu cũ, không phải sổ cái bàn giao.

## Sidecar

Tạo gợi ý bàn giao, tóm tắt hoặc bản nháp phản hồi từ ngữ cảnh được cấp phép. Trong thời gian con người kiểm soát, registry công cụ không chứa bất kỳ công cụ gửi ra bên ngoài nào. Bằng chứng bị thiếu hoặc cũ sẽ tạo ra bản nháp / từ chối trả lời / đề xuất bàn giao.

## Giao diện & Trải nghiệm người dùng (UI/UX)

Hàng đợi quản trị trong Admin phục vụ kiểm toán/khôi phục; trên SPA hiển thị hàng đợi case, tiếp quản/giải phóng, banner kiểm soát liên tục, bản nháp có thể chỉnh sửa và trạng thái phê duyệt. Xác nhận khi nhận/giải phóng quyền; thông báo đổi trạng thái qua `aria-live`; hiển thị trạng thái kiểm soát bằng cả văn bản và icon.

## Hợp đồng Sự kiện và Ghi log (Events and Logs)

Các sự kiện: xem/nhận case bàn giao, thay đổi quyền kiểm soát, tạo/sửa bản nháp, đề xuất gửi; từ chối phân công, chặn gửi ra ngoài, kết thúc thực thi. Đồng bộ correlation chuẩn tắc giữa BFF / Django / sidecar; tuyệt đối không đưa nội dung tin nhắn riêng tư vào metrics.

## Kế hoạch kiểm thử (Test Plan)

- Unit: Máy trạng thái FSM của handoff, loại trừ công cụ đối ngoại, bộ hiển thị phân biệt bản nháp với tin nhắn đã gửi.
- Contract: Phiên bản DTO và sự kiện của handoff và bản nháp.
- Integration: Nhận/giải phóng trái phép hoặc đồng thời, đề xuất gửi/bản nháp trùng lặp, ngữ cảnh cũ, không có dòng gửi ra ngoài nào sau khi tạo bản nháp.
- Security: Giả mạo/phát lại chuyển đổi trạng thái, rò rỉ chéo case, CSRF/origin, can thiệp phê duyệt, giả mạo phạm vi BFF.
- E2E: Tiếp quản → Khóa cứng quyền kiểm soát → Sửa bản nháp → Đề xuất gửi; kiểm thử phím / responsive / a11y.
- Recovery: Sự cố provider vẫn giữ nguyên quyền sở hữu của con người; trạng thái gửi mơ hồ chuyển thành `NEEDS_ATTENTION`.

## Tiêu chí Release (Release Gate)

Bằng chứng kiên quyết không gửi tin ra ngoài trong suốt thời gian con người kiểm soát, xác thực phân quyền và kiểm toán chuyển đổi trạng thái đều vượt qua kiểm thử. Không kích hoạt bất kỳ nhà cung cấp bên ngoài nào.

## Phương án Quay lui (Rollback)

Vô hiệu hóa route bản nháp; bảo tồn quyền sở hữu và kiểm toán của con người; không bao giờ thử lại các tác động đối ngoại một cách tự động.

---

## Chi tiết gói thực thi (Detailed Execution Packet)

### Máy trạng thái Handoff và Thẩm quyền (State machine & authority)

Cài đặt chuỗi trạng thái: `AI_ASSISTED → HANDOFF_PROPOSED → HUMAN_CONTROL → RELEASED/CLOSED` với các bước chuyển nhận quyền/giải phóng nguyên tử, phân quyền theo người nhận việc/nhóm, lý do, revision tóm tắt và kiểm toán chuyển đổi. Trong thời gian `HUMAN_CONTROL`, registry hành động loại bỏ toàn bộ các công cụ gửi ra bên ngoài; việc giải phóng lại cho AI là một hành động có thẩm quyền rõ ràng. Tin nhắn phản hồi tự động tùy chọn (nếu có) phải là một proposal và mục sổ cái riêng biệt trước khi chuyển giao quyền kiểm soát.

### Vòng đời Bản nháp (Draft lifecycle)

Một yêu cầu copilot chỉ nạp ngữ cảnh Deal/Request được cấp phép và các trích dẫn đã được duyệt. Sidecar trả về bản nháp có phiên bản kèm theo bằng chứng, độ bất định, mã băm ngữ cảnh và phân loại ẩn danh. Django lưu trữ mã băm nội dung gốc bất biến cùng các bản sửa đổi có thể chỉnh sửa và trạng thái người rà soát. `send-proposals` chỉ tạo một đề xuất phê duyệt; nó không gọi tới nhà cung cấp mạng xã hội nào. Giao diện bắt buộc phải làm cho Bản nháp (Draft), Đã đề xuất (Proposed) và Đã gửi (Sent) hoàn toàn khác biệt về mặt thị giác và ngữ nghĩa.

### Giao diện và Khôi phục sự cố (UI & recovery)

Hàng đợi Admin hỗ trợ kiểm toán/khôi phục; hàng đợi case trên SPA hiển thị banner kiểm soát của con người liên tục, lý do/tóm tắt/bằng chứng, xác nhận nhận/giải phóng quyền, bản nháp có thể sửa, ngăn kéo nguồn và trạng thái phê duyệt. `aria-live` thông báo thay đổi quyền sở hữu, và trạng thái văn bản + biểu tượng hiển thị rõ ràng không phụ thuộc vào màu sắc. Sự cố provider tiếp tục giữ nguyên quyền sở hữu của con người; sự cố gửi mơ hồ được chuyển thành `NEEDS_ATTENTION` và tuyệt đối không tự động thử lại.

### Kiểm thử (Tests)

Bao phủ các sự kiện provider trùng lặp/không hợp lệ, phạm vi chéo bản ghi, nhận/giải phóng đồng thời, giả mạo chuyển trạng thái, prompt injection cố tình gọi công cụ bên ngoài, trích dẫn cũ, chỉnh sửa bản nháp và không có dòng gửi nào xuất hiện sau khi tạo bản nháp. Browser test bao phủ: tiếp quản → khóa cứng → chỉnh sửa → đề xuất, phím/a11y và các trạng thái responsive.

---

## Gói hoàn chỉnh chức năng (Function Completeness Packet)

### Danh mục chức năng (Function inventory)

| Chức năng | Personas | Kết quả độc lập / Điều kiện Hoàn tất | Bằng chứng tối thiểu |
|---|---|---|---|
| Tạo / nhận / giải phóng Case bàn giao | Operator, Sales, Chief, Administrator | Quyền kiểm soát của con người có tính bền vững, nguyên tử và được kiểm toán | 6 unit, 4 contract, 7 integration, 7 security, 5 recovery, 3 browser cases |
| Tóm tắt / bản nháp phản hồi cho nhân viên | Operator, Sales, Chief | Ngữ cảnh được cấp phép chỉ tạo ra bản nháp có trích dẫn và có thể chỉnh sửa | 6 unit, 4 contract, 6 integration, 7 security, 4 recovery, 3 browser cases |
| Ranh giới đề xuất gửi tin | Người duyệt, Administrator, Khách hàng / Bên ngoài | Đầu ra đối ngoại duy trì ở mức đề xuất/phê duyệt; không gửi trực tiếp khi đang có quyền kiểm soát của con người | 6 unit, 4 contract, 7 integration, 8 security, 5 recovery, 3 browser cases |

### Mục tiêu & Kết quả cần đạt

- Kết quả: Nhân viên có thể nhận xử lý một case, hiểu rõ lý do vì sao được bàn giao, chỉnh sửa bản nháp có trích dẫn và chủ động giải phóng/gửi phê duyệt trong khi quyền kiểm soát của con người ngăn chặn tuyệt đối việc tự động gửi tin ra bên ngoài.
- Tiêu chí nghiệm thu: Nhận/giải phóng đồng thời chỉ có duy nhất một bên chiến thắng; bản nháp không bao giờ hiển thị như đã gửi; registry công cụ gửi ra bên ngoài hoàn toàn vắng mặt trong trạng thái `HUMAN_CONTROL`; sự cố provider mơ hồ trở thành `NEEDS_ATTENTION`.
- Điều kiện Hoàn tất: Kiểm toán chuyển đổi trạng thái, các bài test bảo mật/ẩn danh/phạm vi và quy trình tiếp quản responsive đều vượt qua thành công.

### Backend API

- `POST /handoffs`, `POST /handoffs/{id}/claim`, `POST /handoffs/{id}/release`, `POST /copilot/drafts`, `POST /copilot/drafts/{id}/send-proposals` sử dụng vỏ bọc dùng chung, tính bất biến khi gửi lặp và người nhận việc/phạm vi do server suy luận.
- Nhận/giải phóng quyền thực hiện khóa HandoffCase và phân công/phiên bản hiện tại; bản nháp lưu trữ revision ngữ cảnh/trích dẫn và mã băm nội dung; đề xuất gửi chỉ ghi lại một đề xuất phê duyệt. Không có endpoint nào gọi trực tiếp tới nhà cung cấp bên ngoài.

### Frontend & UI/UX

- Cấu trúc component: Hàng đợi case → Lý do / tóm tắt / bằng chứng → Banner kiểm soát của con người liên tục → Xác nhận nhận/giải phóng quyền → Bản nháp có thể sửa / ngăn kéo nguồn → Trạng thái phê duyệt / kiểm toán.
- Các trạng thái: `loading` case/bản nháp; `empty` không có case được phân công; `unavailable` copilot/provider chưa phát hành; `forbidden` bị từ chối case/bản ghi; `stale` revision ngữ cảnh/phân công bị đổi; `degraded` sự cố provider/outbox; `success` trạng thái kết thúc đã nhận quyền/bản nháp/đề xuất; `ambiguous-error` trạng thái nhận quyền/gửi chưa rõ ràng và tiếp tục do con người sở hữu.
- Làm cho Bản nháp / Đã đề xuất / Đã gửi hoàn toàn khác biệt về mặt thị giác, thông báo thay đổi quyền sở hữu bằng `aria-live`, giữ nguyên focus, dùng văn bản + icon và bố cục 375/768/1440. Tương tác AI là công cụ hỗ trợ chỉnh sửa kèm trích dẫn, tuyệt đối không phải nút bấm tự động gửi.

### Thiết kế AI Agent

- Vai trò agent: Bộ soạn thảo bản tóm tắt / phản hồi nội bộ. Registry công cụ cho phép đọc / trích dẫn / soạn nháp có thẩm quyền; trạng thái `HUMAN_CONTROL` loại bỏ hoàn toàn các công cụ gửi ra bên ngoài và thay đổi dữ liệu.
- Prompt guardrails cấm đưa ra các cam kết không có căn cứ, tuyên bố về giá/hợp đồng, tự suy diễn thẩm quyền và lựa chọn công cụ qua prompt injection. Ngữ cảnh là tài liệu tối thiểu được cấp quyền; checkpoint chỉ phục vụ khôi phục bản nháp; công tắc ngắt khẩn cấp dừng việc sinh nội dung.

### Cơ sở dữ liệu

- Thêm/hiện thực `HandoffCase` và `ReplyDraft` với tham chiếu kênh/cuộc hội thoại, revision tóm tắt/ngữ cảnh, lý do, người nhận việc/nhóm/trạng thái, mã băm nội dung, người rà soát/release và các tham chiếu chuyển đổi/kiểm toán bất biến; khóa duy nhất cho claim và proposal.
- Model `ChatMessage` hiện có tiếp tục là chat nội bộ cũ, không phải sổ cái bàn giao. Seed fixtures cho sự kiện trùng lặp, claim đồng thời, ngữ cảnh cũ, chỉnh sửa bản nháp và lỗi provider.

### Ghi log & Khả năng quan sát (Observability)

- FE ghi log hàng đợi, claim, release, sửa bản nháp, proposal, trạng thái và error boundary kèm mã băm case/bản nháp. BE sở hữu máy trạng thái handoff, phân công, bản nháp và các sự kiện chặn gửi ra ngoài. Agent chỉ ghi log model/release/bằng chứng/kết quả/lý do guardrail.
- Bao gồm các ID event / schema / release / correlation / causation / trace và phân loại ẩn danh; tuyệt đối không ghi nội dung tin nhắn riêng tư hay token provider làm nhãn metrics.

### Kế hoạch kiểm thử (Test Plan)

- Các bộ test độc lập bao phủ FSM, loại trừ công cụ đối ngoại, tranh chấp claim, rò rỉ chéo case, CSRF/origin, can thiệp phê duyệt, prompt injection, ngữ cảnh cũ, không có dòng gửi nào sau bản nháp và khôi phục khi provider bị lỗi mơ hồ. Số lượng tối thiểu theo bảng danh mục.
- Browser test khẳng định khóa cứng trong thời gian con người kiểm soát, bản nháp có thể sửa, focus/a11y và các nhãn kết thúc; chứng minh không có thao tác gửi ra ngoài trên mạng hay sổ cái.

### Khôi phục sự cố & Quay lui (Rollback & Recovery)

1. Tắt các route bản nháp/đề xuất gửi trong khi vẫn bảo tồn phân công và kiểm toán của con người.
2. Thu hồi thông tin xác thực của sidecar/provider; giữ trạng thái con người kiểm soát đang hoạt động cho các case đang mở.
3. Đánh dấu trạng thái gửi đối ngoại chưa rõ ràng là `NEEDS_ATTENTION`; tuyệt đối không tự động gửi lại.
4. Bảo tồn các bản nháp và bước chuyển trạng thái bất biến theo quy định lưu trữ/lưu giữ pháp lý.

### Các câu hỏi mở & Điểm chưa xác định

- `[UNCERTAIN: Hợp đồng kênh công khai/nhà cung cấp và văn bản phản hồi tự động được duyệt chưa được hiện thực]`: Giữ toàn bộ các kết nối bên ngoài ở trạng thái hoãn lại và phải qua sự trung gian của nhân viên.
- `[CONFLICT: ChatMessage tồn tại dưới dạng chat chung nội bộ trong khi TARGET cần định danh cuộc hội thoại/bàn giao]`: Không cải tạo ChatMessage làm sổ cái bàn giao khi chưa có kế hoạch migration cụ thể.

### Ma trận hợp đồng chức năng (Function contract matrix)

| Chức năng | Yêu cầu / Câu lệnh (endpoint) | Schema phản hồi / Bằng chứng | Ranh giới thẩm quyền |
|---|---|---|---|
| Case bàn giao | `POST /handoffs`, `POST /handoffs/{id}/claim|release` | Lý do / revision ngữ cảnh / ý định người nhận việc → trạng thái case / kiểm toán | Django suy luận người nhận việc được cấp quyền; FSM nguyên tử |
| Bản nháp nhân viên | `POST /copilot/drafts` | Ngữ cảnh được cấp quyền / revision trích dẫn → bản nháp có thể sửa / mã băm / độ bất định | Chỉ là bản nháp của sidecar; quyền kiểm soát của con người chặn gửi |
| Đề xuất gửi | `POST /copilot/drafts/{id}/send-proposals` | Revision bản nháp / ý định phê duyệt → ActionProposal | Chỉ là đề xuất phê duyệt; không gọi nhà cung cấp bên ngoài |
