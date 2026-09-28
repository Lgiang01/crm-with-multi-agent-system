# Đối soát & Chỉnh lý Tài liệu RecSys-MLops

**Ngày ghi nhận**: 2026-09-25 23:11  
**Mức độ nghiêm trọng**: Trung bình (Medium)  
**Thành phần**: Tài liệu kiến trúc và migration Multi-Agent CRM  
**Trạng thái**: Đã giải quyết (Resolved)  

## Sự việc đã diễn ra

Chúng tôi đã tiến hành rà soát RecSys-MLops và viết lại 14 tài liệu Multi-Agent CRM theo nguyên tắc đặt tính chính xác lên hàng đầu. Kế hoạch hoàn thiện là `plans/260925-multi-agent-crm-strangler`, được phân chia thành 7 giai đoạn. Kế hoạch định nghĩa rõ control plane trên Django, một sidecar LLM hoàn toàn không có quyền truy cập trực tiếp cơ sở dữ liệu CRM, một đợt migration PostgreSQL + pgvector độc lập, mô hình kết hợp Gemini API hybrid, và lộ trình triển khai từ chỉ đọc (read-only) qua chạy ngầm (shadow), soạn nháp (draft), phê duyệt con người (approval), cho đến tự động hóa có giới hạn (bounded auto). Tại thời điểm này chưa triển khai code production nào.

## Sự thật trần trụi

Bộ tài liệu trước đây quá vội vàng mô tả một đích đến lý tưởng mà không chứng minh được những bước chuyển giao đầy rủi ro. Đó chính là cách các đội ngũ biến "trợ lý AI" thành một luồng ghi dữ liệu mù quáng vào lúc 2 giờ sáng. Viết lại 14 tài liệu tuy tốn công sức, nhưng vẫn nhẹ nhàng hơn rất nhiều so với việc phải đi sửa chữa dữ liệu CRM bị phá hủy sau khi một sidecar được trao quyền hạn mà nó chưa từng được kiểm chứng.

## Chi tiết kỹ thuật

Các chốt chặn kiểm thử đối kháng (red-team gates) hiện bắt buộc phải đảm bảo trạng thái tạm dừng ghi dữ liệu (writer quiescence) trên toàn bộ IMAP, mass-mail, VoIP và Django Admin; tính tương đương hoàn toàn giữa lệnh và hiệu ứng tác động (command/effect parity) bao gồm cả `save_related` và các luồng ngoài Admin; bằng chứng về cơ chế khóa dữ liệu (locking proof) của PostgreSQL; và một nhân sự chịu trách nhiệm bảo mật sidecar cụ thể phụ trách xác thực, thu hồi quyền và lưu lượng mạng ra ngoài (egress). Một tiến trình đối soát trạng thái `NEEDS_ATTENTION` là bắt buộc đối với các tác vụ chưa được giải quyết dứt điểm hoặc chỉ mới áp dụng một phần.

Việc kiểm chứng tài liệu vẫn chưa trọn vẹn: lệnh build MkDocs chưa được chạy do môi trường này chưa cài đặt `mkdocs` (`mkdocs: command not found`).

## Những giải pháp đã thử nghiệm

Chúng tôi đã lựa chọn lộ trình triển khai theo mô hình Strangler Fig thay vì thay thế toàn bộ một lần (direct replacement). Phương án cho phép AI tự động ghi trực tiếp đã bị bác bỏ hoàn toàn vì nó bỏ qua các bằng chứng cần thiết nhằm chứng minh độ bao phủ của luồng dữ liệu vào (ingress coverage), tính toàn vẹn giao dịch (transactional behavior) và khả năng kiểm soát của nhân sự vận hành.

## Phân tích nguyên nhân gốc rễ (Root Cause Analysis)

Sai lầm cốt lõi bắt nguồn từ việc đánh đồng năng lực của mô hình AI với quyền hạn hệ thống. Gemini có thể đề xuất các hành động; điều đó không đồng nghĩa với việc nó an toàn để tự ý thay đổi trạng thái của CRM. Các ranh giới bị thiếu sót trước đây là quyền sở hữu trách nhiệm rõ ràng, thống kê đầy đủ mọi luồng dữ liệu đầu vào và vòng đời hiệu ứng có khả năng khôi phục (recoverable effect lifecycle).

## Bài học rút ra

Mọi tích hợp có năng lực ghi dữ liệu đều đòi hỏi phải kiểm kê toàn diện tất cả các luồng ghi, chứ không chỉ nhìn vào kịch bản lý tưởng trong giao diện Admin. Nguyên tắc "Chỉ đọc trước (Read-only first)" chỉ thực sự hữu ích khi các bài kiểm thử so sánh ngầm (shadow comparisons), chốt chặn phê duyệt, bằng chứng khóa dữ liệu và quy trình đối soát dữ liệu được định nghĩa đầy đủ trước khi bắt tay vào viết code.

## Các bước tiếp theo

- **Chủ trì kiến trúc (Architecture owner)**: Thực thi kế hoạch Strangler 7 giai đoạn trước khi kích hoạt bất kỳ luồng ghi dữ liệu tự động nào.
- **Chủ trì bảo mật sidecar (Sidecar security owner)**: Lập tài liệu về cơ chế xác thực, thu hồi quyền và kiểm soát luồng mạng ra (egress) trước khi triển khai sidecar.
- **Chủ trì tài liệu (Documentation owner)**: Cài đặt MkDocs và chạy build kiểm tra trong đợt đối soát tài liệu tiếp theo; khắc phục triệt để mọi lỗi build trước khi xác nhận tài liệu đạt chuẩn.
