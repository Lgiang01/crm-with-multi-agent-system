# Personas, kịch bản sử dụng và các cổng nghiệm thu

## Trạng thái

**Đặc tả sản phẩm MỤC TIÊU (TARGET) — chưa triển khai.** Personas biểu đạt nhu cầu nghiệp vụ, không phải vai trò phân quyền hệ thống. Mọi thẩm quyền thực thi phải được ánh xạ vào tác nhân đã xác thực, nhóm người dùng, quyền sở hữu và phân quyền trên đối tượng hiện hữu.

## 1. Persona và cơ chế phân quyền

| Persona | Nhu cầu nghiệp vụ | Nguồn thẩm quyền (không dựa vào tên persona) |
|---|---|---|
| Quản trị viên (Administrator) | Vận hành nền tảng / tri thức / các bản release | `superuser` / `superoperator` kết hợp chính sách admin rõ ràng |
| Lãnh đạo (Chief/Executive) | Phê duyệt các hành động nghiệp vụ theo phạm vi và xem báo cáo | Nhóm `chiefs`, phạm vi đối tượng, quy tắc lựa chọn phòng ban |
| Điều phối viên (Operator) | Tiếp nhận và xử lý yêu cầu thương mại (Request) | Nhóm `operators` thuộc phòng ban tương ứng |
| Nhân viên kinh doanh (Sales) | Xử lý các Deal do mình sở hữu hoặc đồng sở hữu | Chủ sở hữu / đồng sở hữu kết hợp hàm kiểm tra quyền hiện có |
| Nhân viên thực hiện task (Task employee) | Thực thi công việc được giao | Người chịu trách nhiệm / chủ sở hữu / đồng sở hữu / quyền dự án |
| Khách hàng bên ngoài (Customer) | Tương tác qua kênh công khai (chat/social/form) | Định danh kênh và chính sách hội thoại tường minh |

Middleware hiện tại trích xuất các vai trò như `superoperators`, `operators`, `chiefs`, `managers`, `accountants`, `task_operators`, và `department heads`: `common/utils/usermiddleware.py:74`. Tên nhãn persona tuyệt đối không bao giờ được dùng làm căn cứ cấp quyền phê duyệt.

## 2. Các trạng thái triển khai phổ quát (Universal rollout states)

Mỗi kịch bản sử dụng (use case) tiến triển độc lập qua 5 trạng thái:

```text
READ_ONLY → SHADOW → DRAFT → APPROVAL → BOUNDED_AUTO
```

- **READ_ONLY (Chỉ đọc):** Không thay đổi dữ liệu; trả về kết quả có trích dẫn hoặc thông báo không có câu trả lời (no-answer).
- **SHADOW (Chạy bóng):** Chỉ tạo đề xuất và ghi log kiểm toán; quy trình hiện tại của con người vẫn là nguồn hành động chính.
- **DRAFT (Bản nháp):** Bản nháp hiển thị cho nhân viên xem xét; không thay đổi dữ liệu nghiệp vụ hoặc gửi ra bên ngoài.
- **APPROVAL (Phê duyệt):** Con người có thẩm quyền xác nhận hoặc từ chối một đề xuất bất biến.
- **BOUNDED_AUTO (Tự động có giới hạn):** Chỉ kích hoạt sau khi có đầy đủ bằng chứng kiểm thử theo năng lực cụ thể; các hành động rủi ro cao không bao giờ đủ điều kiện tự động hóa.

## 3. Ma trận kịch bản sử dụng (Use-case matrix)

| Mã UC | Năng lực | Trạng thái ban đầu | Ranh giới vĩnh viễn |
|---|---|---|---|
| 01 | Tiếp nhận qua mạng xã hội / webhook | SHADOW | Chỉ là mục tiêu; tính lũy nghiệm kênh trước khi lưu bền vững |
| 02 | Xếp hạng ứng viên trùng lặp | DRAFT | Người vận hành xác nhận trước khi gán / gộp |
| 03 | Chuyển đổi Request → Lead/Deal | APPROVAL | Khóa kiểm tra Request chưa có Deal |
| 04 | Chấm điểm Lead (lead scoring) | READ_ONLY | Các yếu tố giải thích / phiên bản model; không tự gắn tag/ghi dữ liệu |
| 05 | Chuyển giai đoạn Deal chưa kết thúc | APPROVAL | Phân quyền tác nhân/bản ghi, bằng chứng, sổ cái thực thi |
| 06 | Đóng Deal Thắng/Thua | APPROVAL | Tuyệt đối không tự động; nhận thanh toán tách biệt riêng |
| 07 | Truy vấn tự nhiên NLQ Analytics | READ_ONLY | Kế hoạch tổng hợp trong allowlist, dấu thời gian dữ liệu, phân phạm vi |
| 08 | Tri thức cục bộ về sản phẩm/chính sách | READ_ONLY | Trích dẫn nguồn theo ACL / phiên bản / chỉ mục |
| 09 | Tóm tắt tri thức toàn cục | Tạm hoãn (Deferred) | Bị loại trừ khỏi phạm vi GraphRAG-lite MVP |
| 10 | Khuyến nghị tương thích sản phẩm | DRAFT | Trích dẫn sự thật sản phẩm / chính sách đã được duyệt |
| 11 | Bóc tách tờ trình / ghi chú (Memo) | DRAFT | Quản lý xác nhận danh sách công việc trước khi tạo task |
| 12 | Xem tải công việc / quá hạn | READ_ONLY | Chỉ gợi ý cho đến khi có mô hình thẩm quyền chính thức |
| 13 | Bàn giao người thật (Human handoff) | APPROVAL khi phân công | Không tự động gửi tin ra ngoài sau khi chuyển quyền kiểm soát |
| 14 | Gợi ý câu trả lời thông minh | DRAFT | Nhân viên tự chỉnh sửa và gửi thủ công |
| 15 | Hiển thị cuộc gọi đến (Screen pop) | Tạm hoãn Phase 3B | Đo đạc độ trễ và cổng lũy nghiệm sự kiện |
| 16 | Gỡ băng / insight cuộc gọi thoại | Tạm hoãn Phase 3B | Con người phê duyệt trước khi biến đổi dữ liệu CRM |
| 17 | Phân khúc tiếp thị / soạn nháp copy | DRAFT | Danh sách chặn gửi (suppression) và phạm vi chủ sở hữu |
| 18 | Phát chiến dịch gửi thư hàng loạt | APPROVAL | Bản chụp phê duyệt đóng băng; tuyệt đối không tự động |
| - | Tin nhắn trực tiếp gửi khách hàng | Luôn là APPROVAL | Không có ngoại lệ tự động hóa; nhân viên gửi nội dung đã render |

