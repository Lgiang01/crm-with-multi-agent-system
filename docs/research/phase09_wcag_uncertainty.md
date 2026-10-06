# Nghiên Cứu Giao Diện Tiếp Cận Toàn Diện & Chỉ Báo Độ Bất Định Không Dùng Màu (Phase 09: WCAG Uncertainty Indicators & Accessible Copilot UX)

> **Tài liệu tham chiếu chuẩn tắc (Canonical Technical Research Document)**  
> **Dự án:** Multi-AI Agent with CRM — Phase 09: Cited Sales Guidance  
> **Thành phần:** Accessible Frontend UX, WCAG 2.1 AA Compliance & Non-Color Uncertainty Cues  
> **Trạng thái:** Đặc tả Kỹ thuật Chuẩn mực (Target Engineering Specification)

---

## 1. Bối Cảnh & Tiêu Chuẩn Tiếp Cận WCAG 2.1 AA

Trong các ứng dụng trí tuệ nhân tạo bán hàng (Sales Copilot), thông tin về **Độ tin cậy** và **Tầng bất định** (Uncertainty Tiers: `LOW`, `MEDIUM`, `HIGH`, `UNKNOWN`) đóng vai trò quyết định giúp nhân viên bán hàng biết khi nào thông tin là chắc chắn để cam kết với khách hàng, và khi nào cần thận trọng xác minh lại.

Một lỗi thiết kế giao diện cực kỳ phổ biến trong các ứng dụng AI là:
- Chỉ sử dụng màu sắc (xanh lá = tốt, vàng = cảnh báo, đỏ = nguy hiểm) để biểu thị độ tin cậy.
- Không có nhãn văn bản tường minh đi kèm.
- Các cửa sổ trượt (Drawer / Modal) không bẫy tiêu điểm bàn phím (Focus Trap), làm mất phương hướng của người dùng khiếm thị hoặc người chỉ dùng bàn phím (Keyboard-only users).

Điều này vi phạm trực tiếp các tiêu chuẩn tiếp cận Web:
> **WCAG 2.1 Tiêu chí Thành công 1.4.1 (Use of Color - Level A):**  
> Màu sắc không được sử dụng làm phương tiện trực quan duy nhất để truyền tải thông tin, chỉ thị hành động, yêu cầu phản hồi hoặc phân biệt các phần tử thị giác.  
> **WCAG 2.1 Tiêu chí Thành công 2.1.1 (Keyboard - Level A) & 2.1.2 (No Keyboard Trap - Level A):**  
> Mọi chức năng của giao diện phải có thể vận hành hoàn toàn thông qua bàn phím mà không làm kẹt tiêu điểm.  
> **WCAG 2.1 Tiêu chí Thành công 4.1.3 (Status Messages - Level AA):**  
> Các thông báo trạng thái cập nhật động phải được trình đọc màn hình (Screen Reader) phát hiện mà không cần nhận tiêu điểm.

---

## 2. Hệ Thống Chỉ Báo Bất Định Đa Chiều (Multi-Sensory Uncertainty Indicator System)

Để đáp ứng 100% WCAG 2.1 SC 1.4.1, mỗi trạng thái bất định của AI Copilot bắt buộc phải kết hợp đồng thời **3 thành tố độc lập**:
1. **Biểu tượng SVG đặc trưng (Distinct Semantic Icon)**: Hình dáng khác nhau rõ rệt (Hình khiên tích v, Hình tam giác chấm than, Hình lục giác cảnh báo, Hình vòng tròn dấu hỏi).
2. **Nhãn Văn bản Rõ ràng (Explicit Text Label)**: Từ ngữ nghiệp vụ tường minh (ví dụ: *"Bảo chứng Cao"*, *"Cần Lưu ý Giả định"*, *"Rủi ro Chính sách"*, *"Không có Dữ liệu"*).
3. **Màu sắc Hỗ trợ (Supporting Color Palette)**: Màu sắc tuân thủ độ tương phản tối thiểu $4.5:1$ so với nền theo chuẩn WCAG AA.

