---
phase: 14
title: "Một Hành động Nội bộ Có giới hạn (One Bounded Internal Action)"
status: pending
priority: P2
effort: "6-10d"
dependencies: [13]
personas: [operator, administrator, chief]
release_gate: "vượt qua các ngưỡng thử nghiệm pilot, không còn sự mơ hồ chưa giải quyết và kiểm chứng công tắc ngắt khẩn cấp/khôi phục"
---

# Phase 14: Một Hành động Nội bộ Có giới hạn (One Bounded Internal Action)

## Tổng quan (Overview)

Kích hoạt đúng một hành động rủi ro thấp, cụ thể và có khả năng đảo ngược sau khi đã có đầy đủ bằng chứng soạn thảo / phê duyệt: **gán một Tag đã tồn tại sẵn do Operator lựa chọn vào một Request đang chờ xử lý**. Đây là bước tự động hóa có giới hạn (bounded automation) đầu tiên; tuyệt đối không tạo bản ghi mới, không chuyển đổi, không gây tác động ra bên ngoài hay thực hiện bất kỳ thay đổi mang tính phá hủy nào.

## Kết quả đạt được cho người dùng (User Outcome)

Các Operator thuộc một phòng ban thử nghiệm (pilot) được định danh có thể để hệ thống tự động gán một Tag phân loại đã chọn trước vào Request đang chờ được cấp quyền sau khi đã vượt qua các chính sách xác định. Giao diện hiển thị chính xác Tag, Request, chính sách, kiểm toán và trạng thái hoàn tác.

## Yêu cầu cốt lõi (Requirements)

- **Hành động duy nhất:** Chỉ `apply_existing_request_tag`; thêm một `crm.Tag` đã tồn tại vào trường quan hệ `Request.tags`.
- **Persona / Nhóm thử nghiệm (cohort):** Chỉ dành cho các Operator thuộc một phòng ban thử nghiệm được chỉ định cụ thể, bị giới hạn bởi cờ tính năng và danh sách trắng (allowlist) các ID Tag rõ ràng.
- Request bắt buộc phải ở trạng thái `pending=True`, revision hiện tại phải khớp với đề xuất, Tag phải thuộc cùng phòng ban và Operator phải duy trì quyền sửa đổi Request.
- Đúng một hành động duy nhất cho mỗi bản release; chủ sở hữu kinh doanh và người phụ trách rollback được nêu tên rõ ràng.
- Tuyệt đối không cho phép: thanh toán, won/lost, gửi thư hàng loạt, gửi tin ra ngoài, xóa, hợp nhất, chuyển đổi Request hay tạo Tag mới.

## API và Cơ sở dữ liệu (API and Database)

| Route | Kết quả |
|---|---|
| `POST /api/v1/operator/requests/{id}/tag-proposals` | Bản nháp / đề xuất cho một Tag nằm trong allowlist |
| `POST /api/v1/governance/proposals/{id}/approve` | Nhận quyền theo chính sách/sổ cái và kết quả cuối cùng |
| `GET /api/v1/operator/requests/{id}/tag-status` | Trạng thái hành động / kiểm toán theo phạm vi actor |

Tái sử dụng sổ cái đề xuất/thực thi dùng chung. Lưu trữ cấu hình hành động / release / nhóm thử nghiệm, revision của Request/Tag, tham chiếu bằng chứng, bộ đếm hạn ngạch/đồng thời và kết quả kết thúc. Quan hệ M2M hiện có giữa Tag và Request tiếp tục là nguồn chân lý; không tạo thêm bảng nghiệp vụ trùng lặp tags.

## Sidecar

Có thể phân loại / gợi ý từ nội dung Request được cấp quyền nhưng chỉ trả về một đề xuất Tag. Django tự xác thực trạng thái pending, ID Tag, phòng ban, phạm vi actor, revision và danh sách hành động cho phép trước khi thực thi.

## Giao diện & Trải nghiệm người dùng (UI/UX)

