# Nghiên Cứu Tổng Hợp Bằng Chứng & Thẩm Định Trích Dẫn Chống Ảo Giác (Phase 07: Citation Synthesis)

> **Tài liệu tham chiếu chuẩn tắc (Canonical Research Document)**  
> **Dự án:** Multi-AI Agent with CRM — Giai đoạn I (Stage I: Agent 0–4)  
> **Thành phần:** Evidence Synthesis & Anti-Hallucination Citation Verification  
> **Trạng thái:** Triển khai Chuẩn mực (Target Implementation Specification)

---

## 1. Bối Cảnh & Triết Lý Chống Ảo Giác Tuyệt Đối (Zero-Tolerance Hallucination)

Trong các ứng dụng CRM doanh nghiệp, việc mô hình ngôn ngữ lớn (LLM) "tự suy diễn" chính sách giá, thời hạn bảo hành hoặc điều kiện kỹ thuật của sản phẩm có thể dẫn đến thiệt hại kinh tế nghiêm trọng và tranh chấp pháp lý.  
Hệ sinh thái Multi-Agent CRM thiết lập nguyên tắc bất biến:
> **0.0% Hallucination Rate on Factual Knowledge:**  
> Mọi tuyên bố mang tính khẳng định về sản phẩm, chính sách, SLA hoặc quy chế bán hàng gửi tới nhân viên Sales hoặc Operator **BẮT BUỘC** phải có trích dẫn nguồn (Citation) hợp lệ, còn nguyên vẹn trong cơ sở dữ liệu gốc và được bảo chứng qua mã băm SHA-256 thời gian thực.

---

## 2. Đặc Tả DTO Trích Dẫn Chuẩn Tắc (Citation DTO Schema)

