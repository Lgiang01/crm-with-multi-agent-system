# Agent 4 — Năng lực trí tuệ bán hàng (Sales intelligence capability)

## Trạng thái (Status)

**MỤC TIÊU (TARGET) — chưa triển khai.** `Deal.probability` và `TransactionQualityEvent` đã tồn tại, nhưng chưa có model hoặc service nào chấm điểm (scoring), dự đoán (prediction) hay gợi ý hành động tiếp theo tốt nhất (NBA - Next Best Action): `crm/models/deal.py`, `quality/models/transaction_quality.py:30`.

## Mục đích (Purpose)

Cung cấp các khuyến nghị có khả năng giải thích (explainable) và ở chế độ chỉ đọc đối với Lead/Deal. Agent này không có thẩm quyền tự đặt giá trị deal, đóng deal, chuyển giai đoạn hoặc tự động ghi đè `next_step`.

## Thứ tự bàn giao (Delivery order)

1. Các yếu tố mô tả và khuyến nghị dựa trên tập luật (rule-based);
2. Đầu ra điểm số / xác suất chỉ đọc kèm theo dấu thời gian dữ liệu;
3. Nhân viên xem bản nháp và chấp nhận đối với `next_step`;
4. Chỉ sau khi có quản trị dữ liệu / đánh giá chất lượng: triển khai model chấm điểm đã huấn luyện, được quản lý phiên bản và giám sát.

## Vai trò LangGraph và GraphRAG

Agent 4 là node `sales` chỉ đọc/draft. Khi guidance cần kiến thức sản phẩm/chính sách, nó chỉ nhận citation DTO đã được Agent 2/Django revalidate, gồm source revision, index run, graph path và safe snippet. Thiếu citation hợp lệ trả unknown/no-answer hoặc handoff; không suy đoán giá, SLA, điều khoản hay confidence. Score/NBA không phải tool mutation.

## Ranh giới đầu vào (Input boundary)

Django chỉ tải dữ liệu Lead/Deal mà tác nhân được phép truy cập. Sidecar nhận các đặc trưng (features) và context đã được làm sạch. Mọi đầu ra điểm số / xác suất bắt buộc phải bao gồm:

- Thuật toán / model / phiên bản;
- Phiên bản bản ghi đầu vào và dấu thời gian của đặc trưng;
- Mức đóng góp của các yếu tố (factor contributions) / tham chiếu bằng chứng;
- Độ tin cậy / trạng thái không xác định (unknown state);
- Các điểm giới hạn và khuyến nghị con người xem xét lại.

Không lấy `user_id`, phòng ban, phân hạng Lead (Lead tier) hoặc quyền hạn từ payload do client gửi. Model Lead hiện tại không lưu trữ trường `tier` do AI tính toán; việc lưu trữ điểm số/phân hạng đòi hỏi phải có migration mục tiêu rõ ràng và quyết định từ chủ sở hữu nghiệp vụ (business owner).

## Chính sách hành động (Action policy)

| Đầu ra (Output) | Chế độ ban đầu (Initial mode) |
|---|---|
| Điểm số / xác suất / NBA (Next Best Action) | Bản nháp chỉ đọc (read-only draft) |
| Cảnh báo / cờ rủi ro (alert/risk flag) | Bản nháp hiển thị cho nhân viên |
| Gợi ý `next_step` | Bắt buộc nhân viên chấp thuận |
| Lịch / nhắc nhở / công việc (calendar/reminder/task) | Phê duyệt riêng biệt và tích hợp mục tiêu |
| Giai đoạn / số tiền / đóng deal (stage/amount/close) | Bị cấm tuyệt đối (forbidden) |

## Đánh giá (Evaluation)

Chỉ sử dụng tập phân chia dữ liệu lịch sử có phiên bản (versioned historical split) sau khi đã có đủ dữ liệu được chấp thuận. Đo lường độ hiệu chuẩn (calibration), độ phủ (coverage), ảnh hưởng của dương tính giả / âm tính giả (false-positive/false-negative) và sự trôi dạt phân phối (drift). Tuyệt đối không hứa hẹn thời gian phản hồi, mức tăng trưởng (uplift), các ngưỡng HOT/WARM hay tỷ lệ chốt deal gia tăng trước khi có đánh giá đo lường thực tế.

## Các bài test bắt buộc (Required tests)

- Tác nhân không thể chấm điểm bản ghi không có quyền truy cập;
- Đầu ra mang đầy đủ phiên bản / các yếu tố / phiên bản bản ghi;
- Dữ liệu không xác định hoặc thiếu không được tạo ra độ tin cậy bịa đặt;
- Bước tiếp theo (`next_step`) khi được chấp nhận sẽ tạo một mục trong sổ cái và bảo toàn hành vi Admin;
- Thay đổi model/prompt đòi hỏi bằng chứng release/đánh giá tương ứng.

## Tài liệu tham khảo (References)

- [Agent 2 GraphRAG-lite](agent_2_graphrag_knowledge.md)
- [Hướng dẫn LangGraph sidecar](../langgraph_sidecar_execution.md)
- [Phase 09 Cited sales guidance](../plans/260928-multi-agent-crm-stage-i/phase-09-cited-sales-guidance.md)
- [Phase 09 Chỉ dẫn Bán hàng có Trích dẫn (Cited sales guidance)](../../plans/260928-multi-agent-crm-stage-i/phase-09-cited-sales-guidance.md)
- [Ma trận chính sách (Policy matrix)](../personas_and_use_cases.md)
- [Các cổng bàn giao (Delivery gates)](../multi_agent_crm_upgrade_specification.md#9-delivery-phases-and-gates)
