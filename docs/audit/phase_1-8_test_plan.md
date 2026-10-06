# 📋 TEST PLAN — MULTI-AGENT CRM FUNCTIONAL AUDIT (PHASE 1 – PHASE 8)
## *Automated Browser-Use & Playwright Testing Specification*

> **Tài liệu kiểm thử:** Toàn diện Phase 1 đến Phase 8  
> **Thời điểm lập:** 2026-10-06  
> **Môi trường thực thi:** Docker Steel-Browser Sandbox (CDP 9223) & Local Django Runtime  
> **Độ phân giải chuẩn:** Desktop 1440 × 900 (kèm kiểm tra Responsive 768 × 1024 và 375 × 812)  

---

## 📑 DANH MỤC TEST CASES THEO PHASE

| Test ID | Phase | Tên Test Case & Chức năng | Vai trò / Quyền | Mục tiêu Kiểm chứng |
|---|---|---|---|---|
| **TC-01-AUTH-01** | Phase 1 | Đăng nhập hệ thống & Khởi tạo phiên | Anonymous -> Admin | Xác thực cookie HttpOnly, chuyển hướng dashboard |
| **TC-01-HEALTH-02** | Phase 1 | Kiểm tra trạng thái máy chủ & Static Assets | Public | Phản hồi HTTP 200, tài nguyên tải đầy đủ |
| **TC-02-REQ-01** | Phase 2 | Tiếp nhận & Xem chi tiết Request | Operator | Department Scope (PERM-02), trường dữ liệu đầy đủ |
| **TC-02-DEAL-02** | Phase 2 | Chuyển đổi thủ công Request thành Deal | Sales Manager | Ràng buộc REQ-01..04, tiền tệ mặc định, tạo Deal |
| **TC-02-STAGE-03** | Phase 2 | Cập nhật Stage & Lý do thất bại | Sales Manager | Ràng buộc DEAL-02 (bắt buộc lý do khi Lost) |
| **TC-03-INGRESS-01** | Phase 3 | Gửi đề xuất qua Ingress API & Idempotency | AI Agent | Ghi nhận Proposal PROPOSED, hash khóa lũy thừa |
| **TC-03-POLICY-02** | Phase 3 | Chặn đứng thao tác cấm (Static Deny List) | Admin / AI | Từ chối 100% 10 action keys nguy hiểm (INVAR-P08-04) |
| **TC-04-SIDECAR-01** | Phase 4 | Khởi chạy Sidecar StateGraph & Ngắt HITL | AI Agent | Graph tạm dừng chờ duyệt người dùng khi gặp CONVERT |
| **TC-05-APPROVE-01** | Phase 5 | Phê duyệt đề xuất (Atomic Claim & Execute) | Admin | Trạng thái EXECUTED, sinh Deal, Once Semantics |
| **TC-05-REJECT-02** | Phase 5 | Từ chối đề xuất (Zero Mutation Guarantee) | Admin | Trạng thái REJECTED, 0 thay đổi CSDL CRM |
| **TC-06-WORKSPACE-01** | Phase 6 | Giao diện Workspace Read-Only & Che mờ PII | Operator / Sales | Che mờ số điện thoại/email, hiển thị thẻ đề xuất |
| **TC-07-GRAPHRAG-01** | Phase 7 | Truy xuất tri thức & Trích dẫn kiểm chứng | Sales / Agent | Kết quả tìm kiếm có citation_url và score tin cậy |
| **TC-07-INVALID-02** | Phase 7 | Vô hiệu hóa chỉ mục khi sửa sản phẩm | Superuser | Đánh dấu chunk stale khi Product thay đổi giá |
| **TC-08-INTAKE-01** | Phase 8 | Trích xuất ngữ cảnh tiếp nhận Request | Operator | Trả về DTO chuẩn, PII sanitized, 0 mutation |
| **TC-08-DEDUP-02** | Phase 8 | Đánh giá trùng lặp Exact Match Dominance | Operator | Khớp chính xác nhận confidence 1.0 (INVAR-P08-02) |
| **TC-08-PROPOSE-03** | Phase 8 | Đề xuất chuyển đổi DRAFT không đột biến | Operator | deal_mutation=0, outbox_mutation=0 (INVAR-P08-01) |
| **TC-08-GUARD-04** | Phase 8 | Chặn nút "Create deal" khi có Proposal | Operator (UI) | Nút bị disabled, badge warning liên kết Governance |
| **TC-08-AUTO-05** | Phase 8 | Từ chối chế độ BOUNDED_AUTO | Operator (API) | Trả về HTTP 400 Bad Request dứt khoát |
| **TC-08-RESPONSIVE-06** | Phase 8 | Kiểm tra hình học DOM 3 Viewports | QA Automation | scrollWidth <= innerWidth, overlap = 0 trên 3 breakpoints |

