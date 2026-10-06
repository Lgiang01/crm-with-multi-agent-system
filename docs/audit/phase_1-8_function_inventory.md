# 📋 FUNCTION INVENTORY — MULTI-AGENT CRM (PHASE 1 – PHASE 8)
## *Comprehensive Functional Specification & Permission Breakdown*

> **Tài liệu kiểm định:** Phase 1 đến Phase 8  
> **Thời điểm lập:** 2026-10-06  
> **Phiên bản:** v1.0.0  
> **Hệ thống mục tiêu:** Axiom Multi-Agent CRM System  

---

## 📑 MỤC LỤC (Table of Contents)

- [1. Phân Loại Nhóm Quyền (Permission Matrix)](#1-phân-loại-nhóm-quyền-permission-matrix)
- [2. Phase 1: Nền Tảng Hạ Tầng & Di Chuyển CSDL (Infrastructure & DB Setup)](#2-phase-1-nền-tảng-hạ-tầng--di-chuyển-csdl-infrastructure--db-setup)
- [3. Phase 2: Dịch Vụ Nghiệp Vụ Cốt Lõi (Core Domain Services Parity)](#3-phase-2-dịch-vụ-nghiệp-vụ-cốt-lõi-core-domain-services-parity)
- [4. Phase 3: Tầng Điều Khiển Django (Control Plane & Policy Engine)](#4-phase-3-tầng-điều-khiển-django-control-plane--policy-engine)
- [5. Phase 4: LangGraph Sidecar (Sidecar Contracts, Tools & StateGraph)](#5-phase-4-langgraph-sidecar-sidecar-contracts-tools--stategraph)
- [6. Phase 5: Governance Cockpit (Human-in-the-Loop & Reconciliation)](#6-phase-5-governance-cockpit-human-in-the-loop--reconciliation)
- [7. Phase 6: Không Gian Làm Việc Chỉ Đọc (Read-Only Workspace & BFF)](#7-phase-6-không-gian-làm-việc-chỉ-đọc-read-only-workspace--bff)
- [8. Phase 7: Nền Tảng GraphRAG-lite (Knowledge Index & Retrieval)](#8-phase-7-nền-tảng-graphrag-lite-knowledge-index--retrieval)
- [9. Phase 8: Đề Xuất Vận Hành Agent 3 (Intake, Dedup & Conversion)](#9-phase-8-đề-xuất-vận-hành-agent-3-intake-dedup--conversion)

---

## 1. PHÂN LOẠI NHÓM QUYỀN (Permission Matrix)

Hệ thống Axiom Multi-Agent CRM phân quyền nghiêm ngặt theo **RBAC + Department Scope (ABAC)**:

1. **Anonymous / Public**: Người dùng chưa xác thực (Web form, landing, login, health check).
2. **Operator (Department-scoped)**: Chuyên viên tiếp nhận và xử lý yêu cầu khách hàng trong phạm vi phòng ban được phân công.
3. **Sales User / Manager (Department-scoped)**: Chuyên viên và trưởng nhóm kinh doanh, quản lý Deal, Lead, Contact và cơ hội bán hàng theo phòng ban.
4. **Chief (Department Head)**: Trưởng khối/phòng ban, có quyền duyệt và phân bổ lại yêu cầu giữa các chuyên viên trong phòng ban.
5. **Admin (Cross-department)**: Quản trị viên vận hành hệ thống, giám sát luồng Agent, quản trị danh mục và phê duyệt các đề xuất rủi ro (HITL).
6. **Superuser (Full System Access)**: Quản trị viên tối cao, toàn quyền cấu hình hạ tầng, giải quyết mâu thuẫn đối soát (`NEEDS_ATTENTION`), bảo trì DB.
7. **AI Agent (System Sidecar)**: Tác nhân AI hoạt động độc lập qua Sidecar, chỉ có quyền đọc (Read-only) và tạo bản thảo/đề xuất (`PROPOSED`), không được tự ý sửa đổi DB nghiệp vụ.

---

## 2. PHASE 1: NỀN TẢNG HẠ TẦNG & DI CHUYỂN CSDL (Infrastructure & DB Setup)

### 2.1. Nhóm Quyền: Anonymous / Public
- **Chức năng: Health Check Endpoint**
  - **Mô tả**: Endpoint kiểm tra trạng thái liveness/readiness của Django Web Core và kết nối Database.
  - **Access Path**: `GET /api/v1/health` hoặc `/favicon.ico`
  - **Required Permissions**: None
  - **Input Requirements**: Không có payload
  - **Expected Behavior**: Trả về HTTP 200 OK với thông tin trạng thái hệ thống.
  - **Test Steps**:
    1. Gửi HTTP GET request tới `/favicon.ico`.
    2. Kiểm tra response status.
  - **Verification Criteria**:
    - [ ] HTTP status là 200 hoặc 302 hợp lệ
    - [ ] Không rò rỉ stack trace lỗi hạ tầng

- **Chức năng: User Authentication & Login**
  - **Mô tả**: Xác thực người dùng bằng username/password, khởi tạo session cookie an toàn.
  - **Access Path**: `GET /<prefix>/login/` và `POST /<prefix>/login/`
  - **Required Permissions**: None
  - **Input Requirements**: `username`, `password`, `csrfmiddlewaretoken`
  - **Expected Behavior**: Xác thực thành công cấp session cookie và chuyển hướng về dashboard (`/<prefix>/`). Xác thực thất bại hiển thị thông báo lỗi.
  - **Test Steps**:
    1. Truy cập `/<prefix>/login/`.
    2. Nhập username và password.
    3. Click nút Submit.
  - **Verification Criteria**:
    - [ ] Chuyển hướng thành công về dashboard khi nhập đúng tài khoản
    - [ ] Cookie session có cờ `HttpOnly` và `SameSite=Lax`
    - [ ] Báo lỗi rõ ràng khi nhập sai thông tin đăng nhập

### 2.2. Nhóm Quyền: Superuser
- **Chức năng: Database Migration & Schema Consistency Verification**
  - **Mô tả**: Kiểm tra tính toàn vẹn của lược đồ cơ sở dữ liệu trên PostgreSQL 16 (bao gồm các bảng Core CRM và Agent Runtime).
  - **Access Path**: CLI `python manage.py migrate --check` hoặc Django Admin `/<prefix>/`
  - **Required Permissions**: Superuser / Terminal Access
  - **Input Requirements**: Database connection parameters
  - **Expected Behavior**: Tất cả migrations đều đã áp dụng, không có migration chưa chạy (unapplied).
  - **Test Steps**:
    1. Chạy `python manage.py showmigrations`.
    2. Xác nhận tất cả app đều có dấu `[X]`.
  - **Verification Criteria**:
    - [ ] 100% migrations applied
    - [ ] Không có xung đột schema giữa PostgreSQL và SQLite fallback

---

## 3. PHASE 2: DỊCH VỤ NGHIỆP VỤ CỐT LÕI (Core Domain Services Parity)

### 3.1. Nhóm Quyền: Operator (Department-scoped)
- **Chức năng: Request Ingestion & Inspection**
  - **Mô tả**: Tiếp nhận yêu cầu khách hàng (Request) từ form/email, xem thông tin chi tiết và gắn trạng thái ban đầu.
  - **Access Path**: `GET /<prefix>/crm/request/<id>/change/`
  - **Required Permissions**: `crm.view_request`, thuộc đúng Department của Request
  - **Input Requirements**: `request_id`
  - **Expected Behavior**: Hiển thị form chi tiết Request (tên, email, phone, mô tả, phòng ban).
  - **Test Steps**:
    1. Đăng nhập tài khoản Operator.
    2. Mở URL Request detail.
    3. Kiểm tra các trường dữ liệu hiển thị.
  - **Verification Criteria**:
    - [ ] Dữ liệu khách hàng hiển thị đầy đủ
    - [ ] Quyền truy cập bị chặn (403) nếu Request thuộc phòng ban khác (`PERM-02`)

### 3.2. Nhóm Quyền: Sales User / Manager (Department-scoped)
- **Chức năng: Request to Deal Conversion (Manual Path)**
  - **Mô tả**: Chuyển đổi Request thành Deal kinh doanh khi đáp ứng các điều kiện tiên quyết (`REQ-01..04`).
  - **Access Path**: `POST /<prefix>/crm/request/<id>/change/` với action `_create-deal`
  - **Required Permissions**: `crm.change_request`, `crm.add_deal`
  - **Input Requirements**: `request_id`, Request phải có `pending=True`, `duplicate=False`, `deal=None`
  - **Expected Behavior**: Request chuyển thành `pending=False`, tạo mới một bản ghi Deal gắn với Request và Contact/Company tương ứng.
  - **Test Steps**:
    1. Mở Request hợp lệ chưa có Deal.
    2. Bấm nút "Create deal".
    3. Xác nhận Deal mới được tạo trong DB.
  - **Verification Criteria**:
    - [ ] Deal được tạo thành công với Currency mặc định
    - [ ] Không thể tạo Deal lần 2 trên cùng 1 Request (`REQ-02`)

- **Chức năng: Deal Stage Transition**
  - **Mô tả**: Cập nhật giai đoạn phát triển của Deal (từ New -> Discovery -> Negotiation -> Won/Lost).
  - **Access Path**: `POST /<prefix>/crm/deal/<id>/change/`
  - **Required Permissions**: `crm.change_deal`
  - **Input Requirements**: `stage_id`, `closing_reason` (nếu Lost)
  - **Expected Behavior**: Deal chuyển stage, tính toán lại doanh thu dự kiến và ghi nhận lịch sử thay đổi.
  - **Test Steps**:
    1. Chọn Deal đang mở.
    2. Đổi Stage sang bước tiếp theo.
    3. Bấm Save.
  - **Verification Criteria**:
    - [ ] Stage được cập nhật chính xác
    - [ ] Đổi sang Lost bắt buộc phải chọn Closing Reason (`DEAL-02`)

---

## 4. PHASE 3: TẦNG ĐIỀU KHIỂN DJANGO (Control Plane & Policy Engine)

### 4.1. Nhóm Quyền: AI Agent (System-level via Sidecar)
- **Chức năng: Action Proposal Submission & Idempotent Ingestion**
  - **Mô tả**: Tiếp nhận đề xuất công cụ từ Sidecar, kiểm tra tính lũy thừa qua hash khóa idempotency và nạp vào hàng đợi kiểm duyệt.
  - **Access Path**: `POST /api/v1/agent/runs/ingress`
  - **Required Permissions**: Bearer Token hợp lệ của Sidecar Agent
  - **Input Requirements**: `run_id`, `tool_call_id`, `action_key`, `sanitized_input`, `idempotency_key`
  - **Expected Behavior**: Tạo bản ghi `ActionProposal` ở trạng thái `PROPOSED`, trả về HTTP 201 hoặc 200 nếu trùng lặp idempotency.
  - **Test Steps**:
    1. Gửi request ingress với action hợp lệ.
    2. Gửi lại chính xác request đó lần thứ 2.
  - **Verification Criteria**:
    - [ ] Request 1: Tạo mới proposal thành công
    - [ ] Request 2: Trả về kết quả cũ, không sinh thêm proposal trùng lặp
    - [ ] Ghi nhận đầy đủ bản ghi Outbox và Ledger

### 4.2. Nhóm Quyền: Admin / Superuser
- **Chức năng: Policy Engine & Static Deny List Enforcement**
  - **Mô tả**: Tự động từ chối ngay lập tức mọi đề xuất chứa các thao tác nằm trong danh sách cấm tuyệt đối (`STATIC_DENY_MUTATIONS`).
  - **Access Path**: Internal Policy Engine `PolicyEvaluator.evaluate()`
  - **Required Permissions**: System Internal
  - **Input Requirements**: `action_key` thuộc 10 hành động cấm (ví dụ: `crm.merge_counterparty`, `crm.delete_request`, `crm.delete_contact`)
  - **Expected Behavior**: Trả về `PolicyVerdict.DENIED` với lý do `STATIC_DENY_MUTATION`.
  - **Test Steps**:
    1. Thử gửi đề xuất với action `crm.merge_counterparty`.
    2. Kiểm tra kết quả đánh giá policy.
  - **Verification Criteria**:
    - [ ] Bị từ chối 100% trước khi tới bước HITL
    - [ ] Không thực hiện bất kỳ truy vấn ghi nào vào CSDL

---

## 5. PHASE 4: LANGGRAPH SIDECAR (Sidecar Contracts, Tools & StateGraph)

### 5.1. Nhóm Quyền: AI Agent (System Sidecar)
- **Chức năng: Multi-Agent StateGraph Workflow Execution**
  - **Mô tả**: Điều phối đồ thị trạng thái FSM (StateGraph) của LangGraph qua các node: Ingestion, Triage, Intent Routing, Tool Execution, và Human Review Interrupt.
  - **Access Path**: Sidecar Internal Execution Pipeline
  - **Required Permissions**: Sidecar Execution Service
  - **Input Requirements**: `AgentState` chứa `messages`, `context`, `rollout_mode`
  - **Expected Behavior**: Khi gặp thao tác rủi ro cao (như chuyển đổi Deal), đồ thị ngắt (`interrupt`) và chuyển sang trạng thái chờ duyệt của người dùng (`wait_reason='REQUIRES_HUMAN_APPROVAL'`).
  - **Test Steps**:
    1. Khởi chạy luồng sidecar với intent `CONVERT`.
    2. Quan sát bước chuyển trạng thái của graph.
  - **Verification Criteria**:
    - [ ] Node `operations_agent` trả về proposal yêu cầu human approval
    - [ ] Graph tạm dừng, lưu checkpoint đầy đủ, không tự ý đột biến CSDL

---

## 6. PHASE 5: GOVERNANCE COCKPIT (Human-in-the-Loop & Reconciliation)

### 6.1. Nhóm Quyền: Admin / Superuser
- **Chức năng: Action Proposal Approval (Atomic Claim & Execution)**
  - **Mô tả**: Người giám sát kiểm tra chi tiết thay đổi (Diff Viewer), khóa dòng nguyên tử (`select_for_update`) và phê duyệt đề xuất hành động của AI.
  - **Access Path**: `GET /<prefix>/agent_runtime/actionproposal/<id>/change/` và `POST /api/v1/governance/proposals/<id>/approve`
  - **Required Permissions**: `agent_runtime.change_actionproposal`, Admin/Superuser
  - **Input Requirements**: `proposal_id`, `expected_revision`
  - **Expected Behavior**: Proposal chuyển sang `EXECUTED`, gọi domain service tương ứng, tạo bản ghi Deal/Lead, phát sinh Outbox event và giải phóng khóa.
  - **Test Steps**:
    1. Mở Proposal đang chờ duyệt (`PROPOSED`).
    2. Bấm nút "Phê duyệt" (Approve).
    3. Xác nhận trạng thái Proposal chuyển sang `EXECUTED`.
  - **Verification Criteria**:
    - [ ] Domain record được tạo chính xác
    - [ ] Thao tác duyệt lần thứ 2 trên cùng proposal bị từ chối sạch sẽ (`Once Semantics`)

- **Chức năng: Action Proposal Rejection (Zero Domain Mutation Guarantee)**
  - **Mô tả**: Từ chối đề xuất của AI kèm lý do giải trình, đảm bảo tuyệt đối không làm thay đổi bất kỳ bản ghi nào trong CRM.
  - **Access Path**: `POST /api/v1/governance/proposals/<id>/reject`
  - **Required Permissions**: Admin/Superuser
  - **Input Requirements**: `proposal_id`, `rejection_reason`
  - **Expected Behavior**: Proposal chuyển sang `REJECTED`, 0 dòng CRM thay đổi, 0 Deal tạo mới.
  - **Test Steps**:
    1. Chọn một proposal đang chờ.
    2. Nhập lý do từ chối và bấm Reject.
  - **Verification Criteria**:
    - [ ] Proposal status là `REJECTED`
    - [ ] Số lượng Deal trong CSDL trước và sau bằng nhau

---

## 7. PHASE 6: KHÔNG GIAN LÀM VIỆC CHỈ ĐỌC (Read-Only Workspace & BFF)

### 7.1. Nhóm Quyền: Operator / Sales User (Department-scoped)
- **Chức năng: Read-Only Workspace Dashboard & Landing**
  - **Mô tả**: Giao diện tập trung dành cho chuyên viên vận hành và kinh doanh, tổng hợp các đề xuất đang chờ, danh sách yêu cầu cần xử lý và cảnh báo trùng lặp.
  - **Access Path**: `GET /workspace` và `GET /workspace/detail/<id>`
  - **Required Permissions**: Authenticated Staff Member, Department Member
  - **Input Requirements**: User Session
  - **Expected Behavior**: Hiển thị bảng điều khiển trực quan, danh sách hồ sơ với thông tin PII đã được che mờ (masking), các thẻ đề xuất AI ở chế độ Read-only.
  - **Test Steps**:
    1. Đăng nhập tài khoản Sales.
    2. Điều hướng tới `/workspace`.
    3. Mở chi tiết một hồ sơ tại `/workspace/detail/<id>`.
  - **Verification Criteria**:
    - [ ] Giao diện tải mượt mà không có lỗi console
    - [ ] Số điện thoại và email được che mờ phù hợp tiêu chuẩn bảo mật dữ liệu
    - [ ] Các nút thao tác AI chỉ mang tính chất bản thảo/đề xuất, không làm thay đổi dữ liệu ngầm

---

## 8. PHASE 7: NỀN TẢNG GRAPHRAG-LITE (Knowledge Index & Retrieval)

### 8.1. Nhóm Quyền: Sales User / Operator
- **Chức năng: Hybrid Knowledge Retrieval with Citation Grounding**
  - **Mô tả**: Tra cứu tri thức bán hàng/sản phẩm kết hợp giữa tìm kiếm toàn văn (BM25) và vector similarity, trả về câu trả lời kèm trích dẫn có thể xác minh được (verifiable citations).
  - **Access Path**: `POST /api/v1/graphrag/retrieve`
  - **Required Permissions**: Authenticated Staff Member
  - **Input Requirements**: `query`, `department_id`, `top_k`
  - **Expected Behavior**: Trả về danh sách đoạn trích (chunks) và thực thể liên quan kèm đường dẫn trích dẫn và điểm tương đồng.
  - **Test Steps**:
    1. Gửi query tìm kiếm sản phẩm.
    2. Đọc kết quả trích dẫn.
  - **Verification Criteria**:
    - [ ] Kết quả chứa đầy đủ `citation_url` và `evidence_text`
    - [ ] Tự động loại bỏ các đoạn trích không thuộc quyền hạn phòng ban

### 8.2. Nhóm Quyền: Superuser
- **Chức năng: Knowledge Index Invalidation & Pointer Cutover**
  - **Mô tả**: Tự động vô hiệu hóa các đoạn trích tri thức khi bản ghi CRM gốc (Product/Company) bị sửa đổi, và chuyển đổi con trỏ chỉ mục (Active Pointer).
  - **Access Path**: Signal Listener `post_save` trên Product/Company
  - **Required Permissions**: Superuser / System Internal
  - **Input Requirements**: Thay đổi trên bản ghi Product
  - **Expected Behavior**: Đánh dấu các chunk liên quan là `is_stale=True`, kích hoạt lập chỉ mục nền.
  - **Test Steps**:
    1. Sửa giá hoặc mô tả của một sản phẩm trong Admin.
    2. Kiểm tra cờ stale trên bảng `GraphRAGChunk`.
  - **Verification Criteria**:
    - [ ] Cờ `is_stale` được cập nhật chính xác
    - [ ] Không phục vụ dữ liệu cũ cho các truy vấn mới

---

## 9. PHASE 8: ĐỀ XUẤT VẬN HÀNH AGENT 3 (Intake, Dedup & Conversion)

### 9.1. Nhóm Quyền: Operator (Department-scoped)
- **Chức năng: Operator Intake Context Retrieval**
  - **Mô tả**: Trích xuất toàn bộ ngữ cảnh cần thiết của một Request (thông tin khách hàng, lịch sử liên hệ, sản phẩm quan tâm) cho Agent 3 xử lý.
  - **Access Path**: `GET /api/v1/operator/intake/context?request_id=<id>&rollout_mode=<mode>`
  - **Required Permissions**: `crm.view_request`, Department Member
  - **Input Requirements**: `request_id`, `rollout_mode` (`SHADOW` hoặc `DRAFT`)
  - **Expected Behavior**: Trả về `OperatorIntakeContextDTO` với dữ liệu khách hàng được làm sạch PII, candidate pool cho dedup, và revision hash hiện tại.
  - **Test Steps**:
    1. Gửi GET request kèm `request_id` hợp lệ.
    2. Kiểm tra cấu trúc JSON trả về.
  - **Verification Criteria**:
    - [ ] HTTP 200 OK với đầy đủ thuộc tính DTO
    - [ ] 0 đột biến CSDL trong chế độ `SHADOW` và `DRAFT` (`INVAR-P08-01`)

- **Chức năng: Dedup Candidate Evaluation (Exact Match Dominance)**
  - **Mô tả**: Quét trùng lặp giữa Request với các Contact và Company hiện có trong hệ thống. Nếu trùng khớp chính xác email/phone/mã số thuế, gán `confidence=1.0` và đánh dấu `is_exact_match_authority=True`, áp đảo hoàn toàn vector similarity Phase 07.
  - **Access Path**: `POST /api/v1/operator/dedup/evaluate`
  - **Required Permissions**: `crm.view_request`, Department Member
  - **Input Requirements**: `request_id`, `rollout_mode`, `top_k`
  - **Expected Behavior**: Trả về danh sách ứng viên trùng lặp được xếp hạng theo độ ưu tiên: Khớp chính xác (1.0) -> Khớp mờ Heuristic -> Khớp ngữ nghĩa.
  - **Test Steps**:
    1. Gửi request đánh giá cho một Request có email trùng với Contact trong DB.
    2. Kiểm tra thứ tự và điểm confidence của ứng viên đứng đầu.
  - **Verification Criteria**:
    - [ ] Ứng viên trùng khớp chính xác đứng đầu danh sách (`confidence=1.0`)
    - [ ] Thuộc tính `is_exact_match_authority=True` (`INVAR-P08-02`)

- **Chức năng: Conversion Proposal Generation & Rollout Guard**
  - **Mô tả**: Khởi tạo đề xuất chuyển đổi Request thành Deal kinh doanh, chỉ định rõ chế độ kiểm soát (`DRAFT` hoặc `APPROVAL`). Chặn cứng chế độ nguy hiểm `BOUNDED_AUTO`.
  - **Access Path**: `POST /api/v1/operator/conversion/propose`
  - **Required Permissions**: `crm.change_request`, Department Member
  - **Input Requirements**: `request_id`, `rollout_mode`, `title`, `expected_revision`
  - **Expected Behavior**: Ở chế độ `DRAFT`: trả về bản thảo chuyển đổi mà không ghi vào DB. Ở chế độ `APPROVAL`: tạo bản ghi `ActionProposal` chờ duyệt. Nếu truyền `BOUNDED_AUTO`: trả về HTTP 400 Bad Request ngay lập tức.
  - **Test Steps**:
    1. Thử gửi đề xuất với `rollout_mode='BOUNDED_AUTO'`.
    2. Thử gửi đề xuất với `rollout_mode='DRAFT'`.
    3. Thử gửi đề xuất với `rollout_mode='APPROVAL'`.
  - **Verification Criteria**:
    - [ ] `BOUNDED_AUTO` bị từ chối với HTTP 400 (`INVAR-P08-03`)
    - [ ] `DRAFT` không tạo bản ghi mới trong bảng `Deal`, `ToolInvocation` hay `OutboxEvent`
    - [ ] `APPROVAL` tạo proposal hợp lệ gắn với Request

### 9.2. Nhóm Quyền: Sales User / Operator (UI Conflict Guard)
- **Chức năng: Submit Line Conflict Guard on Pending Proposals**
  - **Mô tả**: Khi một Request đang có `ActionProposal` ở trạng thái chờ duyệt (`PROPOSED`), nút bấm thủ công "Create deal" trên trang Django Admin tự động bị vô hiệu hóa (disabled), đồng thời hiển thị badge cảnh báo dẫn tới Governance Cockpit.
  - **Access Path**: `GET /<prefix>/crm/request/<id>/change/`
  - **Required Permissions**: Authenticated Staff Member
  - **Input Requirements**: Request có `has_pending_proposal=True`
  - **Expected Behavior**: Nút `_create-deal` có thuộc tính `disabled`, style mờ và thông báo giải thích; link badge `Conversion proposal pending HITL review ↗` xuất hiện bên cạnh.
  - **Test Steps**:
    1. Mở trang chi tiết Request có proposal đang chờ.
    2. Kiểm tra thuộc tính của nút "Create deal".
    3. Mở một Request sạch không có proposal và đối chiếu.
  - **Verification Criteria**:
    - [ ] Nút "Create deal" bị disable trên Request có proposal
    - [ ] Nút "Create deal" hoạt động bình thường trên Request không có proposal
    - [ ] Badge hiển thị responsive, tự động wrap trên mobile viewport 375px

