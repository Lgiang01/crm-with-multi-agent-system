---
phase: 6
title: "SPA và BFF Chỉ đọc cho Sales và Operator (Sales Operator SPA and BFF Read-Only)"
status: pending
priority: P1
effort: "8-12d"
dependencies: [5]
personas: [operator, sales, chief, task_employee, administrator]
release_gate: "không rò rỉ token/phạm vi dữ liệu, vượt qua kiểm tra cookie/CSRF production và bộ test trình duyệt responsive"
---

# Phase 06: SPA và BFF Chỉ đọc cho Sales và Operator (Sales Operator SPA and BFF Read-Only)

## Tổng quan (Overview)

Xây dựng ứng dụng Next.js chỉ đọc (read-only) cho hai không gian làm việc: "Công việc của tôi" (My Work) dành cho Sales và "Hộp thư đến" (Inbox) dành cho Operator. Django Admin tiếp tục là chốt chặn quản trị dự phòng (fallback); tuyệt đối không có trình duyệt nào gọi trực tiếp tới sidecar hoặc lưu giữ token API.

## Kết quả đạt được cho người dùng (User Outcome)

Sales xem được ngữ cảnh Deal và Request mà mình được cấp quyền; Operator xem được hàng đợi các Request đang chờ xử lý; cả hai đều có thể mở trực tiếp các bản ghi tương ứng trong giao diện Django Admin hiện có mà không phát sinh bất kỳ thao tác thay đổi dữ liệu nào.

---

## Tóm lược Gói thực thi Giai đoạn I (Stage I Execution Packet)
- **Kết quả đầu ra (Outcome):** Nhân viên nội bộ xem kết quả đọc, bản thảo và proposal trên giao diện đánh giá nội bộ; chưa kích hoạt external send.
- **Điều kiện tiên quyết (Prerequisite):** Phase 03–05 hoàn thành.
- **Ranh giới kiến trúc (Boundary):** Django kiểm tra lại quyền hạn actor và phạm vi đối tượng; dữ liệu sidecar chỉ dùng để hiển thị cho đến khi được duyệt qua đường dẫn chính thức.
- **Khối lượng công việc (Work):** Giao diện tối giản trên Admin/BFF theo dõi run status, evidence, citation, release, chính sách và audit cuối cùng; đánh giá chạy bóng (shadow evaluation) trên fixtures đã duyệt; chỉ ghi nhận human handoff.
- **Cổng nghiệm thu (Gate):** Test ACL và khử PII trên UI; reject không ghi DB; handoff khóa tính năng tự động xuất kết quả; hoàn tất xác minh trên trình duyệt và kiểm thử tắt chạy bóng thành công.
- **Cơ chế Rollback:** Vô hiệu hóa view/release mà không cần rollback dữ liệu nghiệp vụ CRM.

---

## Yêu cầu cốt lõi (Requirements)

- Danh tính và token của BFF chỉ tồn tại trên máy chủ (server-only); tuyệt đối không lưu trữ trong browser storage (localStorage/sessionStorage) hay trả về trong response mạng.
- Django nạp lại và xác thực quyền hạn của actor trên đối tượng trong mỗi request.
- Bề mặt trình duyệt môi trường production bắt buộc phải cấu hình bảo mật nghiêm ngặt cho Django session, CSRF, HTTPS và reverse-proxy.

## API và Tầng BFF (API and BFF)

| Hợp đồng | Mục đích |
| --- | --- |
| Trao đổi token BFF (Token exchange) | Token ngắn hạn chỉ lưu trên server |
| `GET /workspace/bootstrap` | Phạm vi quyền hạn, cờ tính năng, điều hướng |
| `GET /workspace/deals` | Tóm tắt các Deal thuộc sở hữu / đồng sở hữu |
| `GET /workspace/requests` | Danh sách các Request đang chờ xử lý trong phạm vi |
| `GET /workspace/{type}/{id}` | Ngữ cảnh đọc + liên kết sâu (deep link) tới Admin |

Token gắn kết các thông tin: issuer / audience / authorized-party, actor, phiên bản session, thời hạn hết hạn, nonce, thế hệ xoay vòng / thu hồi / ngắt khẩn cấp. Tuyệt đối không mở bất kỳ route thay đổi dữ liệu (mutation) nào trong phase này.

## Cơ sở dữ liệu (Database)

