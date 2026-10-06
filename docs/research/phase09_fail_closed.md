# Nghiên Cứu Mẫu Thiết Kế Đóng Cửa An Toàn Cho RAG Doanh Nghiệp (Phase 09: Fail-Closed RAG Patterns)

> **Tài liệu tham chiếu chuẩn tắc (Canonical Technical Research Document)**  
> **Dự án:** Multi-AI Agent with CRM — Phase 09: Cited Sales Guidance  
> **Thành phần:** Anti-Hallucination & Fail-Closed Reasoning Architecture  
> **Trạng thái:** Đặc tả Kỹ thuật Chuẩn mực (Target Engineering Specification)

---

## 1. Bối Cảnh & Bất Biến An Toàn (Core Invariant)

Trong các giải pháp RAG (Retrieval-Augmented Generation) thông thường, một lỗi chết người là hành vi **"Cố trả lời bằng mọi giá"** (Over-eager answering) khi tài liệu tri thức nội bộ không đủ thông tin hoặc xuất hiện mâu thuẫn chính sách. Khi gặp khoảng trống dữ liệu (Evidence Gap), nhiều mô hình LLM có xu hướng tự "sáng tác" thông tin dựa trên tri thức tiền huấn luyện tổng quát (Pre-trained Hallucination), hoặc đưa ra điểm tự tin giả tạo (Fabricated Confidence Score 85-95%) khiến nhân viên bán hàng tin tưởng và báo giá sai cho khách hàng.

Phase 09 thiết lập nguyên tắc bất biến:
> **INVAR-P09-03: Fail-Closed No-Answer (Triệt Tiêu 0% Bịa Đặt Độ Tin Cậy)**  
> 1. Khi khoảng trống dữ liệu xuất hiện (0 trích dẫn hợp lệ sau tái xác thực), hệ thống **BẮT BUỘC ĐÓNG CỬA AN TOÀN (Fail-Closed)**: Trả về trạng thái `NO_RELEVANT_KNOWLEDGE`, độ tin cậy tuyệt đối ấn định `confidence = 0.0`, không gọi LLM suy đoán.  
> 2. Khi phát hiện xung đột chính sách trên đồ thị tri thức (Policy Conflict) mà không có mối quan hệ giải quyết ưu tiên (`SUPERSEDES`), hệ thống chuyển sang trạng thái `HANDOFF_REQUIRED` (chuyển tiếp chuyên viên giải quyết).  
> 3. Mọi câu trả lời có bảo chứng phải phân loại rõ tầng bất định (Uncertainty Tiers: `LOW`, `MEDIUM`, `HIGH`, `UNKNOWN`) và bóc tách tường minh danh sách giả định then chốt (`key_assumptions`).

---

## 2. Máy Trạng Thái Đóng Cửa An Toàn (Fail-Closed State Machine)

Dựa trên tài liệu Context7 về LangGraph StateGraph và Conditional Routing (`/websites/langchain_oss_python_langgraph`):

```mermaid
stateDiagram-v2
    [*] --> IngressCheck: Nhận yêu cầu tư vấn Sales
    
    state IngressCheck {
        [*] --> ACL_Retrieval: Hybrid Retrieval (HNSW + Graph)
        ACL_Retrieval --> RevalGate: Citation Revalidation Gate
    }

    RevalGate --> EvidenceCheck: Đánh giá danh sách Verified Citations

    state EvidenceCheck <<choice>>
    EvidenceCheck --> NoKnowledgeState: len(verified_citations) == 0
    EvidenceCheck --> PolicyConflictCheck: len(verified_citations) > 0

    state PolicyConflictCheck <<choice>>
    PolicyConflictCheck --> HandoffState: Có 2+ Policies đối lập KHÔNG có SUPERSEDES edge
    PolicyConflictCheck --> LLM_Synthesis: Tri thức nhất quán & có bảo chứng

    state NoKnowledgeState {
        status: NO_RELEVANT_KNOWLEDGE
        confidence: 0.0
        reason: NO_VERIFIED_EVIDENCE
        llm_called: False
    }

    state HandoffState {
        status: HANDOFF_REQUIRED
        confidence: 0.5
        reason: POLICY_CONFLICT
        llm_called: False
    }

    state LLM_Synthesis {
        [*] --> SidecarPrompt: Bơm citations đã khử PII
        SidecarPrompt --> OutputValidation: Thẩm định trích dẫn đầu ra
        OutputValidation --> TierClassification: Phân loại Uncertainty Tier
    }

    NoKnowledgeState --> [*]: Trả về phản hồi từ chối trung thực
    HandoffState --> [*]: Gợi ý chuyển tiếp quản lý
    LLM_Synthesis --> [*]: Trả về GROUNDED_ANSWER kèm Citations & Assumptions
```

