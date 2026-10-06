# Nghiên Cứu Mẫu Phân Loại Giai Đoạn Thẩm Quyền Phía Máy Chủ (Phase 10: Server-Side Authoritative Stage Classification)

> **Tài liệu tham chiếu chuẩn tắc (Canonical Technical Research Document)**  
> **Dự án:** Multi-AI Agent with CRM — Phase 10: Explainable Deal Proposals  
> **Thành phần:** Authoritative Stage Domain Logic & Governance Gating  
> **Trạng thái:** Đặc tả Kỹ thuật Chuẩn mực (Target Engineering Specification)

---

## 1. Bối Cảnh & Rủi Ro Tự Phân Loại Phía Client / Sidecar

Trong các hệ thống phân tán kết hợp AI Agent (Sidecar LLM) và giao diện người dùng phong phú (Rich UI), một lỗ hổng kiến trúc nghiêm trọng thường gặp là **Tin tưởng dữ liệu phân loại từ phía Client hoặc Sidecar (Client/Sidecar Self-Classification Vulnerability)**. 

Nếu hệ thống backend cho phép Client hoặc AI Agent gửi kèm các trường như:
```json
{
  "deal_id": 105,
  "target_stage_id": 4,
  "is_success_stage": false,      // LỖ HỔNG: Sidecar/Client tự khai báo là stage bình thường
  "requires_chief_approval": false // LỖ HỔNG: Tự lách qua cổng kiểm soát rủi ro
}
```
Kẻ tấn công hoặc một agent suy luận sai có thể đánh lừa quy trình kiểm soát chính sách (Policy Engine), biến một bước nhảy vào giai đoạn Thắng (`success_stage`) thành một bước cập nhật thông thường (`ordinary`), từ đó né tránh cơ chế Phê duyệt Kép (Dual-Approval) và tự động ghi nhận doanh thu sai lệch.

Phase 10 thiết lập nguyên tắc bất biến:

