---
phase: 15
title: "Các Luồng Tích hợp Ngoài bị Hoãn (Deferred External Tracks)"
status: pending
priority: P3
effort: "các chương trình được phê duyệt riêng"
dependencies: [13]
personas: [customer_external, operator, sales, chief, administrator]
release_gate: "kế hoạch độc lập mới được phê duyệt kèm đầy đủ bằng chứng bảo mật, E2E, vận hành và quay lui"
---

# Phase 15: Các Luồng Tích hợp Ngoài bị Hoãn (Deferred External Tracks)

## Tổng quan (Overview)

Tuyệt đối không có bất kỳ hành động triển khai mã nguồn nào trong phase này. Các mảng Marketing, VoIP và Tri thức cộng đồng / toàn cục (global/community knowledge) đều bắt buộc phải có một kế hoạch độc lập được phê duyệt riêng, có người chịu trách nhiệm, hợp đồng dịch vụ ngoài, rà soát an toàn bảo mật, giao diện người dùng / kiểm thử E2E và kịch bản vận hành (runbook) chi tiết.

## Kết quả đạt được cho người dùng (User Outcome)

Không có tính năng nào được phát hành từ phase này. Phase này giữ cho Marketing, VoIP và tri thức cộng đồng/toàn cục nằm ngoài chuỗi thực thi đang kích hoạt cho đến khi mỗi luồng sở hữu một kế hoạch bàn giao độc lập đã được rà soát bảo mật và phê duyệt riêng.

## Yêu cầu cốt lõi (Requirements)

- Tuyệt đối không bắt đầu bất kỳ thao tác thay đổi dữ liệu đối ngoại, bộ kết nối nhà cung cấp, endpoint mới hay triển khai giao diện nào chỉ từ phase này.
- Mỗi luồng phải tự định nghĩa backend/API, database, sidecar, UI/UX, sự kiện/log, các bài kiểm thử unit / contract / integration / E2E / security / recovery, tiêu chí release gate và phương án quay lui trong kế hoạch riêng của nó.
- Hành vi của bộ gửi / nhà cung cấp CRM hiện có tiếp tục giữ vai trò có thẩm quyền cho đến khi có bằng chứng thay thế đạt chuẩn.

---

## Luồng A: Marketing (UC17–18)

### Mục tiêu (Goal)

Soạn thảo phân khúc / nội dung gửi; tiến trình gửi thư hiện có chỉ thực thi đối với ảnh chụp bất biến (immutable snapshot) đã được phê duyệt.

### Công việc Bắt buộc (Required Work)

- Tiêu chí phân khúc có phạm vi từ server; không tự bịa ra trường phân tầng hay trường chặn gửi.
- Ảnh chụp bao gồm: chủ sở hữu/tài khoản, mã băm/số lượng người nhận, kết quả kiểm tra hủy đăng ký/danh sách đen, nội dung/tệp đính kèm/revision template hiển thị cuối cùng, danh tính người phê duyệt và khóa idempotency của chiến dịch.
- Các model hiện có `MailingOut`, `MassContact`, `EmlAccountsQueue` tiếp tục giữ thẩm quyền cho đến khi có bằng chứng về rào chắn ghi outbox và phát lại an toàn.

### Bằng chứng / Gate / Quay lui (Evidence/Gate/Rollback)

Kiểm thử phạm vi chủ sở hữu, từ chối nhận thư (opt-out), trôi dạt ảnh chụp (snapshot drift), phát trùng lặp, đối soát tiến trình gửi và từ chối gửi. Dừng bộ kết nối / cấu hình; tuyệt đối không bao giờ phát lại cho người nhận chưa chắc chắn.

---

## Luồng B: VoIP (UC15–16)

### Mục tiêu (Goal)

Xem ngữ cảnh người gọi ở chế độ chỉ đọc, sau đó sinh bản nháp bản ghi âm cuộc gọi; chỉ thay đổi dữ liệu CRM khi có sự phê duyệt của con người.

### Công việc Bắt buộc (Required Work)

