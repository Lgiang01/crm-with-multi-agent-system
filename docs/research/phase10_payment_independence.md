# Nghiên Cứu Mẫu Thiết Kế Độc Lập Thanh Toán Trong CRM (Phase 10: Payment Independence Architecture)

> **Tài liệu tham chiếu chuẩn tắc (Canonical Technical Research Document)**  
> **Dự án:** Multi-AI Agent with CRM — Phase 10: Explainable Deal Proposals  
> **Thành phần:** Financial Domain Decoupling & Invariant Preservation  
> **Trạng thái:** Đặc tả Kỹ thuật Chuẩn mực (Target Engineering Specification)

---

## 1. Bối Cảnh & Sự Cố Nhầm Lẫn Giữa Bán Hàng Và Dòng Tiền

Trong kiến trúc CRM truyền thống hoặc các hệ thống bị thiết kế chắp vá, các nhà phát triển thường mắc phải sai lầm chết người: **Đồng nhất việc thắng bán hàng (Won Deal) với việc nhận tiền (Cash Collection)**. 

### Hai Miền Nghiệp Vụ Riêng Biệt (Decoupled Bounded Contexts):
- **Cột mốc thương mại (Commercial Milestone)**: Nhân viên bán hàng chốt xong hợp đồng, khách hàng đồng ý mua → Deal chuyển sang giai đoạn Won (`win_closing_date = now()`). Đây là sự kiện thuộc miền **Sales Execution**.
- **Giao dịch tài chính (Financial Settlement)**: Tiền thực tế chảy vào tài khoản ngân hàng của doanh nghiệp, có sao kê kế toán, có hóa đơn GTGT đối chiếu → Bản ghi [`Payment`](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/crm/models/payment.py#L90-L136) được kế toán xác nhận với trạng thái `RECEIVED` (`status = 'r'`). Đây là sự kiện thuộc miền **Treasury / Accounting**.

Nếu hệ thống CRM tự động sinh ra một bản ghi `Payment(status='r')` ngay khi Deal bước vào giai đoạn thành công:
1. **Lạm phát doanh thu ảo (Phantom Revenue)**: Báo cáo tài chính ghi nhận đã thu tiền trong khi khách hàng chưa chuyển một đồng nào (có thể thanh toán công nợ sau 30-90 ngày).
2. **Sai lệch tỷ giá hối đoái**: Tự động sinh `Payment.RECEIVED` sẽ kích hoạt hàm `Rate` cập nhật tỷ giá tự động tại thời điểm đóng Deal thay vì thời điểm tiền thực tế về tài khoản.
3. **Mất khả năng đối soát**: Khi khách hàng bùng nợ hoặc hủy hợp đồng sau khi ký, dữ liệu kế toán bị xáo trộn nghiêm trọng.

Phase 10 thiết lập 2 bất biến tài chính bất di bất dịch:

> **DEAL-01: Success Stage Never Auto-Creates Payment**  
> Khi một Deal được chuyển sang [`success_stage`](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/crm/models/others.py#L45) hoặc `conditional_success_stage`, hệ thống:
> - **TUYỆT ĐỐI KHÔNG** tự động tạo bất kỳ bản ghi [`Payment`](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/crm/models/payment.py#L90) nào.
> - **TUYỆT ĐỐI KHÔNG** tự ý thay đổi trạng thái của các bản ghi `Payment` hiện có sang `RECEIVED` (`status = 'r'`).
>
> **DEAL-02: Failure Close Preserves Received Payments, Liquidates Scheduled**  
> Khi một Deal bị đóng Thất bại (Lost Closing với `closing_reason.success_reason = False`):
> - **BẢO TỒN 100%** các khoản tiền thực tế đã thu (`status = 'r'` - RECEIVED), tuyệt đối không được xóa hay sửa đổi, vì doanh nghiệp thực sự đã nhận số tiền này (ví dụ: tiền cọc không hoàn lại).
> - **THANH LÝ TRIỆT ĐỂ (Liquidate/Purge)** tất cả các khoản thanh toán dự kiến chưa thu thuộc các trạng thái:
>   - `'g'` (`GUARANTEED` - Cam kết)
>   - `'h'` (`HIGH_PROBABILITY` - Xác suất cao)
>   - `'l'` (`LOW_PROBABILITY` - Xác suất thấp)
> 
> Biểu thức toán học đảm bảo tính bất biến:
> $$\text{Payment}_{\text{preserved}} = \{p \in \text{Payments}(\text{deal}) \mid p.\text{status} = 'r'\}$$
> $$\text{Payment}_{\text{purged}} = \{p \in \text{Payments}(\text{deal}) \mid p.\text{status} \in \{'g', 'h', 'l'\}\}$$

---

## 2. Kiến Trúc Domain Service Độc Lập Cho Thanh Toán

Thanh toán là một **Bounded Context độc lập**. Các thao tác liên quan đến tiền bạc phải đi qua `PaymentDomainService` riêng biệt với phân quyền tài chính, không phải là một nhánh rẽ phụ trong [`update_deal_stage`](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/crm/services/deals.py#L26).

```mermaid
flowchart TD
    subgraph Sales Domain Service [Miền Bán Hàng - crm/services/deals.py]
        A[Yêu Cầu Chuyển Stage] --> B{Stage Là Won?}
        B -- Có --> C[Ghi nhận win_closing_date]
        C --> D[Cập nhật stages_dates & workflow]
        D --> E[deal.active = False]
        E --> F[KẾT THÚC BÁN HÀNG]
        B -- Không --> G[Cập nhật stage thông thường]
    end

    subgraph Independent Payment Domain [Miền Thanh Toán Độc Lập - crm/services/payments.py]
        P1[Kế Toán / Webhook Ngân Hàng] --> P2[Nhận thông báo chuyển khoản]
        P2 --> P3[Đối soát mã hợp đồng / hóa đơn]
        P3 --> P4[Tạo hoặc Cập nhật Payment]
        P4 --> P5[status = 'r' RECEIVED]
        P5 --> P6[Tự động khớp tỷ giá Rate model]
        P6 --> P7[KẾT THÚC KẾ TOÁN]
    end

    F -.->|KHÔNG CÓ CALL TRỰC TIẾP (DEAL-01)| P4
```

---

## 3. Cơ Chế Thanh Lý Và Bảo Tồn Dữ Liệu Dưới Khóa Hàng

Đoạn mã chuẩn tắc đã được nghiệm thu trong [`crm/services/deals.py:157-160`](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/crm/services/deals.py#L157-L160):

```python
# Enforce DEAL-02: Failure cleanup removes only non-received payments (status in ['g','h','l'])
# status='r' (RECEIVED) is 100% preserved!
Payment.objects.filter(deal=deal).exclude(status=Payment.RECEIVED).delete()
```

### Phân Tích Kỹ Thuật Chi Tiết:

1. **Khóa bản ghi trước khi thanh lý**:
   Thao tác đóng Deal và dọn dẹp Payment bắt buộc diễn ra trong cùng một khối `with transaction.atomic():` và khóa dòng bản ghi Deal thông qua [`select_for_update()`](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/crm/services/deals.py#L115).
2. **Ngăn chặn xung đột đồng thời (Concurrency Hazard)**:
   Nếu kế toán đang đồng thời xác nhận một khoản thanh toán từ `'g'` sang `'r'` vào đúng thời điểm nhân viên bán hàng đóng Lost Deal, câu lệnh loại trừ `.exclude(status=Payment.RECEIVED)` bảo vệ khoản thanh toán vừa chuyển thành công không bị xóa nhầm.
3. **Giải phóng hạn mức & dự phóng doanh thu (Pipeline Forecast)**:
   Các trạng thái `'g'`, `'h'`, `'l'` dùng để tính toán doanh thu kỳ vọng trong các báo cáo Analytics ([`analytics/site/closingreasonstatadmin.py`](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/analytics/site/closingreasonstatadmin.py)). Khi Deal thất bại, việc xóa sạch các bản ghi này lập tức đưa dự báo doanh thu về số 0, tránh làm sai lệch báo cáo của Ban Giám đốc.

---

## 4. Bảng Đối Chiếu Ma Trận Trạng Thái Thanh Toán (Payment Status Matrix)

| Trạng thái Payment | Ký hiệu | Ý nghĩa thực tế | Số phận khi Deal vào Success Stage (DEAL-01) | Số phận khi Deal đóng Lost (DEAL-02) |
| :--- | :--- | :--- | :--- | :--- |
| `RECEIVED` | `'r'` | Tiền thực tế đã vào tài khoản ngân hàng | Giữ nguyên 100%, không sinh thêm | **BẢO TỒN 100%** (Lưu vết kế toán) |
| `GUARANTEED` | `'g'` | Khách hàng đã gửi cam kết bảo lãnh | Giữ nguyên 100% | **THANH LÝ (Xóa khỏi DB)** |
| `HIGH_PROBABILITY` | `'h'` | Khả năng cao sẽ thanh toán đúng hạn | Giữ nguyên 100% | **THANH LÝ (Xóa khỏi DB)** |
| `LOW_PROBABILITY` | `'l'` | Khả năng thanh toán thấp / rủi ro | Giữ nguyên 100% | **THANH LÝ (Xóa khỏi DB)** |

---

## 5. Nhật Ký Kiểm Toán Tài Chính (Financial Audit Trail)

Mọi hành động tác động tới thực thể `Payment` đều phải ghi nhận log có cấu trúc:

```python
def log_payment_liquidation_audit(deal: Deal, purged_count: int, preserved_count: int, actor: ActorContext):
    """
    Ghi nhận audit trail khi thực hiện dọn dẹp theo DEAL-02.
    """
    audit_payload = {
        "event": "FINANCIAL_PAYMENT_LIQUIDATION",
        "deal_id": deal.id,
        "deal_ticket": deal.ticket,
        "actor_id": actor.user_id,
        "purged_scheduled_payments": purged_count,
        "preserved_received_payments": preserved_count,
        "closing_reason": deal.closing_reason.name if deal.closing_reason else None,
        "timestamp": timezone.now().isoformat(),
    }
    logger.info("AUDIT: DEAL-02 executed: %s", audit_payload)
    deal.add_to_workflow(
        f"DEAL-02 Audit: Preserved {preserved_count} received payments, purged {purged_count} scheduled payments."
    )
```

---

## 6. Context7 Citations & Tham Chiếu Kỹ Thuật

- **Django QuerySet Delete & Relational Integrity**:  
  [https://github.com/django/django/blob/main/docs/ref/models/querysets.md](https://github.com/django/django/blob/main/docs/ref/models/querysets.md)  
  *Trích dẫn: `QuerySet.delete()` thực hiện câu lệnh xóa bulk SQL trên các đối tượng lọc thỏa mãn điều kiện, bảo vệ khóa ngoại qua `on_delete=models.CASCADE`.*
- **Django Currency & Exchange Rate Integration Patterns**:  
  [https://github.com/django/django/blob/main/docs/topics/db/transactions.md](https://github.com/django/django/blob/main/docs/topics/db/transactions.md)  
  *Trích dẫn: Kiểm soát giao dịch độc lập ngăn chặn hiệu ứng dây chuyền (cascading side effects) giữa miền bán hàng và miền tỷ giá hối đoái.*
- **Martin Fowler — Bounded Context & Anemic Domain Prevention**:  
  Tách bạch rõ ranh giới nghiệp vụ giữa Bán hàng (Sales Opportunity) và Kế toán (Payment Transaction).