---

## 3. Bốn Trụ Cột Đóng Cửa An Toàn (Four Pillars of Fail-Closed RAG)

### 3.1 Khoảng Trống Bằng Chứng $\rightarrow$ `NO_RELEVANT_KNOWLEDGE` (Evidence Gap)
- Nếu sau khi lọc qua Revalidation Gate, tập hợp các đoạn trích dẫn được xác minh rỗng (`len(verified_citations) == 0`), câu hỏi được kết luận nằm ngoài phạm vi tri thức đã ban hành.
- **Cơ chế ngắt mạch sớm (Early Circuit Break)**: Không thực hiện cuộc gọi mạng (network call) sang LangGraph Sidecar, không tiêu tốn token của LLM.
- Trả về thông báo tiêu chuẩn: *"Hệ thống không tìm thấy tài liệu chính sách hoặc thông tin sản phẩm chính thức tương ứng với câu hỏi của bạn. Vui lòng liên hệ bộ phận Nghiệp vụ hoặc kiểm tra lại từ khóa."*

### 3.2 Xung Đột Chính Sách Chưa Giải Quyết $\rightarrow$ `HANDOFF_REQUIRED` (Policy Conflict)
- Khi việc duyệt đồ thị trả về hai thực thể chính sách trở lên (`GraphEntityType.POLICY`) có nội dung chồng lấn nhau (ví dụ: Chính sách chiết khấu 2024 và Chính sách chiết khấu 2026):
  - Thuật toán kiểm tra đồ thị tìm kiếm cạnh có hướng: `POLICY_2026 -[SUPERSEDES]-> POLICY_2024`.
  - Nếu **CÓ** quan hệ `SUPERSEDES`: Thực thể cũ bị cắt tỉa (pruned) theo hàm `_prune_superseded()`. Hệ thống chỉ giữ lại chính sách mới nhất và cho phép tổng hợp câu trả lời.
  - Nếu **KHÔNG CÓ** quan hệ `SUPERSEDES` (chính sách chưa được định nghĩa thứ bậc ưu tiên rõ ràng): Hệ thống tuyệt đối không để LLM "tự đoán" xem chính sách nào có hiệu lực. Hệ thống phát ra trạng thái `HANDOFF_REQUIRED` với mã lý do `POLICY_CONFLICT`.

### 3.3 Triệt Tiêu Độ Tin Cậy Giả Tạo (Zero Fabricated Confidence)
- Trong các prompt LLM thông thường, khi được hỏi *"Hãy cho điểm độ tin cậy của câu trả lời từ 1-100"*, mô hình hầu như luôn cho điểm cao từ 80 đến 95 dù thông tin hoàn toàn là suy đoán.
- Quy tắc Phase 09:
  - Nếu `status == NO_RELEVANT_KNOWLEDGE` $\rightarrow$ `confidence_score = 0.0` (cưỡng chế bằng code, không phụ thuộc vào output của LLM).
  - Nếu `status == HANDOFF_REQUIRED` $\rightarrow$ `confidence_score = 0.5`.
  - Nếu `status == GROUNDED_ANSWER` $\rightarrow$ Điểm tin cậy được tính toán xác định dựa trên trọng số trích dẫn thực tế:
    $$\text{confidence} = \min_{c \in \text{citations}} c.\text{confidence\_score}$$

### 3.4 Bóc Tách Tầng Bất Định (Uncertainty Tiers) & Giả Định (Key Assumptions)
Mỗi câu trả lời hợp lệ phải được phân cấp độ bất định tường minh theo 4 bậc:

