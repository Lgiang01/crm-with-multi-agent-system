# LỘ TRÌNH VÀ ĐẶC TẢ TÍCH HỢP MULTI-AI-AGENT CHO DJANGO CRM

Tài liệu này đóng vai trò là "Master Blueprint" (Bản đồ quy hoạch tổng thể) cho quá trình nâng cấp nền tảng `crm-with-multi-agent-system` từ một ứng dụng Django truyền thống sang hệ thống Multi-AI-Agent phân cấp.

## 1. Tóm Tắt Điều Hành (Executive Summary)

Mục tiêu của dự án là đưa LLM vào tự động hóa và hỗ trợ nghiệp vụ CRM (Quản lý Yêu cầu, Bán hàng, Công việc, Tri thức, Tổng đài) mà không phá vỡ tính ổn định của hệ thống hiện tại. Triết lý thiết kế cốt lõi là **"Tự chủ trong ranh giới đóng" (Bounded Autonomy)**:

- **LLM Runtime (LangGraph Sidecar)** chỉ đóng vai trò là "Động cơ Đề xuất" (Proposal Engine), vận hành hoàn toàn phi trạng thái đối với dữ liệu CRM.
- **Django Control Plane** giữ vai trò "Động cơ Quyết định" (Decision Engine), nắm giữ toàn quyền quản lý DB, xác thực, phân quyền (Agent 0 - Deterministic Policy), và thực thi dữ liệu (Execution Ledger).
- **Kiến trúc Multi-Agent**: Không sử dụng mô hình bầy đàn tự do (Autonomous Swarm). Áp dụng cấu trúc phân cấp (Hierarchical/Star Topology) với Router tiền định, các Worker độc lập và không gian nháp (scratchpad) tách biệt để ngăn chặn ô nhiễm ngữ cảnh (Context Drift).

## 2. Giả Định và Thông Tin Cần Làm Rõ

- **Hạ tầng hiện tại**: Đang chạy SQLite (Dev), chuẩn bị dịch chuyển lên PostgreSQL 17 + pgvector. Django MVT đang chuyển dịch dần sang Next.js App Router (Frontend) và API nội bộ.
- **Xác thực**: Giả định sử dụng JWT/Session có kiểm soát RBAC qua Django.
- **Hệ thống bất đồng bộ**: Cần chốt sử dụng Celery/Redis hay một Message Queue khác (Kafka) để điều phối giữa Django và LangGraph Sidecar.

## 3. Phân Tích Hiện Trạng Hệ Thống Django

### 3.1 Phương Pháp Khảo Sát Codebase (Discovery Protocol)

Trước khi chọn use case, thực hiện 4 bước khảo sát có hệ thống:

#### Bước 1 — Liệt kê toàn bộ Model và quan hệ

```bash
python manage.py show_urls | grep -v admin   # DRF/Django REST endpoints
python manage.py graph_models --all -o models.png   # quan hệ ERD tổng thể
```

Xác định: entity nào có trường `status`/`state` (candidate cho Agent đề xuất chuyển trạng thái), entity nào có text field dài (candidate cho RAG/summarization).

#### Bước 2 — Phân tích tần suất thao tác thủ công

Kiểm tra log hoặc hỏi người dùng nghiệp vụ: thao tác nào lặp lại nhiều nhất, tốn thời gian nhất, dễ sai nhất? Đây là nơi Agent tạo giá trị cao nhất.

#### Bước 3 — Đánh giá mức độ rủi ro ghi dữ liệu

| Cấp độ | Mô tả | Xử lý Agent |
| :--- | :--- | :--- |
| **Read-only** | Chỉ đọc, không thay đổi | Agent tự do trả lời |
| **Draft/Low-risk** | Tạo bản nháp, gán nhãn | Agent đề xuất, không cần duyệt |
| **Write/High-risk** | Chuyển trạng thái Deal, gửi email | Agent tạo `ActionProposal`, bắt buộc Human Approval |
| **Irreversible** | Xóa bản ghi, gửi mail hàng loạt | Agent chỉ chuẩn bị dữ liệu, user tự bấm gửi |

#### Bước 4 — Kiểm tra chất lượng dữ liệu cho RAG

Với Knowledge Base (`help_paragraph`): đếm số bản ghi, độ dài trung bình, tần suất cập nhật. Nếu < 100 bản ghi hoặc lỗi thời > 6 tháng, RAG sẽ cho kết quả kém — cần làm sạch trước.

