# Persona-based AI feature execution roadmap
# Lộ trình thực thi tính năng AI theo Persona

## Status
## Trạng thái

**TARGET execution roadmap — no phase is implemented by this document.** It coordinates the architecture specification and one versioned [canonical Stage I plan](plans/260928-multi-agent-crm-stage-i/plan.md).
**Lộ trình thực thi MỤC TIÊU (TARGET) — chưa có phase nào được triển khai trong tài liệu này.** Tài liệu này điều phối đặc tả kiến trúc và [kế hoạch chuẩn tắc Giai đoạn I](../plans/260928-multi-agent-crm-stage-i/plan.md).

## Delivery model
## Mô hình bàn giao

AI features ship per persona and function, not as a single “multi-agent release”. Every packet includes outcome, API, Django domain/data boundary, sidecar behavior, Admin/SPA UX, event contract, isolated tests, release gate and rollback.
Các tính năng AI được phát hành theo từng vai trò (persona) và chức năng cụ thể, không phát hành dồn cục dưới dạng "bản phát hành multi-agent duy nhất". Mỗi gói công việc đều bao gồm kết quả đầu ra, API, ranh giới dữ liệu/domain của Django, hành vi của sidecar, giao diện Admin/SPA, hợp đồng sự kiện, bộ kiểm thử cô lập, chốt nghiệm thu phát hành và quy trình khôi phục (rollback).

```text
Foundation plan
  → Admin governance pilot
  → SPA/BFF read-only workspaces
  → draft/approval workflows
  → one bounded internal action at a time
Kế hoạch nền tảng hạ tầng
  → Thí điểm quản trị Admin
  → Không gian làm việc SPA/BFF chỉ đọc
  → Quy trình soạn nháp/phê duyệt
  → Từng hành động nội bộ có giới hạn độc lập
```

## Program plan
## Chương trình kế hoạch

[Unified Multi-Agent CRM Execution](plans/260928-multi-agent-crm-stage-i/plan.md)
[Kế hoạch thực thi chuẩn tắc Giai đoạn I](../plans/260928-multi-agent-crm-stage-i/plan.md)

> **Kế hoạch thực thi versioned:** [docs/plans/README.md](plans/README.md). `plans/` ở repository root là workspace internal bị Git ignore, không phải nguồn canonical.
> **Kế hoạch thực thi chuẩn tắc:** Toàn bộ kế hoạch được quản lý duy nhất tại thư mục [`plans/README.md`](../plans/README.md).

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

### Unified delivery sequence
### Trình tự bàn giao hợp nhất

