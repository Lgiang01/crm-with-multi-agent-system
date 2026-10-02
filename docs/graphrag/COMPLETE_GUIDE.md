# CẨM NANG TOÀN DIỆN VỀ KIẾN TRÚC & THỰC THI GRAPHRAG

> Hợp nhất tài liệu thiết kế tổng thể và hướng dẫn mã nguồn triển khai GraphRAG trên PostgreSQL + pgvector.

## 📑 Mục Lục Tài Liệu Hợp Nhất (Consolidated Table of Contents)

- [docs/graphrag/overview.md](#source-docs-graphrag-overview-md)
- [docs/graphrag/implementation_guide.md](#source-docs-graphrag-implementation_guide-md)

---

<a id="source-docs-graphrag-overview-md"></a>

## 📄 Phần Tài Liệu: `docs/graphrag/overview.md`

# KIẾN TRÚC VÀ TÍCH HỢP GRAPHRAG CHO HỆ THỐNG MULTI-AI AGENT CRM

Tài liệu này là bản thiết kế tổng thể (Master Blueprint) bổ sung phương pháp tiếp cận **GraphRAG** vào kiến trúc `crm-with-multi-agent-system`, thay thế cho phương pháp RAG truyền thống.

## 1. Tóm Tắt Điều Hành (Executive Summary)

Dự án `crm-with-multi-agent-system` đang chuyển đổi từ hệ thống Django nguyên khối sang kiến trúc Multi-AI Agent với cơ chế **Bounded Autonomy**. Django đóng vai trò Control Plane (đưa ra quyết định cuối cùng và quản lý dữ liệu), trong khi LLM Sidecar (LangGraph) đóng vai trò Inference Engine.

Để Agent 2 (Knowledge Agent) hoạt động chính xác, giải quyết vấn đề ảo giác (hallucination) và bảo toàn phân quyền truy cập, dự án áp dụng **GraphRAG**. Thay vì chỉ tìm kiếm theo vector tương đồng (Cosine Similarity trên pgvector), hệ thống sẽ trích xuất Thực thể (Entities), Quan hệ (Relationships) và Sự kiện (Claims/Facts) thành một Đồ thị Tri thức (Knowledge Graph) kết hợp với Vector Index, cho phép AI truy xuất theo ngữ cảnh toàn vẹn và có khả năng truy vết nguồn gốc (Provenance) chính xác.

## 2. Giả Định và Thông Tin Cần Làm Rõ
- **Hạ tầng cơ sở**: Sử dụng PostgreSQL 17 + `pgvector`. (Chưa chốt việc dùng Graph Database chuyên dụng như Neo4j hay Memgraph, tạm giả định dùng Graph trên PostgreSQL/Relational schema để tương thích Django).
- **Dữ liệu**: Nguồn dữ liệu mấu chốt hiện tại là bảng `help_paragraph` (Knowledge Base của CRM).
- **Phân quyền**: Tuân thủ tuyệt đối Pre-retrieval ACL Filtering từ Django.

---

## PHẦN 1. TỔNG QUAN GRAPHRAG

### 1.1 GraphRAG là gì?
GraphRAG (Graph Retrieval-Augmented Generation) là bước tiến hóa của RAG truyền thống. Thay vì chia nhỏ tài liệu thành các đoạn (chunks) độc lập và chỉ dùng vector embeddings, GraphRAG sử dụng LLM ở pha Ingestion để "đọc hiểu" toàn bộ tài liệu, trích xuất cấu trúc Đồ thị Tri thức (Knowledge Graph) bao gồm: Thực thể (Entity), Mối quan hệ (Relation), và Mệnh đề (Fact/Claim). Khi truy vấn, AI Agent sẽ duyệt trên đồ thị này để thu thập ngữ cảnh phong phú và chính xác hơn.

### 1.2 Sự khác biệt so với RAG truyền thống
RAG truyền thống bị "mù" về mặt cấu trúc tổng thể. Khi tài liệu bị băm nhỏ, mối liên hệ giữa đoạn 1 và đoạn 10 bị cắt đứt. GraphRAG giải quyết điểm mù này bằng cách lưu trữ các "cạnh" (edges) kết nối thông tin lại với nhau.

### 1.3 Vì sao GraphRAG phù hợp với CRM dự án?
- **Quan hệ nghiệp vụ phức tạp:** CRM có nhiều thực thể đan chéo (Deal -> Customer -> Policy -> Ticket).
- **Truy vết nguồn gốc (Provenance):** Agent 2 BẮT BUỘC phải trích dẫn (citation) chính xác. GraphRAG lưu trữ liên kết chặt chẽ từ Node về tài liệu gốc.
- **Giảm Hallucination:** Agent được cung cấp "Sự kiện" (Facts) cấu trúc cứng thay vì các đoạn text rời rạc, hỗ trợ chiến lược Fail-Closed.
- **Trả lời câu hỏi đa bước / Tổng hợp:** Trả lời tốt các câu hỏi dạng "Quy trình xử lý hoàn tiền liên quan đến các phòng ban nào?".

### 1.4 Các Khái Niệm Quan Trọng (Glossary)
- **Entity (Node):** Thực thể có tên cụ thể (VD: "Quy trình Hoàn tiền", "Khách hàng VIP").
- **Relation (Edge):** Mối liên hệ giữa 2 entities (VD: "REQUIRES", "BELONGS_TO").
- **Claim/Fact:** Một mệnh đề có thật được rút ra từ tài liệu gốc.
- **Chunk:** Đoạn text gốc được băm từ tài liệu.
- **Community:** Một cụm các entities liên kết chặt chẽ với nhau (clustering).
- **Community Summary:** LLM tóm tắt ý nghĩa của cả một Community, giúp Global Search nhanh chóng.
- **Provenance:** Nguồn gốc trích dẫn (Entity A được trích xuất từ Chunk B của Document C).
- **Hybrid Retrieval:** Kết hợp truy vấn Vector, Keyword và Graph Traversal.

### 1.5 Bảng So Sánh

| Tiêu chí | RAG Thông thường | GraphRAG | Nhận xét cho dự án CRM |
| :--- | :--- | :--- | :--- |
| **Pha Ingestion (Index)** | Rẻ, nhanh, chỉ chia chunk & nhúng vector | Đắt hơn, chậm hơn (LLM chạy extraction) | Chấp nhận trade-off để đổi lấy độ chính xác cao. |
| **Độ chính xác cục bộ (Local)** | Tốt (nếu câu hỏi khớp từ vựng/ngữ nghĩa) | Rất tốt (ngữ cảnh phong phú hơn) | Hỗ trợ Agent 2 tốt hơn. |
| **Câu hỏi Tổng hợp (Global)** | Rất kém (dễ lạc đề, mất ý chính) | Xuất sắc (nhờ Community Summary) | Phù hợp khi truy vấn bức tranh lớn của quy trình. |
| **Truy vết (Provenance)** | Có thể làm (qua metadata chunk) | Chính xác tuyệt đối, cấu trúc rõ ràng | Đáp ứng yêu cầu Bounded Autonomy. |
| **Xử lý quan hệ gián tiếp** | Kém (nằm ở 2 chunk khác nhau) | Tốt (nhờ các bước nhảy Graph Traversal) | Quan trọng với logic chéo giữa Policy và Operations. |

---

## PHẦN 2. VỊ TRÍ CỦA GRAPHRAG TRONG KIẾN TRÚC HIỆN TẠI

Theo triết lý **"Tự chủ trong ranh giới đóng"**, GraphRAG KHÔNG đứng độc lập mà được nhúng vào quy trình giữa Django Control Plane và AI Sidecar.

### 2.1 Sơ đồ Kiến trúc

```text
 [User/Agent] ──(Query)──► [LangGraph Agent 2]
                                │
                                ▼ (Call Tool: search_graphrag)
                         [AI Service (Inference)]
                                │
                                ▼ (Internal API)
┌─────────────────────────────────────────────────────────────┐
│                       DJANGO CONTROL PLANE                  │
│                                                             │
│ 1. Agent 0 (Policy Engine): ACL Check, User RBAC Context    │
│ 2. GraphRAG Controller:                                     │
│    ├── Query Decomposition                                  │
│    ├── Pre-retrieval ACL Filtering (chỉ lấy allowed chunks) │
│    ├── Vector Search (pgvector)                             │
│    ├── Graph Traversal (1-2 Hops)                           │
│    └── Context Assembly & Citation Attachment               │
└──────────────────────────────┬──────────────────────────────┘
                               │
                               ▼
                    [PostgreSQL 17 Database]
          (Bảng Chunks, Entities, Relations, Documents)
```

### 2.2 Trách nhiệm Component
- **Django (Control Plane):** Lưu trữ toàn bộ dữ liệu Graph, thực thi ACL (phân quyền) cứng trước khi search, cung cấp Search API nội bộ cho Agent. Đóng gói kết quả (Context) an toàn.
- **AI Service (LangGraph):** Gọi Search API của Django. Nhận Context dạng cấu trúc (JSON). Tổng hợp câu trả lời dựa trên context.
- **GraphRAG Pipeline (Background Worker - Celery):** Đồng bộ dữ liệu, băm chunk, gọi LLM trích xuất đồ thị, lưu vào Database. (Cần Human Approval nếu sửa đổi ontology nhạy cảm).
- **Dữ liệu đọc/ghi:** AI Service chỉ đọc kết quả Graph qua API. Chỉ Celery Worker mới có quyền ghi/update Graph (dưới sự kiểm soát của Django).

---

## PHẦN 3. KIẾN TRÚC TẦNG GRAPHRAG (LAYERED ARCHITECTURE)

Đề xuất kiến trúc 6 tầng để xây dựng và truy xuất GraphRAG.

### 1. Source Layer (Tầng Nguồn)
- **Thành phần:** `help_paragraph`, tài liệu chính sách, ticket history, API docs.
- **Input:** Raw text, Markdown.
- **Rủi ro:** Dữ liệu quá hạn, chứa PII.
- **Checklist:** [x] Dữ liệu có version, [x] Có cờ trạng thái hiệu lực.

### 2. Ingestion Layer (Tầng Tiêu hóa)
- **Thành phần:** Celery Task, Text Splitter, LLM Extraction prompt.
- **Quy trình:** Text -> Chuẩn hóa -> Chunking -> Lọc PII -> Trích xuất Entity/Relation -> Gán Provenance.
- **Rủi ro:** LLM extraction không ổn định, tốn kém token.
- **Checklist:** [x] Sử dụng prompt nghiêm ngặt, [x] Bắt buộc output format (JSON).

### 3. Graph Construction Layer (Tầng Kiến tạo Đồ thị)
- **Thành phần:** Entity Resolution (Gộp các entity cùng nghĩa "Hệ thống CloudCRM" và "CloudCRM"), Confidence Scoring.
- **Rủi ro:** Đồ thị rác (nhiều entity trùng lặp).
- **Checklist:** [x] Chạy thuật toán Entity Resolution định kỳ.

### 4. Indexing Layer (Tầng Chỉ mục)
- **Thành phần:** Vector Index trên PostgreSQL (`pgvector`) cho Entity description và Chunk. Graph Index cho các cạnh (Edges). Community Detection (Hierarchical Leiden algorithm).
- **Rủi ro:** Vector index chưa tối ưu HNSW.
- **Checklist:** [x] Tạo index HNSW hoặc IVFFlat, [x] Tối ưu batch insert.

### 5. Retrieval Layer (Tầng Truy xuất)
- **Thành phần:** Local Search, Global Search, Reranking, Context Budget (đảm bảo không vượt quá token limit).
- **Rủi ro:** Context quá dài gây tràn token.
- **Checklist:** [x] Phân quyền ACL trước khi truy xuất, [x] Giới hạn số lượng Entities/Chunks trả về.

### 6. Integration Layer (Tầng Tích hợp)
- **Thành phần:** REST/gRPC API từ Django, Tool bindings cho LangGraph.
- **Rủi ro:** Latency quá cao làm nghẽn Agent.
- **Checklist:** [x] Streaming status về cho UI, [x] Cache kết quả phổ biến.

---

## PHẦN 4. PIPELINE XÂY DỰNG KNOWLEDGE GRAPH

| Bước | Mục đích | Input | Output | Công nghệ gợi ý | Rủi ro | Checklist |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1. Chọn nguồn | Xác định tài liệu hợp lệ | Database Records | Text list | Django ORM | Dính tài liệu `draft` | Chỉ chọn `is_published=True` |
| 2. Chunking | Cắt ngữ nghĩa | Text | Chunks | Langchain RecursiveSplitter | Cắt đứt ngữ nghĩa | Overlap 10-15% |
| 3. Extraction | Lấy Node/Edge/Fact | Chunks | JSON (Entities, Relations) | GPT-4o-mini / Gemini Flash (Prompt kỹ) | Ảo giác / Format sai | Dùng Structured Output |
| 4. Provenance | Truy vết nguồn gốc | JSON, Chunk_ID | Node/Edge + Source ID | Python Logic | Mất liên kết | Ràng buộc Foreign Key |
| 5. Entity Resolution | Gộp Node trùng lặp | Graph thô | Graph gọn gàng | LLM Similarity hoặc thuật toán NLP | Gộp nhầm Node khác nghĩa | Bắt đầu với thuật toán nhúng (Embedding cosine) |
| 6. Indexing | Sinh Vector | Node, Chunk | Vectors | OpenAI Embeddings / Voyage | Trượt Rate Limit | Xử lý Batch & Retry |
| 7. Commit | Lưu DB | Node/Edge/Vec | pgvector tables | Django ORM | Tranh chấp ghi | Sử dụng Transaction |

---

## PHẦN 5. MÔ HÌNH DỮ LIỆU CHO GRAPHRAG

Với hệ thống dùng PostgreSQL (để nhất quán với kiến trúc Django), ta có thể mô phỏng Graph bằng Relational Model + pgvector.

### Node Types (Entity Label)
- `Document`, `Chunk`, `Entity`, `Person`, `Organization`, `Product`, `Policy`, `Process`, `Concept`, `Community`.

### Edge Types (Relation Type)
- `MENTIONS`, `BELONGS_TO`, `RELATED_TO`, `DEPENDS_ON`, `HAS_POLICY`, `CITES`, `SUMMARIZES`.

### Bảng Cơ Sở Dữ Liệu Gợi Ý (Django Models)
- `GraphDocument`: Lưu tài liệu gốc.
- `GraphChunk`: Lưu chunk text, có `embedding` (VectorField), FK tới `GraphDocument`, `access_labels`.
- `GraphEntity`: Lưu Node, có `name`, `type`, `description`, `embedding`.
- `GraphRelation`: Lưu Edge, `source_entity`, `target_entity`, `relation_type`, `description`, `weight/confidence`.
- `GraphProvenance`: Bảng trung gian (Many-to-Many) nối `GraphEntity`/`GraphRelation` với `GraphChunk` (Để biết Entity này lấy từ Chunk nào).

### So sánh Lựa chọn Lưu trữ

| Phương án | Ưu điểm | Nhược điểm | Khi nào dùng | Mức độ phù hợp Django |
| :--- | :--- | :--- | :--- | :--- |
| **PostgreSQL + pgvector (Mô phỏng Graph)** | Dùng chung 1 DB, dễ join với bảng quyền (RBAC), dễ maintain. | Truy vấn graph sâu (>3 hops) phức tạp (đòi hỏi CTE rườm rà). | Quy mô đồ thị nhỏ/vừa, duyệt 1-2 hop. | **RẤT CAO (Khuyên dùng cho Phase 1)** |
| **Neo4j + Vector Index** | Chuẩn Graph, Cypher query mạnh mẽ, dễ trực quan hóa. | Phải duy trì thêm 1 DB, đồng bộ quyền (ACL) phức tạp. | Khi đồ thị khổng lồ, quan hệ đan xen cực kỳ phức tạp. | THẤP (Đòi hỏi chi phí hạ tầng & Devops) |

*(Quyết định: Sử dụng PostgreSQL + pgvector + CTE Recursive Queries cho 1-2 hops để tận dụng tối đa hệ sinh thái Django hiện tại).*

---

## PHẦN 6. CƠ CHẾ RETRIEVAL CỦA GRAPHRAG

Để đảm bảo hiệu suất và an toàn, quá trình Retrieval tuân thủ kiến trúc phân quyền và truy xuất lai.

```text
User Query ──► [Agent 0: Lọc Context Quyền] 
                    │
                    ▼
[Django Controller: Pre-retrieval ACL Filtering] ──► Giữ lại tập `Allowed Chunks`
                    │
                    ▼
[Hybrid Retrieval: Vector (Semantic) + Keyword (BM25)]
      └─► Tìm ra Top-K Entities và Top-K Chunks
                    │
                    ▼
[Graph Expansion (1-2 Hops)] 
      └─► Từ Top-K Entities, dùng SQL CTE tìm các Relation liền kề.
                    │
                    ▼
[Context Assembly & Citation] 
      └─► Gom Chunks + Relations, đính kèm Citation ID, loại bỏ thông tin thừa.
                    │
                    ▼
               [LLM Prompt] ──► Trả về câu trả lời
```

### Các chiến lược Search
1. **Local Search:** Phù hợp câu hỏi cụ thể (Ví dụ: "Quy trình đổi trả sản phẩm X là gì?"). Vector search tìm Chunk/Entity liên quan -> Mở rộng đồ thị 1 hop để lấy các entity ràng buộc -> Trả về context.
2. **Global Search:** Phù hợp câu hỏi bao quát (Ví dụ: "Chủ đề chính trong tài liệu CSKH tháng này là gì?"). Tìm kiếm trên bảng `Community Summary` thay vì Chunk.
3. **Temporal Search:** Order by `valid_from` DESC, loại bỏ dữ liệu hết hiệu lực.

**Kiểm soát Token Budget:** Django sẽ giới hạn trả về tối đa X chunks và Y relations (đã được sắp xếp theo relevance score) trước khi ném vào State của LangGraph.

---

## PHẦN 7. TÍCH HỢP GRAPHRAG VỚI LANGGRAPH / AI AGENT

GraphRAG đóng vai trò là một "Retrieval Tool" mà Agent 2 (Knowledge Agent) có thể gọi. AI Agent không nắm giữ Graph, nó chỉ ra lệnh cho Django tìm kiếm.

### 7.1 Giao Tiếp Tool (Tool Schema Gợi Ý)
LangGraph Agent gọi Tool qua API với schema:

**Request:**
```json
{
  "query": "Điều kiện hoàn tiền cho khách VIP?",
  "search_mode": "hybrid",
  "top_k_chunks": 5,
  "top_k_entities": 10
  // User Context và Session Token được gửi qua Header/Middleware của Django, Agent không cần tự tạo.
}
```

**Response (Context Assembly):**
```json
{
  "status": "success",
  "context_summary": "Tài liệu nhắc đến 2 thực thể liên quan: [Chính sách VIP], [Quy trình Hoàn tiền]...",
  "citations": [
    {
      "citation_id": "cit_1",
      "entity": "Quy trình Hoàn tiền",
      "relations": ["REQUIRES -> Chính sách VIP"],
      "safe_snippet": "Khách hàng VIP được hoàn tiền trong 2h mà không cần duyệt cấp quản lý...",
      "source_id": "help_paragraph_102"
    }
  ],
  "fail_closed_warning": null
}
```

### 7.2 Tính An Toàn (Fail-Closed)
Nếu API trả về `citations` rỗng (do không tìm thấy hoặc bị chặn quyền), Agent State sẽ ghi nhận và LLM phải trả lời `"NO_RELEVANT_KNOWLEDGE"`, yêu cầu Handoff cho con người. **TUYỆT ĐỐI KHÔNG** để raw text quá lớn vào Agent State (gây ô nhiễm ngữ cảnh).

---

## PHẦN 8. DJANGO CẦN BỔ SUNG GÌ CHO GRAPHRAG?

Để vận hành, Django Control Plane cần phát triển các module:

1. **REST APIs:**
   - `POST /api/internal/graphrag/search`: Endpoint cho LangGraph Sidecar gọi tìm kiếm.
   - `POST /api/admin/graphrag/ingest`: Kích hoạt job băm tài liệu.
   - `GET /api/admin/graphrag/jobs/{job_id}`: Theo dõi trạng thái Celery job.
   - `GET /api/admin/graphrag/entities`: Quản trị viên xem Entity.

2. **Celery Background Tasks:**
   - `task_ingest_document(doc_id)`: Chạy pipeline băm -> extract -> embed -> lưu Graph.
   - `task_entity_resolution()`: Job chạy đêm để gộp các entity trùng lặp.

3. **Admin UI / Governance:**
   - Giao diện Django Admin tùy biến để xem Graph, cho phép đánh dấu xóa (Tombstone) các Entity sai lệch.

---

## PHẦN 9. FRONTEND / UI/UX CHO GRAPHRAG

Khi Agent 2 trả lời người dùng trên giao diện Next.js, UX cần cung cấp:

1. **Hiển thị Citation rõ ràng:** Đoạn text trả lời phải có footnote `[1], [2]`.
2. **Card Nguồn (Source Card):** Hover vào footnote hiện ra tooltip hoặc card hiển thị `safe_snippet` và tên tài liệu gốc.
3. **Đồ thị Trực quan (Mini Graph):** (Tùy chọn) Nếu câu trả lời phức tạp, hiển thị một component ReactFlow nhỏ biểu thị 3-4 node liên quan.
4. **Hệ thống Feedback:** Nút Thumbs up/down và nút "Báo cáo thông tin sai" (gửi thẳng về Django Admin để review lại Entity).
5. **Trạng thái (Loading States):** "Đang tìm kiếm tri thức..." -> "Đang mở rộng đồ thị..." -> "Đang tổng hợp...".

---

## PHẦN 10. BẢO MẬT VÀ PHÂN QUYỀN CHO GRAPHRAG

Checklist bảo mật bất biến:
- [x] **No Direct DB Access:** AI Agent chỉ gọi qua `/api/internal/graphrag/search`.
- [x] **Pre-retrieval Filtering:** Mọi câu SQL query tìm Vector/Graph ĐỀU PHẢI có mệnh đề `WHERE user_role IN access_labels`.
- [x] **PII Redaction:** Pipeline Ingestion phải che giấu PII (số điện thoại, thẻ tín dụng) trước khi lưu vào bảng Chunk/Entity.
- [x] **Prompt Injection Defense:** Làm sạch text nguồn (loại bỏ markdown độc hại, chuỗi điều hướng LLM) trước khi đưa vào prompt Ingestion.
- [x] **Audit Logging:** Mọi truy vấn search_graphrag đều ghi vào `ToolInvocation` (Execution Ledger) kèm User ID và Token budget đã tiêu.

---

## PHẦN 11. ĐÁNH GIÁ CHẤT LƯỢNG GRAPHRAG (EVALUATION)

| Metric | Ý nghĩa | Cách đo | Ngưỡng mục tiêu | Chủ sở hữu |
| :--- | :--- | :--- | :--- | :--- |
| **Groundedness** | LLM không bịa đặt ngoài tài liệu | Dùng LLM Judge so sánh Answer vs Citations | > 95% | Data QA |
| **Retrieval Recall** | Lấy đủ context cần thiết | Golden Dataset (Bộ QA test chuẩn) | > 85% | ML Engineer |
| **Entity Precision** | Trích xuất Node đúng | Review thủ công ngẫu nhiên (Sampling) | > 90% | Knowledge Admin |
| **Latency (P95)** | Độ trễ truy vấn Local Search | APM Logs (Datadog/Prometheus) | < 2s | Backend/DevOps |
| **Token Cost / Query** | Chi phí trung bình mỗi câu hỏi | Token tracker trên Django Middleware | < $0.01 / query | Product Manager|

---

## PHẦN 12. VẬN HÀNH VÀ GIÁM SÁT (RUNBOOKS)

**Tình huống: Graph trả lời sai kiến thức / Bịa đặt**
1. **Cô lập:** User bấm "Báo cáo sai". Alert gửi về kênh Slack #ai-alerts.
2. **Triag:** Admin lấy `citation_id` từ log, truy ngược về Entity và Chunk trong Django Admin.
3. **Khắc phục nhanh:** Đánh dấu Entity/Chunk đó là `is_active=False` (Tombstone). GraphRAG tự động ẩn dữ liệu này ở lần query sau.
4. **Khắc phục gốc rễ:** Sửa tài liệu nguồn (`help_paragraph`), trigger Celery task Ingestion để tạo Entity mới.

**Tình huống: Ingestion Job thất bại liên tục**
1. Kiểm tra giới hạn Rate Limit của API cung cấp LLM (OpenAI/Google).
2. Xử lý backoff retry trong Celery.
3. Rollback (xóa các Entity/Chunk của Job ID bị lỗi một cách gọn gàng nhờ Database Transaction).

---

## PHẦN 13. LỘ TRÌNH TRIỂN KHAI GRAPHRAG

Đề xuất triển khai bám sát giai đoạn 1 của Master Blueprint.

- **Bước 1: Proof of Concept (Offline)**
  - Mục tiêu: Chạy pipeline trích xuất trên 100 tài liệu `help_paragraph` ra file JSON, đánh giá chất lượng prompt.
- **Bước 2: GraphRAG Foundation (Django)**
  - Mục tiêu: Xây dựng Schema PostgreSQL + pgvector, viết Celery task.
- **Bước 3: Tích hợp Agent 2**
  - Mục tiêu: Hoàn thiện API Search, gắn Tool vào LangGraph, bật Pre-retrieval ACL.
- **Bước 4: UI/UX & Feedback Loop**
  - Mục tiêu: Render citation trên Next.js, tính năng Handoff, lưu Audit log.
- **Bước 5: Tối ưu Hóa**
  - Mục tiêu: Chạy Entity Resolution, thêm HNSW index, giảm độ trễ, kích hoạt Global Search.

---

## PHẦN 14. CẬP NHẬT TÀI LIỆU DỰ ÁN

Cây tài liệu sẽ được lưu trữ tại `docs/graphrag/` và bao gồm:
1. `docs/graphrag/overview.md` (Tài liệu Blueprint này - Sở hữu: Solutions Architect).
2. `docs/graphrag/implementation_guide.md` (Tài liệu Hướng dẫn Thực thi chi tiết Step-by-Step cho Backend/ML Engineer).
3. `docs/graphrag/architecture.md` (Chi tiết schema database và Celery task - Sở hữu: Backend Lead).
4. `docs/graphrag/ingestion-pipeline.md` (Chi tiết prompt extraction và chunking strategy - Sở hữu: ML Engineer).
5. `docs/graphrag/retrieval.md` (Các câu SQL CTE cho graph traversal và logic reranking - Sở hữu: Backend/Data Engineer).

---

## PHẦN 15. CÂU HỎI CẦN LÀM RÕ (QUESTIONS FOR PROJECT TEAM)

Để đi sâu vào thiết kế Database Schema và Prompt, cần làm rõ:
1. **Quy mô Dữ liệu:** Bảng `help_paragraph` hiện có bao nhiêu dòng? Tần suất cập nhật mỗi ngày là bao nhiêu để tính toán tải cho Celery?
2. **Ngân sách Extraction:** Việc dùng LLM để trích xuất Graph tốn kém hơn RAG thường. Dự án có ngân sách dùng mô hình xịn (GPT-4o) hay ưu tiên mô hình rẻ/nhanh (Gemini 1.5 Flash / GPT-4o-mini) cho khâu Ingestion?
3. **Mức độ phức tạp của ACL:** Quyền truy cập được phân ở cấp độ Document, hay phải chia nhỏ đến cấp độ Đoạn văn (Chunk)?
4. **Yêu cầu Global Search:** Dự án có thực sự cần hỏi những câu tổng hợp dạng "Tổng quan chính sách CSKH toàn công ty là gì?" (Cần Community Summary - Rất tốn LLM cost), hay chỉ chủ yếu là câu hỏi cụ thể (Local Search)?
5. **Nguồn dữ liệu khác:** Ngoài `help_paragraph`, có dự định đưa ticket history (dữ liệu động, tần suất cao) vào GraphRAG không? (Khuyến nghị: Không nên ở Phase 1).



---

<a id="source-docs-graphrag-implementation_guide-md"></a>

## 📄 Phần Tài Liệu: `docs/graphrag/implementation_guide.md`

# BẢN THỰC THI KIẾN TRÚC GRAPHRAG (PHASE 07: FOUNDATION)

Tài liệu này hướng dẫn đội ngũ Backend và ML Engineer triển khai GraphRAG cho `help_paragraph` sử dụng PostgreSQL + pgvector + Celery + Django ORM.

## 1. BLUEPRINT (Khung xương Kiến trúc & Models)

### 1.1 Cấu trúc thư mục
Nên tích hợp thẳng vào app `help` (nơi chứa `help_paragraph`) hoặc tạo folder `graphrag` bên trong app `help` để dễ dàng quản lý Foreign Key.
```text
help/
  ├── models.py             # Bổ sung Graph Models vào đây
  ├── admin.py              # Thêm UI duyệt Node
  ├── graphrag/
  │   ├── celery_tasks.py   # Celery worker tasks
  │   ├── extraction.py     # Gọi LLM (Gemini) + Pydantic
  │   ├── retrieval.py      # Logic truy vấn CTE 1-2 hops
  │   └── schemas.py        # Pydantic V2 Models
  └── management/commands/
      └── generate_synthetic_qa.py # CLI sinh dataset
```

### 1.2 Django Models
Thêm các bảng GraphRAG vào `help/models.py`. Đảm bảo đã chạy `CREATE EXTENSION IF NOT EXISTS vector;`.

```python
from django.db import models
from pgvector.django import VectorField, HnswIndex
from help.models import Paragraph

class GraphEntity(models.Model):
    name = models.CharField(max_length=255, db_index=True)
    entity_type = models.CharField(max_length=50) # Product, Policy, Process...
    description = models.TextField()
    embedding = VectorField(dimensions=768) # 768 cho Gemini embeddings
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            HnswIndex(
                name='entity_embedding_idx',
                fields=['embedding'],
                m=16, 
                ef_construction=64, 
                opclasses=['vector_cosine_ops']
            ),
        ]

class GraphRelation(models.Model):
    source = models.ForeignKey(GraphEntity, on_delete=models.CASCADE, related_name='outgoing_edges')
    target = models.ForeignKey(GraphEntity, on_delete=models.CASCADE, related_name='incoming_edges')
    relation_type = models.CharField(max_length=50)
    weight = models.FloatField(default=1.0)
    description = models.TextField(blank=True, null=True)

class GraphChunk(models.Model):
    paragraph = models.ForeignKey(Paragraph, on_delete=models.CASCADE)
    text = models.TextField()
    embedding = VectorField(dimensions=768)
    is_active = models.BooleanField(default=True)

    class Meta:
        indexes = [
            HnswIndex(
                name='chunk_embedding_idx',
                fields=['embedding'],
                m=16, 
                ef_construction=64, 
                opclasses=['vector_cosine_ops']
            ),
        ]

class GraphProvenance(models.Model):
    """Liên kết M2M: Trích xuất Entity/Relation này từ Chunk nào."""
    chunk = models.ForeignKey(GraphChunk, on_delete=models.CASCADE)
    entity = models.ForeignKey(GraphEntity, on_delete=models.CASCADE, null=True, blank=True)
    relation = models.ForeignKey(GraphRelation, on_delete=models.CASCADE, null=True, blank=True)

class IngestionJobLog(models.Model):
    task_id = models.CharField(max_length=255, unique=True)
    paragraph = models.ForeignKey(Paragraph, on_delete=models.SET_NULL, null=True)
    status = models.CharField(max_length=50, default='PENDING')
    token_cost = models.DecimalField(max_digits=10, decimal_places=6, default=0)
    error_msg = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
```

---

## 2. PIPELINE (Luồng thực thi 5 Bước)

### Bước 1: Setup Celery & Redis Routing
Cấu hình trong `settings.py` để tách luồng ingestion cực nặng ra khỏi queue mặc định:
```python
CELERY_BROKER_URL = 'redis://localhost:6379/0'
CELERY_TASK_ROUTES = {
    'help.graphrag.celery_tasks.*': {'queue': 'graphrag_ingestion'}
}
```
*Lệnh chạy Worker:* `celery -A crm worker -Q graphrag_ingestion --concurrency=2`

### Bước 2: Định nghĩa Pydantic Ontology (Hard-coded Schema)
Tại `help/graphrag/schemas.py`:
```python
from pydantic import BaseModel, Field
from typing import List, Literal

class Entity(BaseModel):
    name: str = Field(..., description="Tên thực thể (viết hoa chữ cái đầu)")
    type: Literal["Product", "Policy", "Ticket", "User", "Process"]
    description: str = Field(..., description="Mô tả tóm tắt thực thể trong bối cảnh")

class Relation(BaseModel):
    source: str = Field(..., description="Tên entity nguồn (phải tồn tại trong danh sách entities)")
    target: str = Field(..., description="Tên entity đích")
    relation_type: str = Field(..., description="Mối quan hệ (VD: REQUIRES, RELATED_TO)")
    description: str = Field(..., description="Giải thích vì sao có quan hệ này")

class KnowledgeGraphExtraction(BaseModel):
    entities: List[Entity]
    relations: List[Relation]
```

### Bước 3: Ingestion Task (Celery) với Soft-Delete
Tại `help/graphrag/celery_tasks.py`:
```python
from celery import shared_task
from django.db import transaction
from .extraction import run_llm_extraction

@shared_task(bind=True, autoretry_for=(Exception,), retry_backoff=True, max_retries=3)
def process_paragraph_ingestion(self, paragraph_id: int):
    # 1. Soft-delete dữ liệu cũ nếu đang update
    with transaction.atomic():
        GraphChunk.objects.filter(paragraph_id=paragraph_id).update(is_active=False)
        # 2. Sinh chunk và gọi LLM (Google-3.6-flash) trích xuất
        # ... logic gọi LLM ép kiểu Pydantic ...
        # 3. Tạo Chunk mới, Entity mới, ghi Provenance và ghi log vào IngestionJobLog
        pass
```

### Bước 4: Retrieval API & CTE có ACL Filtering
Bắt buộc join bảng `auth.Group` khi làm Local Search.
```python
from django.db.models import Q
from pgvector.django import CosineDistance

def search_graph(user, query_vector):
    # PRE-RETRIEVAL ACL: Chỉ lấy các Chunk thuộc Paragraph mà User có quyền đọc
    acl_filter = Q(paragraph__groups__in=user.groups.all())
    # Nếu user là superuser hoặc có paragraph public (groups rỗng), bổ sung logic Q() tương ứng.

    # 1. Vector Search trên Chunk
    allowed_chunks = GraphChunk.objects.filter(is_active=True).filter(acl_filter)
    top_chunks = allowed_chunks.order_by(CosineDistance('embedding', query_vector))[:5]
    
    # 2. Graph Traversal: Từ top_chunks -> join GraphProvenance -> lấy Entities
    # Sau đó dùng Raw SQL (CTE) để nhảy 1-2 hops tìm Relations lân cận.
    # ...
```

### Bước 5: Django Admin & Evaluation Script
Tại `help/management/commands/generate_synthetic_qa.py`:
- Viết lệnh CLI đọc `help_paragraph` và đưa cho LLM sinh ra file `golden_dataset.json` chứa `{"question": "...", "answer": "...", "paragraph_id": 1}` để sau này team QA dùng đánh giá độ Groundedness (so khớp thủ công).

---

## 3. PRACTICES (Best Practices & Code Snippets)

### 3.1 Ép kiểu Pydantic V2 từ LLM
Dùng phương thức `model_validate_json` và thư viện hướng dẫn LLM trả về Structured Output.
```python
import google.generativeai as genai
from .schemas import KnowledgeGraphExtraction

def extract_graph(text: str) -> KnowledgeGraphExtraction:
    model = genai.GenerativeModel('models/gemini-1.5-flash')
    response = model.generate_content(
        f"Trích xuất Graph từ văn bản sau:\n{text}",
        generation_config=genai.GenerationConfig(
            response_mime_type="application/json",
            response_schema=KnowledgeGraphExtraction
        )
    )
    # LLM trả về đúng chuẩn JSON theo schema, parse an toàn bằng Pydantic
    return KnowledgeGraphExtraction.model_validate_json(response.text)
```

### 3.2 Pre-retrieval ACL trong Django
```python
# Xác định quyền của User trên Paragraph
if not user.is_superuser:
    user_groups = user.groups.all()
    acl_query = Q(paragraph__groups__in=user_groups) | Q(paragraph__groups__isnull=True)
else:
    acl_query = Q() # Superuser lấy hết

# Áp dụng cho bất kỳ truy vấn Vector nào
safe_entities = GraphEntity.objects.filter(is_active=True, provenance__chunk__paragraph__draft=False).filter(acl_query).distinct()
```

---

## 4. PITFALLS (Các bẫy Anti-patterns cần tuyệt đối tránh)

1. **Bẫy N+1 Query khi Assembly Context:** 
   - *Lỗi:* Lặp qua từng `GraphEntity` rồi gọi `.provenance.all()`.
   - *Fix:* Bắt buộc dùng `.prefetch_related('provenance__chunk__paragraph')` trước khi serialize kết quả trả về cho LLM Sidecar.
2. **Bẫy Entity Explosion (Bùng nổ thực thể):** 
   - *Lỗi:* Để LLM tự do sáng tạo `entity_type`. Dẫn đến sinh ra hàng nghìn type rác như `Quy_trinh`, `Process_ABC`, `Task`.
   - *Fix:* Strict Pydantic Schema `Literal["Product", "Policy", ...]` đã cấu hình ở Bước 2 là hàng rào phòng thủ duy nhất.
3. **Bẫy Tràn Context Window Ingestion:** 
   - *Lỗi:* Ném nguyên 1 bài viết dài 20 trang vào `google-3.6-flash`. Dù model nhận được (1M token), độ tập trung (attention) ở giữa văn bản sẽ giảm cực mạnh, gây rớt Entity.
   - *Fix:* Cắt `Paragraph` dài thành các text chunks khoảng 1000 - 2000 tokens (với overlap 200 tokens) trước khi gọi LLM.
4. **Bẫy Rò rỉ ACL (ACL Leak) ở Graph Traversal:** 
   - *Lỗi:* Lọc ACL khi tìm Node gốc, nhưng khi nhảy Hops (đồ thị) lại kéo theo Node của phòng ban khác (VD: Node A nhảy sang Node B thuộc tài liệu mật).
   - *Fix:* Mệnh đề CTE duyệt đồ thị bắt buộc phải join với `GraphProvenance` -> `GraphChunk` -> `Paragraph` để verify lại cờ `groups` ở mọi bước nhảy (Hops).

---

## 5. OPTIMIZATION (Tối ưu hóa Production)

1. **Tinh chỉnh HNSW Index cho pgvector:** 
   - Dữ liệu CRM mức độ `help_paragraph` thường không vượt quá 10,000 nodes ở Phase 1. 
   - Cấu hình `m=16` (số lượng liên kết 2 chiều tối đa) và `ef_construction=64` là đủ điểm ngọt (Sweet spot) cân bằng giữa tốc độ insert và recall rate. Không tăng quá cao gây tốn RAM.
2. **Batch Insert / Bulk Create:** 
   - Kết quả từ LLM thường trả về mảng 10-20 Entities/Relations. Phải gom vào mảng Python và dùng `GraphEntity.objects.bulk_create(entities)` và `GraphRelation.objects.bulk_create(relations)` để tránh khóa database.
3. **Database Connection Pooling:** 
   - Celery worker (GraphRAG Ingestion) tạo rất nhiều connection ngắn hạn tới PostgreSQL. Bắt buộc cấu hình `CONN_MAX_AGE` trên Celery (hoặc dùng PgBouncer) và phân tách pool không để task Ingestion ăn hết pool của web user.



---
