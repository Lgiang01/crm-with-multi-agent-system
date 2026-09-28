---
phase: 10
title: "Hướng dẫn Deal Bán hàng và Đề xuất Phê duyệt (Sales Deal Guidance and Approval Proposals)"
status: pending
priority: P1
effort: "8-12d"
dependencies: [5, 6, 9]
personas: [sales, chief, administrator]
release_gate: "vượt qua bài kiểm tra tính tương đương giai đoạn, bằng chứng và sổ cái phê duyệt thông thường/phê duyệt kép"
---

# Phase 10: Hướng dẫn Deal Bán hàng và Đề xuất Phê duyệt (Sales Deal Guidance and Approval Proposals)

## Tổng quan (Overview)

Cung cấp bản tóm tắt Deal có thể giải thích được, bản nháp bước tiếp theo và đề xuất chuyển giai đoạn (stage proposal) không phải giai đoạn kết thúc. Các thao tác đóng Deal (close) / thắng (won) / thua (lost) bắt buộc phải có sự phê duyệt kép từ cả Trưởng bộ phận (Chief) và Người phụ trách Deal (owner); thao tác thanh toán tiếp tục được xử lý riêng biệt.

## Kết quả đạt được cho người dùng (User Outcome)

Sales xem được hướng dẫn Deal kèm bằng chứng và sự khác biệt (diff) giữa các giai đoạn. Chief và owner chỉ phê duyệt sau khi có bằng chứng từ sổ cái cuối cùng; tuyệt đối không có thành công ảo về thanh toán hay đóng deal.

---

## Tóm lược Gói thực thi Giai đoạn I (Stage I Execution Packet)
- **Kết quả đầu ra (Outcome):** Agent 3/4 có thể lập bản thảo đề xuất Deal trong phạm vi các giai đoạn trung gian không kết thúc; mọi thao tác ghi dữ liệu vào CRM vẫn bắt buộc phải thông qua đánh giá chính sách và phê duyệt của con người.
- **Điều kiện tiên quyết (Prerequisite):** Phase 02–05, 08–09 hoàn thành.
- **Ranh giới kiến trúc (Boundary):** Dữ liệu Deal, stage, actor, evidence nạp vào đều được suy ra trực tiếp từ máy chủ. Won/lost, payment, amount, external send, delete/merge bị cấm hoặc chỉ thuộc phạm vi phê duyệt riêng ngoài packet này.
- **Khối lượng công việc (Work):** Tạo deterministic proposal payload kèm source/factor/revision; ánh xạ policy; định tuyến approval tới extracted Deal service; liên kết correlation sổ cái/outbox và hiển thị kết quả.
- **Cổng nghiệm thu (Gate):** Test chính sách chuyển stage so với đóng Deal, chặn hành động xuyên phòng ban, xử lý trùng lặp approval, phát hiện thiếu evidence, giải quyết tính không rõ ràng sau ghi, đảm bảo Admin parity và tuyệt đối không tự suy diễn thanh toán.
- **Cơ chế Rollback:** Vô hiệu hóa release/config; đối soát bất kỳ trạng thái nào rơi vào NEEDS_ATTENTION; không retry mù quáng.

---

## Yêu cầu cốt lõi (Requirements)

- Câu lệnh Deal đã trích xuất bắt buộc phải vượt qua toàn bộ kiểm tra tương đương Admin / ngoài Admin trước khi thực thi đề xuất.
- Giai đoạn đích (Target Stage) được phân loại ở phía server thành: thông thường (`ordinary`), giai đoạn thành công (`success_stage`) hoặc giai đoạn thành công có điều kiện (`conditional_success_stage`); đề xuất không được tự cung cấp phân loại này.
- Bất kỳ bước chuyển nào thiết lập dữ liệu vòng đời thành công hoặc thành công có điều kiện, bao gồm ngày chốt thắng (`win_closing_date`), bắt buộc phải đi qua luồng phê duyệt kép Chief + owner kèm bằng chứng bất biến. Hai lượt phê duyệt bắt buộc phải đến từ hai danh tính độc lập được xác thực mới: `chief_approver_id != record_owner_approver_id`, được bảo đảm bởi ràng buộc duy nhất `(proposal_id, approver_id, approval_role)`. Thành công có điều kiện không được coi là giai đoạn thông thường/chưa kết thúc cho đến khi có định nghĩa kinh doanh và bài test tương đương được phê duyệt riêng.
- Thanh toán là một thao tác độc lập; `win_closing_date` tuyệt đối không bao giờ là bằng chứng duy nhất chứng minh Deal đã thắng hoàn toàn.
- Trạng thái Won/lost tuyệt đối không bao giờ được đưa vào tự động hóa có giới hạn (bounded automation).