| Phase | Canonical plan | Primary outcome | Scope Giai đoạn I |
| Phase | Kế hoạch chuẩn tắc | Kết quả chính | Phạm vi Giai đoạn I |
|---:|---|---|---|
| 01 | [PostgreSQL/recovery](plans/260928-multi-agent-crm-stage-i/phase-01-postgresql-recovery.md) | PostgreSQL cutover and writer fence | Bắt buộc |
| 02 | [Service parity](plans/260928-multi-agent-crm-stage-i/phase-02-service-parity.md) | Complete Admin/non-Admin command parity | Bắt buộc |
| 03 | [Control plane](plans/260928-multi-agent-crm-stage-i/phase-03-control-plane.md) | Policy, proposal, ledger and recovery | Bắt buộc |
| 04 | [LangGraph sidecar](plans/260928-multi-agent-crm-stage-i/phase-04-langgraph-sidecar.md) | No-CRM-DB Gemini sidecar | Bắt buộc |
| 05 | [Approval/reconciliation](plans/260928-multi-agent-crm-stage-i/phase-05-approval-reconciliation.md) | Approval/audit/reconciliation UI | Bắt buộc |
| 06 | [Read-only workspace](plans/260928-multi-agent-crm-stage-i/phase-06-readonly-workspace.md) | Read-only Sales/Operator workspaces | Bắt buộc |
| 07 | [GraphRAG foundation](plans/260928-multi-agent-crm-stage-i/phase-07-graphrag-foundation.md) | ACL-filtered local retrieval | Bắt buộc |
| 08 | [Operations proposals](plans/260928-multi-agent-crm-stage-i/phase-08-operations-proposals.md) | Dedup/conversion proposal workflow | Bắt buộc |
| 09 | [Cited sales guidance](plans/260928-multi-agent-crm-stage-i/phase-09-cited-sales-guidance.md) | Cited product/policy guidance | Bắt buộc |
| 10 | [Deal proposals](plans/260928-multi-agent-crm-stage-i/phase-10-deal-proposals.md) | Explainable Deal proposals | Bắt buộc |
| 11 | Chưa có canonical packet | Memo/task drafts and workload view | Hoãn |
| 12 | Chưa có canonical packet | Scoped aggregate NLQ | Tùy chọn |
| 13 | Chưa có canonical packet | Human-control and staff drafts | Hoãn |
| 14 | Chưa có canonical packet | One reversible internal automation | Hoãn |
| 15 | Chưa có canonical packet | Marketing, VoIP, global knowledge require new plans | Hoãn |
| 01 | [PostgreSQL/recovery](../plans/260928-multi-agent-crm-stage-i/phase-01-postgresql-recovery.md) | Chuyển đổi PostgreSQL và rào chắn dừng ghi (writer fence) | Bắt buộc |
| 02 | [Service parity](../plans/260928-multi-agent-crm-stage-i/phase-02-service-parity.md) | Tương đương lệnh hoàn toàn giữa Admin và non-Admin | Bắt buộc |
| 03 | [Control plane](../plans/260928-multi-agent-crm-stage-i/phase-03-control-plane.md) | Chính sách (Policy), đề xuất, sổ cái và phục hồi | Bắt buộc |
| 04 | [LangGraph sidecar](../plans/260928-multi-agent-crm-stage-i/phase-04-langgraph-sidecar.md) | Sidecar Gemini không truy cập CRM DB | Bắt buộc |
| 05 | [Approval/reconciliation](../plans/260928-multi-agent-crm-stage-i/phase-05-approval-reconciliation.md) | Giao diện phê duyệt/kiểm toán/đối soát | Bắt buộc |
| 06 | [Read-only workspace](../plans/260928-multi-agent-crm-stage-i/phase-06-readonly-workspace.md) | Không gian làm việc Sales/Operator chỉ đọc | Bắt buộc |
| 07 | [GraphRAG foundation](../plans/260928-multi-agent-crm-stage-i/phase-07-graphrag-foundation.md) | Truy xuất cục bộ có phân quyền ACL | Bắt buộc |
| 08 | [Operations proposals](../plans/260928-multi-agent-crm-stage-i/phase-08-operations-proposals.md) | Luồng đề xuất khử trùng lặp và chuyển đổi | Bắt buộc |
| 09 | [Cited sales guidance](../plans/260928-multi-agent-crm-stage-i/phase-09-cited-sales-guidance.md) | Chỉ dẫn sản phẩm/chính sách có trích dẫn | Bắt buộc |
| 10 | [Deal proposals](../plans/260928-multi-agent-crm-stage-i/phase-10-deal-proposals.md) | Đề xuất Deal có khả năng giải trình | Bắt buộc |
| 11 | Chưa có gói chuẩn tắc | Bản nháp Memo/Task và góc nhìn khối lượng công việc | Hoãn |
| 12 | Chưa có gói chuẩn tắc | Truy vấn ngôn ngữ tự nhiên tổng hợp có phạm vi (Scoped NLQ) | Tùy chọn |
| 13 | Chưa có gói chuẩn tắc | Kiểm soát của con người và bản nháp cho nhân sự | Hoãn |
| 14 | Chưa có gói chuẩn tắc | Một tự động hóa nội bộ có khả năng đảo ngược | Hoãn |
| 15 | Chưa có gói chuẩn tắc | Marketing, VoIP, tri thức toàn cục yêu cầu kế hoạch mới | Hoãn |

Every phase remains TARGET until code, migration, tests and deploy evidence exist.
Mọi phase đều duy trì trạng thái MỤC TIÊU (TARGET) cho đến khi có bằng chứng thực tế về mã nguồn, migration, kiểm thử và cấu hình triển khai.

