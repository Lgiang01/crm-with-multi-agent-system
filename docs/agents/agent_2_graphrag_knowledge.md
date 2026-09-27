# Agent 2 — Tri thức GraphRAG-lite (GraphRAG-lite knowledge)

## Trạng thái (Status)

**MỤC TIÊU (TARGET) — chưa triển khai.** Cơ sở dữ liệu mặc định hiện tại là SQLite. PostgreSQL + pgvector, các bảng đồ thị (graph tables), vòng đời chỉ mục (index lifecycle) và đường ống tạo embedding (embedding pipeline) yêu cầu bằng chứng di chuyển/bàn giao riêng biệt.

## Phạm vi (Scope)

MVP tập trung vào **truy xuất cục bộ kết hợp duyệt quan hệ 1–2 bước (1–2 hop relational traversal)**. Giai đoạn này không bao gồm các thuật toán cộng đồng Leiden, báo cáo cộng đồng (community reports), Global Search hay DRIFT Search. Chỉ bổ sung những tính năng đó sau khi mô hình dữ liệu, chuẩn đánh giá chất lượng (benchmark) và chi phí vận hành được phê duyệt.

## Các model nguồn hiện có (Existing source models)

| Nguồn (Source) | Thông tin truy cập hiện có (Existing access facts) |
|---|---|
| `help.Paragraph` | Quyền xem theo nhóm (group visibility), ngôn ngữ, `draft`, `verification_required`: `help/models.py:89` |
| `crm.Product` | Model sản phẩm CRM và phạm vi phòng ban/cơ sở: `crm/models/product.py:29` |

Dữ liệu nạp mục tiêu (target ingestion) chỉ bao gồm các phiên bản có thể phát hành rõ ràng và tương thích với tác nhân đưa ra yêu cầu. Tuyệt đối không đánh chỉ mục toàn cục đối với Deal, Payment, Contact, email riêng tư, chat, bản ghi cuộc gọi (call transcript) hoặc nội dung kiểm toán thô.

## Hợp đồng chỉ mục MỤC TIÊU (TARGET index contract)

Mỗi snapshot/chunk/entity/relation nguồn lưu trữ:

- Model nguồn, khóa chính (primary key), phiên bản chuẩn hóa / mã băm nội dung (content hash);
- Nhãn truy cập nguồn và thời gian trích xuất;
- `index_run_id`, phạm vi và phiên bản con trỏ hoạt động (active-pointer version);
- Nhà cung cấp embedding / model / số chiều (dimension) / chuẩn hóa / độ đo khoảng cách (distance metric);
- Schema trích xuất và kết quả xác thực quan hệ.

Trích dẫn (citations) trả về model/ID/phiên bản nguồn, ID đoạn (chunk ID), ID lượt đánh chỉ mục (index run ID), đường dẫn đồ thị (khi áp dụng) và đoạn trích an toàn (safe snippet). Django kiểm tra lại quyền truy cập nguồn trước khi trả về văn bản trích dẫn.

## Vector nhúng (Embeddings)

Sử dụng adapter nhà cung cấp có thể cấu hình. Mục tiêu mặc định cho tập dữ liệu nhạy cảm là các embedding cục bộ / có thể thay thế. Gemini embedding chỉ được phép sử dụng cho tập dữ liệu rủi ro thấp đã duyệt sau khi xem xét gói dịch vụ, chính sách lưu giữ dữ liệu, khu vực địa lý và DPA. Thay đổi model/số chiều bắt buộc phải chạy một lượt đánh chỉ mục lại toàn bộ (full reindex); không bao giờ hard-code các số chiều chưa được tài liệu hóa vào schema.

## Vòng đời phân tầng MỤC TIÊU (TARGET staged lifecycle)

```text
manifest nguồn → dựng bản staging → xác thực schema/số lượng/vector/ACL/truy vấn mẫu (golden-query)
→ thăng cấp con trỏ hoạt động có điều kiện → lưu lịch sử bất biến
```

Chỉ có một con trỏ chỉ mục hoạt động cho mỗi phạm vi. Việc thăng cấp và rollback sử dụng một transaction duy nhất với khóa dòng / cập nhật phiên bản có điều kiện; rollback thay đổi con trỏ, không bao giờ xóa bằng chứng của lượt chạy. Một stage bị lỗi sẽ không bao giờ được phục vụ.

## Hành vi truy vấn (Query behavior)

- Phạm vi tác nhân lọc các nhãn nguồn **trước khi** xếp hạng vector;
- Truy xuất giới hạn số lượng ứng viên và độ sâu duyệt đồ thị;
- Thiếu trích dẫn, lượt chạy lỗi thời hoặc quyền bị thu hồi sẽ áp dụng cơ chế đóng an toàn (fail-closed): không trả lời hoặc yêu cầu bàn giao (handoff);
- Các tóm tắt được tạo ra là dữ liệu phái sinh, không bao giờ là sự thật nguồn (source-of-truth facts).

## Các bài test bắt buộc (Required tests)

- Loại trừ `Paragraph` theo nhóm/ngôn ngữ/bản nháp/chờ xác minh;
- Loại trừ phạm vi `Product`;
- Vô hiệu hóa khi phiên bản nguồn thay đổi hoặc bị thu hồi quyền;
- Tính toàn vẹn của trích dẫn và lượt chạy chỉ mục;
- Từ chối truy cập chéo phạm vi trước khi xếp hạng vector;
- Di chuyển model/số chiều vector;
- Thăng cấp / rollback đồng thời và đảm bảo duy nhất một con trỏ hoạt động;
- Chất lượng truy xuất chuẩn (golden retrieval) và độ trễ được đo lường trong môi trường công bố.

## Tài liệu tham khảo (References)

- [Mục tiêu GraphRAG tổng thể (Master GraphRAG target)](../multi_agent_crm_upgrade_specification.md#6-graphrag-lite-target)
- [Trạng thái bàn giao tri thức (Knowledge delivery status)](../site/ai-delivery-status.md)
