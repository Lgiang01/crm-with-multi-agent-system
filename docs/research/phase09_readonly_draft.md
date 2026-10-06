# Nghiên Cứu Mẫu Thiết Kế Bản Nháp Chỉ Đọc Cho Gợi Ý Bán Hàng AI (Phase 09: Read-Only Draft Patterns for AI Recommendations)

> **Tài liệu tham chiếu chuẩn tắc (Canonical Technical Research Document)**  
> **Dự án:** Multi-AI Agent with CRM — Phase 09: Cited Sales Guidance  
> **Thành phần:** Product Fit Analysis & Non-Mutating Recommendation Engine  
> **Trạng thái:** Đặc tả Kỹ thuật Chuẩn mực (Target Engineering Specification)

---

## 1. Bối Cảnh & Bất Biến An Toàn (Core Invariant)

Trong các hệ thống bán hàng và CRM, khi áp dụng AI Copilot để phân tích nhu cầu khách hàng và đề xuất sản phẩm/gói giải pháp tương thích (Product Fit), một rủi ro kiến trúc phổ biến là để mô hình tự động cập nhật hoặc tạo mới các bản ghi trong cơ sở dữ liệu (ví dụ: tự ý đổi giai đoạn giao dịch `Deal.stage`, tự sửa số tiền `Deal.amount`, hoặc tự tạo báo giá chưa qua kiểm duyệt). Hành vi này vi phạm nguyên tắc toàn vẹn dữ liệu và trách nhiệm giải trình của con người.

Phase 09 xác lập bất biến tối cao:
> **INVAR-P09-01: Zero Domain Mutation (Bảo Toàn Tuyệt Đối Dữ Liệu CRM)**  
> 1. Mọi kết quả phân tích tương thích sản phẩm (Product Fit Analysis) và gợi ý bán hàng phát sinh từ AI Copilot **BẮT BUỘC** chỉ tồn tại ở dạng DTO thuần túy (In-Memory Data Transfer Object) trong bộ nhớ phiên làm việc, tuyệt đối không được ghi trực tiếp vào các bảng nghiệp vụ CRM (`crm.Deal`, `crm.Lead`, `crm.Product`, `crm.Request`, `crm.Contact`, `crm.Company`).  
> 2. Sự biến đổi dữ liệu nghiệp vụ (Domain Mutation) chỉ xảy ra khi nhân viên Sales hoặc Operator chủ động xem xét, xác nhận và thực hiện hành động chuyển đổi qua quy trình có con người giám sát (Human-in-the-Loop).  
> 3. Mọi lượt sinh gợi ý được ghi nhận vào sổ nhật ký kiểm toán bất biến (`AgentRun`, `OutboxEvent`) để đảm bảo khả năng truy vết 100%.

---

## 2. Kiến Trúc Tách Biệt Giữa Bản Nháp (Draft) Và Dữ Liệu Thực Thi (Applied State)