Dự án hiện có các module lõi: CRM (Lead, Deal, Request), Common (UserProfile, Reminder), Help (Knowledge Base), Massmail, VoIP, Tasks, Analytics.

| Module/Chức năng | Phù hợp AI Agent? | Mức độ ưu tiên | Vai trò Agent Đề xuất | Rủi ro chính |
| :--- | :--- | :--- | :--- | :--- |
| **Help (Paragraph)** | Rất cao | P0 | Agent 2 (Knowledge): Trả lời câu hỏi có trích dẫn | Hallucination, sai chính sách. |
| **CRM (Request/Deal)** | Cao | P1 | Agent 3 (Operations): Đề xuất chuyển trạng thái, khử trùng lặp | Ghi đè dữ liệu, sai luồng Approval. |
| **CRM (Sales)** | Cao | P1 | Agent 4 (Sales Intel): Chấm điểm Lead, Draft phản hồi | Rò rỉ dữ liệu chéo giữa các phòng ban. |
| **Tasks / Memo** | Cao | P1 | Agent 5 (Task): Tạo draft memo, bóc tách việc từ chat | Gán nhầm người phụ trách, spam task. |
| **Chat Nội bộ** | Trung bình | P2 | Agent 6 (Copilot): Hỗ trợ nhân viên trực tiếp | Ô nhiễm ngữ cảnh nếu chat quá dài. |
| **VoIP Webhook** | Trung bình | P3 | Agent 7 (VoIP): Bóc băng ghi âm (Deferred) | Độ trễ lớn, PII trong băng ghi âm. |
| **Massmail** | Thấp | P3 | Agent 8 (Marketing): Draft nội dung, phân khúc (Deferred) | Gửi nhầm mail hàng loạt (Cần HITL chặt). |

## 4. Lộ Trình Nâng Cấp 4 Giai Đoạn

Lộ trình tổng thể tuân thủ nguyên tắc **Incremental & Non-Breaking** — mỗi giai đoạn phải chạy được độc lập, hệ thống cũ vẫn hoạt động bình thường nếu Agent tạm ngưng.

```text
No Agent  →  Single Agent (Read-only)  →  Domain Agents (Bounded Write)  →  Multi-Agent (Coordinated)
   ↑                                                                              ↑
 Sử dụng hệ thống                                                          Star Topology + HITL
 như bình thường                                                             cho mọi thay đổi
```

| Phase | Tên | Đặc điểm | Tiêu chí thoát |
| :--- | :--- | :--- | :--- |
| **0** | Foundation | Chưa có agent. Chỉ dựng Control Plane, schema, RBAC. | `AgentRun` model chạy được, Agent 0 reject được quyền sai. |
| **1** | Single Agent (Read-Only) | 1 agent duy nhất (Agent 2 Knowledge), chỉ đọc, không ghi. | Agent 2 trả lời với citation chính xác > 80% test case. |
| **2** | Domain Agents (Bounded Write) | Thêm Agent 3, 4, 5, 6 — mỗi agent thuộc 1 domain, ghi qua `ActionProposal` + Human Approval. | User duyệt đề xuất thành công, không ghi đè dữ liệu ngoài ý muốn. |
| **3** | Multi-Agent Coordinated | Star Router, Evaluator, Deferred Agents (VoIP/Massmail) chạy Celery. | Agent phối hợp 1 task phức tạp, chuyển context giữa các domain an toàn. |

### Giai đoạn 0: Chuẩn bị Nền tảng (Control Plane Foundation)

- **Mục tiêu**: Xây dựng móng vững chắc trên Django, đảm bảo mọi ranh giới an toàn.
- **Công việc**:
  - Migrate từ SQLite sang PostgreSQL 17.
  - Chuẩn hóa hệ thống Authentication/RBAC.
  - Xây dựng model `AgentRun`, `ActionProposal`, `ToolInvocation` (Execution Ledger).
  - Implement **Agent 0 (Deterministic Policy Engine)** bằng Python để thẩm định quyền.
- **Rủi ro**: Thiết kế schema không hỗ trợ tính lũy nghiệm (Idempotency).

### Giai đoạn 1: Triển khai Agent Đầu Tiên (Read-Only)

