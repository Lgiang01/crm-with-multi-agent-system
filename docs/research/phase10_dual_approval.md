# Nghiên Cứu Mẫu Thiết Kế Phê Duyệt Kép Doanh Nghiệp (Phase 10: Enterprise Dual-Approval Patterns)

> **Tài liệu tham chiếu chuẩn tắc (Canonical Technical Research Document)**  
> **Dự án:** Multi-AI Agent with CRM — Phase 10: Explainable Deal Proposals  
> **Thành phần:** Dual-Party Governance & Separation of Duties Architecture  
> **Trạng thái:** Đặc tả Kỹ thuật Chuẩn mực (Target Engineering Specification)

---

## 1. Bối Cảnh & Bất Biến Quản Trị (Core Governance Invariants)

Trong quản trị quan hệ khách hàng B2B (Enterprise CRM), các giao dịch Deal mang giá trị lớn, tác động trực tiếp đến dòng tiền, ghi nhận doanh thu và chuyển dịch trạng thái pháp lý. Khi các AI Agent (Agent 3 - Operations, Agent 4 - Sales Intelligence) đề xuất các biến động lớn trên Deal (như chuyển giai đoạn thành công, đóng Deal, điều chỉnh hạn mức), việc phê duyệt đơn phương bởi một cá nhân (Single-approver) tiềm ẩn rủi ro thông đồng (collusion), gian lận hoa hồng hoặc xung đột lợi ích.

Phase 10 thiết lập cơ chế **Phê duyệt kép (Dual-Approval / Four-Eyes Principle / Maker-Checker)** với các bất biến nền tảng:

