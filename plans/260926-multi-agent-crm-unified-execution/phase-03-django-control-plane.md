---
phase: 3
title: "Tầng Điều khiển Django và Sổ cái Thực thi (Django Control Plane and Execution Ledger)"
status: pending
priority: P1
effort: "5-7d"
dependencies: [1, 2]
personas: [administrator, chief, operator, sales]
release_gate: "vượt qua kiểm thử máy trạng thái, sổ cái/outbox nguyên tử, chính sách và đối soát dữ liệu"
---

# Phase 03: Tầng Điều khiển Django và Sổ cái Thực thi (Django Control Plane and Execution Ledger)

## Tổng quan (Overview)

Xây dựng các bản ghi vòng đời AI bền vững do máy chủ làm chủ, chính sách xác định (deterministic policy), quy trình phê duyệt đề xuất (proposal approval) và sổ cái thực thi (execution ledger) ngay bên trong Django. Tuyệt đối chưa phát hành tính năng AI công khai hay cơ chế tự động ghi dữ liệu vào CRM trong phase này.

## Kết quả đạt được cho người dùng (User Outcome)

Admin và Đội ngũ vận hành (Ops) có thể theo dõi một chuỗi lượt chạy / đề xuất / kiểm toán (run / proposal / audit chain) hoàn toàn đáng tin cậy. Mọi hành động trong tương lai đều gắn liền với một actor chịu trách nhiệm, phán quyết chính sách rõ ràng và bằng chứng trạng thái cuối cùng.

---

## Tóm lược Gói thực thi Giai đoạn I (Stage I Execution Packet)
- **Kết quả đầu ra (Outcome):** Thiết lập nguồn chân lý nghiệp vụ cho AgentRun, proposal, policy và execution ledger trước khi kết nối sidecar.
- **Điều kiện tiên quyết (Prerequisite):** Phase 01–02 hoàn thành.
- **Ranh giới kiến trúc (Boundary):** Django trực tiếp sở hữu AgentRun, ActionProposal, PolicyDecision, ToolInvocation, AgentRelease, audit/outbox; Agent 0 là mã nguồn Python xác định (deterministic).
- **Khối lượng công việc (Work):** Sổ đăng ký công cụ tĩnh có phiên bản; kiểm tra actor/object/evidence tại máy chủ; đảm bảo tính duy nhất cho inbound/run/proposal/ledger claims; quản lý release snapshot; xây dựng trạng thái vận hành NEEDS_ATTENTION.
- **Cổng nghiệm thu (Gate):** Vượt qua các bài test chống trùng sự kiện, từ chối bản phát hành cũ, chặn hành động xuyên phòng ban, xử lý proposal bị từ chối, giải quyết tranh chấp concurrent claim và phát hiện tính không rõ ràng sau ghi. Tuyệt đối không để lộ generic model/tool endpoint.
- **Cơ chế Rollback:** Vô hiệu hóa ingress/release; bảo lưu nhật ký kiểm toán append-only và đối soát kỹ các tác động chưa giải quyết.

---

## Yêu cầu cốt lõi (Requirements)

- Django là thẩm quyền cao nhất và duy nhất về xác thực phân quyền và thực thi nghiệp vụ.
- Dữ liệu body payload từ client tuyệt đối không được phép tự chọn actor, phòng ban, mức độ rủi ro hay quyền hạn mục tiêu.
- Sidecar / LLM tuyệt đối không được gọi trực tiếp đến route thực thi (execution route).

## Thiết kế Cơ sở dữ liệu (Database Design)

Tạo các model trong ứng dụng `agent_runtime`:

| Model | Các trường và ràng buộc bắt buộc |
| --- | --- |
| `AgentRun` | Định danh công khai UUID `run_id` bất biến do server sinh ra, actor/scope/release/state/idempotency, định danh sự kiện đầu vào duy nhất |
| `ActionProposal` | Định danh tool-call ID bất biến, inputs/evidence/revision, trạng thái phê duyệt |
| `PolicyDecision` | Phiên bản registry tĩnh, phán quyết (verdict), lý do, kiểm tra scope/evidence |
| `ToolInvocation` | Cặp duy nhất `(run_id, tool_call_id)`, tham chiếu ledger/outbox, mã băm kết quả cuối cùng |
| `OutboxEvent` | `event_id` duy nhất, business key, phiên bản schema, mã băm payload, producer, trạng thái chuyển phát/số lần thử/thời điểm khả dụng |
| `HandoffCase` | Cuộc hội thoại/tham chiếu/lý do/người được phân công/trạng thái/kiểm toán |
| `AgentRelease` | Phiên bản provider/prompt/tool/policy/index |
| `KnowledgeIndexRun` | Metadata vòng đời con trỏ/chỉ mục có phạm vi |