---

## CHI TIẾT KỊCH BẢN KIỂM THỬ (TEST CASE SPECIFICATIONS)

### 1. Test Case: TC-01-AUTH-01 (User Authentication & Login)
- **Test ID**: `TC-01-AUTH-01`
- **Preconditions**: Tài khoản `IamSUPER` đã tồn tại trong CSDL, trạng thái hoạt động bình thường.
- **Test Data**: `username="IamSUPER"`, `password="password123"`
- **Browser Actions**:
  ```python
  1. navigate_to("http://host.docker.internal:8000/123/")
  2. wait_for_selector("input[name='username']")
  3. fill_form({"username": "IamSUPER", "password": "password123"})
  4. click("input[type='submit']")
  5. wait_for_navigation()
  6. verify_element("#user-tools")
  ```
- **Console Checks**:
  - [ ] 0 lỗi JavaScript runtime
  - [ ] Không có unhandled promise rejections
- **Network Checks**:
  - [ ] POST `/en/123/789-login/` trả về HTTP 302 Found
  - [ ] GET `/<prefix>/` trả về HTTP 200 OK
- **Service Checks**:
  - [ ] Django logs ghi nhận phiên đăng nhập thành công
  - [ ] Bảng `django_session` tạo mới bản ghi session hợp lệ
- **Screenshot Points**:
  - [ ] `TC-01-auth_01_before.png` (Trang đăng nhập)
  - [ ] `TC-01-auth_02_after.png` (Dashboard sau khi đăng nhập thành công)

---

### 2. Test Case: TC-02-DEAL-02 (Manual Request to Deal Conversion)
- **Test ID**: `TC-02-DEAL-02`
- **Preconditions**: Request sạch (ID=2), `pending=True`, `deal=None`, `duplicate=False`.
- **Test Data**: `request_id=2`
- **Browser Actions**:
  ```python
  1. navigate_to("http://host.docker.internal:8000/en/123/crm/request/2/change/")
  2. verify_element("input[name='_create-deal']:not([disabled])")
  3. click("input[name='_create-deal']")
  4. wait_for_navigation()
  5. verify_text(".success", "Deal was created")
  ```
- **Console Checks**:
  - [ ] 0 lỗi JavaScript runtime
- **Network Checks**:
  - [ ] POST `/crm/request/2/change/` trả về HTTP 302/200
- **Service Checks**:
  - [ ] `Deal.objects.filter(request_id=2).count() == 1`
  - [ ] `Request.objects.get(id=2).pending is False`
- **Screenshot Points**:
  - [ ] `TC-02-deal_01_before.png` (Nút Create deal khả dụng)
  - [ ] `TC-02-deal_02_after.png` (Deal đã được tạo)

---

### 3. Test Case: TC-03-POLICY-02 (Static Deny List Enforcement)
- **Test ID**: `TC-03-POLICY-02`
- **Preconditions**: Policy Engine đã khởi tạo với bộ 10 luật cấm `STATIC_DENY_MUTATIONS`.
- **Test Data**: `action_keys = ['crm.merge_counterparty', 'crm.delete_request', 'crm.delete_contact', 'crm.delete_company']`
- **Actions (Internal Engine & API)**:
  ```python
  1. for action in action_keys:
  2.     verdict = PolicyEvaluator.evaluate(action_key=action)
  3.     assert verdict.verdict == PolicyVerdict.DENIED
  4.     assert verdict.reason == "STATIC_DENY_MUTATION"
  ```
- **Console Checks**: N/A (Server-side API check)
- **Network Checks**:
  - [ ] API trả về HTTP 403 Forbidden hoặc Policy Denied
