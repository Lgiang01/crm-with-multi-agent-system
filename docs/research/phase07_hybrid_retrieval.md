# Nghiên Cứu Cơ Chế Truy Xuất Lai & Tối Ưu Hóa Vector Graph (Phase 07: Hybrid Retrieval)

> **Tài liệu tham chiếu chuẩn tắc (Canonical Research Document)**  
> **Dự án:** Multi-AI Agent with CRM — Giai đoạn I (Stage I: Agent 0–4)  
> **Thành phần:** Hybrid Search Engine (Vector + Graph Traversal) & Database Abstraction  
> **Trạng thái:** Triển khai Chuẩn mực (Target Implementation Specification)

---

## 1. Tổng Quan Kiến Trúc Truy Xuất Lai (Hybrid Retrieval Architecture)

Hệ thống truy xuất tri thức GraphRAG-lite của CRM kết hợp hai giai đoạn bổ trợ lẫn nhau:
1. **Giai đoạn 1 — Vector Search có kiểm soát ACL (Pre-retrieval ACL Vector Filtering):** Tìm kiếm ngữ nghĩa thô để xác định Top-K đoạn văn bản (`GraphChunk`) và các thực thể mầm (`Seed Entities`).
2. **Giai đoạn 2 — Duyệt đồ thị quan hệ 1–2 bước (1-2 Hop Recursive CTE Graph Traversal):** Khám phá ngữ cảnh phụ thuộc (chính sách ràng buộc, tính năng đi kèm, SLA, yêu cầu kỹ thuật) liên quan đến các thực thể mầm, đồng thời kiểm tra lại ACL trên từng cạnh quan hệ.

```mermaid
flowchart TD
    UserQuery["User Query\n(e.g., 'Tư vấn gói CloudCRM Pro cho 15 nhân sự')"]
    AuthCtx["ActorContext\n(user_id, groups, is_superuser)"]
    
    subgraph Phase1["Giai đoạn 1: Pre-retrieval ACL Vector Search"]
        ACLFilter["Xây dựng Q-Objects ACL\n(draft=False, groups__in, on_sale=True)"]
        HNSW["pgvector HNSW Cosine Search\n(vector_cosine_ops, Top-K = 5)"]
        SeedChunks["Top-K Evidence Chunks"]
        SeedEntities["Xác định Seed Entities"]
    end

    subgraph Phase2["Giai đoạn 2: Graph Traversal & Edge ACL"]
        RecCTE["PostgreSQL Recursive CTE\n(Depth <= 2, Cycle Guard)"]
        EdgeACL["Lọc ACL trên Evidence Chunks của Cạnh"]
        GraphContext["Đồ thị Tri thức Đã Cắt Tỉa (Pruned Subgraph)"]
    end

    Synthesis["DTO Tổng hợp Bằng chứng\n(Citations + Subgraph) -> LangGraph Sidecar"]

    UserQuery --> HNSW
    AuthCtx --> ACLFilter
    ACLFilter --> HNSW
    HNSW --> SeedChunks
    SeedChunks --> SeedEntities
    SeedEntities --> RecCTE
    AuthCtx --> EdgeACL
    RecCTE --> EdgeACL
    EdgeACL --> GraphContext
    SeedChunks --> Synthesis
    GraphContext --> Synthesis
```

---

## 2. Tiền Lọc Phân Quyền (Pre-Retrieval ACL Filtering)

### 2.1 Nguyên Tắc Vàng: Fail-Closed Pre-Filtering
Tuyệt đối không thực hiện tìm kiếm vector trên toàn bộ bảng dữ liệu rồi mới lọc quyền (Post-retrieval filtering). Việc lọc sau sẽ dẫn đến 2 lỗ hổng bảo mật và nghiệp vụ nghiêm trọng:
- **Lỗ hổng rò rỉ qua xếp hạng:** Số lượng Top-K trả về bị chiếm chỗ bởi các tài liệu mật, khiến người dùng không có quyền nhận được danh sách rỗng dù vẫn có tài liệu công khai phù hợp ở thứ hạng thấp hơn.
- **Tấn công suy đoán (Inference Attack):** Kẻ tấn công có thể đo thời gian xử lý hoặc khoảng cách vector để suy đoán sự tồn tại của văn bản mật.

