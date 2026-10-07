# Từ Điển Kiến Trúc Kỹ Thuật & Đa Tác Tử (Technical & Multi-Agent Glossary EN → VI)
## *Hệ sinh thái Tác tử AI, GraphRAG, Sidecar, Sổ Cái và Cơ Chế Quản Trị Hệ Thống*

---

## 🤖 1. Tác Tử AI & Quản Trị Hệ Thống (Multi-Agent & Governance)

| Thuật ngữ gốc | Tiếng Việt chuẩn | Giải nghĩa kỹ thuật | Mẫu câu ví dụ |
|---------------|------------------|----------------------|---------------|
| **Agent** | **Tác tử AI / Tác tử** | Thực thể tự trị xử lý logic nghiệp vụ độc lập. | *Agent 0: Gatekeeper & Triage*<br>*Agent 1: CRM Ingestion*<br>*Agent 2: Risk & Policy*<br>*Agent 3: Audit & Ledger*<br>*Agent 4: Sales Guidance* |
| **Agent Run** | **Lượt thực thi tác tử** | Phiên chạy đơn lẻ của một Agent với định danh duy nhất (`run_id`). | *Run ID*: Mã lượt thực thi |
| **Agent Release** | **Phiên bản phát hành tác tử** | Bản build phần mềm của Agent được kiểm định. | *Active Release*: Bản phát hành đang hoạt động |
| **Sidecar** | **Sidecar** | Tiến trình phụ trợ FastAPI chạy song song phục vụ tính toán AI. Giữ nguyên thuật ngữ. | *Sidecar Client*: Bộ kết nối tiến trình Sidecar |
| **Copilot** | **Copilot** | Trợ lý thông minh đồng hành cùng người dùng trong giao diện. Giữ nguyên tên sản phẩm. | *Contextual AI Copilot Drawer*: Ngăn kéo trợ lý AI ngữ cảnh |
| **Action Proposal** | **Đề xuất hành động** | Thực thể đề xuất thao tác thay đổi dữ liệu CRM do AI sinh ra, cần duyệt. | *Proposal Queue*: Hàng đợi đề xuất hành động |
| **Action Key** | **Khóa hành động** | Mã định danh tĩnh của thao tác nghiệp vụ (VD: `crm.convert_request`). | *Action Key*: Khóa hành động |
| **Risk Tier** | **Mức độ rủi ro** | Phân loại rủi ro của đề xuất: `LOW`, `MEDIUM`, `HIGH`, `CRITICAL`. | *Risk Tier Assessment*: Đánh giá mức độ rủi ro |
| **Policy Verdict** | **Phán quyết chính sách** | Quyết định của bộ lọc chính sách: `ALLOW`, `REQUIRE_APPROVAL`, `REJECT`. | *Policy Verdict*: Phán quyết chính sách |
| **Reason Code** | **Mã lý do** | Mã định danh quy định chính sách kích hoạt. | *Policy Reason Code*: Mã lý do quy định |
| **Human-in-the-Loop (HITL)** | **Con người giám sát và can thiệp** | Mô hình bắt buộc phải có chữ ký con người trước khi thực thi vào CRM. | *Human-in-the-Loop Proposal Queue*: Hàng đợi đề xuất cần con người phê duyệt |
| **Dual-Approval Stepper** | **Tiến trình phê duyệt kép từng bước** | Quy trình yêu cầu 2 cấp phê duyệt độc lập (Quản lý + Ban giám đốc). | *Dual-Approval Stepper*: Tiến trình phê duyệt kép |
| **Kill Switch** | **Khóa ngắt khẩn cấp** | Công tắc hạ tầng ngắt toàn bộ thao tác tự động khi phát hiện bất thường. | *Kill Switch Active*: Khóa ngắt khẩn cấp đang kích hoạt |

---

## 📚 2. Tri Thức Đồ Thị & GraphRAG (GraphRAG & Knowledge Cockpit)