- **Mục tiêu**: Khởi chạy LLM Sidecar (LangGraph) và Agent 2 (Knowledge).
- **Công việc**:
  - Dựng LangGraph Sidecar (Python/FastAPI) kết nối qua gRPC/Internal REST.
  - Tích hợp pgvector cho bảng `help_paragraph`.
  - Triển khai Agent 2 truy xuất tri thức nội bộ (GraphRAG-lite).
  - Áp dụng Human-in-the-Loop cho việc đánh giá chất lượng câu trả lời.
- **Tiêu chí**: Agent 2 trả về kết quả có Source Evidence ID chính xác.

### Giai đoạn 2: Multi-Agent Vận Hành (Bounded Operations)

- **Mục tiêu**: Đưa Agent 3, 4, 5, 6 vào hoạt động tạo đề xuất (ActionProposal).
- **Công việc**:
  - Mở rộng Tool Registry trên Django (Tool chuyển deal, tool tạo task).
  - Triển khai Star Topology Router tại Sidecar.
  - Tích hợp UX/UI: Modal duyệt đề xuất, Hiển thị trạng thái (Thinking, Executing).
- **Tiêu chí**: Agent sinh đề xuất đúng schema, Django chặn được đề xuất sai quyền, User bấm duyệt thành công.

### Giai đoạn 3: Tối Ưu Hóa & Deferred Agents (Deferred / Async)

- **Mục tiêu**: Đưa Agent 7 (VoIP) và Agent 8 (Massmail) vào luồng bất đồng bộ.
- **Công việc**:
  - Tích hợp Celery cho các Agent xử lý lâu (bóc băng âm thanh, tạo phân khúc bulk).
  - Thiết lập Evaluator Agent (Semantic) chấm điểm chất lượng tự động.
  - Áp dụng Token Circuit Breaker và Latency Budget.

## 5. Kiến Trúc Đề Xuất

**Phương án Chọn: Django Control Plane + LLM Sidecar (LangGraph) + Postgres Checkpointer.**

```text
[ Client (Next.js / Django MVT) ]
               │ (JWT / Roles)
               ▼
[ Django Backend (Control Plane) ] ──(Ghi/Đọc)──> [ PostgreSQL CRM DB ]
  ├─ Policy Engine (Agent 0)
  ├─ Execution Ledger & ACL
  └─ Context Sanitizer (Lọc PII)
               │ (Authenticated DTO / gRPC / HTTP)
               ▼
[ LLM Sidecar (LangGraph Runtime) ] ──(Chỉ lưu State)──> [ PG Checkpointer DB ]
  ├─ Star Router
  ├─ Independent Scratchpads (Agents 2-8)
  └─ Evaluator/Critic (Content Quality only)
```

- **Ưu điểm**: Phân lập hoàn toàn rủi ro bảo mật (Zero DB Access for LLM). Khả năng mở rộng Sidecar độc lập.
- **Nhược điểm**: Cần thiết lập giao thức liên lạc (Contract) chặt chẽ giữa 2 hệ thống.

So sánh 3 phương án trước khi chốt:

| Tiêu chí | A. Django Monolith (agent chạy trong process) | B. Django + AI Service (Sidecar) | C. Django + AI Service + Celery/Redis + pgvector |
| :--- | :--- | :--- | :--- |
| Độ phức tạp | Thấp nhất | Trung bình | Cao nhất |
| Không phá vỡ hệ thống | ❌ LLM chậm block worker Django | ✅ Tách process | ✅ Tách process + queue |
| Bảo mật (LLM chạm DB) | ❌ Cùng DB connection | ✅ Zero DB access | ✅ Zero DB access |
| Scale độc lập LLM | ❌ | ✅ | ✅ |
| Phù hợp giai đoạn | Prototype nội bộ ≤ 1 agent | Phase 1 (Agent 2) | Phase 2-3 (Multi-Agent) |

Kết luận: bắt đầu **B** ngay từ Phase 1 (Sidecar vẫn 1 process FastAPI nhỏ, không cần Celery), nâng lên **C** khi có nhiều agent + task dài. **CẤM A** cho production — request Django bị block khi LLM treo.

## 6. Backend / API Checklist