### 2.2 Xây Dựng Q-Objects Phân Quyền Trong Django

Dựa trên tài liệu Context7 về [Django Q-Objects Queries](https://github.com/django/django/blob/main/docs/topics/db/queries.txt):

```python
from django.db.models import Q
from agent_runtime.policy.actor_context import ActorContext


def build_knowledge_acl_filter(actor: ActorContext) -> Q:
    """
    Xây dựng điều kiện lọc an toàn trước khi truy xuất Vector và Graph.
    Tuân thủ quy tắc Fail-Closed: Bất kỳ trạng thái mơ hồ nào đều từ chối truy cập.
    """
    if actor.is_superuser or actor.is_superoperator:
        # Superuser và Superoperator có toàn quyền khảo sát tri thức hợp lệ
        # nhưng VẪN PHẢI loại bỏ 100% bản nháp chưa xác minh.
        return Q(
            source_model__in=['help.paragraph', 'crm.product'],
            is_draft=False,
            is_unverified=False
        )

    # Người dùng thông thường (Sales, Operator, Guest):
    # 1. Thuộc group được cấp phép HOẶC là tài liệu public
    group_ids = list(actor.group_ids) if hasattr(actor, 'group_ids') else []
    
    acl_condition = Q(is_public=True)
    if group_ids:
        acl_condition |= Q(allowed_groups__overlap=group_ids)

    # 2. Ràng buộc bất biến trạng thái xuất bản
    publishing_condition = Q(
        is_draft=False,
        is_unverified=False,
        is_active=True
    )

    return acl_condition & publishing_condition
```

---

## 3. Tối Ưu Hóa Chỉ Mục HNSW pgvector Trên PostgreSQL 16+

Dựa trên tài liệu Context7 về [pgvector HNSW API Reference](https://github.com/pgvector/pgvector/blob/master/_autodocs/api-reference/hnsw.md) và [pgvector README](https://github.com/pgvector/pgvector/blob/master/README.md):

### 3.1 Cấu Hình Chỉ Mục Đích Cho Bảng `graph_chunks`
- **Embedding Model:** `text-embedding-004` (Google Vertex AI / Gemini).
- **Kích thước vector (Dimensions):** 768 chiều.
- **Hàm khoảng cách (Distance Metric):** Cosine Distance (`<=>`), sử dụng toán tử `vector_cosine_ops`.
- **Tham số HNSW:**
  - `m = 16`: Số lượng liên kết tối đa trên mỗi phần tử trong từng tầng đồ thị (Giá trị cân bằng tối ưu giữa độ nhớ RAM và độ chính xác tìm kiếm).
  - `ef_construction = 64`: Kích thước danh sách ứng viên động trong quá trình xây dựng chỉ mục (Thỏa mãn điều kiện bắt buộc: $\text{ef\_construction} \ge 2 \times m$).

```sql
-- Kích hoạt extension pgvector
CREATE EXTENSION IF NOT EXISTS vector;

-- Bảng lưu trữ vector nhúng cho từng chunk văn bản
CREATE TABLE IF NOT EXISTS graph_chunk_vectors (
    chunk_id UUID PRIMARY KEY REFERENCES agent_runtime_graphchunk(id) ON DELETE CASCADE,
    index_run_id UUID NOT NULL REFERENCES agent_runtime_knowledgeindexrun(id) ON DELETE CASCADE,
    embedding vector(768) NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Khởi tạo chỉ mục HNSW tối ưu hóa truy vấn Cosine
CREATE INDEX IF NOT EXISTS idx_graph_chunks_embedding_hnsw 
ON graph_chunk_vectors 
USING hnsw (embedding vector_cosine_ops) 
WITH (m = 16, ef_construction = 64);
```

### 3.2 Tối Ưu Hóa Runtime Parameter Khi Truy Vấn
Trước khi thực hiện truy vấn thời gian thực của Agent:
```sql
-- Tăng ef_search để đạt độ thu hồi (Recall) cao hơn với chi phí độ trễ tối thiểu (< 5ms)
SET LOCAL hnsw.ef_search = 40;
```

---

## 4. Duyệt Đồ Thị Đệ Quy Bằng PostgreSQL Recursive CTE (Cycle Guard & Depth Ceiling)

Sau khi có danh sách `Seed Entities` từ Top-K chunks, hệ thống mở rộng phạm vi tri thức bằng đệ quy SQL với hai rào chắn an toàn:
1. **Depth Ceiling:** Giới hạn tối đa 2 bước nhảy (`depth <= 2`).
2. **Cycle Guard:** Sử dụng mảng `visited_entities` để phát hiện và triệt tiêu chu trình khép kín, ngăn chặn lặp vô tận (Infinite Recursion).

### 4.1 Câu Lệnh SQL Recursive CTE Chuẩn Mực

```sql
WITH RECURSIVE graph_traversal AS (
    -- 1. ANCHOR MEMBER (Gốc: Các thực thể mầm lấy từ Top-K Chunks)
    SELECT 
        e.id AS entity_id,
        e.name AS entity_name,
        e.entity_type,
        NULL::uuid AS relation_id,
        NULL::varchar AS relation_type,
        NULL::uuid AS parent_entity_id,
        1 AS depth,
        ARRAY[e.id] AS visited_entities
    FROM agent_runtime_graphentity e
    WHERE e.id = ANY(%(seed_entity_ids)s::uuid[])
      AND e.index_run_id = %(active_run_id)s

    UNION ALL

    -- 2. RECURSIVE MEMBER (Bước nhảy 1-2 hop theo các cạnh quan hệ)
    SELECT 
        next_e.id AS entity_id,
        next_e.name AS entity_name,
        next_e.entity_type,
        r.id AS relation_id,
        r.relation_type,
        gt.entity_id AS parent_entity_id,
        gt.depth + 1 AS depth,
        gt.visited_entities || next_e.id AS visited_entities
    FROM graph_traversal gt
    JOIN agent_runtime_graphrelation r 
      ON (r.source_entity_id = gt.entity_id OR r.target_entity_id = gt.entity_id)
     AND r.index_run_id = %(active_run_id)s
    JOIN agent_runtime_graphentity next_e 
      ON next_e.id = CASE 
          WHEN r.source_entity_id = gt.entity_id THEN r.target_entity_id 
          ELSE r.source_entity_id 
      END
     AND next_e.index_run_id = %(active_run_id)s
    WHERE gt.depth < 2  -- Rào chắn độ sâu: Tối đa 2 hops
      -- CYCLE GUARD: Không bao giờ duyệt lại nút đã có trong đường dẫn
      AND NOT (next_e.id = ANY(gt.visited_entities))
      -- LỌC ACL TRÊN CẠNH: Cạnh phải có ít nhất 1 evidence chunk hợp lệ với actor
      AND EXISTS (
          SELECT 1 
          FROM agent_runtime_graphrelation_evidence_chunks rec
          JOIN agent_runtime_graphchunk c ON c.id = rec.graphchunk_id
          WHERE rec.graphrelation_id = r.id
            AND c.is_draft = FALSE
            AND c.is_unverified = FALSE
            AND (c.is_public = TRUE OR c.allowed_groups ?| %(actor_groups)s)
      )
)
SELECT DISTINCT 
    entity_id,
    entity_name,
    entity_type,
    relation_id,
    relation_type,
    parent_entity_id,
    depth
FROM graph_traversal
ORDER BY depth ASC;
```

---

## 5. Kiến Trúc Tương Thích Kép (Dual-Mode Compatibility)

Dự án yêu cầu khả năng vận hành kiểm thử liên tục trên máy lập trình viên (SQLite cục bộ) song song với môi trường diễn tập staging/production (PostgreSQL 16+ có pgvector).

### 5.1 Lớp Trừu Tượng Vector Store Backend (Python / Django)

```python
import abc
import json
import math
from typing import List, Tuple, Dict, Any
from django.db import connection


class BaseVectorStoreBackend(abc.ABC):
    """Giao diện trừu tượng cho tầng lưu trữ và tìm kiếm vector."""

    @abc.abstractmethod
    def similarity_search(
        self, 
        query_vector: List[float], 
        index_run_id: str, 
        top_k: int = 5,
        min_similarity: float = 0.65
    ) -> List[Tuple[str, float]]:
        """Trả về danh sách (chunk_id, similarity_score)."""
        pass


class PgVectorBackend(BaseVectorStoreBackend):
    """Hiện thực cho PostgreSQL 16+ sử dụng extension pgvector và chỉ mục HNSW."""

    def similarity_search(
        self, 
        query_vector: List[float], 
        index_run_id: str, 
        top_k: int = 5,
        min_similarity: float = 0.65
    ) -> List[Tuple[str, float]]:
        vec_literal = f"[{','.join(str(x) for x in query_vector)}]"
        sql = """
            SELECT 
                chunk_id,
                1 - (embedding <=> %s::vector) AS similarity
            FROM graph_chunk_vectors
            WHERE index_run_id = %s
              AND 1 - (embedding <=> %s::vector) >= %s
            ORDER BY embedding <=> %s::vector ASC
            LIMIT %s;
        """
        with connection.cursor() as cursor:
            cursor.execute("SET LOCAL hnsw.ef_search = 40;")
            cursor.execute(sql, [vec_literal, index_run_id, vec_literal, min_similarity, vec_literal, top_k])
            rows = cursor.fetchall()
        return [(str(row[0]), float(row[1])) for row in rows]


class SQLiteFallbackBackend(BaseVectorStoreBackend):
    """
    Hiện thực dự phòng cho SQLite (Development & Local Test).
    Lưu trữ vector dưới dạng mảng JSON và tính toán Cosine Similarity trong bộ nhớ.
    """

    @staticmethod
    def _cosine_similarity(a: List[float], b: List[float]) -> float:
        dot = sum(x * y for x, y in zip(a, b))
        norm_a = math.sqrt(sum(x * x for x in a))
        norm_b = math.sqrt(sum(y * y for y in b))
        if norm_a == 0.0 or norm_b == 0.0:
            return 0.0
        return dot / (norm_a * norm_b)

    def similarity_search(
        self, 
        query_vector: List[float], 
        index_run_id: str, 
        top_k: int = 5,
        min_similarity: float = 0.65
    ) -> List[Tuple[str, float]]:
        sql = """
            SELECT chunk_id, embedding_json
            FROM graph_chunk_vectors_sqlite
            WHERE index_run_id = %s;
        """
        results = []
        with connection.cursor() as cursor:
            cursor.execute(sql, [index_run_id])
            for chunk_id, raw_json in cursor.fetchall():
                emb = json.loads(raw_json)
                sim = self._cosine_similarity(query_vector, emb)
                if sim >= min_similarity:
                    results.append((str(chunk_id), sim))
        
        results.sort(key=lambda item: item[1], reverse=True)
        return results[:top_k]


def get_vector_store_backend() -> BaseVectorStoreBackend:
    """Factory resolver xác định backend dựa trên kết nối database hiện hành."""
    vendor = connection.vendor
    if vendor == 'postgresql':
        return PgVectorBackend()
    return SQLiteFallbackBackend()
```

---

## 6. Tài Liệu Tham Chiếu & Trích Dẫn Context7

- **pgvector GitHub Repository & API Documentation:**  
  [https://github.com/pgvector/pgvector/blob/master/README.md](https://github.com/pgvector/pgvector/blob/master/README.md)  
  *Trích dẫn: `CREATE INDEX ON items USING hnsw (embedding vector_cosine_ops) WITH (m = 16, ef_construction = 64);`*
- **pgvector HNSW Error Handling & Constraints:**  
  [https://github.com/pgvector/pgvector/blob/master/_autodocs/api-reference/hnsw.md](https://github.com/pgvector/pgvector/blob/master/_autodocs/api-reference/hnsw.md)  
  *Trích dẫn: `ef_construction must be greater than or equal to 2 * m`.*
- **Django QuerySet API & Raw Queries:**  
  [https://github.com/django/django/blob/main/docs/ref/models/querysets.md](https://github.com/django/django/blob/main/docs/ref/models/querysets.md)
