# Tổng Quan Phân Hệ Phân Tích & Báo Cáo Thống Kê (Analytics)

Phân hệ **Phân tích (Analytics)** trong nền tảng [crm-with-multi-agent-system](https://github.com/NotJimmy97/crm-with-multi-agent-system) là công cụ đắc lực cung cấp góc nhìn chuyên sâu và đa chiều về toàn bộ hoạt động kinh doanh của doanh nghiệp.  
Phân hệ này đặc biệt quan trọng đối với Ban Giám đốc và các Trưởng phòng kinh doanh, giúp chuyển hóa dữ liệu vận hành thô thành các báo cáo trực quan để ra quyết định chiến lược dựa trên dữ liệu thực tế (Data-driven Decision Making).

Nền tảng Django kết hợp cùng cơ sở dữ liệu quan hệ đảm bảo việc tổng hợp, tính toán các chỉ số tài chính và phễu chuyển đổi diễn ra nhanh chóng, chính xác và có độ bảo mật cao.

---

## 1. Các Báo Cáo Phân Tích Trọng Yếu

[<img src="https://github.com/NotJimmy97/crm-with-multi-agent-system/raw/main/docs/pics/income_summary_thumbnail.png" alt="Báo cáo phân tích CRM" align="right" width="190px" style="float: right"/>](https://github.com/NotJimmy97/crm-with-multi-agent-system/blob/main/docs/pics/income_summary_screenshot.png)

### 1.1. Báo Cáo Tổng Hợp Doanh Thu (Income Summary Report)
- Hiển thị chi tiết dòng tiền thực thu trong tháng hiện tại theo từng Cơ hội (Deal), danh mục sản phẩm và khối lượng thanh toán.
- **Dự báo doanh thu tương lai**: Cung cấp bức tranh dự báo dòng tiền cho tháng hiện tại và 2 tháng tiếp theo, phân loại theo 3 mức độ xác thực:
  - *Thanh toán đảm bảo (Guaranteed)*
  - *Xác suất cao (High probability)*
  - *Xác suất thấp (Low probability)*
- **Biểu đồ so sánh trực quan**:
  - Doanh thu 12 tháng gần nhất
  - So sánh cùng kỳ năm trước
  - Doanh thu tích lũy 12 tháng liên tục

### 1.2. Báo Cáo Phễu Bán Hàng (Sales Funnel Report)
- Mô hình hóa trực quan từng giai đoạn của đường ống bán hàng từ lúc tiếp nhận Yêu cầu ➔ Đánh giá Tiềm năng ➔ Báo giá ➔ Đàm phán ➔ Ký hợp đồng.
- Giúp lãnh đạo nhận diện chính xác "điểm nghẽn" (bottlenecks) - nơi các cơ hội thường xuyên bị rơi rụng nhiều nhất để kịp thời điều chỉnh kỹ năng của đội ngũ sales.

### 1.3. Báo Cáo Nguồn Khách Hàng Tiềm Năng (Lead Source Summary)
- Đánh giá hiệu quả sinh lời của từng kênh tiếp thị (Quảng cáo số, Website, Giới thiệu truyền miệng, Triển lãm hội chợ, Mạng xã hội).
- Giúp doanh nghiệp tối ưu hóa ngân sách tiếp thị vào những kênh mang lại tỷ lệ chuyển đổi cao nhất.

### 1.4. Báo Cáo Tỷ Lệ Chuyển Đổi (Conversion Summary)
- Theo dõi xuyên suốt tỷ lệ chuyển hóa từ một Yêu cầu sơ bộ thành một Đơn hàng/Hợp đồng thành công, đo lường năng lực chốt deal của từng nhân viên kinh doanh.

### 1.5. Báo Cáo Lý Do Thất Bại & Đóng Deal (Closing Reason Summary)
- Thống kê nguyên nhân các deal bị hủy hoặc thua đối thủ (ví dụ: Giá cao hơn đối thủ, Thiếu tính năng, Khách hàng dời ngân sách sang năm sau).
- Cung cấp dữ liệu quý giá cho bộ phận Phát triển Sản phẩm và Chính sách giá.

### 1.6. Báo Cáo Tổng Hợp Yêu Cầu & Cơ Hội (Requests & Deals Summary)
- Tổng hợp số lượng, trạng thái, cơ cấu giá trị và danh mục hàng hóa/dịch vụ của toàn bộ các giao dịch đang diễn ra trong hệ thống.

---

## 2. Phân Quyền Truy Cập Báo Cáo

- Mặc định, chỉ Ban Giám đốc công ty, Trưởng phòng kinh doanh và Quản trị viên hệ thống (Superuser) mới được phân quyền truy cập vào phân hệ Analytics.
- Mọi báo cáo đều kết hợp song song giữa bảng số liệu chi tiết và biểu đồ trực quan, hỗ trợ xuất dữ liệu ra file phục vụ các cuộc họp giao ban định kỳ.

---

## 3. Tích Hợp Đồng Bộ Thời Gian Thực

- Phân hệ Analytics tự động trích xuất và tính toán dữ liệu trực tiếp từ các phân hệ CRM, Tasks và Massmail. Mọi giao dịch hoặc thanh toán mới phát sinh đều được phản ánh ngay lập tức trên dashboard quản trị.
- Người dùng có thể tùy biến khoảng thời gian xem báo cáo (theo tháng, quý, năm hoặc khoảng ngày tùy chọn) phù hợp với chu kỳ tài chính của doanh nghiệp.
