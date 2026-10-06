# Nghiên Cứu Tổng Hợp Bằng Chứng & Tái Xác Thực Trích Dẫn Thời Gian Thực (Phase 09: Citation Synthesis with Real-Time Revalidation)

> **Tài liệu tham chiếu chuẩn tắc (Canonical Technical Research Document)**  
> **Dự án:** Multi-AI Agent with CRM — Phase 09: Cited Sales Guidance  
> **Thành phần:** Evidence Synthesis & Real-Time Citation Revalidation Gate  
> **Trạng thái:** Đặc tả Kỹ thuật Chuẩn mực (Target Engineering Specification)

---

## 1. Bối Cảnh & Bất Biến An Toàn (Core Invariant)

Trong hệ thống CRM doanh nghiệp, nhân viên Sales hoặc Operator thường xuyên truy vấn các thông tin nhạy cảm về chính sách chiết khấu, cam kết SLA dịch vụ, giá sản phẩm và điều khoản hợp đồng. Nếu mô hình ngôn ngữ lớn (LLM) phản hồi dựa trên chỉ mục đồ thị cũ (stale index) hoặc các tài liệu nháp chưa ban hành (unapproved drafts), doanh nghiệp sẽ đối mặt với rủi ro tranh chấp pháp lý và tổn thất tài chính.

Phase 09 thiết lập bất biến an toàn cốt lõi:
> **INVAR-P09-02: Strict Pre-Retrieval ACL & Real-Time Citation Revalidation**  
> 1. Mọi truy vấn tri thức đều phải được phân quyền tại tầng SQL trước khi duyệt vector/đồ thị (Pre-retrieval ACL).  
> 2. Mọi đoạn trích dẫn (Citation) trả về cho Sales Copilot bắt buộc phải được tái xác thực trực tiếp trên bản ghi cơ sở dữ liệu sống (Live Database Record) bằng việc đối chiếu mã băm chuẩn tắc SHA-256 thời gian thực.  
> 3. Nếu bản ghi nguồn bị sửa đổi, bị xóa, hoặc chuyển về trạng thái nháp (`is_draft=True`, `on_sale=False`), trích dẫn lập tức bị loại bỏ. Nếu danh sách trích dẫn hợp lệ rỗng, hệ thống **bắt buộc đóng cửa an toàn (Fail-Closed)**.

---

## 2. Kiến Trúc Hai Lớp Bảo Vệ (Two-Tier Guard Architecture)

```mermaid
flowchart TD
    subgraph TIER1["LỚP 1: PRE-RETRIEVAL ACL FILTERING (TẦNG SQL)"]
        Actor["ActorContext (Server-Derived)"] --> ACL["build_knowledge_acl_filter(actor)"]
        ACL --> Q_SQL["SQL Q-Condition:\n(is_draft=False & is_unverified=False) &\n(is_public=True | allowed_groups CONTAINS actor.groups)"]
        Q_SQL --> VectorSearch["HNSW pgvector + Breadth-First Graph Traversal (1-2 Hops)"]
    end

    VectorSearch --> Chunks["Tập hợp Candidate Chunks & Subgraph Evidence"]

    subgraph TIER2["LỚP 2: POST-RETRIEVAL REVALIDATION GATE (TẦNG LIVE DB)"]
        Chunks --> Loop{"Lặp từng Candidate Chunk"}
        Loop --> DB_Fetch["Truy vấn Model gốc sống:\nhelp.Paragraph.objects.get(id) / crm.Product.objects.get(id)"]
        DB_Fetch --> CheckExist{"Tồn tại trong DB?"}
        CheckExist -- "Không / DoesNotExist" --> DropDel["❌ LOẠI BỎ: Deleted Record"]
        CheckExist -- "Có" --> CheckDraft{"Trạng thái Xuất bản?\n(is_draft == False & on_sale == True)"}
        CheckDraft -- "Nháp / Ngừng kinh doanh" --> DropDraft["❌ LOẠI BỎ: Draft / Decommissioned"]
        CheckDraft -- "Hợp lệ" --> LiveHash["Tính toán SHA-256 Live Content Hash\nvia SourceManifestAdapter"]
        LiveHash --> CompareHash{"Live Hash == chunk.source_revision?"}
        CompareHash -- "Không khớp (Lệch mã băm)" --> DropStale["❌ LOẠI BỎ: Stale Revision Drift"]
        CompareHash -- "Khớp 100%" --> CheckLiveACL{"Live ACL Check:\nactor.department_id / groups"}
        CheckLiveACL -- "Trượt" --> DropACL["❌ LOẠI BỎ: Revoked Access"]
        CheckLiveACL -- "Đạt" --> ValidCite["✅ Bổ sung vào Verified Citations (CitationDTO)"]
    end

    ValidCite --> FinalGate{"len(verified_citations) > 0?"}
    FinalGate -- "False (= 0)" --> FailClosed["🛑 FAIL-CLOSED:\nstatus = 'NO_RELEVANT_KNOWLEDGE'\nreason_code = 'NO_VERIFIED_EVIDENCE'\nconfidence = 0.0"]
    FinalGate -- "True (> 0)" --> GroundedResponse["🟢 Cho phép đưa vào Prompt Sidecar LLM"]
```