## API và Tầng Domain (API and Domain)

Các route: Tóm tắt Deal, đề xuất bước tiếp theo, đề xuất giai đoạn, đề xuất đóng deal và phê duyệt quản trị. Tính tương đương hoàn chỉnh của câu lệnh Deal trích xuất là bắt buộc, bao gồm `save_model`/`save_related`, workflow, hành vi đóng và các tác động liên quan.

## Cơ sở dữ liệu (Database)

Đề xuất lưu trữ: revision của Deal, giai đoạn đích/trước đó, phân loại giai đoạn do server suy luận, bước tiếp theo, lý do đóng, revision bằng chứng, những người phê duyệt bắt buộc với các vai trò danh tính độc lập, phiên bản release và sổ cái thực thi. Điểm số (Score) / Hành động tốt nhất tiếp theo (NBA) duy trì ở dạng suy luận/có phiên bản cho đến khi migration model riêng được thông qua.

## Sidecar

Chỉ trả về DTO hướng dẫn / giai đoạn / đóng deal. Tuyệt đối không được tự suy diễn việc đã nhận thanh toán, chấp thuận hợp đồng hay thẩm quyền quyết định.

## Giao diện & Trải nghiệm người dùng (UI/UX)

Tóm tắt Deal trong Admin kèm dòng thời gian / bằng chứng / khác biệt giai đoạn / tiến trình phê duyệt trên SPA. Trạng thái Won/lost hiển thị trực quan yêu cầu phê duyệt kép và tính độc lập của thanh toán. Tuyệt đối không có nút kêu gọi tự động đóng deal.

## Hợp đồng Sự kiện và Ghi log (Events and Logs)

- **BFF / UI:** Trạng thái đề xuất/diff/phê duyệt chỉ là dữ liệu đo lường đọc/xem có liên kết correlation.
- **Django Deal Command / Governance:** Là bên phát giao dịch duy nhất cho các sự kiện: đề xuất, quyết định, phê duyệt và sổ cái/outbox kết thúc; chỉ lưu tham chiếu bằng chứng và revision bản ghi, không lưu ngữ cảnh khách hàng thô.
- **Sidecar:** Chỉ trả về các quan sát model/DTO hướng dẫn không có thẩm quyền; không thể ghi trạng thái Deal, kiểm toán hay outbox.

## Kế hoạch kiểm thử (Test Plan)

- Unit: Chính sách giai đoạn, bằng chứng, phê duyệt kép, giải thích điểm số.
- Contract: Fixtures phiên bản DTO và sự kiện.
- Integration: Phạm vi owner/co-owner/chief, phiên bản cũ, phân loại giai đoạn thông thường so với thành công/thành công có điều kiện, không suy diễn thanh toán, phê duyệt kép/thử lại từ hai danh tính độc lập, timeout khi claim, đối soát sổ cái/outbox.
- Security / E2E: Giả mạo số tiền/actor/lý do, chéo phòng ban, giao diện phê duyệt / a11y / responsive.

## Tiêu chí Release (Release Gate)

Các fixtures kiểm tra tương đương Admin được định danh và các assertion sổ cái/outbox phải pass trước khi mở phê duyệt giai đoạn thông thường. Bất kỳ bước chuyển nào sang thành công/thành công có điều kiện và won/lost đều yêu cầu bằng chứng bất biến cùng sự phê duyệt của cả Chief + owner. Chưa cho phép tự động hóa có giới hạn.

## Phương án Quay lui (Rollback)

Tắt cờ tính năng; không tự ý hoàn tác bù trừ hay điều chỉnh các khoản thanh toán.

---

## Chi tiết gói thực thi (Detailed Execution Packet)

### Các bước Domain và Chính sách (Domain & policy steps)

