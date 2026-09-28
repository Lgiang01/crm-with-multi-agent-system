# Modules, luồng dữ liệu và hợp đồng Multi-Agent CRM

## Trạng thái

**Thiết kế HIỆN TRẠNG (AS-IS) + MỤC TIÊU (TARGET).** Mỗi bảng/luồng ghi rõ trạng thái. `agent_runtime`, tầng service, sidecar, Django Ninja và GraphRAG chưa tồn tại trong mã nguồn hiện tại.

## 1. Bản đồ module HIỆN TRẠNG (AS-IS module map)

| Ứng dụng | Trách nhiệm hiện tại | Điểm nối đã kiểm chứng (Seam) |
|---|---|---|
| `crm` | Quản lý Request, Lead, Contact, Company, Deal, Product, Payment, Email | `crm/models/`, các luồng Admin |
| `tasks` | Quản lý Task, Project, Memo, Resolution, các giai đoạn công việc | `tasks/models/` |
| `massmail` | Quản lý MailingOut, tài khoản gửi, hàng đợi người nhận, hủy đăng ký | `massmail/models/`, `massmail/utils/sendmassmail.py` |
| `analytics` | Các model báo cáo dạng Proxy | `analytics/models.py` |
| `chat` | Tin nhắn nội bộ dạng GenericForeignKey | `chat/models.py` |
| `quality` | Tín hiệu / sự kiện chất lượng giao dịch (CTQS) | `quality/models/transaction_quality.py` |
| `help` | Các trang tài liệu và đoạn văn bản phân quyền theo nhóm/ngôn ngữ/bản nháp | `help/models.py:22` |
| `voip` | Webhook kết thúc cuộc gọi và gọi lại (callback) của Zadarma | `voip/views/voipwebhook.py` |
| `common` | Các model cơ sở dùng chung, liên kết file, hành vi user/department | `common/models.py` |
| `settings` | Cài đặt hệ thống, cấu hình mail, danh sách đen | `settings/models.py` |
| `webcrm` | Cấu hình dự án, URLs, WSGI | `webcrm/` |

### Các sự thật quan trọng về model (Important model facts)

- `Base1` chứa thông tin phòng ban và xác thực tính nhất quán giữa chủ sở hữu/phòng ban; đây **không** phải là bộ lọc phân quyền toàn cục. Phân quyền hiện nay nằm trong logic request/admin như `crm/utils/clarify_permission.py:6`.
- `Base2` độc lập hoàn toàn với `Base`, không phải kế thừa `Base2(Base)`.
- `Task` kế thừa từ `TaskBase`, không phải `Base1`; không được tự suy đoán `Task.department_id`. Quyền truy cập/giao việc của Task phải được trích xuất từ chủ sở hữu (owner), đồng sở hữu (co-owner), người chịu trách nhiệm (responsible), dự án và các quy tắc phân quyền hiện có.
- Cơ chế khớp Request hiện tại là đối sánh heuristic theo email/số điện thoại/tên/công ty và có thể đặt cờ `verification_required`; đây không phải là cơ chế gộp vector ngữ nghĩa: `crm/models/request.py:172`.
- Hành vi Deal hiện tại được điều hướng bởi Admin. Việc đóng Deal thành công và ghi nhận đã nhận thanh toán là hai sự thật nghiệp vụ hoàn toàn tách biệt; việc chuyển giai đoạn Deal tuyệt đối không bao giờ được suy diễn là đã nhận tiền.

## 2. Bản đồ thành phần MỤC TIÊU (TARGET component map)

| Thành phần | Ranh giới triển khai | Trạng thái | Mục đích |
|---|---|---|---|
| Django control-plane app | Tiến trình CRM | TARGET | Quản lý AgentRun, proposal, chính sách tiền định, kiểm toán, sổ cái thực thi |
| Domain services | Tiến trình CRM | TARGET | Bóc tách các thao tác nghiệp vụ đã kiểm thử ra khỏi Admin; dùng chung cho Admin và các Agent |
| LLM sidecar | Service độc lập | TARGET | Thực thi LangGraph, gọi Gemini, đề xuất có cấu trúc; không có CRM DB/ORM |
| PostgreSQL + pgvector | Dự án di chuyển riêng | TARGET | Cơ sở dữ liệu mục tiêu của CRM, phục vụ kiểm toán và truy xuất cục bộ |
| Index worker | Hàng đợi chạy ngầm (Celery) | TARGET | Chỉ lập chỉ mục kho tri thức đã được phê duyệt |

## 3. Các bản ghi và mối quan hệ mục tiêu (Target records and relations)