Bản ghi liên kết BFF mục tiêu: mã băm/ID token, actor, issuer/audience/azp, hạn dùng, nonce, phiên bản session và trạng thái thu hồi. Tuyệt đối không tạo thêm kho lưu trữ dữ liệu CRM trùng lặp.

## Sidecar

Vô hiệu hóa hoàn toàn đối với trình duyệt và BFF. Không có đề xuất hay thực thi công cụ nào. Huy hiệu tri thức (knowledge badge) phải đợi đến Phase 09.

## Giao diện & Trải nghiệm người dùng (UI/UX)

- Next.js App Router Server Components nạp dữ liệu qua BFF; Client Components phụ trách các bộ lọc và bảng điều khiển.
- Sales: Danh sách Deal, giai đoạn (stage), bước tiếp theo, người phụ trách, liên kết Admin, các trạng thái empty / loading / error.
- Operator: Danh sách Request đang chờ, nguồn/loại/trạng thái, chỉ cung cấp liên kết sang Admin.
- Responsive: 375px ẩn các cột phụ sau route chi tiết; 768px hiển thị chia đôi màn hình (split layout); 1024px+ hiển thị bàn làm việc cô đọng (dense workbench).
- Khả năng tiếp cận (A11y): Phân cấp tiêu đề (headings), liên kết bỏ qua (skip link), bảng ngữ nghĩa, chỉ báo focus rõ ràng, `role=alert`, trạng thái kết hợp văn bản + biểu tượng.

## Hợp đồng Sự kiện và Ghi log (Events and Logs)

`workspace_loaded`, `filter_changed`, `record_opened`, `admin_link_followed`, `bff_error_shown`, sự kiện trao đổi token và kết quả từ downstream. Lan truyền đầy đủ correlation / causation / trace chuẩn tắc; tuyệt đối không đưa token hay thông tin định danh cá nhân (PII) vào log đo lường UI.

## Kế hoạch kiểm thử (Test Plan)

- Unit: Xác thực issuer/audience/azp/session/nonce/xoay vòng/thu hồi của token, bộ ánh xạ response, các trạng thái UI.
- Contract: Kiểm tra tính tương thích phiên bản DTO/schema giữa BFF ↔ Django.
- Integration: Kết quả Deal/Request có phạm vi chuẩn xác và công tắc ngắt khẩn cấp theo audience.
- Security: Xác thực origin/CSRF, giả mạo actor/bản ghi, phát lại token, đăng xuất/thu hồi quyền.
- Recovery: Sự cố mất kết nối BFF/Django, phản hồi một phần, chỉ cho phép retry an toàn với phương thức GET.
- Browser E2E: Không để lộ token, kiểm tra liên kết sâu Admin, kiểm tra hiển thị trên 375/768/1440, điều hướng bằng bàn phím.

## Tiêu chí Release (Release Gate)

Thiết lập `DEBUG=False`, bảo mật secret, bật HTTPS, cấu hình trusted host/proxy, bảo mật session/CSRF cookies, không rò rỉ phạm vi dữ liệu hay lộ token và kiểm tra thu hồi qua kill-switch thành công.

## Phương án Quay lui (Rollback)

Thu hồi liên kết audience của BFF, sau đó tắt route/proxy của SPA. Không cần quay lui dữ liệu nghiệp vụ.

---

## Chi tiết gói thực thi (Detailed Execution Packet)

### Quyết định Khởi tạo dự án (Bootstrap decision)

Hiện tại trong repository chưa có `package.json`, ứng dụng Next.js hay BFF. Trước khi bắt tay vào code, phải lựa chọn và ghi nhận vị trí đặt SPA (khuyến nghị: thư mục `frontend/` như một package Next.js App Router độc lập), phiên bản Node/package-manager, lockfile, đầu ra build, đường dẫn reverse-proxy và các câu lệnh CI/trình duyệt. Tuyệt đối không tạo frontend thứ hai bên trong template của Django. Giữ nguyên Admin hiện có làm phương án dự phòng cho đến khi package mới vượt qua release gate.

### Luồng Xử lý Yêu cầu của BFF (BFF request flow)

Trình duyệt chỉ nhận các cookie session và CSRF dạng same-site. Một Server Component hoặc Route Handler sẽ đổi session Django lấy một liên kết BFF ngắn hạn, chỉ lưu trữ mã băm/tham chiếu token ở phía server, gọi các endpoint đọc có phạm vi của Django và ánh xạ kết quả sang DTO giao diện. Suy luận lại phạm vi quyền actor/đối tượng trong từng request; phiên bản liên kết/session cũ sẽ trả về `401/SESSION_REVOKED`, không bao giờ trả về dữ liệu trong bộ nhớ cache. Các lệnh GET có thể retry an toàn; không có endpoint ghi nào được ủy quyền trong phase này.

