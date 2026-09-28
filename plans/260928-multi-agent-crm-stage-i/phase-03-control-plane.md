# Phase 03 — Tầng điều khiển Django (Django Control Plane)

**Kết quả đầu ra (Outcome):** Thiết lập nguồn chân lý nghiệp vụ (source of truth) cho các thực thể `AgentRun`, đề xuất hành động (`ActionProposal`), quyết định chính sách (`PolicyDecision`) và lịch sử thực thi trước khi kết nối với LangGraph sidecar.

- **Điều kiện tiên quyết (Prerequisite):** Hoàn thành Phase 01 và Phase 02.
- **Ranh giới kiến trúc (Boundary):** Django trực tiếp sở hữu và quản lý các mô hình: `AgentRun`, `ActionProposal`, `PolicyDecision`, `ToolInvocation`, `AgentRelease`, cùng hệ thống kiểm toán/hộp thư gửi ra (audit/outbox); Agent 0 (Supervisor) được hiện thực hóa bằng mã nguồn Python xác định (deterministic).
- **Khối lượng công việc (Work):** Xây dựng sổ đăng ký công cụ tĩnh có quản lý phiên bản (static versioned tool registry); thực hiện kiểm tra quyền hạn tác nhân, đối tượng tác động và bằng chứng kiểm chứng ngay tại máy chủ; đảm bảo tính duy nhất cho các khiếu nại (claims) về inbound, run, proposal và sổ cái (ledger); quản lý ảnh chụp phiên bản phát hành (release snapshot); xây dựng trạng thái vận hành cần can thiệp (`NEEDS_ATTENTION`).
- **Cổng nghiệm thu (Gate):** Vượt qua toàn bộ các ca kiểm thử: chống trùng lặp sự kiện, từ chối phiên bản phát hành cũ, ngăn chặn hành động xuyên phòng ban (cross-department denial), xử lý đúng khi đề xuất bị từ chối, giải quyết tranh chấp khi nhận quyền đồng thời (concurrent claim), và phát hiện tính không rõ ràng sau khi ghi. Tuyệt đối không để lộ bất kỳ endpoint công cụ hay model tổng quát (generic) nào ra ngoài.
- **Cơ chế Rollback (Rollback):** Vô hiệu hóa cổng tiếp nhận (ingress) hoặc thu hồi phiên bản phát hành của agent; bảo lưu toàn bộ nhật ký kiểm toán chỉ thêm (append-only audit) và kiểm tra kỹ lưỡng các tác động nghiệp vụ chưa được giải quyết.

Tài liệu tham khảo: [Chính sách Agent 0](../../docs/agents/agent_0_supervisor.md), [Vòng đời Agent 1](../../docs/agents/agent_1_orchestrator.md).
