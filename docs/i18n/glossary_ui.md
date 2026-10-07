# Từ Điển Giao Diện & Tương Tác Người Dùng (UI & Interaction Glossary EN → VI)
## *Quy chuẩn phần tử điều khiển, bố cục, trợ năng (A11y) và phản hồi giao diện*

---

## 🎨 1. Các Nút Thao Tác & Điều Hướng (Action Controls & Navigation)

| Thuật ngữ gốc | Tiếng Việt chuẩn | Giải nghĩa vị trí | Mẫu câu ví dụ |
|---------------|------------------|-------------------|---------------|
| **Approve** | **Phê duyệt** | Nút quyết định chấp thuận đề xuất. | *Approve Proposal*: Phê duyệt đề xuất |
| **Reject** | **Từ chối** | Nút quyết định bác bỏ đề xuất. | *Reject Proposal*: Từ chối đề xuất |
| **Reconcile** | **Đối soát xử lý** | Nút can thiệp xử lý trạng thái ngoại lệ. | *Confirm Evidence & Reconcile*: Xác nhận bằng chứng & Đối soát |
| **Save** | **Lưu** | Nút ghi lại thay đổi trên form. | *Save and continue editing*: Lưu và tiếp tục chỉnh sửa |
| **Cancel** | **Hủy bỏ** | Nút hủy thao tác hiện tại và đóng form. | *Cancel action*: Hủy thao tác |
| **Submit** | **Gửi** | Nút gửi biểu mẫu lên máy chủ xử lý. | *Submit for review*: Gửi để xem xét |
| **Apply Filter** | **Áp dụng bộ lọc** | Nút thực thi lọc dữ liệu theo điều kiện. | *Apply Filter*: Áp dụng bộ lọc |
| **Reset** | **Đặt lại / Khôi phục** | Đưa bộ lọc hoặc form về mặc định. | *Reset filters*: Đặt lại bộ lọc |
| **Back to Queue** | **Quay lại hàng đợi** | Nút điều hướng trở về danh sách trước. | *← Back to Proposal Queue*: ← Quay lại hàng đợi đề xuất |
| **Close** | **Đóng** | Nút đóng modal, popup hoặc ngăn kéo. | *Close modal*: Đóng hộp thoại |
| **Download / Export** | **Tải về / Xuất dữ liệu** | Trích xuất file ra máy tính cá nhân. | *Download CSV report*: Tải về báo cáo CSV |
| **Upload / Import** | **Tải lên / Nhập dữ liệu** | Đẩy tệp tin lên hệ thống. | *Import contacts*: Nhập danh bạ liên hệ |

---

## 📐 2. Bố Cục & Khung Hiển Thị (Layout & Viewport Containers)

| Thuật ngữ gốc | Tiếng Việt chuẩn | Giải nghĩa vị trí | Mẫu câu ví dụ |
|---------------|------------------|-------------------|---------------|
| **Workspace** | **Không gian làm việc** | Giao diện tổng hợp tác nghiệp tập trung. | *Operator Workspace*: Không gian làm việc trực ban |
| **Cockpit** | **Khoang điều khiển** | Bảng điều hành đa chỉ số cho nghiệp vụ phức tạp. | *Governance Cockpit*: Khoang điều khiển quản trị |
| **Drawer** | **Ngăn kéo trượt** | Khung panel trượt ra từ lề phải màn hình. | *AI Copilot Drawer*: Ngăn kéo trợ lý AI |
| **Modal / Dialog** | **Hộp thoại nổi** | Cửa sổ pop-up đè lên nền có lớp phủ mờ. | *AI Proposals Modal*: Hộp thoại đề xuất AI |
| **Card** | **Thẻ thông tin** | Khối giao diện chứa nội dung liên quan. | *Proposal Summary Card*: Thẻ tóm tắt đề xuất |
| **Tabs / Tablist** | **Thẻ tab / Danh sách tab** | Thanh chuyển đổi giữa các nhóm nội dung. | *Preset Filter Tabs*: Các tab lọc sẵn |
| **Stepper** | **Tiến trình từng bước** | Dãy hiển thị các bước tuần tự trong quy trình. | *Approval Stepper*: Tiến trình phê duyệt |
| **Diff Viewer** | **Khung so sánh biến động** | Bảng đối chiếu 2 cột dữ liệu Hiện tại vs Đề xuất. | *Visual Diff Viewer*: Khung so sánh biến động trực quan |
| **Breadcrumbs** | **Đường dẫn điều hướng** | Thanh hiển thị cấu trúc phân cấp thư mục/trang. | *Breadcrumb navigation*: Đường dẫn điều hướng |
| **Sidebar** | **Thanh điều hướng bên** | Menu điều hướng dạng cột dọc cạnh trái. | *Nav Sidebar*: Thanh điều hướng bên |

---

## ♿ 3. Trợ Năng & Nhãn ARIA (Accessibility & ARIA Labels)

| Thuật ngữ gốc | Tiếng Việt chuẩn | Quy chuẩn ARIA / WCAG |
|---------------|------------------|------------------------|
| **Skip to content** | **Chuyển đến nội dung chính** | `class="gov-skip-link"` cho người dùng phím Tab. |
| **Close Copilot drawer** | **Đóng ngăn trợ lý AI Copilot** | `aria-label="Đóng ngăn trợ lý AI Copilot"` |
| **Live region** | **Vùng thông báo động** | `aria-live="polite"` thông báo cập nhật cho bộ đọc màn hình. |
| **Required field** | **Trường bắt buộc** | `aria-required="true"` |
| **Invalid field** | **Dữ liệu không hợp lệ** | `aria-invalid="true"` |
| **Selected** | **Đã chọn** | `aria-selected="true"` |
| **Expanded / Collapsed** | **Đang mở rộng / Đang thu gọn** | `aria-expanded="true/false"` |
| **Alert status** | **Trạng thái cảnh báo** | `role="alert"` |

---

## 📱 4. Bố Cục Thích Ứng (Responsive Matrix Breakpoints)

| Breakpoint | Tên gọi thiết bị | Hành vi hiển thị khi văn bản tiếng Việt dài ra (Text Expansion Handling) |
|------------|------------------|--------------------------------------------------------------------------|
| **375px** | Di động (Mobile Narrow) | Bố cục dạng cột đơn xếp chồng (`flex-direction: column`). Nút bấm full-width với chiều cao tối thiểu 44px (chuẩn chạm ngón tay). Text dài tự xuống dòng (`word-break: break-word`), không để tràn khung ngang (`scrollWidth <= innerWidth`). |
| **768px** | Máy tính bảng (Tablet) | Bố cục chia 2 cột (`grid-template-columns: 1fr 1fr`). Các thẻ tab chuyển sang cuộn ngang mượt mà (`overflow-x: auto`). Bảng dữ liệu co giãn tỉ lệ hợp lý. |
| **1440px** | Máy tính bàn (Desktop) | Khoang tác nghiệp đa cột (`2fr 1fr`). Hiển thị song song bảng so sánh dữ liệu và dòng thời gian kiểm toán mà không bị overlap. |