Xác minh chữ ký / IP → Sự kiện/cuộc gọi duy nhất → Đưa vào hàng đợi an toàn chống phát lại → Bản ghi âm/bản ghi chữ đã được ẩn danh → Tra cứu/bản nháp được cấp quyền → Phê duyệt. Bắt buộc phải rà soát: sự đồng ý của khách hàng, thời hạn lưu trữ, model chuyển giọng nói thành văn bản (STT), chất lượng, tính pháp lý và tải hệ thống.

### Bằng chứng / Gate / Quay lui (Evidence/Gate/Rollback)

Kiểm thử chữ ký không hợp lệ, phát lại, sai định dạng, phân quyền, ẩn danh dữ liệu, thử lại của provider, không thay đổi dữ liệu và kiểm thử tải. Công tắc ngắt khẩn cấp bộ kết nối; không phát lại các cuộc gọi không chắc chắn.

---

## Luồng C: Tri thức Toàn cục / Cộng đồng (UC09)

### Mục tiêu (Goal)

Chỉ xem xét các phương pháp Global / Leiden / Community sau khi độ an toàn của truy xuất cục bộ (local retrieval) đã được chứng minh đầy đủ.

### Công việc Bắt buộc (Required Work)

Phê duyệt kho ngữ liệu độc lập, schema báo cáo/cộng đồng, chính sách phạm vi, ngân sách chi phí, rà soát DPA / quyền riêng tư, dữ liệu đánh giá và cơ chế chuyển tiếp phân tầng.

### Bằng chứng / Gate / Quay lui (Evidence/Gate/Rollback)

Kiểm thử rò rỉ dữ liệu, tóm tắt cũ, thu hồi quyền, chi phí, độ trễ và quay lui con trỏ. Không mở endpoint hay giao diện trước khi được phê duyệt; thao tác tắt con trỏ/cấu hình phải bảo tồn toàn bộ bằng chứng.

---

## Quy tắc Chung (Common Rule)

Giao diện đã xây dựng ở các phase trước không cấp phép tự động bắt đầu bất kỳ luồng nào ở đây. Mỗi luồng đều cần một kế hoạch phê duyệt mới, có tên người phụ trách bảo mật / nghiệp vụ, kiểm thử E2E trình duyệt, kịch bản vận hành và gate bàn giao rõ ràng.

---

## Chi tiết gói thực thi cho các kế hoạch tương lai

Phase 15 là một ranh giới phê duyệt, không phải một sprint triển khai giữ chỗ. Khi một luồng được cấp phép, bắt buộc phải tạo một kế hoạch riêng sao chép gói sau và điền đầy đủ mọi mục trước khi viết code:

- **Kết quả sản phẩm / Persona:** Actor chính xác, tác động tới khách hàng, trạng thái triển khai ban đầu và ranh giới an toàn vĩnh viễn.
- **Điểm neo hiện trạng (AS-IS):** Các file hiện tại, hợp đồng provider, hàng đợi, model, test và các lỗ hổng về quyền / phát lại đã biết.
- **Backend / API:** Các DTO chiều vào/ra có phiên bản, xác thực/chữ ký, idempotency key, bộ phân giải phạm vi, bảng phân loại lỗi, quy tắc tần suất/thời hạn/thử lại và hành vi không tác dụng phụ khi dữ liệu sai định dạng.
- **Cơ sở dữ liệu:** Định danh sự kiện/tin nhắn từ provider, nguồn/revision bất biến, sự đồng thuận/thời hạn lưu trữ, outbox/sổ cái, ràng buộc duy nhất, chỉ mục và migration/backfill/quay lui.
- **Sidecar / Agent:** Ngữ cảnh tối thiểu đã làm sạch, registry công cụ, provider/model/release, hành vi kiểm soát của con người, lưu trữ checkpoint và phòng thủ prompt injection.
- **UI / UX:** Giao diện quản trị Admin cùng giao diện nhân sự, các trạng thái loading/empty/blocked/degraded/ambiguous, bằng chứng/diff, xác nhận, a11y, đa ngôn ngữ và bằng chứng trình duyệt responsive.
- **Sự kiện / Logs:** Vỏ bọc chuẩn tắc, quyền sở hữu producer/consumer, phân loại ẩn danh, ID correlation/causation/trace, loại trừ PII, lưu trữ và dashboard cảnh báo.
- **Kiểm thử / Gates:** Unit, contract, integration, concurrency, security, privacy, recovery, đánh giá tải/chất lượng và browser E2E với các ngưỡng cụ thể.
- **Vận hành / Quay lui:** Người phụ trách, công tắc dừng khẩn cấp, xoay vòng chứng thực provider, sao lưu/phục hồi, cách ly phát lại, xử lý tác động đối ngoại mơ hồ và bằng chứng bắt buộc để mở rộng nhóm người dùng.

