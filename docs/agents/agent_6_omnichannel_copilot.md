# Agent 6 — Trợ lý Copilot nhân viên và đa kênh (Omnichannel and staff copilot)

## Trạng thái (Status)

**MỤC TIÊU (TARGET) — chưa triển khai.** `ChatMessage` là một model tin nhắn GenericForeignKey nội bộ. Model này không có trường kênh bên ngoài (external channel), ID tin nhắn từ nhà cung cấp (provider message ID), phiên hội thoại (conversation session), chế độ bàn giao (handoff mode), phân công hay trạng thái khử trùng lặp: `chat/models.py:12`.

## Phạm vi ban đầu (Initial scope)

Bắt đầu với việc hỗ trợ nhân viên nội bộ ở chế độ chỉ đọc: tóm tắt các tài liệu hiện có đã được phân quyền và tạo bản nháp câu trả lời. Không kích hoạt tính năng tự động trả lời khách hàng, cổng kết nối mạng xã hội, bàn giao qua WebSocket, gửi tin ra ngoài hay biến đổi ghi chú chung trong giai đoạn bàn giao ban đầu.

## Model hội thoại MỤC TIÊU (TARGET conversation model)

Trước khi phát hành tính năng đa kênh, cần lưu trữ bền vững:

- `channel`, ID sự kiện/tin nhắn từ nhà cung cấp và khóa phát lại duy nhất (unique replay key);
- Định danh hội thoại, độ tin cậy liên kết khách hàng và phạm vi cấp quyền;
- Chế độ kiểm soát (control mode), người/đội ngũ được phân công, lý do chuyển đổi và nhật ký kiểm toán;
- Phiên bản tin nhắn/tham chiếu bất biến và tương quan với outbox gửi đi (outbound outbox correlation);
- Các ID bàn giao (handoff), đề xuất (proposal), và lượt chạy (run).

Việc xác thực chữ ký của nhà cung cấp diễn ra trước khi đưa vào hàng đợi bền vững. Sidecar không thể gửi tin trực tiếp hoặc ghi dữ liệu vào CRM.

## Bất biến bàn giao (Handoff invariant)

```text
AI_ASSISTED → đề xuất bàn giao (handoff proposal) → phân công có thẩm quyền → HUMAN_CONTROL
```

Trong trạng thái `HUMAN_CONTROL`, mọi đầu ra của AI chỉ là bản nháp. Tuyệt đối không gửi tin trấn an tự động sau khi đã khóa chuyển giao. Tin phản hồi được phê duyệt (nếu có) phải được duyệt/kiểm toán riêng biệt trước khi chuyển trạng thái. Việc con người bàn giao quyền kiểm soát lại cho AI phải được thực hiện tường minh và ghi nhận lại.

## Ranh giới ghi chú nội bộ (Internal-note boundary)

API ghi chú mục tiêu ban đầu chỉ cho phép (allowlist) các đối tượng Deal/Request, nạp đối tượng theo đúng quyền hạn đã xác thực, gán nguồn tác nhân/hệ thống có thể quy trách nhiệm, ghi nhận tham chiếu hội thoại/bằng chứng và ghi các trường tư vấn có cấu trúc. Tuyệt đối không chấp nhận `ContentType` tùy ý, object ID tùy ý, quyền sở hữu ẩn danh hoặc nội dung ghi chú chưa được kiểm chứng.

## Vai trò LangGraph và GraphRAG

Agent 6 là node deferred cho staff copilot/handoff. Nó chỉ nhận conversation reference, actor scope và citation DTO đã được Agent 2/Django revalidate; không checkpoint raw conversation, không gọi kênh ngoài và không chuyển `HUMAN_CONTROL`. `NO_RELEVANT_KNOWLEDGE` hoặc citation hết hạn phải hiển thị thiếu evidence/handoff, không sinh factual reply.

## Ranh giới bản nháp câu trả lời (Draft reply boundary)

Bản nháp có thể sử dụng các trích dẫn tri thức đã được phê duyệt từ nguồn. Tuyệt đối không được trích dẫn giá cả, điều khoản giao hàng hoặc hợp đồng không có căn cứ hỗ trợ. Nhân viên sẽ nhìn thấy bằng chứng, phạm vi dữ liệu và phiên bản nháp, sau đó tự chỉnh sửa/gửi thủ công qua luồng kênh được cấp phép hiện tại hoặc trong tương lai.

## Các bài test bắt buộc (Required tests)

- Sự kiện kênh trùng lặp chỉ được xử lý đúng một lần;
- Chữ ký nhà cung cấp không hợp lệ bị từ chối;
- Từ chối truy cập chéo bản ghi / chéo phòng ban;
- Trạng thái `HUMAN_CONTROL` không bao giờ tự động gửi tin;
- Cấp quyền phân công / nhượng quyền kiểm soát khi bàn giao;
- Danh sách cho phép và kiểm toán ghi chú nội bộ;
- Sự cố nhà cung cấp / outbox không tạo ra tin nhắn bên ngoài bị gửi trùng lặp;
- Tấn công Prompt Injection không thể kích hoạt các tool ghi dữ liệu hoặc tool gửi ra bên ngoài.

## Tài liệu tham khảo (References)

- [Agent 2 GraphRAG-lite](agent_2_graphrag_knowledge.md)
- [Hướng dẫn LangGraph sidecar](../langgraph_sidecar_execution.md)
- [Chính sách bàn giao người thật (Handoff policy)](../personas_and_use_cases.md#4-human-handoff-policy)
- [Ranh giới sidecar tổng thể (Master sidecar boundary)](../multi_agent_crm_upgrade_specification.md#32-ownership-rules)