- [ ] Xây dựng bảng `AgentRun` (UUID, status, budget) và `ActionProposal` (chờ duyệt).
- [ ] Xây dựng bảng `ToolInvocation` lưu khóa lũy nghiệm `(run_id, tool_call_id)`.
- [ ] Viết **Agent 0 (Deterministic Policy Engine)** để validate DTO và cấp quyền.
- [ ] Endpoint `/api/ai/runs`: Khởi tạo Run.
- [ ] Endpoint `/api/ai/runs/{run_id}/resume`: Resume sau khi Human duyệt. Bắt buộc trích xuất `actor` từ JWT, không lấy từ body.
- [ ] Cấu hình Celery cho các tác vụ Agent quá 30s.
- [ ] **Rate Limit**: Giới hạn request/hour/user. SDK/LangGraph SDK có sẵn:

  ```python
  # settings.py
  AI_RATE_LIMIT_PER_USER = 30  # requests per hour
  AI_RATE_LIMIT_BURST = 5      # requests per minute
  ```

  Triển khai qua Django middleware hoặc Redis-based token bucket.
- [ ] **Timeout/Retry**:

  ```python
  # ai_gateway/tasks.py
  @shared_task(bind=True, time_limit=120, soft_time_limit=110)
  def run_agent_task(self, run_id: str):
      try:
          agent_run = AgentRun.objects.get(id=run_id)
          result = execute_agent_graph(agent_run)  # LangGraph entrypoint
          agent_run.status = "COMPLETED"
          agent_run.result = result
      except SoftTimeLimitExceeded:
          agent_run.status = "NEEDS_ATTENTION"
          agent_run.error = "Timeout after 110s"
      except Exception as e:
          agent_run.status = "FAILED"
          agent_run.error = str(e)
          raise self.retry(exc=e, countdown=60, max_retries=2)
  ```

  ⚠️ **CẤM retry mù**: chỉ retry khi idempotent và error là transient (connection timeout, 503). Nếu mutation đã diễn ra → không retry, chuyển `NEEDS_ATTENTION`.
- [ ] **Agent Gateway** — Django view xử lý request/response, validate, gọi task:

  ```python
  # ai_gateway/views.py
  @permission_classes([IsAuthenticated])
  @api_view(['POST'])
  def create_agent_run(request):
      serializer = AgentRunSerializer(data=request.data)
      serializer.is_valid(raise_exception=True)
      agent_run = serializer.save(user=request.user, status="PENDING")
      # Policy Engine check
      if not policy_engine.can_start_run(request.user, agent_run):
          return Response(status=status.HTTP_403_FORBIDDEN)
      run_agent_task.delay(str(agent_run.id))
      return Response(AgentRunSerializer(agent_run).data, status=201)
  ```

- [ ] **Idempotency** — mỗi `ToolInvocation` có khóa `(run_id, tool_call_id)`. duplicate tool call bị từ chối:

  ```python
  # models.py
  class ToolInvocation(models.Model):
      run = models.ForeignKey(AgentRun, on_delete=models.CASCADE)
      tool_call_id = models.CharField(max_length=255)
      class Meta:
          constraints = [
              models.UniqueConstraint(fields=['run', 'tool_call_id'], name='unique_tool_call')
          ]
  ```

## 7. Frontend / UX Checklist

- [ ] Hiển thị trạng thái đa dạng: *Idle, Thinking (pulsing), Proposing, Waiting Approval, Executing, Error*.
- [ ] **Human-in-the-Loop Modal**: Hiển thị rõ dữ liệu chuẩn bị thay đổi (Diff view) và yêu cầu bấm Approve/Reject.
- [ ] **Citation/Provenance**: Mọi dữ liệu do Agent 2, 4 sinh ra phải có link click được về bản ghi gốc.
- [ ] Tách stream `Thought` (Collapsible) và stream `Answer` (Main UI).
- [ ] **Chat Panel**: Khung chat cố định, nhập bằng Enter (Shift+Enter xuống dòng), tự scroll xuống tin mới nhất, giữ draft khi refresh (localStorage/sessionStorage).
- [ ] **History Panel**: Danh sách các Run trước (PENDING / COMPLETED / NEEDS_ATTENTION / REJECTED), click vào xem toàn bộ Thought trace + ToolInvocations + kết quả. Đây là bằng chứng audit bắt buộc khi tranh chấp dữ liệu.
- [ ] **Error/Retry UX**: Nếu `NEEDS_ATTENTION` → hiển thị rõ "Hành động chưa hoàn tất, liên hệ quản trị" (CẤM tự retry). Nếu `FAILED` (transient) → hiển thị nút "Thử lại" duy nhất, không auto-retry nhiều lần.
- [ ] **Accessibility**: ARIA live region cho stream cập nhật (`aria-live="polite"`), focus trap trong Approval Modal, mã màu kèm icon (không chỉ màu đỏ/xanh), touch target ≥ 44px, đủ contrast (WCAG AA).