Các nguyên tắc bất biến riêng biệt cho từng luồng: Marketing phải đóng băng một ảnh chụp đã duyệt về nội dung / danh sách chặn / người nhận trước khi tiến trình gửi thư cũ phát lệnh; VoIP phải xác minh chữ ký / IP và tính duy nhất của sự kiện provider trước khi đưa vào hàng đợi và bắt buộc con người duyệt thay đổi CRM; Tri thức toàn cục/cộng đồng phải sử dụng kho ngữ liệu được cấp phép độc lập và được rà soát con trỏ/đánh giá/chi phí. Tuyệt đối không kích hoạt route, bộ kết nối provider hay giao diện chỉ vì một phase trước đó đã tạo một vị trí điều hướng trống.

---

## Gói hoàn chỉnh chức năng (Function Completeness Packet)

### Danh mục chức năng (Function inventory)

| Chức năng | Personas | Kết quả độc lập / Điều kiện Hoàn tất | Bằng chứng tối thiểu |
|---|---|---|---|
| Soạn thảo phân khúc / nội dung Marketing | Administrator, Chief, Sales | Bản nháp có phạm vi kèm bằng chứng danh sách chặn; không gây thay đổi tiến trình gửi | 5 unit, 3 contract, 5 integration, 6 security, 3 recovery, 2 browser cases trong kế hoạch tương lai |
| Phát lệnh chiến dịch Marketing | Chief, Administrator, Khách hàng / Bên ngoài | Ảnh chụp phê duyệt được đóng băng và tiến trình gửi cũ phát lệnh an toàn chống phát lại | 6 unit, 4 contract, 7 integration, 8 security, 6 recovery, 3 browser cases trong kế hoạch tương lai |
| Bật thông tin người gọi / Bản nháp ghi âm VoIP | Operator, Sales, Khách hàng / Bên ngoài | Sự kiện provider đã xác minh và bản nháp được cấp quyền; không thay đổi CRM khi chưa duyệt | 6 unit, 4 contract, 7 integration, 8 security, 6 recovery, 3 browser cases trong kế hoạch tương lai |
| Tri thức toàn cục / cộng đồng | Sales, Operator, Chief, Administrator | Kho ngữ liệu / con trỏ / đánh giá được cấp phép độc lập; không vượt qua ACL cục bộ | 6 unit, 4 contract, 7 integration, 8 security, 6 recovery, 3 browser cases trong kế hoạch tương lai |

### Mục tiêu & Kết quả cần đạt

- Kết quả: Không có tính năng Phase 15 nào được phát hành. Mỗi luồng trong tương lai nhận một kế hoạch độc lập được duyệt với kết quả đo lường được, người phụ trách, gói chi tiết API/DB/agent/UI/log/test/recovery và gate riêng.
- Tiêu chí nghiệm thu: Không kích hoạt bộ kết nối ngoài, provider, route, giao diện hay thay đổi dữ liệu nào từ phase này; hành vi của tiến trình gửi thư / VoIP hiện có tiếp tục giữ vai trò thẩm quyền.
- Điều kiện Hoàn tất: Kế hoạch mới được phê duyệt, có tên người phụ trách bảo mật / kinh doanh / rollback, bằng chứng trình duyệt, kịch bản vận hành và các ngưỡng phát hành cho luồng đã chọn.

### Backend API