Dựa trên tài liệu Context7 về [Pydantic Architecture & Model Validation](https://github.com/pydantic/pydantic/blob/main/docs/internals/architecture.md) và [Pydantic Field Validators](https://github.com/pydantic/pydantic/blob/main/docs/concepts/validators.md):

```python
from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field, field_validator, ConfigDict


class CitationDTO(BaseModel):
    """
    Data Transfer Object chuẩn tắc đại diện cho một đơn vị bằng chứng tri thức.
    Được truyền từ Django Control Plane sang LangGraph Sidecar.
    """
    model_config = ConfigDict(frozen=True, extra='forbid')

    citation_id: str = Field(
        ..., 
        description="Định danh duy nhất của trích dẫn (ví dụ: 'cite_f8e21a')"
    )
    source_model: str = Field(
        ..., 
        pattern=r'^(help\.paragraph|crm\.product|crm\.productcategory)$',
        description="Model nguồn nằm trong danh sách whitelist cho phép."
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
        description="Đường dẫn duyệt đồ thị (ví dụ: ['PRODUCT:cloudcrm-pro', 'GOVERNED_BY', 'POLICY:discount-2026'])"
    )
    safe_snippet: str = Field(
        ..., 
        min_length=5,
        max_length=2000,
        description="Đoạn văn bản trích dẫn an toàn đã qua khử PII và HTML tags độc hại."
    )
    verified_at: datetime = Field(
        default_factory=datetime.utcnow,
        description="Dấu thời gian UTC xác thực sự tồn tại của nguồn trong cơ sở dữ liệu."
    )
    confidence_score: float = Field(
        default=1.0,
        ge=0.0,
        le=1.0,
        description="Điểm độ tin cậy của đoạn trích dẫn (Cosine Similarity hoặc Graph Weight)."
    )

    @field_validator('safe_snippet')
    @classmethod
    def validate_no_raw_secrets(cls, value: str) -> str:
        """Đảm bảo snippet an toàn không chứa thông tin nhạy cảm hoặc token thô."""
        forbidden_substrings = ['Bearer ', 'password=', 'secret_key', 'client_secret']
        for s in forbidden_substrings:
            if s.lower() in value.lower():
                raise ValueError(f"Snippet chứa thông tin nhạy cảm bị cấm: {s}")
        return value.strip()


class KnowledgeSynthesisResponseDTO(BaseModel):
    """Phản hồi tổng hợp tri thức trả về từ Agent 2 sang Agent 4 / Sales Workspace."""
    status: str = Field(
        ..., 
        pattern=r'^(GROUNDED_ANSWER|NO_RELEVANT_KNOWLEDGE|HANDOFF_REQUIRED)$'
    )
    answer_text: Optional[str] = Field(
        None, 
        description="Nội dung câu trả lời đã được bảo chứng bằng trích dẫn."
    )
    citations: List[CitationDTO] = Field(
        default_factory=list,
        description="Danh sách các trích dẫn làm căn cứ xác thực cho câu trả lời."
    )
    reason_code: Optional[str] = Field(
        None,
        description="Mã nguyên nhân khi rơi vào trạng thái NO_RELEVANT_KNOWLEDGE hoặc HANDOFF_REQUIRED."
    )
    generated_at: datetime = Field(default_factory=datetime.utcnow)
```

---

## 3. Giao Thức Tái Thẩm Định Nguồn Thời Gian Thực (Post-Verification Protocol)

### 3.1 Vì Sao Cần Tái Thẩm Định Ngay Trước Khi Sinh Câu Trả Lời?
Giả sử vector index được xây dựng lúc 08:00 sáng. Vào lúc 08:30, một quản trị viên sửa chính sách chiết khấu từ `20%` xuống `10%` trên Django Admin hoặc chuyển `help.Paragraph` về `draft=True`.  
Nếu Agent chỉ dựa vào dữ liệu vector đã lập chỉ mục mà không đối chiếu lại cơ sở dữ liệu sống tại thời điểm người dùng đặt câu hỏi, Agent sẽ phát biểu sai lệch chính sách hiện hành.

### 3.2 Quy Trình Tái Thẩm Định 4 Bước (Post-Verification Flow)

```mermaid
sequenceDiagram
    autonumber
    participant Agent as LangGraph Agent 2
    participant Verifier as CitationVerificationService (Django)
    participant DB as CRM Live Database (Postgres)

    Agent->>Verifier: Yêu cầu thẩm định danh sách Chunks ứng viên
    loop Từng Candidate Chunk
        Verifier->>DB: SELECT * FROM source_model WHERE id = source_id
        alt Bản ghi đã bị XÓA hoặc chuyển sang DRAFT/UNVERIFIED
            Verifier-->>Verifier: LOẠI BỎ chunk (Fail-Closed)
        else Bản ghi TỒN TẠI & HỢP LỆ
            Verifier->>Verifier: Tính canonical SHA-256 của nội dung sống
            alt Live Hash != source_revision (Nội dung đã bị sửa đổi)
                Verifier-->>Verifier: LOẠI BỎ chunk (Stale Content Mismatch)
            else Live Hash == source_revision
                Verifier->>Verifier: Khử PII trong safe_snippet
                Verifier-->>Verifier: CHẤP THUẬN và gán timestamp verified_at
            end
        end
    end
    Verifier-->>Agent: Trả về danh sách Verified Citations
```

### 3.3 Mã Nguồn Hiện Thực Bộ Thẩm Định (Django Service)

```python
import hashlib
from typing import List, Dict, Any, Tuple
from django.utils import timezone
from help.models import Paragraph
from crm.models import Product


def compute_canonical_hash(text: str) -> str:
    """Tính mã băm SHA-256 chuẩn hóa cho chuỗi nội dung văn bản."""
    clean_text = " ".join(text.strip().split())
    return hashlib.sha256(clean_text.encode('utf-8')).hexdigest()


class CitationVerificationService:
    """Dịch vụ tái thẩm định trích dẫn nguồn trên dữ liệu CRM thực tế."""

    @classmethod
    def verify_candidate_chunks(
        cls, 
        candidates: List[Dict[str, Any]], 
        user
    ) -> List[Dict[str, Any]]:
        verified_citations = []
        user_groups = set(user.groups.values_list('id', flat=True)) if user.is_authenticated else set()

        for cand in candidates:
            src_model = cand.get('source_model')
            src_id = cand.get('source_id')
            idx_revision = cand.get('source_revision')

            # 1. Thẩm định cho help.Paragraph
            if src_model == 'help.paragraph':
                try:
                    paragraph = Paragraph.objects.select_related('document').get(id=src_id)
                except Paragraph.DoesNotExist:
                    continue  # Nguồn đã bị xóa -> Loại bỏ tức thì

                # Kiểm tra trạng thái xuất bản
                if paragraph.draft or paragraph.verification_required:
                    continue

                # Kiểm tra quyền nhóm người dùng (ACL)
                if not user.is_superuser:
                    para_groups = set(paragraph.groups.values_list('id', flat=True))
                    if para_groups and not (para_groups & user_groups):
                        continue  # Không có quyền truy cập nhóm này -> Loại bỏ

                # Kiểm tra tính toàn vẹn phiên bản (Hash Match)
                live_hash = compute_canonical_hash(paragraph.content)
                if live_hash != idx_revision:
                    continue  # Nội dung đã bị thay đổi sau khi index -> Loại bỏ

                verified_citations.append({
                    "citation_id": f"cite_para_{paragraph.id}",
                    "source_model": "help.paragraph",
                    "source_id": str(paragraph.id),
                    "source_revision": live_hash,
                    "safe_snippet": cls.redact_pii(paragraph.content[:400]),
                    "verified_at": timezone.now(),
                    "confidence_score": cand.get('score', 1.0)
                })

            # 2. Thẩm định cho crm.Product
            elif src_model == 'crm.product':
                try:
                    product = Product.objects.get(id=src_id)
                except Product.DoesNotExist:
                    continue

                if not product.on_sale:
                    continue  # Sản phẩm ngừng kinh doanh -> Loại bỏ

                content_repr = f"{product.name}\n{product.description}\nPrice: {product.price}"
                live_hash = compute_canonical_hash(content_repr)
                if live_hash != idx_revision:
                    continue

                verified_citations.append({
                    "citation_id": f"cite_prod_{product.id}",
                    "source_model": "crm.product",
                    "source_id": str(product.id),
                    "source_revision": live_hash,
                    "safe_snippet": cls.redact_pii(content_repr),
                    "verified_at": timezone.now(),
                    "confidence_score": cand.get('score', 1.0)
                })

        return verified_citations

    @staticmethod
    def redact_pii(text: str) -> str:
        """Lọc bỏ Email, Số điện thoại và định danh cá nhân khỏi snippet."""
        import re
        # Email Redaction
        text = re.sub(r'[\w\.-]+@[\w\.-]+\.\w+', '[REDACTED_EMAIL]', text)
        # Phone Redaction (Việt Nam & Quốc tế)
        text = re.sub(r'(\+?84|0)(3[2-9]|5[689]|7[06-9]|8[1-9]|9[0-9])[0-9]{7}', '[REDACTED_PHONE]', text)
        return text
```

---

## 4. Cơ Chế Đóng An Toàn Khi Thiếu Trích Dẫn (`NO_RELEVANT_KNOWLEDGE`)

### 4.1 Quy Tắc Fail-Closed Bắt Buộc
Khi Sidecar hoàn thành bước duyệt đồ thị và thẩm định trích dẫn:
- **Nếu số lượng trích dẫn hợp lệ sau bước thẩm định bằng 0 (`len(verified_citations) == 0`):**
  - Mô hình LLM **TUYỆT ĐỐI BỊ CẤM** suy đoán hoặc tạo câu trả lời tổng quan theo kiến thức chung bên ngoài.
  - Hệ thống trả về mã trạng thái: `NO_RELEVANT_KNOWLEDGE`.
  - Giao diện người dùng (Sales / Operator Workspace) hiển thị trạng thái `empty` trung thực:  
    *"Hệ thống không tìm thấy tài liệu chính sách hoặc sản phẩm phù hợp trong phạm vi quyền hạn của bạn. Vui lòng liên hệ quản trị viên hoặc tạo yêu cầu hỗ trợ chuyên môn."*

---

## 5. Cơ Chế Chuyển Giao Con Người (`HANDOFF_REQUIRED`)

Hệ thống tự động kích hoạt trạng thái `HANDOFF_REQUIRED` (chuyển giao sang chuyên viên vận hành) trong các trường hợp:
1. **Truy vấn ngoài phạm vi (Out-of-Scope Intent):** Người dùng hỏi về thông tin giao dịch tài chính mật của khách hàng khác, yêu cầu can thiệp số dư, hoặc đòi hỏi quyền vượt cấp.
2. **Xung đột chính sách mơ hồ (Ambiguous Policy Conflict):** Tồn tại 2 chính sách có độ tương đồng ngang nhau nhưng không có quan hệ `SUPERSEDES` để giải quyết quyền ưu tiên.
3. **Mức độ tin cậy thấp (Low Confidence Floor):** Điểm tương đồng của đoạn trích dẫn cao nhất nằm dưới ngưỡng an toàn ($< 0.60$).

Khi trạng thái `HANDOFF_REQUIRED` được kích hoạt:
- Hệ thống tạo một bản ghi `HandoffCase` (trạng thái `PENDING`) trong `agent_runtime`.
- Nhân viên vận hành (Operator) sẽ tiếp nhận vụ việc trên màn hình Cockpit chuyên dụng để xử lý thủ công.

---

## 6. Tài Liệu Tham Chiếu & Trích Dẫn Context7

- **Pydantic Data Validation & Model Architecture:**  
  [https://github.com/pydantic/pydantic/blob/main/docs/internals/architecture.md](https://github.com/pydantic/pydantic/blob/main/docs/internals/architecture.md)  
  *Trích dẫn cách cấu hình bất biến DTO qua `frozen=True` và kiểm tra kiểu runtime.*
- **Pydantic Custom Field Validators:**  
  [https://github.com/pydantic/pydantic/blob/main/docs/concepts/validators.md](https://github.com/pydantic/pydantic/blob/main/docs/concepts/validators.md)  
  *Trích dẫn: `@field_validator('safe_snippet')` để thực thi bảo mật sanitization trước khi dữ liệu được nạp vào memory.*
