# Bảng Thuật Ngữ Biên Dịch Chuẩn Hóa (Master Localization Glossary EN → VI)
## *Hệ Thống Quản Trị Quan Hệ Khách Hàng Đa Tác Tử (Multi-Agent CRM Control Plane)*

Tài liệu này là **Kim Chỉ Nam Bắt Buộc (Single Source of Truth)** cho toàn bộ hoạt động biên dịch giao diện người dùng từ tiếng Anh sang tiếng Việt. Mọi Subagent và lập trình viên phải tuân thủ tuyệt đối 100%, không được tự ý dịch thô hoặc sai lệch thuật ngữ đã được phê duyệt.

---

## 📌 Nguyên Tắc Cốt Lõi (Non-Negotiable Rules)
1. **Domain-Aware (Ngữ cảnh nghiệp vụ)**: Dịch sát nghiệp vụ CRM chuẩn công nghiệp, không dịch máy móc (literal). Ví dụ: `Deal` = `Thương vụ`, `Lead` = `Khách hàng tiềm năng` hoặc `Đầu mối`, `Workspace` = `Không gian làm việc` (cấm dịch "bàn làm việc").
2. **Proper Nouns Preserved (Bảo toàn tên riêng & công nghệ)**: Giữ nguyên `GraphRAG`, `Sidecar`, `Copilot`, `Agent 0 - 4`, `Phase 1 - 10`, `Axiom CRM`.
3. **Context Sensitivity**: Từ ngữ thay đổi theo ngữ cảnh:
   - `Close` trong Deal: `Đóng thương vụ` | trong Modal/Drawer: `Đóng`.
   - `Run` trong Execution: `Lượt chạy` / `Lượt thực thi` | trong System: `Chạy`.
   - `Stage` trong Workflow: `Giai đoạn` | trong Physical: `Sân khấu`.
4. **Layout Preservation**: Độ dãn dòng text expansion tiếng Việt không vượt quá 30%. Nếu vượt quá phải tinh chỉnh typography hoặc dùng tooltip giải nghĩa.
5. **Định Dạng Tiêu Chuẩn**:
   - Ngày tháng: `dd/mm/yyyy` (VD: `07/10/2026`)
   - Giờ: Định dạng 24h `HH:mm` (VD: `14:30`)
   - Tiền tệ: `1.000.000 ₫` hoặc giữ nguyên mã ISO quốc tế `1,000 USD`
   - Phân cách hàng nghìn: Dấu chấm `.` cho VND, dấu phẩy `,` cho USD.

---

## 📚 Bảng Tổng Hợp 200+ Thuật Ngữ Nghiệp Vụ & Kỹ Thuật (Master Glossary)

### 1. Thuật Ngữ CRM & Kinh Doanh (CRM Domain Terms)