### Hợp đồng Đọc dữ liệu (Read contracts)

`workspace/bootstrap` trả về loại dashboard, các cờ năng lực, nhãn phạm vi đã bản địa hóa, điều hướng và các trạng thái release/unavailable. `deals` chỉ trả về các Deal thuộc sở hữu hoặc đồng sở hữu có phạm vi phía server kèm theo metadata giai đoạn, các trường bước tiếp theo, loại tiền tệ và URL Admin được cấp phép. `requests` trả về các Request đang chờ trong phạm vi kèm nguồn/loại/trạng thái và URL Admin được cấp phép. Phản hồi chi tiết bao gồm mốc thời gian dữ liệu và trạng thái rõ ràng: `empty`, `unavailable`, `forbidden` hoặc `error`. Không có phản hồi nào chứa token truy cập hay các bản ghi không liên quan.

### Quy chuẩn Hiện thực Giao diện (UI implementation rules)

Tái sử dụng các design token và quy ước đa ngôn ngữ (i18n) hiện có của Admin/dashboard; thay thế bản prototype dashboard có số liệu KPI/pipeline hard-code chưa commit bằng các giá trị lấy từ API hoặc trạng thái `unavailable` trước khi tuyên bố sẵn sàng cho production. Triển khai Không gian làm việc Sales, Hộp thư đến Operator, khung tải (skeleton), trạng thái rỗng, trạng thái lỗi server, huy hiệu phạm vi, nút đặt lại bộ lọc, liên kết sâu Admin và bố cục chuyển từ bảng sang dạng thẻ trên mobile. Sử dụng tiêu đề/bảng ngữ nghĩa, liên kết bỏ qua, kiểu dáng focus-visible, vùng thông báo trạng thái/lỗi `aria-live` và các bộ lọc thao tác được bằng bàn phím. Ở kích thước 375px, ẩn các cột phụ sau route chi tiết; ở 768px dùng bố cục chia đôi; ở 1440px giới hạn độ rộng nội dung.

### Bằng chứng Bảo mật và Trình duyệt (Security & browser evidence)

Chạy `manage.py check --deploy` với các thiết lập HTTPS/proxy/cookie chuẩn production, kiểm tra CSRF origin, cookie bảo mật, trusted hosts và thu hồi qua kill-switch. Các bài kiểm tra trình duyệt khẳng định: không có token trong localStorage/sessionStorage, DOM, thân phản hồi mạng hay URL; các URL truy cập chéo phòng ban hoặc bản ghi giả mạo đều nhận kết quả từ chối; các liên kết dự phòng Admin bảo tồn đúng hành vi phân quyền hiện hữu. Bổ sung bộ chạy test unit/contract frontend và cấu hình Playwright vì hiện codebase chưa có.

---

## Gói hoàn chỉnh chức năng (Function Completeness Packet)

### Danh mục chức năng (Function inventory)

| Chức năng | Personas | Kết quả độc lập / Điều kiện Hoàn tất | Bằng chứng tối thiểu |
|---|---|---|---|
| BFF bootstrap / trao đổi token | Administrator, Operator, Sales, Chief, Task Employee | Session same-site ánh xạ sang liên kết server ngắn hạn mà không để lộ token ra trình duyệt | 6 unit, 4 contract, 6 integration, 7 security, 4 recovery, 3 browser cases |
| Mô hình đọc Sales My Work | Sales | Danh sách/chi tiết Deal thuộc sở hữu/đồng sở hữu theo phạm vi server kèm liên kết Admin có quyền | 5 unit, 3 contract, 5 integration, 6 security, 3 recovery, 3 browser cases |
| Mô hình đọc Operator Inbox | Operator | Hàng đợi/chi tiết Request đang chờ theo phạm vi phòng ban, không có nút bấm thay đổi dữ liệu | 5 unit, 3 contract, 5 integration, 6 security, 3 recovery, 3 browser cases |
| Điều hướng Dashboard / Deep link | Toàn bộ các persona đã xác thực | Điều hướng suy luận từ `available_apps`; các liên kết sâu bị cấm tiếp tục bị từ chối | 5 unit, 3 contract, 5 integration, 6 security, 3 recovery, 3 browser cases |

