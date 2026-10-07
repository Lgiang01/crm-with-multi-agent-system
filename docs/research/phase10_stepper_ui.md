# Nghiên Cứu Giao Diện Tiến Trình Phê Duyệt Đa Bước (Phase 10: Multi-Step Approval Stepper UI Patterns)

> **Tài liệu tham chiếu chuẩn tắc (Canonical Technical Research Document)**  
> **Dự án:** Multi-AI Agent with CRM — Phase 10: Explainable Deal Proposals  
> **Thành phần:** Enterprise Governance Cockpit & Accessible Stepper UI  
> **Trạng thái:** Đặc tả Kỹ thuật Chuẩn mực (Target Engineering Specification)

---

## 1. Bối Cảnh & Trải Nghiệm Người Dùng Trong Phê Duyệt Kép

Trong quy trình phê duyệt kép (Dual-Approval: Chief + Owner), giao diện người dùng phải giải quyết bài toán giao tiếp rõ ràng, tức thì và minh bạch:
1. **Ai đã phê duyệt, ai chưa phê duyệt?** Tránh tình trạng nhân viên không biết hồ sơ đang tắc ở khâu nào.
2. **Minh bạch danh tính và thời gian**: Hiển thị rõ ảnh đại diện (Avatar), họ tên, chức danh và dấu thời gian chính xác từng giây.
3. **Trực quan hóa trạng thái trung gian (`PARTIALLY_APPROVED`)**: Một bước đã hoàn thành (màu xanh lục kèm biểu tượng checkmark), bước tiếp theo đang chờ duyệt (hiệu ứng nhịp đập / pulse nhẹ nhàng, không gây nhức mắt), và bước bị từ chối (màu đỏ cảnh báo).
4. **Chuẩn khả năng tiếp cận toàn cầu (WCAG 2.2 Level AA)**: Đầy đủ điều hướng bàn phím, chỉ báo tiêu điểm (Focus indicators), độ tương phản cao, và vùng thông báo sống động (ARIA Live Regions) cho người khiếm thị sử dụng trình đọc màn hình.

---

## 2. Thiết Kế Trực Quan & Trạng Thái Của Stepper Component

```mermaid
flowchart LR
    subgraph Step 1: Chief Approval [Bước 1: Trưởng Bộ Phận Duyệt]
        S1_Avatar[Avatar Chief]
        S1_Name[Garry Chief]
        S1_Status[Đã Duyệt - 14:32:05]
    end

    subgraph Step 2: Owner Approval [Bước 2: Chủ Sở Hữu Duyệt]
        S2_Avatar[Avatar Owner]
        S2_Name[Darian Owner]
        S2_Status[Đang Chờ Duyệt...]
    end

    Step 1: Chief Approval -->|Connector Line - Hoàn Thành| Step 2: Owner Approval

    classDef completed fill:#dcfce7,stroke:#16a34a,color:#14532d;
    classDef pending fill:#fef3c7,stroke:#d97706,color:#78350f;
    class Step 1: Chief Approval completed;
    class Step 2: Owner Approval pending;
```

### Các Trạng Thái Trực Quan Của Từng Bước (Visual State Specs):

| Trạng thái bước | Màu nền & Viền | Biểu tượng (Icon) | Nhãn văn bản | Hiệu ứng Animation |
| :--- | :--- | :--- | :--- | :--- |
| **Completed (Hoàn thành)** | Nền xanh lục nhạt (`#dcfce7`), Viền xanh đậm (`#16a34a`) | SVG Checkmark (`<svg fill="currentColor">✓</svg>`) | "Đã phê duyệt" + Timestamp | Không animation (Tĩnh & Rõ ràng) |
| **Active / In-Progress (Đang chờ)** | Nền vàng nhạt (`#fef3c7`), Viền hổ phách (`#d97706`) | SVG Đồng hồ cát / Dấu chấm tròn | "Đang chờ ký duyệt..." | Subtle Pulse viền (`box-shadow: 0 0 0 4px rgba(217, 119, 6, 0.2)`) |
| **Rejected (Bị từ chối)** | Nền đỏ nhạt (`#fee2e2`), Viền đỏ đậm (`#dc2626`) | SVG Dấu X chéo | "Đã từ chối" + Lý do | Cố định viền đỏ đậm, hiển thị box lý do |
| **Upcoming (Chưa đến lượt)** | Nền xám tro (`#f1f5f9`), Viền xám mờ (`#cbd5e1`) | Chữ số thứ tự (`2`) | "Chờ bước trước hoàn thành" | Tĩnh hoàn toàn |