| # | Thuật ngữ gốc (English) | Dịch chuẩn Tiếng Việt | Ngữ cảnh sử dụng | Lưu ý / Cấm dùng (Do & Don't) |
|---|-------------------------|------------------------|------------------|-------------------------------|
| 1 | Account | Tài khoản / Khách hàng doanh nghiệp | CRM Customer Account | Không dịch "Trương mục" |
| 2 | Action Key | Khóa hành động | Định danh hành động nghiệp vụ | Không dịch "Chìa khóa hành động" |
| 3 | Agreement | Hợp đồng / Thỏa thuận | Giai đoạn hợp đồng thương mại | Phân biệt với contract |
| 4 | Amount | Giá trị / Số tiền | Giá trị thương vụ | Dùng "Giá trị" trong Deal |
| 5 | Analytics | Phân tích kinh doanh | Phân hệ báo cáo số liệu | Tránh dịch "Giải tích" |
| 6 | Approval | Phê duyệt | Quyết định HITL | Không dịch "Đồng thuận" |
| 7 | Assigned To | Phụ trách bởi / Gán cho | Phân bổ người xử lý | Tự nhiên, ngắn gọn |
| 8 | Attachment | Tệp đính kèm | Hồ sơ, tài liệu tải lên | Không dịch "Sự gắn kèm" |
| 9 | Billing Address | Địa chỉ thanh toán | Hóa đơn tài chính | Chuẩn hóa thương mại |
| 10 | Campaign | Chiến dịch | Tiếp thị, quảng bá | Tiếp thị bán hàng |
| 11 | Closing Reason | Lý do đóng thương vụ | Phân tích thắng/thua deal | Tránh dịch "Lý do đóng cửa" |
| 12 | Commercial Proposal | Đề xuất thương mại | Báo giá chi tiết gửi khách | Viết tắt CP |
| 13 | Company | Doanh nghiệp / Công ty | Tổ chức khách hàng | Chuẩn hóa nhất quán |
| 14 | Competitor | Đối thủ cạnh tranh | Thông tin thị trường | Phân loại thị trường |
| 15 | Contact | Người liên hệ | Cá nhân tại doanh nghiệp | Tránh dịch "Liên lạc" |
| 16 | Conversion | Chuyển đổi | Chuyển đổi Lead → Deal/Company | Chuyển đổi đầu mối |
| 17 | Co-owner | Người đồng phụ trách | Phân quyền hồ sơ chung | Cùng sở hữu |
| 18 | Counterparty | Đối tác giao dịch | Bên thứ ba trong giao dịch | Không dịch "Bên phản đối" |
| 19 | Currency | Loại tiền tệ | Đơn vị tiền tệ giao dịch | VND, USD, EUR |
| 20 | Customer | Khách hàng | Khách hàng thực tế | Đã phát sinh giao dịch |
| 21 | Customer Request | Yêu cầu khách hàng | Yêu cầu gửi qua web/email/tổng đài | Viết tắt Request |
| 22 | Dashboard | Bảng điều khiển | Trang tổng quan chỉ số | Hoặc giữ "Dashboard" |
| 23 | Deal | Thương vụ | Cơ hội kinh doanh đang theo đuổi | CẤM dịch "Thỏa thuận" |
| 24 | Deal Cockpit | Khoang điều khiển thương vụ | Bảng tác nghiệp deal đa chiều | Giữ "Cockpit" hoặc "Khoang điều khiển" |
| 25 | Dealer | Đại lý cấp quyền | Kênh phân phối | Phân loại đối tác |
| 26 | Department | Phòng ban | Đơn vị tổ chức nội bộ | Phân quyền phạm vi |
| 27 | Discovery | Khảo sát nhu cầu | Giai đoạn đầu của Deal | Giai đoạn bán hàng |
| 28 | Distributor | Nhà phân phối | Kênh đối tác bán hàng | Cấp đại lý lớn |
| 29 | Due Date | Hạn hoàn thành | Thời hạn cam kết xử lý | Không dịch "Ngày đến hạn" |
| 30 | End Customer | Khách hàng cuối | Người tiêu dùng cuối cùng | B2B2C |
| 31 | Funnel | Phễu bán hàng | Tiến trình chuyển đổi kinh doanh | Phễu doanh số |
| 32 | Industry | Ngành nghề kinh doanh | Lĩnh vực hoạt động | Phân khúc thị trường |
| 33 | Invoice | Hóa đơn thanh toán | Chứng từ công nợ | Tài chính kế toán |
| 34 | Lead | Khách hàng tiềm năng | Đầu mối chưa định hình nhu cầu | Viết ngắn: "Đầu mối" |
| 35 | Lead Source | Nguồn đầu mối | Kênh thu thập thông tin khách | Website, triển lãm, email |
| 36 | Loss / Lost | Thất bại / Thua | Trạng thái thương vụ thất bại | Deal bị từ chối |
| 37 | Manager | Trưởng bộ phận / Quản lý | Vai trò quản lý cấp trung | Phân quyền phê duyệt |
| 38 | Mass Mail | Email tiếp thị hàng loạt | Gửi thư điện tử số lượng lớn | Không dịch "Thư đại chúng" |
| 39 | Memo | Tờ trình nội bộ | Quy trình đề xuất nội bộ | Tránh dịch "Bản ghi nhớ" |
| 40 | Milestone | Mốc tiến độ | Cột mốc hoàn thành công việc | Kế hoạch dự án |
| 41 | My Work | Công việc của tôi | Không gian tác nghiệp cá nhân | Tránh "Việc của tôi" |
| 42 | Negotiation | Đàm phán thương thảo | Giai đoạn chốt điều khoản | Giai đoạn deal |
| 43 | Operator | Nhân viên trực ban / Tiếp nhận | Nhân sự xử lý inbox yêu cầu | Bộ phận lễ tân, điều phối |
| 44 | Opportunity | Cơ hội bán hàng | Đồng nghĩa với Deal trong CRM | Cơ hội thương mại |
| 45 | Outbox | Hộp thư đi | Hàng đợi gửi tin nhắn/email | Kỹ thuật và nghiệp vụ |
| 46 | Owner | Người phụ trách | Chủ sở hữu hồ sơ khách hàng | Không dịch "Chủ nhân" |
| 47 | Payment | Đợt thanh toán | Giao dịch nạp tiền, chi trả | Phiếu thu/chi |
| 48 | Pipeline | Quy trình kinh doanh | Tuyến phễu bán hàng liên tục | Tránh dịch "Đường ống" |
| 49 | Price Offer | Báo giá | Văn bản gửi giá sản phẩm | Đề xuất giá |
| 50 | Priority | Mức độ ưu tiên | Độ cấp bách của công việc | Thấp, Vừa, Cao, Khẩn cấp |
| 51 | Product | Sản phẩm / Dịch vụ | Danh mục hàng hóa bán | Bảng giá sản phẩm |
| 52 | Project | Dự án | Tập hợp công việc có mục tiêu | Quản lý tiến độ |
| 53 | Quota | Hạn ngạch | Giới hạn số lượng gửi mail/chỉ tiêu | Định mức phân bổ |
| 54 | Rejection | Từ chối | Quyết định không phê duyệt | Phản hồi từ chối |
| 55 | Reminder | Lịch nhắc nhở | Thông báo hẹn giờ xử lý việc | Chuông báo CRM |
| 56 | Request | Yêu cầu tiếp nhận | Đơn yêu cầu dịch vụ của khách | Phân hệ tiếp nhận |
| 57 | Revenue | Doanh thu | Tổng giá trị thực thu | Tài chính kế toán |
| 58 | Sales Funnel | Phễu bán hàng | Thống kê tỷ lệ chuyển đổi | Phân tích chuyển đổi |
| 59 | Sales Rep | Nhân viên kinh doanh | Chuyên viên bán hàng | Chức danh tác nghiệp |
| 60 | Scope | Phạm vi quyền hạn | Giới hạn truy cập phòng ban/cá nhân | Phân quyền bảo mật |
| 61 | Shipment | Giao hàng / Vận chuyển | Giai đoạn hoàn tất giao nhận | Logistics |
| 62 | Stage | Giai đoạn | Bước trong tiến trình thương vụ | Không dịch "Sân khấu" |
| 63 | Subtask | Công việc con | Phân nhánh của một Task | Việc cấp dưới |
| 64 | Task | Công việc | Nhiệm vụ cần thực hiện | Phân hệ Tasks |
| 65 | Ticket | Mã phiếu yêu cầu | Mã định danh số của yêu cầu/hỗ trợ | Không dịch "Vé" |
| 66 | Win / Won | Thành công / Thắng | Trạng thái chốt thương vụ thành công | Ký kết hợp đồng |
| 67 | Workspace | Không gian làm việc | Giao diện làm việc tích hợp | CẤM dịch "Bàn làm việc" |