---

## 3. Phân Tích Kỹ Thuật Chi Tiết

### 3.1 Pre-Retrieval ACL Filtering (Lọc Quyền Trước Khi Truy Xuất)
Việc tìm kiếm ngữ nghĩa (semantic search) không bao giờ được thực hiện trên toàn bộ vector index rồi mới lọc sau (post-filtering). Lý do: kẻ tấn công có thể lợi dụng phân bố xác suất để rò rỉ sự tồn tại của văn bản mật (information leak via ranking).

Quy tắc thực thi:
- Phân giải `ActorContext` hoàn toàn từ phiên server, truy xuất trực tiếp các nhóm quyền (`group_ids`) và phòng ban (`department_id`).
- Tạo điều kiện lọc `django.db.models.Q` kết hợp:
  ```python
  publishing_condition = Q(
      source_model__in=['help.paragraph', 'crm.product'],
      is_draft=False,
      is_unverified=False,
  )
  acl_condition = Q(is_public=True) | group_condition
  full_filter = acl_condition & publishing_condition
  ```
- Với PostgreSQL, sử dụng toán tử JSONB `allowed_groups__contains=gid`. Với SQLite khi chạy test cục bộ, sử dụng fallback regex an toàn.

### 3.2 Post-Retrieval Revalidation (Tái Xác Thực Trực Tiếp Trên DB Sống)
Chỉ mục vector và đồ thị có độ trễ nhất định so với thời gian thực (được xây dựng qua `KnowledgeIndexRun`). Trong khoảng thời gian giữa hai lần lập chỉ mục (index runs), một điều khoản chính sách có thể đã bị sửa đổi, thu hồi hoặc xóa bỏ.

Quy trình tái xác thực:
1. **Model Whitelist**: Chỉ chấp nhận hai model nguồn: `help.paragraph` và `crm.product`. Mọi model khác bị loại bỏ ngay lập tức.
2. **Khóa bản ghi và kiểm tra tồn tại**: Dùng `select_related()` để nạp bản ghi sống. Nếu bắn ra `DoesNotExist`, xem như nguồn đã bị xóa.
3. **Mã băm chuẩn tắc (Canonical SHA-256 Hash Check)**:
   - Đối với `help.Paragraph`: tính mã băm chuẩn tắc của `raw_text` qua `SourceManifestAdapter.calculate_paragraph_hash(para)`.
   - Đối với `crm.Product`: tính mã băm chuẩn tắc từ `name`, `code`, `price`, `currency`, `description` qua `SourceManifestAdapter.calculate_product_hash(prod)`.
   - So sánh với `chunk.source_revision`. Nếu khác biệt dù chỉ 1 ký tự $\rightarrow$ Phán quyết là **Stale Revision** và loại bỏ ngay.
4. **Kiểm tra trạng thái nghiệp vụ sống**:
   - `para.is_draft == True` $\rightarrow$ Loại bỏ.
   - `prod.on_sale == False` $\rightarrow$ Loại bỏ.
   - Quyền phòng ban sống (`prod.department_id`) nếu bị thu hồi sau khi index $\rightarrow$ Loại bỏ.

