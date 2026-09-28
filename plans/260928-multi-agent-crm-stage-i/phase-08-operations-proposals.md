# Phase 08 — Đề xuất Nghiệp vụ Vận hành (Operations Proposals)

**Kết quả đầu ra (Outcome):** Agent 3 (Operations) trả về các đề xuất khử trùng lặp (deduplication) và đề xuất chuyển đổi (conversion proposal) kèm đầy đủ bằng chứng kiểm chứng; tuyệt đối không tự ý thay đổi dữ liệu (mutate) của Request, Contact, Lead hoặc Deal.

- **Điều kiện tiên quyết (Prerequisite):** Hoàn thành Phase 02, Phase 03, Phase 04 và Phase 05.
- **Ranh giới kiến trúc (Boundary):** Logic so khớp chính xác (exact matching) hiện có luôn nắm quyền quyết định cuối cùng; thứ hạng vector chỉ đóng vai trò cung cấp danh sách ứng viên (candidate list). Kế hoạch truy vấn ngôn ngữ tự nhiên (NLQ) chỉ là mô tả tổng hợp thuộc danh sách trắng, tuyệt đối không phải là mã SQL, ORM hay Python thực thi tùy tiện.
- **Khối lượng công việc (Work):** Xây dựng DTO ngữ cảnh được phân quyền chặt chẽ bởi Django; định nghĩa schema đề xuất cho các tác vụ trùng lặp, chuyển đổi và các giai đoạn trung gian không kết thúc; ánh xạ các công cụ tĩnh tới các service đã bóc tách từ Phase 02; tích hợp cơ chế kiểm tra chính sách, bằng chứng kiểm chứng và tính lũy thừa (idempotency).
- **Cổng nghiệm thu (Gate):** Vượt qua toàn bộ kiểm thử: chứng minh không có thay đổi dữ liệu nguồn, chặn thao tác xuyên phạm vi quyền hạn, ngăn chặn việc nhận trùng đề xuất chuyển đổi, từ chối các mô tả tổng hợp lạ, và xác nhận chỉ thực hiện ghi dữ liệu sau khi có phê duyệt chính thức.
- **Cơ chế Rollback (Rollback):** Vô hiệu hóa phiên bản phát hành của công cụ; bảo lưu toàn bộ đề xuất và bằng chứng kiểm chứng, tuyệt đối không tự ý chạy các thao tác bù đắp (compensation mutations).

Tài liệu tham khảo: [Đặc tả Nghiệp vụ Vận hành Agent 3](../../docs/agents/agent_3_operations.md).