## 8. Database Checklist

- [ ] Tách biệt hoàn toàn DB/Schema của CRM và DB của LangGraph Checkpointer.
- [ ] Cấm LLM Sidecar gọi trực tiếp ORM của Django. Mọi read/write phải qua Internal API.
- [ ] Chế độ Soft-Delete và Retention policy 30 ngày cho các bản nháp (ActionProposal) bị reject.
- [ ] Trạng thái `NEEDS_ATTENTION` — fallback / timeout giữa chừng (CẤM retry mù).
- [ ] Model `AgentSession` — nhóm nhiều `AgentRun` theo conversation:

  ```python
  class AgentSession(models.Model):
      user = models.ForeignKey(User, on_delete=models.CASCADE)
      created_at = models.DateTimeField(auto_now_add=True)
      ended_at = models.DateTimeField(null=True, blank=True)
  ```

- [ ] Model `AgentMessage` — lưu user input và Agent output (có role enum):

  ```python
  class AgentMessage(models.Model):
      session = models.ForeignKey(AgentSession, on_delete=models.CASCADE, related_name='messages')
      role = models.CharField(max_length=10, choices=[('user', 'User'), ('assistant', 'Assistant'), ('tool', 'Tool')])
      content = models.TextField()
      created_at = models.DateTimeField(auto_now_add=True)
  ```

- [ ] Model `AuditLog` — bất biến, không xóa, ghi lại mọi thao tác duyệt/từ chối/thực thi:

  ```python
  class AuditLog(models.Model):
      actor = models.ForeignKey(User, on_delete=models.PROTECT)
      action = models.CharField(max_length=50)   # e.g., "APPROVE_PROPOSAL", "EXECUTE_TOOL"
      target_type = models.CharField(max_length=50)  # model name, e.g., "crm.Deal"
      target_id = models.CharField(max_length=255)
      detail = models.JSONField(default=dict)
      ip = models.GenericIPAddressField(null=True)
      timestamp = models.DateTimeField(auto_now_add=True)
  ```

- [ ] **Vector Store**: PostgreSQL `pgvector` extension gắn vào `help_paragraph` — index bằng `vector_cosine_ops`:

  ```sql
  CREATE EXTENSION IF NOT EXISTS vector;
  CREATE INDEX ON help_paragraph USING hnsw (embedding vector_cosine_ops);
  ```

- [ ] **Index tối thiểu**: `AgentRun(user, status)`, `ToolInvocation(run_id)`, `AgentProposal(status, created_at)`, `AgentMessage(session_id)`.

## 9. AI Service (Sidecar) Checklist

- [ ] **Định tuyến (Routing)**: Supervisor nhận Context DTO -> chuyển việc cho 1 Worker duy nhất. Cấm Swarm/A2A tự do.
- [ ] **Chống Ô nhiễm Ngữ cảnh**: Cấp Scratchpad độc lập cho từng Worker.
- [ ] **Evaluator (Critic)**: Dùng LLM đánh giá chất lượng văn phong, chính tả, độ dài. (Không đánh giá quyền bảo mật).
- [ ] **Max Iterations**: Giới hạn đệ quy cứng trong đồ thị (vd: max 10 steps).
- [ ] **Prompt Registry**: Mỗi agent có file versioned (`prompts/agent_2_v1.2.md`), load qua `langchain.hub` hoặc custom `PromptLoader`. Mọi thay đổi prompt phải qua Git PR, có eval set đi kèm. CẤM hard-code prompt trong code.
- [ ] **Tool Registry**: Danh sách tool mỗi agent được khai báo ở 1 nơi, kèm JSON Schema cho input. Agent chỉ được gọi tool có trong registry:

  ```python
  # ai_gateway/registry.py
  TOOL_REGISTRY = {
      "agent_2_knowledge": ["vector_search_paragraph", "get_product_info"],
      "agent_3_operations": ["propose_deal_stage", "merge_requests", "list_open_deals"],
  }
  ```

