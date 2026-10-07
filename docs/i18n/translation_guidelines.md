# Hướng Dẫn Phong Cách Biên Dịch Tiếng Việt (Vietnamese Translation Style Guide)
## *Quy chuẩn văn phong, ngữ pháp, định dạng và bảo toàn bố cục cho Multi-Agent CRM*

---

## 🎯 1. Giọng Văn & Phong Cách (Tone & Voice)
- **Chuyên nghiệp, chuẩn mực & tin cậy (Professional & Authoritative)**: Hệ thống là nền tảng quản trị doanh nghiệp và giám sát AI (Enterprise Control Plane). Ngôn ngữ sử dụng phải trang trọng, khúc chiết, chuẩn mực tiếng Việt hiện đại.
- **Tôn trọng & Lịch sự (Polite & Clear)**: Trong các thông báo lỗi và cảnh báo, dùng từ ngữ rõ ràng, tránh đổ lỗi cho người dùng. Dùng *"Vui lòng kiểm tra..."*, *"Bạn không có quyền truy cập..."*.
- **Tự nhiên, không dịch từ-nối-từ (Natural Flow vs Word-by-Word)**: Tránh cấu trúc dịch thô của tiếng Anh. Ví dụ: *"Are you sure you want to delete this deal?"* ➔ *"Bạn có chắc chắn muốn xóa thương vụ này không?"* (không dịch *"Bạn có chắc bạn muốn xóa thương vụ này?"*).

---

## 📐 2. Quy Chuẩn Định Dạng Số Liệu & Thời Gian (Formatting Standards)

### A. Ngày & Giờ (Date & Time)
- Tiêu chuẩn Việt Nam bắt buộc là ngày trước tháng sau: `dd/mm/yyyy`.
- Ví dụ: `07/10/2026`.
- Định dạng giờ: Dùng hệ 24 giờ `HH:mm`. Ví dụ: `14:30`.
- Thời gian kết hợp: `07/10/2026 14:30`.

### B. Tiền Tệ (Currency)
- Đối với Việt Nam Đồng (VND): Sử dụng dấu chấm `.` làm dấu phân cách hàng nghìn, khoảng trắng và ký hiệu `₫` ở cuối:
  - Chuẩn: `1.000.000 ₫` hoặc `25.500.000 ₫`.
- Đối với Đô la Mỹ (USD) hoặc ngoại tệ khác: Giữ định dạng quốc tế:
  - Chuẩn: `$1,000.00` hoặc `1,000.00 USD`.

### C. Số Thập Phân & Tỷ Lệ Phần Trăm (Numbers & Percentages)
- Tỷ lệ phần trăm: Viết liền không có khoảng trắng: `85%`, `100%`.
- Số lượng: Dùng dấu chấm phân cách hàng nghìn trong tiếng Việt: `1.234 sản phẩm`.

---

## 👥 3. Xử Lý Số Ít & Số Nhiều (Pluralization Handling)
- Tiếng Việt không có hình thái biến đổi đuôi từ số nhiều như tiếng Anh (`deal` vs `deals`, `task` vs `tasks`).
- Cách xử lý:
  - Khi đếm số lượng: Dùng cấu trúc `[Số lượng] + [Danh từ]`: `5 thương vụ`, `12 công việc`, `3 đề xuất`.
  - Khi chỉ tập hợp chung: Thêm từ *"các"* hoặc *"danh sách"*:
    - `Deals` ➔ `Danh sách thương vụ` hoặc `Các thương vụ`.
    - `Proposals` ➔ `Các đề xuất hành động`.
    - `Tasks` ➔ `Các công việc`.

---

## 🚫 4. Kiểm Soát Độ Dãn Dòng Giao Diện (Text Expansion ≤ 30%)
- Tiếng Việt thường dài hơn tiếng Anh khoảng 15% - 30% về số ký tự.
- **Quy tắc bảo vệ bố cục**:
  - Đối với nút bấm và thẻ tab: Chọn từ ngắn gọn, dứt khoát:
    - *Apply Filter* ➔ *Lọc* hoặc *Áp dụng*.
    - *Reset* ➔ *Đặt lại*.
    - *Back* ➔ *Quay lại*.
    - *Approve* ➔ *Phê duyệt*.
    - *Reject* ➔ *Từ chối*.
  - Tuyệt đối không để text tràn ra ngoài container gây xuất hiện thanh cuộn ngang trang (`scrollWidth > innerWidth`).
  - Sử dụng CSS `word-break: break-word` hoặc `hyphens: auto` trên các cột bảng dữ liệu hẹp.

---

## 🔍 5. Checklist Kiểm Thử Chất Lượng Bản Dịch (Localization QA Checklist)
Trước khi nghiệm thu bất kỳ tệp tin nào, Subagent phải tự kiểm tra 10 câu hỏi:
1. Bản dịch có tuân thủ 100% bảng thuật ngữ `glossary.md` không?
2. Có từ nào bị dịch máy móc (literal translation) ngô nghê không?
3. Các tên riêng kỹ thuật (`GraphRAG`, `Sidecar`, `Copilot`, `Agent 0-4`) đã được giữ nguyên chưa?
4. Các biến template Django `{{ variable }}` và thẻ `{% tag %}` có được giữ nguyên vẹn không?
5. Các thuộc tính trợ năng `aria-label`, `title`, `placeholder` đã được dịch đầy đủ chưa?
6. Bố cục có bị vỡ ở viewport điện thoại `375px` không?
7. Bố cục có bị vỡ ở viewport tablet `768px` không?
8. Bố cục có bị vỡ ở viewport desktop `1440px` không?
9. Console của trình duyệt có bị phát sinh lỗi JavaScript nào mới không?
10. Định dạng ngày tháng, tiền tệ có đúng chuẩn Việt Nam không?
