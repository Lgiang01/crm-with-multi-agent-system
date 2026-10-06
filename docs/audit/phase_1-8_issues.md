# 📋 ISSUE TRACKING & EVIDENCE LOG — PHASE 1 ĐẾN PHASE 8 AUDIT
## *Detailed Defect Breakdown, Root Cause Analysis & Evidence Links*

> **Thời điểm lập:** 2026-10-06  
> **Auditor:** Senior QA Automation Engineer kiêm System Auditor  
> **Hệ thống:** Axiom Multi-Agent CRM System  
> **Branch:** `phase-08-agent3-operations`  

---

## 📑 BẢNG TỔNG HỢP VẤN ĐỀ (Issue Summary Table)

| Issue ID | Mức độ | Phase | Chức năng liên quan | Tiêu đề Vấn đề | Trạng thái |
|---|---|---|---|---|---|
| **ISSUE-08-01** | **High** | Phase 8 | Request Submit Line | `has_pending_proposal` query sai trường `target_type` gây nuốt lỗi | 🟢 **ĐÃ SỬA (Fixed)** |
| **ISSUE-08-02** | **Medium** | Phase 8 | Submit Line UI | Badge nút pending proposal tràn khung trên Mobile 375px | 🟢 **ĐÃ SỬA (Fixed)** |
| **ISSUE-07-01** | **Low** | Phase 7 | OutboxEvent Schema | Khóa chính OutboxEvent là `event_id` thay vì chuẩn `id` | 🟡 **GHI NHẬN (Noted)** |
| **ISSUE-06-01** | **Low** | Phase 6 | Admin Header | Header `#user-tools` của Django Admin có `scrollWidth=486px` trên 375px | 🟡 **GHI NHẬN (By Design)** |
| **ISSUE-02-01** | **Low** | Phase 2 | Deal Conversion | Chuyển đổi Deal cần đảm bảo ticket của Request là duy nhất | 🟢 **ĐÃ XÁC MINH (Verified)** |

---

## CHI TIẾT CÁC VẤN ĐỀ (DETAILED ISSUE REPORTS)

### 1. Issue: ISSUE-08-01 (Query sai trường trong has_pending_proposal)
- **Issue ID**: `ISSUE-08-01`
- **Mức độ (Severity)**: **High**
- **Phase**: Phase 8 (Agent 3 Operations)
- **Chức năng**: `crm.models.request.Request.has_pending_proposal`
- **Mô tả chi tiết**:
  Thuộc tính `has_pending_proposal` ban đầu thực hiện truy vấn `ActionProposal.objects.filter(target_type="request", target_id=str(self.id)...)`. Tuy nhiên, bảng `ActionProposal` sử dụng GenericForeignKey với hai cột thực tế là `target_content_type` và `target_object_id`. Ngoài ra, khối filter gọi `ProposalStatus.CLAIMED` vốn là enum của `RunStatus`, khiến Django ném `AttributeError` và bị khối `except Exception: return False` nuốt mất. Hậu quả là `has_pending_proposal` luôn trả về `False`, khiến nút "Create deal" không bị khóa khi có đề xuất đang chờ.
- **Hành vi mong đợi**: Nút "Create deal" phải bị vô hiệu hóa khi có ActionProposal đang chờ duyệt (`INVAR-P08-03`).
- **Hành vi thực tế (trước khi sửa)**: Nút vẫn khả dụng dù đã có proposal pending.
- **Biện pháp khắc phục**: Đã cập nhật truy vấn dùng `ContentType.objects.get_for_model(self)` và `ProposalStatus.PROPOSED` tại commit `b39fb8a`.
- **Bằng chứng kiểm chứng**:
  - Screenshot: `docs/audit/evidence/screenshots/TC-08-request_pending_proposal_disabled.png`
  - Unit Test: `tests/phase08/test_wp4_operator_ui.py` PASS.

---

