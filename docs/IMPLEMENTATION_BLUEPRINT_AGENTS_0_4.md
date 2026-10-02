# 📊 BÁO CÁO TRIỂN KHAI MULTI-AGENT CRM (AGENTS 0-4)
## Kiến Trúc Tích Hợp Hệ Thống & Kế Hoạch Hiện Thực Hóa Giai Đoạn I (Phase I)

> **Tài liệu kỹ thuật chuẩn tắc (Technical Blueprint)**  
> **Dự án:** Multi-Agent AI System with CRM (`multi-ai-agent-with-crm`)  
> **Phạm vi khảo sát & thiết kế:** Agent 0 đến Agent 4 (Giai đoạn I - Stage I Foundation)  
> **Tác giả:** Senior Systems Architect & Technical Business Analyst  
> **Tham chiếu cốt lõi:** [`docs/ARCHITECTURE.md`](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/docs/ARCHITECTURE.md), [`docs/agents/INDEX.md`](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/docs/agents/INDEX.md), [`docs/agents/AGENTS_0_4.md`](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/docs/agents/AGENTS_0_4.md), [`docs/graphrag/COMPLETE_GUIDE.md`](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/docs/graphrag/COMPLETE_GUIDE.md), [`plans/STAGE_I_COMPLETE.md`](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/plans/STAGE_I_COMPLETE.md).

---

## 1. TỔNG QUAN HIỆN TRẠNG (AS-IS CODEBASE SCAN)

### 1.1 Cấu Trúc Codebase & Khảo Sát Module

Dự án hiện là một hệ thống Django nguyên khối (Monolith) phục vụ nghiệp vụ quản trị quan hệ khách hàng, quản lý giao dịch, công việc, gửi email hàng loạt và viễn thông VoIP.