Chi tiết Operator trên Admin/SPA hiển thị `Suggested tag`, các tag hiện tại, lý do/bằng chứng, huy hiệu nhóm thử nghiệm, phán quyết chính sách, kiểm toán cuối cùng và nút điều khiển `Disable automation`. Trước khi tự động hóa thực thi, tuyệt đối không hiển thị Tag ở trạng thái đã được áp dụng. Phase này không bao gồm đề xuất tự động gỡ bỏ tag cho người dùng. Việc đảo ngược một Tag đã gán là hành động thủ công ngoài phạm vi thực hiện trên CRM Admin hiện có theo phân quyền và kiểm toán cũ; đó không phải là hành động tự động hóa thứ hai.

## Hợp đồng Sự kiện và Ghi log (Events and Logs)

- **BFF / UI:** Đề xuất hành động / trạng thái / lượt click tắt tự động hóa chỉ là dữ liệu đo lường đọc/xem có liên kết correlation.
- **Django Request-tag Command / Governance:** Là bên phát giao dịch duy nhất cho: `request_tag_proposed`, `request_tag_allowed`, `request_tag_blocked`, `request_tag_applied`, `request_tag_failed`, `request_tag_automation_disabled` kèm trạng thái sổ cái/outbox.
- **Sidecar:** Chỉ trả về các quan sát DTO phân loại/đề xuất không có thẩm quyền; không thể ghi tag cho Request, kiểm toán, outbox hay trạng thái thực thi.

Giám sát các phán quyết kiểm toán, tỷ lệ lỗi, độ trễ, chỉ số trùng lặp, tham chiếu Request/Tag và nhóm thử nghiệm; tuyệt đối không đưa văn bản Request hay PII vào metrics.

## Kế hoạch kiểm thử (Test Plan)

- Unit: Các quy tắc Tag cho phép / phòng ban / pending / revision / cờ / rủi ro.
- Contract: Phiên bản DTO đề xuất/hành động gắn tag và từ chối trường lạ.
- Integration: Đề xuất/phê duyệt trùng lặp, từ chối Tag/Request chéo phòng ban, Request/Tag cũ, đối soát timeout/sổ cái, công tắc ngắt khẩn cấp.
- Security: Thoát khỏi nhóm thử nghiệm của operator, giả mạo Tag ID/actor/request, từ chối Request không ở trạng thái pending.
- E2E: Đề xuất / trạng thái / hành động kết thúc / trạng thái tắt ở 375/768/1440.

## Tiêu chí Release (Release Gate)

Bắt đầu thử nghiệm với các Operator trong một phòng ban thí điểm được định danh và tập hợp Tag cho phép cố định. Quan sát một khoảng thời gian xác định cho các phán quyết kiểm toán, tỷ lệ lỗi, độ trễ, các trường hợp bị chặn do revision cũ và các chỉ số trùng lặp. Chỉ mở rộng khi các ngưỡng đã đạt chuẩn, không còn lỗi `NEEDS_ATTENTION` tồn đọng và chủ sở hữu kinh doanh chấp thuận kết quả.

## Phương án Quay lui (Rollback)

Tắt cờ tính năng và thu hồi nhóm thử nghiệm thí điểm. Không phát lại hoặc bù trừ tự động. Mọi thao tác gỡ bỏ Tag để khắc phục tiếp tục là công việc Admin CRM thủ công hiện có nằm ngoài phạm vi tự động hóa một hành động này.

---

## Chi tiết gói thực thi (Detailed Execution Packet)

### Cấu hình Nhóm thử nghiệm Thí điểm (Pilot configuration)

Tạo một phòng ban thí điểm được định danh và một danh sách trắng cố định các ID `crm.Tag` hiện có trong cấu hình/settings có phiên bản. Registry chính sách chỉ chứa duy nhất `apply_existing_request_tag`; tuyệt đối không cho phép bất kỳ giao diện thay đổi model/trường tổng quát nào. Cờ tính năng, nhóm thử nghiệm, số lượt claim đồng thời tối đa, hạn ngạch và thế hệ công tắc ngắt khẩn cấp được lưu bền vững cùng đề xuất/release, không tin cậy dữ liệu từ trình duyệt.