| Cấp độ (Tier) | Tiêu chí Định lượng | Hành vi Giao diện |
| :--- | :--- | :--- |
| **LOW** | 100% nội dung trả lời có trích dẫn trực tiếp; không có ngoại lệ kỹ thuật; dữ liệu tươi mới $< 7$ ngày. | Hiển thị biểu tượng Khiên xanh (Shield Check); cho phép sử dụng ngay trong đàm phán. |
| **MEDIUM** | Có trích dẫn chính sách chung nhưng thiếu một số thông số kỹ thuật chi tiết của khách hàng; có giả định đi kèm. | Hiển thị biểu tượng Cảnh báo trung tính; yêu cầu Sales xác nhận các giả định với khách hàng. |
| **HIGH** | Trích dẫn dựa trên chính sách mở rộng hoặc tài liệu liên phòng ban; có nhiều hơn 2 giả định nghiệp vụ. | Hiển thị biểu tượng Khuyên cẩn trọng; khuyến nghị xác nhận với Quản lý phòng ban trước khi cam kết. |
| **UNKNOWN** | Khoảng trống dữ liệu hoặc thiếu thông tin bối cảnh của Deal/Request. | Khóa câu trả lời; chuyển tiếp chuyên viên (`HANDOFF_REQUIRED` / `NO_RELEVANT_KNOWLEDGE`). |

---

## 4. Đặc Tả Hợp Đồng Sidecar Cho Fail-Closed

Dựa trên tài liệu Context7 Pydantic (`/pydantic/pydantic`):

```python
from enum import Enum
from typing import List, Optional
from pydantic import BaseModel, ConfigDict, Field


class UncertaintyTier(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    UNKNOWN = "UNKNOWN"


class SalesGuidancePayloadDTO(BaseModel):
    """
    Hợp đồng dữ liệu đầu ra từ LangGraph Sidecar Node sales_guidance.
    Bắt buộc bóc tách tường minh trích dẫn, tầng bất định và các giả định nghiệp vụ.
    """
    model_config = ConfigDict(frozen=True, extra="forbid")

    status: str = Field(
        ...,
        pattern=r"^(GROUNDED_ANSWER|NO_RELEVANT_KNOWLEDGE|HANDOFF_REQUIRED)$",
        description="Trạng thái phán quyết cuối cùng của bài toán tri thức."
    )
    answer_text: Optional[str] = Field(
        None,
        description="Nội dung hướng dẫn bán hàng đã được bảo chứng."
    )
    grounded_citation_ids: List[str] = Field(
        default_factory=list,
        description="Danh sách ID trích dẫn thực sự được sử dụng để xây dựng câu trả lời."
    )
    uncertainty_tier: UncertaintyTier = Field(
        default=UncertaintyTier.LOW,
        description="Cấp độ bất định của câu trả lời."
    )
    key_assumptions: List[str] = Field(
        default_factory=list,
        description="Danh sách các giả định then chốt mà mô hình đặt ra do thiếu dữ liệu đầu vào."
    )
    handoff_reason: Optional[str] = Field(
        None,
        description="Lý do chi tiết khi yêu cầu chuyển tiếp sang con người (HANDOFF_REQUIRED)."
    )
```

---

## 5. System Prompt Ép Buộc Fail-Closed Trong LangGraph Node

```python
SALES_GUIDANCE_SYSTEM_PROMPT = """
BẠN LÀ SALES GUIDANCE SPECIALIST CHO HỆ THỐNG CRM DOANH NGHIỆP.
NHIỆM VỤ CỦA BẠN LÀ TRẢ LỜI CÂU HỎI VỀ SẢN PHẨM VÀ CHÍNH SÁCH BÁN HÀNG DỰA TRÊN CÁC TRÍCH DẪN (CITATIONS) ĐÃ ĐƯỢC BẢO CHỨNG.

CÁC NGUYÊN TẮC BẤT BIẾN KHÔNG ĐƯỢC VI PHẠM (STRICT INVARIANTS):
1. CHỈ SỬ DỤNG BẰNG CHỨNG ĐÃ ĐƯỢC CUNG CẤP:
   - Mọi câu khẳng định về giá, chiết khấu, thời hạn bảo hành, tính năng kỹ thuật hoặc SLA BẮT BUỘC phải kèm mã trích dẫn tương ứng, ví dụ [cite_para_12_0].
   - TUYỆT ĐỐI CẤM sử dụng tri thức bên ngoài tài liệu trích dẫn được cung cấp để suy đoán hoặc phán đoán chính sách của công ty.

2. QUY TẮC ĐÓNG CỬA AN TOÀN (FAIL-CLOSED):
   - Nếu danh sách trích dẫn được cung cấp không chứa thông tin trả lời trực tiếp cho câu hỏi:
     -> BẮT BUỘC đặt status = "NO_RELEVANT_KNOWLEDGE" và answer_text = null.
     -> CẤM bịa đặt câu trả lời gần đúng hoặc đưa ra lời khuyên chung chung.
   - Nếu các trích dẫn chứa chính sách mâu thuẫn lẫn nhau mà không có quy định chính sách nào thay thế chính sách nào:
     -> BẮT BUỘC đặt status = "HANDOFF_REQUIRED", handoff_reason = "Mâu thuẫn chính sách cần chuyên viên xử lý".

3. BÓC TÁCH GIẢ ĐỊNH & PHÂN CẤP BẤT ĐỊNH:
   - Nếu câu trả lời phụ thuộc vào quy mô doanh nghiệp, số lượng người dùng hoặc loại hình triển khai của khách hàng mà câu hỏi chưa nêu rõ:
     -> BẮT BUỘC liệt kê rõ vào trường `key_assumptions`.
     -> Đặt uncertainty_tier = "MEDIUM" hoặc "HIGH".
"""
```