## 4. Chính sách bàn giao người thật (Human handoff policy)

Kích hoạt khi: khách hàng yêu cầu trực tiếp, chính sách chặn, thiếu bằng chứng tri thức, phát hiện tín hiệu bảo mật, hoặc nhân viên chủ động tiếp quản. Bản ghi `HandoffCase` mục tiêu bắt buộc phải lưu trữ: định danh hội thoại, kênh, trạng thái, người/đội ngũ được phân công có thẩm quyền, lý do, phiên bản tóm tắt nguồn và kiểm toán chuyển đổi trạng thái.

Khi quyền kiểm soát của con người (`HUMAN_CONTROL`) bắt đầu:

1. Sidecar không được phép gửi tin nhắn ra bên ngoài;
2. Các gợi ý của AI chỉ ở dạng bản nháp hiển thị nội bộ;
3. Việc phân công và giải phóng quyền kiểm soát phải được xác thực và kiểm toán;
4. Tin nhắn xác nhận được duyệt (nếu chính sách sản phẩm cho phép) phải diễn ra **trước khi** chuyển giao quyền kiểm soát và được ghi log riêng biệt;
5. Việc tái kích hoạt AI phải là hành động chủ động, tường minh từ nhân viên.

## 5. Yêu cầu giao diện (UX requirements)

Giao diện nhân viên bắt buộc phải hiển thị: diff của đề xuất, bằng chứng nguồn, phạm vi tác nhân/bản ghi, phân loại rủi ro, phiên bản hợp đồng/release, hành động phê duyệt/từ chối, và kết quả kiểm toán/thực thi cuối cùng. Tuyệt đối không bao giờ hiển thị trạng thái thành công cho đến khi sổ cái thực thi của Django ghi nhận kết quả cuối cùng.

Hiển thị cuộc gọi đến (screen pop), khung chat trực tiếp, biểu đồ, dashboard và cảnh báo WebSocket là các giao diện mục tiêu. Các giá trị hiệu năng cần có baseline, khối lượng công việc, phân vị (percentile) và định nghĩa công cụ đo đạc trước khi trở thành cam kết SLO.

## 6. Bộ kiểm thử nghiệm thu (Acceptance suite)

Mỗi đợt phát hành Use Case đòi hỏi kịch bản chạy suôn sẻ (happy path) **kèm theo** các trường hợp kiểm chứng bằng chứng sau:

| Chốt chặn | Bằng chứng bắt buộc |
|---|---|
| Phân quyền (Authorization) | Tác nhân từ session server không thể truy cập phòng ban/đối tượng khác |
| Tính lũy nghiệm (Idempotency) | Sự kiện trùng lặp hoặc phê duyệt 2 lần trả về kết quả đã lưu, không ghi lặp |
| Phê duyệt (Approval) | Từ chối không gây ra thao tác ghi; xác nhận claim duyệt là nguyên tử |
| Bằng chứng (Evidence) | Nguồn bị thiếu hoặc lỗi thời sẽ chặn đề xuất thay đổi dữ liệu |
| Đầu ra bên ngoài | Văn bản do AI tạo ra duy trì ở dạng nháp cho đến khi được duyệt gửi |
| Kiểm toán (Audit) | Lưu trữ đầy đủ ID đề xuất, quyết định, thực thi và tương quan (correlation) |
| Phục hồi (Recovery) | Timeout sau khi ghi dữ liệu không rõ ràng sẽ chuyển thành `NEEDS_ATTENTION` |
| Bảo mật thông tin (Privacy) | Log, checkpoint, context của provider và fixture đánh giá được làm sạch PII |

## 7. Các mục tiêu sản phẩm có thể đo lường (Measurable product targets)

Tuyệt đối không hứa hẹn thời gian phản hồi, độ chính xác, mức tăng trưởng, tỷ lệ gửi thành công, tránh bộ lọc spam hay tiết kiệm nhân lực trước khi đo lường thực tế. Mỗi chỉ số SLO trong tương lai bắt buộc phải nêu rõ: phase, khối lượng công việc, phân vị, môi trường, khoảng thời gian lấy mẫu, người chịu trách nhiệm và hành động khi có cảnh báo.

## Tài liệu tham khảo (References)

- [Kiến trúc tổng thể (Master architecture)](multi_agent_crm_upgrade_specification.md)
- [Modules và luồng dữ liệu (Modules and flows)](modules_and_dataflows.md)
- [Đặc tả năng lực Agent (Capability specs)](agents/README.md)