> **INVAR-P10-01: Identity Separation (Nguyên Tắc Bốn Mắt & Phân Tách Danh Tính)**  
> 1. Mọi đề xuất biến động Deal có mức rủi ro cao (`RiskTier.HIGH` hoặc `RiskTier.CRITICAL`) bắt buộc phải được chấp thuận độc lập bởi **hai tác nhân có thẩm quyền riêng biệt**:
>    - **Trưởng bộ phận (Chief)**: Đại diện cho thẩm quyền quản lý phòng ban, kiểm soát quota và tuân thủ chính sách công ty.
>    - **Chủ sở hữu Deal (Owner)**: Nhân viên phụ trách trực tiếp Deal, nắm rõ hồ sơ khách hàng và chịu trách nhiệm pháp lý/hoa hồng.
> 2. **Chống tự phê duyệt hai lần (Anti Self-Approval)**: Dù một cá nhân sở hữu đồng thời cả hai vai trò (ví dụ: Chief tự tạo và phụ trách Deal đó, hoặc Superuser/Admin có toàn quyền hệ thống), cùng một `user_id` tuyệt đối **KHÔNG ĐƯỢC PHÉP** phê duyệt cả hai vị trí `CHIEF` và `OWNER` trên cùng một [`ActionProposal`](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/agent_runtime/models/action_proposal.py#L11-L45). Trường hợp này bắt buộc phải có sự tham gia của một Chief/Admin độc lập thứ hai hoặc một đồng nghiệp được ủy quyền.
>
> **INVAR-P10-02: Fast-Fail on Rejection (Một Lời Từ Chối Hủy Toàn Bộ)**  
> Quy tắc phê duyệt kép hoạt động theo logic hội đồng đồng thuận tuyệt đối:
> $$\text{Verdict} = \text{Approval}_{\text{Chief}} \land \text{Approval}_{\text{Owner}}$$
> Chỉ cần **một trong hai bên từ chối** (`REJECTED`), toàn bộ đề xuất lập tức chấm dứt hiệu lực, chuyển sang trạng thái cuối `REJECTED`, khóa hoàn toàn khả năng thực thi và hủy bỏ mọi phê duyệt một phần trước đó.

---

## 2. Máy Trạng Thái Hữu Hạn (Dual-Approval Finite State Machine)

Dựa trên Context7 tham chiếu `/django-commons/django-fsm-2` và `/django/django`:

```mermaid
stateDiagram-v2
    [*] --> WAITING_HUMAN: Đề xuất Deal tạo bởi AI Sidecar
    
    state WAITING_HUMAN {
        [*] --> PendingBoth: Chưa có bên nào phê duyệt
    }

    WAITING_HUMAN --> PARTIALLY_APPROVED: Bên 1 phê duyệt (Chief hoặc Owner)
    WAITING_HUMAN --> REJECTED: Bất kỳ bên nào từ chối (Kèm lý do)

    state PARTIALLY_APPROVED {
        [*] --> AwaitingSecondParty: Đã ghi nhận 1 chữ ký hợp lệ
    }

    PARTIALLY_APPROVED --> APPROVED: Bên 2 phê duyệt (Bắt buộc khác user_id với Bên 1)
    PARTIALLY_APPROVED --> REJECTED: Bên 2 từ chối (Fast-Fail)
    PARTIALLY_APPROVED --> CANCELLED: Đề xuất hết hạn (> 24h) hoặc bị thu hồi

    APPROVED --> EXECUTING: Bàn giao sang Execution Ledger
    EXECUTING --> EXECUTED: Thực thi Domain Service thành công
    EXECUTING --> NEEDS_ATTENTION: Lỗi kỹ thuật hoặc tranh chấp dữ liệu

    REJECTED --> [*]: Đóng đề xuất (Ghi nhận Audit Trail)
    EXECUTED --> [*]: Hoàn tất vòng đời đề xuất
```

### Bảng Ma Trận Chuyển Dịch Trạng Thái (FSM Transition Matrix)

| Trạng thái hiện tại | Sự kiện kích hoạt | Tác nhân thực hiện | Điều kiện biên (Guards) | Trạng thái đích | Hệ quả phụ (Side Effects) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `WAITING_HUMAN` | `CHIEF_APPROVE` | User có quyền Chief trong phòng ban | Chưa có chữ ký nào | `PARTIALLY_APPROVED` | Ghi bản ghi `ProposalApproval(role='CHIEF')` |
| `WAITING_HUMAN` | `OWNER_APPROVE` | User là Owner của Deal mục tiêu | Chưa có chữ ký nào | `PARTIALLY_APPROVED` | Ghi bản ghi `ProposalApproval(role='OWNER')` |
| `WAITING_HUMAN` | `REJECT` | Chief hoặc Owner | Nhập `rejection_reason` | `REJECTED` | `resolved_at = now()`, phát sự kiện hủy |
| `PARTIALLY_APPROVED` | `OWNER_APPROVE` | User là Owner của Deal | Đã có chữ ký `CHIEF`; `user_id != chief_id` | `APPROVED` | Ghi bản ghi `ProposalApproval(role='OWNER')`, sẵn sàng chạy Ledger |
| `PARTIALLY_APPROVED` | `CHIEF_APPROVE` | User có quyền Chief | Đã có chữ ký `OWNER`; `user_id != owner_id` | `APPROVED` | Ghi bản ghi `ProposalApproval(role='CHIEF')`, sẵn sàng chạy Ledger |
| `PARTIALLY_APPROVED` | `REJECT` | Bên còn lại từ chối | Nhập `rejection_reason` | `REJECTED` | Hủy toàn bộ hiệu lực, thông báo cho bên đã ký trước |
| `PARTIALLY_APPROVED` | `TIMEOUT` | System Cron Job | Thời gian chờ > 24 giờ | `EXPIRED` | Giải phóng lock tài nguyên |

---

## 3. Thiết Kế Cơ Sở Dữ Liệu & Ràng Buộc Toàn Vẹn (Data Modeling)

Mô hình hiện tại của [`ActionProposal`](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/agent_runtime/models/action_proposal.py#L85-L95) chỉ có một trường đơn `approved_by`. Để hỗ trợ Dual-Approval mà không phá vỡ tính tương thích ngược, kiến trúc bổ sung bảng vệ tinh quan hệ 1-N: `ProposalApproval` và mở rộng `ProposalStatus.PARTIALLY_APPROVED`.

### Mô Hình Thực Thể Django (Target Implementation)

```python
from django.db import models
from django.conf import settings
from django.utils.translation import gettext_lazy as _
from agent_runtime.models.action_proposal import ActionProposal

class ApprovalRole(models.TextChoices):
    CHIEF = 'CHIEF', _('Department Chief')
    OWNER = 'OWNER', _('Deal Owner')
    ADMIN = 'ADMIN', _('System Superoperator')

class ApprovalDecision(models.TextChoices):
    APPROVED = 'APPROVED', _('Approved')
    REJECTED = 'REJECTED', _('Rejected')

class ProposalApproval(models.Model):
    """
    Bản ghi chữ ký số / quyết định phê duyệt riêng lẻ của từng vai trò trong quy trình Dual-Approval.
    Tuân thủ Context7 Django UniqueConstraint specification.
    """
    id = models.BigAutoField(primary_key=True)
    proposal = models.ForeignKey(
        ActionProposal,
        on_delete=models.CASCADE,
        related_name='approval_records',
        verbose_name=_('Action Proposal')
    )
    approver = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='deal_approvals',
        verbose_name=_('Approver User')
    )
    role = models.CharField(
        max_length=20,
        choices=ApprovalRole.choices,
        verbose_name=_('Approval Role')
    )
    decision = models.CharField(
        max_length=20,
        choices=ApprovalDecision.choices,
        verbose_name=_('Decision')
    )
    comments = models.TextField(
        blank=True,
        default='',
        verbose_name=_('Reviewer Comments')
    )
    snapshot_revision = models.PositiveIntegerField(
        verbose_name=_('Proposal Revision at Approval Time')
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        db_index=True,
        verbose_name=_('Timestamp')
    )
    ip_address = models.GenericIPAddressField(
        null=True,
        blank=True,
        verbose_name=_('Client IP Address')
    )
    user_agent = models.CharField(
        max_length=255,
        blank=True,
        default='',
        verbose_name=_('User Agent')
    )

    class Meta:
        verbose_name = _('Proposal Approval Record')
        verbose_name_plural = _('Proposal Approval Records')
        indexes = [
            models.Index(fields=['proposal', 'role', 'decision'], name='idx_prop_role_dec'),
            models.Index(fields=['approver', 'created_at'], name='idx_approver_created'),
        ]
        constraints = [
            # 1. Mỗi proposal chỉ được có duy nhất 1 bản ghi phê duyệt cho mỗi vai trò (ROLE)
            models.UniqueConstraint(
                fields=['proposal', 'role'],
                name='uq_proposal_approval_role'
            ),
            # 2. Mỗi user chỉ được xuất hiện tối đa 1 lần trên 1 proposal (Chống self-approval cả 2 vai trò)
            models.UniqueConstraint(
                fields=['proposal', 'approver'],
                name='uq_proposal_approver_identity'
            ),
        ]

    def __str__(self):
        return f"{self.proposal_id} - {self.role}: {self.decision} by {self.approver_id}"
```

---

## 4. Thuật Toán Xử Lý Dưới Khóa Hàng (Atomic Dual-Approval Workflow)

Khi một tác nhân gửi yêu cầu phê duyệt qua endpoint [`/api/v1/governance/proposals/<uuid>/approve`](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/agent_runtime/api/urls.py#L81), quy trình được thực thi theo các bước chặt chẽ:

```mermaid
sequenceDiagram
    autonumber
    actor Approver as User (Chief / Owner)
    participant API as Governance API View
    participant Service as ApprovalService
    participant DB as PostgreSQL (select_for_update)
    participant Ledger as Execution Ledger

    Approver->>API: POST /approve (role, expected_revision, comments)
    API->>Service: approve_dual_party(proposal_id, actor, role, revision)
    
    activate Service
    Service->>DB: BEGIN transaction.atomic()
    Service->>DB: SELECT * FROM ActionProposal FOR UPDATE
    
    alt Status không thuộc [WAITING_HUMAN, PARTIALLY_APPROVED]
        Service-->>API: 400 Bad Request (ProposalNotClaimable)
    end

    alt Revision mismatch
        Service-->>API: 409 Conflict (StaleRevisionError)
    end

    Service->>DB: SELECT * FROM ProposalApproval WHERE proposal_id = proposal.id
    
    alt Approver trùng lặp với người đã ký trước (Self-approval)
        Service-->>API: 403 Forbidden (INVAR-P10-01: Identity Separation Violated)
    end

    alt Vai trò (Role) đã được ký duyệt trước đó
        Service-->>API: 409 Conflict (RoleAlreadyApprovedError)
    end

    Service->>DB: INSERT INTO ProposalApproval (proposal, approver, role, decision, revision)
    
    alt Chưa đủ 2 chữ ký hợp lệ
        Service->>DB: UPDATE ActionProposal SET status = 'PARTIALLY_APPROVED', revision = revision + 1
        Service->>DB: COMMIT transaction
        Service-->>Approver: 200 OK (State: PARTIALLY_APPROVED, Waiting for counter-party)
    else Đã đủ 2 chữ ký hợp lệ (Chief + Owner)
        Service->>DB: UPDATE ActionProposal SET status = 'APPROVED', revision = revision + 1, claimed_by = actor
        Service->>Ledger: claim_and_execute(proposal_id)
        Ledger->>DB: UPDATE Deal (update_deal_stage / close_deal)
        Service->>DB: COMMIT transaction
        Service-->>Approver: 200 OK (State: APPROVED -> EXECUTED)
    end
    deactivate Service
```

### Triển Khai Kiểm Tra Quyền Hạn Nghiệp Vụ (Code Pattern)

```python
def validate_dual_approval_preconditions(
    proposal: ActionProposal,
    actor_ctx: ActorContext,
    target_role: ApprovalRole,
    deal: Deal
) -> None:
    """
    Xác minh thẩm quyền phê duyệt phân tầng.
    """
    # 1. Xác minh quyền theo vai trò cụ thể
    if target_role == ApprovalRole.CHIEF:
        if not (actor_ctx.is_chief or actor_ctx.is_superuser):
            raise InsufficientPermission("Actor does not have Chief privileges.")
        if not actor_ctx.is_superuser and actor_ctx.department_id != deal.department_id:
            raise CrossDepartmentAccess(
                f"Chief of department {actor_ctx.department_id} cannot approve deal for department {deal.department_id}."
            )
    elif target_role == ApprovalRole.OWNER:
        if not (actor_ctx.user_id == deal.owner_id or actor_ctx.is_superuser):
            raise InsufficientPermission(f"Actor {actor_ctx.user_id} is not the owner of Deal {deal.id}.")
    else:
        raise ValueError(f"Unsupported approval role: {target_role}")

    # 2. Ngăn chặn tự phê duyệt 2 vai trò (INVAR-P10-01)
    existing_approvals = proposal.approval_records.all()
    for existing in existing_approvals:
        if existing.approver_id == actor_ctx.user_id:
            raise InvariantViolationError(
                f"INVAR-P10-01: User {actor_ctx.user_id} has already signed as {existing.role}. "
                f"A second independent approver is strictly required."
            )
```

---

## 5. Nhật Ký Kiểm Toán Bất Biến (Audit Trail Integration)

Mọi biến động trong vòng đời Dual-Approval được gắn chặt với hệ thống sổ cái:
1. **Bản ghi bất biến trong Database**: `ProposalApproval` không bao giờ bị `UPDATE` hay `DELETE` trong luồng thông thường; mọi thay đổi đều được ghi thêm dòng mới (`Append-only`).
2. **Workflow Text của Deal**: Khi hoàn tất phê duyệt hoặc bị từ chối, Deal gọi phương thức `deal.add_to_workflow(...)`:
   ```python
   deal.add_to_workflow(
       f"AI Proposal {proposal.id} ({proposal.action_key}) DUAL-APPROVED by "
       f"Chief {chief_user.username} and Owner {owner_user.username}."
   )
   ```
3. **Outbox Event**: Phát sự kiện `deal.proposal.dual_approved` hoặc `deal.proposal.rejected` sang hàng đợi Kafka/EventBus để thông báo cho các bên liên quan và kích hoạt Sidecar resume.

---

## 6. Context7 Citations & Tham Chiếu Thư Viện

- **Django Models Constraints & Validation**:  
  [https://github.com/django/django/blob/main/docs/ref/models/constraints.md](https://github.com/django/django/blob/main/docs/ref/models/constraints.md)  
  *Trích dẫn: `UniqueConstraint(*expressions, fields=(), name, condition=None)` — Bảo đảm tính duy nhất tại tầng hệ quản trị CSDL PostgreSQL, ngăn chặn race condition triệt để.*
- **Django QuerySet Row-Level Locking (`select_for_update`)**:  
  [https://github.com/django/django/blob/main/docs/ref/models/querysets.md](https://github.com/django/django/blob/main/docs/ref/models/querysets.md)  
  *Trích dẫn: `select_for_update(nowait=False, skip_locked=False)` — Cơ chế khóa độc quyền trên từng dòng bản ghi trong khối `transaction.atomic()`.*
- **Django FSM-2 Finite State Machine**:  
  [https://github.com/django-commons/django-fsm-2/blob/main/README.md](https://github.com/django-commons/django-fsm-2/blob/main/README.md)  
  *Trích dẫn: `@fsm.transition(field=state, source=..., target=..., conditions=[...], permission=...)` — Mẫu hình kiểm soát chuyển dịch trạng thái có điều kiện.*