* **Cấu trúc module hiện hữu:**
  * [`crm/`](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/crm): Nghiệp vụ trung tâm gồm Lead ([`crm/models/lead.py`](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/crm/models/lead.py)), Customer/Contact ([`crm/models/contact.py`](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/crm/models/contact.py)), Company ([`crm/models/company.py`](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/crm/models/company.py)), Request/Inquiry ([`crm/models/request.py`](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/crm/models/request.py)), Deal/Opportunity ([`crm/models/deal.py`](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/crm/models/deal.py)), Product ([`crm/models/product.py`](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/crm/models/product.py)).
  * [`common/`](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/common): Chứa các lớp cơ sở trừu tượng [`Base`](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/common/models.py#L17) và [`Base1`](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/common/models.py#L65) (quản lý `owner`, `department`, `creation_date`), quản lý phòng ban ([`Department(Group)`](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/common/models.py#L114)), và middleware phân quyền tác nhân.
  * [`tasks/`](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/tasks): Quản lý công việc giao dịch ([`Task`](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/tasks/models/task.py#L53)) liên kết tới Deal/Customer.
  * [`help/`](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/help): Cơ sở tri thức nội bộ Knowledge Base ([`Paragraph`](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/help/models.py#L89)), tài liệu quy trình và hướng dẫn nghiệp vụ.
  * [`analytics/`](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/analytics), [`quality/`](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/quality), [`massmail/`](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/massmail), [`voip/`](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/voip): Báo cáo chỉ số, đánh giá chất lượng cuộc gọi/giao dịch ([`TransactionQualityEvent`](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/quality/models/transaction_quality.py#L30)), gửi email hàng loạt và tổng đài thoại.
* **Hạ tầng hiện tại:** Chạy Django 4.2+ trên cơ sở dữ liệu SQLite mặc định (chưa có PostgreSQL 17, chưa có pgvector). Chưa có tầng Service tách biệt, hầu hết logic nghiệp vụ quan trọng đều bị gắn chặt (coupled) trong các lớp `ModelAdmin` của Django Admin.

---

### 1.2 Hệ Thống Phân Quyền & RBAC Hiện Có (Existing Permissions)

Quy chế phân quyền trong codebase hiện tại hoạt động dựa trên 3 tầng phân tầng:

1. **Django Model Permissions tiêu chuẩn:**
   * Quản lý CRUD thông qua `auth.Permission` dạng `<app_label>.<action>_<model>`:
     * `crm.view_request`, `crm.add_request`, `crm.change_request`, `crm.delete_request`
     * `crm.view_deal`, `crm.add_deal`, `crm.change_deal`, `crm.delete_deal`
     * `crm.view_contact`, `crm.add_contact`, `crm.change_contact`
     * `tasks.view_task`, `tasks.add_task`, `tasks.change_task`
     * `help.view_paragraph`, `help.change_paragraph`
2. **Vai trò người dùng theo Nhóm (Role Groups):**
   * Được trích xuất và gán động vào đối tượng `request.user` tại [`common/utils/usermiddleware.py:80`](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/common/utils/usermiddleware.py#L80):
     * `is_superoperator`: Quản trị viên cấp cao có quyền trên mọi phòng ban.
     * `is_operator`: Nhân viên trực tổng đài / tiếp nhận yêu cầu trong phạm vi phòng ban (`department_id`).
     * `is_chief`: Trưởng bộ phận / Trưởng phòng phụ trách phê duyệt.
     * `is_manager`: Nhân viên kinh doanh trực tiếp quản lý Deal và khách hàng.
     * `is_accountant`: Kế toán phụ trách thanh toán.
3. **Phân quyền cấp độ Đối tượng (Object-level Permissions):**
   * Được hiện thực hóa tại hàm cốt lõi [`crm/utils/clarify_permission.py:6`](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/crm/utils/clarify_permission.py#L6):
     ```python
     def clarify_permission(request: WSGIRequest, obj: Any) -> bool:
         if any((request.user.is_chief, request.user.is_superoperator, request.user.is_superuser)):
             return True
         if request.user.is_operator and obj.department_id == request.user.department_id:
             return True
         if hasattr(obj, 'owner'):
             if request.user == obj.owner:
                 return True
             if hasattr(obj, 'co_owner') and request.user in (obj.owner, obj.co_owner):
                 return True
         return False
     ```
   * **Ràng buộc bất biến:** Mọi bản ghi thừa kế từ [`Base1`](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/common/models.py#L65) đều bắt buộc `owner` phải thuộc về `department` tương ứng ([`common/models.py:78`](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/common/models.py#L78)).

---

### 1.3 Luồng Nghiệp Vụ Hiện Tại: Request → Deal (AS-IS Workflow)

Tại [`crm/site/requestadmin.py:256`](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/crm/site/requestadmin.py#L256), hàm `save_model` của `RequestAdmin` đang ôm đồm toàn bộ logic chuyển đổi:
* Khi nhân viên bấm `_create-deal` trên giao diện Django Admin:
  1. Gọi `parse_contacts_name(obj)` để tách `first_name`, `last_name`.
  2. Tự động kiểm tra heuristic `obj.get_or_create_contact_or_lead()` ([`crm/models/request.py:172`](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/crm/models/request.py#L172)).
  3. Tự động liên kết `Company` nếu tìm thấy Contact cũ.
  4. Đổi cờ `obj.pending = False`, gán `obj.owner = request.user`.
  5. Điều hướng sang form tạo Deal mới với các tham số URL được nhồi nhét thô.
* **Điểm yếu nghiêm trọng:** Toàn bộ logic phụ thuộc vào các cờ POST (`'_create-deal' in request.POST`), giao diện bị reload toàn trang, nhân viên phải mở 3-4 màn hình để kiểm tra chéo trùng lặp dữ liệu, không có gợi ý thông minh về sản phẩm phù hợp hay lịch sử khách hàng.

---

## 2. KIẾN TRÚC HỆ THỐNG MULTI-AGENT (TO-BE ARCHITECTURE)

Hệ thống được thiết kế theo nguyên lý **"Tự chủ trong ranh giới đóng (Bounded Autonomy)"**: Tách biệt tuyệt đối giữa **Tầng điều khiển tất định (Django Control Plane)** và **Khối óc suy luận phi tất định (LangGraph Sidecar)**.

```mermaid
flowchart TB
    subgraph Frontend["TẦNG TRÌNH DIỄN (FRONTEND / SPA)"]
        UI["Request / Deal View"]
        ObsPill["Observability Pill\n(Streaming State / Log Gập)"]
        ProposalCard["Action Proposal Card\n(Inline Editable + HITL Approval)"]
    end

    subgraph DjangoCP["DJANGO CONTROL PLANE (BUSINESS TRUTH & SECURITY GATE)"]
        Ingress["API Ingress & JWT/Session Auth"]
        Agent0["AGENT 0: Deterministic Policy & Audit Gate\n(Verdicts: BLOCKED, REQUIRE_APPROVAL, ALLOW_BOUNDED)"]
        Agent1["AGENT 1: Orchestrator / Run Manager\n(Impersonation Context, Thread State)"]
        Ledger["Execution Ledger & Idempotency Store\n(UNIQUE: run_id, tool_call_id)"]
        
        subgraph DomainServices["Tầng Dịch Vụ Nghiệp Vụ Tách Biệt (Domain Services)"]
            ReqService["RequestConversionService"]
            DealService["DealLifecycleService"]
            TaskService["TaskManagementService"]
        end
        
        subgraph GraphRAG_Engine["GraphRAG Knowledge Engine"]
            ACLFilter["Pre-retrieval ACL Filter"]
            HybridRetriever["Hybrid Vector (pgvector) + 1-2 Hop Graph Traversal"]
            CitationValidator["Citation & Source Revision Gate"]
        end
    end

    subgraph Sidecar["AI RUNTIME SIDECAR (LANGGRAPH - ZERO DB ACCESS)"]
        LGraph["LangGraph StateGraph\n(thread_id = AgentRun UUID)"]
        Node2["Node: Knowledge (Agent 2)"]
        Node3["Node: Operations (Agent 3)"]
        Node4["Node: Sales Intelligence (Agent 4)"]
        Checkpointer["PostgreSQL Checkpointer DB\n(Isolated State Store)"]
    end

    subgraph Database["POSTGRESQL 17 + PGVECTOR"]
        CRM_DB[(CRM Core Tables:\nRequests, Deals, Contacts)]
        Agent_DB[(Agent Tables:\nagent_runs, action_proposals, execution_ledger)]
        Graph_DB[(GraphRAG Tables:\ngraph_entities, graph_relations, graph_chunks)]
    end

    UI -->|1. Kích hoạt Run| Ingress
    Ingress --> Agent0
    Agent0 -->|2. Cấp phép Ingress| Agent1
    Agent1 -->|3. POST /internal/invoke (Sanitized Context)| LGraph
    
    LGraph -.->|4. SSE Streaming Progress| ObsPill
    Node2 <-->|5. Call Read Tool: search_graphrag| GraphRAG_Engine
    GraphRAG_Engine --> ACLFilter
    ACLFilter --> HybridRetriever
    HybridRetriever --> CitationValidator
    CitationValidator --> Graph_DB
    
    Node3 <-->|6. Call Read Tool: check_duplicates| ReqService
    ReqService --> CRM_DB
    
    Node3 -->|7. Submit Proposal| Agent1
    Agent1 -->|8. Lưu Proposal & WAITING_HUMAN| Agent_DB
    LGraph -->|9. interrupt()| Checkpointer
    
    Agent_DB -.->|10. Render Proposal| ProposalCard
    ProposalCard -->|11. User Approve| Ingress
    Ingress --> Agent0
    Agent0 -->|12. Validate Policy| Ledger
    Ledger -->|13. Atomic Execution| DomainServices
    DomainServices --> CRM_DB
    Ledger -->|14. Resume Graph| LGraph
```

### 2.1 Ranh Giới Bảo Mật Cốt Lõi (Core Invariants)
1. **Zero DB Access:** Sidecar chạy hoàn toàn không có thông tin kết nối (connection string) vào Database nghiệp vụ CRM. Mọi dữ liệu đọc/ghi đều thông qua Django Internal REST API.
2. **Impersonation Context:** Mọi yêu cầu từ Sidecar gọi về Django đều mang `run_id` và token đại diện cho người dùng kích hoạt. Django Agent 0 xác thực quyền của chính người dùng đó trước khi cho phép công cụ thực thi.
3. **Execution Ledger (Tính Lũy Nghiệm):** Bảng sổ cái thực thi lưu trữ khóa duy nhất `(run_id, tool_call_id)` đảm bảo mọi thao tác ghi chỉ được commit đúng 1 lần, chống double-click và network retry.
4. **Cơ chế Đóng An Toàn (Fail-Closed):** Nếu tài liệu hết hạn, thiếu trích dẫn, hoặc không tìm thấy bằng chứng, Agent 2/4 lập tức trả về `NO_RELEVANT_KNOWLEDGE` hoặc đề xuất chuyển tiếp chuyên viên (Human Handoff), tuyệt đối không suy đoán.

---

## 3. CHI TIẾT TRIỂN KHAI TỪNG AGENT (AGENTS 0 - 4)

---

### AGENT 0: POLICY & AUDIT (CHÍNH SÁCH & KIỂM TOÁN TIỀN ĐỊNH)

#### 1. Mục Đích & Vị Trí
Agent 0 là một **Deterministic Policy Service** viết bằng Python thuần túy chạy trong Django Control Plane. Agent 0 nằm ngoài LangGraph, đóng vai trò là "người gác cổng" tối cao kiểm duyệt mọi đề xuất (`ActionProposal`) trước khi chúng được lưu hoặc thực thi.

#### 2. Phán Quyết (Verdicts) & Quy Tắc
* `BLOCKED`: Hành động vi phạm chính sách bảo mật, vượt quyền phòng ban hoặc cố gắng thay đổi các trường cấm (ví dụ: tự động đánh dấu thanh toán, xóa deal).
* `REQUIRE_APPROVAL`: Áp dụng cho 100% các hành động thay đổi dữ liệu nghiệp vụ (Mutation) trong Giai đoạn I: tạo Deal, chuyển đổi Request, đổi chủ sở hữu, gán Task.
* `ALLOW_BOUNDED`: Chỉ áp dụng cho các hành động đọc dữ liệu hoặc các hành vi rủi ro cực thấp đã được cấu hình trong registry tĩnh.
* `NEEDS_ATTENTION`: Xảy ra khi hệ quả sau thực thi không rõ ràng (ví dụ: DB timeout sau khi ghi outbox), dừng mọi retry tự động và báo cho nhân viên vận hành.

#### 3. Database Schema (PostgreSQL DDL)
```sql
-- Bảng lưu trữ quyết định chính sách của Agent 0
CREATE TABLE agent_policy_decisions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    run_id UUID NOT NULL,
    proposal_id UUID,
    actor_id INT NOT NULL REFERENCES auth_user(id),
    department_id INT REFERENCES auth_group(id),
    action_name VARCHAR(100) NOT NULL,
    verdict VARCHAR(30) NOT NULL CHECK (verdict IN ('BLOCKED', 'REQUIRE_APPROVAL', 'ALLOW_BOUNDED', 'NEEDS_ATTENTION')),
    reason_code VARCHAR(100) NOT NULL,
    violation_details JSONB DEFAULT '{}'::jsonb,
    evaluated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_policy_actor FOREIGN KEY (actor_id) REFERENCES auth_user(id)
);

CREATE INDEX idx_policy_run ON agent_policy_decisions(run_id);
CREATE INDEX idx_policy_verdict ON agent_policy_decisions(verdict);

-- Bảng Sổ cái thực thi (Execution Ledger) đảm bảo Idempotency
CREATE TABLE agent_execution_ledger (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    run_id UUID NOT NULL,
    tool_call_id VARCHAR(100) NOT NULL,
    action_name VARCHAR(100) NOT NULL,
    actor_id INT NOT NULL REFERENCES auth_user(id),
    status VARCHAR(30) NOT NULL CHECK (status IN ('CLAIMED', 'COMPLETED', 'FAILED', 'NEEDS_ATTENTION')),
    payload_hash VARCHAR(64) NOT NULL,
    response_data JSONB DEFAULT '{}'::jsonb,
    error_message TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    completed_at TIMESTAMP WITH TIME ZONE,
    CONSTRAINT uq_run_tool_call UNIQUE (run_id, tool_call_id)
);

CREATE INDEX idx_ledger_status ON agent_execution_ledger(status);
```

#### 4. Backend APIs & Python Service
```python
# common/services/policy_engine.py
class PolicyVerdict(Enum):
    BLOCKED = "BLOCKED"
    REQUIRE_APPROVAL = "REQUIRE_APPROVAL"
    ALLOW_BOUNDED = "ALLOW_BOUNDED"
    NEEDS_ATTENTION = "NEEDS_ATTENTION"

class Agent0PolicyEngine:
    STATIC_DENY_MUTATIONS = {
        'crm.delete_deal', 'crm.delete_request', 'crm.record_payment_won'
    }

    @classmethod
    def evaluate(cls, actor, action: str, target_obj: Any, payload: dict) -> PolicyVerdict:
        # 1. Kiểm tra quyền cơ bản qua Django permissions
        required_perm = ACTION_PERM_MAP.get(action)
        if required_perm and not actor.has_perm(required_perm):
            return PolicyVerdict.BLOCKED

        # 2. Kiểm tra phân quyền đối tượng và phòng ban
        if target_obj and not clarify_permission_internal(actor, target_obj):
            return PolicyVerdict.BLOCKED

        # 3. Chặn các thao tác trong danh sách cấm tuyệt đối
        if action in cls.STATIC_DENY_MUTATIONS:
            return PolicyVerdict.BLOCKED

        # 4. Phase I: Mọi thao tác ghi đều bắt buộc phải qua phê duyệt
        if action.startswith('mutate_') or action.startswith('convert_'):
            return PolicyVerdict.REQUIRE_APPROVAL

        return PolicyVerdict.ALLOW_BOUNDED
```

---

### AGENT 1: ORCHESTRATOR (ĐIỀU PHỐI INGRESS & VÒNG ĐỜI RUN)

#### 1. Mục Đích & Vị Trí
Agent 1 quản lý toàn bộ vòng đời của một phiên làm việc AI (`AgentRun`), đóng gói ngữ cảnh đã làm sạch (sanitized context), kích hoạt đồ thị LangGraph, tiếp nhận ngắt (`interrupt()`), và điều phối luồng phê duyệt từ người dùng.

#### 2. Database Schema (PostgreSQL DDL)
```sql
-- Bảng quản lý các phiên chạy của Agent
CREATE TABLE agent_runs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    actor_id INT NOT NULL REFERENCES auth_user(id),
    department_id INT REFERENCES auth_group(id),
    source_channel VARCHAR(50) NOT NULL DEFAULT 'WEB_UI',
    target_model VARCHAR(50) NOT NULL,
    target_id INT NOT NULL,
    status VARCHAR(30) NOT NULL CHECK (status IN ('PENDING', 'RUNNING', 'WAITING_APPROVAL', 'COMPLETED', 'FAILED', 'NEEDS_ATTENTION')),
    token_budget INT DEFAULT 15000,
    tokens_used INT DEFAULT 0,
    error_message TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_agent_runs_actor ON agent_runs(actor_id);
CREATE INDEX idx_agent_runs_status ON agent_runs(status);

-- Bảng lưu trữ đề xuất hành động (Action Proposals) do Agent sinh ra
CREATE TABLE action_proposals (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    run_id UUID NOT NULL REFERENCES agent_runs(id) ON DELETE CASCADE,
    tool_call_id VARCHAR(100) NOT NULL,
    action VARCHAR(100) NOT NULL,
    payload JSONB NOT NULL,
    risk_level VARCHAR(20) NOT NULL CHECK (risk_level IN ('LOW', 'MEDIUM', 'HIGH')),
    status VARCHAR(30) NOT NULL CHECK (status IN ('PROPOSED', 'APPROVED', 'REJECTED', 'EXECUTED')),
    approved_by_id INT REFERENCES auth_user(id),
    rejection_reason TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    resolved_at TIMESTAMP WITH TIME ZONE
);

CREATE INDEX idx_proposals_run ON action_proposals(run_id);
CREATE INDEX idx_proposals_status ON action_proposals(status);
```

#### 3. Backend APIs Spec (Public Ingress)
* **Endpoint 1: Khởi tạo Run**
  * `POST /api/v1/ai/runs/`
  * **Headers:** `Authorization: Bearer <JWT_TOKEN>`
  * **Request Body:**
    ```json
    {
      "target_model": "crm.Request",
      "target_id": 1042,
      "intent": "TRIAGE_AND_CONVERT"
    }
    ```
  * **Response (201 Created):**
    ```json
    {
      "run_id": "8a3d4f12-7b2c-49a3-9e12-32a45b7890cd",
      "status": "PENDING",
      "created_at": "2026-10-02T20:30:00Z"
    }
    ```
* **Endpoint 2: SSE Stream tiến độ suy luận**
  * `GET /api/v1/ai/runs/{run_id}/stream/`
  * **Response (Content-Type: text/event-stream):**
    ```text
    event: thinking
    data: {"step": "SCAN_DUPLICATES", "message": "Đang kiểm tra trùng lặp thông tin khách hàng..."}

    event: tool_call
    data: {"tool": "crm_check_duplicates", "status": "COMPLETED", "matched": 1}

    event: waiting_approval
    data: {"proposal_id": "prop_112233", "action": "convert_request_to_deal", "summary": "Chuyển đổi thành Deal 45,000,000 đ cho CTCP VinaTech"}
    ```
* **Endpoint 3: Phê duyệt đề xuất (Human-in-the-Loop Resume)**
  * `POST /api/v1/ai/runs/{run_id}/proposals/{proposal_id}/approve/`
  * **Request Body (cho phép ghi đè tham số inline):**
    ```json
    {
      "decision": "APPROVED",
      "modified_payload": {
        "deal_amount": 45000000,
        "next_step": "Gọi điện demo tính năng phân quyền chi nhánh"
      }
    }
    ```
  * **Response (200 OK):**
    ```json
    {
      "status": "COMPLETED",
      "deal_id": 502,
      "task_id": 301,
      "message": "Đã chuyển đổi Request #1042 thành Deal #502 thành công."
    }
    ```

---

### AGENT 2: GRAPHRAG KNOWLEDGE (TRUY XUẤT TRI THỨC ĐỒ THỊ)

#### 1. Mục Đích & Vị Trí
Agent 2 là **Core Knowledge Engine** xử lý truy xuất tài liệu trợ giúp ([`help.Paragraph`](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/help/models.py#L89)) và sản phẩm/chính sách ([`crm.Product`](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/crm/models/product.py#L29)). Khác với RAG phẳng thông thường, Agent 2 kết hợp vector embedding với đồ thị thực thể-quan hệ 1-2 bước nhảy (1-2 hop traversal) trên PostgreSQL pgvector.

#### 2. Database Schema (PostgreSQL 17 + pgvector DDL)
```sql
CREATE EXTENSION IF NOT EXISTS vector;

-- Quản lý các phiên Index (Blue / Green Deployment)
CREATE TABLE knowledge_index_runs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    slot VARCHAR(10) NOT NULL CHECK (slot IN ('BLUE', 'GREEN')),
    model_name VARCHAR(100) NOT NULL DEFAULT 'text-embedding-004',
    dimensions INT NOT NULL DEFAULT 768,
    status VARCHAR(30) NOT NULL CHECK (status IN ('BUILDING', 'VALIDATING', 'ACTIVE', 'RETIRED')),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Con trỏ chỉ mục Active (CAS Pointer)
CREATE TABLE knowledge_active_pointers (
    scope VARCHAR(50) PRIMARY KEY,
    active_run_id UUID NOT NULL REFERENCES knowledge_index_runs(id),
    version INT NOT NULL DEFAULT 1,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Bảng Chunks chứa Vector Embeddings
CREATE TABLE graph_chunks (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    index_run_id UUID NOT NULL REFERENCES knowledge_index_runs(id) ON DELETE CASCADE,
    source_model VARCHAR(50) NOT NULL, -- 'help.Paragraph' hoặc 'crm.Product'
    source_id INT NOT NULL,
    source_revision VARCHAR(64) NOT NULL,
    text_content TEXT NOT NULL,
    embedding vector(768),
    access_labels JSONB DEFAULT '[]'::jsonb, -- ACL: department_ids, group_names
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- HNSW Vector Index tối ưu Cosine Similarity
CREATE INDEX idx_chunks_hnsw_cosine ON graph_chunks 
USING hnsw (embedding vector_cosine_ops)
WITH (m = 16, ef_construction = 64);

CREATE INDEX idx_chunks_source ON graph_chunks(source_model, source_id);

-- Bảng Thực Thể Tri Thức (Entities)
CREATE TABLE graph_entities (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    index_run_id UUID NOT NULL REFERENCES knowledge_index_runs(id) ON DELETE CASCADE,
    name VARCHAR(255) NOT NULL,
    entity_type VARCHAR(50) NOT NULL, -- 'PRODUCT', 'POLICY', 'SLA', 'REQUIREMENT'
    description TEXT,
    embedding vector(768),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_entities_hnsw ON graph_entities 
USING hnsw (embedding vector_cosine_ops)
WITH (m = 16, ef_construction = 64);

-- Bảng Quan Hệ Đồ Thị (Relationships)
CREATE TABLE graph_relations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    index_run_id UUID NOT NULL REFERENCES knowledge_index_runs(id) ON DELETE CASCADE,
    source_entity_id UUID NOT NULL REFERENCES graph_entities(id) ON DELETE CASCADE,
    target_entity_id UUID NOT NULL REFERENCES graph_entities(id) ON DELETE CASCADE,
    relation_type VARCHAR(50) NOT NULL, -- 'COMPATIBLE_WITH', 'REQUIRES', 'GOVERNED_BY', 'SUPERSEDES'
    weight FLOAT DEFAULT 1.0,
    evidence_chunk_id UUID REFERENCES graph_chunks(id)
);

CREATE INDEX idx_rel_source ON graph_relations(source_entity_id);
CREATE INDEX idx_rel_target ON graph_relations(target_entity_id);
```

#### 3. Quy Trình Truy Xuất Lai 4 Bước (Hybrid Retrieval Pattern)
Khi Agent 4 hoặc Agent 3 cần tra cứu tài liệu:
1. **Pre-retrieval ACL Filtering:** Lọc chỉ những chunk có `access_labels` trùng với phòng ban của `request.user`. Loại trừ 100% tài liệu nháp (`draft=True`) hoặc chưa xác minh (`verification_required=True`).
2. **Hybrid Vector Search:** Tìm Top-K chunks tương đồng qua khoảng cách cosine (`<=>`).
3. **1-2 Hop Graph Traversal:** Dùng PostgreSQL Common Table Expressions (CTE) để mở rộng ngữ cảnh quan hệ:
```sql
WITH RECURSIVE entity_neighbors AS (
    -- Bước khởi tạo: Các thực thể gắn trực tiếp với chunk tìm được
    SELECT ge.id, ge.name, ge.entity_type, 1 AS depth, gr.relation_type, gr.target_entity_id
    FROM graph_entities ge
    JOIN graph_relations gr ON ge.id = gr.source_entity_id
    WHERE ge.name IN ('CloudCRM Pro', 'Chiết khấu quý 4')
    
    UNION ALL
    
    -- Bước đệ quy: Mở rộng 1-2 hop quan hệ
    SELECT target.id, target.name, target.entity_type, en.depth + 1, r2.relation_type, r2.target_entity_id
    FROM graph_entities target
    JOIN entity_neighbors en ON en.target_entity_id = target.id
    JOIN graph_relations r2 ON target.id = r2.source_entity_id
    WHERE en.depth < 2
)
SELECT DISTINCT name, entity_type, relation_type FROM entity_neighbors;
```
4. **Post-verification & Citation Schema:** Đóng gói bằng chứng bất biến trả về cho LLM:
```json
{
  "citation_id": "cit_20261002_001",
  "source_model": "help.Paragraph",
  "source_id": 89,
  "source_revision": "sha256_b4c891a...",
  "graph_path": ["Product:CloudCRM_Pro", "GOVERNED_BY", "Policy:ChinhSachChietKhau_50Users"],
  "safe_snippet": "Khách hàng đăng ký gói CloudCRM Pro từ 50 tài khoản trở lên được chiết khấu 10%...",
  "verified_at": "2026-10-02T20:30:00Z"
}
```

---

### AGENT 3: CRM OPERATIONS (VẬN HÀNH DỮ LIỆU & TRIAGE REQUEST)

#### 1. Mục Đích & Vị Trí
Agent 3 chịu trách nhiệm tự động hóa các tác vụ vận hành tốn thời gian: Khử trùng lặp Request (Deduplication), tìm kiếm Contact/Company liên kết, và sinh đề xuất chuyển đổi Request thành Deal (Conversion Proposal).

#### 2. Bóc Tách Domain Service Khỏi ModelAdmin
Thay vì nhồi nhét logic trong `RequestAdmin.save_model` ([`crm/site/requestadmin.py:256`](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/crm/site/requestadmin.py#L256)), tạo service tách biệt:

```python
# crm/services/request_conversion_service.py
from django.db import transaction
from crm.models import Request, Deal, Contact, Company
from tasks.models import Task

class RequestConversionService:
    @classmethod
    @transaction.atomic
    def convert_to_deal(cls, actor, request_obj: Request, deal_data: dict, task_data: dict = None) -> Deal:
        # 1. Khóa bản ghi Request chống race condition
        req = Request.objects.select_for_update().get(id=request_obj.id)
        if not req.pending:
            raise ValidationError("Request này đã được xử lý hoặc đã đóng.")

        # 2. Xử lý Contact và Company
        contact, company = cls._resolve_or_create_entities(req, deal_data)

        # 3. Tạo Deal mới
        deal = Deal.objects.create(
            name=deal_data['name'],
            owner=actor,
            department=actor.department,
            stage=deal_data.get('stage'),
            next_step=deal_data.get('next_step', ''),
            next_step_date=deal_data.get('next_step_date'),
            description=f"Chuyển đổi từ Request #{req.id}. {deal_data.get('notes', '')}"
        )
        deal.add_to_workflow(f"Tạo tự động từ Request #{req.id} bởi {actor.username}")

        # 4. Tạo Follow-up Task nếu có
        if task_data:
            Task.objects.create(
                name=task_data['name'],
                owner=actor,
                department=actor.department,
                deadline_date=task_data['deadline_date'],
                deal=deal
            )

        # 5. Đóng Request
        req.pending = False
        req.owner = actor
        req.deal = deal
        req.save()

        return deal
```

#### 3. Tool APIs cho LangGraph Gọi
* **Read Tool:** `crm_check_duplicates(email, phone, company_name)`
  * *Input:* `{ "email": "a.nguyen@vinaservice.vn", "phone": "0912345678" }`
  * *Output:*
    ```json
    {
      "is_duplicate": true,
      "exact_matches": [
        {"entity": "Contact", "id": 88, "name": "Nguyễn Văn A", "company": "CTCP VinaService"}
      ],
      "heuristic_score": 0.95
    }
    ```
* **Write Tool (Tạo Proposal):** `crm_propose_deal_conversion`
  * *Input:* `request_id`, `deal_name`, `deal_amount`, `contact_id`, `company_id`.
  * *Behavior:* Không ghi trực tiếp vào DB, tạo một `ActionProposal` trạng thái `PROPOSED` và gửi tín hiệu `interrupt()` tới LangGraph.

---

### AGENT 4: SALES INTELLIGENCE (ĐIỂM SỐ TIỀM NĂNG & NEXT BEST ACTION)

#### 1. Mục Đích & Vị Trí
Agent 4 đóng vai trò **Cố vấn Bán hàng (Sales Advisor)** ở chế độ **CHỈ ĐỌC (Read-Only)**. Agent 4 không bao giờ được phép tự đóng deal, tự thay đổi số tiền hay tự ý đổi giai đoạn giao dịch. Nó phân tích dữ liệu lịch sử và trích dẫn tri thức sản phẩm từ Agent 2 để:
1. Đánh giá mức độ tiềm năng (Lead Scoring).
2. Đề xuất hành động tiếp theo tối ưu nhất (Next Best Action - NBA).
3. Đưa ra các cảnh báo rủi ro (Risk Warnings) có khả năng giải thích (Explainable AI).

#### 2. Database Schema (PostgreSQL DDL)
```sql
-- Bảng lưu trữ chỉ dẫn và điểm số bán hàng có giải trình
CREATE TABLE sales_intelligence_insights (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    run_id UUID NOT NULL REFERENCES agent_runs(id) ON DELETE CASCADE,
    target_model VARCHAR(50) NOT NULL, -- 'crm.Lead' hoặc 'crm.Deal'
    target_id INT NOT NULL,
    lead_score FLOAT NOT NULL CHECK (lead_score >= 0.0 AND lead_score <= 100.0),
    confidence_level VARCHAR(20) NOT NULL CHECK (confidence_level IN ('HIGH', 'MEDIUM', 'LOW', 'UNKNOWN')),
    scoring_factors JSONB NOT NULL, -- Mức độ đóng góp của từng yếu tố
    next_best_action TEXT NOT NULL,
    suggested_step_date DATE,
    citations JSONB DEFAULT '[]'::jsonb, -- Trích dẫn từ Agent 2
    model_version VARCHAR(50) NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_sales_target ON sales_intelligence_insights(target_model, target_id);
```

#### 3. Output DTO Mẫu (Explainable Scoring & NBA)
```json
{
  "lead_score": 85.5,
  "confidence_level": "HIGH",
  "scoring_factors": [
    {"factor": "Quy mô công ty > 50 nhân sự", "weight": "+25 điểm", "evidence": "crm.Company:88"},
    {"factor": "Khách hàng cũ từng mua gói Support", "weight": "+30 điểm", "evidence": "crm.Deal:401"},
    {"factor": "Thời gian phản hồi < 15 phút", "weight": "+15 điểm", "evidence": "crm.Request:1042"},
    {"factor": "Chưa có quyết định ngân sách rõ ràng", "weight": "-10 điểm", "evidence": "notes"}
  ],
  "next_best_action": "Tổ chức cuộc họp Demo trực tuyến tập trung vào phân quyền chi nhánh",
  "suggested_step_date": "2026-10-04",
  "product_fit_citations": [
    {
      "product_name": "CloudCRM Enterprise",
      "citation_id": "cit_20261002_001",
      "reason": "Phù hợp hoàn hảo với yêu cầu phân chia dữ liệu theo 3 chi nhánh của khách hàng."
    }
  ]
}
```

---

## 4. THIẾT KẾ GIAO DIỆN & TRẢI NGHIỆM NGƯỜI DÙNG (UI/UX SPECIFICATION)

Để thay thế hoàn toàn giao diện biểu mẫu thủ công truyền thống, giao diện người dùng được nâng cấp thành **AI Co-pilot Workspace** chuẩn mực (Warm Monochrome, viền mảnh 1px, không AI Slop, bố cục 2 cột).

### 4.1 Wireframe Bố Cục Không Gian Làm Việc (Copilot Split-View)

```text
+----------------------------------------------------------------------------------------------------+
| CRM > Yêu Cầu (Requests) > #1042 - "Cần tư vấn triển khai CRM cho 50 users"       [Trạng thái: Mới] |
+----------------------------------------------------------------------------------------------------+
| BẢN GHI CRM GỐC (Trái - 60%)                      | AI COPILOT WORKSPACE (Phải - 40%)              |
|                                                  |                                                |
| Người liên hệ: Nguyễn Văn A                      | [v] Tiến trình suy luận AI (3 bước hoàn tất)    |
| Email: a.nguyen@vinaservice.vn                   |  (•) Đọc nội dung Request #1042                |
| Số điện thoại: 0912.345.xxx                      |  (•) Đối soát Contact cũ: CTCP VinaService     |
| Công ty: CTCP VinaService                        |  (•) Tra cứu GraphRAG: Gói CloudCRM Pro        |
| Nội dung: "Bên mình đang dùng Excel, cần chuyển  | ---------------------------------------------- |
| đổi sang CRM có tính năng phân quyền chi nhánh.  | 🎯 ĐIỂM TIỀM NĂNG: 85.5/100 (Độ tin cậy: CAO)  |
| Dự kiến triển khai trong tháng tới."             | [!] Điểm cộng: Khách hàng quen, quy mô lớn     |
|                                                  | ---------------------------------------------- |
| Ngày nhận: 02/10/2026                            | +-- ĐỀ XUẤT HÀNH ĐỘNG (ACTION PROPOSAL) -----+ |
| Nguồn: Form Website                              | | Hành động: Chuyển đổi thành Deal           |
|                                                  | |                                            |
|                                                  | | 1. Tên Deal:                               |
|                                                  | |    [ Deal CRM - CTCP VinaService         ] |
|                                                  | | 2. Gói sản phẩm đề xuất:                  |
|                                                  | |    [ CloudCRM Pro (Chiết khấu 10%)       ] |
|                                                  | | 3. Giá trị dự kiến (đã chiết khấu):       |
|                                                  | |    [ 45,000,000 đ                        ] |
|                                                  | | 4. Người phụ trách:                        |
|                                                  | |    [ Trần Thị B (Sales Phụ Trách)        ] |
|                                                  | | 5. Công việc tiếp theo (Task):             |
|                                                  | |    [x] Gọi demo tính năng phân quyền       |
|                                                  | |    Hạn chót: [ 03/10/2026 14:00 ]          |
|                                                  | +--------------------------------------------+ |
|                                                  | [ Sửa chi tiết ]  [ Từ chối ]  [ PHÊ DUYỆT NGAY ]|
+----------------------------------------------------------------------------------------------------+
```

### 4.2 Đặc Tả Kỹ Thuật Các UI Components Cốt Lõi

1. **`ObservabilityPill` Component:**
   * Hiển thị trạng thái động của LangGraph runtime theo thời gian thực (qua SSE).
   * Có 4 trạng thái thị giác: `Idle` (xám nhạt), `Thinking` (xanh pastel với hiệu ứng pulsing nhẹ), `WaitingApproval` (vàng hổ phách), `Completed` (xanh lục).
   * Khi click vào, mở ra Accordion hiển thị chi tiết các tool đã gọi kèm thời gian thực thi (ví dụ: `crm_check_duplicates (120ms)`).
2. **`ActionProposalCard` Component:**
   * Hiển thị nội dung đề xuất có cấu trúc thay vì Markdown văn bản thô.
   * **Inline Editable Fields:** Nhân viên Sales có thể click trực tiếp vào các ô `Giá trị dự kiến` hoặc `Tên Deal` để sửa đổi tức thì trước khi phê duyệt.
   * **Citation Tooltip:** Di chuột vào tên gói sản phẩm sẽ hiển thị popover trích dẫn chính sách lấy từ GraphRAG ([`help.Paragraph:89`](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/help/models.py#L89)) kèm mã băm phiên bản để người dùng tin tưởng tuyệt đối.
3. **`ApprovalActionBar` Component:**
   * Nút thứ cấp: `[Từ chối / Yêu cầu phân tích lại]` (Secondary ghost button).
   * Nút chính: `[Phê duyệt & Áp dụng]` (Primary solid button).
   * **Idempotent Click Handling:** Khi bấm, nút ngay lập tức bị vô hiệu hóa (`disabled`) kèm spinner loading để ngăn double-click.

---

## 5. MA TRẬN SO SÁNH: CRM TRUYỀN THỐNG vs. MULTI-AGENT CRM

| Use Case Nghiệp Vụ | CRM Truyền Thống (AS-IS) | CRM Có Multi-AI Agent (TO-BE) | Giá Trị Cải Tiến Vượt Trội |
| :--- | :--- | :--- | :--- |
| **1. Tiếp nhận & Phân loại Lead/Request** | Nhân viên mở từng Request, đọc text thủ công, copy-paste email/phone sang tab khác để tìm xem khách hàng đã tồn tại chưa. | **Agent 3** tự động gọi Read Tool kiểm tra trùng lặp trên cả Lead, Contact và Company; tự động khớp với tỷ lệ tương đồng chính xác. | Tiết kiệm **80% thời gian** sàng lọc ban đầu; loại bỏ 100% tình trạng tạo trùng lặp dữ liệu khách hàng. |
| **2. Chuyển đổi Request → Deal** | Nhân viên bấm nút `_create-deal`, mở form tạo Deal 20 trường thông tin, tự điền tên, tự tính toán giá trị, tự gán phòng ban thủ công. | **Agent 3 & 4** kết hợp sinh một **Action Proposal Card** hoàn chỉnh (đã điền sẵn tên, liên kết công ty, gói đề xuất, hạn chót task); nhân viên chỉ cần rà soát và bấm **"Phê duyệt"**. | Giảm thời gian thao tác từ **4 phút** xuống **15 giây** mỗi giao dịch; dữ liệu được điền chuẩn hóa theo đúng quy chế bán hàng. |
| **3. Định giá & Lựa chọn Sản phẩm** | Nhân viên tự lục tìm tài liệu PDF/Excel bảng giá ngoài máy tính để xem gói nào phù hợp và chính sách chiết khấu hiện hành là gì. | **Agent 2 (GraphRAG)** truy xuất đồ thị sản phẩm-chính sách, đối chiếu điều kiện quy mô để đưa ra gói tối ưu kèm trích dẫn điều khoản bảo hành/SLA minh bạch. | Triệt tiêu hoàn toàn lỗi tư vấn sai giá; bảo vệ biên lợi nhuận của doanh nghiệp; người mới vào làm việc đạt hiệu suất ngay. |
| **4. Đánh giá Tiềm năng & Hành động Tiếp theo (NBA)** | Phụ thuộc hoàn toàn vào cảm tính cá nhân của từng nhân viên; nhiều lead bị bỏ quên không được theo dõi tiếp. | **Agent 4** tính toán **Lead Score (0-100)** dựa trên ma trận yếu tố giải trình được; tự động đề xuất **Next Best Action** và tạo sẵn Task nhắc nhở. | Tăng tỷ lệ chuyển đổi (Conversion Rate); không bỏ sót bất kỳ khách hàng tiềm năng nào; trưởng phòng giám sát minh bạch. |

---

## 6. KẾ HOẠCH TRIỂN KHAI & MIGRATION SEQUENCE (PHASE I)

Lộ trình kỹ thuật được phân rã thành 5 giai đoạn tuần tự, đảm bảo hệ thống cũ vẫn vận hành ổn định 100% trong quá trình nâng cấp:

```mermaid
flowchart LR
    P1["GIAI ĐOẠN 1\n(Tuần 1-2)\nChuyển Đổi PostgreSQL 17\n& Cài Đặt pgvector"] --> P2["GIAI ĐOẠN 2\n(Tuần 3)\nBóc Tách Tầng\nDomain Services"]
    P2 --> P3["GIAI ĐOẠN 3\n(Tuần 4)\nXây Dựng Django\nControl Plane (Agent 0 & 1)"]
    P3 --> P4["GIAI ĐOẠN 4\n(Tuần 5-6)\nThiết Lập GraphRAG\n(Agent 2)"]
    P4 --> P5["GIAI ĐOẠN 5\n(Tuần 7-8)\nTích Hợp Operations\n& Sales (Agent 3 & 4)"]
```

### 6.1 Trình Tự Migration Chi Tiết
1. **Giai đoạn 1: Hạ Tầng Cơ Sở Dữ Liệu Đích (Phase 01):**
   * Chuyển đổi dữ liệu từ SQLite sang PostgreSQL 17.
   * Kích hoạt extension `CREATE EXTENSION IF NOT EXISTS vector;`.
   * Diễn tập quy trình backup/restore và dựng hàng rào chặn ghi (writer-fence).
2. **Giai đoạn 2: Tương Đương Dịch Vụ Nghiệp Vụ (Phase 02):**
   * Bóc tách các hàm `save_model` của `RequestAdmin` và `DealAdmin` thành `RequestConversionService` và `DealLifecycleService`.
   * Viết Characterisation Tests đảm bảo tính tương đương 1:1 với hành vi cũ của Django Admin.
3. **Giai đoạn 3: Tầng Điều Khiển & Sổ Cái Thực Thi (Phase 03 - 05):**
   * Triển khai các bảng `agent_runs`, `action_proposals`, `agent_execution_ledger`, `agent_policy_decisions`.
   * Hiện thực hóa Agent 0 (Policy Engine) và Agent 1 (Orchestrator).
   * Thiết lập kết nối mTLS giữa Django và LangGraph Sidecar.
4. **Giai đoạn 4: GraphRAG Knowledge Base (Phase 07):**
   * Tạo bảng `graph_chunks`, `graph_entities`, `graph_relations`.
   * Viết Celery Task bóc tách thực thể từ `help.Paragraph` và tính toán vector nhúng qua `text-embedding-004`.
   * Thiết lập chỉ mục HNSW và hoàn thiện API `search_graphrag` có bộ lọc Pre-retrieval ACL.
5. **Giai đoạn 5: Vận Hành Tác Vụ & Giao Diện Người Dùng (Phase 08 - 10):**
   * Nối Node LangGraph cho Agent 3 (Operations) và Agent 4 (Sales Intelligence).
   * Xây dựng giao diện Next.js SPA / Django Admin custom widget với Observability Pill và Action Proposal Card.
   * Chạy chế độ bóng (Shadow Mode) trong 2 tuần để kiểm chứng độ chính xác trước khi mở tính năng phê duyệt chính thức.

### 6.2 Chiến Lược Quay Lui & An Toàn (Rollback Strategy)
* **Circuit Breaker:** Đặt một cờ cấu hình `FEATURE_FLAG_AI_ASSISTANT = False`. Khi tắt cờ này, giao diện lập tức quay về form Django Admin truyền thống mà không làm gián đoạn bất kỳ thao tác nào của nhân viên.
* **Tách biệt dữ liệu:** Sổ cái thực thi và các bảng đề xuất nằm độc lập hoàn toàn với các bảng CRM chính. Nếu Sidecar bị sập, dữ liệu CRM gốc không bao giờ bị ảnh hưởng.
* **Xử lý Timeout:** Bất kỳ thao tác ghi nào bị timeout giữa Django và Database sẽ lập tức đánh dấu trạng thái `NEEDS_ATTENTION`, tuyệt đối cấm hệ thống tự động thử lại mù quáng (no blind retry).

---

## 7. BỘ KIỂM CHỨNG & DANH SÁCH TEST CASES (VERIFICATION CHECKLIST)

Bảng checklist dưới đây là tiêu chuẩn nghiệm thu bắt buộc (Definition of Done) trước khi đưa Phase I vào vận hành chính thức:

### 🛡️ 1. Kiểm Thử Bảo Mật & Phân Quyền (Agent 0 & RBAC)
- [ ] **TC-SEC-01 (Cross-department Denial):** Nhân viên phòng ban A không thể khởi tạo `AgentRun` hoặc xem đề xuất chuyển đổi Request thuộc phòng ban B.
- [ ] **TC-SEC-02 (Impersonation Gate):** Agent gọi tool `crm_convert_request_to_deal` với token của User không có quyền `crm.add_deal` -> Agent 0 lập tức trả về phán quyết `BLOCKED`.
- [ ] **TC-SEC-03 (Strict Deny Mutation):** LLM sinh payload chứa hành động cấm `mutate_delete_deal` -> Agent 0 chặn đứng và ghi log kiểm toán.
- [ ] **TC-SEC-04 (PII Redaction):** Kiểm tra log của LangGraph và bảng `agent_runs` đảm bảo thông tin số thẻ, mật khẩu và CCCD đã bị lọc sạch (redacted).

### ⚡ 2. Kiểm Thử Điều Phối & Lũy Nghiệm (Agent 1 & Execution Ledger)
- [ ] **TC-RUN-01 (Idempotent Double-Click):** Người dùng bấm nút "Phê duyệt" 2 lần liên tiếp trong 100ms -> Hệ thống chỉ thực thi ghi DB đúng 1 lần, request thứ 2 trả về kết quả đã lưu trong sổ cái mà không tạo Deal trùng.
- [ ] **TC-RUN-02 (Interrupt/Resume Cycle):** Graph tạm dừng tại điểm ngắt `WAITING_HUMAN`, server restart đột ngột -> Khi khởi động lại, đồ thị đọc Checkpoint từ Postgres và tiếp tục mượt mà.
- [ ] **TC-RUN-03 (Token Budget Ceiling):** Đồ thị chạy vượt quá 15,000 tokens -> Tự động dừng khẩn cấp và chuyển trạng thái sang `NEEDS_ATTENTION`.

### 📚 3. Kiểm Thử Tri Thức & Ảo Giác (Agent 2 GraphRAG)
- [ ] **TC-KB-01 (ACL Pre-filtering):** Người dùng thông thường hỏi chính sách nội bộ của Ban Giám đốc -> GraphRAG lọc bỏ tài liệu mật ngay từ tầng SQL, trả về `NO_RELEVANT_KNOWLEDGE`.
- [ ] **TC-KB-02 (Draft/Unverified Exclusion):** Tài liệu trong `help.Paragraph` có `draft=True` hoặc `verification_required=True` tuyệt đối không được xuất hiện trong kết quả tìm kiếm vector.
- [ ] **TC-KB-03 (1-2 Hop Graph Traversal):** Tìm kiếm thông tin sản phẩm "CloudCRM Pro" -> Trả về đúng quan hệ ràng buộc `GOVERNED_BY` chính sách chiết khấu tương ứng.
- [ ] **TC-KB-04 (Fail-Closed Integrity):** Sửa nội dung hoặc xóa một `Paragraph` -> Lượt tìm kiếm kế tiếp không trả về thông tin cũ (vô hiệu hóa tức thì).

### ⚙️ 4. Kiểm Thử Nghiệp Vụ Vận Hành (Agent 3 Operations)
- [ ] **TC-OP-01 (Exact Match Deduplication):** Gửi Request có email trùng với Contact #88 -> Agent 3 nhận diện chính xác và tự động gắn `contact_id: 88` vào đề xuất.
- [ ] **TC-OP-02 (No Side-effect on Proposal):** Agent 3 hoàn thành bước tạo đề xuất -> Xác nhận số lượng bản ghi trong bảng `crm_deal` và `crm_contact` không thay đổi trước khi có phê duyệt.
- [ ] **TC-OP-03 (Conversion Parity):** Sau khi phê duyệt đề xuất, Deal được tạo ra có đầy đủ các trường `owner`, `department`, `workflow` hoàn toàn tương đồng với thao tác trên Django Admin cũ.

### 📈 5. Kiểm Thử Trí Tuệ Bán Hàng & UI/UX (Agent 4 & Frontend)
- [ ] **TC-SL-01 (Explainable Scoring):** Điểm tiềm năng Lead Score luôn đi kèm danh sách trọng số các yếu tố đóng góp (Factor contributions), không xuất ra một con số vô căn cứ.
- [ ] **TC-SL-02 (Read-only Constraint):** Agent 4 tuyệt đối không thể tự động thay đổi giai đoạn Deal sang `WON` hay `LOST`.
- [ ] **TC-UI-01 (Inline Edit Mutation):** Người dùng sửa giá Deal từ 50tr thành 45tr trên `ActionProposalCard` -> Backend lưu Deal mới với giá trị 45tr chính xác.
- [ ] **TC-UI-02 (SSE Real-time Streaming):** Người dùng quan sát thấy từng bước suy luận hiển thị động trên thanh trạng thái trong vòng < 200ms kể từ khi Agent kích hoạt tool.

---
*(Bản báo cáo hoàn chỉnh được xuất bản và lưu trữ phục vụ phát triển kỹ thuật tại `docs/IMPLEMENTATION_BLUEPRINT_AGENTS_0_4.md`)*