1. Tải Deal, Stage hiện tại, owner/co-owner, Request/Products/Payments liên quan và revision thông qua truy vấn có phạm vi đã cấp quyền; tuyệt đối không nhận số tiền, owner, thanh toán hay phân loại giai đoạn từ sidecar.
2. Dựng bản tóm tắt chỉ đọc từ dữ liệu hiện tại và các trích dẫn ở Phase 07. Bản nháp bước tiếp theo mang theo các giả định, bằng chứng và cờ `human_verification_required`.
3. Đối với đề xuất giai đoạn, phân giải Stage đích và phân loại (`ordinary`, `success_stage`, `conditional_success_stage`) từ cấu hình giai đoạn phía server. Lưu trữ giai đoạn trước/đích, revision Deal, revision workflow/bằng chứng và các vai trò phê duyệt bắt buộc.
4. Các thay đổi thông thường chưa kết thúc yêu cầu người phê duyệt có thẩm quyền đã cấu hình. Các bước chuyển sang thành công / thành công có điều kiện và won/lost yêu cầu hai danh tính độc lập được xác thực mới (vai trò Chief và vai trò owner), duy nhất trên mỗi bộ đề xuất / người duyệt / vai trò. Việc thu tiền là một câu lệnh Payment riêng biệt và tuyệt đối không bao giờ được suy diễn từ giai đoạn hay trường `win_closing_date`.
5. Nhận quyền (claim) và thực thi service Deal hoàn chỉnh hiện có dưới cơ chế khóa dòng; chèn các tác động workflow/liên quan thông qua câu lệnh đã kiểm tra tương đương, sau đó ghi trạng thái sổ cái/outbox kết thúc. Timeout được đưa vào đối soát, không tự động thử lại.

### Chi tiết API và Giao diện (API & UI detail)

Tách biệt các route: xem tóm tắt, bản nháp bước tiếp theo, đề xuất giai đoạn, đề xuất đóng deal và phê duyệt quản trị. Phản hồi bao gồm revision hiện tại, diff giai đoạn, phân loại, bằng chứng, tiến trình phê duyệt và kết quả kết thúc. Giao diện Deal sử dụng luồng "Soạn thảo đề xuất" và "Gửi phê duyệt" rõ ràng; các nút điều khiển won/lost hiển thị rõ tính độc lập của thanh toán và yêu cầu phê duyệt kép, không bao giờ được gắn nhãn tự động. Revision cũ sẽ nhắc người dùng tải lại và hủy bỏ đề xuất chưa gửi.

### Kiểm thử và Bằng chứng (Tests & evidence)

Sử dụng fixtures cho các giai đoạn thông thường, thành công và thành công có điều kiện, các tổ hợp owner/co-owner/chief, kiểm tra danh tính độc lập, revision cũ của Deal/Stage/Payment, phê duyệt trùng lặp, timeout khi claim và không suy diễn thanh toán. Browser test kiểm chứng độ rõ ràng của diff, tiến trình phê duyệt, phím/a11y và các trạng thái responsive. Bằng chứng release bao gồm phiên bản registry phân loại giai đoạn và báo cáo tương đương cho mọi tác dụng phụ của DealAdmin.

---

## Gói hoàn chỉnh chức năng (Function Completeness Packet)

### Danh mục chức năng (Function inventory)

| Chức năng | Personas | Kết quả độc lập / Điều kiện Hoàn tất | Bằng chứng tối thiểu |
|---|---|---|---|
| Tóm tắt Deal / Bản nháp bước tiếp theo | Sales, Chief | Hướng dẫn dựa trên bằng chứng theo phạm vi, không làm thay đổi Deal | 6 unit, 4 contract, 6 integration, 6 security, 4 recovery, 3 browser cases |
| Đề xuất giai đoạn không kết thúc | Sales, Chief | Diff giai đoạn rõ ràng được duyệt qua câu lệnh Deal đã kiểm tra tương đương | 7 unit, 4 contract, 7 integration, 7 security, 5 recovery, 3 browser cases |
| Phê duyệt kép Thành công / Đóng deal | Chief, Deal owner, Administrator | Các lượt phê duyệt độc lập và bằng chứng tạo ra một kết quả kết thúc; thanh toán độc lập | 8 unit, 4 contract, 9 integration, 8 security, 6 recovery, 3 browser cases |

### Mục tiêu & Kết quả cần đạt