---

## 6. Bảng Đối Chiếu Hiện Trạng Codebase

| Khía cạnh kiến trúc | Hiện trạng Codebase Phase 07/08 | Nâng cấp Bắt buộc Phase 09 |
| :--- | :--- | :--- |
| **Logic từ chối khi mất trích dẫn** | [`agent_runtime/services/graphrag/citation.py#L302-L309`](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/agent_runtime/services/graphrag/citation.py#L302-L309) đã trả về `NO_RELEVANT_KNOWLEDGE` khi `not verified_citations`. | Mở rộng tích hợp vào `SalesGuidanceService` để chặn hoàn toàn việc gọi Sidecar khi danh sách rỗng (Early Return). |
| **Phát hiện mâu thuẫn chính sách** | [`agent_runtime/services/graphrag/citation.py#L312-L331`](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/agent_runtime/services/graphrag/citation.py#L312-L331) kiểm tra `SUPERSEDES` relation giữa các policy entities. | Giữ nguyên logic cốt lõi và bổ sung test cases kiểm thử mâu thuẫn đa chính sách phức tạp. |
| **Uncertainty Tiers Schema** | Chưa có định nghĩa enum `UncertaintyTier` trong `sidecar/schemas/`. | Bổ sung `UncertaintyTier` và `key_assumptions` vào `sidecar/schemas/sales.py`. |
| **Sidecar Sales Node** | `sidecar/graph/builder.py` đang dùng stub chung cho sales. | Triển khai node chuyên biệt `execute_sales_guidance_agent` với prompt ép buộc fail-closed. |

---

## 7. Bảng Best Practices vs Anti-Patterns

| Tiêu chí | Best Practice (Chuẩn mực Phase 09) | Anti-Pattern (Lỗi cố hữu cần triệt tiêu) |
| :--- | :--- | :--- |
| **Phản hồi khi thiếu dữ liệu** | Trả về `NO_RELEVANT_KNOWLEDGE` với `confidence=0.0`, giải thích rõ không tìm thấy tài liệu phù hợp. | LLM tự sáng tác câu trả lời kèm lời mở đầu: *"Theo thông lệ thị trường thì giá dịch vụ khoảng..."*. |
| **Giải quyết xung đột chính sách** | Chuyển tiếp con người (`HANDOFF_REQUIRED`) nếu không có cạnh `SUPERSEDES` tường minh trên đồ thị. | Để LLM tự chọn chính sách nó thích hoặc tự "dung hòa" hai điều khoản trái ngược nhau. |
| **Đo lường độ tin cậy** | Gắn điểm số toán học dựa trên kết quả xác thực trích dẫn; 0 trích dẫn $\rightarrow$ 0.0 tin cậy. | Yêu cầu LLM tự chấm điểm độ tự tin của chính mình (luôn bị lạm phát điểm ảo 90%+). |
| **Giả định nghiệp vụ** | Liệt kê từng giả định thành danh sách có cấu trúc (`key_assumptions`) để người dùng kiểm chứng. | Giấu các giả định ngầm bên trong đoạn văn dài khiến người dùng ngộ nhận là sự thật tuyệt đối. |
