---
phase: 5
title: "Khoang Quản trị và Giám sát Admin (Admin Governance Cockpit)"
status: pending
priority: P1
effort: "5-8d"
dependencies: [3, 4]
personas: [administrator, chief]
release_gate: "giao diện phê duyệt/từ chối/đối soát theo phạm vi được nghiệm thu và không còn bất kỳ sự mơ hồ nào chưa được giải quyết"
---

# Phase 05: Khoang Quản trị và Giám sát Admin (Admin Governance Cockpit)

## Tổng quan (Overview)

Cung cấp giao diện AI được quản trị đầu tiên trong Django Admin: hàng đợi đề xuất (proposal queue), quy trình phê duyệt / từ chối, các thao tác release / chỉ mục (index) và đối soát các trạng thái `NEEDS_ATTENTION`. Admin tiếp tục đóng vai trò là phương án quản trị dự phòng (fallback) ngay cả sau khi có ứng dụng SPA.

## Kết quả đạt được cho người dùng (User Outcome)

Chief và Admin có thể xem được sự khác biệt (diff) của đề xuất trong phạm vi phụ trách hiện tại, bằng chứng trích dẫn, chính sách áp dụng và nhật ký kiểm toán cuối cùng. Việc phê duyệt diễn ra nguyên tử (atomic); các tác động bị từ chối hoặc mơ hồ tuyệt đối không thể thử lại một cách mù quáng.

---

## Tóm lược Gói thực thi Giai đoạn I (Stage I Execution Packet)
- **Kết quả đầu ra (Outcome):** Con người phê duyệt sẽ nhận quyền xử lý nguyên tử (atomically claim) đúng một proposal, kích hoạt đúng một domain operation, và đối soát triệt để trạng thái mơ hồ.
- **Điều kiện tiên quyết (Prerequisite):** Phase 03–04 hoàn thành và các service đích đã được bóc tách từ Phase 02.
- **Ranh giới kiến trúc (Boundary):** Resume endpoint tự suy ra actor từ request đã xác thực; body tuyệt đối không được tự cung cấp quyền hạn, phạm vi đối tượng, mức độ rủi ro hay effective user.
- **Khối lượng công việc (Work):** Khóa proposal thuộc path; xác minh ACL/release/evidence; tạo mới hoặc tái sử dụng mục ledger duy nhất theo (run_id, tool_call_id); gọi service/outbox; lưu bền vững kết quả cuối cùng; chỉ resume LangGraph khi đã có kết quả bền vững trên đĩa.
- **Cổng nghiệm thu (Gate):** Double-click hoặc concurrent approval chỉ trả về đúng 1 kết quả; reject không ghi DB; timeout sau ghi chuyển thành NEEDS_ATTENTION; reconciliation owner xác minh tác động dựa trên correlation/evidence.
- **Cơ chế Rollback:** Vô hiệu hóa approval release; bảo lưu proposal/ledger/audit; bất kỳ mục nào chưa giải quyết trong NEEDS_ATTENTION sẽ chặn mọi tự động hóa tiếp theo.

---

## Yêu cầu cốt lõi (Requirements)

- `crm_site.admin_view` bảo vệ các route tùy biến; chính sách của Django vẫn kiểm tra lại phạm vi quyền hạn một cách độc lập.
- Dữ liệu kiểm toán (audit payload) mang tính bất biến nhưng phải được phân loại, mã hóa/ẩn danh và chỉ hiển thị các trường dữ liệu theo quyền hạn hiện tại của người xem.
- Chính sách lưu trữ dữ liệu (retention), lưu giữ pháp lý (legal hold), xóa bỏ và ẩn danh hóa phải được lập tài liệu và kiểm thử đầy đủ.

## Backend và API