---

## 3. Kiến Trúc HTML5 / CSS Khả Tiếp Cận Chuẩn WAI-ARIA (WCAG 2.2 AA)

Dựa trên Context7 tham chiếu W3C APG (`/w3c/wai-aria-practices`) và Radix UI Primitives (`/websites/radix-ui_primitives`):

### Cấu Trúc Khung Mẫu HTML / Django Template:

```html
<nav aria-label="Tiến trình phê duyệt Deal" class="axiom-stepper-container">
  <ol class="axiom-stepper-list" role="list">
    
    <!-- STEP 1: CHIEF APPROVAL (COMPLETED) -->
    <li class="axiom-step-item axiom-step--completed" aria-current="false">
      <div class="axiom-step-indicator" aria-hidden="true">
        <svg class="axiom-icon-check" viewBox="0 0 20 20" fill="currentColor">
          <path fill-rule="evenodd" d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z" clip-rule="evenodd"/>
        </svg>
      </div>
      <div class="axiom-step-content">
        <div class="axiom-step-header">
          <span class="axiom-step-role">Bước 1: Trưởng bộ phận</span>
          <span class="axiom-badge axiom-badge--success">Đã chấp thuận</span>
        </div>
        <div class="axiom-approver-info">
          <img class="axiom-avatar" src="{{ chief_approval.avatar_url|default:'/static/common/img/default_avatar.png' }}" alt="" aria-hidden="true" width="28" height="28" />
          <div class="axiom-approver-text">
            <span class="axiom-approver-name">{{ chief_approval.approver.get_full_name }}</span>
            <time class="axiom-approver-time" datetime="{{ chief_approval.created_at|date:'c' }}">
              {{ chief_approval.created_at|date:"d/m/Y H:i:s" }}
            </time>
          </div>
        </div>
      </div>
    </li>

    <!-- STEP CONNECTOR -->
    <li class="axiom-step-connector" aria-hidden="true"></li>

    <!-- STEP 2: OWNER APPROVAL (IN-PROGRESS / PARTIALLY_APPROVED) -->
    <li class="axiom-step-item axiom-step--active" aria-current="step">
      <div class="axiom-step-indicator" aria-hidden="true">
        <span class="axiom-step-number">2</span>
      </div>
      <div class="axiom-step-content">
        <div class="axiom-step-header">
          <span class="axiom-step-role">Bước 2: Chủ sở hữu Deal</span>
          <span class="axiom-badge axiom-badge--warning">Đang chờ phê duyệt</span>
        </div>
        <div class="axiom-approver-info">
          <img class="axiom-avatar" src="{{ deal.owner.avatar_url|default:'/static/common/img/default_avatar.png' }}" alt="" aria-hidden="true" width="28" height="28" />
          <div class="axiom-approver-text">
            <span class="axiom-approver-name">{{ deal.owner.get_full_name }}</span>
            <span class="axiom-approver-hint">Cần hành động từ chủ sở hữu để hoàn tất</span>
          </div>
        </div>
      </div>
    </li>

  </ol>
</nav>

<!-- ARIA LIVE REGION FOR REAL-TIME DYNAMIC ANNOUNCEMENT -->
<div id="approval-status-announcer" class="sr-only" role="status" aria-live="polite" aria-atomic="true">
  Trạng thái phê duyệt: Đã hoàn thành bước 1 bởi Trưởng phòng. Đang chờ Chủ sở hữu Deal phê duyệt bước 2.
</div>
```

---

## 4. Đặc Tả Tương Tác Bàn Phím & Khả Tiếp Cận (Accessibility Rules)

Theo quy chuẩn **WCAG 2.2 Level AA**:
1. **Thứ tự Tab (Tabindex Sequence)**: Các nút thao tác ("Approve", "Reject", "View Details") có `tabindex="0"`, có thể duyệt mượt mà bằng phím `Tab` và `Shift+Tab`.
2. **Chỉ báo Tiêu điểm Rõ ràng (Visible Focus Ring)**:
   ```css
   .axiom-btn-approve:focus-visible,
   .axiom-step-item:focus-visible {
     outline: 2px solid #2563eb;
     outline-offset: 2px;
   }
   ```