```mermaid
flowchart TD
    subgraph TIERS["4 TẦNG BẤT ĐỊNH & THIẾT KẾ ĐA CHIỀU (NON-COLOR CUES)"]
        T1["🟢 LOW UNCERTAINTY\n- Icon: Khiên bảo vệ có tích xanh (Shield-Check SVG)\n- Nhãn Text: 'Bảo chứng Cao - 100% Trích dẫn Nguồn'\n- ARIA: aria-label='Độ tin cậy cao, thông tin có bảo chứng đầy đủ'"]
        T2["🟡 MEDIUM UNCERTAINTY\n- Icon: Tam giác cảnh báo bo góc (Alert-Triangle SVG)\n- Nhãn Text: 'Cần Lưu ý - Kèm 2 Giả định Nghiệp vụ'\n- ARIA: aria-label='Độ tin cậy trung bình, có kèm giả định cần kiểm tra'"]
        T3["🟠 HIGH UNCERTAINTY\n- Icon: Vòng tròn chấm than kép (Alert-Circle SVG)\n- Nhãn Text: 'Rủi ro Chính sách - Khuyến nghị Xác nhận Quản lý'\n- ARIA: aria-label='Độ bất định cao, khuyến nghị xác nhận với quản lý trước khi áp dụng'"]
        T4["⚪ UNKNOWN / NO-ANSWER\n- Icon: Khiên gạch chéo hoặc Dấu hỏi (Shield-Off SVG)\n- Nhãn Text: 'Chưa có Tri thức - Chuyển tiếp Chuyên viên'\n- ARIA: aria-label='Không tìm thấy dữ liệu chính sách, yêu cầu chuyển tiếp chuyên viên'"]
    end
```

---

## 3. Bảng Đặc Tả Thành Phần Trực Quan Theo Chuẩn WCAG 2.1 AA

| Tầng Bất Định (Tier) | Biểu tượng SVG (Shape) | Nhãn Hiển thị (Visible Text) | Màu sắc & Tỷ lệ Tương phản | Thuộc tính ARIA & Trình đọc màn hình |
| :--- | :--- | :--- | :--- | :--- |
| **LOW** | Khiên tích V (`shield-check`) | `Bảo chứng Đầy đủ` | Nền: `#ECFDF5`, Chữ: `#065F46` (Độ tương phản 7.2:1 $\ge$ 4.5:1) | `role="status"`<br>`aria-label="Câu trả lời có bảo chứng trích dẫn đầy đủ, độ bất định thấp"` |
| **MEDIUM** | Tam giác chấm than (`alert-triangle`) | `Kèm Giả định (Nên đối soát)` | Nền: `#FFFBEB`, Chữ: `#92400E` (Độ tương phản 5.8:1 $\ge$ 4.5:1) | `role="status"`<br>`aria-label="Câu trả lời có kèm giả định nghiệp vụ, cần xác nhận lại"` |
| **HIGH** | Lục giác cảnh báo (`alert-octagon`) | `Bất định Cao (Cần Quản lý duyệt)` | Nền: `#FFF7ED`, Chữ: `#9A3412` (Độ tương phản 6.1:1 $\ge$ 4.5:1) | `role="status"`<br>`aria-label="Cảnh báo: Độ bất định cao, cần người có thẩm quyền phê duyệt"` |
| **UNKNOWN** | Khiên gạch chéo (`shield-x`) | `Không tìm thấy Bằng chứng` | Nền: `#FEF2F2`, Chữ: `#991B1B` (Độ tương phản 7.5:1 $\ge$ 4.5:1) | `role="alert"`<br>`aria-label="Từ chối trả lời: Không có tài liệu bảo chứng, độ tin cậy bằng 0"` |

---

## 4. Đặc Tả Bàn Phím & Bẫy Tiêu Điểm Cho Safe Citation Drawer

Dựa trên tài liệu Context7 về WAI-ARIA Dialog (Modal/Drawer) Pattern (`/w3c/wai-aria-practices`):
Cửa sổ trượt xem chi tiết trích dẫn (Citation Inspector Drawer) phải tuân thủ nghiêm ngặt các quy tắc bàn phím:

