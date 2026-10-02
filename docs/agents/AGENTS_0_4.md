# ĐẶC TẢ CHI TIẾT CÁC TÁC TỬ CỐT LÕI (AGENT 0 ĐẾN AGENT 4)

> Hợp nhất đặc tả kỹ thuật cho Agent 0 (Policy), Agent 1 (Orchestrator), Agent 2 (GraphRAG), Agent 3 (Operations) và Agent 4 (Sales).

## 📑 Mục Lục Tài Liệu Hợp Nhất (Consolidated Table of Contents)

- [docs/agents/agent_0_supervisor.md](#source-docs-agents-agent_0_supervisor-md)
- [docs/agents/agent_1_orchestrator.md](#source-docs-agents-agent_1_orchestrator-md)
- [docs/agents/agent_2_graphrag_knowledge.md](#source-docs-agents-agent_2_graphrag_knowledge-md)
- [docs/agents/agent_3_operations.md](#source-docs-agents-agent_3_operations-md)
- [docs/agents/agent_4_sales_intelligence.md](#source-docs-agents-agent_4_sales_intelligence-md)

---

<a id="source-docs-agents-agent_0_supervisor-md"></a>

## 📄 Phần Tài Liệu: `docs/agents/agent_0_supervisor.md`

# Agent 0 — Chính sách và kiểm toán tiền định (Deterministic policy and audit)

## Trạng thái (Status)

**MỤC TIÊU (TARGET) — chưa triển khai.** `TransactionQualityEvent` hiện có là bản ghi chất lượng nghiệp vụ, không phải nhật ký kiểm toán thực thi của agent: `quality/models/transaction_quality.py:30`.

## Mục đích (Purpose)

Một service trên control-plane của Django quyết định xem đề xuất do server tạo ra bị chặn (`BLOCKED`), yêu cầu phê duyệt (`REQUIRE_APPROVAL`), hay được phép thực thi trong một danh sách cho phép (allowlist) hẹp. Đây là mã nguồn tiền định (deterministic code) thuần túy; đầu ra của LLM không thể tự cấp quyền thực thi.

## Vai trò với LangGraph và GraphRAG

Agent 0 nằm ngoài LangGraph, chạy như service chính sách Python tiền định trong Django. Nó không route graph hay sinh câu trả lời. Khi proposal dùng bằng chứng GraphRAG, Agent 0 chỉ xét citation ID, source revision, index run, quyền truy cập và release/tool version đã được Django xác thực; không tin `risk`, actor hay evidence scope do sidecar/client tự khai.

## Đầu vào và các nguồn đáng tin cậy (Inputs and trusted sources)

| Đầu vào (Input) | Nguồn đáng tin cậy (Trusted source) |
|---|---|
| Actor (Tác nhân) | Request Django đã xác thực / service principal |
| Record scope (Phạm vi bản ghi) | Bản ghi được tải phía server cùng hàm kiểm tra quyền hiện có |
| Tool/action risk (Mức rủi ro tool/hành động) | Registry tĩnh được đánh phiên bản (versioned static registry) |
| Proposal (Đề xuất) | `ActionProposal` bền vững do server tạo sau khi xác thực schema |
| Evidence (Bằng chứng) | ID nguồn/phiên bản bất biến hoặc ID bản ghi nghiệp vụ đã duyệt |
| Idempotency (Tính bất biến/trùng lặp) | Sổ cái thực thi (execution ledger) khóa duy nhất `(run_id, tool_call_id)` |

Tuyệt đối không tin cậy `user_id`, phòng ban (department), model đích, số tiền (amount), phân loại rủi ro (risk class) hoặc tiền tố tool do client tự gửi lên.

## Các bước kiểm tra MỤC TIÊU (TARGET checks)

1. Danh tính tác nhân (principal) đã xác thực và quyền hạn trên đối tượng (object permission);
2. Phiên bản hợp đồng công cụ / release (tool registry / release contract version);
3. Quyền sở hữu / phạm vi bản ghi đích được nạp hoàn toàn ở phía server;
4. Phân loại hành động (action class) và chính sách rủi ro tĩnh;
5. Sự hiện diện, quyền truy cập và phiên bản của bằng chứng (evidence);
6. Quyền nhận thực thi / tính lũy nghiệm (idempotency/execution claim);
7. Hạn mức tần suất (rate), đồng thời (concurrency) và ngân sách bước chạy (step budget);
8. Phân loại và ẩn dữ liệu nhạy cảm (data classification/redaction) trước khi gửi tới sidecar hoặc ghi log.

Một bước kiểm tra được ghi trong tài liệu chưa được coi là hoàn tất nếu chưa có test tương ứng. Bắt đầu bằng việc kiểm tra đầy đủ cho luồng chỉ đọc / bản nháp (read-only/draft); không quảng bá chốt chặn production "8 chiều" khi chưa chạy đủ cả 8 bước.

## Các phán quyết (Verdicts)

| Phán quyết (Verdict) | Kết quả (Result) |
|---|---|
| `BLOCKED` | Không thực thi; ghi nhận quyết định vào kiểm toán (audit) |
| `REQUIRE_APPROVAL` | Lưu đề xuất bền vững; người có thẩm quyền có thể tiếp nhận hoặc từ chối |
| `ALLOW_BOUNDED` | Chỉ áp dụng cho hành động rủi ro thấp đã được phê duyệt riêng biệt; bắt buộc ghi sổ cái thực thi |
| `NEEDS_ATTENTION` | Hệ quả sau thực thi không rõ ràng; dừng các lần thử lại và báo cho người vận hành |

## Hợp đồng kiểm toán (Audit contract)

Các bản ghi TARGET bao gồm ID quyết định, ID lượt chạy (run ID), ID đề xuất / tool-call, phiên bản registry/release, ID tác nhân, tham chiếu bản ghi, tham chiếu bằng chứng, mã băm (hash) của đầu vào/kết quả đã được làm sạch, correlation ID, phán quyết và dấu thời gian. Một bản ghi kiểm toán không bao giờ thay thế được cho việc kiểm tra quyền hạn.

## Ranh giới CTQS (CTQS boundary)

`TransactionQualityEvent` có thể nhận một sự kiện nghiệp vụ rõ ràng sau khi một thao tác domain được cấp phép hoàn tất. Engine chính sách tuyệt đối không được tự ý bịa đặt trọng số CTQS, suy đoán khoản thanh toán, hoặc dùng CTQS làm căn cứ cấp quyền.

## Các chốt chặn bắt buộc (Required gates)

- Từ chối truy cập chéo phòng ban / chéo đối tượng (cross-department/object denial);
- Payload không đáng tin cậy không thể mạo danh tác nhân hoặc thay đổi phạm vi dữ liệu;
- Chặn hợp đồng tool lỗi thời (stale tool contract);
- Chặn khi thiếu hoặc bị thu hồi bằng chứng;
- Yêu cầu trùng lặp trả về kết quả đã được lưu sẵn;
- Lỗi timeout sau ghi dữ liệu không rõ ràng chuyển thành `NEEDS_ATTENTION`;
- Loại bỏ hoàn toàn PII khỏi log quyết định.

## Tài liệu tham khảo (References)

- [Chính sách tổng thể (Master policy)](../multi_agent_crm_upgrade_specification.md#5-policy-model)
- [Vòng đời Agent 1 (Agent 1 lifecycle)](agent_1_orchestrator.md)



---

<a id="source-docs-agents-agent_1_orchestrator-md"></a>

## 📄 Phần Tài Liệu: `docs/agents/agent_1_orchestrator.md`

# Agent 1 — Tiếp nhận và điều phối sidecar (Ingress and sidecar coordination)

## Trạng thái (Status)

**MỤC TIÊU (TARGET) — chưa triển khai.** Các route hiện tại là các URL Django/Admin thông thường; chưa có router Ninja hoặc runtime LangGraph: `webcrm/urls.py:14`.

## Mục đích (Purpose)

Django tiếp nhận các sự kiện webhook/UI đã được xác thực, tạo trạng thái bền vững trên control-plane, sau đó gọi LLM sidecar độc lập thông qua một hợp đồng có phiên bản và được xác thực (authenticated versioned contract). Đây là tầng điều phối, không phải là dịch vụ ủy quyền cho LLM.

## Điểm nối tích hợp HIỆN TRẠNG (AS-IS integration seams)

- Các route website/contact và app: `webcrm/urls.py:14`.
- Luồng tạo/chuyển đổi Request trên Admin: `crm/site/requestadmin.py:256`.
- Quyền hạn hiện có: `crm/utils/clarify_permission.py:6`.
- Trích xuất vai trò người dùng hiện có: `common/utils/usermiddleware.py:74`.

## Vòng đời MỤC TIÊU (TARGET lifecycle)

```text
tiếp nhận sự kiện → xác nhận tính lũy nghiệm (idempotency claim) → AgentRun → sidecar đọc / tạo đề xuất
→ Quyết định chính sách (PolicyDecision) → đề xuất được lưu bền vững
→ từ chối | xác nhận phê duyệt nguyên tử (atomic approval claim) → domain service
→ hoàn tất (completed) | cần chú ý (needs_attention)
```

Tính duy nhất của sự kiện gửi đến (inbound event) phải nhận biết được nhà cung cấp (provider-aware), ví dụ `(channel, provider_event_id)`; chỉ dùng hash của sự kiện là không đủ khi đã biết ngữ nghĩa phát lại (replay semantics) của nhà cung cấp. Sidecar chỉ nhận một run/thread ID ẩn danh (opaque), phạm vi năng lực được cấp phép, phiên bản release/tool, context đã được làm sạch và deadline thời gian xử lý.

## Phê duyệt và tiếp tục (Approval and resume)

Đường dẫn request phê duyệt nắm giữ run ID. Django trích xuất người phê duyệt từ session/token và nạp đề xuất ở phía server. Hành vi bắt buộc:

1. Xác minh run đang ở trạng thái chờ (pending) và đề xuất thuộc về run trong path;
2. Xác thực quyền của người phê duyệt đối với hành động trong đề xuất và bản ghi tương ứng;
3. Dùng `select_for_update` / cập nhật có điều kiện để xác nhận quyền sở hữu duy nhất cho đúng một đề xuất;
4. Tạo mới hoặc tái sử dụng sổ cái thực thi duy nhất `(run_id, tool_call_id)`;
5. Thực thi qua domain service / outbox;
6. Trả về kết quả cuối cùng đã lưu khi có retry hoặc double-click.

Lỗi timeout không thể chứng minh thao tác ghi có được commit hay không. Đánh dấu hiệu ứng mơ hồ là `NEEDS_ATTENTION`, bảo toàn correlation/evidence và không tự động chạy lại.

## Ranh giới LangGraph (LangGraph boundary)

LangGraph là runtime sidecar, không phải supervisor của Django. Stage I dùng một `StateGraph` phẳng với capability do Agent 1 allowlist: `knowledge` (Agent 2), `operations` (Agent 3) hoặc `sales` (Agent 4). Agent 0 policy và Agent 1 ingress/run ownership nằm ngoài graph; graph không tự chọn agent/tool và không có node CRM execution.

Sidecar nhận `run_id`, `thread_id = AgentRun UUID`, capability, release/tool version, context đã làm sạch, evidence DTO và deadline. Nó chỉ trả read result, draft, proposal, handoff request hoặc lỗi schema-valid. Django kiểm schema/version/tool, lưu proposal, rồi mới gọi policy. Mọi field lạ, release cũ, tool cấm hoặc context chưa làm sạch đều bị từ chối.

Nếu dùng `interrupt()`, graph phải compile với checkpointer bền vững, backend được setup trước, least-privilege state store tách CRM DB và retention được ghi nhận. Pause chỉ xảy ra sau khi proposal đã được Django lưu bền vững. Resume endpoint phải lock/claim proposal và chạy domain service trước; sau đó mới gọi `Command(resume=terminal_result)`. `interrupt()` chạy lại node khi resume nên node pause không được tạo proposal, gửi request hay tạo tác dụng phụ trước interrupt.

Checkpoint không phải nguồn chân lý nghiệp vụ; `AgentRun`, `ActionProposal`, `PolicyDecision` và ledger Django mới là nguồn chân lý. Crash sau proposal chỉ truy vấn Django theo run/proposal ID; timeout sau write thành `NEEDS_ATTENTION`, không retry mù.

## Các route ban đầu (Initial routes)

| Hợp đồng (Contract) | Năng lực ban đầu (Initial capability) |
|---|---|
| Inbound acceptance (Tiếp nhận đầu vào) | Tạo run bền vững và lũy nghiệm (idempotent) |
| Context request (Yêu cầu context) | Chỉ đọc, phân phạm vi và đã làm sạch |
| Proposal submission (Gửi đề xuất) | Xác thực schema, không tự thực thi |
| Approve/reject (Duyệt / từ chối) | Xác nhận quyền xử lý nguyên tử được cấp phép |
| Status (Trạng thái) | Xem run / audit theo phạm vi tác nhân |

Các kết nối tiếp nhận từ bên ngoài và tự động hóa hướng tới khách hàng được tạm hoãn. Bắt đầu với các request chạy bóng (shadow) chỉ đọc / nội bộ.

## Các bài test bắt buộc (Required tests)

- Trùng lặp sự kiện đầu vào (duplicate inbound event);
- Lệch tác nhân / run (actor/run mismatch);
- Phê duyệt đồng thời hai lần (concurrent double approval);
- Khôi phục sau sự cố sập sidecar / khôi phục checkpoint;
- Từ chối đề xuất / release đã lỗi thời;
- Timeout sau thao tác domain;
- Sidecar không thể yêu cầu tool bị cấm hoặc context chưa làm sạch.

## Tài liệu tham khảo (References)

- [Vòng đời tổng thể (Master lifecycle)](../multi_agent_crm_upgrade_specification.md#41-lifecycle)
- [Hướng dẫn LangGraph sidecar](../langgraph_sidecar_execution.md)
- [Agent 2 GraphRAG-lite](agent_2_graphrag_knowledge.md)
- [Engine chính sách (Policy engine)](agent_0_supervisor.md)



---

<a id="source-docs-agents-agent_2_graphrag_knowledge-md"></a>

## 📄 Phần Tài Liệu: `docs/agents/agent_2_graphrag_knowledge.md`

# Agent 2 — Hệ thống Tri thức GraphRAG-lite (GraphRAG-lite Knowledge System)

## 1. Trạng thái và Vị trí Kiến trúc (Status & Context)

**MỤC TIÊU (TARGET) — chưa triển khai.** Triển khai chính thức tại **Phase 07** (Nền tảng tri thức & Local Retrieval) và **Phase 09** (Hướng dẫn bán hàng cho Sales).

- **Cơ sở dữ liệu:** Hiện tại hệ thống sử dụng SQLite mặc định. Việc chuyển đổi sang **PostgreSQL 16 + pgvector**, thiết lập các bảng đồ thị quan hệ trong Django, vòng đời chỉ mục và worker Celery indexer là điều kiện tiên quyết.
- **Vị trí cốt lõi:** Agent 2 là **hệ thống xử lý RAG trung tâm (Core RAG Engine)** của toàn bộ kiến trúc Multi-Agent CRM. Agent này chịu trách nhiệm cung cấp tri thức đã được kiểm chứng và trích dẫn chuẩn xác (grounded & cited evidence) cho Agent 1 (Orchestrator), Agent 4 (Sales Intelligence) và Agent 6 (Staff Copilot).

---

## 2. Phạm vi và Triết lý Thiết kế: Tại sao dùng GraphRAG-lite?

> **Tài liệu tham khảo chi tiết:** [Master Blueprint Kiến trúc GraphRAG](../graphrag/overview.md) đã được bổ sung, đặc tả chi tiết kiến trúc 6 tầng, pipeline ingestion, và cách tích hợp với LangGraph.

### 2.1 Khuyết tật của RAG phẳng truyền thống (Flat Vector RAG)
RAG truyền thống chỉ chia nhỏ tài liệu thành các đoạn rời rạc (chunks) rồi so khớp độ tương đồng ngữ nghĩa qua vector (Cosine similarity). Cách tiếp cận này bộc lộ những nhược điểm nghiêm trọng trong CRM:
1. **Mất liên kết quan hệ (Broken Relational Context):** Không nắm bắt được cấu trúc phân cấp sản phẩm (Product Hierarchy), quan hệ tương thích giữa các gói dịch vụ, hoặc điều khoản loại trừ.
2. **Không phân định được thứ bậc quy định:** Không nhận biết được chính sách đặc thù nào sẽ phủ quyết (override/supersede) chính sách chung.
3. **Nguy cơ ảo giác (Hallucination):** Khi LLM ghép nối các chunk rời rạc không có liên kết logic chặt chẽ, mô hình dễ tự suy diễn các cam kết kỹ thuật hoặc điều khoản giá sai lệch.

### 2.2 Giải pháp GraphRAG (Vector Lai Đồ thị Quan hệ)
Agent 2 kết hợp **Vector Semantic Search** với **Duyệt đồ thị quan hệ 1–2 bước (1–2 hop relational traversal)**:
- **Vector search** giúp tìm nhanh các đoạn văn bản tương đồng ngữ nghĩa với câu hỏi.
- **Knowledge Graph** kết nối các thực thể (Entity) qua các mối quan hệ có hướng (Relation) đã được kiểm chứng (như `COMPATIBLE_WITH`, `GOVERNED_BY`, `REQUIRES`), giúp mở rộng ngữ cảnh đầy đủ, chính xác và có thể kiểm chứng nguồn gốc.

### 2.3 Ranh giới phạm vi MVP (MVP Boundary)
- **Hỗ trợ:** Truy xuất cục bộ (Local Retrieval) kết hợp duyệt quan hệ 1–2 hop (dùng PostgreSQL + pgvector).
- **Tạm hoãn:** Tuyệt đối không áp dụng các thuật toán phân cụm Leiden đắt đỏ, báo cáo tóm tắt cộng đồng (community summaries), Global Search hay DRIFT Search cho đến khi có mô hình dữ liệu, chuẩn benchmark chất lượng và ngân sách vận hành được phê duyệt riêng. (Đã được định hình trong lộ trình tại `docs/graphrag/overview.md`).

---

## 3. Nguồn Dữ liệu & Danh sách Cấm Tuyệt đối (Eligibility & Strict Denylist)

### 3.1 Nguồn dữ liệu hợp lệ (Allowlisted Sources)
Chỉ nạp các bản ghi nguồn đáp ứng đầy đủ điều kiện phân quyền và đã được công bố chính thức:

| Nguồn (Source) | Model Django | Điều kiện hợp lệ bắt buộc (Eligibility Invariants) |
|---|---|---|
| **Tài liệu trợ giúp / Quy trình** | `help.Paragraph` | `draft=False`, `verification_required` đã được phê duyệt, ngôn ngữ (`language`) khớp yêu cầu, và nhãn hiển thị nhóm (`group visibility`) tương thích với tác nhân truy vấn: `help/models.py:89`. |
| **Sản phẩm / Dịch vụ CRM** | `crm.Product` | Thuộc phạm vi phòng ban / cơ sở (`department/base scope`) mà tác nhân được cấp quyền: `crm/models/product.py:29`. |

### 3.2 Danh sách cấm toàn cục (Strict Global Denylist)
Tuyệt đối **CẤM** đưa vào chỉ mục tri thức toàn cục các loại dữ liệu sau:
- Giao dịch bán hàng (`Deal`), Thanh toán (`Payment`), Thông tin khách hàng (`Contact`);
- Email riêng tư, nội dung tin nhắn chat của khách hàng, bản gỡ băng cuộc gọi thoại (`VoIP transcripts`), và bản ghi kiểm toán thô (`audit logs`).

*Quy tắc bất biến:* Khi một bản ghi nguồn bị thay đổi quyền truy cập, chuyển về bản nháp, hoặc bị xóa, hệ thống phải **vô hiệu hóa ngay lập tức** các chunk và thực thể liên quan trước lần truy xuất kế tiếp.

---

## 4. Mô hình Dữ liệu Đồ thị & Vector (Graph & Vector Data Model)

Hệ thống sử dụng 5 bảng chuyên dụng trên PostgreSQL + pgvector:

```text
┌─────────────────────────────────────────────────────────────┐
│                    KnowledgeActivePointer                   │
│   (scope, active_run_id, version, updated_at)               │
└──────────────────────────────┬──────────────────────────────┘
                               │ trỏ đến phiên bản active (CAS lock)
                               ▼
┌─────────────────────────────────────────────────────────────┐
│                      KnowledgeIndexRun                      │
│   (run_id, scope, slot [BLUE/GREEN], status, model, dim,    │
│    distance_metric, validation_report, created_at)          │
└──────────────┬──────────────────────────────┬───────────────┘
               │                              │
               ▼                              ▼
┌──────────────────────────────┐┌──────────────────────────────┐
│        GraphRAGChunk         ││       GraphRAGEntity         │
│ (chunk_id, run_id, hash,     ││ (entity_id, run_id, name,   │
│  source_model, source_id,    ││  entity_type, properties,    │
│  source_revision, tokens,    ││  source_chunk_ids)           │
│  access_labels, embedding)   │└──────────────┬───────────────┘
└──────────────────────────────┘               │
                                               ▼
                                ┌──────────────────────────────┐
                                │      GraphRAGRelation        │
                                │ (relation_id, run_id,        │
                                │  source_entity_id,           │
                                │  target_entity_id,           │
                                │  relation_type, properties,  │
                                │  evidence_chunk_id)          │
                                └──────────────────────────────┘
```

### Chi tiết các bảng dữ liệu:

1. **`KnowledgeIndexRun`**:
   - Quản lý phiên bản của mỗi đợt lập chỉ mục;
   - Cơ chế 2 slot **Blue / Green** cho phép tạo và kiểm thử chỉ mục nền mà không làm gián đoạn hệ thống đang chạy;
   - Lưu trữ metadata cố định: provider nhúng, tên model, số chiều (`dimension`), phương thức chuẩn hóa (`normalization`), độ đo khoảng cách (Cosine/L2);
   - Các trạng thái: `BUILDING` → `VALIDATING` → `ACTIVE` → `ROLLBACK` / `RETIRED`.

2. **`KnowledgeActivePointer`**:
   - Con trỏ duy nhất trên mỗi phạm vi (`scope`);
   - Sử dụng cơ chế khóa dòng `select_for_update` và cập nhật phiên bản có điều kiện CAS (Compare-And-Swap) để thăng cấp (promote) hoặc rollback nguyên tử.

3. **`GraphRAGChunk`**:
   - Lưu trữ đoạn văn bản sau khi chia nhỏ, mã băm nội dung (`content_hash`), số lượng token;
   - Vector nhúng `vector(dim)` lưu trữ trực tiếp trên PostgreSQL pgvector;
   - Nhãn bảo mật (`access_labels`) dùng để lọc ACL trước khi tìm kiếm;
   - Tham chiếu nguồn bất biến: `source_model`, `source_id`, `source_revision`.

4. **`GraphRAGEntity`**:
   - Các thực thể được bóc tách từ tài liệu, ví dụ:
     - `PRODUCT`: Tên gói phần mềm, module mở rộng, thiết bị phần cứng.
     - `POLICY`: Chính sách đổi trả, bảo hành, chiết khấu, SLA.
     - `REQUIREMENT`: Yêu cầu kỹ thuật, điều kiện tiên quyết, môi trường chạy.
     - `FEATURE`: Tính năng chi tiết, giới hạn tải, dung lượng lưu trữ.

5. **`GraphRAGRelation`**:
   - Mối quan hệ có hướng giữa hai thực thể:
     - `COMPATIBLE_WITH`: Sản phẩm A tương thích với Sản phẩm B.
     - `REQUIRES`: Tính năng X bắt buộc phải cài đặt gói cơ sở Y.
     - `GOVERNED_BY`: Gói sản phẩm A chịu sự chi phối bởi Chính sách bảo hành B.
     - `SUPERSEDES`: Điều khoản mới thay thế/phủ quyết điều khoản cũ.
     - `PART_OF`: Module con thuộc về gói giải pháp tổng thể.
   - Mỗi liên kết bắt buộc mang `evidence_chunk_id` làm bằng chứng xác thực nguồn gốc.

---

## 5. Đường ống Lập chỉ mục Đa tầng (Staged Ingestion Pipeline)

Toàn bộ quy trình lập chỉ mục được thực thi bất đồng bộ thông qua Celery indexer worker theo mô hình phân tầng nghiêm ngặt:

```text
Nguồn dữ liệu CRM (help.Paragraph, crm.Product)
       │
       ▼ [Bước 1: Quét điều kiện & Lập Manifest]
Manifest nguồn (Ghi nhận source_pk, revision_hash, access_labels)
       │
       ▼ [Bước 2: Phân đoạn & Băm nội dung (Chunking)]
Các đoạn Chunk Staging (Loại bỏ trùng lặp nội dung)
       │
       ▼ [Bước 3: Bóc tách Thực thể & Quan hệ (Ontology Extraction)]
Đồ thị thực thể (GraphRAGEntity & GraphRAGRelation)
       │
       ▼ [Bước 4: Tạo Vector Embeddings]
Vector nhúng pgvector (Sử dụng model đã cấu hình)
       │
       ▼ [Bước 5: Cổng thẩm định Staging (Validation Gate)]
Kiểm tra Schema + Số lượng + Golden Query Benchmark + Chặn ACL
       │
       ├─► [THẤT BẠI] ──► Giữ trạng thái LỖI, hủy phát hành, lưu log đối soát.
       │
       ▼ [Bước 6: Thăng cấp Con trỏ Nguyên tử (CAS Promotion)]
Cập nhật KnowledgeActivePointer trong 1 Transaction duy nhất
       │
       ▼
Chỉ mục mới chuyển sang phục vụ (ACTIVE) — Slot cũ chuyển sang dự phòng (Rollback ready)
```

### Quy tắc Embedding:
- Sử dụng adapter có thể cấu hình. Mặc định ưu tiên các model embedding cục bộ (local/replaceable) đối với dữ liệu nội bộ.
- Gemini Embedding chỉ được phép áp dụng cho tập tài liệu công khai / rủi ro thấp sau khi đã đánh giá thỏa thuận DPA, vùng lưu trữ và chính sách bảo mật.
- Bất kỳ thay đổi nào về model, số chiều (dimension) hoặc độ đo khoảng cách đều bắt buộc phải kích hoạt một lượt **lập chỉ mục lại toàn bộ (full reindex)**; tuyệt đối cấm cập nhật tại chỗ (in-place update) trên schema cũ.

---

## 6. Hợp đồng với LangGraph sidecar (Sidecar contract)

Agent 2 là node `knowledge` của graph; nó không tự tải CRM ORM từ sidecar. Django xác thực actor và tạo query DTO gồm `run_id`, scope/access labels server-derived, query đã làm sạch, active index run và deadline. Retrieval trả một trong ba kết quả schema-versioned:

- `GROUNDED_ANSWER_CONTEXT`: citations/safe snippets/graph paths đã revalidate;
- `NO_RELEVANT_KNOWLEDGE`: không đủ evidence, không có câu trả lời suy đoán;
- `HANDOFF_REQUIRED`: scope hoặc freshness cần chuyên viên xử lý.

Mỗi citation mang `source_id`, `source_revision`, `index_run_id`, `graph_path`, `verified_at` và safe snippet. Sidecar chỉ tổng hợp từ DTO này. Khi visibility/revision/source bị thu hồi, Django tạo invalidation event; retrieval kiểm active pointer và source revision lại trước response, không đợi graph checkpoint hết hạn.

## 7. Quy trình Truy xuất Lai 4 Bước (4-Step Hybrid Retrieval Flow)

Khi một tác nhân (Sales, Operator, hoặc Copilot) đưa ra câu hỏi, Agent 2 xử lý truy xuất theo đúng 4 bước cô lập:

```text
Yêu cầu truy vấn từ Tác nhân (Query + Actor Context)
       │
       ▼
┌─────────────────────────────────────────────────────────────┐
│ Bước 1: LỌC PHÂN QUYỀN TRƯỚC (Pre-retrieval ACL Filtering) │
│ - Django trích xuất actor, phòng ban, nhóm người dùng.      │
│ - Tạo bộ lọc nhãn quyền (access_labels) ở cấp database.    │
│ - Loại bỏ 100% dữ liệu không được phép TRƯỚC KHI tìm vector.│
└──────────────────────────────┬──────────────────────────────┘
                               │
                               ▼
┌─────────────────────────────────────────────────────────────┐
│ Bước 2: TRUY XUẤT LAI (Hybrid Vector + 1–2 Hop Graph)       │
│ - Tìm kiếm Top-K chunks tương đồng nhất qua khoảng cách     │
│   Cosine trên pgvector.                                     │
│ - Từ các Entity gắn với Top-K chunks, duyệt đồ thị 1–2 bước │
│   để lấy các quan hệ ràng buộc (REQUIRES, GOVERNED_BY...).  │
│ - Tổng hợp thành đồ thị ngữ cảnh cục bộ (subgraph context). │
└──────────────────────────────┬──────────────────────────────┘
                               │
                               ▼
┌─────────────────────────────────────────────────────────────┐
│ Bước 3: TÁI THẨM ĐỊNH NGUỒN & TRÍCH DẪN (Post-Verification) │
│ - Kiểm tra lại phiên bản nguồn (source revision/freshness).  │
│ - Tạo đoạn trích an toàn (Safe Snippet) đã lọc PII.         │
│ - Gán citation_id, source_id, index_run_id, graph_path.     │
└──────────────────────────────┬──────────────────────────────┘
                               │
                               ▼
┌─────────────────────────────────────────────────────────────┐
│ Bước 4: ĐÓNG GÓI BỐI CẢNH AN TOÀN CHO LLM SIDECAR           │
│ - Nếu đủ bằng chứng hợp lệ: Gửi DTO bằng chứng sang Sidecar │
│   để sinh câu trả lời có trích dẫn rõ ràng.                 │
│ - Nếu thiếu bằng chứng / vi phạm quyền / tài liệu lỗi thời: │
│   ► KÍCH HOẠT FAIL-CLOSED: Trả về trạng thái NO-ANSWER hoặc │
│     yêu cầu bàn giao (Handoff), tuyệt đối không suy đoán.   │
└─────────────────────────────────────────────────────────────┘
```

---

## 8. Hợp đồng Trích dẫn & Cơ chế Đóng An toàn (Citation & Fail-Closed)

### 7.1 Cấu trúc DTO của Trích dẫn (Citation Schema)
Mỗi trích dẫn trả về cho LLM Sidecar và giao diện người dùng phải tuân thủ schema bất biến:
```json
{
  "citation_id": "cit_20260927_001",
  "source_model": "help.Paragraph",
  "source_id": 89,
  "source_revision": "rev_b4c891a",
  "index_run_id": "run_pgv_20260927_01",
  "graph_path": ["Product:CloudCRM", "GOVERNED_BY", "Policy:SLA_99_9"],
  "safe_snippet": "Hệ thống CloudCRM cam kết mức độ sẵn sàng dịch vụ 99.9% theo điều khoản hỗ trợ tiêu chuẩn...",
  "verified_at": "2026-09-27T02:15:00Z"
}
```

### 7.2 Bất biến Không Bịa đặt (Anti-Hallucination & Fail-Closed Invariant)
1. **Bắt buộc có căn cứ (Grounded Output):** LLM Sidecar chỉ được phép tổng hợp nội dung dựa trên danh sách `citations` nhận được từ Agent 2. Sidecar không có quyền truy cập cơ sở dữ liệu CRM và không được tự ý suy đoán kiến thức ngoài tập trích dẫn.
2. **Cơ chế Đóng an toàn (Fail-Closed / No-Answer):** Khi không tìm thấy tài liệu phù hợp, tài liệu nguồn đã bị sửa đổi hoặc quyền truy cập của người dùng bị thu hồi, Agent 2 lập tức trả về phản hồi chuẩn: `NO_RELEVANT_KNOWLEDGE` hoặc đề xuất chuyển tiếp chuyên viên (Human Handoff).
3. **Tính chất dữ liệu phái sinh:** Bản tóm tắt do LLM tạo ra chỉ là kết quả phái sinh (derived output), nguồn chân lý nghiệp vụ tối thượng luôn là bản ghi gốc trong cơ sở dữ liệu Django.

---

## 9. Các Kịch bản Kiểm thử Bắt buộc (Required Tests & Quality Gates)

Một giai đoạn triển khai GraphRAG chỉ được coi là hoàn tất khi vượt qua toàn bộ các bài test độc lập:

1. **Kiểm thử loại trừ ACL (ACL Denial Tests):**
   - Người dùng không thuộc nhóm quy định không thể nhìn thấy chunk của `help.Paragraph`;
   - Tác nhân khác phòng ban không thể truy xuất sản phẩm ngoài phạm vi phụ trách;
   - Bản nháp (`draft=True`) và tài liệu chưa xác thực (`verification_required=True`) bị loại trừ 100% trước khi tìm kiếm vector.
2. **Kiểm thử tính toàn vẹn của Đồ thị (Graph Integrity Tests):**
   - Đảm bảo duyệt đúng giới hạn 1–2 hop; không duyệt vòng lặp vô tận;
   - Các cạnh quan hệ bắt buộc trỏ tới đúng thực thể và có chunk bảo chứng hợp lệ.
3. **Kiểm thử Vô hiệu hóa (Invalidation Tests):**
   - Khi sửa đổi nội dung hoặc thu hồi quyền của `Paragraph`, các chunk/entity tương ứng lập tức bị đánh dấu hết hạn và không xuất hiện trong kết quả truy vấn.
4. **Kiểm thử Thăng cấp và Rollback Con trỏ (CAS Concurrency Tests):**
   - Hai tiến trình thăng cấp đồng thời chỉ có đúng một tiến trình thắng cuộc;
   - Khi rollback, con trỏ quay lại phiên bản trước đó thành công và bảo toàn nguyên vẹn log đối soát.
5. **Kiểm thử Độ chính xác & Độ trễ (Golden Retrieval Benchmark):**
   - Đạt độ chính xác (Precision@K) và khả năng bao phủ theo bộ câu hỏi chuẩn (Golden Queries) đã cam kết;
   - Đo lường độ trễ P95 trong môi trường chuẩn hóa trước khi đưa vào sản xuất.

---

## 10. Tài liệu Tham khảo (References)

- [Mục tiêu GraphRAG tổng thể (Master GraphRAG target)](../multi_agent_crm_upgrade_specification.md#6-graphrag-lite-target)
- [Hướng dẫn LangGraph sidecar](../langgraph_sidecar_execution.md)
- [Đặc tả chi tiết Phase 07 (GraphRAG Foundation)](../plans/260928-multi-agent-crm-stage-i/phase-07-graphrag-foundation.md)
- [Đặc tả chi tiết Phase 07 (GraphRAG Foundation)](../../plans/260928-multi-agent-crm-stage-i/phase-07-graphrag-foundation.md)
- [Trạng thái bàn giao tri thức (Knowledge delivery status)](../site/ai-delivery-status.md)
- [Tô-pô năng lực Agent (Capability topology)](README.md)



---

<a id="source-docs-agents-agent_3_operations-md"></a>

## 📄 Phần Tài Liệu: `docs/agents/agent_3_operations.md`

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



---

<a id="source-docs-agents-agent_4_sales_intelligence-md"></a>

## 📄 Phần Tài Liệu: `docs/agents/agent_4_sales_intelligence.md`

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



---
