# Nghiên Cứu Khóa Hàng Bi Quan & Xử Lý Tranh Chấp Đồng Thời (Phase 10: Pessimistic Row-Locking & Concurrency Control)

> **Tài liệu tham chiếu chuẩn tắc (Canonical Technical Research Document)**  
> **Dự án:** Multi-AI Agent with CRM — Phase 10: Explainable Deal Proposals  
> **Thành phần:** High-Concurrency Integrity & Revision Token Architecture  
> **Trạng thái:** Đặc tả Kỹ thuật Chuẩn mực (Target Engineering Specification)

---

## 1. Bối Cảnh & Rủi Ro Xung Đột Dữ Liệu Đồng Thời (Concurrency Hazards)

Trong môi trường doanh nghiệp nhiều người dùng kết hợp với hệ thống AI tự động hóa:
1. **Tranh chấp kép giữa hai người phê duyệt (Dual-Approver Race Condition)**: Trưởng phòng (Chief) và Chủ sở hữu (Owner) có thể mở cùng một giao diện đề xuất Deal tại cùng một thời điểm và bấm nút "Approve" đồng thời.
2. **Tranh chấp giữa Người dùng và AI Agent (Human-vs-Agent Race)**: Nhân viên bán hàng đang thao tác chỉnh sửa Deal trên giao diện Django Admin trong khi AI Sidecar đang cố gắng áp dụng một đề xuất chuyển đổi stage thông qua Execution Ledger.
3. **Mất mát bản ghi cập nhật (Lost Update Anomaly)**: Thao tác ghi đè xảy ra mà không nhận biết được đối tượng đã bị thay đổi bởi giao dịch trước đó.

Để bảo vệ tính toàn vẹn 100% của cơ sở dữ liệu, Phase 10 triển khai mô hình lai: **Khóa hàng bi quan (Pessimistic Row-Locking)** kết hợp với **Mã kiểm soát sửa đổi lạc quan (Optimistic Revision Tokens)**.