| Route | Thẩm quyền | Kết quả |
| --- | --- | --- |
| queue / detail | Chief / Admin theo phạm vi | Dữ liệu hiển thị (projection) đã ẩn danh trong phạm vi hiện tại |
| approve / reject | Ma trận rủi ro (risk matrix) | Quyền nhận nguyên tử / kết quả sổ cái cuối cùng |
| reconcile | Admin / Người đối soát | Giải quyết trạng thái dựa trên bằng chứng |
| release / index | Superoperator / Superuser | Chỉ thao tác trên registry hành động tĩnh |

## Tầng Domain và Cơ sở dữ liệu (Domain and Database)

Sử dụng các model: `AgentRun`, `ActionProposal`, `PolicyDecision`, `ToolInvocation`, `AgentRelease` và `KnowledgeIndexRun`. Lưu trữ người duyệt/người từ chối, mốc thời gian nhận quyền (claim), phiên bản sửa đổi (revision) của đề xuất, lý do và tham chiếu tới sổ cái thực thi.

## Sidecar và AI Agent (Sidecar and Agent)

Không phát triển thêm năng lực suy luận mới trong phase này. Admin chỉ hiển thị các đề xuất đã được Django xác thực; sidecar tuyệt đối không được gọi đến các endpoint quản trị, các hành động phê duyệt hay các giao diện xem kiểm toán.

## Giao diện & Trải nghiệm người dùng (UI/UX)

- Mục điều hướng dành riêng cho quản trị Agent, không dùng mã HTML đếm số kiểu cũ.
- Bộ lọc lưu sẵn: Đang chờ duyệt (Waiting review), Bị chặn (Blocked), Cần chú ý (Needs attention), Phê duyệt của tôi (My approvals), Quản trị Release/index.
- Trang chi tiết: Hiển thị khác biệt (diff), liên kết sâu (deep link) tới bản ghi mục tiêu, mức độ rủi ro, trích dẫn/phiên bản bằng chứng, bản release/hợp đồng, dòng thời gian kiểm toán và các correlation ID.
- Trường nhạy cảm hiển thị nhãn "đã ẩn danh" (redacted marker) khi người dùng hiện tại không có quyền truy cập trường đó.
- Thao tác phê duyệt/từ chối hỗ trợ bàn phím, chỉ báo focus rõ ràng, bảng ngữ nghĩa, thông báo `aria-live`, kích thước nút bấm tối thiểu 44px.

## Hợp đồng Sự kiện và Ghi log (Events and Logs)

- **Admin UI:** Mở hàng đợi/chi tiết quản trị, thay đổi bộ lọc, gửi yêu cầu claim/reject/reconcile, hiển thị trạng thái cuối; chỉ ghi nhận đo lường truy cập UI, chỉ chứa tham chiếu và mã lý do.
- **Django Governance:** Là bên phát giao dịch duy nhất đối với các sự kiện: đề xuất được nhận (claim)/từ chối, kết thúc thực thi, giải quyết đối soát và từ chối hiển thị trường dữ liệu; ghi nhận trạng thái kiểm toán và outbox.
- **AI:** Không có suy luận mới trong phase này; sidecar không thể phát hành động quản trị hay ghi trạng thái audit/chỉ mục. Metadata của đề xuất hiện có chỉ được hiển thị sau khi đã được Django xác thực.

Log chi tiết danh sách chỉ chứa các tham chiếu và mã lý do; tuyệt đối không ghi bằng chứng thô.

## Kế hoạch kiểm thử (Test Plan)

- Unit: Ma trận rủi ro, các bước chuyển trạng thái, hiển thị ẩn danh dữ liệu.
- Contract: Kiểm tra tính tương thích phiên bản schema sự kiện/quản trị và từ chối các sự kiện giả mạo/phát lại.
- Integration: Phê duyệt đồng thời, từ chối đề xuất không gây thay đổi dữ liệu, đối soát sau sự cố timeout khi claim, phạm vi quyền theo vai trò.
- Security: Xác thực CSRF/origin, mạo danh, phiên bản release cũ, can thiệp phạm vi dữ liệu, từ chối xuất dữ liệu trái phép, thu hồi quyền/vai trò/sở hữu sau khi tạo.
- Browser E2E: Duyệt hàng đợi/chi tiết, phê duyệt/từ chối bằng bàn phím, trả lại focus, xử lý `NEEDS_ATTENTION` trên các kích thước màn hình 375/768/1440.

