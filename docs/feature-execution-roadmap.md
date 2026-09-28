# Lộ trình thực thi tính năng AI theo Persona (Feature execution roadmap)

## Trạng thái

**Lộ trình thực thi MỤC TIÊU (TARGET) — chưa có phase nào được triển khai bởi tài liệu này.** Tài liệu này phối hợp đặc tả kiến trúc tổng thể và [kế hoạch chuẩn Stage I](plans/260928-multi-agent-crm-stage-i/plan.md) đã được versioned.

## Mô hình bàn giao (Delivery model)

Các tính năng AI được bàn giao theo từng persona và từng chức năng độc lập, không phải là một đợt phát hành "multi-agent" nguyên khối. Mỗi gói tính năng (packet) bao gồm: kết quả đạt được, API, ranh giới domain/dữ liệu của Django, hành vi của sidecar, trải nghiệm Admin/SPA, hợp đồng sự kiện, các bài test độc lập, chốt chặn release và quy trình rollback.

```text
Kế hoạch nền tảng (Foundation plan)
  → Thí điểm quản trị trên Admin
  → Workspace chỉ đọc trên SPA/BFF
  → Quy trình nháp / phê duyệt
  → Từng hành động tự động hóa nội bộ có giới hạn
```

## Kế hoạch chương trình (Program plan)

[Thực thi Multi-Agent CRM Stage I](plans/260928-multi-agent-crm-stage-i/plan.md)

> **Kế hoạch thực thi versioned:** [docs/plans/README.md](plans/README.md). Thư mục `plans/` ở repository root là workspace nội bộ bị Git ignore, không phải nguồn liên kết canonical.

### Giai đoạn I — phạm vi triển khai (Agent 0–4)

Giai đoạn I chỉ triển khai năm agent từ **Agent 0** đến **Agent 4**. Phạm vi bắt buộc kết thúc tại **Phase 10**; **Phase 12** là tùy chọn nếu cần NLQ Analytics read-only của Agent 3. Không triển khai Phase 11, 13, 14 hoặc 15 trong giai đoạn này.

| Giai đoạn | Phase | Agent phụ trách | Kết quả |
|---|---:|---|---|
| Nền tảng hạ tầng và Control Plane | 01 | Hạ tầng | PostgreSQL, pgvector, writer fence |
|  | 02 | Domain | Tương đương lệnh Admin/non-Admin |
|  | 03 | Agent 0 + 1 | Policy, proposal, ledger, recovery |
|  | 04 | Agent 1 | Gemini sidecar không truy cập CRM DB |
|  | 05 | Agent 0 + 1 | Approval, audit, reconciliation |
|  | 06 | Frontend/BFF | Workspace Sales/Operator chỉ đọc |
| Năng lực chuyên biệt | 07 | Agent 2 | Local retrieval có ACL |
|  | 08 | Agent 3 | Intake, dedup, conversion proposal |
|  | 09 | Agent 2 + 4 | Hướng dẫn tri thức có trích dẫn |
|  | 10 | Agent 3 + 4 | Deal proposal có giải thích |
| Tùy chọn | 12 | Agent 3 | NLQ aggregate read-only |

```text
01 → 02 → 03 → 04 → 05 → 06
                 ↘ 07 → 09 → 10
                 ↘ 08
                 ↘ 12 (tùy chọn)
```

**Hoãn sang giai đoạn sau:** Phase 11 (Agent 5, Chief task/memo), Phase 13–14 (Agent 6, human handoff và bounded internal action), Phase 15 (Agent 7–8, VoIP/STT và Marketing/Massmail).

### Trình tự bàn giao hợp nhất (Unified delivery sequence)