```mermaid
erDiagram
    AGENT_RUN ||--o{ ACTION_PROPOSAL : has
    AGENT_RUN ||--o{ POLICY_DECISION : has
    AGENT_RUN ||--o{ TOOL_INVOCATION : records
    AGENT_RUN ||--o| HANDOFF_CASE : may_create
    ACTION_PROPOSAL ||--o| TOOL_INVOCATION : claims
    AGENT_RELEASE ||--o{ AGENT_RUN : pins
    KNOWLEDGE_INDEX_RUN ||--o{ KNOWLEDGE_CHUNK : builds
    KNOWLEDGE_CHUNK ||--o{ KNOWLEDGE_ENTITY : supports
    KNOWLEDGE_ENTITY ||--o{ KNOWLEDGE_RELATION : source
    KNOWLEDGE_ENTITY ||--o{ KNOWLEDGE_RELATION : target
```

Đây là các bản ghi mục tiêu. Các ràng buộc bắt buộc:

- Đề xuất (proposal) và sổ cái thực thi có khóa duy nhất `(run_id, tool_call_id)`;
- Tác nhân đã xác thực và phạm vi cấp quyền được lưu trữ hoàn toàn ở phía server;
- Phiên bản nguồn / lượt chạy chỉ mục / nhãn truy cập được lưu trong bằng chứng tri thức;
- Duy nhất một con trỏ chỉ mục active trên mỗi phạm vi truy xuất;
- Kiểm toán dạng append-only cho các tác vụ đã thực thi, bị chặn hoặc có hiệu ứng mơ hồ.

## 4. Các hợp đồng mục tiêu (Target contracts)

### 4.1 Hợp đồng đọc / đề xuất của Sidecar (Sidecar read/proposal contract)

Django gửi phạm vi tác nhân trích xuất từ server, các công cụ được phép, phiên bản release, deadline và context đã làm sạch. Sidecar trả về một trong các kết quả sau:

- Kết quả đọc kèm bằng chứng nguồn;
- Bản nháp / đề xuất tuân thủ DTO nghiêm ngặt;
- Yêu cầu bàn giao cho con người (handoff request);
- Báo lỗi mà không phát sinh tác dụng phụ.

Django tự nạp lại bản ghi đích, phân quyền, kiểm tra chính sách, xác nhận quyền thực thi và gọi domain service. Tuyệt đối không cho phép request từ sidecar tự chỉ định user, phòng ban, loại bản ghi, mức độ rủi ro hay quyền hạn thông qua payload.

### 4.2 Trạng thái API (API status)

Các hợp đồng dưới đây là **hợp đồng MỤC TIÊU (TARGET contracts)**, chưa phải là các route đang phục vụ trong `webcrm/urls.py`:

| Hợp đồng | Bên gọi | Hiệu ứng |
|---|---|---|
| Tiếp nhận sự kiện gửi đến | Webhook đã xác thực / UI | Tạo run bền vững / Kết quả lũy nghiệm |
| Context / đề xuất sidecar | Sidecar | Chỉ đọc / Chỉ tạo đề xuất |
| Phê duyệt / từ chối đề xuất | Nhân viên có thẩm quyền | Xác nhận claim nguyên tử hoặc ghi nhận từ chối |
| Lập lại chỉ mục / thăng cấp tri thức | Quản trị viên | Vòng đời chỉ mục theo tầng (staged) |
| Truy xuất bản nháp nội bộ | Nhân viên có thẩm quyền | Phản hồi bản nháp chỉ đọc / trích dẫn |

Việc sử dụng Django Ninja là chi tiết triển khai tùy chọn; việc đánh phiên bản API công khai, xác thực và schema là bắt buộc trước khi mở bất kỳ route nào.

## 5. Các luồng HIỆN TRẠNG và MỤC TIÊU (AS-IS and TARGET flows)

### 5.1 Tiếp nhận Request (Request intake)

**HIỆN TRẠNG (AS-IS):** Các luồng web/email tạo Request và code Admin tự phân giải contact/lead/deal.

**MỤC TIÊU (TARGET):** Sự kiện gửi đến được tiếp nhận một cách lũy nghiệm; sidecar có thể tạo đề xuất khử trùng lặp. Thuật toán khớp heuristic hiện có vẫn giữ quyền quyết định cho đến khi có cơ chế xếp hạng ứng viên dựa trên vector được đánh giá riêng. Thao tác gán, chuyển đổi hoặc gộp bắt buộc phải có sự phê duyệt của người vận hành trong các giai đoạn đầu và phải khóa kiểm tra "Request này chưa có Deal".

### 5.2 Cập nhật Deal (Deal update)

**HIỆN TRẠNG (AS-IS):** `DealAdmin` cập nhật giai đoạn, workflow và các trạng thái liên quan.

