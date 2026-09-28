# Phase 07 — Nền tảng Tri thức GraphRAG-lite (GraphRAG-lite Foundation)

**Kết quả đầu ra (Outcome):** Thực hiện truy xuất cục bộ (local retrieval) có bộ lọc phân quyền (ACL) trên các nguồn dữ liệu hợp lệ gồm `help.Paragraph` và `crm.Product`, đảm bảo cung cấp bằng chứng có trích dẫn nguồn và tuân thủ cơ chế đóng an toàn (fail-closed).

- **Điều kiện tiên quyết (Prerequisite):** Hoàn thành Phase 01, Phase 03 và Phase 04.
- **Ranh giới kiến trúc (Boundary):** Danh sách cấm toàn cục (global denylist) tuyệt đối loại trừ các bảng `Deal`, `Payment`, `Contact`, email/chat riêng tư, bản gỡ băng thoại và nhật ký kiểm toán thô. Django áp dụng bộ lọc ACL trước khi xếp hạng vector; sidecar chỉ nhận được DTO bằng chứng an toàn.
- **Khối lượng công việc (Work):** Lập manifest nguồn → Phân đoạn và băm nội dung (chunk/hash) → Đưa thực thể và quan hệ vào vùng staging → Tạo vector embeddings → Kiểm định staging gate → Thăng cấp con trỏ active-pointer nguyên tử bằng cơ chế CAS; hỗ trợ duyệt đồ thị quan hệ 1–2 bước (1–2 hop traversal); tái thẩm định phiên bản nguồn và quyền truy cập tại thời điểm sinh câu trả lời; phát sự kiện vô hiệu hóa (invalidation event) ngay khi quyền hiển thị hoặc bản sửa đổi nguồn thay đổi.
- **Cổng nghiệm thu (Gate):** Vượt qua toàn bộ các bài kiểm thử: chặn truy cập theo ACL, loại trừ 100% bản nháp (`draft=True`) và tài liệu chưa xác minh (`verification_required=True`), bảo toàn tính toàn vẹn của trích dẫn, thu hồi nguồn tức thì, ngăn chặn xung đột tranh chấp con trỏ active (pointer race), kiểm thử rollback chỉ mục và đạt chuẩn độ chính xác truy xuất mẫu (golden retrieval).
- **Cơ chế Rollback (Rollback):** Trỏ phạm vi tri thức (`scope`) quay lại phiên bản chỉ mục hợp lệ trước đó; tuyệt đối không xóa bằng chứng của các lần chạy trước.

Tài liệu tham khảo: [Đặc tả Hệ thống Tri thức Agent 2 GraphRAG-lite](../../docs/agents/agent_2_graphrag_knowledge.md).
