# Phase 03 — Tầng Điều khiển Django (Django Control Plane)

**Kết quả (Outcome):** Thiết lập nguồn chân lý cho AgentRun/proposal/policy/execution trước khi tích hợp sidecar.

- **Điều kiện tiên quyết (Prerequisite):** Hoàn thành Phase 01–02.
- **Ranh giới (Boundary):** Django nắm giữ toàn quyền đối với `AgentRun`, `ActionProposal`, `PolicyDecision`, `ToolInvocation`, `AgentRelease`, kiểm toán (audit) và bảng outbox; Agent 0 là module Python xác định (deterministic).
- **Nội dung công việc (Work):** Xây dựng sổ đăng ký công cụ tĩnh có phiên bản (static versioned tool registry); kiểm tra quyền chủ thể/đối tượng/bằng chứng phía server; đảm bảo tính duy nhất khi nhận sự kiện vào/lượt chạy/đề xuất/sổ cái thực thi; lưu ảnh chụp phiên bản phát hành (release snapshot); xây dựng trạng thái vận hành `NEEDS_ATTENTION`.
- **Chốt kiểm soát (Gate):** Vượt qua các bài kiểm thử: trùng lặp sự kiện, phiên bản phát hành cũ, từ chối truy cập chéo phòng ban, đề xuất bị từ chối, tranh chấp xử lý đồng thời và trạng thái mơ hồ sau khi ghi dữ liệu. Tuyệt đối không cung cấp endpoint mô hình/công cụ chung chung chưa kiểm soát.
- **Cơ chế khôi phục (Rollback):** Vô hiệu hóa luồng dữ liệu vào và phiên bản phát hành; giữ nguyên nhật ký kiểm toán chỉ-ghi-thêm (append-only) và thanh tra các hiệu ứng chưa được giải quyết dứt điểm.

Tài liệu tham khảo: [Chính sách Agent 0](../../agents/agent_0_supervisor.md), [Vòng đời Agent 1](../../agents/agent_1_orchestrator.md).