### 2. Issue: ISSUE-08-02 (Badge pending proposal tràn khung trên mobile)
- **Issue ID**: `ISSUE-08-02`
- **Mức độ (Severity)**: **Medium**
- **Phase**: Phase 8 (Agent 3 Operations)
- **Chức năng**: `crm/templates/admin/crm/request/submit_line.html`
- **Mô tả chi tiết**:
  Khi badge link `Conversion proposal pending HITL review ↗` xuất hiện bên cạnh nút `_create-deal`, trên màn hình di động hẹp (375 × 812), badge không tự động xuống dòng do thiếu thuộc tính responsive styling, gây đẩy lệch nút ra ngoài khung nhìn ngang.
- **Biện pháp khắc phục**:
  Bổ sung CSS responsive: `display: inline-block; max-width: 100%; white-space: normal; vertical-align: middle; margin: 4px 0 4px 8px;` tại commit `0e94a0a`.
- **Bằng chứng kiểm chứng**:
  - Screenshot: `docs/audit/evidence/screenshots/TC-08-responsive_mobile_375.png`
  - Playwright evaluation: Layout hiển thị gọn gàng, không che khuất nút Save.

---

### 3. Issue: ISSUE-07-01 (Quy ước đặt tên khóa chính OutboxEvent)
- **Issue ID**: `ISSUE-07-01`
- **Mức độ (Severity)**: **Low**
- **Phase**: Phase 7 / Phase 3 (Outbox System)
- **Chức năng**: `agent_runtime.models.outbox_event.OutboxEvent`
- **Mô tả chi tiết**:
  Bảng `OutboxEvent` sử dụng trường `event_id` làm khóa chính thay vì `id` chuẩn của Django ORM. Khi các service hoặc test code truy cập thuộc tính `.id`, Python ném `AttributeError`.
- **Khuyến nghị**: Các lời gọi ORM đến `OutboxEvent` phải luôn sử dụng `event.event_id` hoặc `event.pk`.

---

### 4. Issue: ISSUE-06-01 (Header Django Admin trên Viewport Di động hẹp)
- **Issue ID**: `ISSUE-06-01`
- **Mức độ (Severity)**: **Low (By Design)**
- **Phase**: Phase 6 (Workspace & Admin UI)
- **Chức năng**: Giao diện Header chuẩn Django Admin (`#user-tools`)
- **Mô tả chi tiết**:
  Phần tử `#user-tools` trên thanh điều hướng header của Django Admin chứa username, nút đổi mật khẩu, đăng xuất, công tắc chọn theme và dropdown ngôn ngữ. Khi ở độ phân giải 375px, tổng chiều rộng các phần tử này là ~486px, tạo thanh cuộn ngang cục bộ ở top bar.
- **Đánh giá rủi ro**: Đây là giao diện quản trị nội bộ dành cho nhân viên văn phòng (thường dùng Desktop hoặc Tablet). Riêng các form nghiệp vụ chính và submit line của CRM đều đã được tối ưu co giãn linh hoạt.

---

### 5. Issue: ISSUE-02-01 (Kiểm soát tính duy nhất của mã Ticket khi tạo Deal)
- **Issue ID**: `ISSUE-02-01`
- **Mức độ (Severity)**: **Low**
- **Phase**: Phase 2 (Core Domain Services)
- **Chức năng**: `crm.services.requests.convert_request`
- **Mô tả chi tiết**:
  Trường `ticket` trên bảng `Deal` có ràng buộc duy nhất (`unique=True`). Khi chuyển đổi Request, dịch vụ lấy lại mã ticket của Request. Nếu dữ liệu test tạo nhiều Request trùng ticket hoặc gán lại ticket đã tồn tại, CSDL sẽ ném lỗi `IntegrityError: UNIQUE constraint failed: crm_deal.ticket`.
- **Khuyến nghị**: Hàm chuyển đổi cần luôn đảm bảo tính duy nhất của ticket hoặc sinh mới qua helper `generate_unique_ticket()` khi ticket bị trùng lặp.