```mermaid
sequenceDiagram
    autonumber
    actor Sales as Nhân viên Bán hàng (Sales / Operator)
    participant UI as Giao diện Copilot (Admin Drawer / Workspace)
    participant Backend as Django Control Plane (SalesGuidanceService)
    participant Sidecar as LangGraph AI Sidecar (Read-Only Node)
    participant DB_CRM as CRM Core Tables (Deal, Product, Stage)
    participant Audit as Governance Ledger (AgentRun, OutboxEvent)

    Sales->>UI: Yêu cầu phân tích tương thích gói giải pháp cho Deal
    UI->>Backend: POST /api/v1/sales/guidance/recommendations (Deal Context)
    Backend->>Sidecar: Invoke Sidecar với Deal Attributes & Citations
    Note over Sidecar: Sidecar xử lý thuần túy trên DTO<br/>Zero DB Access, Zero Write Tools
    Sidecar-->>Backend: ProductFitDraftDTO (status, match_score, items, risks)
    
    rect rgb(240, 248, 255)
    Note over Backend,DB_CRM: 🔒 BẢO VỆ INVAR-P09-01: ZERO DOMAIN MUTATION<br/>Δ CRM Tables = 0
    Backend->>Audit: Ghi AgentRun Metadata & Outbox Event (Kiểm toán)
    end

    Backend-->>UI: Trả về ProductFitDraftDTO (Chỉ đọc)
    UI-->>Sales: Hiển thị Bản nháp Phân tích (Giao diện trực quan, Cảnh báo rủi ro)

    opt Quy trình Xác nhận Chủ động bởi Con người (Human Confirmation)
        Sales->>UI: Bấm nút "Chấp thuận & Áp dụng Gợi ý" (Explicit User Action)
        UI->>Backend: POST /api/v1/crm/deal/<id>/apply_recommendation (User Confirmed)
        Note over Backend: Kiểm tra quyền ActorContext & Trạng thái Deal
        Backend->>DB_CRM: Cập nhật có kiểm soát (Deal.next_step / Ghi chú sản phẩm)
        Backend->>Audit: Ghi nhận sự kiện chuyển đổi do người dùng phê duyệt
        Backend-->>UI: Cập nhật UI thành công
    end
```

---

## 3. Đặc Tả Schema DTO Bản Nháp Tương Thích Sản Phẩm (Product Fit Draft DTO)

Theo tài liệu Context7 của Pydantic (`/pydantic/pydantic`), mọi DTO trung gian đều phải được niêm phong (`frozen=True`) và cấm tiệt trường lạ (`extra='forbid'`):

```python
from datetime import datetime, timezone as dt_timezone
from typing import List, Optional
from enum import Enum
from pydantic import BaseModel, ConfigDict, Field


class CompatibilityStatus(str, Enum):
    COMPATIBLE = "COMPATIBLE"
    PARTIAL = "PARTIAL"
    INCOMPATIBLE = "INCOMPATIBLE"
    UNCERTAIN = "UNCERTAIN"


class ProductFitItemDTO(BaseModel):
    """
    Chi tiết đánh giá từng sản phẩm đề xuất trong bản nháp.
    Hoàn toàn là cấu trúc dữ liệu mô tả (Descriptive DTO), không phải ORM instance.
    """
    model_config = ConfigDict(frozen=True, extra="forbid")

    product_id: int = Field(..., description="Khóa chính (PK) của sản phẩm trong CRM.")
    product_name: str = Field(..., description="Tên thương mại của sản phẩm.")
    compatibility: CompatibilityStatus = Field(
        ..., 
        description="Mức độ tương thích với nhu cầu hiện tại của khách hàng."
    )
    fit_score: float = Field(
        ..., 
        ge=0.0, 
        le=1.0, 
        description="Điểm tương thích lượng hóa từ 0.0 đến 1.0."
    )
    rationale: str = Field(
        ..., 
        min_length=5, 
        description="Lý do chi tiết giải thích căn cứ lựa chọn sản phẩm."
    )
    citation_ids: List[str] = Field(
        default_factory=list, 
        description="Danh sách ID trích dẫn tài liệu làm cơ sở cho đề xuất này."
    )
    potential_risks: List[str] = Field(
        default_factory=list, 
        description="Các rủi ro kỹ thuật, điều kiện tiên quyết hoặc giới hạn triển khai."
    )


class ProductFitDraftDTO(BaseModel):
    """
    Toàn bộ bản nháp khuyến nghị tương thích sản phẩm trả về cho giao diện người dùng.
    Bảo đảm bất biến: KHÔNG bao giờ tự động lưu vào cơ sở dữ liệu nghiệp vụ.
    """
    model_config = ConfigDict(frozen=True, extra="forbid")

    deal_id: Optional[int] = Field(None, description="Khóa chính của Deal được phân tích.")
    request_id: Optional[int] = Field(None, description="Khóa chính của Request được phân tích.")
    overall_status: CompatibilityStatus = Field(
        ..., 
        description="Đánh giá tổng thể độ phù hợp của toàn bộ giải pháp."
    )
    overall_score: float = Field(
        ..., 
        ge=0.0, 
        le=1.0, 
        description="Điểm số tương thích trung bình có trọng số."
    )
    recommended_items: List[ProductFitItemDTO] = Field(
        default_factory=list, 
        description="Danh mục các sản phẩm được khuyến nghị trong gói giải pháp."
    )
    prerequisites_met: bool = Field(
        ..., 
        description="Khách hàng đã thỏa mãn các điều kiện kỹ thuật tiên quyết hay chưa."
    )
    key_assumptions: List[str] = Field(
        default_factory=list, 
        description="Các giả định then chốt làm tiền đề cho phân tích này."
    )
    generated_at: datetime = Field(
        default_factory=lambda: datetime.now(dt_timezone.utc),
        description="Dấu thời gian UTC sinh ra bản nháp gợi ý."
    )
    is_draft: bool = Field(
        default=True, 
        description="Bất biến an toàn: Luôn luôn là True để chỉ rõ trạng thái nháp chỉ đọc."
    )
```