### Mục tiêu & Kết quả cần đạt

- Kết quả: Sales và Operator có thể hoàn thành tác vụ phân loại công việc hàng ngày ở chế độ chỉ đọc mà không bị rò rỉ phạm vi dữ liệu, trong khi Admin vẫn là phương án dự phòng hoạt động đầy đủ.
- Tiêu chí nghiệm thu: Chỉ các bản ghi được cấp phép mới hiển thị; URL giả mạo actor/bản ghi bị từ chối; không có token xuất hiện trong storage trình duyệt hay payload mạng; mọi trạng thái rỗng/không khả dụng đều trung thực và không xuất xưởng bất kỳ chỉ số KPI hard-code nào.
- Điều kiện Hoàn tất: Gói frontend, lockfile, fixture hợp đồng BFF, route triển khai và bằng chứng kiểm thử trình duyệt đều tồn tại; bản prototype dashboard chưa commit được thay thế hoặc vô hiệu hóa.

### Backend API

- BFF phía server cung cấp `GET /workspace/bootstrap`, `GET /workspace/deals`, `GET /workspace/requests`, `GET /workspace/{type}/{id}` qua hợp đồng same-site có phiên bản. Django suy luận lại quyền actor/đối tượng trong từng lần gọi.
- Việc trao đổi token gắn kết issuer/audience/azp, actor, phiên bản session, thời hạn, nonce và thế hệ thu hồi. Các lệnh gọi đọc có thể thử lại an toàn; không có proxy thay đổi dữ liệu nào trong phase này.
- Phản hồi sử dụng vỏ bọc chung kèm nhãn phạm vi, mốc thời gian dữ liệu, phân trang và trạng thái rõ ràng. Các lỗi `AUTH_REQUIRED`, `FORBIDDEN_SCOPE`, `STALE_REVISION` và `PROVIDER_UNAVAILABLE` được ánh xạ mà không để lộ bản ghi.

### Frontend & UI/UX

- Phân cấp route: `/workspace` bootstrap → `/workspace/sales` My Work → `/workspace/operator` Inbox → `/workspace/.../detail`; Server Components nạp dữ liệu qua BFF và Client Components quản lý bộ lọc/bảng điều khiển.
- Các trạng thái bắt buộc cho từng route: `loading` dạng skeleton; `empty` khi được cấp phép nhưng có 0 bản ghi; `unavailable` khi module mục tiêu chưa release; `forbidden` khi bị từ chối vai trò/đối tượng; `stale` khi không khớp session/revision; `degraded` khi BFF/Django bị sự cố một phần; `success` dữ liệu có phạm vi kèm timestamp; `ambiguous-error` kết quả GET không rõ ràng kèm khả năng tải lại an toàn, tuyệt đối không retry thay đổi dữ liệu.
- Sử dụng phân cấp component cho tiêu đề / bộ lọc / bảng / chi tiết / bằng chứng / liên kết admin, bảng ngữ nghĩa, skip link, chỉ báo focus, `aria-live`, nút bấm 44px và bố cục 375/768/1440. Tương tác AI chưa khả dụng cho đến các phase sau; không hiển thị thẻ hành động AI giả tạo.

### Thiết kế AI Agent

- Vai trò agent: Không có trong trình duyệt/BFF. Các route sidecar bị tắt; huy hiệu tri thức tiếp tục ở trạng thái `unavailable` cho đến Phase 09.
- BFF không có cơ chế chèn prompt/ngữ cảnh và không có registry công cụ. Công tắc ngắt khẩn cấp của nó sẽ thu hồi các liên kết audience; nó tuyệt đối không lưu dữ liệu CRM như một cache trùng lặp.

### Cơ sở dữ liệu

- Chỉ thêm metadata liên kết/session của BFF: mã băm/tham chiếu token, actor, issuer/audience/azp, thời hạn, nonce, phiên bản session và trạng thái thu hồi, có chỉ mục trên actor/expiry/revocation. Tuyệt đối không nhân bản các dòng Deal/Request.
- Seed fixtures hợp đồng frontend cho từng vai trò, hai phòng ban, owner/co-owner, Request chờ/không chờ và chi tiết bị cấm. Không thêm bất kỳ cột nghiệp vụ mới nào.

### Ghi log & Khả năng quan sát (Observability)