### Trình tự Thực thi (Execution sequence)

Django tải Request và Tag dưới cơ chế khóa dòng, kiểm tra `pending=True`, revision hiện tại của Request/Tag, tư cách thành viên cùng phòng ban, quyền thay đổi của operator, Tag thuộc danh sách cho phép và bằng chứng đề xuất. Câu lệnh domain bổ sung mối quan hệ M2M đã tồn tại một lần duy nhất, ghi sổ cái/outbox kết thúc và trả về danh sách tags hiện tại. Đề xuất/phê duyệt trùng lặp trả về kết quả đã lưu. Mục tiêu cũ hoặc chéo phòng ban bị chặn trước khi thực hiện bất kỳ thao tác ghi M2M nào. Thao tác tắt tự động hóa ngăn chặn các lượt claim mới; nó không giả vờ gỡ bỏ một tag đã được áp dụng.

### Giao diện và Giám sát (UI & monitoring)

Chi tiết Operator hiển thị các tag hiện tại, Tag được gợi ý, lý do/bằng chứng, nhóm thử nghiệm / chính sách / release, trạng thái đề xuất và kiểm toán kết thúc. Trước khi có thành công ghi sổ cái cuối cùng, Tag gợi ý tuyệt đối không được hiển thị như đã áp dụng. Giám sát số lượng bị chặn / đã áp dụng / thất bại / mơ hồ, độ trễ, chỉ số trùng lặp và tỷ lệ revision cũ chỉ bằng ID/mã băm; không log văn bản Request hay PII. Việc gỡ bỏ Tag thủ công để khắc phục tiếp tục đi qua đường dẫn Admin có thẩm quyền hiện có.

### Kiểm thử và Bằng chứng Phát hành (Tests & rollout evidence)

Kiểm thử các quy tắc danh sách cho phép / phòng ban / pending / revision / phân quyền / cờ, trường DTO lạ, phê duyệt trùng lặp, đối soát khi timeout, công tắc ngắt khẩn cấp, giả mạo ID/actor/thoát nhóm thử nghiệm và từ chối Request không pending. Bằng chứng trình duyệt bao gồm: đề xuất → trạng thái → hành động kết thúc → trạng thái tắt ở 375/768/1440. Việc mở rộng thử nghiệm yêu cầu một khoảng thời gian quan sát rõ ràng, 0 lỗi `NEEDS_ATTENTION` chưa giải quyết, đạt các ngưỡng sai sót / độ trễ / trùng lặp đã thống nhất và có sự ký duyệt của chủ sở hữu kinh doanh / người phụ trách rollback.

---

## Gói hoàn chỉnh chức năng (Function Completeness Packet)

### Danh mục chức năng (Function inventory)

| Chức năng | Personas | Kết quả độc lập / Điều kiện Hoàn tất | Bằng chứng tối thiểu |
|---|---|---|---|
| Đề xuất / phân loại Tag | Operator, Chief | Gợi ý Tag trong danh sách cho phép dựa trên bằng chứng và chỉ ở dạng bản nháp | 6 unit, 4 contract, 6 integration, 7 security, 4 recovery, 3 browser cases |
| Thực thi Tag có giới hạn | Operator, Administrator | Một Request đang chờ nhận một Tag cùng phòng ban đã có qua câu lệnh sổ cái | 7 unit, 4 contract, 8 integration, 8 security, 6 recovery, 3 browser cases |
| Công tắc ngắt khẩn cấp / Giám sát thí điểm | Administrator, Chief | Nhóm thử nghiệm có thể bị tắt và các ngưỡng có thể quan sát được mà không lộ PII | 5 unit, 3 contract, 5 integration, 7 security, 5 recovery, 2 browser cases |