> **INVAR-P10-05: Atomic Row-Level Isolation**  
> Mọi thao tác đọc-để-ghi (Read-Modify-Write) trên [`Deal`](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/crm/models/deal.py#L11) và [`ActionProposal`](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/agent_runtime/models/action_proposal.py#L11) bắt buộc phải được bọc trong một khối `transaction.atomic()` của Django kết hợp với câu lệnh SQL `SELECT ... FOR UPDATE` độc quyền.
>
> **INVAR-P10-06: Stale Revision Rejection (HTTP 409 Conflict)**  
> Nếu mã phiên bản dự kiến (`expected_revision`) được gửi từ Client/Sidecar không trùng khớp với mã phiên bản hiện tại (`current_revision`) đọc được dưới khóa hàng, giao dịch phải lập tức bị hủy bỏ (Rollback) và ném ngoại lệ [`StaleRevisionError`](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/crm/services/dto.py#L18) tương ứng với mã trạng thái HTTP 409 Conflict.
>
> **INVAR-P10-07: Zombie Claim Quarantine (Timeout > 300s -> NEEDS_ATTENTION)**  
> Nếu một đề xuất bị giữ khóa claim bởi một tác nhân quá 300 giây mà không hoàn tất chu trình thực thi (Zombie Claim do network timeout hoặc sập tiến trình), hệ thống **TUYỆT ĐỐI CẤM** việc tự động thử lại mù quáng (No blind retry). Thay vào đó, đề xuất phải được chuyển sang trạng thái cảnh báo `NEEDS_ATTENTION` để con người đối soát.

---

## 2. Cơ Chế Khóa Hàng `select_for_update()` Trong Django

Dựa trên Context7 tham chiếu `/django/django` (`docs/ref/models/querysets.md`):

```APIDOC
## select_for_update(nowait=False, skip_locked=False, of=(), no_key=False)
Returns a queryset that will lock rows until the end of the transaction,
generating a SELECT ... FOR UPDATE SQL statement on supported database backends.
```

### Cơ Chế Hoạt Động Trên PostgreSQL:
Khi thực thi câu lệnh:
```python
with transaction.atomic():
    deal = Deal.objects.select_for_update().get(id=deal_id)
```
1. PostgreSQL kích hoạt khóa độc quyền cấp hàng (`RowExclusiveLock` / `FOR UPDATE`).
2. Mọi giao dịch khác cố gắng đọc dòng này bằng `select_for_update()` hoặc sửa đổi dòng này bằng `UPDATE / DELETE` sẽ bị **chặn lại (Blocked)** cho đến khi giao dịch thứ nhất thực hiện `COMMIT` hoặc `ROLLBACK`.
3. Nhờ đó, các bước kiểm tra logic nghiệp vụ (Kiểm tra quyền, kiểm tra stage, kiểm tra hạn mức) hoàn toàn được bảo vệ khỏi hiện tượng Phantom Reads hoặc Dirty Writes.

---

## 3. Thuật Toán Sinh & Kiểm Chứng Revision Token (Microsecond Precision)

Hệ thống CRM sử dụng hàm băm phiên bản thời gian thực có độ chính xác đến microsecond:

```python
import hashlib
from datetime import datetime
from typing import Any
from django.utils.timezone import is_aware

def get_revision(instance: Any) -> str:
    """
    Tạo revision token xác định (deterministic) dựa trên dấu thời gian cập nhật.
    Sử dụng độ chính xác microsecond kết hợp ID để triệt tiêu đụng độ trong cùng giây.
    """
    # 1. Với ActionProposal có trường revision dạng số nguyên tăng dần
    if hasattr(instance, 'revision') and isinstance(instance.revision, int):
        return str(instance.revision)

    # 2. Với Deal, Request sử dụng update_date (DateTimeField microsecond)
    update_date = getattr(instance, 'update_date', None) or getattr(instance, 'created_at', None)
    if update_date is None:
        return hashlib.sha256(f"{instance.id}:genesis".encode()).hexdigest()[:16]

    # Chuẩn hóa ISO format với microsecond
    iso_ts = update_date.isoformat()
    raw_payload = f"{instance.__class__.__name__}:{instance.id}:{iso_ts}"
    return hashlib.sha256(raw_payload.encode()).hexdigest()[:16]
```

### Quy Trình Kiểm Thử & Chặn Đứng Xung Đột (Stale Revision Guard):

```mermaid
sequenceDiagram
    autonumber
    actor ClientA as Approver A (Tab 1)
    actor ClientB as Approver B (Tab 2)
    participant Django as Django Service
    participant DB as PostgreSQL

    Note over ClientA,ClientB: Cả hai cùng mở Proposal Rev 10 (Hash: abc123)
    
    ClientA->>Django: POST /approve (expected_rev: abc123)
    activate Django
    Django->>DB: BEGIN transaction.atomic()
    Django->>DB: SELECT * FROM ActionProposal FOR UPDATE
    Note over DB: Khóa dòng ActionProposal cho Client A
    
    ClientB->>Django: POST /approve (expected_rev: abc123)
    activate Django
    Django->>DB: SELECT * FROM ActionProposal FOR UPDATE
    Note over DB: Client B bị BLOCK, phải chờ Client A hoàn tất

    Django->>Django: Verify expected_rev (abc123 == abc123) -> HỢP LỆ
    Django->>DB: UPDATE ActionProposal SET revision = 11 (Hash: def456)
    Django->>DB: COMMIT transaction
    deactivate Django
    Django-->>ClientA: 200 OK (Proposal Updated)

    Note over DB: Giải phóng khóa cho Client B
    Django->>Django: Đọc Proposal dưới khóa (Hiện tại là def456)
    Django->>Django: Verify expected_rev (abc123 != def456) -> XUNG ĐỘT!
    Django->>DB: ROLLBACK transaction
    deactivate Django
    Django-->>ClientB: 409 Conflict (StaleRevisionError: Expected abc123, got def456)
```

---

## 4. Xử Lý Zombie Claim (> 300s) Và Cách Ly An Toàn (`NEEDS_ATTENTION`)

Một trong những bài học đắt giá từ các hệ thống phân tán là **Sự cố Claim Zombie**. Khi một Worker hoặc Người dùng nhận claim một đề xuất (`claimed_at = now()`), nhưng sau đó bị mất kết nối mạng hoặc trình duyệt bị đóng đột ngột:

```python
# Trích xuất từ agent_runtime/services/approval.py:253-272
now = timezone.now()
if proposal.claimed_by_id is not None and proposal.claimed_by_id != actor_ctx.user_id:
    if proposal.claimed_at is not None:
        claim_age_seconds = (now - proposal.claimed_at).total_seconds()
        if claim_age_seconds <= 300:
            raise AlreadyClaimed(
                f"Proposal {proposal.id} is actively claimed by user {proposal.claimed_by_id} "
                f"at {proposal.claimed_at} ({claim_age_seconds:.1f}s ago).",
                claimed_by=proposal.claimed_by_id,
            )
        # Quá 300s: Zombie Claim!
        logger.warning(
            "Zombie claim detected for proposal %s by user %s (age %.1fs > 300s). Re-claiming.",
            proposal.id,
            proposal.claimed_by_id,
            claim_age_seconds,
        )
```

### Nâng Cấp Quản Trị Cho Phase 10:
Trong các giao dịch Deal tài chính, việc tự động Re-claim âm thầm có thể dẫn đến nguy cơ xung đột nếu tiến trình cũ vẫn đang chạy dở dang ở một thread khác. Do đó, Phase 10 bổ sung cơ chế kiểm soát:
1. Nếu một claim vượt quá 300 giây và có dấu hiệu biến động dữ liệu chưa hoàn tất, hệ thống **chuyển trạng thái sang `NEEDS_ATTENTION`**:
   ```python
   proposal.status = ProposalStatus.NEEDS_ATTENTION
   proposal.reconciliation_note = (
       f"Zombie claim timeout: held by user {proposal.claimed_by_id} for {claim_age_seconds:.1f}s. "
       f"Quarantined to prevent blind execution race."
   )
   proposal.save(update_fields=['status', 'reconciliation_note'])
   ```
2. **Cấm Blind Retry**: Không cho phép background task tự động bấm retry mà không có sự xác nhận của quản trị viên (Human-in-the-Loop Triage).

---

## 5. Xử Lý Đồng Thời Tranh Chấp Phê Duyệt Kép (Concurrent Dual-Approval Handling)

Để đảm bảo quy trình Phê duyệt Kép không bao giờ bị deadlock hay ghi đè sai:
1. **Tuần tự hóa đơn điểm (Single-point Serialization)**: Cả hai luồng phê duyệt của Chief và Owner đều phải lấy khóa trên dòng `ActionProposal` cha trước khi thực hiện ghi vào bảng vệ tinh `ProposalApproval`.
2. **Thứ tự khóa nhất quán (Lock Ordering Invariant)**: Luôn khóa bảng cha (`ActionProposal`) trước, sau đó mới đến bảng đích ([`Deal`](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/crm/models/deal.py#L11)). Quy tắc này triệt tiêu hoàn toàn khả năng xảy ra **Deadlock (A khóa Deal chờ Proposal, B khóa Proposal chờ Deal)**.
3. **Idempotency Replay Guard**: Mọi request phê duyệt đều mang `idempotency_key`. Khi phát hiện request trùng lặp do client bấm đúp chuột (Double-click), hệ thống trả về kết quả đã cache mà không thực thi lại logic nghiệp vụ.

---

## 6. Context7 Citations & Tham Chiếu Kỹ Thuật

- **Django QuerySet API — select_for_update Options**:  
  [https://github.com/django/django/blob/main/docs/ref/models/querysets.md](https://github.com/django/django/blob/main/docs/ref/models/querysets.md)  
  *Trích dẫn: `select_for_update(nowait=False, skip_locked=False, of=(), no_key=False)` — Hỗ trợ tùy chọn `no_key=True` trên PostgreSQL để giảm cấp khóa ngoại khi không sửa khóa chính.*
- **Django Database Transactions & Concurrency**:  
  [https://github.com/django/django/blob/main/docs/topics/db/transactions.md](https://github.com/django/django/blob/main/docs/topics/db/transactions.md)  
  *Trích dẫn: Kiểm soát cô lập giao dịch `transaction.atomic()` với mức độ cô lập Read Committed / Serializable.*
- **PostgreSQL 16 Explicit Locking Documentation**:  
  *Trích dẫn: Khóa dòng `SELECT ... FOR UPDATE` bảo vệ dữ liệu chống lại Write Skew và Lost Updates.*
