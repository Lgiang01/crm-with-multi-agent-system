---
title: Multi-Agent CRM Stage I
status: TARGET
scope: Agent 0–4
---

# Multi-Agent CRM Stage I — Phase 01–10

## Mục tiêu

Triển khai Agent 0–4 mà không bypass Django Admin hay biến LangGraph thành control plane. Django giữ nguồn chân lý nghiệp vụ (business truth); sidecar chỉ đọc dữ liệu, tạo bản nháp (draft) và đề xuất hành động (proposal) tuân thủ đúng schema.

## Bảng đối chiếu các giai đoạn (Crosswalk)

| Master phase | Canonical packets | Kết quả |
|---|---|---|
| 0 — DB migration/recovery | 01 | PostgreSQL 16, pgvector, rào chắn tạm dừng ghi (writer fence), bằng chứng phục hồi (restore proof) |
| 1 — service/control plane | 02–03 | Tương đương dịch vụ (service parity), chính sách (policy), sổ cái (ledger), khôi phục (recovery) |
| 2 — sidecar read-only | 04, 06–09 | Sidecar có xác thực, không gian làm việc nhân sự, GraphRAG, đề xuất hành động |
| 3 — draft/approval/handoff | 05, 10 | Phê duyệt/kiểm toán/đối soát, đề xuất Deal có khả năng giải trình |
| 4–5 | ngoài Stage I | Tự động hóa có giới hạn (bounded automation), đa kênh, VoIP, marketing |

## Chuỗi phụ thuộc

```text
01 → 02 → 03 → 04 → 05 → 06
                 ├→ 07 → 09 → 10
                 └→ 08 ──────────┘
```

## Các gói bàn giao (Packets)

| Phase | Gói bàn giao | Agent | Chốt chặn chính (Gate) |
|---:|---|---|---|
| 01 | [PostgreSQL & recovery](phase-01-postgresql-recovery.md) | Nền tảng (Foundation) | Phục hồi dữ liệu + Rào chắn dừng ghi (restore + writer fence) |
| 02 | [Service parity](phase-02-service-parity.md) | Nghiệp vụ (Domain) | Kiểm thử hồi quy Admin / ngoài Admin |
| 03 | [Control plane](phase-03-control-plane.md) | 0, 1 | Chính sách + Tính bất biến của sổ cái (policy + ledger idempotency) |
| 04 | [LangGraph sidecar](phase-04-langgraph-sidecar.md) | 1 | Xác thực / Khôi phục khi không truy cập CRM DB |
| 05 | [Approval & reconciliation](phase-05-approval-reconciliation.md) | 0, 1 | Nhận quyền xử lý nguyên tử + NEEDS_ATTENTION (atomic claim + reconciler) |
| 06 | [Read-only staff workspace](phase-06-readonly-workspace.md) | 1 | ACL / Khử PII / Chạy ngầm (redaction / shadow) |
| 07 | [GraphRAG foundation](phase-07-graphrag-foundation.md) | 2 | ACL / Trích dẫn / Khôi phục chỉ mục (index rollback) |
| 08 | [Operations proposals](phase-08-operations-proposals.md) | 3 | Tuyệt đối không thay đổi dữ liệu trước khi được phê duyệt |
| 09 | [Cited sales guidance](phase-09-cited-sales-guidance.md) | 2, 4 | Dữ liệu đầu ra chỉ đọc, có căn cứ vững chắc (grounded) |
| 10 | [Explainable Deal proposals](phase-10-deal-proposals.md) | 3, 4 | Bằng chứng dịch vụ / chính sách / phê duyệt |

## Các phạm vi loại trừ trong Giai đoạn I (Stage I exclusions)

Agent 5–8, Truy vấn ngôn ngữ tự nhiên NLQ Phase 12, tự động hóa có giới hạn (bounded auto), gửi thông điệp ra ngoài (external send), giao dịch thanh toán (payment), chốt Deal thắng/thua (Deal won/lost), xóa/gộp bản ghi (delete/merge), gửi email hàng loạt (massmail dispatch), các connector công khai bên ngoài, VoIP/STT và GraphRAG toàn cục/cộng đồng đều nằm ngoài phạm vi của Giai đoạn I.

## Quy tắc phát hành toàn cục (Global release rules)

- Django tự động suy luận chủ thể thực hiện (actor) và phạm vi quyền (scope); payload từ client/agent không thể tự chọn quyền hạn hoặc mức rủi ro.
- `ToolInvocation(run_id, tool_call_id)` là duy nhất; mọi yêu cầu phát lại (replay) đều trả về kết quả bền vững đã lưu trước đó.
- Trạng thái `NEEDS_ATTENTION` sẽ chặn mọi thao tác thử lại tự động và yêu cầu phải có nhân sự phụ trách đối soát cụ thể.
- Checkpoint chỉ phục vụ khôi phục tiến trình thực thi (execution recovery), tuyệt đối không phải là nguồn chân lý cho việc phê duyệt hay hiệu ứng nghiệp vụ (effect truth).
- Trích dẫn (Citation) bắt buộc phải vượt qua bước kiểm tra quyền truy cập và phiên bản tài liệu (access/revision validation) tại thời điểm phản hồi.
- Dữ liệu định danh cá nhân (PII) không được xuất hiện trong logs, checkpoints hoặc ngữ cảnh gửi đến nhà cung cấp LLM, ngoại trừ các trường tối thiểu đã được cấp phép.

## Định dạng bằng chứng nghiệm thu (Evidence format)

Mỗi gói nghiệm thu bàn giao (exit packet) phải ghi lại nhân sự phụ trách (owner), phiên bản mã nguồn/migration, lệnh kiểm thử kèm kết quả đầu ra (test command/output), phiên bản triển khai/cấu hình (deployment/config version), quyết định khôi phục (rollback decision) và số lượng trường hợp cần đối soát chưa được xử lý. Nếu thiếu bằng chứng, phase đó vẫn phải giữ nguyên trạng thái TARGET.
