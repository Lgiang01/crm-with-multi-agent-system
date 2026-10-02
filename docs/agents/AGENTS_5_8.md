# ĐẶC TẢ CHI TIẾT CÁC TÁC TỬ MỞ RỘNG (AGENT 5 ĐẾN AGENT 8)

> Hợp nhất đặc tả kỹ thuật cho Agent 5 (Task), Agent 6 (Copilot/Handoff), Agent 7 (VoIP Telephony) và Agent 8 (Marketing).

## 📑 Mục Lục Tài Liệu Hợp Nhất (Consolidated Table of Contents)

- [docs/agents/agent_5_task_management.md](#source-docs-agents-agent_5_task_management-md)
- [docs/agents/agent_6_omnichannel_copilot.md](#source-docs-agents-agent_6_omnichannel_copilot-md)
- [docs/agents/agent_7_voip_telephony.md](#source-docs-agents-agent_7_voip_telephony-md)
- [docs/agents/agent_8_marketing.md](#source-docs-agents-agent_8_marketing-md)

---

<a id="source-docs-agents-agent_5_task_management-md"></a>

## 📄 Phần Tài Liệu: `docs/agents/agent_5_task_management.md`

# Agent 5 — Năng lực quản lý công việc và ghi chú (Task and memo capability)

## Trạng thái (Status)

**MỤC TIÊU (TARGET) — chưa triển khai.** Hiện chưa có task service, engine đo lường khối lượng công việc (workload engine) hay cron giám sát SLA. Model Task không có trường `department_id`; nó kế thừa từ `TaskBase` với các giá trị độ ưu tiên Low/Middle/High.

## Các điểm neo HIỆN TRẠNG (AS-IS anchors)

- Giai đoạn Task / hành vi hoạt động: `tasks/models/task.py:13`.
- Các subtask đang hoạt động sẽ chặn việc đóng task cha: `tasks/models/task.py:53`.
- Các subtask được giao đã hoàn thành có thể tự động đóng task cha: `tasks/models/task.py:78`.
- Các tác dụng phụ / thông báo trên Task Admin: `tasks/site/taskadmin.py:228`, `tasks/site/tasksbasemodeladmin.py:394`.

## Vai trò LangGraph

Agent 5 là node deferred chỉ trích xuất memo/task draft. Sidecar nhận source span và actor scope đã làm sạch, trả normalized task draft cùng provenance; không tạo Task, tự chọn assignee, đổi trạng thái parent hay gửi notification. Khi bật trong phase riêng, Django phải lưu proposal/policy trước approval interrupt và dùng idempotency key từ source được server xác thực.

## Năng lực ban đầu (Initial capability)

Việc bóc tách ghi chú (memo) hoặc văn bản **chỉ tạo bản nháp (draft only)**. Đầu ra mục tiêu bao gồm nội dung công việc đề xuất, giả định hạn chót (due date), ràng buộc khớp nối, phạm vi nguồn / phiên bản nguồn gốc (provenance span/source revision), độ ưu tiên được ánh xạ vào các giá trị hiện có `LOW`, `MIDDLE`, `HIGH`, và không tự ý gán quyền cho người thực hiện.

Việc tạo Task bắt buộc phải có sự xác nhận từ quản lý có thẩm quyền. Django trích xuất quyền hạn từ các quy tắc hiện có về dự án/task/chủ sở hữu (owner)/người chịu trách nhiệm (responsible)/đồng sở hữu (co-owner); không chấp nhận quyền hạn phòng ban chỉ vì payload client gửi lên.

## Hợp đồng tạo MỤC TIÊU (TARGET create contract)

- Phiên bản Memo/văn bản nguồn bất biến và các mục nháp đã chọn;
- Tác nhân trích xuất từ server cùng dự án/task cha được phép;
- Khóa lũy nghiệm tiền định: `memo_id + source_span + normalized_task`;
- Xác thực quyền hạn và tính khả dụng của người được giao việc;
- Ánh xạ enum độ ưu tiên hiện có;
- Hành vi transaction, sổ cái thực thi, thông báo / outbox;
- Agent tuyệt đối không có quyền xóa (no delete); việc hủy bỏ phải tuân theo quy trình nghiệp vụ tường minh trong tương lai.

## Khối lượng công việc và SLA (Workload and SLA)

Đầu ra về khối lượng công việc bắt đầu ở chế độ chỉ đọc và giải thích rõ định nghĩa của chỉ số. Hiện tại chưa có bộ đếm thời gian SLA. Bất kỳ cơ chế giám sát sắp đến hạn / quá hạn nào trong tương lai đều cần sự thống nhất về nguồn dữ liệu (`due_date`, `next_step_date`, trạng thái), người nhận, múi giờ, lịch trình, kênh cảnh báo, cơ chế triệt tiêu cảnh báo lặp (suppression) và chỉ số SLO có thể đo lường. Các mốc như "mỗi 30 phút" hay "24 giờ" là các lựa chọn chính sách mục tiêu, không phải hành vi hiện tại.

## Các bài test bắt buộc (Required tests)

- Việc bóc tách văn bản không được tự ý tạo task;
- Phê duyệt của quản lý chỉ tạo task đúng một lần ngay cả khi có các request đồng thời;
- Quy tắc task cha / dự án / người chịu trách nhiệm phải khớp chính xác với hành vi hiện tại;
- Ngăn chặn đóng task cha khi còn subtask hoạt động và test hồi quy tự động đóng task cha;
- Từ chối việc giao việc trái phép;
- Ghi nhận phiên bản memo nguồn;
- Kiểm thử lịch trình cảnh báo và triệt tiêu cảnh báo lặp trước khi kích hoạt tin nhắn SLA.

## Tài liệu tham khảo (References)

- [Hướng dẫn LangGraph sidecar](../langgraph_sidecar_execution.md)
- [Ranh giới luồng Task (Task flow boundary)](../modules_and_dataflows.md#53-tasks)
- [Các chốt chặn theo Use-case (Use-case gates)](../personas_and_use_cases.md)



---

<a id="source-docs-agents-agent_6_omnichannel_copilot-md"></a>

## 📄 Phần Tài Liệu: `docs/agents/agent_6_omnichannel_copilot.md`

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



---

<a id="source-docs-agents-agent_7_voip_telephony-md"></a>

## 📄 Phần Tài Liệu: `docs/agents/agent_7_voip_telephony.md`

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



---

<a id="source-docs-agents-agent_8_marketing-md"></a>

## 📄 Phần Tài Liệu: `docs/agents/agent_8_marketing.md`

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



---
