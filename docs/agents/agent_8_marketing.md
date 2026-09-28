# Agent 8 — Tiếp thị và gửi thư hàng loạt (Marketing and massmail)

## Trạng thái (Status)

**MỤC TIÊU (TARGET), tạm hoãn sau đợt bàn giao agent ban đầu.** Hệ thống gửi massmail hiện tại là một workflow chạy theo luồng (thread-based) của CRM, chưa phải Celery hay dịch vụ AI.

## Các điểm neo HIỆN TRẠNG (AS-IS anchors)

- Model chiến dịch (Campaign model): `massmail/models/mailing_out.py`.
- Model nội dung (Content model): `massmail.models.EmlMessage`.
- Bộ gửi (Sender): `massmail/utils/sendmassmail.py:82` với giới hạn tài khoản hàng ngày và khoảng nghỉ ngẫu nhiên 15–35 giây.
- Cơ chế hủy đăng ký (Unsubscribe) đặt `MassContact.massmail=False` và người nhận `massmail=False`: `massmail/views/unsubscribes.py:7`.
- Mailing Admin kiểm soát việc tạo/cấu hình: `massmail/site/mailingoutadmin.py:63`.

## Vai trò LangGraph

Agent 8 là node deferred chỉ tạo audience criteria/copy draft. Django tải segment trong scope và suppression state hiện hữu; sidecar không nhận recipient list/raw PII, không chọn SMTP account, không dispatch campaign hay thay pacing. Bất kỳ campaign proposal nào phải tạo immutable approval snapshot ngoài graph và vô hiệu khi content/segment thay đổi.

## Phạm vi mục tiêu ban đầu (Initial target scope)

AI chỉ có thể đề xuất tiêu chí tệp đối tượng (audience criteria) và bản nháp nội dung (copy drafts). AI không thể tạo/gửi chiến dịch, chọn tài khoản SMTP, thay đổi nhịp độ gửi (pacing), sửa đổi nội dung đã duyệt hoặc ghi đè trạng thái hủy đăng ký/chặn gửi (suppression).

## Bản chụp phê duyệt (Approval snapshot)

Trước khi gửi đi, Django bắt buộc phải tạo một snapshot phê duyệt bất biến bao gồm:

- Chủ sở hữu / tài khoản được ủy quyền và phạm vi chiến dịch;
- Định nghĩa truy vấn / phân khúc kèm số lượng người nhận và danh sách ID / hash người nhận đã xử lý;
- Kết quả kiểm tra chặn gửi / hủy đăng ký / danh sách đen (suppression/unsubscribe/blacklist);
- Tiêu đề / nội dung HTML / văn bản thuần / tệp đính kèm cuối cùng sau khi render và phiên bản template;
- URL hủy đăng ký hợp lệ;
- Chính sách giới hạn tần suất của tài khoản / nhà cung cấp;
- Người phê duyệt, dấu thời gian, khóa lũy nghiệm (idempotency key) của chiến dịch và bằng chứng kiểm toán.

Bất kỳ sửa đổi nội dung nào sau khi đã duyệt đều làm vô hiệu hóa phê duyệt đó. Bộ gửi hiện tại vẫn giữ quyền quyết định cho đến khi việc di chuyển sang outbox/giao nhận được kiểm thử độc lập và phê duyệt.

## Hợp đồng phân khúc MỤC TIÊU (TARGET segmentation contract)

Việc đọc phân khúc khách hàng phải trích xuất phạm vi của tác nhân ở phía server và sử dụng tùy chọn `massmail` hiện có của người nhận, không được tự bịa ra các trường chặn gửi hoặc phân hạng Lead (Lead-tier). Bất kỳ trường phân khúc/chấm điểm nào trong tương lai đều đòi hỏi migration và tài liệu nguồn/phiên bản rõ ràng.

## Khẳng định về Spam/Khả năng gửi thư (Spam/delivery claims)

Chấm điểm spam, theo dõi mở/nhấp link, giới hạn theo giờ, tỷ lệ gửi thành công và tự động viết lại nội dung là các tính năng tương lai. Cần coi đầu ra là các bản nháp mang tính phỏng đoán (heuristic drafts), không phải cam kết gửi thành công. Không khẳng định khả năng vào Inbox của Gmail/Outlook nếu chưa có đo đạc thực tế từ bên ngoài.

## Các chốt chặn bắt buộc (Required gates)

- Số lượng người nhận trong snapshot đã duyệt phải loại trừ các bản ghi đã hủy đăng ký hoặc nằm trong danh sách đen;
- Phát lại chiến dịch không gây gửi lặp lại;
- Xác thực tài khoản / chủ sở hữu;
- Thay đổi nội dung cuối cùng sẽ vô hiệu hóa phê duyệt;
- Link hủy đăng ký được bảo toàn sau khi render;
- Nhịp độ gửi của bộ gửi khớp đúng với tài liệu triển khai / chính sách;
- Kiểm toán lưu lại tương quan gửi thư và kết quả cho từng người nhận mà không gắn nhãn PII;
- Sự cố / thử lại từ nhà cung cấp không được phép gửi hai lần.

## Tài liệu tham khảo (References)

- [Hướng dẫn LangGraph sidecar](../langgraph_sidecar_execution.md)
- [Luồng Massmail HIỆN TRẠNG (Massmail AS-IS flow)](../modules_and_dataflows.md#54-massmail)
- [Ma trận chính sách (Policy matrix)](../personas_and_use_cases.md#3-use-case-matrix)