| Thuật ngữ gốc | Tiếng Việt chuẩn | Giải nghĩa kỹ thuật | Mẫu câu ví dụ |
|---------------|------------------|----------------------|---------------|
| **GraphRAG** | **GraphRAG** | Hệ thống truy xuất tăng cường đồ thị tri thức. Giữ nguyên thuật ngữ. | *GraphRAG-lite Knowledge Cockpit*: Khoang điều khiển tri thức GraphRAG-lite |
| **Blue/Green Index** | **Chỉ mục Blue/Green** | Cơ chế chuyển đổi 2 phân vùng chỉ mục song song không làm gián đoạn hệ thống. | *Blue/Green Index Promotion*: Thăng cấp chỉ mục Blue/Green |
| **Active Pointer** | **Con trỏ hoạt động** | Con trỏ chỉ định phân vùng tri thức nào đang phục vụ truy vấn thực tế. | *Active Pointers Registry*: Sổ đăng ký con trỏ hoạt động |
| **Staging Gate** | **Cổng kiểm định thử nghiệm** | Bộ kiểm thử đánh giá chất lượng chỉ mục trước khi đưa vào sản xuất. | *Run Staging Validation Gate*: Chạy cổng kiểm định chỉ mục |
| **Rollback** | **Hoàn nguyên khẩn cấp** | Khôi phục trạng thái con trỏ về chỉ mục trước đó trong dưới 100ms. | *Emergency Rollback (< 100ms)*: Hoàn nguyên khẩn cấp (< 100ms) |
| **Knowledge Chunk** | **Phân đoạn tri thức** | Đoạn văn bản đã được vector hóa và trích xuất thực thể. | *Knowledge Chunks*: Các phân đoạn tri thức |
| **Ontology Entity** | **Thực thể đồ thị** | Nút đối tượng trong đồ thị bản thể học tri thức. | *Ontology Entities*: Các thực thể đồ thị |
| **Graph Relation** | **Mối quan hệ đồ thị** | Cạnh kết nối ngữ nghĩa giữa 2 thực thể trong GraphRAG. | *Graph Relations*: Mối quan hệ liên kết đồ thị |
| **Citation** | **Trích dẫn nguồn** | Dẫn xuất tài liệu và căn cứ xác thực cho câu trả lời của AI. | *Cited Sales Guidance*: Chỉ dẫn bán hàng có kèm trích dẫn |
| **Uncertainty Badge** | **Huy hiệu độ bất định** | Thang hiển thị trực quan mức độ tin cậy của câu trả lời. | *Uncertainty Tier: Verified*: Mức bất định: Đã xác thực |

---

## 🔒 3. Tính Toàn Vẹn Dữ Liệu & Giao Dịch (Data Integrity & Ledger)

| Thuật ngữ gốc | Tiếng Việt chuẩn | Giải nghĩa kỹ thuật | Mẫu câu ví dụ |
|---------------|------------------|----------------------|---------------|
| **Execution Ledger** | **Sổ cái thực thi** | Nhật ký lưu vết bất biến mọi hành động đã thi hành vào CRM. | *Execution Ledger*: Sổ cái thực thi |
| **Append-Only** | **Chỉ ghi thêm (bất biến)** | Cơ chế cấm cập nhật hoặc xóa dòng trong sổ cái. | *Append-Only Ledger*: Sổ cái chỉ ghi thêm |
| **Audit Timeline** | **Dòng thời gian nhật ký kiểm toán** | Thành phần giao diện hiển thị các sự kiện theo trình tự thời gian. | *Immutable Audit Timeline*: Dòng thời gian nhật ký kiểm toán bất biến |
| **Transactional Outbox** | **Hộp thư đi giao dịch** | Mẫu kiến trúc đảm bảo gửi sự kiện chính xác và tin cậy tuyệt đối. | *Outbox Invalidation Ledger*: Sổ cái vô hiệu hóa hộp thư đi |
| **CAS (Compare-And-Swap)** | **So sánh và tráo đổi nguyên tử** | Cơ chế cập nhật nguyên tử chống ghi đè dữ liệu đồng thời. | *Promote selected run to ACTIVE (CAS)*: Thăng cấp lượt chạy đã chọn sang HOẠT ĐỘNG (CAS) |
| **Optimistic Locking** | **Khóa lạc quan** | Cơ chế kiểm tra token phiên bản khi lưu dữ liệu. | *Optimistic Revision Locking*: Khóa lạc quan theo phiên bản |
| **Stale Revision** | **Dữ liệu đã bị thay đổi** | Lỗi xảy ra khi dữ liệu đã bị sửa đổi bởi người khác trước khi lưu. | *Stale Revision (HTTP 409)*: Dữ liệu đã bị thay đổi |
| **Sanitized Input** | **Dữ liệu đầu vào đã làm sạch** | Bộ tham số đã qua kiểm duyệt bảo mật và loại bỏ mã độc. | *Sanitized Input*: Dữ liệu đầu vào đã làm sạch |
| **Redaction / PII Masking** | **Che giấu thông tin định danh** | Ẩn số điện thoại, email, thông tin nhạy cảm trước khi hiển thị/log. | *PII masked — underlying value differs*: Đã che giấu thông tin nhạy cảm |
| **Zero Mutation** | **Không biến đổi dữ liệu** | Cam kết các thao tác đọc và từ chối không làm thay đổi cơ sở dữ liệu CRM. | *Zero CRM mutation client-side*: Không gây biến đổi dữ liệu CRM phía giao diện |

---

## 🚫 Quy Định Giữ Nguyên Tên Riêng (Proper Nouns Non-Translation)
- **GraphRAG / GraphRAG-lite**: Giữ nguyên 100%, KHÔNG dịch thành "Đồ thị RAG".
- **Sidecar**: Giữ nguyên 100%, KHÔNG dịch thành "Xe thùng / Thùng phụ".
- **Copilot**: Giữ nguyên 100%, KHÔNG dịch thành "Phi công phụ".
- **Axiom CRM**: Giữ nguyên tên sản phẩm.
- **Agent 0, Agent 1, Agent 2, Agent 3, Agent 4**: Giữ nguyên số hiệu tác tử.
- **Phase 01 đến Phase 10**: Giữ nguyên số hiệu giai đoạn kiến trúc.