### 3.3 Fail-Closed Khi Danh Sách Trích Dẫn Rỗng
Nếu sau khi đi qua Revalidation Gate, toàn bộ candidate chunks đều bị loại bỏ (ví dụ: các nguồn trích dẫn đã bị sửa đổi hoặc xóa):
- Trả về ngay lập tức `status="NO_RELEVANT_KNOWLEDGE"` cùng `reason_code="NO_VERIFIED_EVIDENCE"`.
- Điểm tin cậy ấn định tuyệt đối `confidence_score=0.0`.
- Tuyệt đối không chuyển tiếp câu hỏi sang LLM để ngăn chặn LLM hallucinate ra thông tin bịa đặt.

---

## 4. Đặc Tả DTO Trích Dẫn Chuẩn Tắc (Citation DTO Schema)

Theo khuyến nghị từ tài liệu chính thức của Pydantic (Context7: `/pydantic/pydantic` - `model_config = ConfigDict(frozen=True, extra='forbid')`), DTO trích dẫn phải bất biến và không cho phép chèn thuộc tính lạ:

```python
from datetime import datetime, timezone as dt_timezone
from typing import List, Optional
from pydantic import BaseModel, ConfigDict, Field, field_validator


class CitationDTO(BaseModel):
    """
    Canonical Data Transfer Object đại diện cho một đơn vị trích dẫn tri thức có bảo chứng.
    Tuân thủ nghiêm ngặt INVAR-P09-02: Bất biến, chống lộ secret và kiểm toán SHA-256.
    """
    model_config = ConfigDict(frozen=True, extra='forbid')

    citation_id: str = Field(
        ...,
        description="Định danh duy nhất của trích dẫn (ví dụ: 'cite_para_45_0')"
    )
    source_model: str = Field(
        ...,
        pattern=r'^(help\.paragraph|crm\.product)$',
        description="Model nguồn thuộc danh sách whitelist hợp lệ."
    )
    source_id: str = Field(
        ...,
        description="Khóa chính (PK) của bản ghi nguồn trong cơ sở dữ liệu CRM."
    )
    source_revision: str = Field(
        ...,
        min_length=64,
        max_length=64,
        description="Mã băm SHA-256 của nội dung bản ghi nguồn tại thời điểm lập chỉ mục."
    )
    graph_path: List[str] = Field(
        default_factory=list,
        description="Đường dẫn duyệt thực thể đồ thị liên kết (ví dụ: ['PRODUCT:crm-standard', 'GOVERNED_BY', 'POLICY:sla-gold'])"
    )
    safe_snippet: str = Field(
        ...,
        min_length=1,
        max_length=2000,
        description="Đoạn văn bản trích dẫn an toàn đã qua khử PII và các secret nhạy cảm."
    )
    verified_at: datetime = Field(
        default_factory=lambda: datetime.now(dt_timezone.utc),
        description="Thời điểm UTC hoàn tất tái xác thực trên cơ sở dữ liệu sống."
    )
    confidence_score: float = Field(
        default=1.0,
        ge=0.0,
        le=1.0,
        description="Điểm số độ tin cậy từ vector similarity hoặc trọng số đồ thị."
    )

    @field_validator('safe_snippet')
    @classmethod
    def validate_no_raw_secrets(cls, value: str) -> str:
        """Đảm bảo an toàn: Snippet không được chứa API token hoặc credential thô."""
        forbidden_substrings = ['bearer ', 'password=', 'secret_key', 'client_secret']
        lower_val = value.lower()
        for s in forbidden_substrings:
            if s in lower_val:
                raise ValueError(f"Snippet chứa từ khóa nhạy cảm bị cấm: '{s}'")
        return value.strip()
```

---

## 5. Bảng Đối Chiếu Hiện Trạng Codebase

