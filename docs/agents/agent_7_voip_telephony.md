# Agent 7 — Thoại VoIP và viễn thông (VoIP and telephony)

## Trạng thái (Status)

**MỤC TIÊU (TARGET), tạm hoãn đến Phase 3B.** Tích hợp Zadarma hiện có nằm tại `voip/views/voipwebhook.py:22`, chưa phải là một CRM service. Nó chỉ xác thực chữ ký/IP, xử lý sự kiện kết thúc cuộc gọi và bỏ qua `NOTIFY_RECORD`. Các tính năng như hiển thị thông tin cuộc gọi đến (screen pop), đẩy qua WebSocket, nạp bản ghi âm, chuyển giọng nói thành văn bản (STT), phân tách người nói (diarization), mã hóa và tạo ticket đều chưa được triển khai.

## Hành vi HIỆN TRẠNG (AS-IS behavior)

- Luồng gọi lại (Callback flow) tồn tại qua `voip/views/callback.py`.
- Webhook tra cứu Contact/Lead liên kết với số điện thoại và Deal đang hoạt động, sau đó có thể nối văn bản kết thúc cuộc gọi vào workflow của Deal: `voip/views/voipwebhook.py:30`.
- Cơ chế bảo vệ chống phát lại / lũy nghiệm (idempotency) cho sự kiện webhook hiện chưa được thiết lập.

## Vai trò LangGraph

Agent 7 là node deferred Phase 3B. Nếu được bật, Django xác thực event/provider replay key và actor/record scope trước khi sidecar nhận transcript reference hoặc safe excerpt. Node chỉ trả screen-data/insight/note proposal có provenance; không gọi điện, lấy recording URL, đổi Deal/Request hay tạo ticket. Transcript/call insight không được lưu raw trong checkpoint.

## Thiết kế Phase 3B MỤC TIÊU (TARGET Phase 3B design)

```text
xác thực chữ ký/IP của nhà cung cấp
→ bản ghi sự kiện nhà cung cấp / cuộc gọi duy nhất bền vững
→ đưa sự kiện đã chấp nhận vào hàng đợi
→ tra cứu có phân quyền / nháp dữ liệu màn hình (screen data)
→ tham chiếu ghi âm + nháp bản gỡ băng (transcript) đã làm sạch
→ biến đổi ghi chú Request/Deal được con người phê duyệt
```

Tuyệt đối không tự động thực hiện cuộc gọi đi, giả mạo giọng nói, tự đổi giai đoạn deal, đưa ra cam kết với khách hàng hoặc tạo Request chưa qua kiểm duyệt.

## Yêu cầu bảo mật và dữ liệu (Security/data requirements)

- ID sự kiện/cuộc gọi duy nhất từ nhà cung cấp ngăn chặn việc ghi nối trùng lặp khi phát lại;
- Sự kiện có chữ ký được lưu lại trước khi đưa vào hàng đợi; URL bản ghi âm thô không được ghi log bừa bãi;
- Quyền truy cập ghi âm / bản gỡ băng được phân phạm vi theo tác nhân/bản ghi và có thời hạn lưu trữ rõ ràng;
- PII / thông tin thanh toán / thông tin đăng nhập phải được ẩn đi trước khi đưa vào context của model;
- Bản gỡ băng / insight cuộc gọi chỉ là bằng chứng dạng nháp, không phải sự thật nghiệp vụ có tính quyền lực;
- Outbox / sổ cái được bảo vệ sẽ xử lý các tình huống mơ hồ từ phía đối tác/nhà cung cấp.

## Mục tiêu Screen-pop (Screen-pop target)

Screen-pop hoạt động ở chế độ chỉ đọc và bắt buộc phải tuân thủ phân quyền máy nhánh (extension)/người dùng cùng quyền hạn trên bản ghi. Chỉ công bố chỉ số độ trễ SLO trong tương lai sau khi đã đo đạc đầy đủ thời gian sự kiện đến từ nhà cung cấp, tra cứu, đẩy kênh, render trên trình duyệt, phân vị (percentile) và tải hệ thống.

## Mục tiêu nhận dạng giọng nói STT (STT target)

Model/nhà cung cấp, chất lượng nhận dạng tiếng Việt, tách người nói (diarization), mã hóa, lưu giữ dữ liệu, chính sách pháp lý/đồng thuận của khách hàng, giải pháp dự phòng, chi phí và tập dữ liệu đánh giá đều cần được phê duyệt riêng biệt. Không đưa ra cam kết tỷ lệ chính xác nào trong tài liệu đặc tả này.

## Các chốt chặn Phase 3B bắt buộc (Required Phase 3B gates)

- Sự kiện nhà cung cấp phát lại không tạo trùng workflow/request;
- Từ chối sự kiện có chữ ký hoặc IP không hợp lệ;
- Phân quyền và loại bỏ dữ liệu nhạy cảm đối với bản ghi âm / bản gỡ băng;
- Con người phê duyệt trước khi thay đổi dữ liệu CRM;
- Đo đạc độ trễ từ sự kiện tới màn hình và cam kết SLO rõ ràng;
- Xử lý sự cố / khôi phục từ nhà cung cấp mà không phát sinh tác dụng phụ lặp lại.

## Tài liệu tham khảo (References)

- [Hướng dẫn LangGraph sidecar](../langgraph_sidecar_execution.md)
- Webhook hiện tại (Existing webhook): `voip/views/voipwebhook.py`.
- [Trạng thái bàn giao (Delivery status)](../site/ai-delivery-status.md)
