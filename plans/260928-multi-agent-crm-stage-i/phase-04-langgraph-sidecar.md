# Phase 04 — Hợp đồng LangGraph Sidecar (LangGraph Sidecar Contract)

**Kết quả đầu ra (Outcome):** Sidecar thực thi các đồ thị đọc dữ liệu và lập đề xuất (graph read/proposal) một cách an toàn, hoàn toàn không kết nối tới cơ sở dữ liệu CRM, không sử dụng Django ORM hay `ModelAdmin`.

- **Điều kiện tiên quyết (Prerequisite):** Hoàn thành Phase 03.
- **Ranh giới kiến trúc (Boundary):** Django gửi sang sidecar các đối tượng truyền dữ liệu (DTO) đã khử dữ liệu cá nhân (PII redacted), có quản lý phiên bản và mang mã định danh luồng `thread_id = AgentRun UUID`; sidecar chỉ trả về các kết quả hoặc đề xuất tuân thủ schema nghiêm ngặt. Tuyến điều hướng năng lực (capability route) bắt buộc phải nằm trong danh sách trắng (allowlist) do Django cấp quyền.
- **Khối lượng công việc (Work):** Xác thực dịch vụ có giới hạn phạm vi người nhận (audience-bound), có thời hạn hết hạn và chống phát lại (replay-resistant); xây dựng bộ chuyển đổi kết nối nhà cung cấp LLM (provider adapter); từ chối ngay lập tức các DTO chứa trường lạ không xác định; tách biệt kho lưu trữ checkpoint đặc quyền tối thiểu; quy định thời gian lưu trữ dữ liệu; thiết lập danh sách trắng các kết nối ra ngoài (egress allowlist); phân loại các trường hợp sự cố sập hệ thống (crash classification).
- **Cấu trúc Đồ thị (Graph Architecture):** Đồ thị `StateGraph` phẳng: định tuyến (route) → tri thức (knowledge) / vận hành (operations) / bán hàng (sales) → gửi đề xuất (submit proposal) → chờ con người duyệt (wait human) → hiển thị kết quả (render). Tuyệt đối không sử dụng mô hình supervisor lồng nhau, bầy đàn (swarm) hoặc node thực thi công cụ trực tiếp.
- **Cổng nghiệm thu (Gate):** Vượt qua toàn bộ kiểm thử: thu hồi chứng thư bảo mật, chặn kết nối ra ngoài trái phép, khử PII, từ chối schema cũ, kiểm chứng không thể truy cập CRM DB, và tự khôi phục sau sự cố; chỉ gọi lệnh ngắt `interrupt()` sau khi Django đã lưu bền vững đề xuất vào cơ sở dữ liệu.
- **Cơ chế Rollback (Rollback):** Vô hiệu hóa phiên bản phát hành hoặc chặn tuyến client; checkpoint tuyệt đối không được phép phát lại các thao tác thay đổi dữ liệu (mutation).

Tài liệu tham khảo: [Hướng dẫn thực thi LangGraph Sidecar](../../docs/langgraph_sidecar_execution.md).