| Thành phần trong Codebase | Tệp nguồn & Vị trí | Hiện trạng & Khả năng Tái sử dụng | Khoảng trống cần hoàn thiện cho Phase 09 |
| :--- | :--- | :--- | :--- |
| **Citation Synthesizer Engine** | [`agent_runtime/services/graphrag/citation.py`](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/agent_runtime/services/graphrag/citation.py) | Đã có `CitationSynthesizer` với logic so khớp SHA-256 cho `help.paragraph` và `crm.product`. | Cần tích hợp trực tiếp vào `SalesGuidanceService` và bọc trong luồng scoped cache. |
| **Pre-retrieval ACL SQL Filter** | [`agent_runtime/services/graphrag/retrieval.py#L16-L74`](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/agent_runtime/services/graphrag/retrieval.py#L16-L74) | Đã có hàm `build_knowledge_acl_filter(actor)` lọc chính xác nhóm quyền và trạng thái xuất bản. | Tái sử dụng nguyên vẹn 100%, bảo đảm không có ACL drift giữa Phase 07 và Phase 09. |
| **Source Manifest Adapter** | [`agent_runtime/services/graphrag/manifest.py`](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/agent_runtime/services/graphrag/manifest.py) | Hàm `calculate_paragraph_hash` và `calculate_product_hash` đảm bảo canonicalization ổn định. | Cần bổ sung test case bao phủ tình huống sản phẩm đổi đơn vị tiền tệ hoặc đổi mô tả. |
| **Sidecar Citation Contract** | [`sidecar/schemas/citation.py`](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/sidecar/schemas/citation.py) | Đã định nghĩa `CitationDTO` với `extra="forbid", frozen=True`. | Đồng bộ định dạng ISO datetime string giữa Django Control Plane và Sidecar. |

---

## 6. Bảng Best Practices vs Anti-Patterns

| Tiêu chí | Best Practice (Chuẩn mực Phase 09) | Anti-Pattern (Lỗi cố hữu cần triệt tiêu) |
| :--- | :--- | :--- |
| **Phân quyền truy cập** | Sử dụng SQL Q-filter trước khi truy vấn vector HNSW để triệt tiêu mọi rò rỉ dữ liệu mật. | Lấy toàn bộ văn bản rồi lọc quyền bằng vòng lặp Python sau khi đã rank vector (hở thông tin qua ranking). |
| **Tái xác thực tính tươi mới** | Kiểm tra trực tiếp trên DB sống và tính toán lại SHA-256 hash của bản ghi trước khi xuất trích dẫn. | Tin tưởng tuyệt đối vào vector index mà không kiểm tra xem bản ghi gốc đã bị sửa đổi hay xóa chưa. |
| **Xử lý tài liệu nháp** | Lọc bỏ toàn bộ `is_draft=True` hoặc `on_sale=False` ở cả 2 tầng: tầng SQL và tầng Revalidation Gate. | Cho phép tài liệu nháp lọt vào context của LLM với lý do "để trả lời cho nhân viên nội bộ". |
| **Phản hồi khi mất nguồn** | Trả về `NO_RELEVANT_KNOWLEDGE` với `confidence=0.0` khi danh sách trích dẫn sau revalidation rỗng. | Bỏ qua việc thiếu trích dẫn và tiếp tục gọi LLM suy đoán để "luôn có câu trả lời cho người dùng". |
| **Khai báo DTO** | Pydantic v2 `ConfigDict(frozen=True, extra='forbid')` kèm regex whitelist và validator kiểm tra secret. | Dùng dictionary tự do hoặc cho phép `extra='allow'` làm phát sinh thuộc tính giả mạo ngoài luồng kiểm duyệt. |

---

## 7. Tài Liệu Tham Chiếu Context7 & Tiêu Chuẩn

1. **Pydantic Model Immutability & Validation:**
   - Thư viện: `/pydantic/pydantic`
   - Tài liệu: [Models & ConfigDict Documentation](https://github.com/pydantic/pydantic/blob/main/docs/concepts/models.md)
   - Khuyến nghị: `ConfigDict(frozen=True, extra='forbid')` ngăn ngừa đột biến trạng thái sau khi xác thực và từ chối các trường lạ (`extra_forbidden`).
2. **Django Complex Database Lookups:**
   - Thư viện: `/django/django`
   - Tài liệu: [QuerySet Q objects and Lookup Expressions](https://github.com/django/django/blob/main/docs/topics/db/queries.txt)
   - Khuyến nghị: Sử dụng `Q` objects kết hợp toán tử `&` và `|` để cưỡng chế ACL tại câu lệnh SQL duy nhất.