> **INVAR-P10-03: Server-Side Authoritative Classification (Thẩm Quyền Tuyệt Đối Phía Máy Chủ)**  
> 1. Mọi phân loại về tính chất của giai đoạn ([`Stage`](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/crm/models/others.py#L37-L60)) **BẮT BUỘC** được thực hiện 100% bằng logic thẩm định phía máy chủ (Server-side deterministic lookup) tại Django Backend dựa trên bản ghi thực tế trong cơ sở dữ liệu PostgreSQL.
> 2. **Triệt tiêu tự phân loại (Reject Client/Sidecar Classification)**: Backend chỉ chấp nhận mã định danh `target_stage_id` trong payload. Mọi thuộc tính phân loại do Client hoặc Sidecar gửi lên bị coi là không có giá trị và bị loại bỏ ngay tại tầng Serialization/DTO.
> 3. **DEAL-04: Target Stage Department Match**: Giai đoạn đích `target_stage_id` bắt buộc phải thuộc cùng phòng ban (`department_id`) với Deal đang xử lý. Mọi nỗ lực chuyển stage xuyên phòng ban bị từ chối với lỗi [`InvariantViolationError`](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/crm/services/dto.py#L16).

---

## 2. Phân Loại Ba Tầng Giai Đoạn (Stage Typology & Risk Tiers)

Mô hình dữ liệu CRM hiện tại chia cấu trúc giai đoạn bán hàng thành 3 nhóm ngữ nghĩa:

```mermaid
classDiagram
    class StageBase {
        +String name
        +Boolean default
        +Boolean in_progress
        +Boolean done
        +SmallInteger index_number
    }
    class Stage {
        +Boolean second_default
        +Boolean success_stage
        +Boolean conditional_success_stage
        +Boolean goods_shipped
    }
    StageBase <|-- Stage
```

### Đặc Tả Chi Tiết 3 Nhóm Giai Đoạn:

1. **Giai đoạn Thông thường (`ORDINARY_STAGE`)**:
   - *Đặc điểm*: `success_stage = False` và `conditional_success_stage = False`.
   - *Ý nghĩa nghiệp vụ*: Các bước đàm phán, khảo sát nhu cầu, gửi báo giá, demo sản phẩm.
   - *Tác động dữ liệu*: Deal giữ nguyên trạng thái `active = True`, không ghi nhận `win_closing_date`.
   - *Chính sách Agent*: Agent 3 và Agent 4 được phép đề xuất thay đổi stage (`action_key = "crm.update_deal_stage"`).
   - *Cơ chế phê duyệt*: Phê duyệt đơn (Single Approval) bởi Deal Owner hoặc Trưởng phòng.

2. **Giai đoạn Thành công Tuyệt đối (`SUCCESS_STAGE`)**:
   - *Đặc điểm*: `success_stage = True`.
   - *Ý nghĩa nghiệp vụ*: Deal đã chốt đơn thành công hoàn toàn (Won Deal), hợp đồng đã ký kết.
   - *Tác động dữ liệu*: Deal chuyển `active = False`, cập nhật mốc thời gian `win_closing_date = now()`.
   - *Chính sách Agent*: **CẤM HOÀN TOÀN** Agent tự động thực thi. Bắt buộc tạo `ActionProposal` có `RiskTier.CRITICAL`.
   - *Cơ chế phê duyệt*: **BẮT BUỘC PHÊ DUYỆT KÉP (Dual-Approval: Chief + Owner)**.

3. **Giai đoạn Thành công Có Điều kiện (`CONDITIONAL_SUCCESS_STAGE`)**:
   - *Đặc điểm*: `conditional_success_stage = True` (và `success_stage = False`).
   - *Ý nghĩa nghiệp vụ*: Khách hàng đã chấp thuận mua nhưng kèm điều kiện ràng buộc (ví dụ: cọc đợt 1, thanh toán 30%, hoặc giao hàng dùng thử trước khi thanh toán nốt).
   - *Tác động dữ liệu*: Deal chuyển `active = False`, cập nhật mốc thời gian `win_closing_date = now()` (theo logic chuẩn tại [`crm/services/deals.py:85-87`](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/crm/services/deals.py#L85-L87)).
   - *Chính sách Quản trị Governance*: **ĐƯỢC ĐỐI XỬ TƯƠNG ĐƯƠNG SUCCESS_STAGE**.

---

## 3. Nguyên Tắc Bình Đẳng Quản Trị: Conditional Success == Success Stage

Một phát hiện quan trọng trong kiểm toán an toàn hệ thống:
Nhiều nhóm phát triển coi `conditional_success_stage` là giai đoạn trung gian không kết thúc, dẫn đến việc hạ thấp mức độ kiểm soát rủi ro. Tuy nhiên, trong mã nguồn thực tế tại [`crm/services/deals.py:85`](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/crm/services/deals.py#L85):

```python
# Enforce DEAL-01: Entering success_stage NEVER automatically creates Payment,
# and NEVER alters payment statuses.
if target_stage.success_stage or getattr(target_stage, 'conditional_success_stage', False):
    deal.win_closing_date = get_now()
    deal.active = False
```

Điều này chứng minh:
> **INVAR-P10-04: Governance Equivalence of Conditional Success**  
> Việc đưa Deal vào `conditional_success_stage` kích hoạt chính xác các biến động trọng yếu như `success_stage`:
> 1. Thiết lập `win_closing_date` (ghi nhận thắng về mặt thương mại).
> 2. Đưa `deal.active = False` (ngắt Deal khỏi luồng bán hàng chủ động, chuyển sang fulfillment).
> 
> Do đó, **về mặt chính sách quản trị (Policy Engine)**:
> $$\text{PolicyVerdict}(\text{conditional\_success\_stage}) \equiv \text{PolicyVerdict}(\text{success\_stage})$$
> Bắt buộc phải kích hoạt `RiskTier.CRITICAL` và quy trình **Phê Duyệt Kép (Dual-Approval)**. Tuyệt đối không cho phép AI Sidecar tự ý nhảy vào giai đoạn này.

---

## 4. Kiến Trúc Hàm Thẩm Định Phân Loại Phía Máy Chủ (Authoritative Classifier)

Thay vì rải rác các câu lệnh `if/else`, hệ thống triển khai một hàm chuẩn hóa tập trung:

```python
from dataclasses import dataclass
from enum import Enum
from typing import Optional
from crm.models import Deal, Stage
from crm.services.dto import InvariantViolationError, EntityNotFoundError

class StageGovernanceType(str, Enum):
    ORDINARY = "ORDINARY"
    SUCCESS = "SUCCESS"
    CONDITIONAL_SUCCESS = "CONDITIONAL_SUCCESS"

@dataclass(frozen=True)
class StageClassificationResult:
    stage_id: int
    stage_name: str
    department_id: int
    governance_type: StageGovernanceType
    is_terminal_win: bool
    requires_dual_approval: bool
    risk_tier: str

def classify_stage_authoritative(deal: Deal, target_stage_id: int) -> StageClassificationResult:
    """
    Hàm phân loại thẩm quyền phía máy chủ.
    Tra cứu trực tiếp từ DB dưới sự bảo vệ của Transaction/Lock,
    áp đặt DEAL-04 và các bất biến quản trị Phase 10.
    """
    try:
        stage = Stage.objects.get(id=target_stage_id)
    except Stage.DoesNotExist:
        raise EntityNotFoundError(f"Target Stage {target_stage_id} does not exist.")

    # 1. Ràng buộc DEAL-04: Target stage phải cùng phòng ban với Deal
    if stage.department_id != deal.department_id:
        raise InvariantViolationError(
            f"DEAL-04: Target stage {stage.id} (department={stage.department_id}) "
            f"does not belong to Deal department {deal.department_id}."
        )

    # 2. Phân loại theo logic thẩm quyền DB
    if stage.success_stage:
        gov_type = StageGovernanceType.SUCCESS
        is_terminal = True
        dual_approval = True
        risk = "CRITICAL"
    elif stage.conditional_success_stage:
        gov_type = StageGovernanceType.CONDITIONAL_SUCCESS
        is_terminal = True
        dual_approval = True
        risk = "CRITICAL"
    else:
        gov_type = StageGovernanceType.ORDINARY
        is_terminal = False
        dual_approval = False
        risk = "HIGH" if deal.amount and deal.amount > 50000 else "MEDIUM"

    return StageClassificationResult(
        stage_id=stage.id,
        stage_name=stage.name,
        department_id=stage.department_id,
        governance_type=gov_type,
        is_terminal_win=is_terminal,
        requires_dual_approval=dual_approval,
        risk_tier=risk,
    )
```

---

## 5. Ràng Buộc Chuyển Giai Đoạn Hợp Lệ (Transition Graph Validation)

Bên cạnh `DEAL-04`, để ngăn ngừa tình trạng Deal bị nhảy cóc qua các giai đoạn phi logic (ví dụ từ bước tiếp cận ban đầu nhảy thẳng sang giao hàng mà chưa báo giá), đồ thị chuyển dịch giai đoạn tuân theo chỉ số `index_number`:

```mermaid
flowchart LR
    S1[Lead Inflow<br/>index: 10] --> S2[Discovery & Scoping<br/>index: 20]
    S2 --> S3[Proposal & Quote<br/>index: 30]
    S3 --> S4[Negotiation<br/>index: 40]
    S4 --> S5[Conditional Success<br/>index: 50]
    S4 --> S6[Success Stage<br/>index: 60]
    S4 --> S7[Lost Closing<br/>ClosingReason]

    classDef ordinary fill:#e2e8f0,stroke:#64748b,color:#0f172a
    classDef conditional fill:#fef3c7,stroke:#d97706,color:#78350f
    classDef success fill:#dcfce7,stroke:#16a34a,color:#14532d
    classDef lost fill:#fee2e2,stroke:#dc2626,color:#7f1d1d

    class S1,S2,S3,S4 ordinary;
    class S5 conditional;
    class S6 success;
    class S7 lost;
```

### Quy Tắc Chuyển Dịch Giai Đoạn (Transition Rules):
1. **Tiến trình tuyến tính (Forward Linear Progress)**: Cho phép chuyển sang giai đoạn có `index_number` lớn hơn trong cùng phòng ban.
2. **Lùi bước có giải trình (Backward Revision)**: Khi chuyển về giai đoạn trước (`target_index < current_index`), payload đề xuất bắt buộc phải chứa `reason` không được để trống (theo [`crm/services/deals.py:80`](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/crm/services/deals.py#L80)).
3. **Đóng Deal (Terminal Closing)**: Khi đóng Deal Thắng hoặc Thua, bắt buộc phải cung cấp `closing_reason_id` hợp lệ và cập nhật `closing_date = get_today()`.

---

## 6. Context7 Citations & Tham Chiếu Kỹ Thuật

- **Django Model Validation & Clean Lifecycle**:  
  [https://github.com/django/django/blob/main/docs/ref/models/instances.md](https://github.com/django/django/blob/main/docs/ref/models/instances.md)  
  *Trích dẫn: `Model.full_clean()` và `Model.clean()` — Ép buộc validation phía máy chủ trước khi lưu vào cơ sở dữ liệu.*
- **Django Conditional Constraints & Query Expressions**:  
  [https://github.com/django/django/blob/main/docs/ref/models/constraints.md](https://github.com/django/django/blob/main/docs/ref/models/constraints.md)  
  *Trích dẫn: `CheckConstraint(condition=Q(...), name=...)` — Cưỡng chế tính toàn vẹn trạng thái tại tầng database.*
- **Context7 Python Pydantic Architecture**:  
  [https://github.com/pydantic/pydantic/blob/main/docs/concepts/models.md](https://github.com/pydantic/pydantic/blob/main/docs/concepts/models.md)  
  *Trích dẫn: Bóc tách ranh giới DTO bất biến (`frozen=True`) đảm bảo tính xác định (deterministic) khi trao đổi giữa Sidecar và Django Control Plane.*
