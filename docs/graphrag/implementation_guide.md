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
