# Đặc Tả Giao Diện UX/UI Cho Trợ Lý AI (AI UX Guidelines)

> **LƯU Ý**: Tài liệu phụ trợ. Xin vui lòng tham khảo bản quy hoạch tổng thể mới nhất tại [../roadmap/ai_adoption_roadmap.md](../roadmap/ai_adoption_roadmap.md) bao gồm lộ trình 4 giai đoạn, kiến trúc 4 trụ cột và checklist chuẩn hóa.

Tài liệu này định nghĩa nguyên tắc thiết kế và chuẩn mực component cho Frontend (Next.js/React) khi tương tác với các AI Agent của CRM. Mục tiêu tối thượng là xây dựng lòng tin (trust), minh bạch (transparency) và an toàn (safety) cho người dùng cuối.

---

## 1. Nguyên Tắc Thiết Kế Trải Nghiệm AI (AI UX Principles)

1. **Hiển Thị Suy Nghĩ Tường Minh (Visible Thought Trace)**: LLM là một cỗ máy phi tuyến. Trải nghiệm người dùng phải thể hiện được sự "suy nghĩ" (Thinking) và các bước "hành động" (Action/Tool usage) của LLM để người dùng an tâm.
2. **Quyền Kiểm Soát Của Con Người (Human-in-the-Loop)**: AI không có quyền bí mật thay đổi dữ liệu (Shadow mutations). Mọi thay đổi dữ liệu rủi ro cao phải hiển thị dạng Diff trực quan để người dùng nhấn nút Phê duyệt.
3. **Cấm Tự Động Thử Lại Mù Quáng (Fail-Closed)**: Nếu có lỗi hệ thống hoặc timeout, ứng dụng không được giả vờ mọi thứ ổn và quay vòng tròn mãi mãi. Hiển thị thông báo trạng thái rõ ràng để người dùng biết cần can thiệp.
4. **Kiểm Chứng Độc Lập (Provenance/Citation)**: Các thông tin/bản ghi CRM do AI lấy ra phải luôn có hyperlink trỏ trực tiếp đến trang chi tiết bản ghi thật trong hệ thống, cấm sinh dữ liệu dạng text chết.

---

## 2. Đặc Tả Component Cốt Lõi

### 2.1. Khung Trò Chuyện (Chat Panel)

Khung chat (có thể dạng Drawer bên phải hoặc Sidebar) chứa toàn bộ lịch sử giao tiếp (AgentSession).

- **Input Area**: 
  - Gửi tin nhắn bằng `Enter`. Xuống dòng bằng `Shift + Enter`.
  - Giữ lại (persist) bản nháp (draft) trong `localStorage` hoặc `sessionStorage` đề phòng trang reload giữa chừng.
- **Scroll Behavior**:
  - Tự động cuộn xuống dưới cùng khi có tin nhắn mới hoặc stream token mới.
  - Ngừng tự động cuộn nếu người dùng chủ động cuộn lên đọc lịch sử (Sticky Scroll).

### 2.2. Trạng Thái Hoạt Động (Status Indicators)

Mỗi "Run" (yêu cầu của người dùng) phải có huy hiệu (Badge) biểu thị trạng thái theo thời gian thực (Polling/SSE):

1. **Thinking (Đang Suy Nghĩ)**: Hiển thị icon pulse hoặc shimmer nhẹ. (LLM đang sinh văn bản).
2. **Executing (Đang Hành Động)**: Icon spinner. (LLM đang gọi tool lấy thông tin).
3. **Proposing (Chờ Duyệt)**: Icon cảnh báo/chuông màu cam. (LLM đang yêu cầu Human-in-the-loop).
4. **Error/Needs Attention (Lỗi)**: Icon chấm than đỏ. Nút "Liên hệ hỗ trợ".
5. **Completed (Hoàn Tất)**: Icon check xanh lá.

### 2.3. Bảng Hiển Thị Luồng Suy Nghĩ (Thought Trace Stream)

- Tách biệt hoàn toàn giữa `Thought` (Quá trình nghĩ của AI) và `Answer` (Câu trả lời cuối cùng).
- **Trình bày**: 
  - `Thought` nên được đưa vào một component Accordion (Collapsible) có thể thu gọn lại (mặc định mở lúc đang stream, tự động thu gọn khi `Run` hoàn tất).
  - Sử dụng phông chữ monospaced kích thước nhỏ hơn một chút cho các Thought/Tool calls để phân biệt với ngôn ngữ tự nhiên.

### 2.4. Khung Phê Duyệt Hành Động (Action Approval Modal)

Khi Agent đề xuất thay đổi dữ liệu (VD: cập nhật trạng thái Deal), Frontend phải bắt event `WAITING_APPROVAL` và hiển thị Modal Phê duyệt.

**Yêu cầu Modal**:
- Hiển thị thông tin thay đổi theo dạng **DIFF (Cũ -> Mới)** (vd: `Trạng thái: LEAD ➔ WON`).
- Nút **Approve (Phê Duyệt)**: Kích hoạt gọi API `/resume` với trạng thái APPROVED. Màu sắc nút nhấn mạnh (Primary).
- Nút **Reject (Từ Chối)**: Đi kèm với một Text input nhỏ (optional) để người dùng feedback (vd: "Sai, giá trị deal phải là 500"). Kích hoạt gọi API `/resume` với trạng thái REJECTED.
- Ngăn chặn (Focus Trap): Khi hiển thị Modal, người dùng không thể vô tình thao tác trên nền sau của ứng dụng.

### 2.5. Khung Lịch Sử (History Panel)

Danh sách các Run trước đây của Agent trong phiên. Người dùng có thể click vào bất kỳ Run nào để xem toàn bộ luồng suy nghĩ, các tool đã gọi, và dữ liệu JSON trả về. Đây là **bằng chứng Audit** để giải quyết tranh chấp (vd: "Tại sao deal này lại chốt vào lúc 2h sáng?").

---

## 3. Khả Năng Truy Cập (Accessibility - a11y)

Hệ thống UI AI Agent phải tuân thủ nghiêm ngặt các quy tắc WCAG AA:

1. **Screen Readers**: Các stream nội dung cập nhật liên tục phải bọc trong ARIA live region (`aria-live="polite"`).
2. **Contrast Ratio**: Đảm bảo độ tương phản đủ cho text (tối thiểu 4.5:1). Các màu sắc báo lỗi/cảnh báo không được chỉ dùng mỗi màu để biểu diễn ý nghĩa, phải kèm theo icon.
3. **Touch Targets**: Các nút bấm, icon thao tác (Copy, Edit, Regenerate) phải có kích thước tối thiểu 44px * 44px trên mobile.
4. **Keyboard Navigation**: Mọi chức năng (Duyệt, Hủy, Thu gọn thought, Click hyperlink) đều phải hoạt động mượt mà bằng phím Tab và Enter/Space.