- Kết quả: Sales xem được dữ liệu thực tế của Deal hiện tại, bằng chứng và bước tiếp theo; Chief/owner có thể phê duyệt diff giai đoạn/đóng deal rõ ràng mà không bị tạo giả thanh toán hay thành công ảo.
- Tiêu chí nghiệm thu: Phân loại giai đoạn thông thường so với thành công/có điều kiện được suy luận từ server; hai lượt phê duyệt là độc lập và được xác thực mới; chặn Deal cũ, suy diễn thanh toán và phê duyệt trùng lặp.
- Điều kiện Hoàn tất: Vượt qua toàn bộ fixtures kiểm tra tương đương DealAdmin, kiểm tra sổ cái/outbox, luồng phê duyệt trên trình duyệt và gate không cho phép tự động đóng deal.

### Backend API

- Tách biệt các route đọc tóm tắt, bản nháp bước tiếp theo, đề xuất giai đoạn và đề xuất đóng deal kèm phê duyệt quản trị. DTO bao gồm revision Deal, giai đoạn trước/đích, phân loại của server, bằng chứng/release và tiến trình phê duyệt.
- Thao tác thay đổi yêu cầu tính bất biến lặp lại (idempotency) và revision mong đợi; khóa Deal / đề xuất / vai trò người duyệt, thực thi service Deal đã trích xuất một cách nguyên tử và trả về kết quả sổ cái. Thanh toán là câu lệnh/API riêng biệt, không bao giờ là tác dụng phụ ngầm định.

### Frontend & UI/UX

- Cấu trúc component: Tiêu đề Deal → Bằng chứng / tóm tắt → Bản nháp bước tiếp theo → Diff giai đoạn → Khung đóng deal / độc lập thanh toán → Tiến trình phê duyệt kép → Dòng thời gian kiểm toán.
- Các trạng thái: `loading` tóm tắt/đề xuất; `empty` không có hướng dẫn/bằng chứng; `unavailable` năng lực/release chưa sẵn sàng; `forbidden` bị từ chối phạm vi Deal/phê duyệt; `stale` Deal/giai đoạn/bằng chứng bị đổi; `degraded` sự cố truy xuất/provider/sổ cái; `success` kết quả sổ cái cuối cùng; `ambiguous-error` claim/câu lệnh chưa rõ ràng và được chuyển sang đối soát.
- Giao diện Won/lost hiển thị rõ ràng rào chắn phê duyệt, tuyệt đối không tự động; yêu cầu điều hướng diff bằng bàn phím, `aria-live`, trả lại focus và bố cục responsive 375/768/1440.

### Thiết kế AI Agent

- Vai trò agent: Trí tuệ bán hàng / Hướng dẫn Deal. Công cụ chỉ bao gồm đọc tóm tắt, trích dẫn bằng chứng và soạn bản nháp bước tiếp theo / đề xuất giai đoạn; không có công cụ thanh toán, đóng deal hay phê duyệt.
- Prompt cấm suy diễn việc nhận thanh toán / chấp thuận hợp đồng / thẩm quyền, yêu cầu bằng chứng và nêu rõ độ bất định, đồng thời đánh dấu các bước chuyển kết thúc để con người phê duyệt kép. Django kiểm tra lại phân loại giai đoạn và chính sách.

### Cơ sở dữ liệu

- Đề xuất lưu trữ: revision của Deal/giai đoạn/thanh toán, giai đoạn trước/đích, phân loại của server, lý do/bằng chứng, các vai trò người duyệt bắt buộc, ID người duyệt độc lập, tham chiếu release và sổ cái thực thi; ràng buộc duy nhất `(proposal, approver, role)` và không tạo thêm trường điểm số/phân tầng trùng lặp.
- Seed fixtures cho các giai đoạn thông thường/thành công/có điều kiện, các vai trò owner/co-owner/chief, thanh toán đã nhận/chưa nhận, revision cũ, phê duyệt độc lập/không độc lập và các ca timeout.

### Ghi log & Khả năng quan sát (Observability)

- FE ghi log các lượt xem và chuyển trạng thái của tóm tắt / đề xuất / diff / phê duyệt kèm mã băm Deal/đề xuất. BE sở hữu các sự kiện: chính sách giai đoạn, proposal, phê duyệt, câu lệnh Deal, độc lập thanh toán và kết thúc. Agent chỉ ghi log bằng chứng / model / độ bất định / DTO.
- Bao gồm các ID release / schema / correlation / causation / trace, tham chiếu vai trò người duyệt và phân loại ẩn danh; tuyệt đối không log số tiền hay văn bản khách hàng dưới dạng nhãn.