- [ ] **Memory**:
  - **Short-term**: lưu trong `AgentSession` (giới hạn 20 message gần nhất, trượt cửa sổ).
  - **Long-term**: vector DB với user preference (consent của user trước).
  - **Scratchpad**: tách biệt theo Worker, không share giữa Agent 2 và 3.
- [ ] **Observability**: Tích hợp LangSmith/LangFuse để trace từng node, log token usage, latency, error. Dashboard cảnh báo khi `P95 latency > 5s` hoặc `token/run > 15k`.
- [ ] **Fallback Chain**: Nếu LLM chính lỗi (rate limit, timeout) → tự động chuyển sang model phụ (vd: GPT-4o → Claude Sonnet). Nếu cả chain fail → trả "Tôi không thể xử lý yêu cầu này, vui lòng liên hệ hỗ trợ" + tạo ticket thủ công.
- [ ] **Context Window Guard**: Trước khi gọi LLM, kiểm tra tổng token ước lượng. Nếu > 80% context window → tóm tắt phần cũ hoặc reject request với thông báo rõ.

## 10. Security & Guardrails Checklist

- [ ] **Chống Indirect Prompt Injection**: Lọc/Masking mọi PII, HTML, mã độc từ mô tả của khách hàng trước khi đưa vào context.
- [ ] **Cấm LLM-Evaluating-LLM cho Bảo mật**: Phê duyệt quyền phải bằng Code Python (Agent 0).
- [ ] Nguyên tắc Đặc quyền Tối thiểu (Least Privilege) cấp ở mức Record, không cấp ở mức Bảng.

## 11. Evaluation Checklist

| Metric | Ý nghĩa | Ngưỡng |
| :--- | :--- | :--- |
| **Proposal Acceptance Rate** | Tỷ lệ đề xuất được duyệt không cần sửa | > 85% |
| **Correction Edit Distance** | Mức độ user phải sửa lại draft của Agent | < 15% |
| **Fallback Rate** | Tỷ lệ Agent đầu hàng, chuyển human | < 20% |
| **Latency (Sync)** | Trễ tới token đầu tiên (Chat/Copilot) | < 1.5s |

## 12. Mẫu Agent Card Định Hướng

| Thuộc tính | Agent 3 (Operations) | Agent 2 (Knowledge) |
| :--- | :--- | :--- |
| **Mục đích** | Đề xuất hành động nghiệp vụ (Deal, Request) | Trả lời câu hỏi nội quy, sản phẩm |
| **Phạm vi** | `crm.Deal`, `crm.Request` | `help.Paragraph`, `crm.Product` |
| **Tools allowed** | `propose_deal_stage`, `merge_requests` | `vector_search_paragraph` |
| **Dữ liệu được GHI** | TẠO BẢN NHÁP (`ActionProposal`) | KHÔNG |
| **Human Approval** | **BẮT BUỘC** (Trừ phân loại nhãn thấp) | KHÔNG YÊU CẦU |
| **Rủi ro** | Chuyển sai trạng thái Deal -> Sai doanh thu | Hallucination (Sinh thông tin giả) |

Template chuẩn khi định nghĩa 1 Agent mới (điền đủ 9 trường trước khi code):

```yaml
agent_card:
  id: agent_N_ten_ngan_gon          # slug duy nhất, dùng làm key trong TOOL_REGISTRY
  version: 1.0                      # tăng khi thay đổi prompt/tools
  mục_đích: |                       # 1 câu: agent giải quyết vấn đề gì cho user
  phạm_vi_models: []                # whitelist model Django được đọc (vd: ["crm.Deal"])
  tools_allowed: []                 # whitelist tool trong TOOL_REGISTRY
  quyền_ghi: none | proposal | direct   # direct bị cấm ở Phase 1-2
  human_approval: bắt_buộc | tùy_chọn | không
  budget:                           # ngắt an toàn
    max_tokens_per_run: 15000
    max_iterations: 10
    timeout_seconds: 120
  fallback:                         # hành vi khi lỗi chain
    on_llm_error: chuyển_model_phụ | trả_lỗi_user
    on_timeout: NEEDS_ATTENTION
```