### Mục tiêu & Kết quả cần đạt

- Kết quả: Một nhóm thử nghiệm thí điểm được định danh có thể gán một Tag đã tồn tại sẵn vào một Request đang chờ được cấp phép sau khi có bằng chứng chính sách/phê duyệt, không có thêm năng lực thay đổi dữ liệu nào khác.
- Tiêu chí nghiệm thu: Tag trong danh sách cho phép, cùng phòng ban, trạng thái pending, revision hiện tại, quyền của operator, một lượt claim duy nhất và kiểm toán kết thúc đều vượt qua; không có sự mơ hồ nào chưa được giải quyết trong khoảng thời gian quan sát.
- Điều kiện Hoàn tất: Chủ sở hữu kinh doanh và người phụ trách rollback ký duyệt bằng chứng ngưỡng; việc gỡ bỏ Tag thủ công tiếp tục là hành vi Admin hiện có.

### Backend API

- `POST /api/v1/operator/requests/{id}/tag-proposals`, phê duyệt quản trị và `GET /api/v1/operator/requests/{id}/tag-status` sử dụng vỏ bọc dùng chung và tính bất biến khi lặp lại. Chỉ chấp nhận hành động tĩnh `apply_existing_request_tag`.
- Django khóa Request / Tag / đề xuất, xác thực cờ thí điểm / nhóm thử nghiệm, pending / revisions / phòng ban / phân quyền và thêm quan hệ M2M hiện có trong một transaction service/sổ cái nguyên tử. Request body không thể chọn actor / nhóm thử nghiệm hay bỏ qua danh sách cho phép.

### Frontend & UI/UX

- Cấu trúc component: Chi tiết Request → Các tags hiện tại → Tag gợi ý / bằng chứng → Huy hiệu nhóm thử nghiệm / chính sách → Trạng thái đề xuất → Kiểm toán kết thúc → Nút điều khiển tắt tự động hóa.
- Các trạng thái: `loading` đề xuất/trạng thái; `empty` không có gợi ý/tags hiện tại; `unavailable` cờ tính năng/nhóm thử nghiệm chưa bật; `forbidden` bị từ chối Request/Tag/nhóm thử nghiệm; `stale` revision Request/Tag bị đổi; `degraded` sự cố sidecar/sổ cái; `success` kết quả áp dụng kết thúc; `ambiguous-error` commit M2M/sổ cái chưa rõ ràng và được chuyển sang đối soát.
- Trước khi có thành công ở trạng thái cuối, Tag gợi ý tuyệt đối không bao giờ được hiển thị như đã áp dụng. Nút điều khiển tắt hỗ trợ phím bàn phím / ARIA và bố cục hiển thị tốt ở 375/768/1440.

### Thiết kế AI Agent

- Vai trò agent: Chỉ đóng vai trò bộ phân loại / gợi ý; registry công cụ chỉ trả về một đề xuất Tag trong danh sách cho phép, tuyệt đối không có công cụ thay đổi model/trường tổng quát, tạo mới, chuyển đổi, hợp nhất, gửi tin hay xóa.
- Prompt sử dụng bản tóm tắt Request được cấp phép, coi gợi ý Tag là có độ bất định và trả về bằng chứng/lý do; Django tự xác thực từng ID/revision. Ngân sách bước có giới hạn, có công tắc ngắt khẩn cấp và bắt buộc không có quyền truy cập DB/ORM/Admin/session của CRM.

### Cơ sở dữ liệu

- Tái sử dụng quan hệ M2M giữa Request và Tag hiện có; lưu trữ đề xuất / release / nhóm thử nghiệm, revision của Request/Tag, bằng chứng, hạn ngạch/đồng thời và tham chiếu sổ cái kết thúc. Không nhân bản bảng Tag hay bổ sung cơ chế tự động hóa gỡ bỏ tag.
- Seed fixtures cho: nhóm thí điểm / không thí điểm, Tag trong / ngoài danh sách cho phép, cùng / khác phòng ban, pending / không pending, dữ liệu cũ và phê duyệt trùng lặp.