---

## 4. Các Biện Pháp Bảo Đảm Zero Domain Mutation (Enforcement Mechanisms)

### 4.1 Ranh Giới Tách Biệt LangGraph Sidecar (Zero DB Access)
- LangGraph Sidecar vận hành như một dịch vụ tính toán phi trạng thái (stateless reasoning microservice).
- Sidecar không sở hữu chuỗi kết nối (connection string) đến cơ sở dữ liệu PostgreSQL của CRM.
- Toàn bộ ngữ cảnh (Context) đầu vào và kết quả đầu ra được truyền qua giao thức HTTPS có chữ ký mật mã Ed25519/HMAC-SHA256. Do đó, Sidecar hoàn toàn không có khả năng vật lý thực hiện lệnh SQL mutation nào lên CRM.

### 4.2 Giám Sát Tầng Service Django (Control Plane Guard)
- Trong `SalesGuidanceService.generate_product_fit_draft()`, phương thức chỉ nhận đọc dữ liệu từ `Deal.objects.select_related(...)`.
- Tuyệt đối cấm các lệnh `deal.save()`, `deal.update()`, `deal.stage = ...` trong toàn bộ module `agent_runtime/services/sales_guidance.py`.
- Mọi bài kiểm thử tích hợp (Integration Tests) cho tính năng này đều có assertion nghiêm ngặt:
  $$\Delta \text{CRM Tables} = 0$$
  (Kiểm tra số lượng và trường dữ liệu của `crm.Deal` trước và sau khi gọi API là hoàn toàn đồng nhất).

### 4.3 Sổ Nhật Ký Kiểm Toán (Audit Trail Ledger)
- Dữ liệu gợi ý được lưu trữ phi xâm lấn (non-intrusive) vào bảng `AgentRun`:
  - `agent_type = "SALES_INTELLIGENCE"`
  - `status = AgentRunStatus.COMPLETED`
  - `metadata = {"draft_payload": draft_dto.model_dump(), "deal_id": deal.id}`
- Sự kiện Outbox `sales.guidance_queried` được phát sinh để phục vụ phân tích hiệu suất và truy vết an ninh mà không làm ô nhiễm dữ liệu bảng Deal.

---

## 5. Quy Trình Phê Duyệt Có Con Người Giám Sát (Human-in-the-Loop Confirmation Flow)