- Không có endpoint Phase 15 nào hoạt động. Các kế hoạch tương lai phải chỉ định rõ chữ ký/xác thực, method/path, request/response DTO, idempotency, phạm vi, tần suất/thời hạn/thử lại và vỏ bọc lỗi dùng chung trước khi viết code.
- API phát chiến dịch Marketing, tiếp nhận sự kiện VoIP và kho ngữ liệu cộng đồng phải dừng xử lý ngay lập tức (fail-closed) khi dữ liệu sai định dạng / trùng lặp / không được phép; các tác động bên ngoài chưa chắc chắn trở thành `NEEDS_ATTENTION`, tuyệt đối không thử lại mù quáng.

### Frontend & UI/UX

- Trạng thái UI hiện tại là `unavailable` cho cả ba luồng; không hiển thị các nút kêu gọi hành động giữ chỗ giả vờ như tính năng đã hoàn thành. Các kế hoạch tương lai phải định nghĩa phân cấp component/trang, bằng chứng/phê duyệt và tương tác kiểm soát của con người.
- Bắt buộc phải có đủ 8 trạng thái trong từng kế hoạch tương lai: `loading`, `empty`, `unavailable`, `forbidden`, `stale`, `degraded`, `success`, `ambiguous-error`; yêu cầu responsive 375/768/1440, phím tắt, focus và ARIA trước khi phát hành.

### Thiết kế AI Agent

- Không có công cụ/agent sidecar nào được kích hoạt bởi Phase 15. Các agent tương lai cho Marketing / VoIP / Tri thức Toàn cục phải chỉ định rõ system prompt, ngữ cảnh đã làm sạch, registry tĩnh, không truy cập DB/ORM/Admin/session của CRM, ranh giới checkpoint, công tắc ngắt khẩn cấp và ngân sách có giới hạn.
- `[UNCERTAIN: Hợp đồng provider, sự đồng thuận/lưu trữ, chất lượng model, khu vực/DPA và chi phí phụ thuộc vào từng luồng]`: Tuyệt đối không suy diễn cam kết của provider từ các tài liệu hiện tại.

### Cơ sở dữ liệu

- Không tạo bảng mới hay migration nào cho Phase 15. Marketing tương lai phải dùng một ảnh chụp phê duyệt bất biến; VoIP phải dùng định danh cuộc gọi/sự kiện provider duy nhất, tham chiếu ghi âm/bản ghi chữ và chính sách lưu trữ; Tri thức Toàn cục phải sử dụng các bảng kho ngữ liệu / con trỏ / đánh giá được cấp phép độc lập.
- Các thành phần hiện có: `MailingOut`, `MassContact`, `EmlAccountsQueue`, Zadarma webhook và `Paragraph`/`Product` cục bộ tiếp tục là nguồn chân lý cho đến khi kế hoạch tương lai vượt qua bằng chứng migration/tương đương.

### Ghi log & Khả năng quan sát (Observability)

- FE chỉ ghi log trạng thái không khả dụng / điều hướng; không ghi dữ liệu thô của khách hàng hay provider. BE tương lai ghi log chữ ký/sự kiện/ảnh chụp/phê duyệt/phát lệnh/phát lại và Agent ghi log provider/công cụ/chính sách/đề xuất kèm các ID event / schema / release / correlation / causation / trace.
- Ẩn danh danh sách người nhận, số điện thoại, URL ghi âm, bản ghi chữ, thông tin xác thực, prompt và văn bản cộng đồng/riêng tư; định nghĩa thời hạn lưu trữ và kiểm toán theo từng người nhận/provider trước khi kích hoạt.

### Kế hoạch kiểm thử (Test Plan)

- Không có bài kiểm thử tính năng đang hoạt động nào đóng vai trò release gate trong Phase 15. Mỗi kế hoạch tương lai bắt buộc phải đáp ứng số lượng tối thiểu trong danh mục chức năng và bao gồm các ca kiểm thử unit, contract, integration/transaction, security/prompt-injection/replay, recovery/provider mơ hồ và browser thực tế.
- Marketing phải kiểm thử hủy đăng ký / danh sách đen / nội dung đóng băng / phát lại; VoIP kiểm thử chữ ký / IP / phát lại / ẩn danh / phê duyệt của con người; Tri thức Toàn cục kiểm thử ACL / thu hồi / dữ liệu cũ / chi phí / độ trễ / quay lui con trỏ.