---

### 2. Thuật Ngữ Hệ Thống Đa Tác Tử & Kiến Trúc Kỹ Thuật (Multi-Agent & Technical)

| # | Thuật ngữ gốc (English) | Dịch chuẩn Tiếng Việt | Ngữ cảnh sử dụng | Lưu ý / Cấm dùng |
|---|-------------------------|------------------------|------------------|------------------|
| 68 | Action Proposal | Đề xuất hành động | Bản đề xuất tự động từ AI Agent | Trọng tâm HITL |
| 69 | Active Pointer | Con trỏ hoạt động | Vị trí trỏ vào phân vùng chỉ mục chính | Blue/Green Index |
| 70 | Agent | Tác tử AI / Tác tử | Thành phần AI độc lập xử lý nghiệp vụ | Agent 0, 1, 2, 3, 4 |
| 71 | Agent Release | Phiên bản phát hành tác tử | Bản build của agent hệ thống | Quản trị phiên bản |
| 72 | Agent Run | Lượt thực thi tác tử | Một phiên chạy độc lập của agent | Run ID |
| 73 | Append-Only | Chỉ ghi thêm | Cơ chế bảo vệ nhật ký sổ cái bất biến | Không xóa sửa |
| 74 | Audit Trail | Nhật ký kiểm toán | Chuỗi ghi nhận lịch sử không thể sửa đổi | Dấu vết kiểm toán |
| 75 | Blue/Green Deployment | Triển khai song song Blue/Green | Kỹ thuật nâng cấp không gián đoạn | Giữ "Blue/Green" |
| 76 | CAS (Compare-And-Swap) | So sánh và tráo đổi nguyên tử | Kiểm soát phiên bản chống race condition | Thuật toán khóa lạc quan |
| 77 | Citation | Trích dẫn nguồn | Trích dẫn tri thức từ GraphRAG | Chứng cứ lập luận |
| 78 | Clean Architecture | Kiến trúc sạch | Mô hình phân tách lớp phần mềm | Tiêu chuẩn kỹ thuật |
| 79 | Copilot | Copilot | Trợ lý thông minh đồng hành | Giữ nguyên tên sản phẩm |
| 80 | Dead Letter Queue (DLQ) | Hàng đợi thư chết | Hàng đợi sự kiện xử lý thất bại | Xử lý lỗi ngoại lệ |
| 81 | Dual-Approval | Phê duyệt kép | Yêu cầu 2 chữ ký phê duyệt đồng thời | Trưởng phòng + Giám đốc |
| 82 | Evidence | Bằng chứng kiểm toán | Dữ liệu chứng thực cho quyết định | Đi kèm đề xuất |
| 83 | Execution Ledger | Sổ cái thực thi | Nhật ký giao dịch bảo chứng của hệ thống | Sổ cái append-only |
| 84 | Feature Flag | Cờ tính năng | Khóa bật/tắt tính năng theo cấu hình | Điều khiển động |
| 85 | GraphRAG | GraphRAG | Hệ thống truy xuất tăng cường đồ thị | Giữ nguyên tên kỹ thuật |
| 86 | Grounded / Grounding | Có chứng cứ thực tế | Phản hồi AI dựa trên dữ liệu thật | Chống ảo giác (hallucination) |
| 87 | Hallucination | Hiện tượng ảo giác | AI bịa đặt thông tin không có thật | Rủi ro mô hình |
| 88 | Handoff | Bàn giao nghiệp vụ | Chuyển giao từ AI sang con người | AI-to-Human handoff |
| 89 | Human-in-the-Loop (HITL) | Con người giám sát và can thiệp | Mô hình bắt buộc người phê duyệt | Nguyên tắc cốt lõi |
| 90 | Idempotency | Tính lũy đẳng | Đảm bảo gọi lặp lại không tạo dữ liệu trùng | Kỹ thuật thanh toán/API |
| 91 | Index Run | Lượt đánh chỉ mục | Quá trình tạo vector/graph index mới | Kiến trúc tri thức |
| 92 | Invariant | Bất biến hệ thống | Điều kiện logic bắt buộc luôn đúng | Luật toàn vẹn dữ liệu |
| 93 | Kill Switch | Khóa ngắt khẩn cấp | Khóa ngắt toàn bộ tác vụ AI khi có sự cố | An toàn hệ thống |
| 94 | Knowledge Chunk | Phân đoạn tri thức | Khối văn bản được chia nhỏ để vector hóa | Tri thức cơ sở |
| 95 | Knowledge Cockpit | Khoang điều khiển tri thức | Bảng quản trị GraphRAG Blue/Green | Quản trị tri thức |
| 96 | Mutual Exclusion | Loại trừ tương hỗ | Khóa tránh tranh chấp tài nguyên | Concurrency control |
| 97 | Optimistic Locking | Khóa lạc quan | Kiểm soát xung đột bằng revision token | Chống ghi đè đồng thời |
| 98 | Outbox Event | Sự kiện hộp thư đi | Mô hình Transactional Outbox pattern | Giao dịch phân tán |
| 99 | Policy Verdict | Phán quyết chính sách | Kết quả kiểm tra bộ luật quy định | ALLOW / REJECT |
| 100 | Promotion | Thăng cấp phân vùng | Chuyển Staging thành Active production | Blue/Green Promotion |
| 101 | Reconcile / Reconciliation | Đối soát xử lý | Hòa giải mâu thuẫn dữ liệu hoặc trạng thái | Khắc phục ngoại lệ |
| 102 | Redaction | Che giấu thông tin nhạy cảm | Ẩn dữ liệu PII/bảo mật khỏi log/giao diện | Che giấu PII |
| 103 | Rollback | Hoàn nguyên khẩn cấp | Quay trở về trạng thái chỉ mục trước đó | Phục hồi sự cố |
| 104 | Sanitized Input | Dữ liệu đầu vào đã làm sạch | Input an toàn sau khi lọc hiểm họa | Bảo mật API |
| 105 | Sidecar | Sidecar | Tiến trình đồng hành chạy độc lập | Giữ nguyên thuật ngữ |
| 106 | Staging Validation Gate | Cổng kiểm định tiền phát hành | Bộ kiểm tra tự động trước khi thăng cấp | Kiểm định an toàn |
| 107 | Stale Revision | Dữ liệu đã bị thay đổi | Xung đột phiên bản do thao tác đồng thời | Báo lỗi 409 |
| 108 | Stepper | Tiến trình từng bước | Thành phần UI hiển thị quy trình tuần tự | Phê duyệt kép |
| 109 | Tool Call | Lượt gọi công cụ | Thao tác agent gọi hàm hệ thống | Execution log |
| 110 | Uncertainty Tier | Mức độ bất định | Thang đo độ tin cậy câu trả lời của AI | Thấp, Vừa, Cao |
| 111 | Visual Diff Viewer | Khung so sánh biến động | Bảng đối sánh trực quan dữ liệu Trước vs Sau | Đề xuất sửa đổi |
| 112 | Zero Mutation | Không biến đổi dữ liệu | Đảm bảo thao tác chỉ đọc không gây đột biến | Read-only boundary |