### Ghi log & Khả năng quan sát (Observability)

- FE ghi log gợi ý/xem/duyệt/trạng thái/tắt/error-boundary kèm mã băm Request/Tag; BE sở hữu các sự kiện chính sách được phép/bị chặn/đã áp dụng/thất bại/đã tắt và các sự kiện sổ cái/outbox. Agent chỉ ghi log phân loại / DTO / lý do / release / ẩn danh.
- Giám sát tỷ lệ lỗi / độ trễ / bản ghi cũ / trùng lặp / mơ hồ theo ID nhóm thử nghiệm/hành động; tuyệt đối không log văn bản Request, họ tên, số điện thoại hay email.

### Kế hoạch kiểm thử (Test Plan)

- Các bộ test độc lập bao phủ danh sách cho phép, thoát khỏi cờ/nhóm thử nghiệm, chéo phòng ban, pending / revision / phân quyền, DTO lạ, prompt injection, phê duyệt trùng lặp, đối soát khi timeout/sổ cái và công tắc ngắt khẩn cấp. Số lượng tối thiểu theo bảng danh mục.
- Browser test khẳng định hiển thị phân biệt rõ giữa gợi ý và đã áp dụng, kiểm toán kết thúc và trạng thái tắt; không bài test nào được phép sửa đổi một Request không pending hay ngoài phạm vi để ép bài test pass.

### Khôi phục sự cố & Quay lui (Rollback & Recovery)

1. Tắt cờ tính năng và thu hồi nhóm thử nghiệm thí điểm / danh sách cho phép.
2. Dừng các lượt claim mới; bảo tồn các quan hệ M2M và kiểm toán đã được áp dụng.
3. Đối soát kết quả chưa rõ ràng từ sổ cái; thao tác gỡ bỏ Tag thủ công trên Admin chỉ thực hiện dưới quyền hạn hiện có.
4. Tuyệt đối không phát lại hoặc bù trừ tự động.

### Các câu hỏi mở & Điểm chưa xác định

- `[UNCERTAIN: Phòng ban thí điểm, danh sách Tag cho phép, khoảng thời gian quan sát và các ngưỡng số liệu cụ thể chưa được nêu tên]`: Chủ sở hữu kinh doanh và người phụ trách rollback phải cung cấp đầy đủ trước khi kích hoạt tự động hóa có giới hạn.
- `[CONFLICT: Kết quả của phase gọi hành động này là có thể đảo ngược (reversible), nhưng kế hoạch hiện tại cấm tự động gỡ bỏ]`: Coi tính có thể đảo ngược là việc khắc phục thủ công trên Admin, trừ khi một hành động mới được phê duyệt theo kế hoạch.

### Ma trận hợp đồng chức năng (Function contract matrix)

| Chức năng | Yêu cầu / Câu lệnh (endpoint) | Schema phản hồi / Bằng chứng | Ranh giới thẩm quyền |
|---|---|---|---|
| Đề xuất Tag | `POST /api/v1/operator/requests/{id}/tag-proposals` | Tham chiếu Request/Tag / revisions / bằng chứng → đề xuất / phán quyết allowlist | Sidecar gợi ý; Django xác thực ID và nhóm thử nghiệm |
| Thực thi Tag | `POST /api/v1/governance/proposals/{id}/approve` | Đề xuất / revision / idempotency → kết quả M2M/sổ cái cuối cùng | Chỉ `apply_existing_request_tag`; câu lệnh nguyên tử có khóa |
| Trạng thái / Công tắc ngắt | `GET /api/v1/operator/requests/{id}/tag-status` / cấu hình tắt | Trạng thái có phạm vi / thế hệ cờ → trạng thái đã áp dụng / đề xuất / đã tắt | Admin/chủ sở hữu thí điểm kiểm soát cờ; không có hành động gỡ bỏ |
