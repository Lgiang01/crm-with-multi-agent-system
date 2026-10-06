# Nghiên Cứu Mô Hình Thực Thể & Quan Hệ GraphRAG-lite (Phase 07: GraphRAG Patterns)

> **Tài liệu tham chiếu chuẩn tắc (Canonical Research Document)**  
> **Dự án:** Multi-AI Agent with CRM — Giai đoạn I (Stage I: Agent 0–4)  
> **Thành phần:** Agent 2 (Knowledge Foundation) & LangGraph Sidecar Retrieval  
> **Trạng thái:** Triển khai Chuẩn mực (Target Implementation Specification)

---

## 1. Tổng Quan & Triết Lý Thiết Kế GraphRAG-lite

Trong kiến trúc Multi-Agent CRM Giai đoạn I, hệ thống tri thức (Knowledge Base) phục vụ Agent 2 và Agent 4 được thiết kế theo mô hình **GraphRAG-lite** (Local Scoped Hybrid Graph Retrieval). Không giống như GraphRAG toàn cục tốn kém (Global Community Summarization) dễ gây ảo giác và rò rỉ dữ liệu xuyên phòng ban, GraphRAG-lite tập trung vào:
1. **Ranh giới dữ liệu hẹp và có căn cứ xác thực (Strict Grounding):** Chỉ lập chỉ mục các tài liệu tri thức công khai và bán công khai nội bộ (`help.Paragraph`, `crm.Product`, `crm.ProductCategory`).
2. **Hàng rào cấm toàn cục (Global Denylist):** Tuyệt đối cấm đưa dữ liệu giao dịch nhạy cảm (`Deal`, `Payment`, `Contact`, `Lead`, tin nhắn riêng tư, audio transcript) vào bộ nhớ vector hay đồ thị tri thức.
3. **Ràng buộc bằng chứng nguyên tử (Atomic Chunk Binding):** Mọi thực thể (Entity) và quan hệ (Relation) trong đồ thị tri thức bắt buộc phải gắn kết với đoạn văn bản nguồn (Chunk) và mã băm SHA-256 tương ứng. Không có quan hệ nào tồn tại lơ lửng nếu thiếu trích dẫn nguồn.

---

## 2. Danh Mục Phân Loại Thực Thể (Entity Types Taxonomy)

Hệ thống chuẩn hóa 5 loại thực thể cốt lõi phục vụ tư vấn bán hàng và vận hành CRM:

| Entity Type | Mô tả Nghiệp vụ | Ví dụ Thực tế | Nguồn Trích Xuất Gốc |
| :--- | :--- | :--- | :--- |
| `PRODUCT` | Sản phẩm hoặc gói giải pháp kinh doanh của công ty. | `CloudCRM Pro`, `On-Premise CRM`, `VoIP Connector` | `crm.Product.name`, `crm.ProductCategory` |
| `POLICY` | Chính sách giá, quy chế chiết khấu, điều khoản pháp lý, quy định bảo mật. | `Quy chế chiết khấu Q4/2026`, `Chính sách đổi trả 30 ngày` | `help.Paragraph` (Doc: `pricing_policy`) |
| `SLA` | Cam kết chất lượng dịch vụ, thời gian phản hồi, thời gian khắc phục sự cố. | `SLA Hỗ trợ 24/7`, `Uptime 99.95%`, `Phản hồi 1h khẩn cấp` | `help.Paragraph` (Doc: `service_level_agreements`) |
| `REQUIREMENT`| Điều kiện tiên quyết về kỹ thuật, hạ tầng hoặc quy mô nhân sự để sử dụng. | `Tối thiểu 10 User Seats`, `PostgreSQL 16+`, `Băng thông 100Mbps` | `help.Paragraph` (Doc: `system_requirements`) |
| `FEATURE` | Tính năng chi tiết thuộc gói sản phẩm hoặc tiện ích mở rộng. | `Phân quyền RBAC chi nhánh`, `Khử trùng lặp tự động`, `Webhook API` | `crm.Product.description`, `help.Paragraph` |