## Tiêu chí Release (Release Gate)

Các luồng phê duyệt và đối soát vượt qua kiểm thử với khả năng từ chối truy cập chéo phòng ban và không còn tồn đọng bất kỳ sự mơ hồ nào chưa được giải quyết. Việc triển khai bản nháp/phê duyệt trên SPA chỉ được bắt đầu sau khi phase này hoàn thành.

## Phương án Quay lui (Rollback)

Ẩn các hành động và mục điều hướng trong Admin; bảo tồn toàn bộ bằng chứng kiểm toán đã được phân loại an toàn.

---

## Chi tiết gói thực thi (Detailed Execution Packet)

### Kế hoạch Route và Hiển thị trong Admin (Admin route & projection plan)

Mở rộng mô hình `crm_site.admin_view` / `ModelAdmin.get_urls()` hiện có với các route quản trị được định danh và bảo vệ nghiêm ngặt cho nhân sự. Các trình xử lý route gọi service hiển thị của control-plane, tuyệt đối không để lộ dữ liệu model hay queryset thô và không bao giờ suy luận quyền hạn từ việc ẩn/hiện liên kết. Cung cấp các bộ lọc hàng đợi cho: `WAITING_HUMAN`, `BLOCKED`, `NEEDS_ATTENTION`, `Phê duyệt của tôi`, các thao tác release và chỉ mục; phân trang xác định theo thời gian tạo và UUID.

### Giao dịch Phê duyệt (Approval transaction)

Endpoint phê duyệt tải đề xuất theo UUID, phân giải lại người phê duyệt và phạm vi đối tượng mục tiêu, kiểm tra phiên bản release/bằng chứng/revision/thời hạn, khóa bản ghi đề xuất và tạo đúng một dòng nhận quyền/sổ cái thực thi. Các lần bấm nút lặp lại sẽ trả về kết quả cuối cùng đã được lưu trữ. Thao tác từ chối ghi nhận lý do và tuyệt đối không thực thi câu lệnh domain. Thao tác đối soát bắt buộc phải có tham chiếu bằng chứng và nghị quyết trạng thái cuối cùng rõ ràng; tuyệt đối không cung cấp nút bấm thử lại chung chung.

### Hành vi Giao diện Màn hình (Screen behavior)

Mỗi dòng trong hàng đợi hiển thị loại đối tượng/tham chiếu, mức độ rủi ro, thời gian tồn tại, trạng thái, nhãn người phụ trách/phòng ban được suy luận từ server và lý do đã được ẩn danh. Trang chi tiết hiển thị so sánh khác biệt trước/sau bất biến, nguồn/phiên bản bằng chứng, phiên bản release/chính sách, các yêu cầu phê duyệt, dòng thời gian kiểm toán và correlation ID. Các trường nhạy cảm hiển thị đồng nhất một nhãn "đã ẩn danh". Trên thiết bị di động, phần diff chuyển thành các khối xếp chồng có nhãn rõ ràng; các nút hành động giữ khả năng điều hướng bằng bàn phím với kích thước tối thiểu 44px và thông báo trạng thái cập nhật qua `aria-live`.

### Kiểm soát Lưu trữ và Quản trị (Retention and governance controls)

Lập tài liệu quy định về lưu trữ, lưu giữ pháp lý, từ chối xuất dữ liệu, ẩn danh hóa và mã hóa mức trường/xoay vòng khóa cho bằng chứng kiểm toán. Danh sách và chi tiết trong Admin phải tránh để lộ bằng chứng thô trong thuộc tính HTML, URL hay access log. Thêm cờ tính năng và một thiết lập tắt khẩn cấp giúp ẩn toàn bộ các thao tác trong khi vẫn giữ nguyên các bản ghi và lịch sử kiểm toán.

