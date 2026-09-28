# Phase 07 — Nền Tảng GraphRAG-lite (GraphRAG-lite Foundation)

**Kết quả (Outcome):** Truy xuất cục bộ có lọc ACL trên các nguồn được phê duyệt `help.Paragraph` và `crm.Product` kèm bằng chứng trích dẫn và cơ chế đóng an toàn khi lỗi (fail-closed).

- **Điều kiện tiên quyết (Prerequisite):** Hoàn thành Phase 01, 03, 04.
- **Ranh giới (Boundary):** Danh sách đen toàn cục (global denylist) của chỉ mục loại trừ tuyệt đối Deal, Payment, Contact, email/chat riêng tư, bản ghi cuộc gọi (transcript) và nhật ký kiểm toán thô. Django áp dụng ACL trước khi xếp hạng vector; sidecar chỉ nhận DTO bằng chứng.
- **Nội dung công việc (Work):** Xây dựng manifest → phân đoạn/băm (chunk/hash) → thực thể/quan hệ staging → tạo vector embeddings → xác thực tính hợp lệ → nâng cấp con trỏ hoạt động bằng CAS (CAS active-pointer promotion); duyệt đồ thị 1–2 bước nhảy (hops); xác thực lại quyền truy cập và phiên bản nguồn tại thời điểm trả lời; phát sự kiện hủy hợp lệ khi thay đổi quyền xem hoặc nội dung.
- **Chốt kiểm soát (Gate):** Vượt qua các bài kiểm thử: từ chối do thiếu ACL, loại trừ bản nháp/chưa xác thực, tính toàn vẹn của trích dẫn, thu hồi quyền nguồn dữ liệu, tranh chấp con trỏ hoạt động, khôi phục chỉ mục và bộ kiểm thử truy xuất chuẩn (golden retrieval tests).
- **Cơ chế khôi phục (Rollback):** Trỏ phạm vi hoạt động về chỉ mục hợp lệ đã xác thực trước đó; tuyệt đối không xóa bằng chứng lượt chạy.

Tài liệu tham khảo: [Agent 2 Tri thức GraphRAG-lite](../../agents/agent_2_graphrag_knowledge.md).
