# CẨM NANG BAN GIÁM ĐỐC & TRẠNG THÁI BÀN GIAO AI (EXECUTIVE GUIDE)

> Hợp nhất hướng dẫn dành cho Lãnh đạo cấp cao và bảng công bố trạng thái bàn giao thực tế các tính năng AI.

## 📑 Mục Lục Tài Liệu Hợp Nhất (Consolidated Table of Contents)

- [docs/site/guide_for_company_executives.md](#source-docs-site-guide_for_company_executives-md)
- [docs/site/ai-delivery-status.md](#source-docs-site-ai-delivery-status-md)

---

<a id="source-docs-site-guide_for_company_executives-md"></a>

## 📄 Phần Tài Liệu: `docs/site/guide_for_company_executives.md`

# Cẩm Nang Phân Hệ Trọng Yếu Dành Cho Ban Giám Đốc

Đối với Ban Giám đốc và các nhà quản lý doanh nghiệp, hệ thống CRM mang lại góc nhìn tổng thể để điều phối hoạt động liên phòng ban, giám sát đường ống bán hàng và ra quyết định chiến lược dựa trên dữ liệu thời gian thực.

Ba phân hệ được lãnh đạo sử dụng nhiều nhất gồm: **Quản lý công việc & Tờ trình (Tasks/Memos)**, **Phân hệ Bán hàng (CRM)** và **Báo cáo Phân tích (Analytics)**.

!!! Note "Quyền truy cập toàn diện"
    Mặc định, Ban Giám đốc (nhóm vai trò `chiefs`) có quyền truy cập toàn bộ các phân hệ và dữ liệu trong CRM. Nếu cần ẩn bớt các mục không cần thiết để giao diện gọn gàng, hãy liên hệ Quản trị viên để cấu hình theo nhu cầu cá nhân.

---

## 1. Phân Hệ Quản Lý Công Việc & Tờ Trình (Tasks & Memos)
- **Giám sát xuyên suốt phòng ban**: Giúp lãnh đạo giao việc, kiểm soát tiến độ các dự án trọng điểm mà không cần họp giao ban kéo dài.
- **Phê duyệt Tờ trình (Office Memos)**: Nơi tiếp nhận các đề xuất kinh doanh, tờ trình xin kinh phí từ các bộ phận. Lãnh đạo có thể phê duyệt, phản hồi trong khung chat hoặc chuyển hóa trực tiếp thành công việc giao cho phòng ban liên quan chỉ với 1 click.

---

## 2. Phân Hệ CRM Lõi & Giám Sát Đường Ống Bán Hàng
- Trung tâm quản lý thông tin khách hàng, đối tác chiến lược và các hợp đồng lớn.
- Cho phép lãnh đạo theo sát các thương vụ trọng điểm (Deals), phát hiện các trở ngại trong đàm phán để kịp thời chỉ đạo tháo gỡ.
- Đảm bảo tính liên tục của dữ liệu khi có sự thay đổi nhân sự kinh doanh.

---

## 3. Phân Hệ Báo Cáo Phân Tích (CRM Analytics)
Phân hệ cung cấp các báo cáo thống kê và biểu đồ phân tích chuyên sâu:

[<img src="https://github.com/NotJimmy97/crm-with-multi-agent-system/raw/main/docs/pics/income_summary_thumbnail.png" alt="Báo cáo phân tích CRM" align="right" width="190px" style="float: right"/>](https://github.com/NotJimmy97/crm-with-multi-agent-system/blob/main/docs/pics/income_summary_screenshot.png){target="_blank"}

### Báo Cáo Tổng Hợp Thu Nhập & Dự Báo Dòng Tiền (Income Summary)
- Thống kê chi tiết doanh thu thực thu trong tháng theo từng nhóm sản phẩm và khách hàng.
- **Dự báo dòng tiền 3 tháng**: Phân loại theo 3 cấp độ tin cậy:
  - *Đảm bảo (Guaranteed)*: Hợp đồng đã ký, chờ ngày thanh toán theo kỳ hạn.
  - *Xác suất cao (High-probability)*: Deal ở giai đoạn đàm phán cuối.
  - *Xác suất thấp (Low-probability)*: Cơ hội mới mở.
- Biểu đồ so sánh tăng trưởng doanh thu 12 tháng liên tục và so sánh cùng kỳ năm trước.

### Báo Cáo Phễu Bán Hàng (Sales Funnel)
- Mô hình hóa tỷ lệ chuyển đổi qua từng giai đoạn, chỉ rõ điểm rơi rụng của các cơ hội bán hàng.

### Báo Cáo Nguồn Khách Hàng Tiềm Năng (Lead Sources)
- Phân tích hiệu quả sinh lời trên chi phí tiếp thị của từng kênh để tối ưu hóa ngân sách marketing.



---

<a id="source-docs-site-ai-delivery-status-md"></a>

## 📄 Phần Tài Liệu: `docs/site/ai-delivery-status.md`

# AI modernization delivery status

## Purpose

This page separates shipped CRM behavior from planned multi-agent architecture. Update a row to **Implemented** only with code, migration, test and deploy evidence.

| Capability | Status | Evidence / condition |
|---|---|---|
| Django Admin CRM | Implemented | Existing apps in `webcrm/settings.py` |
| SQLite default database | Implemented | `webcrm/settings.py:27-45` |
| Request/Deal Admin workflows | Implemented | `crm/site/requestadmin.py`, `crm/site/dealadmin.py` |
| Existing massmail sender | Implemented | `massmail/utils/sendmassmail.py` |
| Zadarma call-end webhook | Implemented | `voip/views/voipwebhook.py` |
| PostgreSQL + pgvector | Planned | Separate migration rehearsal, restore proof, integration tests required |
| Django agent control plane | Planned | Models, migrations, policy tests, audit tests required |
| LangGraph/Gemini sidecar | Planned | Authenticated contract, provider review, redaction and recovery tests required |
| GraphRAG-lite local retrieval | Planned | Approved corpus, source ACL, staged index and citation tests required |
| Human handoff / omnichannel | Planned | Conversation/event/outbox/idempotency model required |
| Bounded internal automation | Planned | Per-tool approval/idempotency/rollback gate required |
| VoIP STT/screen pop | Deferred Phase 3B | Provider event contract, privacy, load and end-to-end tests required |
| AI marketing dispatch | Deferred | Approval snapshot, suppression, delivery/audit tests required |

## Architecture documents
## Tài liệu kiến trúc

Canonical TARGET design files are published in this site. They are implementation guidance, not shipped capability claims:
Các tệp thiết kế MỤC TIÊU (TARGET) chuẩn tắc được xuất bản tại đây. Chúng đóng vai trò là hướng dẫn triển khai, không phải tuyên bố về năng lực đã có sẵn trong mã nguồn:

- [Master multi-agent specification](../multi_agent_crm_upgrade_specification.md)
- [LangGraph sidecar execution](../langgraph_sidecar_execution.md)
- [Agent 2 GraphRAG-lite](../agents/agent_2_graphrag_knowledge.md)
- [Canonical Stage I plans](../plans/260928-multi-agent-crm-stage-i/plan.md)
- [Đặc tả tổng thể hệ thống multi-agent](../multi_agent_crm_upgrade_specification.md)
- [Thực thi sidecar LangGraph](../langgraph_sidecar_execution.md)
- [Agent 2 Tri thức GraphRAG-lite](../agents/agent_2_graphrag_knowledge.md)
- [Kế hoạch chuẩn tắc Giai đoạn I (Stage I)](../../plans/260928-multi-agent-crm-stage-i/plan.md)

## Release rule
## Quy tắc phát hành

Architecture documents are TARGET specifications. Existing code, migrations, tests and deployment configuration are implementation truth.
Các tài liệu kiến trúc là đặc tả MỤC TIÊU (TARGET). Mã nguồn, migrations, bộ kiểm thử và cấu hình triển khai thực tế mới là căn cứ xác thực duy nhất cho năng lực hệ thống.



---