### Ràng buộc Bất biến (Entity Invariants):
- **Tính định danh duy nhất:** Tên thực thể được chuẩn hóa dưới dạng Canonical Slug + Type (ví dụ: `slug: "cloudcrm-pro", type: "PRODUCT"`).
- **Bộ lọc Trạng thái Nguồn:** Chỉ trích xuất thực thể từ các bản ghi có `draft=False` và `verification_required=False` (đối với `help.Paragraph`), hoặc `on_sale=True` (đối với `crm.Product`).

---

## 3. Hệ Thống Quan Hệ Đồ Thị (Relation Types Ontology)

Mối quan hệ giữa các thực thể trong GraphRAG-lite tuân theo 5 quan hệ có hướng (Directed Relations):

```mermaid
flowchart TD
    PROD["PRODUCT\n(CloudCRM Pro)"]
    FEAT["FEATURE\n(RBAC Chi nhánh)"]
    REQ["REQUIREMENT\n(Tối thiểu 10 Seats)"]
    POL_NEW["POLICY\n(Chiết khấu 2026)"]
    POL_OLD["POLICY\n(Chiết khấu 2024)"]
    SLA_ENT["SLA\n(SLA Gold 2h)"]

    FEAT -->|"PART_OF"| PROD
    PROD -->|"REQUIRES"| REQ
    PROD -->|"GOVERNED_BY"| POL_NEW
    PROD -->|"GOVERNED_BY"| SLA_ENT
    POL_NEW -->|"SUPERSEDES"| POL_OLD
    PROD -.->|"COMPATIBLE_WITH"| PROD
```

### 3.1 Định nghĩa Chi tiết Từng Loại Quan Hệ:
1. `PART_OF`:
   - *Hướng:* `Source: FEATURE` $\rightarrow$ `Target: PRODUCT`.
   - *Ý nghĩa:* Tính năng là một bộ phận không tách rời của gói sản phẩm.
2. `REQUIRES`:
   - *Hướng:* `Source: PRODUCT / FEATURE` $\rightarrow$ `Target: REQUIREMENT`.
   - *Ý nghĩa:* Điều kiện bắt buộc để vận hành hoặc kích hoạt tính năng.
3. `GOVERNED_BY`:
   - *Hướng:* `Source: PRODUCT / FEATURE` $\rightarrow$ `Target: POLICY / SLA`.
   - *Ý nghĩa:* Ràng buộc về mặt pháp lý, chiết khấu hoặc thời hạn bảo hành.
4. `SUPERSEDES`:
   - *Hướng:* `Source: POLICY (Mới)` $\rightarrow$ `Target: POLICY (Cũ)`.
   - *Ý nghĩa:* Chính sách mới thay thế hoàn toàn hoặc từng phần chính sách cũ.
5. `COMPATIBLE_WITH`:
   - *Hướng:* `Source: PRODUCT` $\leftrightarrow$ `Target: PRODUCT`.
   - *Ý nghĩa:* Hai sản phẩm/module có thể tích hợp và triển khai song song mà không xung đột kỹ thuật.

---

## 4. Ràng Buộc Bằng Chứng Đoạn Văn Bản (Evidence Chunk Binding)

Một trong những nguyên nhân hàng đầu gây ra hiện tượng ảo giác (hallucination) trong các hệ sinh thái RAG truyền thống là việc lưu trữ cạnh đồ thị mà **không gắn liền với văn bản gốc chứng minh quan hệ đó**.

### 4.1 Schema Dữ Liệu Khuyến Nghị (Django Models)

