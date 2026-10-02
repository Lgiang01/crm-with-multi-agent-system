# KẾ HOẠCH THỰC THI CHUẨN TẮC & TỔNG THỂ MULTI-AGENT CRM

> Hợp nhất quy chế quản trị kế hoạch, Kế hoạch Giai đoạn I (Agent 0-4) và Kế hoạch Hợp nhất 15 Phase.

## 📑 Mục Lục Tài Liệu Hợp Nhất (Consolidated Table of Contents)

- [plans/README.md](#source-plans-README-md)
- [plans/260928-multi-agent-crm-stage-i/plan.md](#source-plans-260928-multi-agent-crm-stage-i-plan-md)
- [plans/260926-multi-agent-crm-unified-execution/plan.md](#source-plans-260926-multi-agent-crm-unified-execution-plan-md)

---

<a id="source-plans-README-md"></a>

## 📄 Phần Tài Liệu: `plans/README.md`

# Kế hoạch thực thi duy nhất

## Đọc kế hoạch này

**Kế hoạch thực thi chuẩn tắc được lưu trữ duy nhất tại thư mục `plans/`:**

1. **Kế hoạch Thực thi Hợp nhất Toàn diện (Unified Execution Plan - 15 Phases):**
   ```text
   plans/260926-multi-agent-crm-unified-execution/plan.md
   ```
   Đây là **single source of truth** toàn diện cho toàn bộ triển khai Multi-Agent CRM: migration, service parity, control plane, sidecar, Admin governance, SPA/BFF, Operator, Sales, Chief, Executive, Handoff và deferred tracks.

2. **Kế hoạch Rút gọn Giai đoạn I (Stage I Canonical Packets - Phase 01–10):**
   ```text
   plans/260928-multi-agent-crm-stage-i/plan.md
   ```
   Tập trung chuyên sâu cho phạm vi Agent 0 đến Agent 4 với các ràng buộc khắt khe về LangGraph sidecar, ranh giới Django DB, và cơ chế kiểm soát fail-closed.

## Phạm vi Giai đoạn I

Chỉ triển khai năm agent từ **Agent 0** đến **Agent 4**: Phase 01–10 là bắt buộc, Phase 12 là tùy chọn cho NLQ Analytics read-only. Phase 11, 13, 14 và 15 là backlog giai đoạn sau; không triển khai, không chạy gate và không đưa vào release Giai đoạn I.

## Cấu trúc thư mục plans/

```text
plans/
├── README.md
├── 260926-multi-agent-crm-unified-execution/    # Kế hoạch chi tiết 15 phase
│   ├── plan.md
│   └── phase-01-...md đến phase-15-...md
└── 260928-multi-agent-crm-stage-i/              # Gói thực thi chuẩn hóa Stage I (Agent 0–4)
    ├── plan.md
    └── phase-01-...md đến phase-10-...md
```

## Quy tắc cập nhật

1. Mọi thay đổi scope/phase/gate sửa trong canonical plan trước.
2. Cập nhật `docs/feature-execution-roadmap.md` nếu ordering/outcome đổi.
3. Cập nhật `docs/site/ai-delivery-status.md` chỉ sau khi code, migration, test và deploy evidence tồn tại.
4. Không tạo plan mới trùng scope; mở plan mới chỉ cho track deferred sau Phase 15 được phê duyệt.

## Trạng thái

`pending` — chưa triển khai code từ canonical plan.

## Phạm vi chi tiết đã bổ sung

Mỗi phase trong canonical plan hiện có thêm mục **Detailed execution packet**. Mục này là phần giao việc thực thi, không thay thế các requirements/gate đã có, và phải được đọc cùng phase gốc. Nó bổ sung:

- file/code anchor AS-IS và điểm tích hợp cần kiểm tra trước khi sửa;
- trình tự backend/domain/API/database/sidecar/UI theo từng chức năng;
- DTO, state machine, idempotency, authorization, error và rollback behavior;
- trạng thái UI/UX, accessibility, responsive, i18n và nguyên tắc không hiển thị proposal như kết quả đã áp dụng;
- event/log ownership, redaction, correlation/causation/trace và retention;
- test fixture, unit/contract/integration/concurrency/security/recovery/browser cases cùng bằng chứng release.

Các tài liệu TARGET trong `docs/` vẫn là thiết kế, không phải bằng chứng capability đã ship. Đặc biệt, repo hiện chưa có `agent_runtime`, sidecar, frontend package, PostgreSQL/pgvector hoặc BFF; các phase tương ứng phải tạo các thành phần này theo gate. Dashboard prototype chưa commit trong worktree có số liệu mẫu hard-code không được dùng làm dữ liệu production và phải được thay bằng context/query server-scope trước khi nghiệm thu Phase 06.

## Chuẩn completeness bắt buộc cho từng chức năng

Mỗi phase đã có `Function completeness packet` với inventory persona → outcome → evidence tối thiểu và tám mục bắt buộc: Mục tiêu & Kết quả, Backend API, Frontend & UI/UX, AI Agent Design, Database, Logging & Observability, Test Plan, Rollback & Recovery. Mỗi packet cũng ghi `Open Questions / Uncertainties` và dùng `[UNCERTAIN: ...]` hoặc `[CONFLICT: ...]` khi source/docs chưa đủ hoặc không đồng nhất.

UI phải xử lý đủ `loading`, `empty`, `unavailable`, `forbidden`, `stale`, `degraded`, `success`, `ambiguous-error`. Test tối thiểu mặc định là 5 unit, 3 contract mỗi DTO/endpoint, 4 integration, 4 security, 3 recovery và 2 browser journey mỗi chức năng; phase có rủi ro cao nâng số lượng ngay trong inventory. Test phải assert side effect thực tế và có breaking test trước khi sửa bug.



---

<a id="source-plans-260928-multi-agent-crm-stage-i-plan-md"></a>

## 📄 Phần Tài Liệu: `plans/260928-multi-agent-crm-stage-i/plan.md`

---
title: Multi-Agent CRM Giai đoạn I (Stage I)
status: TARGET
scope: Agent 0–4
---

# Multi-Agent CRM Giai đoạn I (Stage I) — Phase 01–10

## Mục tiêu

Triển khai các tác nhân từ **Agent 0 đến Agent 4** mà không vượt qua (bypass) quyền kiểm soát của Django Admin hay biến LangGraph thành tầng điều khiển (control plane). Django nắm giữ nguồn chân lý nghiệp vụ (business truth); sidecar chỉ thực hiện các thao tác đọc, lập bản thảo (draft) và tạo đề xuất hành động (proposal) tuân thủ nghiêm ngặt schema đã được xác thực.

## Bảng ánh xạ tổng thể (Crosswalk)

| Phase tổng thể | Gói công việc chuẩn tắc | Kết quả đầu ra |
|---|---|---|
| 0 — Di chuyển DB & Phục hồi | 01 | PostgreSQL 16, pgvector, writer fence, bằng chứng khôi phục (restore proof) |
| 1 — Service & Tầng điều khiển | 02–03 | Tính tương đương service, chính sách (policy), sổ cái (ledger), khôi phục |
| 2 — Sidecar chỉ đọc | 04, 06–09 | Sidecar có xác thực, không gian làm việc, GraphRAG, các đề xuất |
| 3 — Bản thảo, Phê duyệt & Bàn giao | 05, 10 | Phê duyệt/kiểm toán/đối soát, đề xuất Deal có khả năng giải trình |
| 4–5 | Nằm ngoài Giai đoạn I | Tự động hóa có giới hạn, đa kênh (omnichannel), VoIP, marketing |

## Chuỗi phụ thuộc

```text
01 → 02 → 03 → 04 → 05 → 06
                 ├→ 07 → 09 → 10
                 └→ 08 ──────────┘
```

## Danh sách gói công việc (Packets)

| Phase | Gói công việc | Agent đảm nhiệm | Cổng nghiệm thu chính (Gate) |
|---:|---|---|---|
| 01 | [PostgreSQL & Phục hồi](phase-01-postgresql-recovery.md) | Nền tảng (Foundation) | Khôi phục cô lập + Hàng rào chặn ghi (Writer fence) |
| 02 | [Tính tương đương Dịch vụ](phase-02-service-parity.md) | Nghiệp vụ Domain | Hồi quy toàn diện giữa Admin và non-Admin |
| 03 | [Tầng điều khiển Django](phase-03-control-plane.md) | Agent 0, 1 | Kiểm soát chính sách + Tính lũy thừa (Idempotency) của sổ cái |
| 04 | [Hợp đồng LangGraph Sidecar](phase-04-langgraph-sidecar.md) | Agent 1 | Xác thực dịch vụ / Khôi phục khi không có CRM DB |
| 05 | [Phê duyệt & Đối soát](phase-05-approval-reconciliation.md) | Agent 0, 1 | Nhận quyền nguyên tử (Atomic claim) + Trạng thái NEEDS_ATTENTION |
| 06 | [Không gian làm việc chỉ đọc](phase-06-readonly-workspace.md) | Agent 1 | Kiểm soát ACL / Khử PII / Chế độ chạy bóng (Shadow) |
| 07 | [Nền tảng GraphRAG-lite](phase-07-graphrag-foundation.md) | Agent 2 | Chặn ACL / Tính hợp lệ của trích dẫn / Rollback chỉ mục |
| 08 | [Đề xuất Vận hành](phase-08-operations-proposals.md) | Agent 3 | Tuyệt đối không thay đổi dữ liệu trước khi được phê duyệt |
| 09 | [Hướng dẫn Bán hàng có trích dẫn](phase-09-cited-sales-guidance.md) | Agent 2, 4 | Dữ liệu đầu ra chỉ đọc, có căn cứ kiểm chứng (Grounded) |
| 10 | [Đề xuất Deal có giải trình](phase-10-deal-proposals.md) | Agent 3, 4 | Bằng chứng nghiệp vụ service / chính sách / phê duyệt |

## Các phạm vi loại trừ trong Giai đoạn I (Stage I Exclusions)

Các thành phần sau hoàn toàn nằm ngoài phạm vi Giai đoạn I:
- Agent 5 đến Agent 8;
- Truy vấn ngôn ngữ tự nhiên (NLQ) trong Phase 12;
- Tự động hóa tác vụ không có người duyệt;
- Gửi thông tin trực tiếp ra ngoài hệ thống (external send);
- Ghi nhận thanh toán (payment);
- Đánh dấu Deal thành công/thất bại (Deal won/lost);
- Thao tác xóa/hợp nhất bản ghi (delete/merge);
- Phát tán email hàng loạt (massmail dispatch);
- Các cổng kết nối công khai (public connectors);
- Hệ thống thoại VoIP / Nhận diện giọng nói (STT);
- Thuật toán GraphRAG toàn cục / tóm tắt cộng đồng (global/community GraphRAG).

## Quy chuẩn phát hành toàn cục (Global Release Rules)

- **Nguyên tắc xác thực:** Django suy ra danh tính tác nhân và phạm vi phân quyền; payload từ client/sidecar tuyệt đối không được tự chọn quyền hạn hay mức độ rủi ro.
- **Tính duy nhất của lời gọi công cụ:** Định danh `ToolInvocation(run_id, tool_call_id)` là duy nhất; mọi lượt replay đều trả về kết quả bền vững đã lưu trước đó.
- **Trạng thái cần can thiệp:** Trạng thái `NEEDS_ATTENTION` lập tức chặn mọi nỗ lực retry tự động và bắt buộc phải có chuyên viên đối soát chỉ định xử lý.
- **Điểm khôi phục (Checkpoints):** Checkpoints chỉ phục vụ khôi phục quá trình thực thi graph, tuyệt đối không đại diện cho tính đúng đắn của phê duyệt hay tác động nghiệp vụ.
- **Thẩm định trích dẫn:** Trích dẫn tri thức bắt buộc phải vượt qua bước kiểm tra quyền truy cập và tính cập nhật của bản sửa đổi (revision) tại thời điểm phản hồi.
- **Bảo mật dữ liệu cá nhân (PII):** PII phải được loại bỏ hoàn toàn khỏi logs, checkpoints và ngữ cảnh gửi tới nhà cung cấp mô hình (provider), ngoại trừ các trường tối thiểu đã được phê duyệt.

## Định dạng bằng chứng nghiệm thu (Evidence Format)

Mỗi gói bàn giao sau khi hoàn thành bắt buộc phải ghi nhận: danh tính người chịu trách nhiệm, mã sửa đổi mã nguồn/migration, câu lệnh kiểm thử kèm log kết quả thực tế, phiên bản cấu hình/triển khai, quyết định rollback, và số lượng các mục đối soát chưa giải quyết. Nếu thiếu bằng chứng kiểm chứng, phase đó bắt buộc phải giữ nguyên trạng thái `TARGET`.



---

<a id="source-plans-260926-multi-agent-crm-unified-execution-plan-md"></a>

## 📄 Phần Tài Liệu: `plans/260926-multi-agent-crm-unified-execution/plan.md`

---
title: "Thực thi Hợp nhất CRM Đa Agent (Unified Multi-Agent CRM Execution)"
description: "Nguồn thực thi duy nhất cho nền tảng CRM và các tính năng theo Persona."
status: pending
priority: P1
effort: "84-127d cùng các luồng trì hoãn cần phê duyệt riêng"
branch: "[UNVERIFIED: workspace không phải là Git worktree]"
tags: [django, crm, ai, migration, safety]
created: 2026-09-26
---

# Thực thi Hợp nhất CRM Đa Agent (Unified Multi-Agent CRM Execution)

> **Đây là kế hoạch thực thi duy nhất.** Bắt đầu tại [plans/README.md](../README.md), sau đó chạy phase theo thứ tự dưới đây.

## Phạm vi (Scope)

Django CRM vẫn là hệ thống ghi nhận gốc (system of record). Django nắm giữ quyền xác thực/phân quyền (authorization), chính sách (policy), kiểm toán (audit), sổ cái thực thi (execution ledger) và quyền ghi CRM (CRM write). Sidecar chỉ chạy suy luận LangGraph/Gemini, sinh bản nháp/đề xuất có cấu trúc (structured draft/proposal); tuyệt đối không có quyền truy cập CRM DB, ORM hay ModelAdmin.

### Giai đoạn I — Agent 0–4

Giai đoạn I chỉ triển khai năm agent từ **Agent 0** đến **Agent 4**. Phase 01–10 là phạm vi bắt buộc; Phase 12 là tùy chọn khi cần NLQ Analytics aggregate-only/read-only cho Agent 3. Phase 11, 13, 14 và 15 không thuộc Giai đoạn I: giữ trong canonical plan làm backlog cho giai đoạn sau, không mở implementation packet, gate hay release theo phạm vi hiện tại.

## Quy tắc Bất biến (Non-negotiable rules)

- Lộ trình triển khai (Rollout): `READ_ONLY → SHADOW → DRAFT → APPROVAL → BOUNDED_AUTO`.
- Thông điệp đối ngoại (External message), thanh toán (payment), chốt Deal won/lost, gửi thư hàng loạt (massmail), xóa (delete) và hợp nhất (merge) tuyệt đối không tự động hóa giới hạn (không bounded-auto).
- Tác dụng phụ mơ hồ (Ambiguous side effect) → chuyển trạng thái `NEEDS_ATTENTION`; cấm thử lại mù quáng (blind retry).
- Mỗi phase bắt buộc phải vượt qua gate kiểm định trước khi phase kế tiếp bắt đầu.
- Mọi phạm vi mới phát sinh đều phải sửa đổi trên canonical plan này trước khi viết code.

## Danh mục Phase (Phase index)

| # | File chi tiết | Kết quả đạt được (Outcome) |
| ---: | --- | --- |
| 01 | [PostgreSQL migration + recovery](phase-01-postgresql-migration-recovery.md) | Diễn tập cutover, rào chắn ghi (writer fence), khôi phục/quay lui (restore/cutback) |
| 02 | [Service extraction parity](phase-02-service-extraction-parity.md) | Tính tương đương câu lệnh Admin và non-Admin |
| 03 | [Django control plane](phase-03-django-control-plane.md) | Run, proposal, policy, ledger, audit, khôi phục sự cố |
| 04 | [Sidecar + Gemini security](phase-04-sidecar-gemini-security.md) | Ranh giới an toàn AI không truy cập CRM DB |
| 05 | [Admin governance cockpit](phase-05-admin-governance-cockpit.md) | Phê duyệt (approval), kiểm toán (audit), đối soát (reconciliation) |
| 06 | [SPA + BFF read-only](phase-06-spa-bff-readonly.md) | Không gian làm việc cho Sales và Operator |
| 07 | [Knowledge foundation](phase-07-knowledge-foundation.md) | Truy xuất phân tầng theo phạm vi và trích dẫn nguồn |
| 08 | [Operator intake/dedup/conversion](phase-08-operator-intake-dedup-conversion.md) | Luồng đề xuất chuyển đổi an toàn cho Operator |
| 09 | [Sales knowledge guidance](phase-09-sales-knowledge-guidance.md) | Hướng dẫn kèm trích dẫn / trả lời không biết (no-answer) |
| 10 | [Sales Deal guidance](phase-10-sales-deal-guidance.md) | Đề xuất giai đoạn/chốt Deal dưới sự phê duyệt |
| 11 | [Chief Task/Memo workspace](phase-11-chief-task-memo-workspace.md) | Soạn thảo Task và giao diện giám sát khối lượng công việc |
| 12 | [Scoped Executive analytics](phase-12-scoped-executive-analytics.md) | Truy vấn ngôn ngữ tự nhiên (NLQ) chỉ đọc dữ liệu tổng hợp |
| 13 | [Human handoff + Staff Copilot](phase-13-human-handoff-staff-copilot.md) | Quyền kiểm soát của con người và tạo bản nháp |
| 14 | [Bounded internal action](phase-14-bounded-internal-action.md) | Một nhóm tự động hóa nội bộ có giới hạn nghiêm ngặt |
| 15 | [Deferred external tracks](phase-15-deferred-external-tracks.md) | Marketing, VoIP, tri thức toàn cục cần phê duyệt riêng |

## Thứ tự phụ thuộc (Dependency order)

```text
[Giai đoạn I — Agent 0–4]
01 → 02 → 03 → 04 → 05 → 06
                 ↘ 07 → 09 → 10
                 ↘ 08
                 ↘ 12 (tùy chọn)

[Giai đoạn sau — không triển khai]
03 → 11 (Agent 5)
10 → 13 → 14 (Agent 6)
13 → 15 (Agent 7–8; cần phê duyệt riêng)
```

## Các hợp đồng dùng chung (Shared contracts)

### Mutation API

Sử dụng Same-site session, xác thực CSRF/origin, header `Idempotency-Key`, actor/scope được suy luận từ phía server, xác thực schema/release và phản hồi kết quả ghi sổ cái cuối cùng (terminal-ledger response). Khi request gửi lại (replay) sẽ trả về kết quả đã lưu trữ.

### Vỏ bọc sự kiện (Event envelope)

```text
event_name · schema_version · event_id · emitted_at_utc
producer · consumer · correlation_id · causation_id · traceparent
run_id · proposal_id · tool_call_id · release_id
actor_ref · scope_ref · idempotency_key_hash · redaction_class
delivery_semantics · payload
```

Bên nhận sự kiện (Consumers) thực hiện khử trùng lặp theo `event_id` kết hợp với business key. Các trường bổ sung mới (additive fields) giữ nguyên phiên bản schema; các thay đổi phá vỡ tính tương thích hoặc thay đổi ngữ nghĩa sẽ tạo phiên bản mới. Schema phiên bản không xác định phải dừng xử lý ngay lập tức (fail-closed).

### Tiêu chí hoàn thành (Completion criteria)

Giai đoạn I hoàn tất khi Phase 01–10 (và Phase 12 nếu được chọn) pass gate; các bài kiểm tra hồi quy Admin cũ vẫn xanh (pass 100%); không còn tồn đọng lỗi `NEEDS_ATTENTION` chưa xử lý; mọi quyền ghi được kích hoạt đều có ledger/audit/kill switch; UI E2E pass đầy đủ trên các độ phân giải 375/768/1440. Phase 11, 13, 14 và 15 tiếp tục hoãn cho đến khi giai đoạn sau được phê duyệt.

## Tài liệu tham chiếu (Documentation)

- [Lộ trình thực thi (Execution roadmap)](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/docs/feature-execution-roadmap.md)
- [Tài liệu kiến trúc (Architecture docs)](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/docs/README.md)
- [Trạng thái bàn giao AI (AI delivery status)](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/docs/site/ai-delivery-status.md)

## Phương pháp thực thi chi tiết (Phụ lục bổ sung)

Phụ lục này giúp phác thảo phase hiện tại có thể thực thi trực tiếp trên codebase hiện có. Phụ lục không làm thay đổi thứ tự phase hay nới lỏng bất kỳ release gate nào. Mọi tính năng đều được bàn giao dưới dạng một gói độc lập có thể review độc lập: kết quả người dùng → cấp quyền server → thao tác domain/dữ liệu → API DTO → hành vi sidecar → các trạng thái UI → bằng chứng event/log → test cô lập → rollout và rollback.

### Hiện trạng và các ràng buộc của repository hiện tại

- Ứng dụng đang chạy là kiến trúc nguyên khối Django 6.0.7 MVT/Admin. File [webcrm/settings.py](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/webcrm/settings.py) hiện mặc định dùng SQLite và [webcrm/urls.py](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/webcrm/urls.py) hiển thị các route Admin/CRM có tiền tố bí mật kèm theo contact-form công khai và các route VoIP.
- `INSTALLED_APPS` bao gồm `crm`, `tasks`, `massmail`, `analytics`, `help`, `chat`, `voip`, `common`, `settings` và `quality`; hiện chưa có bất kỳ cài đặt nào cho `agent_runtime`, sidecar, LangGraph, Gemini SDK, Celery, Django Ninja, PostgreSQL hay pgvector.
- Quyền ghi dữ liệu hiện tại tập trung trong [crm/site/requestadmin.py](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/crm/site/requestadmin.py), [crm/site/dealadmin.py](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/crm/site/dealadmin.py), [tasks/site/taskadmin.py](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/tasks/site/taskadmin.py), [tasks/site/tasksbasemodeladmin.py](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/tasks/site/tasksbasemodeladmin.py), các helper nạp Request/email/contact-form và VoIP webhook. Những luồng này là đầu vào của bài kiểm tra đặc trưng (characterization-test inputs), không phải mã nguồn cũ có thể tùy tiện loại bỏ.
- Các cờ vai trò người dùng được suy luận theo từng request trong [common/utils/usermiddleware.py](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/common/utils/usermiddleware.py) từ các nhóm như `superoperators`, `operators`, `chiefs`, `managers`, `accountants`, `task_operators` và `department heads`. Model `Task` kế thừa từ `TaskBase`, không phải `Base1`; model này không có trường `department_id` dùng chung.
- Trình chạy test hiện tại là Django `manage.py test`; chưa có gói frontend, dự án Next.js hay cấu hình Playwright. Bất kỳ phase nào liên quan tới SPA/BFF đều phải bàn giao quyết định bootstrap repo, lockfile, lệnh CI và khung kiểm thử trình duyệt (browser harness).
- [common/site/dashboard.py](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/common/site/dashboard.py) và các template dashboard hiện đang nằm trong worktree nhưng chưa commit. Bản prototype này chứa các giá trị KPI/pipeline hard-code mẫu; bắt buộc phải coi đây là khung giàn giáo UI tạm thời cho đến khi được thay thế bằng dữ liệu có phạm vi từ server và được kiểm chứng các trạng thái empty/unavailable. Tuyệt đối không công bố các giá trị này hoặc đánh giá hoàn thành phase dashboard chỉ qua giao diện bên ngoài.
- File [webcrm/settings.py](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/webcrm/settings.py) hiện chứa các secret/thông tin đăng nhập môi trường dev và `DEBUG=True`. Tăng cường bảo mật production và xoay vòng secret là điều kiện tiên quyết cho bất kỳ triển khai BFF, sidecar hay migration nào mở ra bên ngoài; không bước lập kế hoạch nào được sao chép các giá trị này sang service mới.

### Gói triển khai dùng chung cho từng chức năng (Shared implementation packet)

1. **Actor và phạm vi (Actor and scope):** Suy luận actor đã xác thực, nhóm quyền, phòng ban trực thuộc, quyền trên đối tượng (object permission) và phiên bản session hiện tại ngay tại server. Từ chối mọi thẩm quyền actor/phòng ban/vai trò/bản ghi được truyền qua JSON, query string hoặc output từ sidecar.
2. **Ranh giới đọc (Read boundary):** Chỉ nạp các trường tối thiểu cần thiết cho chức năng thông qua query/helper có phạm vi được định danh. Áp dụng ACL trước khi xếp hạng (ranking), tổng hợp (aggregation) hoặc dựng prompt. Kiểm tra lại quyền truy cập ngay trước khi trả về trích dẫn (citation) hoặc xác nhận quyền thực thi thay đổi (mutation).
3. **Ranh giới ghi (Mutation boundary):** Xác thực DTO có phiên bản, tạo/tái sử dụng idempotency key, khóa đối tượng đích và đề xuất (lock target & proposal), chạy domain command đã trích xuất bên trong `transaction.atomic()`, chèn thêm dòng kiểm toán (audit) và outbox trong cùng commit, sau đó trả về kết quả cuối cùng đã lưu. Hết thời gian chờ (timeout) sau commit không xác định là lỗi `NEEDS_ATTENTION`, tuyệt đối không tự động retry.
4. **Chuẩn vỏ bọc API (API envelope):** Tất cả các endpoint JSON sử dụng định dạng `{success, data, error, meta}`. Trong đó `meta` bao gồm `schema_version`, `request_id`, `correlation_id`, `traceparent`, `generated_at` và phân trang (nếu có). Lỗi sử dụng các mã định danh chuẩn (`AUTH_REQUIRED`, `FORBIDDEN_SCOPE`, `VALIDATION_ERROR`, `STALE_REVISION`, `DUPLICATE_REQUEST`, `POLICY_BLOCKED`, `PROVIDER_UNAVAILABLE`, `NEEDS_ATTENTION`) kèm thông điệp an toàn cho người dùng; stack trace chỉ lưu tại server.
5. **Trạng thái giao diện (UI state):** Mỗi màn hình phải triển khai đủ 8 trạng thái: loading, empty, unavailable/not-released, forbidden, stale, provider-degraded, success và ambiguous-error. Bản đề xuất (proposal) phải hiển thị phân biệt rõ ràng với kết quả đã áp dụng thực tế; huy hiệu thành công cuối cùng chỉ được hiển thị dựa trên trạng thái sổ cái của Django.
6. **Ghi log (Logging):** Phát ra một sự kiện có cấu trúc tại từng ranh giới (tiếp nhận, cấp quyền/chặn, yêu cầu/phản hồi sidecar, đề xuất, phê duyệt, câu lệnh, outbox, kết thúc/đối soát). Log lại ID, mã băm, mã nguyên nhân, phiên bản và thời gian thực thi; ẩn danh (redact) họ tên, email, số điện thoại, nội dung tin nhắn, prompt, token, thông tin xác thực và các trường CRM thô.
7. **Kiểm thử (Tests):** Viết unit/contract test tái hiện lỗi trước khi code, sau đó viết integration và browser test cho tính năng. Dùng `TransactionTestCase` để kiểm tra hành vi khóa dòng (row-lock)/đồng thời/on-commit và `TestCase.captureOnCommitCallbacks()` hoặc commit transaction rõ ràng khi kiểm chứng phát sự kiện post-commit. Mỗi chức năng phải có ít nhất một test happy-path độc lập và một test kiểm tra phân quyền, dữ liệu cũ (stale)/idempotency hoặc thất bại.

### Bằng chứng bàn giao dùng chung và kiểm tra CI (Shared release evidence & CI)

Mỗi phase tạo một thư mục bằng chứng theo phiên bản (báo cáo migration, DTO fixtures, kết quả test, screenshot/trace, mẫu sự kiện đã ẩn danh, diễn tập rollback và người phê duyệt có tên cụ thể). CI phải chạy `python manage.py check --deploy`, kiểm tra migrations, các test Django được gắn tag tương ứng, kiểm tra bảo mật/static code, contract fixtures và browser test khi có giao diện người dùng. Độ phủ code (coverage) đo theo từng gói tính năng; mục tiêu dự án là tối thiểu 80% cho code mới, trong khi các ca test đồng thời, bảo mật và khôi phục sự cố là bắt buộc ngay cả khi chúng không làm tăng độ phủ dòng code.

### Ma trận truy vết Persona theo Phase (Persona-to-phase traceability)

- Administrator/Ops: 01, 03, 04, 05, 07.
- Operator: 06 hàng đợi chỉ đọc, 08 tiếp nhận/khử trùng/chuyển đổi, 14 thao tác gán Tag có giới hạn.
- Sales: 06 Không gian làm việc của tôi (My Work), 09 tra cứu có trích dẫn, 10 hướng dẫn Deal, 13 staff copilot.
- Chief: 05 quản trị, 10 phê duyệt Deal, 11 phê duyệt Memo/Task, 12 phân tích có phạm vi.
- Task employee: 06/11 khối lượng công việc chỉ đọc và các Task giai đoạn cuối.
- Kênh khách hàng/bên ngoài: Tuyệt đối không tự động hóa thay đổi dữ liệu từ khách hàng; Marketing và VoIP tiếp tục thuộc Phase 15 bị hoãn.

### Tiêu chuẩn Sẵn sàng trước khi Code một Phase (Definition of Ready)

Gate của phase trước đã được ký phê duyệt; danh sách các file AS-IS bị ảnh hưởng và test đã được liệt kê; người chịu trách nhiệm (owner), người phê duyệt (approver) và người phụ trách rollback được chỉ định danh tính; phiên bản API/DTO và event đã được cố định (frozen); chính sách lưu trữ/ẩn danh dữ liệu đã được chỉ định; cờ tính năng (feature flag) và công tắc dừng khẩn cấp (kill switch) đã được xác định; actor và bản ghi mẫu (fixture) đã có sẵn; và lệnh rollback đã được diễn tập thành công trên môi trường tạm thời.

### Tiêu chuẩn Hoàn thành cho Toàn bộ Kế hoạch (Definition of Done)

Mọi thao tác ghi được kích hoạt đều đi qua các service đã trích xuất và sổ cái/outbox của Django; mọi phạm vi actor/đối tượng đều được suy luận lại tại server; mọi màn hình trình duyệt đều vượt qua kiểm tra responsive 375/768/1440 và phím tắt bàn phím; không còn số liệu kinh doanh hard-code; không còn lỗi `NEEDS_ATTENTION` chưa giải quyết khi release; bằng chứng khôi phục backup và rollback triển khai được cập nhật mới nhất; và file `docs/site/ai-delivery-status.md` chỉ được cập nhật sau khi mã nguồn, migration, test và bằng chứng triển khai đã được đính kèm đầy đủ.

## Cấu trúc gói chức năng bắt buộc (Phụ lục tuân thủ mục tiêu)

Mỗi chức năng trong từng phase phải được triển khai như một packet độc lập. Phase hiện có thể nhóm nhiều chức năng có cùng boundary, nhưng không được coi một happy path chung là bằng chứng cho tất cả chức năng. Khi viết/code một packet, giữ đúng tám mục sau và liên kết tới fixture/test/evidence riêng:

1. **Mục tiêu & Kết quả cần đạt:** Kết quả đo được, actor/persona, checklist nghiệm thu và điều kiện Hoàn tất (Done).
2. **Backend API:** Phương thức/đường dẫn (method/path), request/response DTO, vỏ bọc dùng chung `{success, data, error, meta}`, mã lỗi, tính bất biến khi gửi lặp (idempotency), cơ chế khóa dòng, ranh giới transaction atomic và actor/phạm vi được suy luận từ server.
3. **Frontend & UI/UX:** Cấu trúc phân tầng route/component, tương tác AI, hiển thị bằng chứng/trích dẫn/độ bất định và đầy đủ 8 trạng thái: `loading`, `empty`, `unavailable`, `forbidden`, `stale`, `degraded`, `success`, `ambiguous-error`; tương thích responsive 375/768/1440; hỗ trợ phím/focus/tiêu chuẩn ARIA.
4. **Thiết kế AI Agent:** Vai trò (role), danh mục công cụ tĩnh/phạm vi hành động, yêu cầu/phản hồi sidecar, system prompt/danh sách bối cảnh cho phép/hàng rào bảo vệ (guardrails), ranh giới checkpoint, công tắc dừng khẩn cấp (kill switch) và giới hạn số bước/công cụ; sidecar tuyệt đối không có quyền truy cập DB/ORM/Admin/session của CRM.
5. **Cơ sở dữ liệu:** Bảng/cột/kiểu dữ liệu, ràng buộc FK/unique/check/index, script migration/backfill, seed fixtures và bảo tồn nguyên vẹn các model gốc đóng vai trò nguồn chân lý.
6. **Ghi log & Khả năng quan sát (Observability):** Log thao tác/trạng thái/error-boundary của Frontend; log request/response/audit của Backend; log nhà cung cấp/công cụ/chính sách/đề xuất của Agent; correlation/causation/traceparent, phiên bản release/schema và cơ chế che giấu dữ liệu nhạy cảm (redaction).
7. **Unit & Integration Test:** Các ca kiểm thử độc lập: unit, contract, integration/`TransactionTestCase`, bảo mật/chống prompt-injection/phân lập dữ liệu chéo bản ghi, khôi phục sự cố/timeout/nhà cung cấp lỗi/dữ liệu cũ; xác minh tác dụng phụ thực tế và viết test tái hiện lỗi trước khi sửa.
8. **Khôi phục sự cố & Quay lui (Rollback & Recovery):** Trình tự rollback có thứ tự, bảo toàn tính toàn vẹn dữ liệu, cờ tính năng/công tắc dừng khẩn cấp, cách ly các bản ghi cần phát lại (replay quarantine) và xử lý sự cố `NEEDS_ATTENTION` không retry mù quáng.

### Chính sách số lượng test tối thiểu

Trừ khi một phase nâng chuẩn cao hơn, mọi gói chức năng bắt buộc phải chứa ít nhất **5 ca kiểm thử unit cô lập**, **3 ca kiểm thử contract cho mỗi DTO/endpoint**, **4 ca kiểm thử tích hợp (integration)**, **4 ca kiểm thử bảo mật**, **3 ca kiểm thử khôi phục sự cố (recovery)** và **2 hành trình kiểm thử trình duyệt (browser journey)** khi có giao diện người dùng. Mỗi hành trình trình duyệt chạy ở độ phân giải 375px, 768px và 1440px; chụp ảnh màn hình responsive không thay thế được việc xác nhận hành vi chức năng. Các luồng bị hoãn tại Phase 15 phải định nghĩa các số lượng này trong kế hoạch phê duyệt riêng trước khi triển khai.

### Quy ước ghi nhận sự không chắc chắn và xung đột

Sử dụng `[UNCERTAIN: ...]` khi repository hoặc tài liệu chưa xác lập quyết định rõ ràng (ví dụ gói nhà cung cấp, framework API, thời hạn lưu trữ dữ liệu hoặc mẫu số KPI kinh doanh). Sử dụng `[CONFLICT: tài liệu ghi ...; code hiện tại làm ...]` khi tài liệu ĐÍCH (TARGET) khác biệt so với mã nguồn HIỆN TẠI (AS-IS). Quá trình triển khai bắt buộc phải giải quyết các mục này tại gate tương ứng; tuyệt đối không tự bịa ra trường model, endpoint, cam kết của nhà cung cấp hoặc quy tắc kinh doanh để làm cho kế hoạch có vẻ hoàn thiện.

## Các câu hỏi mở & Điểm chưa xác định (Open Questions / Uncertainties)

- `[UNCERTAIN: máy chủ PostgreSQL production, cơ chế backup/RPO/RTO, đích lưu trữ object-storage, gói frontend/đường dẫn triển khai, framework API, cơ chế dispatch sự kiện và gói nhà cung cấp AI chưa được xác lập trong repository hiện tại]`; mỗi phase sẽ định danh gate bắt buộc phải làm rõ các mục này.
- `[UNCERTAIN: chủ sở hữu nghiệp vụ kinh doanh, vai trò phê duyệt, mẫu số KPI, phòng ban thử nghiệm/danh sách Tag cho phép và ngưỡng quan sát chưa được mã hóa trong source code]`; không bước triển khai nào được phép tự ý suy diễn.
- `[CONFLICT: Tài liệu TARGET mô tả các năng lực tương lai như agent_runtime/sidecar/GraphRAG/BFF, trong khi mã nguồn AS-IS chỉ có Django Admin/SQLite và hoàn toàn chưa có các thành phần này]`; mã nguồn AS-IS vẫn là sự thật vận hành cho đến khi gate của phase tương ứng được nghiệm thu vượt qua.

## Ma trận truy vết từ Tài liệu sang Phase (Documentation-to-phase traceability)

| Nguồn tài liệu | Phạm vi kế hoạch bao phủ |
|---|---|
| `docs/multi_agent_crm_upgrade_specification.md`, `docs/modules_and_dataflows.md` | Phases 01–15: Quyền sở hữu, vòng đời, ranh giới sidecar, GraphRAG, migration và các gate |
| `docs/personas_and_use_cases.md` | Bản đồ persona, các trạng thái rollout, tính bất biến trong phê duyệt/bàn giao và bộ kịch bản nghiệm thu |
| `docs/agents/agent_0_supervisor.md`, `agent_1_orchestrator.md` | Phases 03–05: Chính sách, lượt chạy (run), đề xuất (proposal), phê duyệt (approval), sổ cái (ledger) và khôi phục sự cố |
| `docs/agents/agent_2_graphrag_knowledge.md` | Phases 07 và 09: Kho ngữ liệu cục bộ, ACL, trích dẫn nguồn, nâng cấp con trỏ dữ liệu và phản hồi không có câu trả lời |
| `docs/agents/agent_3_operations.md` | Phases 08, 10 và 12: Ranh giới xử lý Request/Deal/NLQ |
| `docs/agents/agent_4_sales_intelligence.md` | Phases 09–10: Hướng dẫn chỉ đọc/bản nháp có thể giải thích được và tuyệt đối không có thẩm quyền chốt giai đoạn Deal/thanh toán |
| `docs/agents/agent_5_task_management.md` | Phase 11: Bản nháp Memo/Task, ánh xạ độ ưu tiên, khối lượng công việc và quy tắc công việc cha/con |
| `docs/agents/agent_6_omnichannel_copilot.md` | Phase 13: Bàn giao người dùng, quyền kiểm soát của con người, ranh giới ghi chú nội bộ/bản nháp |
| `docs/agents/agent_7_voip_telephony.md`, `agent_8_marketing.md` | Phase 15: Yêu cầu kế hoạch bị hoãn cho VoIP/Marketing và không kết nối sớm |
| `docs/core-crm/crm_app_features.md`, `crm_system_overview.md`, `django-crm_user_guide.md` | Phases 02, 06, 08, 10: Xử lý Request/Lead/Deal/Payment/Shipment, ticket/tìm kiếm, email, chat, nhắc việc và hành vi Django Admin |
| `docs/core-crm/django-crm_task_features.md`, `django-crm_memo_features.md`, `docs/site/tasks_section.md` | Phase 11: Vòng đời Task/Memo, tính riêng tư, tệp đính kèm, chat, nhắc việc, quan hệ cha/con và khóa trạng thái Đã duyệt (Reviewed) |
| `docs/core-crm/django-crm_analytics_app_overview.md`, `docs/site/guide_for_company_executives.md` | Phase 12: Báo cáo Doanh thu/Phễu bán hàng/Nguồn Lead/Chuyển đổi/Chốt Deal và ngữ nghĩa tiền tệ/thời gian có phạm vi |
| `docs/core-crm/installation_and_configuration_guide.md`, `docs/site/setting_up_adding_requests.md` | Phase 01/08: Môi trường, PostgreSQL, secret, các trường contact-form, reCAPTCHA, GeoIP2 và token nguồn lead |
| `docs/site/guide_for_crm_administrator.md`, `docs/site/adding_crm_users.md` | Phase 05: Phân quyền RBAC, phòng ban, vô hiệu hóa tài khoản, LogEntry và chuyển giao dữ liệu hàng loạt |
| `docs/site/operator_and_sales_manager_roles.md`, `docs/site/guide_for_sales_manager.md` | Phases 08/10: Tiếp nhận của operator, ticket, không gian làm việc Deal, thanh toán và hành vi đóng Deal |
| `docs/site/newsletter_mailing.md`, `docs/site/voip_and_messengers.md` | Phase 15: Tiến trình gửi thư bị hoãn, giới hạn tần suất, chặn gửi (suppression), ranh giới VoIP và trình nhắn tin |
| Các tài liệu hướng dẫn còn lại trong `docs/site/*` (`currencies`, `django_crm_settings`, `imap4_protocol_client`, `adding_products_and_services`, `start_crm`, `installation`, `introduction`, `translate_django_crm`, `renaming_crm_fields`, `updating_crm_software`, `index`) | Phase 01 danh mục triển khai/cấu hình; Phase 02 tính tương đồng dữ liệu/trường/import; Phase 06 đa ngôn ngữ (i18n)/điều hướng/giao diện nền tảng; Phase 10 ngữ nghĩa tiền tệ/sản phẩm |



---