---

### 3. Thành Phần Giao Diện & Tương Tác (UI & Layout Elements)

| # | Thuật ngữ gốc (English) | Dịch chuẩn Tiếng Việt | Ngữ cảnh sử dụng | Lưu ý / Cấm dùng |
|---|-------------------------|------------------------|------------------|------------------|
| 113 | Action | Hành động / Thao tác | Nút bấm, lệnh thực hiện | Tùy ngữ cảnh |
| 114 | Alert | Cảnh báo / Thông báo nhanh | Hộp thông báo quan trọng | role="alert" |
| 115 | Apply Filter | Áp dụng bộ lọc | Nút submit form tìm kiếm | Rõ ràng, dứt khoát |
| 116 | Back | Quay lại | Nút điều hướng lùi | Không dịch "Trở về sau" |
| 117 | Badge | Thẻ nhãn / Huy hiệu | Nhãn trạng thái nhỏ gọn | UI tag nhỏ |
| 118 | Banner | Thanh biểu ngữ thông báo | Dải băng thông báo đầu trang | Cảnh báo toàn trang |
| 119 | Batch Action | Thao tác hàng loạt | Thực hiện lệnh trên nhiều dòng | Django Admin action |
| 120 | Breadcrumb | Đường dẫn điều hướng | Thanh phân cấp vị trí trang | A11y breadcrumbs |
| 121 | Button | Nút bấm / Nút | Nút tương tác | Ngắn gọn |
| 122 | Cancel | Hủy bỏ / Hủy | Thoát thao tác không lưu | Hành động hủy |
| 123 | Checkbox | Hộp kiểm | Nút chọn nhiều mục | Form control |
| 124 | Chip | Thẻ gợi ý / Thẻ chip | Nút gợi ý câu hỏi tròn bo góc | Copilot chips |
| 125 | Clear | Xóa bộ lọc / Làm sạch | Đưa form về trạng thái rỗng | Reset dữ liệu |
| 126 | Close | Đóng | Tắt modal, đóng ngăn kéo | Hành động tắt |
| 127 | Collapse | Thu gọn | Gập khung nội dung | Ngược với Expand |
| 128 | Confirm | Xác nhận | Hộp thoại xác nhận thao tác | Quyết định người dùng |
| 129 | Date Picker | Bộ chọn ngày | Lịch chọn thời gian | Form input |
| 130 | Delete | Xóa | Xóa bỏ vĩnh viễn record | Cảnh báo nguy hiểm |
| 131 | Details | Chi tiết | Trang xem toàn bộ thông tin | Xem chi tiết |
| 132 | Download | Tải về | Tải tệp xuống máy | Xuất dữ liệu |
| 133 | Drag and Drop | Kéo và thả | Thao tác tải tệp hoặc xếp lịch | Kéo thả |
| 134 | Drawer | Ngăn kéo trượt | Bảng trượt ra từ cạnh màn hình | Copilot Drawer |
| 135 | Dropdown | Danh sách thả xuống | Menu lựa chọn | Form select |
| 136 | Edit | Chỉnh sửa | Sửa đổi thông tin | Chỉnh sửa nội dung |
| 137 | Empty State | Trạng thái trống | Màn hình khi chưa có dữ liệu | 0 bản ghi |
| 138 | Expand | Mở rộng | Mở bung nội dung ẩn | Ngược với Collapse |
| 139 | Filter | Bộ lọc | Khung lọc điều kiện tìm kiếm | Thanh lọc |
| 140 | Form | Biểu mẫu | Khung điền thông tin | Nhập liệu |
| 141 | Grid | Lưới bố cục | Bố cục dạng bảng lưới | Responsive Grid |
| 142 | Header | Tiêu đề đầu trang | Khung trên cùng của trang/bảng | Tiêu đề |
| 143 | Heading | Tiêu đề mục | Thẻ h1, h2, h3, h4 | Tiêu đề khối |
| 144 | Help Text | Văn bản hướng dẫn | Lời giải thích dưới ô nhập liệu | Gợi ý nhập |
| 145 | Input | Ô nhập liệu | Khung điền văn bản/số | Form input |
| 146 | Label | Nhãn trường | Tên gọi của ô nhập liệu | Thẻ nhãn |
| 147 | Link | Liên kết | Đường dẫn trang web | Thẻ a |
| 148 | List View | Chế độ danh sách | Bảng hiển thị nhiều dòng | Trang changelist |
| 149 | Loading | Đang tải... | Trạng thái chờ xử lý dữ liệu | Kèm hiệu ứng spinner |
| 150 | Menu | Trình đơn | Danh mục các trang lựa chọn | Thanh điều hướng |
| 151 | Modal | Hộp thoại nổi | Cửa sổ pop-up đè lên nền | Hộp thoại |
| 152 | Next | Tiếp theo | Trang kế tiếp / Bước kế tiếp | Phân trang |
| 153 | Notification | Thông báo | Tin báo hệ thống | Chuông báo |
| 154 | Pagination | Phân trang | Thanh chuyển số trang | Trang 1, 2, 3 |
| 155 | Placeholder | Gợi ý mẫu nhập | Chữ mờ bên trong ô nhập liệu | Hướng dẫn mẫu |
| 156 | Previous | Trước | Trang trước / Bước trước | Phân trang |
| 157 | Radio Button | Nút chọn một | Chọn duy nhất một lựa chọn | Form radio |
| 158 | Refresh | Làm mới | Tải lại dữ liệu trang | Cập nhật số liệu |
| 159 | Reset | Thiết lập lại / Đặt lại | Khôi phục form về ban đầu | Khôi phục mặc định |
| 160 | Save | Lưu | Ghi lại dữ liệu | Lưu thay đổi |
| 161 | Search | Tìm kiếm | Ô tra cứu dữ liệu | Thanh tìm kiếm |
| 162 | Select All | Chọn tất cả | Đánh dấu chọn toàn bộ danh sách | Hộp kiểm đầu bảng |
| 163 | Sidebar | Thanh bên | Khung điều hướng cạnh trái | Menu bên |
| 164 | Skeleton Loader | Khung nạp chờ | Khối xám nhấp nháy khi tải dữ liệu | Trạng thái nạp giao diện |
| 165 | Sort | Sắp xếp | Xếp thứ tự tăng/giảm dần | A-Z, Ngày |
| 166 | Submit | Gửi / Xác nhận | Gửi biểu mẫu lên máy chủ | Gửi dữ liệu |
| 167 | Table | Bảng dữ liệu | Bố cục hàng và cột | Bảng dữ liệu |
| 168 | Tab | Thẻ tab | Nhãn chuyển trang nội bộ | Bộ lọc tab |
| 169 | Toast | Thông báo nổi ngắn | Thông báo tự biến mất góc màn hình | Thông báo nổi |
| 170 | Toggle | Công tắc bật/tắt | Nút gạt chuyển trạng thái | Gạt đổi giao diện |
| 171 | Tooltip | Chú giải nhanh | Bong bóng giải thích khi rê chuột | title attribute |
| 172 | Upload | Tải lên | Đẩy tệp tin lên máy chủ | Đính kèm tệp |
| 173 | View | Xem | Xem trang thông tin chi tiết | Xem nội dung |

