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
