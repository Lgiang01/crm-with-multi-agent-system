# Trạng thái bàn giao hiện đại hóa AI

## Mục đích

Trang này phân định rõ ràng giữa hành vi CRM đã phát hành (shipped) và kiến trúc multi-agent được lập kế hoạch. Chỉ cập nhật một hàng thành **Đã triển khai (Implemented)** khi có đầy đủ bằng chứng về mã nguồn, migration, kiểm thử và cấu hình triển khai.

| Năng lực | Trạng thái | Bằng chứng / Điều kiện nghiệm thu |
|---|---|---|
| Django Admin CRM | Đã triển khai | Các ứng dụng hiện hữu trong `webcrm/settings.py` |
| Cơ sở dữ liệu mặc định SQLite | Đã triển khai | `webcrm/settings.py:27-45` |
| Quy trình Request/Deal trong Admin | Đã triển khai | `crm/site/requestadmin.py`, `crm/site/dealadmin.py` |
| Module gửi email hàng loạt hiện hữu | Đã triển khai | `massmail/utils/sendmassmail.py` |
| Webhook kết thúc cuộc gọi Zadarma | Đã triển khai | `voip/views/voipwebhook.py` |
| PostgreSQL + pgvector | Lập kế hoạch | Yêu cầu diễn tập migration riêng biệt, bằng chứng phục hồi dữ liệu, kiểm thử tích hợp |
| Django agent control plane | Lập kế hoạch | Yêu cầu hoàn thiện models, migrations, kiểm thử chính sách (policy tests), kiểm thử kiểm toán (audit tests) |
| Sidecar LangGraph/Gemini | Lập kế hoạch | Yêu cầu hợp đồng xác thực, đánh giá nhà cung cấp LLM, kiểm thử ẩn danh hóa PII và phục hồi sau sự cố |
| Truy xuất tri thức nội bộ GraphRAG-lite | Lập kế hoạch | Yêu cầu tập dữ liệu được phê duyệt, ACL nguồn tài liệu, đánh chỉ mục phân tầng và kiểm thử trích dẫn |
| Bàn giao cho nhân sự (Human handoff) / Đa kênh | Lập kế hoạch | Yêu cầu mô hình hội thoại, sự kiện outbox và đảm bảo tính bất biến (idempotency) |
| Tự động hóa nội bộ có giới hạn (Bounded internal automation) | Lập kế hoạch | Yêu cầu chốt chặn phê duyệt từng công cụ, tính bất biến và cơ chế khôi phục (rollback) |
| Chuyển đổi giọng nói STT / Hiển thị popup VoIP | Hoãn lại (Phase 3B) | Yêu cầu hợp đồng sự kiện nhà cung cấp, bảo mật quyền riêng tư, kiểm thử tải và kiểm thử đầu-cuối (E2E) |
| Phân phối chiến dịch Marketing bằng AI | Hoãn lại | Yêu cầu snapshot phê duyệt, danh sách loại trừ (suppression), kiểm thử gửi thư và kiểm toán hệ thống |

## Tài liệu kiến trúc

Các tệp thiết kế MỤC TIÊU (TARGET) chuẩn tắc được xuất bản tại trang này. Chúng đóng vai trò là hướng dẫn triển khai, không phải tuyên bố về năng lực đã có sẵn trong mã nguồn:

- [Đặc tả tổng thể hệ thống multi-agent](../multi_agent_crm_upgrade_specification.md)
- [Thực thi sidecar LangGraph](../langgraph_sidecar_execution.md)
- [Agent 2 Tri thức GraphRAG-lite](../agents/agent_2_graphrag_knowledge.md)
- [Kế hoạch chuẩn tắc Giai đoạn I (Stage I)](../plans/260928-multi-agent-crm-stage-i/plan.md)

## Quy tắc phát hành

Các tài liệu kiến trúc là đặc tả MỤC TIÊU (TARGET). Mã nguồn, migrations, bộ kiểm thử và cấu hình triển khai thực tế mới là căn cứ xác thực duy nhất cho năng lực hệ thống.