```mermaid
stateDiagram-v2
    [*] --> ClosedState: Drawer đang đóng

    ClosedState --> OpenTrigger: Người dùng bấm Enter/Space vào nút Citation Chip
    
    state OpenTrigger {
        [*] --> SaveTriggerFocus: Lưu lại document.activeElement
        SaveTriggerFocus --> AddBackdrop: Mở Drawer & thêm Backdrop che mờ
        AddBackdrop --> FocusFirstDescendant: Chuyển tiêu điểm vào nút Đóng (Close Button) hoặc phần tử đầu tiên
    }

    OpenTrigger --> ActiveTrap: Drawer đang mở (role="dialog", aria-modal="true")

    state ActiveTrap {
        [*] --> KeyListening
        KeyListening --> TabPress: Bấm phím Tab
        TabPress --> PostSentinel: Đạt phần tử focusable cuối cùng -> Quay lại phần tử đầu tiên
        KeyListening --> ShiftTabPress: Bấm phím Shift + Tab
        ShiftTabPress --> PreSentinel: Đạt phần tử focusable đầu tiên -> Nhảy tới phần tử cuối cùng
        KeyListening --> EscapePress: Bấm phím Escape (ESC) -> Đóng Drawer
    }

    ActiveTrap --> CloseAction: Người dùng bấm ESC hoặc nút Đóng
    CloseAction --> RestoreFocus: Khôi phục tiêu điểm chính xác về nút Citation Chip ban đầu
    RestoreFocus --> ClosedState
```

### Thuộc tính HTML / ARIA Chuẩn tắc cho Citation Drawer:
```html
<!-- Container của Safe Citation Drawer -->
<div 
    id="citation-inspector-drawer" 
    class="citation-drawer" 
    role="dialog" 
    aria-modal="true" 
    aria-labelledby="citation-drawer-title" 
    aria-describedby="citation-drawer-description"
    tabindex="-1"
    hidden
>
    <!-- Sentinel node chặn thoát focus phía trước -->
    <div tabindex="0" class="focus-sentinel" aria-hidden="true" data-sentinel="start"></div>

    <div class="drawer-header">
        <h3 id="citation-drawer-title" class="drawer-title">
            <svg class="icon-shield-check" aria-hidden="true">...</svg>
            Chi Tiết Bằng Chứng Trích Dẫn: <span id="citation-source-id">cite_para_12</span>
        </h3>
        <button 
            type="button" 
            id="citation-drawer-close-btn" 
            class="btn-close" 
            aria-label="Đóng bảng trích dẫn (Phím tắt ESC)"
        >
            <span aria-hidden="true">&times;</span>
        </button>
    </div>

    <div id="citation-drawer-description" class="drawer-body">
        <div class="citation-meta-group">
            <span class="badge-source" aria-label="Nguồn dữ liệu: crm.product">crm.product</span>
            <span class="badge-hash" aria-label="Mã băm SHA-256 đã xác minh">Mã băm: SHA-256 Verified</span>
        </div>

        <div class="citation-snippet-box" role="region" aria-label="Đoạn trích dẫn an toàn">
            <p class="snippet-text">"Gói CloudCRM Enterprise hỗ trợ SLA phản hồi 15 phút 24/7..."</p>
        </div>
    </div>

    <!-- Sentinel node chặn thoát focus phía sau -->
    <div tabindex="0" class="focus-sentinel" aria-hidden="true" data-sentinel="end"></div>
</div>
```

---

## 5. Hiện Thực Hóa Javascript Bẫy Tiêu Điểm Chuẩn Tắc (Deterministic Focus Trap)

```javascript
/**
 * Quản lý Bẫy Tiêu Điểm Bàn Phím cho Citation Drawer theo chuẩn WAI-ARIA APG.
 */
class AccessibleCitationDrawer {
    constructor(drawerElementId, closeButtonId) {
        this.drawer = document.getElementById(drawerElementId);
        this.closeBtn = document.getElementById(closeButtonId);
        this.previouslyFocusedElement = null;
        this.focusableElementsSelector = 'button, [href], input, select, textarea, [tabindex]:not([tabindex="-1"])';

        this.handleKeyDown = this.handleKeyDown.bind(this);
        this.close = this.close.bind(this);
    }

    open(triggerElement) {
        this.previouslyFocusedElement = triggerElement || document.activeElement;
        this.drawer.removeAttribute('hidden');
        this.drawer.setAttribute('aria-hidden', 'false');

        // Bắt sự kiện bàn phím trên document
        document.addEventListener('keydown', this.handleKeyDown);

        // Chuyển tiêu điểm vào nút đóng đầu tiên
        if (this.closeBtn) {
            this.closeBtn.focus();
        }
    }

    close() {
        this.drawer.setAttribute('hidden', '');
        this.drawer.setAttribute('aria-hidden', 'true');
        document.removeEventListener('keydown', this.handleKeyDown);

        // Khôi phục tiêu điểm về nút ban đầu (WCAG 2.4.3)
        if (this.previouslyFocusedElement && typeof this.previouslyFocusedElement.focus === 'function') {
            this.previouslyFocusedElement.focus();
        }
    }

    handleKeyDown(event) {
        // 1. Phím ESC để đóng dialog
        if (event.key === 'Escape' || event.keyCode === 27) {
            event.preventDefault();
            this.close();
            return;
        }

        // 2. Phím TAB để duy trì bẫy tiêu điểm
        if (event.key === 'Tab' || event.keyCode === 9) {
            const focusables = Array.from(this.drawer.querySelectorAll(this.focusableElementsSelector))
                .filter(el => !el.hasAttribute('disabled') && el.offsetParent !== null);

            if (focusables.length === 0) {
                event.preventDefault();
                return;
            }

            const firstElement = focusables[0];
            const lastElement = focusables[focusables.length - 1];

            if (event.shiftKey) {
                // Shift + Tab: Nếu đang ở phần tử đầu, nhảy tới phần tử cuối
                if (document.activeElement === firstElement || document.activeElement === this.drawer) {
                    event.preventDefault();
                    lastElement.focus();
                }
            } else {
                // Tab: Nếu đang ở phần tử cuối, nhảy về phần tử đầu
                if (document.activeElement === lastElement) {
                    event.preventDefault();
                    firstElement.focus();
                }
            }
        }
    }
}
```