| Persona | First value | Primary UI |
| Vai trò (Persona) | Giá trị ban đầu | Giao diện chính |
|---|---|---|
| Administrator/Ops | governance, recovery, release/index control | Django Admin |
| Operator | intake context, dedup candidates, conversion proposal | Admin then SPA Inbox |
| Sales | cited knowledge, Deal brief, draft next action | Admin pilot then SPA My Work |
| Chief | proposal approvals, memo/task drafts, scoped oversight | Admin then SPA workspace |
| Executive | scoped natural-language aggregates | SPA read-only |
| Employee | task draft and workload suggestion | SPA later |
| Customer | no direct autonomous message in MVP | staff-mediated only |
| Quản trị viên/Vận hành | Quản trị, phục hồi, kiểm soát phát hành/chỉ mục | Django Admin |
| Điều phối viên (Operator) | Ngữ cảnh tiếp nhận, ứng viên trùng lặp, đề xuất chuyển đổi | Admin sau đó tới Hộp thư SPA |
| Nhân viên kinh doanh (Sales) | Tri thức có trích dẫn, tóm tắt Deal, đề xuất bước tiếp theo | Thí điểm Admin sau đó tới SPA Việc của tôi |
| Trưởng bộ phận (Chief) | Phê duyệt đề xuất, bản nháp memo/task, giám sát có phạm vi | Admin sau đó tới Không gian làm việc SPA |
| Lãnh đạo (Executive) | Báo cáo tổng hợp ngôn ngữ tự nhiên có phạm vi | SPA chỉ đọc |
| Nhân viên nội bộ | Bản nháp công việc và gợi ý khối lượng việc | SPA ở giai đoạn sau |
| Khách hàng | Tuyệt đối không nhận tin nhắn tự động trực tiếp trong MVP | Chỉ tương tác qua trung gian nhân sự |

## Non-negotiable rules
## Các quy tắc bất khả xâm phạm

- Django owns authorization, policy, business state, audit and execution.
- Sidecar has no CRM database, ORM or ModelAdmin access.
- SPA BFF token never enters browser; Django rechecks actor/object permission.
- External messages, payment, Deal close, massmail, delete and merge never use bounded auto.
- `NEEDS_ATTENTION` is a reconciled operator state, not a retry button.
- AS-IS code/test/config is implementation truth; all packet routes/models/UI are TARGET until shipped.
- Django nắm giữ toàn quyền về ủy quyền, chính sách, trạng thái nghiệp vụ, kiểm toán và thực thi.
- Sidecar hoàn toàn không có quyền truy cập cơ sở dữ liệu CRM, ORM hay ModelAdmin.
- Token của SPA BFF tuyệt đối không bao giờ được gửi xuống trình duyệt; Django luôn kiểm tra lại quyền hạn chủ thể/đối tượng.
- Tin nhắn gửi ra bên ngoài, thanh toán, đóng Deal, gửi mail hàng loạt, xóa và hợp nhất bản ghi tuyệt đối không bao giờ được tự động hóa có giới hạn (bounded auto).
- Trạng thái `NEEDS_ATTENTION` là trạng thái vận hành cần đối soát của nhân sự, không phải là nút bấm thử lại (retry).
- Mã nguồn/kiểm thử/cấu hình HIỆN HỮU (AS-IS) là sự thật thực thi; toàn bộ routes/models/UI trong các gói công việc đều là MỤC TIÊU (TARGET) cho tới khi đã hoàn thiện phát hành.

## Validation
## Đánh giá và nghiệm thu

Before code changes, use each packet’s release gate. After implementation, update [AI delivery status](site/ai-delivery-status.md) only with source, migration, test and deploy evidence.
Trước khi thay đổi mã nguồn, hãy đối chiếu cổng nghiệm thu phát hành của từng gói công việc. Sau khi triển khai, chỉ cập nhật [Trạng thái bàn giao AI](site/ai-delivery-status.md) khi đã có đầy đủ bằng chứng về mã nguồn, migration, kiểm thử và triển khai thực tế.