Thực thi bằng chứng kiểm toán chỉ cho phép chèn thêm (append-only audit). Cơ chế khóa bổ trợ nhưng không bao giờ thay thế được các ràng buộc duy nhất (uniqueness) của cơ sở dữ liệu trên nhiều tiến trình/worker chạy lại.

### Quy tắc Outbox Giao dịch (Transactional outbox rule)

Một transaction tạo hoặc thay đổi trạng thái của run, proposal, policy hoặc trạng thái sổ cái cuối cùng bắt buộc phải chèn dòng `OutboxEvent` tương ứng trong **cùng một commit cơ sở dữ liệu**. Một dispatcher chạy post-commit do Django quản lý sẽ thuê (lease) các sự kiện đang chờ, phát tới các consumer được chỉ định, ghi nhận số lần thử và chỉ retry chuyển phát an toàn. Mọi consumer đều phải khử trùng lặp theo `event_id` kết hợp với business key. `EmlAccountsQueue` tiếp tục là hành vi gửi thư hàng loạt cũ; tuyệt đối không tái sử dụng nó làm outbox cho control plane.

## Backend và API

| Route | Mục đích |
| --- | --- |
| `GET /api/v1/agent-runs/{id}` | Trạng thái run/audit theo phạm vi của actor |
| `GET /api/v1/proposals` | Hàng đợi quản trị có thẩm quyền |
| `POST /internal/v1/agent-runs/{run_id}/proposal` | Django lưu bền vững DTO đã xác thực do phía gọi sidecar trả về; sidecar không thể gọi ngược trực tiếp |
| Quản trị approve / reject | Nhận quyền nguyên tử (atomic claim) / kết quả ghi sổ cái cuối cùng |
| Route đối soát (Reconciliation) | Admin giải quyết tác động mơ hồ kèm theo bằng chứng |

Các route công khai và control-plane sử dụng UUID `run_id`, tuyệt đối không dùng khóa chính kiểu số tự tăng hay mã định danh do phía gọi cung cấp. Server là bên tạo `run_id`; `thread_id` của sidecar tương ứng với chính UUID này. Quy tắc chung cho mutation API: same-site session, xác thực CSRF/origin, `Idempotency-Key`, kiểm tra phiên bản và phản hồi kết quả ghi sổ cái cuối cùng. Gửi lặp lại trả về kết quả đã lưu; quá thời gian chờ (timeout) mơ hồ chuyển sang trạng thái `NEEDS_ATTENTION`.

## Động cơ Chính sách (Policy Engine)

Danh mục đăng ký tĩnh (static registry) phân loại tool / action / mức độ rủi ro. Động cơ này tự nạp lại bản ghi mục tiêu và đánh giá quyền của actor, phạm vi bản ghi, phiên bản bằng chứng, tính gửi lặp (idempotency), giới hạn tần suất/đồng thời và phân loại ẩn danh dữ liệu. Tuyệt đối không có tiền tố prompt hay tên tool nào có quyền tự cấp phép thay đổi dữ liệu.

## Sidecar và AI Agent (Sidecar and Agent)

**Chưa kết nối trong phase này.** Các bản ghi control-plane, chính sách và sổ cái phải tồn tại vững chắc trước bất kỳ tích hợp suy luận nào. Đầu vào/đầu ra của agent tiếp tục không khả dụng cho đến khi vượt qua gate kiểm tra bảo mật sidecar tại Phase 04.

## Giao diện & Trải nghiệm người dùng (UI/UX)

Chỉ có giao diện Admin ở chế độ chỉ đọc: queued, blocked, waiting approval, executing, completed, rejected, cancelled, needs attention. Hiển thị văn bản kèm icon; không có nút bấm thử lại (retry) cho các lượt chạy bị mơ hồ.

## Hợp đồng Sự kiện và Ghi log (Event and Log Contract)

