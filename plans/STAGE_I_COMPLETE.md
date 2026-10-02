# GÓI THỰC THI CHI TIẾT GIAI ĐOẠN I (PHASE 01 ĐẾN PHASE 10)

> Hợp nhất toàn bộ 10 gói công việc chuẩn tắc của Giai đoạn I, thiết lập nền tảng Agent 0 đến Agent 4.

## 📑 Mục Lục Tài Liệu Hợp Nhất (Consolidated Table of Contents)

- [plans/260928-multi-agent-crm-stage-i/phase-01-postgresql-recovery.md](#source-plans-260928-multi-agent-crm-stage-i-phase-01-postgresql-recovery-md)
- [plans/260928-multi-agent-crm-stage-i/phase-02-service-parity.md](#source-plans-260928-multi-agent-crm-stage-i-phase-02-service-parity-md)
- [plans/260928-multi-agent-crm-stage-i/phase-03-control-plane.md](#source-plans-260928-multi-agent-crm-stage-i-phase-03-control-plane-md)
- [plans/260928-multi-agent-crm-stage-i/phase-04-langgraph-sidecar.md](#source-plans-260928-multi-agent-crm-stage-i-phase-04-langgraph-sidecar-md)
- [plans/260928-multi-agent-crm-stage-i/phase-05-approval-reconciliation.md](#source-plans-260928-multi-agent-crm-stage-i-phase-05-approval-reconciliation-md)
- [plans/260928-multi-agent-crm-stage-i/phase-06-readonly-workspace.md](#source-plans-260928-multi-agent-crm-stage-i-phase-06-readonly-workspace-md)
- [plans/260928-multi-agent-crm-stage-i/phase-07-graphrag-foundation.md](#source-plans-260928-multi-agent-crm-stage-i-phase-07-graphrag-foundation-md)
- [plans/260928-multi-agent-crm-stage-i/phase-08-operations-proposals.md](#source-plans-260928-multi-agent-crm-stage-i-phase-08-operations-proposals-md)
- [plans/260928-multi-agent-crm-stage-i/phase-09-cited-sales-guidance.md](#source-plans-260928-multi-agent-crm-stage-i-phase-09-cited-sales-guidance-md)
- [plans/260928-multi-agent-crm-stage-i/phase-10-deal-proposals.md](#source-plans-260928-multi-agent-crm-stage-i-phase-10-deal-proposals-md)

---

<a id="source-plans-260928-multi-agent-crm-stage-i-phase-01-postgresql-recovery-md"></a>

## 📄 Phần Tài Liệu: `plans/260928-multi-agent-crm-stage-i/phase-01-postgresql-recovery.md`

# Phase 01 — PostgreSQL 16, pgvector và Phục hồi Writer

**Kết quả đầu ra (Outcome):** Cơ sở dữ liệu đích PostgreSQL được diễn tập và kiểm chứng độc lập; chưa triển khai môi trường thực thi cho AI agent (agent runtime).

- **Điều kiện tiên quyết (Prerequisite):** Kiểm kê toàn bộ dữ liệu SQLite hiện có, xác định người chịu trách nhiệm phê duyệt chuyển đổi/quay lui (cutover/rollback), và vị trí lưu trữ bản sao lưu.
- **Ranh giới kiến trúc (Boundary):** Tách biệt rạch ròi các vai trò: ứng dụng vận hành (application), dịch vụ di chuyển (migration) và quy trình sao lưu (backup); extension `pgvector` phải được kích hoạt thông qua migration chính thức của Django, tuyệt đối không chạy lệnh DDL ad-hoc trực tiếp trên môi trường production.
- **Khối lượng công việc (Work):** Tạo bản chụp snapshot bất biến → Diễn tập import dữ liệu → Kiểm tra tính toàn vẹn số dòng / bản ghi / mã băm checksum nội dung / khóa ngoại (FK) / bộ đếm sequence / phân quyền nhóm → Diễn tập khôi phục trên môi trường cô lập → Diễn tập quy trình dừng, làm ráo, dựng hàng rào chặn ghi (writer stop/drain/fence), lưu vị trí con trỏ (cursor) và phát lại (replay) cho các luồng IMAP, gửi thư hàng loạt (massmail), điện thoại VoIP, Django Admin và các biểu mẫu công khai.
- **Cổng nghiệm thu (Gate):** Vượt qua toàn bộ bộ kiểm thử tích hợp trên PostgreSQL, có bằng chứng khôi phục dữ liệu thành công (restore proof), migration `pgvector` có khả năng đảo ngược (reversible), bằng chứng các luồng ghi đã ngừng hoạt động hoàn toàn (writer-quiescence evidence); các luồng gửi ra bên ngoài chỉ được kích hoạt lại sau khi đã xác thực cơ sở dữ liệu đích và ký biên bản chấp thuận thời gian rollback.
- **Cơ chế Rollback (Rollback):** Quay lui về hệ thống cũ hoặc khôi phục dữ liệu theo quyết định của người phụ trách; lưu trữ đầy đủ bằng chứng đối soát, tuyệt đối không kết hợp việc chuyển đổi DB chung với đợt phát hành AI agent.

Tài liệu tham khảo: [Cổng di chuyển cơ sở dữ liệu chuẩn](../../docs/multi_agent_crm_upgrade_specification.md#7-migration-and-deployment).



---

<a id="source-plans-260928-multi-agent-crm-stage-i-phase-02-service-parity-md"></a>

## 📄 Phần Tài Liệu: `plans/260928-multi-agent-crm-stage-i/phase-02-service-parity.md`

# Phase 02 — Tính tương đương Dịch vụ Nghiệp vụ (Domain Service Parity)

**Kết quả đầu ra (Outcome):** Giao diện Django Admin và các luồng non-Admin dùng chung một tầng thao tác nghiệp vụ (domain operations) đã được đo kiểm đặc tính hoàn chỉnh; chưa kích hoạt các công cụ cho AI agent.

- **Điều kiện tiên quyết (Prerequisite):** Hoàn thành Phase 01 trước bất kỳ thao tác chuyển đổi nào phụ thuộc vào cơ chế khóa bản ghi (locking) của PostgreSQL.
- **Ranh giới kiến trúc (Boundary):** Bóc tách toàn bộ thao tác nghiệp vụ của Request (Yêu cầu), Deal (Thỏa thuận) và Task (Công việc) ra khỏi các lớp `ModelAdmin`; service nhận danh tính tác nhân (actor) và ngữ cảnh được suy ra từ phía máy chủ (server-derived), tuyệt đối không nhận quyền hạn ngầm định từ client.
- **Khối lượng công việc (Work):** Xây dựng ma trận câu lệnh/tác động (command/effect matrix) chi tiết cho các phương thức `save_model`, `save_related`, các nút bấm/ý định trên biểu mẫu, quan hệ nhiều-nhiều (M2M)/tệp đính kèm, thông báo hệ thống, liên kết email và các cổng nạp dữ liệu non-Admin; viết bộ kiểm thử đo kiểm đặc tính (characterisation tests) rồi chuyển đổi từng câu lệnh một cách tuần tự.
- **Cổng nghiệm thu (Gate):** Vượt qua toàn bộ bộ kiểm thử hồi quy của Django Admin và ảnh chụp đối chiếu tính tương đương (parity snapshot); thao tác chuyển đổi Deal tuyệt đối không tự động suy diễn việc thu tiền; thao tác Task phải bảo toàn nguyên vẹn tính bất biến của quan hệ công việc cha/con (parent/subtask).
- **Cơ chế Rollback (Rollback):** Chuyển các điểm gọi (callers) quay lại các lớp Admin cũ nếu ma trận tác động bị sai lệch; bảo lưu tầng service mới và tuyệt đối không để AI agent gọi tới trước khi vượt qua cổng nghiệm thu.

Tài liệu tham khảo: [Ranh giới kiến trúc Agent 3](../../docs/agents/agent_3_operations.md).



---

<a id="source-plans-260928-multi-agent-crm-stage-i-phase-03-control-plane-md"></a>

## 📄 Phần Tài Liệu: `plans/260928-multi-agent-crm-stage-i/phase-03-control-plane.md`

# Phase 03 — Tầng điều khiển Django (Django Control Plane)

**Kết quả đầu ra (Outcome):** Thiết lập nguồn chân lý nghiệp vụ (source of truth) cho các thực thể `AgentRun`, đề xuất hành động (`ActionProposal`), quyết định chính sách (`PolicyDecision`) và lịch sử thực thi trước khi kết nối với LangGraph sidecar.

- **Điều kiện tiên quyết (Prerequisite):** Hoàn thành Phase 01 và Phase 02.
- **Ranh giới kiến trúc (Boundary):** Django trực tiếp sở hữu và quản lý các mô hình: `AgentRun`, `ActionProposal`, `PolicyDecision`, `ToolInvocation`, `AgentRelease`, cùng hệ thống kiểm toán/hộp thư gửi ra (audit/outbox); Agent 0 (Supervisor) được hiện thực hóa bằng mã nguồn Python xác định (deterministic).
- **Khối lượng công việc (Work):** Xây dựng sổ đăng ký công cụ tĩnh có quản lý phiên bản (static versioned tool registry); thực hiện kiểm tra quyền hạn tác nhân, đối tượng tác động và bằng chứng kiểm chứng ngay tại máy chủ; đảm bảo tính duy nhất cho các khiếu nại (claims) về inbound, run, proposal và sổ cái (ledger); quản lý ảnh chụp phiên bản phát hành (release snapshot); xây dựng trạng thái vận hành cần can thiệp (`NEEDS_ATTENTION`).
- **Cổng nghiệm thu (Gate):** Vượt qua toàn bộ các ca kiểm thử: chống trùng lặp sự kiện, từ chối phiên bản phát hành cũ, ngăn chặn hành động xuyên phòng ban (cross-department denial), xử lý đúng khi đề xuất bị từ chối, giải quyết tranh chấp khi nhận quyền đồng thời (concurrent claim), và phát hiện tính không rõ ràng sau khi ghi. Tuyệt đối không để lộ bất kỳ endpoint công cụ hay model tổng quát (generic) nào ra ngoài.
- **Cơ chế Rollback (Rollback):** Vô hiệu hóa cổng tiếp nhận (ingress) hoặc thu hồi phiên bản phát hành của agent; bảo lưu toàn bộ nhật ký kiểm toán chỉ thêm (append-only audit) và kiểm tra kỹ lưỡng các tác động nghiệp vụ chưa được giải quyết.

Tài liệu tham khảo: [Chính sách Agent 0](../../docs/agents/agent_0_supervisor.md), [Vòng đời Agent 1](../../docs/agents/agent_1_orchestrator.md).



---

<a id="source-plans-260928-multi-agent-crm-stage-i-phase-04-langgraph-sidecar-md"></a>

## 📄 Phần Tài Liệu: `plans/260928-multi-agent-crm-stage-i/phase-04-langgraph-sidecar.md`

# Phase 04 — Hợp đồng LangGraph Sidecar (LangGraph Sidecar Contract)

**Kết quả đầu ra (Outcome):** Sidecar thực thi các đồ thị đọc dữ liệu và lập đề xuất (graph read/proposal) một cách an toàn, hoàn toàn không kết nối tới cơ sở dữ liệu CRM, không sử dụng Django ORM hay `ModelAdmin`.

- **Điều kiện tiên quyết (Prerequisite):** Hoàn thành Phase 03.
- **Ranh giới kiến trúc (Boundary):** Django gửi sang sidecar các đối tượng truyền dữ liệu (DTO) đã khử dữ liệu cá nhân (PII redacted), có quản lý phiên bản và mang mã định danh luồng `thread_id = AgentRun UUID`; sidecar chỉ trả về các kết quả hoặc đề xuất tuân thủ schema nghiêm ngặt. Tuyến điều hướng năng lực (capability route) bắt buộc phải nằm trong danh sách trắng (allowlist) do Django cấp quyền.
- **Khối lượng công việc (Work):** Xác thực dịch vụ có giới hạn phạm vi người nhận (audience-bound), có thời hạn hết hạn và chống phát lại (replay-resistant); xây dựng bộ chuyển đổi kết nối nhà cung cấp LLM (provider adapter); từ chối ngay lập tức các DTO chứa trường lạ không xác định; tách biệt kho lưu trữ checkpoint đặc quyền tối thiểu; quy định thời gian lưu trữ dữ liệu; thiết lập danh sách trắng các kết nối ra ngoài (egress allowlist); phân loại các trường hợp sự cố sập hệ thống (crash classification).
- **Cấu trúc Đồ thị (Graph Architecture):** Đồ thị `StateGraph` phẳng: định tuyến (route) → tri thức (knowledge) / vận hành (operations) / bán hàng (sales) → gửi đề xuất (submit proposal) → chờ con người duyệt (wait human) → hiển thị kết quả (render). Tuyệt đối không sử dụng mô hình supervisor lồng nhau, bầy đàn (swarm) hoặc node thực thi công cụ trực tiếp.
- **Cổng nghiệm thu (Gate):** Vượt qua toàn bộ kiểm thử: thu hồi chứng thư bảo mật, chặn kết nối ra ngoài trái phép, khử PII, từ chối schema cũ, kiểm chứng không thể truy cập CRM DB, và tự khôi phục sau sự cố; chỉ gọi lệnh ngắt `interrupt()` sau khi Django đã lưu bền vững đề xuất vào cơ sở dữ liệu.
- **Cơ chế Rollback (Rollback):** Vô hiệu hóa phiên bản phát hành hoặc chặn tuyến client; checkpoint tuyệt đối không được phép phát lại các thao tác thay đổi dữ liệu (mutation).

Tài liệu tham khảo: [Hướng dẫn thực thi LangGraph Sidecar](../../docs/langgraph_sidecar_execution.md).



---

<a id="source-plans-260928-multi-agent-crm-stage-i-phase-05-approval-reconciliation-md"></a>

## 📄 Phần Tài Liệu: `plans/260928-multi-agent-crm-stage-i/phase-05-approval-reconciliation.md`

# Phase 05 — Phê duyệt, Kiểm toán và Đối soát (Approval, Audit & Reconciliation)

**Kết quả đầu ra (Outcome):** Con người thực hiện phê duyệt sẽ nhận quyền xử lý nguyên tử (atomically claim) đúng một đề xuất, kích hoạt thực thi đúng một thao tác nghiệp vụ domain, và đối soát triệt để mọi trạng thái mơ hồ.

- **Điều kiện tiên quyết (Prerequisite):** Hoàn thành Phase 03, Phase 04 và các service đích đã được bóc tách từ Phase 02.
- **Ranh giới kiến trúc (Boundary):** Endpoint tiếp tục quy trình (`resume`) tự động suy ra danh tính tác nhân từ yêu cầu đã xác thực; phần thân yêu cầu (body) tuyệt đối không được phép tự cung cấp quyền hạn, phạm vi đối tượng đích, mức độ rủi ro hay người dùng ủy quyền.
- **Khối lượng công việc (Work):** Khóa bản ghi đề xuất thuộc quyền sở hữu của đường dẫn xử lý; xác minh danh sách kiểm soát quyền (ACL), trạng thái phát hành và bằng chứng kiểm chứng; tạo mới hoặc tái sử dụng mục sổ cái duy nhất theo cặp `(run_id, tool_call_id)`; gọi service nghiệp vụ và ghi nhận outbox; lưu bền vững kết quả cuối cùng; chỉ kích hoạt tiếp tục LangGraph (`resume`) khi đã có kết quả bền vững được ghi nhận trên đĩa.
- **Cổng nghiệm thu (Gate):** Xử lý bấm đúp (double-click) hoặc nhiều yêu cầu phê duyệt đồng thời chỉ trả về đúng một kết quả duy nhất; thao tác từ chối (reject) tuyệt đối không ghi dữ liệu vào CRM; nếu xảy ra timeout sau khi đã ghi dữ liệu, trạng thái phải chuyển thành `NEEDS_ATTENTION`; người chịu trách nhiệm đối soát sẽ xác minh tác động thực tế dựa trên mã tương quan (correlation) và bằng chứng lưu lại.
- **Cơ chế Rollback (Rollback):** Vô hiệu hóa tính năng phát hành phê duyệt; bảo lưu toàn bộ đề xuất, sổ cái và nhật ký kiểm toán; bất kỳ mục nào chưa giải quyết trong danh sách cần chú ý (`NEEDS_ATTENTION`) sẽ tự động chặn mọi hoạt động tự động hóa tiếp theo.

Tài liệu tham khảo: [Quy trình phê duyệt và tiếp tục của Agent 1](../../docs/agents/agent_1_orchestrator.md).



---

<a id="source-plans-260928-multi-agent-crm-stage-i-phase-06-readonly-workspace-md"></a>

## 📄 Phần Tài Liệu: `plans/260928-multi-agent-crm-stage-i/phase-06-readonly-workspace.md`

# Phase 06 — Không gian làm việc Chỉ đọc cho Nhân viên (Read-Only Staff Workspace)

**Kết quả đầu ra (Outcome):** Nhân viên nội bộ có thể xem kết quả đọc dữ liệu, bản thảo và các đề xuất hành động trên giao diện đánh giá nội bộ; chưa kích hoạt tính năng gửi dữ liệu ra bên ngoài hệ thống (external send).

- **Điều kiện tiên quyết (Prerequisite):** Hoàn thành Phase 03, Phase 04 và Phase 05.
- **Ranh giới kiến trúc (Boundary):** Django kiểm tra lại quyền hạn của tác nhân và phạm vi đối tượng trước khi hiển thị; dữ liệu đầu ra từ sidecar hoàn toàn chỉ dùng để hiển thị cho đến khi được chấp thuận thông qua đường dẫn phê duyệt chính thức.
- **Khối lượng công việc (Work):** Xây dựng giao diện tối giản trên Django Admin hoặc BFF để theo dõi trạng thái lượt chạy (`run status`), bằng chứng kiểm chứng, trích dẫn tri thức, phiên bản phát hành, phán quyết chính sách và nhật ký kiểm toán cuối cùng; thực hiện đánh giá chạy bóng (shadow evaluation) dựa trên các bộ dữ liệu mẫu (fixtures) đã được phê duyệt; chỉ ghi nhận các trường hợp chuyển tiếp cho con người xử lý (human handoff).
- **Cổng nghiệm thu (Gate):** Vượt qua các bài kiểm thử giao diện về ACL và khử dữ liệu cá nhân (PII redaction); thao tác từ chối đảm bảo không ghi DB; khi chuyển giao cho con người thì phải khóa chức năng tự động xuất kết quả; hoàn tất xác minh trên trình duyệt và kiểm thử việc tắt tính năng chạy bóng thành công.
- **Cơ chế Rollback (Rollback):** Vô hiệu hóa giao diện hiển thị hoặc tính năng phát hành mà không làm ảnh hưởng hay phải khôi phục dữ liệu nghiệp vụ CRM.

Tài liệu tham khảo: [Tính bất biến khi bàn giao của Agent 6](../../docs/agents/agent_6_omnichannel_copilot.md).



---

<a id="source-plans-260928-multi-agent-crm-stage-i-phase-07-graphrag-foundation-md"></a>

## 📄 Phần Tài Liệu: `plans/260928-multi-agent-crm-stage-i/phase-07-graphrag-foundation.md`

# Phase 07 — Nền tảng Tri thức GraphRAG-lite (GraphRAG-lite Foundation)

**Kết quả đầu ra (Outcome):** Thực hiện truy xuất cục bộ (local retrieval) có bộ lọc phân quyền (ACL) trên các nguồn dữ liệu hợp lệ gồm `help.Paragraph` và `crm.Product`, đảm bảo cung cấp bằng chứng có trích dẫn nguồn và tuân thủ cơ chế đóng an toàn (fail-closed).

- **Điều kiện tiên quyết (Prerequisite):** Hoàn thành Phase 01, Phase 03 và Phase 04.
- **Ranh giới kiến trúc (Boundary):** Danh sách cấm toàn cục (global denylist) tuyệt đối loại trừ các bảng `Deal`, `Payment`, `Contact`, email/chat riêng tư, bản gỡ băng thoại và nhật ký kiểm toán thô. Django áp dụng bộ lọc ACL trước khi xếp hạng vector; sidecar chỉ nhận được DTO bằng chứng an toàn.
- **Khối lượng công việc (Work):** Lập manifest nguồn → Phân đoạn và băm nội dung (chunk/hash) → Đưa thực thể và quan hệ vào vùng staging → Tạo vector embeddings → Kiểm định staging gate → Thăng cấp con trỏ active-pointer nguyên tử bằng cơ chế CAS; hỗ trợ duyệt đồ thị quan hệ 1–2 bước (1–2 hop traversal); tái thẩm định phiên bản nguồn và quyền truy cập tại thời điểm sinh câu trả lời; phát sự kiện vô hiệu hóa (invalidation event) ngay khi quyền hiển thị hoặc bản sửa đổi nguồn thay đổi.
- **Cổng nghiệm thu (Gate):** Vượt qua toàn bộ các bài kiểm thử: chặn truy cập theo ACL, loại trừ 100% bản nháp (`draft=True`) và tài liệu chưa xác minh (`verification_required=True`), bảo toàn tính toàn vẹn của trích dẫn, thu hồi nguồn tức thì, ngăn chặn xung đột tranh chấp con trỏ active (pointer race), kiểm thử rollback chỉ mục và đạt chuẩn độ chính xác truy xuất mẫu (golden retrieval).
- **Cơ chế Rollback (Rollback):** Trỏ phạm vi tri thức (`scope`) quay lại phiên bản chỉ mục hợp lệ trước đó; tuyệt đối không xóa bằng chứng của các lần chạy trước.

Tài liệu tham khảo: [Đặc tả Hệ thống Tri thức Agent 2 GraphRAG-lite](../../docs/agents/agent_2_graphrag_knowledge.md).



---

<a id="source-plans-260928-multi-agent-crm-stage-i-phase-08-operations-proposals-md"></a>

## 📄 Phần Tài Liệu: `plans/260928-multi-agent-crm-stage-i/phase-08-operations-proposals.md`

# Phase 08 — Đề xuất Nghiệp vụ Vận hành (Operations Proposals)

**Kết quả đầu ra (Outcome):** Agent 3 (Operations) trả về các đề xuất khử trùng lặp (deduplication) và đề xuất chuyển đổi (conversion proposal) kèm đầy đủ bằng chứng kiểm chứng; tuyệt đối không tự ý thay đổi dữ liệu (mutate) của Request, Contact, Lead hoặc Deal.

- **Điều kiện tiên quyết (Prerequisite):** Hoàn thành Phase 02, Phase 03, Phase 04 và Phase 05.
- **Ranh giới kiến trúc (Boundary):** Logic so khớp chính xác (exact matching) hiện có luôn nắm quyền quyết định cuối cùng; thứ hạng vector chỉ đóng vai trò cung cấp danh sách ứng viên (candidate list). Kế hoạch truy vấn ngôn ngữ tự nhiên (NLQ) chỉ là mô tả tổng hợp thuộc danh sách trắng, tuyệt đối không phải là mã SQL, ORM hay Python thực thi tùy tiện.
- **Khối lượng công việc (Work):** Xây dựng DTO ngữ cảnh được phân quyền chặt chẽ bởi Django; định nghĩa schema đề xuất cho các tác vụ trùng lặp, chuyển đổi và các giai đoạn trung gian không kết thúc; ánh xạ các công cụ tĩnh tới các service đã bóc tách từ Phase 02; tích hợp cơ chế kiểm tra chính sách, bằng chứng kiểm chứng và tính lũy thừa (idempotency).
- **Cổng nghiệm thu (Gate):** Vượt qua toàn bộ kiểm thử: chứng minh không có thay đổi dữ liệu nguồn, chặn thao tác xuyên phạm vi quyền hạn, ngăn chặn việc nhận trùng đề xuất chuyển đổi, từ chối các mô tả tổng hợp lạ, và xác nhận chỉ thực hiện ghi dữ liệu sau khi có phê duyệt chính thức.
- **Cơ chế Rollback (Rollback):** Vô hiệu hóa phiên bản phát hành của công cụ; bảo lưu toàn bộ đề xuất và bằng chứng kiểm chứng, tuyệt đối không tự ý chạy các thao tác bù đắp (compensation mutations).

Tài liệu tham khảo: [Đặc tả Nghiệp vụ Vận hành Agent 3](../../docs/agents/agent_3_operations.md).



---

<a id="source-plans-260928-multi-agent-crm-stage-i-phase-09-cited-sales-guidance-md"></a>

## 📄 Phần Tài Liệu: `plans/260928-multi-agent-crm-stage-i/phase-09-cited-sales-guidance.md`

# Phase 09 — Hướng dẫn Bán hàng có Trích dẫn (Cited Sales Guidance)

**Kết quả đầu ra (Outcome):** Agent 2 (Knowledge) và Agent 4 (Sales Intelligence) phối hợp tạo hướng dẫn chính sách / sản phẩm và bản thảo bán hàng chỉ đọc, có nguồn gốc trích dẫn, mã sửa đổi và bằng chứng rõ ràng (provenance).

- **Điều kiện tiên quyết (Prerequisite):** Hoàn thành Phase 06 và Phase 07.
- **Ranh giới kiến trúc (Boundary):** Sidecar của Sales tuyệt đối không bao giờ được nhìn thấy Lead hoặc Deal ngoài phạm vi phân quyền, và không được tự ý ghi giai đoạn (stage), số tiền (amount), xác suất (probability) hay bước tiếp theo (`next_step`). Khi câu trả lời tri thức thiếu bằng chứng bảo chứng, hệ thống bắt buộc phải trả về `NO_RELEVANT_KNOWLEDGE` hoặc yêu cầu chuyển tiếp chuyên viên (human handoff).
- **Khối lượng công việc (Work):** Xử lý DTO bằng chứng từ Agent 2; hiển thị các trích dẫn an toàn, mã sửa đổi chỉ mục/nguồn, dấu thời gian đặc trưng, trạng thái độ tin cậy/chưa xác định, tỷ trọng đóng góp của các yếu tố (factor contribution) và thông báo yêu cầu con người kiểm tra.
- **Cổng nghiệm thu (Gate):** Vượt qua toàn bộ kiểm thử: kiểm tra quyền truy cập và tính cập nhật của trích dẫn, xử lý đúng khi thiếu bằng chứng, tính đầy đủ của nguồn gốc dữ liệu, không bịa đặt độ tin cậy khi có khoảng trống dữ liệu (data-gap / no fabricated confidence), khử PII và kiểm tra hồi quy chế độ chỉ đọc.
- **Cơ chế Rollback (Rollback):** Vô hiệu hóa tính năng phát hành hướng dẫn bán hàng; bảo lưu nhật ký kiểm toán lượt đọc và tuyệt đối không tạo ra bất kỳ đột biến thay đổi dữ liệu nào trên CRM.

Tài liệu tham khảo: [Đặc tả Trí tuệ Bán hàng Agent 4](../../docs/agents/agent_4_sales_intelligence.md).



---

<a id="source-plans-260928-multi-agent-crm-stage-i-phase-10-deal-proposals-md"></a>

## 📄 Phần Tài Liệu: `plans/260928-multi-agent-crm-stage-i/phase-10-deal-proposals.md`

# Phase 10 — Đề xuất Thỏa thuận có Giải trình (Explainable Deal Proposals)

**Kết quả đầu ra (Outcome):** Agent 3 và Agent 4 có thể lập bản thảo đề xuất Deal trong phạm vi các giai đoạn trung gian không kết thúc; mọi thao tác ghi dữ liệu vào CRM vẫn bắt buộc phải thông qua đánh giá chính sách và phê duyệt của con người.

- **Điều kiện tiên quyết (Prerequisite):** Hoàn thành Phase 02, Phase 03, Phase 04, Phase 05, Phase 08 và Phase 09.
- **Ranh giới kiến trúc (Boundary):** Dữ liệu Deal, giai đoạn, tác nhân và bằng chứng nạp vào đều được suy ra trực tiếp từ máy chủ. Các thao tác đánh dấu Deal thành công/thất bại (won/lost), ghi nhận thanh toán, chỉnh sửa số tiền lớn, gửi thư ra bên ngoài, xóa hoặc hợp nhất dữ liệu tuyệt đối bị cấm hoặc chỉ được thực hiện ngoài gói công việc này với sự phê duyệt riêng.
- **Khối lượng công việc (Work):** Tạo payload đề xuất có tính xác định (deterministic) kèm mã nguồn, yếu tố căn cứ và phiên bản sửa đổi; ánh xạ chính sách thẩm định; định tuyến phê duyệt tới service của Deal đã bóc tách từ Phase 02; liên kết mã tương quan sổ cái/hộp thư gửi ra và hiển thị kết quả cho người dùng.
- **Cổng nghiệm thu (Gate):** Vượt qua các bài kiểm thử: chính sách chuyển giai đoạn so với đóng Deal, ngăn chặn hành động xuyên phòng ban, xử lý trùng lặp yêu cầu phê duyệt, phát hiện thiếu bằng chứng, xử lý tính không rõ ràng sau ghi, đảm bảo tính tương đương với Django Admin và tuyệt đối không tự ý suy diễn việc đã thanh toán.
- **Cơ chế Rollback (Rollback):** Vô hiệu hóa phiên bản phát hành hoặc cấu hình; đối soát bất kỳ trạng thái nào rơi vào `NEEDS_ATTENTION`; tuyệt đối không thử lại các tác động nghiệp vụ một cách mù quáng.

Tài liệu tham khảo: [Hợp đồng Deal của Agent 3](../../docs/agents/agent_3_operations.md), [Chính sách Agent 4](../../docs/agents/agent_4_sales_intelligence.md).



---