## 13. Danh Sách Tài Liệu Đã & Cần Cập Nhật

- [x] `docs/roadmap/ai_adoption_roadmap.md` (Tài liệu này - Master Plan).
- [x] `docs/multi_agent_crm_upgrade_specification.md` (Kiến trúc Django - Sidecar).
- [x] `docs/langgraph_sidecar_execution.md` (Đặc tả runtime LLM).
- [x] `docs/agents/README.md` (Topology Agent 0-8).
- [x] `docs/api/ai_ingress_api.md` (Đặc tả Internal API).
- [x] `docs/frontend/ai_ux_guidelines.md` (Đặc tả UI Component).

## 14. Roadmap Triển Khai (30-60-90-180 Days)

- **30 ngày đầu (Foundation)**: Setup Postgres 17, viết Django Agent 0 (Policy Engine), dựng model `AgentRun`, `ActionProposal`.
- **60 ngày tiếp (Agent 2)**: Deploy LangGraph Sidecar, RAG Pipeline cho `help_paragraph`. Trả về kết quả đầu tiên trên UI.
- **90 ngày tiếp (Agent 3, 4, 5, 6)**: Mở rộng Tool Registry, đưa luồng Proposal-Approval vào Deal/Request. Tích hợp Generative UI.
- **6 tháng (Deferred Agents & Scale)**: Triển khai Agent 7 (VoIP) và Agent 8 (Massmail) qua Celery. Giám sát LangSmith.

## 15. Anti-Patterns Cần Tránh

| # | Anti-Pattern | Hậu quả | Cách tránh |
| :--- | :--- | :--- | :--- |
| 1 | **"AI all-in-one" — nhồi tất cả vào 1 mega-agent** | Prompt dài > 10k token, hallucination tăng, khó debug | 1 agent = 1 domain. tách rõ scope + tool. |
| 2 | **LLM có quyền ghi trực tiếp vào DB** | LLM inject SQL sai hoặc delete nhầm | LLM chỉ sinh proposal JSON. Django validate + thực thi. |
| 3 | **Chạy agent trên cùng Django process** | Block request khác khi LLM nghĩ 10s+ | Celery task async. Django chỉ trả run_id, frontend poll/SSE. |
| 4 | **Không giới hạn context window** | API trả error 400 do vượt token limit | ContextWindowGuard kiểm tra trước khi gọi LLM. |
| 5 | **Retry mù khi mutation đã xảy ra** | Duplicate tool calls, ghi đè dữ liệu | Khóa lũy nghiệp `(run_id, tool_call_id)`. FAIL → NEEDS_ATTENTION, không retry. |
| 6 | **Share scratchpad giữa các agent** | Agent 2 thấy thông tin nhạy cảm của Agent 3 | mỗi agent có scratchpad riêng, không cross-read. |
| 7 | **Prompt hard-code trong Python files** | Không review được, không version được, dễ drift | Prompt ở `prompts/` folder, version theo Git, PR kèm eval set. |
| 8 | **Không có audit log** | Không trace được ai approve proposal nào, khi nào | Bảng `AuditLog` bất biến, ghi mọi action từ user và system. |
| 9 | **"Self-healing" agent tự fix lỗi** | Agent loop vô hạn khi context corrupt | Max iterations = 10. Nếu hết budget → trả kết quả partial + warning. |
| 10 | **Chạy production chưa có eval set** | Không biết prompt mới tốt hơn hay tệ hơn | Mỗi prompt version đi kèm eval set. Chạy eval trước khi merge PR. |
| 11 | **Người dùng không biết agent đang làm gì** | Mất trust, sợ hệ thống "tự động hóa" | Thought trace visible (collapsible), status indicator rõ ràng, explanation cho mọi action. |

## 16. Câu Hỏi Cần Làm Rõ Với Đội Dự Án

1. **SSO/Identity**: Hệ thống có dự kiến dùng Keycloak/Auth0 để cấp JWT, hay dùng Session Auth truyền thống của Django?
2. **Ngân sách LLM**: Ưu tiên tốc độ (Gemini 1.5 Flash / Claude Haiku) cho Worker, hay ưu tiên logic sâu (GPT-4o / Claude Opus) bất chấp chi phí?
3. **Queue System**: Đã có sẵn cluster Redis/Celery đủ mạnh cho các task dài hạn chưa?