```python
import uuid
from django.db import models
from django.contrib.postgres.indexes import GinIndex


class GraphChunk(models.Model):
    """
    Đoạn văn bản nguồn phân tách từ help.Paragraph hoặc crm.Product.
    Đóng vai trò là đơn vị chứng cứ nguyên tử (atomic evidence unit).
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    index_run = models.ForeignKey(
        'agent_runtime.KnowledgeIndexRun',
        on_delete=models.CASCADE,
        related_name='chunks'
    )
    source_model = models.CharField(max_length=100)  # e.g., 'help.paragraph', 'crm.product'
    source_id = models.CharField(max_length=64)     # PK của bản ghi gốc
    source_revision = models.CharField(max_length=64) # SHA-256 của content bản ghi gốc
    chunk_index = models.PositiveIntegerField(default=0)
    text_content = models.TextField()
    token_count = models.PositiveIntegerField(default=0)
    
    # Metadata phân quyền (ACL inheritance)
    allowed_groups = models.JSONField(
        default=list, 
        help_text="Danh sách group IDs được phép xem chunk này."
    )
    is_public = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            models.Index(fields=['index_run', 'source_model', 'source_id']),
            models.Index(fields=['source_revision']),
        ]


class GraphEntity(models.Model):
    """Thực thể trong miền tri thức CRM."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    index_run = models.ForeignKey(
        'agent_runtime.KnowledgeIndexRun',
        on_delete=models.CASCADE,
        related_name='entities'
    )
    name = models.CharField(max_length=255)
    canonical_slug = models.SlugField(max_length=255)
    entity_type = models.CharField(
        max_length=32,
        choices=[
            ('PRODUCT', 'Product'),
            ('POLICY', 'Policy'),
            ('SLA', 'SLA'),
            ('REQUIREMENT', 'Requirement'),
            ('FEATURE', 'Feature'),
        ]
    )
    description = models.TextField(blank=True, default='')

    class Meta:
        unique_together = [('index_run', 'canonical_slug', 'entity_type')]


class GraphRelation(models.Model):
    """
    Cạnh nối quan hệ giữa 2 thực thể. BẮT BUỘC gắn kết với source chunks.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    index_run = models.ForeignKey(
        'agent_runtime.KnowledgeIndexRun',
        on_delete=models.CASCADE,
        related_name='relations'
    )
    source_entity = models.ForeignKey(
        GraphEntity, 
        on_delete=models.CASCADE, 
        related_name='outgoing_relations'
    )
    target_entity = models.ForeignKey(
        GraphEntity, 
        on_delete=models.CASCADE, 
        related_name='incoming_relations'
    )
    relation_type = models.CharField(
        max_length=32,
        choices=[
            ('COMPATIBLE_WITH', 'Compatible With'),
            ('REQUIRES', 'Requires'),
            ('GOVERNED_BY', 'Governed By'),
            ('SUPERSEDES', 'Supersedes'),
            ('PART_OF', 'Part Of'),
        ]
    )
    weight = models.FloatField(default=1.0)
    
    # BẮT BUỘC: Liên kết chứng cứ văn bản nguồn (Evidence Binding)
    evidence_chunks = models.ManyToManyField(
        GraphChunk,
        related_name='supported_relations',
        help_text="Các đoạn văn bản gốc trực tiếp chứng minh quan hệ này."
    )
    confidence = models.FloatField(
        default=1.0, 
        help_text="Độ tin cậy trích xuất quan hệ từ 0.0 đến 1.0."
    )

    class Meta:
        unique_together = [('index_run', 'source_entity', 'target_entity', 'relation_type')]
```

---

## 5. Mẫu Hình Kế Thừa & Bãi Bỏ Chính Sách Phân Tầng (Hierarchical Policy Supersession)

Trong kinh doanh, chính sách giá và quy chế bán hàng liên tục được sửa đổi qua các năm hoặc theo đợt khuyến mãi. Nếu hệ thống RAG nạp đồng thời cả chính sách cũ và mới mà không có quan hệ `SUPERSEDES`, mô hình LLM sẽ trả về mức giá hoặc điều khoản xung đột.

### 5.1 Thuật Toán Khử Nút Bị Bãi Bỏ (Supersession Pruning Algorithm)