- **Admin UI:** `governance_status_viewed`, `proposal_queue_filtered`, `run_detail_opened`; chỉ ghi nhận đo lường đọc/xem, không bao giờ là thẩm quyền trạng thái.
- **Backend / Tầng điều khiển:** Là bên phát giao dịch duy nhất cho các sự kiện: tạo run, quyết định chính sách, nhận/từ chối proposal, kết thúc thực thi và giải quyết đối soát; chèn `OutboxEvent` tương ứng sử dụng vỏ bọc/phiên bản chuẩn hóa, `event_id`, trace/causation và registry sở hữu.
- **BFF:** Không áp dụng cho đến Phase 06; sau này cũng chỉ ghi nhận đo lường đọc/xem, không bao giờ là thẩm quyền trạng thái.
- **AI:** Không áp dụng cho đến Phase 04; sau này sidecar chỉ phát ra các quan sát provider/DTO không có thẩm quyền và tuyệt đối không thể ghi trạng thái audit, outbox hay execution.

Toàn bộ các sự kiện đều được ẩn danh (redacted) theo phân loại trường dữ liệu.

## Kế hoạch kiểm thử (Test Plan)

- Unit: Máy trạng thái hữu hạn (FSM) của model, registry/rủi ro, DTO từ chối trường lạ, quyết định chính sách, ẩn danh dữ liệu.
- Contract: Fixtures kiểm thử producer/consumer, kiểm tra khử trùng lặp/tiến hóa schema/quyền sở hữu event, ràng buộc bất biến giữa UUID run và thread, từ chối ID số hoặc ID run do caller tự truyền.
- Integration: Tính duy nhất của sự kiện đầu vào, tính duy nhất khi nhận thực thi (execution claim), khóa dòng (row locks), phê duyệt đồng thời, phiên bản release cũ, chèn nguyên tử giữa trạng thái/ledger/outbox, cơ chế dispatcher lease/retry và khử trùng lặp ở consumer.
- Bảo mật / Khôi phục: Giả mạo actor/scope, timeout sau commit, khởi động lại dispatcher, bằng chứng đối soát, gate không cho phép còn lỗi mơ hồ.
- Kiểm thử trình duyệt Admin: Khả năng hiển thị theo vai trò và điều hướng trạng thái bằng bàn phím.

## Tiêu chí Release (Release Gate)

Ràng buộc duy nhất, kiểm toán chỉ chèn (append-only) và nhận proposal nguyên tử vượt qua kiểm thử thành công. Không còn bất kỳ trạng thái `NEEDS_ATTENTION` nào chưa được giải quyết trước khi mở rộng phê duyệt hoặc tự động hóa.

## Phương án Quay lui (Rollback)

Vô hiệu hóa routing / feature flags; lưu giữ toàn bộ bằng chứng run / proposal / audit và tuyệt đối không thực thi lại các tác động không chắc chắn.

---

## Chi tiết gói thực thi (Detailed Execution Packet)

### Lược đồ Model Cụ thể (Concrete model schema)

Thêm một Django app mới `agent_runtime` và migration. Sử dụng UUID làm khóa chính/định danh công khai ở những nơi bản ghi đi qua ranh giới tin cậy; giữ các khóa ngoại kiểu số nội bộ ở chế độ riêng tư. Các trường và chỉ mục tối thiểu:

- `AgentRun`: `id`, UUID `run_id` bất biến, FK actor, JSON/mã băm phạm vi đã giải quyết, `state`, FK `release`, mã băm request/idempotency, khóa sự kiện đầu vào, mốc thời gian và lý do kết thúc; ràng buộc unique `(actor, idempotency_key_hash)` và định danh duy nhất cho sự kiện đầu vào.
- `ActionProposal`: `proposal_id`, FK run, `tool_call_id` bất biến, key/phiên bản của action registry, model/pk mục tiêu kèm theo revision mục tiêu, mã băm dữ liệu đầu vào đã làm sạch, ID các revision bằng chứng, trạng thái phê duyệt, thời hạn và lý do; ràng buộc unique `(run_id, tool_call_id)`.
- `PolicyDecision`: FK proposal, phiên bản registry/release, phán quyết, mã lý do, mã băm scope/evidence, phiên bản bộ đánh giá và mốc thời gian; chỉ cho phép chèn (append-only).
- `ToolInvocation`: FK proposal, claim token/thời hạn, phiên bản câu lệnh, trạng thái sổ cái, mã băm kết quả/lỗi, tham chiếu outbox, mốc thời gian bắt đầu/kết thúc; đúng một dòng kết quả cuối cùng cho mỗi đề xuất.
- `OutboxEvent`: UUID event ID, schema/business key, mã băm payload/phân loại ẩn danh, trạng thái chuyển phát/số lần thử/lease/thời điểm khả dụng và tên producer/consumer; unique event ID và business key.
- `AgentRelease`, `HandoffCase`, `KnowledgeIndexRun`: Các tham chiếu phiên bản/cấu hình bất biến và các trường vòng đời; tuyệt đối không lưu prompt thô, token hay ngữ cảnh chưa được ẩn danh.

