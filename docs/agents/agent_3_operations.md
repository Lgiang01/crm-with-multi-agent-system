# Agent 3 — Năng lực vận hành (Operations capability)

## Trạng thái (Status)

**MỤC TIÊU (TARGET) — chưa triển khai.** Logic khớp Request hiện có dựa trên phỏng đoán (heuristic) và điều hướng bởi Admin; vòng đời Deal hiện tại nằm trong `crm/site/dealadmin.py`, chưa được tách thành tầng service.

## Các điểm neo HIỆN TRẠNG (AS-IS anchors)

- Khớp chính xác / heuristic cho Contact/Lead từ Request: `crm/models/request.py:172`.
- Các tác dụng phụ (side effects) trên Request Admin: `crm/site/requestadmin.py:256`.
- Các tác dụng phụ khi chuyển giai đoạn/đóng Deal: `crm/site/dealadmin.py:419`.
- Các model Analytics đóng vai trò proxy: `analytics/models.py:32`.

## Vai trò LangGraph

Agent 3 là node `operations` của sidecar. Nó chỉ nhận context/evidence đã được Django giới hạn và trả proposal schema-valid; không tự route tool, gọi ORM/SQL/ModelAdmin hay mutation. Mọi proposal dùng `tool_call_id`, release/tool version, target reference và evidence reference do server xác thực. `interrupt()` chỉ có thể chờ sau khi Django đã lưu proposal và policy yêu cầu approval.

## Ranh giới bàn giao (Delivery boundary)

Trước khi thực hiện bất kỳ thao tác thay đổi dữ liệu nào từ agent, cần bóc tách các domain service ra khỏi code Admin trong khi vẫn bảo toàn hành vi hiện tại thông qua các bài test hồi quy (regression tests). Cả Admin và agent trong tương lai phải cùng gọi chung một thao tác nghiệp vụ đã được kiểm thử. Tuyệt đối không để agent/sidecar gọi trực tiếp ModelAdmin, ORM hay câu lệnh SQL thô.

## Các chế độ năng lực ban đầu (Initial capability modes)

| Năng lực (Capability) | Chế độ ban đầu (Initial mode) | Điều kiện bắt buộc trước khi ghi dữ liệu |
|---|---|---|
| Xếp hạng trùng lặp Request | DRAFT (Nháp) | Người vận hành xem xét; không tự động gán/hợp nhất |
| Chuyển đổi Request → Lead/Deal | APPROVAL (Phê duyệt) | Khóa và kiểm tra "Request chưa có Deal"; người vận hành có thẩm quyền |
| Giai đoạn Deal chưa kết thúc (Non-terminal Deal stage) | APPROVAL (Phê duyệt) | Tương đồng với service đã bóc tách, quyền tác nhân/đối tượng, bằng chứng và sổ cái |
| Deal Thắng/Thua (Won/lost Deal) | Luôn là APPROVAL | Lý do đóng/bằng chứng rõ ràng; thanh toán vẫn tách biệt riêng |
| Truy vấn ngôn ngữ tự nhiên (NLQ analytics) | READ_ONLY (Chỉ đọc) | Kế hoạch tổng hợp trong allowlist, phạm vi trích xuất từ server và dấu thời gian dữ liệu |

## Hợp đồng khử trùng lặp (Dedup contract)

Thuật toán khớp chính xác hiện có vẫn giữ vai trò quyết định trong giai đoạn MVP. Xếp hạng vector tùy chọn chỉ đưa ra danh sách ứng viên kèm lý do và bằng chứng. Thuật toán này không thể tự ý hợp nhất đối tượng, ghi đè các giá trị Contact/Company hoặc thay đổi trạng thái `Request.pending` nếu không có sự xác nhận của người vận hành có thẩm quyền.

## Hợp đồng Deal (Deal contract)

Service mục tiêu tải Deal/stage trong một transaction, xác thực quyền của tác nhân thông qua ngữ nghĩa phân quyền hiện có, kiểm tra các ràng buộc về phòng ban/giai đoạn, chỉ áp dụng các thay đổi nghiệp vụ được yêu cầu, ghi nối workflow thông qua các phương thức hiện có, và ghi nhận vào sổ cái thực thi / kiểm toán. Tuyệt đối không được suy luận đã nhận thanh toán chỉ từ việc chuyển giai đoạn hoặc đề xuất thành công.

## Hợp đồng truy vấn ngôn ngữ tự nhiên (NLQ contract)

LLM chỉ trả về một kế hoạch truy vấn (query plan) bị giới hạn, được chọn từ danh sách trắng (allowlist) các hàm tổng hợp/bộ lọc, không phải là code ORM/Python/SQL có thể thực thi. Django sẽ xác thực kế hoạch này, trích xuất phạm vi của tác nhân, thực thi tổng hợp và trả về nguồn dữ liệu/dấu thời gian của chỉ số. Không chấp nhận quyền hạn phòng ban do phía gọi tự cung cấp.

## Các bài test bắt buộc (Required tests)

- Việc xếp hạng ứng viên Request không làm biến đổi dữ liệu nguồn;
- Yêu cầu người vận hành phê duyệt khi chuyển đổi;
- Xử lý xác nhận chuyển đổi trùng lặp (duplicate conversion claim);
- Từ chối truy cập chéo phòng ban / chéo đối tượng;
- Chính sách cho giai đoạn Deal chưa kết thúc so với đóng Deal;
- Khoản thanh toán không bị thay đổi bởi giai đoạn trừ khi có thao tác thanh toán tường minh;
- NLQ từ chối trường/hàm tổng hợp không xác định và tuân thủ đúng phạm vi quyền hạn.

## Tài liệu tham khảo (References)

- [Các luồng AS-IS và TARGET (AS-IS/TARGET flows)](../modules_and_dataflows.md)
- [Hướng dẫn LangGraph sidecar](../langgraph_sidecar_execution.md)
- [Phase 08 Operations proposals](../plans/260928-multi-agent-crm-stage-i/phase-08-operations-proposals.md)
- [Phase 08 Đề xuất Vận hành (Operations proposals)](../../plans/260928-multi-agent-crm-stage-i/phase-08-operations-proposals.md)
- [Chính sách (Policy)](agent_0_supervisor.md)