---

## 6. Bảng Đối Chiếu Hiện Trạng Codebase

| Khía cạnh Frontend | Hiện trạng Codebase Phase 01–08 | Kế hoạch Nâng cấp Phase 09 |
| :--- | :--- | :--- |
| **Copilot Drawer Markup** | [`templates/admin/includes/ai_copilot_drawer.html`](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/templates/admin/includes/ai_copilot_drawer.html) đang dùng badge cứng `88/100` với màu tím/xanh đơn điệu. | Nâng cấp toàn diện: bổ sung 4 bộ badge Non-Color cho 4 Uncertainty Tiers; thêm `aria-live="polite"` cho khung câu trả lời. |
| **Hỗ trợ Bàn phím & Focus** | Drawer chưa có script bẫy tiêu điểm (focus trap), bấm ESC không đóng được drawer. | Triển khai `AccessibleCitationDrawer` với đầy đủ ESC handler, Tab loop và phục hồi tiêu điểm về trigger button. |
| **8 Trạng thái UI Bắt buộc** | Giao diện hiện tại chỉ có 1 trạng thái hiển thị tĩnh. | Hiện thực hóa đầy đủ 8 trạng thái: `loading`, `empty`, `unavailable`, `forbidden`, `stale`, `degraded`, `success`, `error`. |
| **Kiểm thử Playwright** | Kiểm thử giao diện chủ yếu tập trung vào responsive và screenshot. | Viết Playwright accessibility assertions: kiểm tra `tabIndex`, nhãn `aria-label`, hành vi phím ESC và kiểm chứng độ tương phản CSS. |

---

## 7. Bảng Best Practices vs Anti-Patterns

| Tiêu chí | Best Practice (Chuẩn mực Phase 09) | Anti-Pattern (Lỗi cố hữu cần triệt tiêu) |
| :--- | :--- | :--- |
| **Phân biệt cấp độ bất định** | Kết hợp 3 yếu tố: Biểu tượng hình học khác biệt + Nhãn chữ rõ nghĩa + Màu sắc tương phản $\ge 4.5:1$. | Chỉ đổi màu chữ (đỏ/vàng/xanh) mà không có icon hay nhãn giải thích (người mù màu không thể phân biệt). |
| **Tương tác bàn phím (Drawer)** | Bẫy tiêu điểm hoàn toàn trong drawer; phím ESC đóng drawer và trả tiêu điểm về đúng nút kích hoạt. | Mở drawer nhưng tiêu điểm vẫn kẹt ở form bên dưới; bấm Tab làm tiêu điểm nhảy ra ngoài màn hình. |
| **Cập nhật nội dung động** | Đặt `aria-live="polite"` hoặc `role="status"` trên khung phản hồi để trình đọc màn hình đọc khi có kết quả. | Thay đổi nội dung DOM âm thầm bằng JavaScript mà không có thuộc tính thông báo cho người khiếm thị. |
| **Tính tương thích thiết bị** | Đảm bảo bất biến hình học: `overlap === 0`, `scrollWidth <= innerWidth` trên cả 3 kích thước: 375px, 768px, 1440px. | Giao diện bị tràn khung ngang (horizontal scrollbar) trên màn hình mobile do đặt chiều rộng drawer cố định theo px. |