Bổ sung các `CheckConstraint` trong cơ sở dữ liệu cho các trạng thái hợp lệ, chỉ mục (indexes) phục vụ hàng đợi quản trị (`state`, scope, thời gian tạo), và model kiểm toán chỉ chèn hoặc projection bất biến không cấp quyền update/delete.

### Hành vi API và Máy trạng thái (API and state behavior)

Sử dụng Django views/serializers sẵn có được dự án hỗ trợ cho đến khi framework API được lựa chọn chính thức. Triển khai `GET /api/v1/agent-runs/<uuid:run_id>`, danh sách proposal theo phạm vi, tiếp nhận proposal nội bộ từ sidecar, phê duyệt/từ chối và đối soát dưới dạng các endpoint có phiên bản dưới tiền tố CRM đã cấu hình. Mọi thao tác POST ghi dữ liệu đều yêu cầu xác thực session, CSRF/origin, `Idempotency-Key`, xác thực JSON schema và actor được suy luận từ server. Trả về vỏ bọc dùng chung và đối tượng sổ cái cuối cùng; request gửi trùng lặp sẽ nhận lại response gốc với `meta.replayed=true`.

Các bước chuyển trạng thái hợp lệ: `RECEIVED → ROUTED → PROPOSED → POLICY_CHECKED → WAITING_HUMAN → CLAIMED → EXECUTING → COMPLETED`, với các nhánh kết thúc: `BLOCKED`, `CANCELLED` và `NEEDS_ATTENTION`. Từ chối các bước chuyển không hợp lệ hoặc các phiên bản release/bản ghi cũ bằng các mã lỗi chuẩn.

### Cài đặt Chính sách và Outbox (Policy and outbox implementation)

Tạo một static action registry chứa action key, input schema, cấp độ rủi ro, bằng chứng bắt buộc, người phê duyệt bắt buộc và domain-service command tương ứng. Bộ đánh giá nạp lại đối tượng mục tiêu và phạm vi quyền hạn; không bao giờ tin tưởng mức độ rủi ro hay tên tool trong payload. Chèn bản ghi audit và `OutboxEvent` trong cùng khối `atomic()` với mọi thay đổi trạng thái. Chỉ dispatch sau khi commit thành công, cơ chế lease an toàn, backoff có giới hạn và khử trùng lặp phía consumer theo event ID kết hợp business key. Sự cố sập dispatcher phải có khả năng tự phục hồi mà không gây ra tác động nghiệp vụ trùng lặp.

### Màn hình xác minh Admin (Admin verification screens)

Bổ sung các màn hình chi tiết chỉ đọc cho run/proposal trước tiên: dòng thời gian trạng thái, mục tiêu đã được ẩn danh dữ liệu, lý do chính sách, revision bằng chứng, phiên bản release, correlation ID và kết quả cuối cùng. Các nút thao tác approve/reject/reconcile chưa xuất hiện cho đến Phase 05. Hiển thị `NEEDS_ATTENTION` như một trạng thái trong hàng đợi vận hành kèm theo bằng chứng, không phải nút bấm thử lại.

### Test Fixtures và Câu lệnh

Tạo các actor tái sử dụng (superuser, superoperator, chief, operator phòng ban, manager, nhân viên task), hai phòng ban, các bản ghi thuộc sở hữu/đồng sở hữu/chéo phòng ban và các revision cũ. Kiểm thử ràng buộc model, trường bị cấm/trường lạ trong DTO, FSM chuyển trạng thái, tính duy nhất khi claim, phê duyệt đồng thời, tính nguyên tử của outbox, dispatch post-commit và đối soát. Chạy `manage.py test agent_runtime` cùng bộ kiểm thử đồng thời `TransactionTestCase` trên PostgreSQL trước khi release gate.

---

## Gói hoàn chỉnh chức năng (Function Completeness Packet)

### Danh mục chức năng (Function inventory)