### Khôi phục sự cố & Quay lui (Rollback & Recovery)

1. Duy trì trạng thái vô hiệu hóa cho từng luồng và bảo tồn hành vi của nhà cung cấp/tiến trình gửi hiện có.
2. Đối với một luồng đã được phê duyệt trong tương lai, phải định nghĩa rõ công tắc ngắt thông tin xác thực, dừng bộ kết nối, quay lui ảnh chụp/con trỏ và cách ly tác động mơ hồ trước khi kích hoạt.
3. Tuyệt đối không bao giờ phát lại tự động cho người nhận, cuộc gọi hay tin nhắn bên ngoài chưa chắc chắn.
4. Bảo tồn dữ liệu kiểm toán / bằng chứng bất biến theo đúng chính sách lưu trữ / lưu giữ pháp lý.

### Các câu hỏi mở & Điểm chưa xác định

- `[UNCERTAIN: Chưa có luồng nào có chủ sở hữu được duyệt, hợp đồng provider, chính sách đồng thuận/lưu trữ, SLO hay nhóm thử nghiệm triển khai]`: Phase 15 tiếp tục ở trạng thái bị hoãn.
- `[CONFLICT: Tài liệu marketing/VoIP mô tả các tích hợp mục tiêu trong khi mã nguồn chỉ chứng minh hành vi của tiến trình gửi/webhook hiện tại]`: Hành vi hiện tại tiếp tục giữ vai trò có thẩm quyền cho đến khi một kế hoạch mới được phê duyệt.

### Ma trận hợp đồng chức năng (Function contract matrix)

| Chức năng | Yêu cầu / Câu lệnh (endpoint tương lai) | Yêu cầu schema phản hồi / Bằng chứng | Ranh giới thẩm quyền trước khi có phê duyệt riêng |
|---|---|---|---|
| Soạn thảo / phát lệnh Marketing | `[UNCERTAIN: route tương lai]` | Bản nháp phân khúc/nội dung; kết quả phát lệnh ảnh chụp đã đóng băng kèm bằng chứng danh sách chặn | Tiến trình gửi hiện có giữ thẩm quyền; không có endpoint nào hoạt động |
| Bật thông tin người gọi / Bản ghi chữ VoIP | `[UNCERTAIN: route tương lai]` | Sự kiện provider đã ký / tham chiếu cuộc gọi → ngữ cảnh/bản nháp được cấp quyền | Không thay đổi CRM hay hành động bên ngoài trước khi con người duyệt |
| Tri thức toàn cục / cộng đồng | `[UNCERTAIN: route tương lai]` | DTO kho ngữ liệu / truy vấn / con trỏ / đánh giá kèm ACL riêng biệt | Không có kho ngữ liệu toàn cục hoặc vượt qua ACL cục bộ |

### Tương thích với Tài liệu Hướng dẫn bị Hoãn

Các kế hoạch Marketing tương lai bắt buộc phải bảo tồn: lựa chọn tài khoản gửi theo từng chủ sở hữu, cá nhân hóa HTML / revision template, URL hủy đăng ký, giới hạn tần suất gửi (rate limiting), danh sách đen / danh sách chặn, thống kê trả về (bounce) / mở thư / hủy đăng ký và hành vi của `MailingOut` / `MassContact` hiện có. Các kế hoạch VoIP tương lai phải bao phủ rõ ràng: cấu hình gọi/kết nối trên trình duyệt của Zadarma, webhook kết thúc cuộc gọi có ký số, bật thông tin người gọi (screen-pop), xử lý ghi âm / `NOTIFY_RECORD`, sự đồng thuận bản ghi chữ / ẩn danh dữ liệu và các liên kết trình nhắn tin mạng xã hội (Zalo / WhatsApp / Telegram / Viber) chỉ sau khi có sự chấp thuận về nhà cung cấp và bảo mật. Đây là các yêu cầu tài liệu dành cho các kế hoạch tương lai, không phải các năng lực được kích hoạt tại phase này.