### Kế hoạch kiểm thử (Test Plan)

- Các bộ test độc lập khẳng định tác động thực tế của giai đoạn/workflow/liên quan, tính duy nhất của hai chủ thể phê duyệt, thanh toán không đổi, revision cũ, giả mạo số tiền/actor/lý do, prompt injection và đối soát sau timeout. Số lượng tối thiểu theo bảng danh mục.
- Sử dụng `TransactionTestCase` trên PostgreSQL cho các lượt claim phê duyệt đồng thời độc lập và browser test cho diff dễ đọc / tiến trình phê duyệt / a11y.

### Khôi phục sự cố & Quay lui (Rollback & Recovery)

1. Tắt các route đề xuất/phê duyệt Deal và duy trì DealAdmin hiện có.
2. Thu hồi định tuyến release/sidecar; bảo tồn các đề xuất, trạng thái thanh toán và kiểm toán.
3. Đối soát câu lệnh Deal mơ hồ dựa trên trạng thái sổ cái/domain; tuyệt đối không tự động hoàn tác bù trừ thanh toán hay phát lại việc đóng deal.
4. Chỉ gỡ bỏ các tiện ích hiển thị đang chờ xử lý trên UI, không xóa bằng chứng nghiệp vụ đã hoàn tất.

### Các câu hỏi mở & Điểm chưa xác định

- `[UNCERTAIN: Các bản ghi Stage chính xác được đánh dấu là thành công có điều kiện và định nghĩa kinh doanh chưa được quy định đầy đủ]`: Giữ các giai đoạn thành công có điều kiện sau rào chắn phê duyệt cho đến khi chủ sở hữu sản phẩm định nghĩa và kiểm thử rõ ràng.
- `[CONFLICT: Trường win_closing_date tồn tại trong hành vi Deal hiện tại nhưng tài liệu cấm coi đó là bằng chứng thanh toán]`: Bảo tồn bằng chứng thanh toán riêng biệt.

### Ma trận hợp đồng chức năng (Function contract matrix)

| Chức năng | Yêu cầu / Câu lệnh (endpoint) | Schema phản hồi / Bằng chứng | Ranh giới thẩm quyền |
|---|---|---|---|
| Tóm tắt / Bước tiếp theo | `[TARGET] GET /deals/{id}/ai-brief`, `POST /deals/{id}/next-step-drafts` | Revision Deal / bằng chứng → tóm tắt / bản nháp / độ bất định | Chỉ đọc/bản nháp; phạm vi của Django |
| Đề xuất giai đoạn | `[TARGET] POST /deals/{id}/stage-proposals` | Giai đoạn đích / lý do / bằng chứng / revision; response trả về phân loại / diff / yêu cầu phê duyệt | Server phân loại giai đoạn; không suy diễn thanh toán |
| Phê duyệt đóng deal | `[TARGET] POST /deals/{id}/close-proposals`, quản trị approve | Lý do đóng / bằng chứng / revision → phê duyệt kép / kết quả cuối cùng | Chief + owner độc lập; service Deal/sổ cái nắm quyền ghi |

### Tương thích với Không gian làm việc Deal Cốt lõi

Bản tóm tắt/đề xuất Deal phải bảo tồn các liên kết trong không gian làm việc hiện tại tới Request ban đầu, lịch sử email, tệp đính kèm/báo giá/hợp đồng, chat Deal nội bộ, nhắc việc, tìm kiếm ticket, thứ tự Stage được cấu hình động, lựa chọn Lý do Đóng và sắp xếp theo ngày active/bước tiếp theo. Fixtures thanh toán phải bao phủ các trạng thái: `Received`, `Guaranteed`, `High probability` và `Low probability`, quy đổi đa tiền tệ/tỷ giá theo ngày và các liên kết danh sách/báo cáo thanh toán. Cập nhật Lô hàng (Shipment), nếu có trong luồng Deal/Admin hiện tại, tiếp tục là một nguồn/tác động rõ ràng trong ma trận tương đương; đề xuất AI tuyệt đối không thể tự suy diễn dữ liệu giao hàng hay thanh toán. `[UNCERTAIN: Hợp đồng nhà cung cấp/cập nhật lô hàng thời gian thực chưa được chỉ định]`: Giữ hướng dẫn lô hàng ở chế độ chỉ đọc cho đến khi chủ sở hữu và hợp đồng sự kiện của nó được phê duyệt.