| Chức năng | Personas | Kết quả độc lập / Điều kiện Hoàn tất | Bằng chứng tối thiểu |
|---|---|---|---|
| Tiếp nhận / trạng thái Run | Administrator, Operator, Sales, Chief | UUID run do server tạo và trạng thái theo phạm vi actor có tính bền vững và bất biến khi lặp | 5 unit, 3 contract, 5 integration, 5 security, 3 recovery cases |
| Đánh giá Proposal / Policy | Administrator, Chief | Registry tĩnh và phạm vi suy luận từ server tạo ra phán quyết xác định | 6 unit, 4 contract, 6 integration, 6 security, 4 recovery cases |
| Sổ cái thực thi / Outbox | Administrator, Chief | Một invocation duy nhất và event trong cùng commit đứng vững qua retry/restart | 6 unit, 4 contract, 8 integration, 6 security, 6 recovery cases |
| Đối soát (Reconciliation) | Administrator / Ops | Giải quyết tác động mơ hồ kèm bằng chứng mà không cần replay mù quáng | 5 unit, 3 contract, 5 integration, 5 security, 5 recovery cases |

### Mục tiêu & Kết quả cần đạt

- Kết quả: Mọi hành động AI trong tương lai đều có actor chịu trách nhiệm, phạm vi đã giải quyết, phiên bản release, phán quyết chính sách, proposal, dòng sổ cái và bằng chứng kết thúc/đối soát.
- Tiêu chí nghiệm thu: Từ chối các chuyển đổi FSM bất hợp pháp, ID run dạng số hoặc do caller tự cấp, trường DTO lạ, claim trùng lặp và phạm vi giả mạo; phát lại trả về kết quả ban đầu.
- Điều kiện Hoàn tất: Các bài test kiểm tra đồng thời trên PostgreSQL và khởi động lại dispatcher vượt qua thành công với 0 lỗi `NEEDS_ATTENTION` tồn đọng trong fixtures release.

### Backend API

- Triển khai các route có phiên bản cho trạng thái run, proposal theo phạm vi, tiếp nhận proposal nội bộ, phê duyệt/từ chối quản trị và đối soát bằng cách dùng ID đường dẫn dạng UUID và vỏ bọc dùng chung.
- `Idempotency-Key`, phiên làm việc session/CSRF/origin và revision mong đợi là bắt buộc trên các mutation. `transaction.atomic()` khóa proposal/đối tượng đích, ghi audit + outbox trong một commit, sau đó chỉ dispatch sau khi commit; trạng thái `NEEDS_ATTENTION` không có route retry.
- Actor, phạm vi, mức độ rủi ro của hành động, model mục tiêu và vai trò phê duyệt đều được suy luận từ phía server; các giá trị trong body bị từ chối theo schema ngay cả khi hợp lệ về cú pháp.

### Frontend & UI/UX

- Phân cấp route chỉ đọc của Admin: Hàng đợi run → Chi tiết run → Dòng thời gian proposal/audit → Bằng chứng đối soát. Phase 03 không hiển thị nút approve trước Phase 05.
- Các trạng thái: `loading` trong khi nạp dữ liệu; `empty` khi không có proposal; `unavailable` trước khi phát hành control-plane; `forbidden` khi actor nằm ngoài phạm vi; `stale` khi revision của release/bản ghi thay đổi; `degraded` khi dispatcher/provider bị suy giảm sức khỏe; `success` chỉ từ sổ cái cuối cùng; `ambiguous-error` mở bằng chứng đối soát, tuyệt đối không cho retry.
- Sử dụng bảng trạng thái ngữ nghĩa, hỗ trợ phím bàn phím, trả lại focus sau khi đổi trạng thái, thông báo `aria-live` và bố cục responsive trên 375/768/1440.

### Thiết kế AI Agent

- Vai trò agent: Chỉ đóng vai trò giám sát chính sách / ranh giới control-plane; không đăng ký công cụ suy luận hay thay đổi dữ liệu nào. Sidecar Phase 04 sẽ sử dụng các hợp đồng này sau.
- Registry lưu trữ các thao tác được phép, schema DTO, yêu cầu rủi ro/bằng chứng và service command. Checkpoint/suy luận nằm ngoài nguồn chân lý CRM; kill switch chặn định tuyến nhưng vẫn bảo toàn audit log.

### Cơ sở dữ liệu

- Sử dụng lược đồ model đã mô tả chi tiết ở phần thân của phase, cùng các ràng buộc FK/index/check, hành vi audit chỉ chèn và các seed fixtures kiểm thử cho tất cả các trạng thái FSM, định danh trùng lặp và hai phòng ban.
- Migration mang tính bổ sung (additive); không nhân bản các business model CRM hiện có. Lưu trữ mã băm/phân loại thay vì prompt hay bằng chứng thô.

### Ghi log & Khả năng quan sát (Observability)