Dựa trên tài liệu Context7 về LangGraph Interrupt & Human-in-the-Loop (`/websites/langchain_oss_python_langgraph`):
Việc chuyển từ trạng thái **Bản nháp (Draft)** sang **Dữ liệu thực tế (Applied)** tuân thủ nguyên tắc:
1. **Trực quan hóa minh bạch**: Giao diện hiển thị rõ nhãn `"Bản nháp Gợi ý từ AI (Chưa áp dụng)"` kèm cảnh báo rủi ro màu trung tính (WCAG compliant).
2. **Hành động chủ động từ người dùng**: Không có bất kỳ cơ chế "tự động áp dụng sau X giây" (No auto-apply timer). Sales phải click chủ động vào nút `"Áp dụng gợi ý vào Deal"`.
3. **Kiểm tra quyền đa tầng (ActorContext Gate)**: Khi người dùng bấm áp dụng, endpoint riêng biệt (`POST /api/v1/crm/deal/<id>/apply_recommendation`) sẽ xác minh xem người dùng hiện tại có quyền chỉnh sửa Deal đó hay không (theo `ActorContext.check_permission(deal)`).
4. **Ghi nhận lịch sử thay đổi**: Bất kỳ thay đổi nào do người dùng xác nhận đều được ghi vào trường lịch sử thay đổi của CRM với ghi chú rõ ràng: *"Được áp dụng từ AI Guidance Draft bởi user [username] lúc [timestamp]"*.

---

## 6. Bảng Đối Chiếu Hiện Trạng Codebase

| Khía cạnh kiến trúc | Hiện trạng Codebase Phase 01–08 | Kế hoạch hoàn thiện Phase 09 |
| :--- | :--- | :--- |
| **Bảo toàn bảng CRM** | `ShadowEvaluationService` (Phase 06) đã chứng minh `Δ CRM Tables = 0` qua 167 tests. | Kế thừa nguyên lý này: `SalesGuidanceService` tuyệt đối không thực hiện write operations lên CRM models. |
| **DTO Định nghĩa Khuyến nghị** | `sidecar/schemas/response.py` đã có `ActionProposalDTO` cho các đề xuất hành động. | Bổ sung `ProductFitDraftDTO` và `ProductFitItemDTO` trong `sidecar/schemas/sales.py` và `agent_runtime/dto/sales_guidance_dtos.py`. |
| **Ghi nhận Kiểm toán** | Bảng `AgentRun` và `OutboxEvent` đã sẵn sàng, tích hợp trong `agent_runtime/models/`. | Ghi nhận metadata của mỗi lượt sinh Product Fit vào `AgentRun.metadata` với schema chuẩn. |
| **Giao diện Người dùng** | `templates/admin/includes/ai_copilot_drawer.html` đang chứa dữ liệu tĩnh (mock score). | Thay thế bằng dynamic card hiển thị ProductFitDraftDTO dạng chỉ đọc, có nút mở modal xác nhận. |

---

## 7. Bảng Best Practices vs Anti-Patterns

| Tiêu chí | Best Practice (Chuẩn mực Phase 09) | Anti-Pattern (Lỗi cố hữu cần triệt tiêu) |
| :--- | :--- | :--- |
| **Lưu trữ dữ liệu gợi ý** | Sử dụng DTO bộ nhớ không trạng thái, chỉ lưu metadata vào `AgentRun` cho mục đích kiểm toán. | Tạo một bảng `DealRecommendation` rồi tự động insert record mỗi lần người dùng mở xem chi tiết Deal. |
| **Đột biến dữ liệu** | Đóng băng hoàn toàn các trường dữ liệu của Deal; mọi cập nhật bắt buộc qua nút hành động xác nhận của con người. | AI tự động sửa `Deal.amount` hoặc chuyển giai đoạn `Deal.stage` dựa trên "độ tin cậy cao của mô hình". |
| **Trách nhiệm giải trình** | Tách bạch rõ rệt giữa nhận định của AI (bản nháp) và quyết định của người dùng (áp dụng thực tế). | Trộn lẫn dữ liệu AI đề xuất vào thẳng ghi chú của Deal mà không có nhãn phân biệt nguồn gốc. |
| **Xử lý bất đồng bộ** | Phản hồi ngay kết quả phân tích DTO về client; không làm khóa (lock) bản ghi Deal trong cơ sở dữ liệu. | Dùng transaction khóa `SELECT FOR UPDATE` trên bảng Deal trong lúc chờ Sidecar LLM suy luận (gây nghẽn DB). |