- FE ghi log route đã nạp, bộ lọc thay đổi, bản ghi được mở, liên kết Admin được theo dõi và chuyển đổi trạng thái/error-boundary chỉ kèm correlation ID theo phạm vi actor. BE ghi log trao đổi token, kết quả phân giải phạm vi và trạng thái downstream; token và PII tuyệt đối không bao giờ được ghi log. Log của agent không có hoặc bị tắt.
- Bao gồm các ID schema/release, traceparent/causation/correlation và mã trạng thái/lỗi an toàn trong cả log của BFF và Django.

### Kế hoạch kiểm thử (Test Plan)

- Các bộ test unit/contract độc lập của frontend kết hợp với các bài test integration/security/recovery của Django và test trình duyệt; số lượng tối thiểu theo bảng danh mục. Khẳng định trên thực tế mạng/storage không có token, kiểm tra kết quả truy vấn phạm vi và phản hồi liên kết sâu Admin.
- Sử dụng client có kiểm tra CSRF và fixtures thu hồi/phiên bản session; kiểm thử khôi phục bao gồm mất kết nối BFF/Django, phản hồi một phần và retry an toàn với lệnh GET.

### Khôi phục sự cố & Quay lui (Rollback & Recovery)

1. Thu hồi các liên kết audience / phiên bản session của BFF.
2. Tắt route/proxy của SPA và quay trở lại trang chủ Admin hiện có.
3. Chỉ dọn dẹp metadata/cache có phạm vi của BFF; không cần quay lui dữ liệu CRM.
4. Bảo tồn dữ liệu đo lường trình duyệt/lỗi mà không lưu giữ token hay thông tin khách hàng.

### Các câu hỏi mở & Điểm chưa xác định

- `[UNCERTAIN: Chưa có framework frontend / trình quản lý gói và đường dẫn triển khai]`: Lựa chọn một giải pháp trong biên bản quyết định kiến trúc (ADR) trước khi tạo thư mục `frontend/`.
- `[CONFLICT: Bản prototype dashboard hiện tại hiển thị các chỉ số hard-code trong khi tài liệu yêu cầu dữ liệu thực tế có phạm vi]`: Vô hiệu hóa hoặc thay thế bản prototype trước khi nghiệm thu Phase 06 Hoàn tất.

### Ma trận hợp đồng chức năng (Function contract matrix)

| Chức năng | Yêu cầu / Câu lệnh (endpoint) | Schema phản hồi / Bằng chứng | Ranh giới thẩm quyền |
|---|---|---|---|
| BFF bootstrap / token | `[TARGET] GET /workspace/bootstrap` kèm trao đổi token chỉ ở server | Phản hồi: loại dashboard/năng lực/điều hướng/phạm vi/trạng thái; không có token ở trình duyệt | Session server → liên kết BFF; Django kiểm tra lại actor |
| Sales My Work | `[TARGET] GET /workspace/deals?cursor=&filter=` / chi tiết | Phản hồi: tóm tắt Deal có phạm vi/chi tiết/liên kết Admin/timestamp dữ liệu | Phạm vi owner/co-owner + phòng ban từ Django |
| Operator Inbox | `[TARGET] GET /workspace/requests?cursor=&filter=` / chi tiết | Phản hồi: tóm tắt Request chờ có phạm vi/chi tiết/liên kết Admin | Quyền phòng ban/model của Operator; không có quyền ghi |
| Deep link / Điều hướng | `[TARGET] GET /workspace/{type}/{id}` | Phản hồi route được cấp quyền hoặc `FORBIDDEN_SCOPE`; không cấp quyền qua liên kết ẩn | Django Admin vẫn là chốt kiểm tra quyền cuối cùng |

### Tương thích với Dashboard và Tính năng Tìm kiếm Hiện có

Lớp vỏ chỉ đọc (read-only shell) phải bảo tồn `available_apps`, thứ tự ưu tiên vai trò, tìm kiếm theo ID (`ID1234`), tìm kiếm ticket (`ticket:<ticket>`), các bộ đếm, lọc/sắp xếp, trợ giúp/tooltips, nhắc việc và các liên kết sâu Admin. Các thẻ trên dashboard được suy luận từ server và có thể hiển thị trạng thái `empty` hoặc `unavailable`; các số liệu mẫu trong tài liệu không phải là fixture production. Các liên kết Chat nội bộ và nhắc việc tiếp tục ở chế độ chỉ đọc cho đến khi gói thay đổi dữ liệu của riêng chúng được phê duyệt.