- FE ghi log các hành động xem hàng đợi/chi tiết/lọc/đối soát và chuyển trạng thái mà không kèm bằng chứng thô. BE sở hữu các sự kiện run/proposal/policy/claim/kết thúc/đối soát; dispatcher ghi log việc lease, số lần thử và khử trùng lặp ở consumer. Log của agent không áp dụng cho đến Phase 04.
- Mỗi sự kiện mang đầy đủ: `event_id`, `schema_version`, `release_id`, `correlation_id`, `causation_id`, `traceparent`, tham chiếu actor/scope, phân loại ẩn danh và mã băm payload.

### Kế hoạch kiểm thử (Test Plan)

- Các bộ test độc lập bao phủ FSM model, registry tĩnh, hợp đồng DTO, sự kiện đầu vào duy nhất, các lượt claim đồng thời, tính nguyên tử của audit/outbox, callback post-commit, dispatcher lease/restart, can thiệp phạm vi và đối soát bằng chứng.
- Số lượng tối thiểu theo bảng danh mục chức năng; sử dụng `TransactionTestCase` cho `select_for_update()` / phê duyệt đồng thời và kiểm tra outbox đã commit. Không bài test nào được phép pass bằng cách mock bỏ qua ranh giới transaction mà nó đang cần kiểm chứng.

### Khôi phục sự cố & Quay lui (Rollback & Recovery)

1. Tắt các route control-plane / feature flag và dừng việc tiêu thụ của dispatcher.
2. Bảo toàn toàn bộ bằng chứng run / proposal / policy / ledger / audit / outbox.
3. Đối soát các claim đang xử lý dở dang dựa trên trạng thái nghiệp vụ cuối cùng; đánh dấu các tác động chưa rõ ràng là `NEEDS_ATTENTION`.
4. Tuyệt đối không xóa các dòng trong sổ cái hoặc chạy lại các câu lệnh nghiệp vụ trong quá trình rollback.

### Các câu hỏi mở & Điểm chưa xác định

- `[UNCERTAIN: Chưa lựa chọn framework API và message broker chính xác]`: Các view của Django kết hợp với một dispatcher chạy trong tiến trình có giới hạn là giả định triển khai ban đầu.
- `[CONFLICT: Tài liệu mô tả kiến trúc tùy chọn với Celery/Redis, codebase hiện tại chưa có Celery]`: Không đặt Celery làm điều kiện tiên quyết của Phase 03 khi chưa có quyết định hạ tầng riêng biệt.

### Ma trận hợp đồng chức năng (Function contract matrix)

| Chức năng | Yêu cầu / Câu lệnh (endpoint) | Schema phản hồi / Bằng chứng | Ranh giới thẩm quyền |
|---|---|---|---|
| Tiếp nhận / trạng thái Run | `[TARGET] POST /api/v1/agent-runs` và `GET /api/v1/agent-runs/{run_id}`; request mang metadata event/release/capability, response là projection AgentRun | Vỏ bọc dùng chung; response bao gồm UUID run / trạng thái / release / tham chiếu audit an toàn theo scope | Django tạo run/actor/scope; client không được tự chọn ID run |
| Proposal / Policy | `[TARGET] POST /internal/v1/agent-runs/{run_id}/proposal`; request là DTO từ sidecar, response là ActionProposal đã xác thực / phán quyết chính sách | Từ chối các trường lạ/ID/schema sai; response bao gồm UUID proposal, phán quyết, mã lý do, tham chiếu bằng chứng | Sidecar chỉ là bên gọi; Django tự nạp lại bản ghi mục tiêu và đánh giá chính sách |
| Sổ cái / Outbox | `[Lệnh nội bộ TARGET] claim_and_execute(proposal_id, idempotency_key)` | Invocation cuối cùng `{state,result_hash,outbox_ids,replayed}` | Domain service + Django transaction nắm quyền ghi CRM |
| Đối soát (Reconciliation) | `[TARGET] POST /api/v1/governance/{proposal_id}/reconcile`; request gửi bằng chứng/lý do, response là kết quả xử lý cuối cùng | Không có trường/route thử lại (retry); trạng thái mơ hồ được giữ rõ ràng | Chỉ thuộc thẩm quyền của Admin / Người đối soát |

`[UNCERTAIN: Liệu tiền tố route được mở từ tiền tố bí mật của `webcrm` hay một tiền tố API riêng biệt]`: Sử dụng cơ chế đảo ngược URL theo tên (named URL reversing) và giữ các khóa chính dạng số ở chế độ riêng tư.
