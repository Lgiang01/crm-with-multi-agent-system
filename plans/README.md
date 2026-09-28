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