**MỤC TIÊU (TARGET):** Việc bóc tách domain service trước hết phải khớp với hành vi hồi quy của Admin. Cập nhật giai đoạn chưa kết thúc bắt đầu ở chế độ chỉ phê duyệt (approval-only). Đóng Deal Thắng/Thua luôn bắt buộc phải có phê duyệt và bằng chứng bất biến; việc nhận thanh toán vẫn là thao tác thanh toán tường minh, tuyệt đối không được suy luận là tác dụng phụ từ đề xuất hoặc giai đoạn.

### 5.3 Quản lý Task (Tasks)

**HIỆN TRẠNG (AS-IS):** Subtask đang hoạt động sẽ chặn đóng task cha; tất cả subtask được giao hoàn thành có thể tự động đóng task cha.

**MỤC TIÊU (TARGET):** Việc bóc tách ghi chú (memo) trả về các mục nháp. Cần có sự xem xét của quản lý có thẩm quyền trước khi tạo task. Request tạo task phải bao gồm Memo/phiên bản nguồn, thẩm quyền trích xuất từ server, khóa lũy nghiệm tiền định và ánh xạ độ ưu tiên được chấp nhận (`LOW`, `MIDDLE`, `HIGH` trừ khi có migration bổ sung).

### 5.4 Gửi thư hàng loạt (Massmail)

**HIỆN TRẠNG (AS-IS):** `MailingOut`, `MassContact`, `EmlAccountsQueue` và luồng sender quản lý việc gửi. Việc hủy đăng ký đặt `MassContact.massmail` và người nhận `massmail=False`.

**MỤC TIÊU (TARGET):** AI chỉ có thể đề xuất phân khúc và bản nháp nội dung. Bản chụp phê duyệt phải đóng băng nội dung đã render, số lượng người nhận, kết quả kiểm tra chặn gửi, chủ sở hữu/tài khoản và link hủy đăng ký. Việc gửi thư vẫn duy trì theo workflow hiện tại cho đến khi có migration sang hàng đợi/outbox được kiểm thử độc lập.

### 5.5 Thoại VoIP (VoIP)

**HIỆN TRẠNG (AS-IS):** Webhook kết thúc cuộc gọi có chữ ký của Zadarma tra cứu các đối tượng CRM và ghi nối văn bản vào workflow của Deal; sự kiện ghi âm bị bỏ qua.

**MỤC TIÊU Phase 3B (TARGET Phase 3B):** Xác thực chữ ký → bản ghi sự kiện nhà cung cấp có tính lũy nghiệm → đưa vào hàng đợi bền vững → tham chiếu ghi âm / nháp bản gỡ băng đã làm sạch → con người có thẩm quyền phê duyệt trước khi thay đổi dữ liệu Request/Deal. Hiển thị thông tin cuộc gọi đến (screen pop), STT và WebSocket không phải tính năng hiện tại và chỉ áp dụng các chỉ số SLO đo đạc được sau khi đã gắn công cụ đo lường.

### 5.6 Lập chỉ mục tri thức (Knowledge indexing)

**MỤC TIÊU (TARGET):** Xây dựng phạm vi staging từ manifest nguồn; xác thực quyền truy cập nguồn/schema/số lượng/vector/truy vấn mẫu; thăng cấp có điều kiện một con trỏ active duy nhất. Chỉ áp dụng truy xuất cục bộ kết hợp duyệt đồ thị có giới hạn. Quyền truy cập nguồn bị thiếu hoặc bị thu hồi sẽ áp dụng cơ chế đóng an toàn (fail-closed).

## 6. Các chốt chặn giai đoạn (Phase gates)

| Giai đoạn | Chốt chặn (Gate) |
|---|---|
| Di chuyển PostgreSQL | Diễn tập sao lưu/phục hồi, đối soát dòng/checksum, đường dẫn rollback |
| Bóc tách service | So sánh hành vi và toàn bộ test hồi quy Admin hiện tại vẫn pass |
| Sidecar chỉ đọc | Các test từ chối ACL, trích dẫn, làm sạch PII, xử lý lỗi provider |
| Phê duyệt | Các test tiếp tục đồng thời nguyên tử, kiểm toán và so sánh nháp-với-gửi |
| Tự động hóa có giới hạn | Tính lũy nghiệm/rollback theo từng công cụ và có phê duyệt của chủ sở hữu |

## Tài liệu tham khảo (References)

- [Đặc tả tổng thể (Master specification)](multi_agent_crm_upgrade_specification.md)
- [Kịch bản sử dụng (Use cases)](personas_and_use_cases.md)
- [Tô-pô năng lực (Capabilities)](agents/README.md)