### Kiểm thử và Bằng chứng (Tests and evidence)

Sử dụng các fixture theo vai trò trên hai phòng ban, các client phê duyệt/từ chối đồng thời, bản release/bản ghi cũ, actor bị thu hồi quyền, lỗi CSRF/origin, từ chối xuất dữ liệu và đối soát sau timeout khi claim. Bằng chứng trình duyệt bao gồm hàng đợi / chi tiết / bàn phím / trả lại focus, các trường ẩn danh và trạng thái `NEEDS_ATTENTION` ở 375/768/1440. Thu thập các mẫu sự kiện chứng minh dữ liệu đo lường UI không bao giờ là thẩm quyền quyết định trạng thái.

---

## Gói hoàn chỉnh chức năng (Function Completeness Packet)

### Danh mục chức năng (Function inventory)

| Chức năng | Personas | Kết quả độc lập / Điều kiện Hoàn tất | Bằng chứng tối thiểu |
|---|---|---|---|
| Hàng đợi / Chi tiết Quản trị | Administrator, Chief | Bản hiển thị đề xuất có phạm vi và được ẩn danh có thể điều hướng và kiểm toán được | 5 unit, 3 contract, 5 integration, 5 security, 3 recovery, 2 browser cases |
| Phê duyệt / Từ chối | Chief, Administrator | Đúng một thao tác nhận quyền/từ chối nguyên tử và kết quả sổ cái cuối cùng cho mỗi đề xuất | 6 unit, 4 contract, 7 integration, 6 security, 5 recovery, 3 browser cases |
| Đối soát (Reconciliation) | Administrator / Ops | Giải quyết tác động mơ hồ kèm bằng chứng mà không thử lại mù quáng | 5 unit, 3 contract, 5 integration, 6 security, 5 recovery, 2 browser cases |
| Kiểm soát Release / Index | Superoperator, Superuser | Chỉ các thao tác release/chỉ mục từ registry tĩnh mới khả dụng cho các actor được cấp phép | 5 unit, 3 contract, 5 integration, 6 security, 4 recovery, 2 browser cases |

### Mục tiêu & Kết quả cần đạt

- Kết quả: Chief và Admin có thể hiểu rõ diff đề xuất trong phạm vi phụ trách, bằng chứng, rủi ro, chính sách, người phê duyệt và kết quả cuối cùng mà không nhìn thấy các trường dữ liệu trái phép.
- Tiêu chí nghiệm thu: Phê duyệt/từ chối đồng thời chỉ có duy nhất một bên chiến thắng; từ chối không gây ra bất kỳ thao tác ghi domain nào; từ chối truy cập đối với actor cũ/bị thu hồi, lỗi CSRF, xuất dữ liệu và truy cập chéo phòng ban; sự mơ hồ chưa giải quyết được đưa vào hàng đợi đối soát kèm bằng chứng.
- Điều kiện Hoàn tất: Bằng chứng về vai trò/khả năng tiếp cận/trình duyệt và chính sách lưu trữ/lưu giữ pháp lý được phê duyệt đầy đủ.

### Backend API

- Các route Admin được định danh triển khai thao tác hàng đợi/chi tiết, phê duyệt, từ chối, đối soát và release/chỉ mục bằng UUID proposal/run và vỏ bọc dùng chung. `crm_site.admin_view` bảo vệ route, trong khi chính sách control-plane kiểm tra lại phạm vi quyền.
- Thao tác thay đổi yêu cầu CSRF/origin, tính bất biến lặp lại (idempotency) và revision đề xuất/release mong đợi. Khóa các dòng proposal/mục tiêu và thực hiện ghi audit/ledger/outbox trong cùng một transaction nguyên tử; các lượt click lặp lại trả về kết quả sổ cái đã lưu.
- Request body không được tự chỉ định người duyệt, actor, phòng ban, mức độ rủi ro hay thẩm quyền mục tiêu. Các trường nhạy cảm được hiển thị dựa trên quyền hạn hiện tại.