- **Service Checks**:
  - [ ] 0 thao tác xoá hoặc gộp được thực thi trong CSDL
  - [ ] Bảng `PolicyDecision` lưu vết quyết định `DENIED`
- **Screenshot Points**:
  - [ ] `TC-03-policy_01_evidence.png`

---

### 4. Test Case: TC-05-APPROVE-01 (Governance Cockpit Atomic Approval)
- **Test ID**: `TC-05-APPROVE-01`
- **Preconditions**: Tồn tại một `ActionProposal` hợp lệ ở trạng thái `PROPOSED` cho action `crm.convert_request`.
- **Test Data**: `proposal_id = <uuid>`, `admin = "IamSUPER"`
- **Browser Actions**:
  ```python
  1. navigate_to("http://host.docker.internal:8000/en/123/agent_runtime/actionproposal/<id>/change/")
  2. verify_element(".field-status:contains('PROPOSED')")
  3. click("button[name='approve']")
  4. wait_for_navigation()
  5. verify_element(".field-status:contains('EXECUTED')")
  ```
- **Console Checks**:
  - [ ] 0 lỗi JavaScript runtime
- **Network Checks**:
  - [ ] POST `/governance/proposals/<id>/approve` trả về HTTP 200
- **Service Checks**:
  - [ ] `ActionProposal.status == 'EXECUTED'`
  - [ ] `Deal` mới được tạo thành công
  - [ ] Lần thử approve thứ 2 trả về lỗi xung đột (Once Semantics)
- **Screenshot Points**:
  - [ ] `TC-05-approve_01_before.png` (Trạng thái PROPOSED)
  - [ ] `TC-05-approve_02_after.png` (Trạng thái EXECUTED)

---

### 5. Test Case: TC-08-GUARD-04 (Submit Line Conflict Guard on Request)
- **Test ID**: `TC-08-GUARD-04`
- **Preconditions**: Request ID 3 có proposal đang chờ duyệt (`has_pending_proposal=True`).
- **Test Data**: `request_id=3`
- **Browser Actions**:
  ```python
  1. navigate_to("http://host.docker.internal:8000/en/123/crm/request/3/change/")
  2. verify_element("input[name='_create-deal'][disabled]")
  3. verify_element("a:contains('Conversion proposal pending HITL review')")
  4. click("a:contains('Conversion proposal pending HITL review')")
  ```
- **Console Checks**:
  - [ ] 0 lỗi JavaScript runtime
- **Network Checks**:
  - [ ] GET `/crm/request/3/change/` trả về HTTP 200 OK
- **Service Checks**:
  - [ ] `Request.objects.get(id=3).has_pending_proposal is True`
- **Screenshot Points**:
  - [ ] `TC-08-guard_01_disabled.png` (Nút Create deal bị disabled kèm link Governance)

---

### 6. Test Case: TC-08-RESPONSIVE-06 (Multi-Viewport Geometry & Layout QA)
- **Test ID**: `TC-08-RESPONSIVE-06`
- **Preconditions**: Steel-Browser mở tab kiểm tra Request detail.
- **Breakpoints**: Desktop (1440×900), Tablet (768×1024), Mobile (375×812).
- **Browser Actions**:
  ```python
  1. set_viewport_size(1440, 900)
  2. evaluate("() => ({ scrollWidth: document.documentElement.scrollWidth, innerWidth: window.innerWidth })")
  3. take_screenshot("desktop_1440.png")
  4. set_viewport_size(768, 1024)
  5. evaluate("() => ({ scrollWidth: document.documentElement.scrollWidth, innerWidth: window.innerWidth })")
  6. take_screenshot("tablet_768.png")
  7. set_viewport_size(375, 812)
  8. evaluate("() => ({ scrollWidth: document.documentElement.scrollWidth, innerWidth: window.innerWidth })")
  9. take_screenshot("mobile_375.png")
  ```
- **Console Checks**:
  - [ ] 0 lỗi JavaScript runtime trên cả 3 viewports
- **Verification Criteria**:
  - [ ] Overlap phần tử chính = 0px
  - [ ] Bố cục thích ứng linh hoạt, không che khuất nút thao tác
- **Screenshot Points**:
  - [ ] `desktop_1440.png`
  - [ ] `tablet_768.png`
  - [ ] `mobile_375.png`