---

### 4. Trạng Thái, Quyết Định & Thông Báo Lỗi (States, Decisions & Messages)

| # | Thuật ngữ gốc (English) | Dịch chuẩn Tiếng Việt | Ngữ cảnh sử dụng | Lưu ý / Cấm dùng |
|---|-------------------------|------------------------|------------------|------------------|
| 174 | Active | Đang hoạt động | Trạng thái tài khoản/chỉ mục | Không dùng "Năng động" |
| 175 | All | Tất cả | Tùy chọn lọc toàn bộ danh sách | Toàn bộ |
| 176 | Ambiguous State | Trạng thái chưa xác định | Trạng thái cần đối soát thủ công | NEEDS_ATTENTION |
| 177 | Approved | Đã phê duyệt | Đề xuất đã được duyệt thành công | Trạng thái hoàn tất |
| 178 | Blocked | Bị chặn | Đề xuất vi phạm chính sách hoặc thiếu quyền | Cần xử lý rào chắn |
| 179 | Completed | Đã hoàn thành | Công việc/quy trình đã xong | Hoàn thành |
| 180 | Critical | Nguy cấp / Tối khẩn | Mức độ rủi ro nghiêm trọng nhất | Mức rủi ro cao nhất |
| 181 | Degraded | Suy giảm hiệu năng | Hệ thống hoạt động với năng lực hạn chế | Cảnh báo hệ thống |
| 182 | Error | Lỗi | Thông báo có sự cố | Hộp thoại lỗi |
| 183 | Executed | Đã thi hành | Đề xuất đã được áp dụng vào CRM | Hoàn tất mutation |
| 184 | Failed | Thất bại | Thao tác không thực hiện được | Báo lỗi |
| 185 | Forbidden | Bị từ chối truy cập | Người dùng không đủ thẩm quyền xem hồ sơ | Mã lỗi 403 |
| 186 | High | Cao | Mức độ rủi ro hoặc ưu tiên cao | Mức cao |
| 187 | Info | Thông tin | Thông điệp hướng dẫn trung tính | Tin báo |
| 188 | Invalid input | Dữ liệu không hợp lệ | Thông báo xác thực form | Form error |
| 189 | In Progress | Đang thực hiện | Công việc đang được xử lý | Chưa hoàn thành |
| 190 | Low | Thấp | Mức độ rủi ro hoặc ưu tiên thấp | Mức thấp |
| 191 | Medium | Trung bình | Mức độ rủi ro vừa phải | Mức vừa |
| 192 | Needs Attention | Cần lưu ý xử lý | Đề xuất gặp xung đột cần can thiệp | NEEDS_ATTENTION tab |
| 193 | Network error | Lỗi kết nối mạng | Mất kết nối tới máy chủ | Sự cố đường truyền |
| 194 | Not Found | Không tìm thấy | Bản ghi không tồn tại | Mã lỗi 404 |
| 195 | Pending | Đang chờ xử lý | Đang trong hàng đợi chờ duyệt | Chờ xử lý |
| 196 | Permission denied | Quyền truy cập bị từ chối | Không đủ quyền xem hoặc sửa | Lịch sự, rõ ràng |
| 197 | Rejected | Đã từ chối | Đề xuất bị bác bỏ | Không thi hành |
| 198 | Required field | Trường bắt buộc | Ô nhập liệu không được để trống | Form validation |
| 199 | Session expired | Phiên làm việc đã hết hạn | Yêu cầu đăng nhập lại | Bảo mật đăng nhập |
| 200 | Stale revision | Dữ liệu đã bị thay đổi | Xung đột phiên bản do người khác sửa trước | Mã lỗi 409 |
| 201 | Success | Thành công | Thao tác hoàn thành trọn vẹn | Thông báo xanh |
| 202 | Unavailable | Tạm thời không khả dụng | Tính năng chưa mở hoặc dịch vụ offline | Cảnh báo tạm ngưng |
| 203 | Unclaimed | Chưa có người nhận | Đề xuất chưa được ai phụ trách | Hàng đợi chung |
| 204 | Waiting Human | Chờ con người xử lý | Trạng thái đề xuất đợi HITL xem xét | WAITING_HUMAN tab |
| 205 | Warning | Cảnh báo | Lưu ý nguy cơ tiềm ẩn | Thông báo vàng |

---

## 🏛️ Đơn Vị Phê Duyệt & Chữ Ký Kỹ Thuật (Approval Signatures)
- **Principal Localization Engineer**: *Antigravity Lead Localization Agent*
- **CRM Domain Authority**: *Multi-Agent CRM Core Architecture Council*
- **Trạng thái phê duyệt**: **CHÍNH THỨC BAN HÀNH (APPROVED & ACTIVE)**