### Frontend & UI/UX

- Cấu trúc component: Điều hướng quản trị → Thanh bộ lọc → Bảng hàng đợi phân trang → Tiêu đề chi tiết → Khung hiển thị diff/bằng chứng → Thanh hành động phê duyệt → Dòng thời gian kiểm toán → Biểu mẫu đối soát.
- Các trạng thái: `loading` khi nạp hàng đợi/chi tiết; `empty` khi không có đề xuất phù hợp; `unavailable` khi tính năng/release bị tắt; `forbidden` khi vai trò/phạm vi bị từ chối; `stale` khi đề xuất/release đã bị thay đổi; `degraded` khi dispatcher/truy xuất không khả dụng; `success` hiển thị từ sổ cái cuối cùng; `ambiguous-error` mở giao diện đối soát, không có nút thử lại.
- Sử dụng văn bản kèm icon biểu thị rủi ro/trạng thái, nhãn đã ẩn danh, phê duyệt/từ chối bằng bàn phím, trả lại focus, `aria-live`, kích thước mục tiêu 44px và bố cục responsive 375/768/1440. Bản đề xuất tuyệt đối không bao giờ được hiển thị giống như kết quả đã được áp dụng thành công.

### Thiết kế AI Agent

- Không có năng lực suy luận mới. DTO sidecar hiện có chỉ được hiển thị sau khi đã được Django xác thực; registry loại bỏ hoàn toàn các công cụ governance/approval/admin/audit khỏi sidecar.
- Prompt/ngữ cảnh/thẩm quyền tiếp tục tuân thủ hợp đồng Phase 04; công tắc ngắt khẩn cấp ẩn các hành động mà không xóa bỏ bằng chứng.

### Cơ sở dữ liệu

- Tái sử dụng: `AgentRun`, `ActionProposal`, `PolicyDecision`, `ToolInvocation`, `AgentRelease`, `KnowledgeIndexRun`; thêm chỉ mục cho hàng đợi theo trạng thái/phạm vi/thời gian và bằng chứng người duyệt/người từ chối/nhận quyền bất biến. Không tạo bảng đề xuất trùng lặp.
- Seed fixtures cho vai trò/phạm vi/ẩn danh/thu hồi quyền/phê duyệt cạnh tranh và các ca kiểm thử lưu trữ/lưu giữ pháp lý.

### Ghi log & Khả năng quan sát (Observability)

- FE ghi log các sự kiện xem hàng đợi/chi tiết/bộ lọc/hành động/focus/error-boundary chỉ với các tham chiếu proposal/run. BE sở hữu các sự kiện từ chối hiển thị, claim, reject, reconcile, kết thúc và release/index. Agent không phát sự kiện thay đổi quản trị nào.
- Mọi bản ghi đều bao gồm tham chiếu actor/phạm vi, ID sự kiện/schema/release, correlation/causation/traceparent, mã lý do và phân loại ẩn danh; loại trừ bằng chứng thô khỏi metrics và access logs.

### Kế hoạch kiểm thử (Test Plan)

- Các bộ test độc lập khẳng định hiển thị hàng đợi thực tế, khóa khi claim, trạng thái audit/outbox, ẩn danh dữ liệu, CSRF/origin, mạo danh, release cũ, từ chối xuất dữ liệu, thu hồi vai trò/sở hữu và hành vi phím/focus trên trình duyệt. Số lượng tối thiểu theo bảng danh mục.
- Sử dụng `TransactionTestCase` cho phê duyệt đồng thời và timeout sau khi claim; kiểm thử trạng thái kết thúc UI đối chiếu trực tiếp với sổ cái, không kiểm tra trạng thái nút bấm giả lập.

### Khôi phục sự cố & Quay lui (Rollback & Recovery)

