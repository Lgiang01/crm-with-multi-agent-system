# Đặc Tả Giao Diện Lập Trình (API Ingress) Cho AI Agent

> **LƯU Ý**: Tài liệu phụ trợ. Xin vui lòng tham khảo bản quy hoạch tổng thể mới nhất tại [../roadmap/ai_adoption_roadmap.md](../roadmap/ai_adoption_roadmap.md) bao gồm lộ trình 4 giai đoạn, kiến trúc 4 trụ cột và checklist chuẩn hóa.

Tài liệu này xác định hợp đồng giao tiếp (API Contract) giữa **Giao diện người dùng (Frontend)**, **Django Control Plane** và **LLM Sidecar (LangGraph)**.

## 1. Nguyên Tắc Thiết Kế Cốt Lõi

1. **Zero Direct DB Access**: Sidecar không được phép kết nối trực tiếp tới PostgreSQL của CRM. Mọi thao tác truy xuất dữ liệu hoặc thay đổi trạng thái đều phải gọi ngược lại Internal API của Django.
2. **Idempotency (Khóa Lũy Nghiệm)**: Mọi lời gọi thay đổi trạng thái đều phải kèm `(run_id, tool_call_id)` để ngăn chặn duplicate khi bị timeout hoặc retry.
3. **Stateless Sidecar**: API của Sidecar không lưu giữ phiên giao dịch của người dùng. Trạng thái thực thi được lưu ở Checkpointer DB riêng biệt, trạng thái nghiệp vụ nằm ở Django DB.
4. **Xác thực và Phân quyền**: 
   - Public API (Frontend -> Django) sử dụng JWT / Session.
   - Internal API (Django <-> Sidecar) sử dụng mTLS hoặc Server-to-Server API Key tĩnh (vì nằm chung VPC).

---

## 2. Public API (Frontend ↔ Django)

Đây là các endpoint mà Client (Next.js / React) gọi để tương tác với AI Agent.

### 2.1. Khởi tạo một Agent Run mới
- **Endpoint**: `POST /api/ai/runs/`
- **Xác thực**: Bắt buộc (User Token)
- **Mô tả**: Gửi yêu cầu của người dùng tới hệ thống để bắt đầu một vòng lặp xử lý của LLM.

**Request Body**:
```json
{
  "agent_id": "agent_3_operations",
  "session_id": "sess_uuid", 
  "message": "Cập nhật deal #1024 sang trạng thái đàm phán thành công"
}
```

**Response (201 Created)**:
```json
{
  "run_id": "run_uuid",
  "status": "PENDING",
  "created_at": "2026-10-02T19:00:00Z"
}
```
*Lưu ý: Sau khi nhận `run_id`, Frontend sẽ chuyển sang chế độ poll/SSE để lấy trạng thái mới nhất.*

### 2.2. Theo dõi trạng thái của Run (Polling/SSE)
- **Endpoint**: `GET /api/ai/runs/{run_id}/`
- **Mô tả**: Lấy chi tiết tiến độ thực thi. Trong production, có thể triển khai qua Server-Sent Events (SSE).

**Response (200 OK)**:
```json
{
  "run_id": "run_uuid",
  "status": "WAITING_APPROVAL", // Các trạng thái: PENDING, EXECUTING, WAITING_APPROVAL, COMPLETED, NEEDS_ATTENTION, FAILED
  "thought_trace": [
    {"timestamp": "...", "content": "Đang tìm kiếm deal #1024..."}
  ],
  "pending_proposal": {
    "proposal_id": "prop_uuid",
    "action": "propose_deal_stage",
    "payload": {
      "deal_id": 1024,
      "new_stage": "WON"
    }
  }
}
```

### 2.3. Trả lời phê duyệt (Human-in-the-Loop)
- **Endpoint**: `POST /api/ai/runs/{run_id}/resume/`
- **Mô tả**: Gửi quyết định phê duyệt (Approve/Reject) của người dùng để LangGraph đi tiếp.

**Request Body**:
```json
{
  "proposal_id": "prop_uuid",
  "decision": "APPROVED", // hoặc REJECTED
  "feedback": "" // Lời nhắn thêm nếu reject (vd: "Không, cập nhật ngày chốt hợp đồng trước đã")
}
```

---

## 3. Internal API (Sidecar ↔ Django)

Các endpoint này không mở ra public, chỉ phục vụ giao tiếp Server-to-Server.

### 3.1. Django kích hoạt Sidecar Runtime (Django -> Sidecar)
- **Endpoint**: `POST http://sidecar:8000/internal/invoke/`
- **Mô tả**: Django celery task gọi sang Sidecar để bắt đầu hoặc tiếp tục đồ thị LangGraph.

**Request Body**:
```json
{
  "run_id": "run_uuid",
  "agent_id": "agent_3_operations",
  "context": {
    "user_id": 123,
    "role": "sales_manager",
    "permissions": ["crm.change_deal"]
  },
  "input": "Cập nhật deal #1024...",
  "resume_payload": null // Sẽ có dữ liệu nếu đang resume sau HITL
}
```

### 3.2. Sidecar gọi Tool Đọc (Sidecar -> Django)
- **Endpoint**: `GET http://django:8000/internal/tools/{tool_name}/`
- **Mô tả**: Sidecar truy xuất dữ liệu ngữ cảnh (Read-only). Django Agent 0 sẽ chặn nếu User (từ context) không có quyền.

**Query Params**: `?deal_id=1024&run_id=run_uuid`

### 3.3. Sidecar gửi Đề xuất Ghi (Sidecar -> Django)
- **Endpoint**: `POST http://django:8000/internal/proposals/`
- **Mô tả**: Sidecar tạo một bản nháp chờ duyệt (`ActionProposal`).

**Request Body**:
```json
{
  "run_id": "run_uuid",
  "tool_call_id": "call_xyz123", // Dùng cho Idempotency key
  "action": "propose_deal_stage",
  "payload": {
    "deal_id": 1024,
    "new_stage": "WON"
  }
}
```

**Response (201 Created)**: Trả về trạng thái `WAITING_APPROVAL` để Sidecar tiến hành ngắt (interrupt) Graph.

---

## 4. Xử Lý Lỗi và Giới Hạn

1. **Token Limit / Timeout**: Nếu Sidecar bị timeout hoặc vượt quá token (15k tokens), tiến trình ngắt lập tức. API trả về `status: "NEEDS_ATTENTION"`.
2. **Idempotency Violation**: Nếu Sidecar gửi lại một `tool_call_id` đã được xử lý (HTTP 409 Conflict), Sidecar phải ghi nhận lỗi và không được thử lại (Fail-closed).
3. **Invalid Proposal**: Nếu LLM sinh payload không đúng schema của Django, Agent 0 (Django) trả về HTTP 400 Bad Request kèm thông báo lỗi schema, Sidecar được phép cho LLM phân tích lỗi và sửa lại tối đa 3 lần.