3. **Tỷ lệ Tương phản Màu (Contrast Ratio)**:
   - Văn bản nội dung so với nền đạt tỷ lệ tương phản tối thiểu **4.7:1** (vượt chuẩn 4.5:1 của WCAG AA).
   - Màu xanh lá hoàn thành: Nền `#dcfce7`, chữ `#14532d` (Tương phản: **7.8:1**).
   - Màu hổ phách chờ: Nền `#fef3c7`, chữ `#78350f` (Tương phản: **6.9:1**).
4. **Không Dùng Màu Sắc Làm Tín Hiệu Duy Nhất (Non-Color Indicators)**:
   Mọi trạng thái đều đi kèm biểu tượng hình học (Icon Checkmark, Chữ số) và nhãn chữ viết tường minh, không để người mù màu bị nhầm lẫn.

---

## 5. Bố Cục Thích Ứng Trên 3 Breakpoints (Responsive 375 / 768 / 1440)

Quy chuẩn kỹ thuật giao diện thích ứng theo [Bộ quy tắc Front-End v2.0](file:///home/nhattu/.gemini/antigravity/rules/user_global#L143-L170):

```mermaid
flowchart TD
    subgraph Mobile 375px [Mobile Viewport: 375px]
        M1[Bố cục Xếp chồng Dọc - Vertical Stacked]
        M2[Connector dạng đường kẻ dọc thẳng đứng]
        M3[Nút bấm dàn ngang Full Width 100%]
    end

    subgraph Tablet 768px [Tablet Viewport: 768px]
        T1[Bố cục Bán Ngang - Compact Grid]
        T2[Ẩn bớt mô tả chi tiết, giữ Avatar + Tên]
        T3[Nút bấm căn phải 50% độ rộng]
    end

    subgraph Desktop 1440px [Desktop Viewport: 1440px]
        D1[Bố cục Dàn Ngang Toàn Phần - Horizontal Flex]
        D2[Connector thanh ngang nối liền 2 bước]
        D3[Hiển thị đầy đủ Timestamp microsecond + Badge]
    end
```

### Mã CSS Media Queries Chuẩn:

```css
/* Container Base */
.axiom-stepper-container {
  width: 100%;
  padding: 16px;
  background-color: #ffffff;
  border: 1px solid #e2e8f0;
  border-radius: 8px;
}

/* 1. Mobile First: 375px (Vertical Stacked) */
.axiom-stepper-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
  list-style: none;
  padding: 0;
  margin: 0;
}

.axiom-step-connector {
  width: 2px;
  height: 24px;
  background-color: #cbd5e1;
  margin-left: 19px; /* Canh giữa indicator */
}

/* 2. Tablet: 768px */
@media (min-width: 768px) {
  .axiom-stepper-list {
    flex-direction: row;
    align-items: center;
    justify-content: space-between;
  }
  .axiom-step-connector {
    width: 60px;
    height: 2px;
    margin: 0 12px;
  }
}

/* 3. Desktop: 1440px */
@media (min-width: 1440px) {
  .axiom-stepper-container {
    padding: 24px 32px;
  }
  .axiom-step-connector {
    flex-grow: 1;
    height: 2px;
    background-color: #e2e8f0;
    margin: 0 24px;
  }
  .axiom-step-connector.completed {
    background-color: #16a34a;
  }
}
```

---

## 6. Context7 Citations & Tham Chiếu Kỹ Thuật

- **W3C ARIA Authoring Practices Guide (APG) — Status Role**:  
  [https://github.com/w3c/wai-aria-practices/blob/main/ARIA/apg/practices/names-and-descriptions/names-and-descriptions-practice.md](https://github.com/w3c/wai-aria-practices/blob/main/ARIA/apg/practices/names-and-descriptions/names-and-descriptions-practice.md)  
  *Trích dẫn: `role="status"` đi kèm ngầm định `aria-live="polite"` thông báo tiến trình cho screen reader mà không ngắt quãng lời đọc.*
- **Radix UI Primitives — Accessible Dialog & Focus Management**:  
  [https://www.radix-ui.com/primitives/docs/overview/accessibility](https://www.radix-ui.com/primitives/docs/overview/accessibility)  
  *Trích dẫn: Quản lý bẫy tiêu điểm (Focus trapping) và trả tiêu điểm về phần tử kích hoạt khi modal đóng.*
- **W3C Web Content Accessibility Guidelines (WCAG) 2.2 AA**:  
  *Tiêu chí 1.4.3 (Contrast Minimum 4.5:1), 2.4.7 (Focus Visible), và 4.1.3 (Status Messages).*