1. Ẩn các hành động/mục điều hướng quản trị và tắt cờ route.
2. Bảo toàn proposals/audit/ledger và duy trì sẵn sàng các quy trình nghiệp vụ Admin hiện có.
3. Đối soát các bản ghi đã claim hoặc bị mơ hồ dựa trên trạng thái CRM có thẩm quyền; tuyệt đối không xóa dữ liệu hay replay mù quáng.
4. Khôi phục con trỏ release/chỉ mục trước đó chỉ thông qua đường dẫn kiểm soát được cấp phép.

### Các câu hỏi mở & Điểm chưa xác định

- `[UNCERTAIN: Thời hạn lưu trữ, mã hóa khi lưu trữ/chủ sở hữu khóa và quy trình lưu giữ pháp lý chưa được định nghĩa]`: Bắt buộc giải quyết trước khi để lộ bằng chứng nhạy cảm.
- `[UNCERTAIN: URL namespace chính xác của Admin được suy ra từ settings]`: Sinh URL theo tên (named URLs), tuyệt đối không hard-code tiền tố bí mật hiện tại.
- `[CONFLICT: Các màn hình quản trị TARGET được quy định trong tài liệu, trong khi Django Admin hiện tại chưa có model hay route cho đề xuất agent]`: Không trình diễn dữ liệu quản trị mục tiêu cho đến khi migrations và projections của Phase 03 sẵn sàng.

### Ma trận hợp đồng chức năng (Function contract matrix)

| Chức năng | Yêu cầu / Câu lệnh (endpoint) | Schema phản hồi / Bằng chứng | Ranh giới thẩm quyền |
|---|---|---|---|
| Hàng đợi / Chi tiết | `[TARGET] GET /governance/proposals` và `GET /governance/proposals/{id}` | Bộ lọc truy vấn/phân trang; response là dữ liệu hiển thị đã ẩn danh + trạng thái/bằng chứng/release | Hiển thị theo phân quyền của Django; không nạp queryset thô vào template |
| Phê duyệt / Từ chối | `[TARGET] POST /governance/proposals/{id}/approve|reject` | Request gửi lý do/revision mong đợi/idempotency; response trả về kết quả sổ cái cuối cùng | Chính sách Chief/Admin đã xác thực; nhận quyền nguyên tử |
| Đối soát | `[TARGET] POST /governance/proposals/{id}/reconcile` | Tham chiếu bằng chứng/lý do/nghị quyết trạng thái; response là nghị quyết bất biến | Chính sách của người đối soát; không có thử lại mù quáng |
| Release / Chỉ mục | `[TARGET] POST /governance/releases/{id}/activate|revoke` | Phiên bản action/release tĩnh; response là trạng thái con trỏ release/chỉ mục | Chỉ Superoperator/Superuser; sidecar không thể gọi |

`[UNCERTAIN: URL namespace chính xác của governance và tên lệnh release/chỉ mục chưa có trong `webcrm/urls.py` hiện tại]`: Sử dụng các route được đặt tên và ghi nhận đầy đủ vào hợp đồng API trước khi kết nối giao diện.

### Tương thích với Hệ thống Quản trị Cốt lõi

Hệ thống quản trị bắt buộc phải tái sử dụng các cơ chế kiểm soát người dùng/nhóm/phòng ban hiện có và tính năng kiểm toán qua `LogEntry`. Việc vô hiệu hóa một người dùng phải bảo tồn lịch sử sở hữu và kiểm toán; đó không phải là một thao tác xóa dữ liệu của AI. Thao tác chuyển giao quyền sở hữu hàng loạt (mass-transfer) đối với Company/Contact tiếp tục là một hành động Admin rõ ràng với phân quyền và kiểm toán riêng biệt, không phải công cụ agent tổng quát. Các bài kiểm tra hiển thị Admin bao gồm phân công vai trò, phạm vi phòng ban, actor bị vô hiệu hóa, tra cứu lịch sử đối tượng và từ chối xuất dữ liệu.
