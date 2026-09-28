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