Khi duyệt đồ thị tri thức từ một thực thể gốc (ví dụ: `PRODUCT = "CloudCRM Pro"`):
1. Thu thập tất cả các nút lân cận có quan hệ `GOVERNED_BY` trỏ tới `POLICY`.
2. Kiểm tra các cạnh `SUPERSEDES`: nếu tồn tại quan hệ $P_{new} \xrightarrow{\text{SUPERSEDES}} P_{old}$, hệ thống kiểm tra ngày hiệu lực hoặc cờ hiệu lực của $P_{new}$.
3. Khi $P_{new}$ đang kích hoạt (`active=True`):
   - **Tự động loại bỏ (Prune)** nút $P_{old}$ khỏi Context Window gửi sang LLM.
   - Thêm ghi chú nguồn gốc: `[Policy Superseded: P_old replaced by P_new via GraphEdge#123]`.
4. Nếu cả hai chính sách đều không có quan hệ thay thế rõ ràng nhưng có nội dung mâu thuẫn $\rightarrow$ Kích hoạt cờ `AMBIGUOUS_POLICY_CONFLICT` và chuyển sang `HANDOFF_REQUIRED` (chuyển giao con người), cấm đoán mò.

---

## 6. Danh Sách Phản Pattern Cần Triệt Tiêu (Anti-Patterns to Avoid)

| STT | Anti-Pattern | Bản Chất Nguy Hại | Quy Chuẩn Khắc Phục Chuẩn Tắc |
| :---: | :--- | :--- | :--- |
| **1** | **Global Unbounded Graph Traversal** | Duyệt đồ thị không giới hạn bước nhảy (Hop > 3), kéo theo các nút không liên quan làm loãng context và tăng chi phí token. | Giới hạn cứng **1–2 hops** tối đa tính từ vector seed nodes. Áp dụng Depth Ceiling trong CTE. |
| **2** | **Dangling Relations (Cạnh ma)** | Tạo quan hệ đồ thị từ tri thức ngoài hoặc suy luận của LLM mà không trích dẫn được `evidence_chunks`. | Bắt buộc kiểm tra `evidence_chunks.count() > 0` tại Staging Validation Gate. Không có chunk $\rightarrow$ Reject index build. |
| **3** | **Denylist Entity Ingestion** | Tạo thực thể từ bảng `crm.Deal` hoặc `crm.Contact` vào GraphRAG. | Triệt để chặn ngay từ pipeline trích xuất: kiểm tra whitelist `[help.Paragraph, crm.Product, crm.ProductCategory]`. Nguồn khác lập tức ném ngoại lệ. |
| **4** | **Stale Index Zombie Pointers** | Sửa nội dung văn bản trong Admin nhưng GraphRAG vẫn trả về vector và quan hệ cũ. | Gắn tín hiệu Django `post_save` / `post_delete` trên `help.Paragraph` để kích hoạt sự kiện vô hiệu hóa và đánh dấu cần re-index. |
| **5** | **Draft / Unverified Content Leakage** | Tài liệu bản nháp của Admin (`draft=True`) bị index vào đồ thị nội bộ cho Sales. | Pre-indexing filter: `Q(draft=False, verification_required=False)`. Bất kỳ chunk nào vi phạm đều bị loại từ bước đọc nguồn. |

---

## 7. Tài Liệu Tham Chiếu & Trích Dẫn Context7

- **Django QuerySet & Q-Objects Documentation:**  
  [https://github.com/django/django/blob/main/docs/topics/db/queries.txt](https://github.com/django/django/blob/main/docs/topics/db/queries.txt)  
  *Trích dẫn quy chuẩn kết hợp điều kiện lọc logic đa tầng OR/AND cho quan hệ.*
- **Django Locking with `select_for_update`:**  
  [https://github.com/django/django/blob/main/docs/ref/models/querysets.md](https://github.com/django/django/blob/main/docs/ref/models/querysets.md)
- **Pydantic Data Validation & Field Validators:**  
  [https://github.com/pydantic/pydantic/blob/main/docs/concepts/validators.md](https://github.com/pydantic/pydantic/blob/main/docs/concepts/validators.md)