| Phase | Kế hoạch chuẩn | Kết quả chính | Phạm vi Giai đoạn I |
|---|---|---|---|
| 01 | [PostgreSQL/recovery](plans/260928-multi-agent-crm-stage-i/phase-01-postgresql-recovery.md) | Chuyển đổi PostgreSQL và writer fence | Bắt buộc |
| 02 | [Service parity](plans/260928-multi-agent-crm-stage-i/phase-02-service-parity.md) | Tương đương hoàn toàn giữa lệnh Admin và non-Admin | Bắt buộc |
| 03 | [Control plane](plans/260928-multi-agent-crm-stage-i/phase-03-control-plane.md) | Chính sách, đề xuất, sổ cái và phục hồi | Bắt buộc |
| 04 | [LangGraph sidecar](plans/260928-multi-agent-crm-stage-i/phase-04-langgraph-sidecar.md) | Gemini sidecar không truy cập CRM DB | Bắt buộc |
| 05 | [Approval/reconciliation](plans/260928-multi-agent-crm-stage-i/phase-05-approval-reconciliation.md) | Giao diện phê duyệt, kiểm toán và đối soát | Bắt buộc |
| 06 | [Read-only workspace](plans/260928-multi-agent-crm-stage-i/phase-06-readonly-workspace.md) | Workspace chỉ đọc cho Sales và Operator | Bắt buộc |
| 07 | [GraphRAG foundation](plans/260928-multi-agent-crm-stage-i/phase-07-graphrag-foundation.md) | Truy xuất cục bộ có bộ lọc ACL | Bắt buộc |
| 08 | [Operations proposals](plans/260928-multi-agent-crm-stage-i/phase-08-operations-proposals.md) | Quy trình đề xuất khử trùng lặp và chuyển đổi | Bắt buộc |
| 09 | [Cited sales guidance](plans/260928-multi-agent-crm-stage-i/phase-09-cited-sales-guidance.md) | Hướng dẫn sản phẩm/chính sách có trích dẫn | Bắt buộc |
| 10 | [Deal proposals](plans/260928-multi-agent-crm-stage-i/phase-10-deal-proposals.md) | Đề xuất Deal có giải thích rõ ràng | Bắt buộc |
| 11 | Chưa có canonical packet | Bản nháp memo/task và xem tải công việc | Hoãn |
| 12 | Chưa có canonical packet | Truy vấn tự nhiên NLQ tổng hợp theo phạm vi | Tùy chọn |
| 13 | Chưa có canonical packet | Kiểm soát con người và bản nháp hỗ trợ nhân viên | Hoãn |
| 14 | Chưa có canonical packet | Một nhóm tự động hóa nội bộ có thể hoàn tác | Hoãn |
| 15 | Chưa có canonical packet | Marketing, VoIP, tri thức toàn cục (cần kế hoạch mới) | Hoãn |

Mọi phase đều duy trì trạng thái MỤC TIÊU (TARGET) cho đến khi có code, migration, test và bằng chứng triển khai thực tế.

| Persona | Giá trị đầu tiên | Giao diện chính (UI) |
|---|---|---|
| Quản trị viên / Ops | Quản trị, phục hồi, kiểm soát release / chỉ mục | Django Admin |
| Điều phối viên (Operator) | Ngữ cảnh tiếp nhận, ứng viên trùng lặp, đề xuất chuyển đổi | Admin, sau đó là SPA Inbox |
| Nhân viên kinh doanh (Sales) | Tri thức có trích dẫn, tóm tắt Deal, đề xuất hành động tiếp | Thí điểm Admin, sau đó là SPA My Work |
| Lãnh đạo (Chief) | Phê duyệt đề xuất, nháp memo/task, giám sát theo phạm vi | Admin, sau đó là SPA Workspace |
| Ban giám đốc (Executive) | Báo cáo tổng hợp bằng ngôn ngữ tự nhiên có phân phạm vi | SPA chỉ đọc |
| Nhân viên (Employee) | Bản nháp công việc và gợi ý khối lượng công việc | SPA ở giai đoạn sau |
| Khách hàng (Customer) | Không tự động gửi tin trực tiếp trong MVP | Chỉ thông qua nhân viên hỗ trợ |

## Các quy tắc bất biến (Non-negotiable rules)

- Django nắm quyền phân quyền, chính sách, trạng thái nghiệp vụ, kiểm toán và thực thi.
- Sidecar tuyệt đối không có quyền truy cập database CRM, ORM hay ModelAdmin.
- Token của SPA BFF không bao giờ đi vào trình duyệt; Django luôn kiểm tra lại quyền tác nhân/đối tượng ở phía server.
- Tin nhắn gửi ra ngoài, thanh toán, đóng Deal, gửi massmail, xóa và gộp dữ liệu tuyệt đối không dùng tự động hóa có giới hạn.
- `NEEDS_ATTENTION` là trạng thái đối soát của người vận hành, không phải là một nút bấm thử lại (retry).
- Mã nguồn, test và cấu hình HIỆN TRẠNG (AS-IS) là chân lý triển khai; mọi route, model, giao diện trong packet đều là MỤC TIÊU (TARGET) cho đến khi được ship chính thức.

## Thẩm định (Validation)

Trước khi thay đổi code, hãy sử dụng cổng release của từng packet. Sau khi triển khai xong, chỉ cập nhật [Trạng thái bàn giao AI](site/ai-delivery-status.md) khi đã đính kèm đầy đủ bằng chứng mã nguồn, migration, test và triển khai thực tế.
