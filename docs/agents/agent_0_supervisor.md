# Agent 0 — Chính sách và kiểm toán tiền định (Deterministic policy and audit)

## Trạng thái (Status)

**MỤC TIÊU (TARGET) — chưa triển khai.** `TransactionQualityEvent` hiện có là bản ghi chất lượng nghiệp vụ, không phải nhật ký kiểm toán thực thi của agent: `quality/models/transaction_quality.py:30`.

## Mục đích (Purpose)

Một service trên control-plane của Django quyết định xem đề xuất do server tạo ra bị chặn (`BLOCKED`), yêu cầu phê duyệt (`REQUIRE_APPROVAL`), hay được phép thực thi trong một danh sách cho phép (allowlist) hẹp. Đây là mã nguồn tiền định (deterministic code) thuần túy; đầu ra của LLM không thể tự cấp quyền thực thi.

## Vai trò với LangGraph và GraphRAG

Agent 0 nằm ngoài LangGraph, chạy như service chính sách Python tiền định trong Django. Nó không route graph hay sinh câu trả lời. Khi proposal dùng bằng chứng GraphRAG, Agent 0 chỉ xét citation ID, source revision, index run, quyền truy cập và release/tool version đã được Django xác thực; không tin `risk`, actor hay evidence scope do sidecar/client tự khai.

## Đầu vào và các nguồn đáng tin cậy (Inputs and trusted sources)

| Đầu vào (Input) | Nguồn đáng tin cậy (Trusted source) |
|---|---|
| Actor (Tác nhân) | Request Django đã xác thực / service principal |
| Record scope (Phạm vi bản ghi) | Bản ghi được tải phía server cùng hàm kiểm tra quyền hiện có |
| Tool/action risk (Mức rủi ro tool/hành động) | Registry tĩnh được đánh phiên bản (versioned static registry) |
| Proposal (Đề xuất) | `ActionProposal` bền vững do server tạo sau khi xác thực schema |
| Evidence (Bằng chứng) | ID nguồn/phiên bản bất biến hoặc ID bản ghi nghiệp vụ đã duyệt |
| Idempotency (Tính bất biến/trùng lặp) | Sổ cái thực thi (execution ledger) khóa duy nhất `(run_id, tool_call_id)` |

Tuyệt đối không tin cậy `user_id`, phòng ban (department), model đích, số tiền (amount), phân loại rủi ro (risk class) hoặc tiền tố tool do client tự gửi lên.

## Các bước kiểm tra MỤC TIÊU (TARGET checks)

1. Danh tính tác nhân (principal) đã xác thực và quyền hạn trên đối tượng (object permission);
2. Phiên bản hợp đồng công cụ / release (tool registry / release contract version);
3. Quyền sở hữu / phạm vi bản ghi đích được nạp hoàn toàn ở phía server;
4. Phân loại hành động (action class) và chính sách rủi ro tĩnh;
5. Sự hiện diện, quyền truy cập và phiên bản của bằng chứng (evidence);
6. Quyền nhận thực thi / tính lũy nghiệm (idempotency/execution claim);
7. Hạn mức tần suất (rate), đồng thời (concurrency) và ngân sách bước chạy (step budget);
8. Phân loại và ẩn dữ liệu nhạy cảm (data classification/redaction) trước khi gửi tới sidecar hoặc ghi log.

Một bước kiểm tra được ghi trong tài liệu chưa được coi là hoàn tất nếu chưa có test tương ứng. Bắt đầu bằng việc kiểm tra đầy đủ cho luồng chỉ đọc / bản nháp (read-only/draft); không quảng bá chốt chặn production "8 chiều" khi chưa chạy đủ cả 8 bước.

## Các phán quyết (Verdicts)

| Phán quyết (Verdict) | Kết quả (Result) |
|---|---|
| `BLOCKED` | Không thực thi; ghi nhận quyết định vào kiểm toán (audit) |
| `REQUIRE_APPROVAL` | Lưu đề xuất bền vững; người có thẩm quyền có thể tiếp nhận hoặc từ chối |
| `ALLOW_BOUNDED` | Chỉ áp dụng cho hành động rủi ro thấp đã được phê duyệt riêng biệt; bắt buộc ghi sổ cái thực thi |
| `NEEDS_ATTENTION` | Hệ quả sau thực thi không rõ ràng; dừng các lần thử lại và báo cho người vận hành |

## Hợp đồng kiểm toán (Audit contract)

Các bản ghi TARGET bao gồm ID quyết định, ID lượt chạy (run ID), ID đề xuất / tool-call, phiên bản registry/release, ID tác nhân, tham chiếu bản ghi, tham chiếu bằng chứng, mã băm (hash) của đầu vào/kết quả đã được làm sạch, correlation ID, phán quyết và dấu thời gian. Một bản ghi kiểm toán không bao giờ thay thế được cho việc kiểm tra quyền hạn.

## Ranh giới CTQS (CTQS boundary)

`TransactionQualityEvent` có thể nhận một sự kiện nghiệp vụ rõ ràng sau khi một thao tác domain được cấp phép hoàn tất. Engine chính sách tuyệt đối không được tự ý bịa đặt trọng số CTQS, suy đoán khoản thanh toán, hoặc dùng CTQS làm căn cứ cấp quyền.

## Các chốt chặn bắt buộc (Required gates)

- Từ chối truy cập chéo phòng ban / chéo đối tượng (cross-department/object denial);
- Payload không đáng tin cậy không thể mạo danh tác nhân hoặc thay đổi phạm vi dữ liệu;
- Chặn hợp đồng tool lỗi thời (stale tool contract);
- Chặn khi thiếu hoặc bị thu hồi bằng chứng;
- Yêu cầu trùng lặp trả về kết quả đã được lưu sẵn;
- Lỗi timeout sau ghi dữ liệu không rõ ràng chuyển thành `NEEDS_ATTENTION`;
- Loại bỏ hoàn toàn PII khỏi log quyết định.

## Tài liệu tham khảo (References)

- [Chính sách tổng thể (Master policy)](../multi_agent_crm_upgrade_specification.md#5-policy-model)
- [Vòng đời Agent 1 (Agent 1 lifecycle)](agent_1_orchestrator.md)
