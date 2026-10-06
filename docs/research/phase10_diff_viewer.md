# Nghiên Cứu Giao Diện So Sánh Biến Động Dữ Liệu (Phase 10: Visual Diff Viewer for Stage Transitions)

> **Tài liệu tham chiếu chuẩn tắc (Canonical Technical Research Document)**  
> **Dự án:** Multi-AI Agent with CRM — Phase 10: Explainable Deal Proposals  
> **Thành phần:** Governance Cockpit Visual Diff & Accessible Audit Views  
> **Trạng thái:** Đặc tả Kỹ thuật Chuẩn mực (Target Engineering Specification)

---

## 1. Bối Cảnh & Mục Tiêu Của Visual Diff Viewer

Khi AI Agent đề xuất chuyển giai đoạn của Deal (ví dụ từ giai đoạn "Báo giá" sang "Thành công có điều kiện" hoặc "Thắng bán hàng"), người phê duyệt (Trưởng phòng và Chủ sở hữu) cần nhìn thấy chính xác:
1. **Dữ liệu hiện tại trong DB là gì (Before / Current State)?**
2. **Dữ liệu đề xuất thay đổi là gì (Proposed State)?**
3. **Ý nghĩa rủi ro của bước chuyển đổi là gì (Stage Classification Badge)?**
4. **Các trường nhạy cảm hoặc bị biên tập (Redacted Fields) có được bảo vệ không?**

Nếu chỉ hiển thị một chuỗi JSON thô hoặc bảng văn bản tĩnh, người phê duyệt rất dễ bỏ sót các trường bị sửa đổi nghiêm trọng (như đổi số tiền `amount`, đổi người thụ hưởng, đổi ngày đóng). Visual Diff Viewer cung cấp một giao diện so sánh trực quan, có tính tương phản cao và hỗ trợ đầy đủ các tiêu chuẩn trợ năng.

---

## 2. Bố Cục Hai Cột So Sánh (Two-Column Side-by-Side vs Stacked)

```mermaid
flowchart TD
    subgraph Desktop 1440px / Tablet 768px [Bố Cục Hai Cột Song Song - Side-by-Side]
        D_Left[Cột Hiện Tại: BEFORE / CURRENT<br/>Nền Xám Nhạt - Read-only DB State]
        D_Center[Mũi Tên Chuyển Dịch: ➔]
        D_Right[Cột Đề Xuất: PROPOSED MUTATION<br/>Nền Trắng/Highlight - Agent Payload]
    end

    subgraph Mobile 375px [Bố Cục Xếp Chồng - Vertically Stacked]
        M_Top[Hàng 1: Trạng Thái Hiện Tại<br/>Thẻ nhỏ gọn kèm nhãn 'Trước']
        M_Bottom[Hàng 2: Trạng Thái Đề Xuất<br/>Thẻ nổi bật kèm nhãn 'Đề xuất mới']
    end
```

### Quy Chuẩn Hiển Thị Các Trường Thay Đổi (Field Diff Classification):

| Loại thay đổi | Trạng thái kỹ thuật | Màu sắc trực quan | Biểu tượng ngữ nghĩa | Thẻ HTML Semantic |
| :--- | :--- | :--- | :--- | :--- |
| **MODIFIED (Sửa đổi)** | Giá trị cũ $\neq$ Giá trị mới | Nền vàng hổ phách nhạt (`#fef3c7`), Viền `#f59e0b` | Dấu bút chì / Mũi tên cong | `<del>` cho giá trị cũ, `<ins>` cho giá trị mới |
| **ADDED (Thêm mới)** | Giá trị cũ là `None` | Nền xanh lục nhạt (`#dcfce7`), Viền `#10b981` | Dấu cộng `+` | `<ins class="diff-added">` |
| **REMOVED (Xóa bỏ)** | Giá trị mới là `None` | Nền đỏ nhạt (`#fee2e2`), Viền `#ef4444` | Dấu trừ `-` | `<del class="diff-removed">` |
| **REDACTED (Bảo mật)** | Bị ẩn bởi RedactionService | Nền tím nhạt (`#f3e8ff`), Viền `#8b5cf6` | Biểu tượng ổ khóa 🔒 | `<span class="diff-redacted">` ("ĐÃ BIÊN TẬP") |
| **UNCHANGED (Giữ nguyên)**| Giá trị hai bên bằng nhau | Nền xám trong suốt, Viền mờ | Không icon | `<span>` văn bản thường |

---

## 3. Hệ Thống Huy Hiệu Phân Loại Giai Đoạn (Stage Classification Badges)

Đỉnh đầu của bảng so sánh luôn gắn nổi bật huy hiệu phân loại thẩm quyền máy chủ (Server-Side Stage Classification Badge) để cảnh báo tức thì mức độ rủi ro:

```html
<!-- BADGE GIAI ĐOẠN THÀNH CÔNG TUYỆT ĐỐI -->
<div class="axiom-stage-badge axiom-badge--success" role="status">
  <svg class="w-4 h-4" fill="currentColor" viewBox="0 0 20 20">
    <path fill-rule="evenodd" d="M10 18a8 8 0 100-16 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z" clip-rule="evenodd"/>
  </svg>
  <span>GIAI ĐOẠN THÀNH CÔNG (SUCCESS STAGE) — RỦI RO CRITICAL (CẦN PHÊ DUYỆT KÉP)</span>
</div>

<!-- BADGE GIAI ĐOẠN THÀNH CÔNG CÓ ĐIỀU KIỆN -->
<div class="axiom-stage-badge axiom-badge--conditional" role="status">
  <svg class="w-4 h-4" fill="currentColor" viewBox="0 0 20 20">
    <path fill-rule="evenodd" d="M8.257 3.099c.765-1.36 2.722-1.36 3.486 0l5.58 9.92c.75 1.334-.213 2.98-1.742 2.98H4.42c-1.53 0-2.493-1.646-1.743-2.98l5.58-9.92zM11 13a1 1 0 11-2 0 1 1 0 012 0zm-1-8a1 1 0 00-1 1v3a1 1 0 002 0V6a1 1 0 00-1-1z" clip-rule="evenodd"/>
  </svg>
  <span>THÀNH CÔNG CÓ ĐIỀU KIỆN (CONDITIONAL SUCCESS) — RỦI RO CRITICAL (CẦN PHÊ DUYỆT KÉP)</span>
</div>

<!-- BADGE GIAI ĐOẠN THÔNG THƯỜNG -->
<div class="axiom-stage-badge axiom-badge--ordinary" role="status">
  <svg class="w-4 h-4" fill="currentColor" viewBox="0 0 20 20">
    <path fill-rule="evenodd" d="M18 10a8 8 0 11-16 0 8 8 0 0116 0zm-7-4a1 1 0 11-2 0 1 1 0 012 0zM9 9a1 1 0 000 2v3a1 1 0 001 1h1a1 1 0 100-2v-3a1 1 0 00-1-1H9z" clip-rule="evenodd"/>
  </svg>
  <span>GIAI ĐOẠN BÁN HÀNG THƯỜNG (ORDINARY STAGE) — RỦI RO MEDIUM/HIGH</span>
</div>
```

---

## 4. Cấu Trúc Khung Mẫu HTML / CSS Khả Tiếp Cận

Dựa trên Context7 tham chiếu W3C APG (`/w3c/wai-aria-practices`) và mẫu mã hiện có trong [`templates/admin/includes/ai_proposals_modal.html`](file:///home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/templates/admin/includes/ai_proposals_modal.html):

```html
<section class="axiom-diff-viewer" aria-labelledby="diff-heading-{{ proposal.id }}">
  <div class="axiom-diff-header">
    <h3 id="diff-heading-{{ proposal.id }}" class="axiom-diff-title">
      Biến động đề xuất cho Deal: <strong>{{ deal.name }}</strong> (Mã: {{ deal.ticket }})
    </h3>
  </div>

  <table class="axiom-diff-table" role="table" aria-label="Bảng so sánh chi tiết biến động Deal">
    <thead>
      <tr role="row">
        <th scope="col" class="axiom-col-field">Trường dữ liệu</th>
        <th scope="col" class="axiom-col-current">Giá trị hiện tại trong DB</th>
        <th scope="col" class="axiom-col-proposed">Giá trị đề xuất thay đổi</th>
      </tr>
    </thead>
    <tbody>
      
      <!-- ROW 1: STAGE TRANSITION (MODIFIED) -->
      <tr class="axiom-diff-row axiom-diff--modified" role="row">
        <th scope="row" class="axiom-cell-fieldname">
          Giai đoạn (Stage)
          <span class="axiom-pill axiom-pill--warning">SỬA ĐỔI</span>
        </th>
        <td class="axiom-cell-current">
          <del aria-label="Giá trị cũ: Báo giá">{{ current_stage.name }} (Thứ tự: {{ current_stage.index_number }})</del>
        </td>
        <td class="axiom-cell-proposed">
          <ins aria-label="Giá trị mới đề xuất: Ký hợp đồng">{{ proposed_stage.name }} (Thứ tự: {{ proposed_stage.index_number }})</ins>
        </td>
      </tr>

      <!-- ROW 2: WIN CLOSING DATE (ADDED) -->
      <tr class="axiom-diff-row axiom-diff--added" role="row">
        <th scope="row" class="axiom-cell-fieldname">
          Ngày chốt thắng (Win Closing Date)
          <span class="axiom-pill axiom-pill--success">THÊM MỚI</span>
        </th>
        <td class="axiom-cell-current">
          <span class="axiom-val-empty">Chưa có (None)</span>
        </td>
        <td class="axiom-cell-proposed">
          <ins aria-label="Được gán thời gian hiện tại">{{ current_time|date:"d/m/Y H:i:s" }}</ins>
        </td>
      </tr>

      <!-- ROW 3: AMOUNT (UNCHANGED) -->
      <tr class="axiom-diff-row axiom-diff--unchanged" role="row">
        <th scope="row" class="axiom-cell-fieldname">
          Số tiền (Amount)
        </th>
        <td class="axiom-cell-current">
          <span>{{ deal.amount|floatformat:2 }} {{ deal.currency.name }}</span>
        </td>
        <td class="axiom-cell-proposed">
          <span>{{ deal.amount|floatformat:2 }} {{ deal.currency.name }}</span>
        </td>
      </tr>

    </tbody>
  </table>
</section>
```

---

## 5. Đặc Tả Điều Hướng Bàn Phím & CSS Responsive

### Tương Tác Bàn Phím Chuẩn WCAG 2.2 AA:
1. Người dùng có thể nhấn `Tab` để di chuyển tiêu điểm vào bảng so sánh.
2. Dùng các phím mũi tên `Up / Down` để di chuyển qua các dòng so sánh (`role="row"`).
3. Hỗ trợ phím tắt `Alt + D` để mở rộng hoặc thu gọn các dòng dữ liệu không thay đổi (`UNCHANGED`), giúp tập trung vào các trường bị đột biến.
4. Screen Reader đọc rõ ngữ cảnh: "Trường Giai đoạn, sửa đổi, giá trị cũ là Báo giá, giá trị mới là Ký hợp đồng".

### CSS Bố Cục Thích Ứng (Responsive):

```css
.axiom-diff-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 14px;
}

.axiom-diff-table th,
.axiom-diff-table td {
  padding: 12px 16px;
  border-bottom: 1px solid #e2e8f0;
  text-align: left;
}

/* Highlight styling */
.axiom-diff--modified {
  background-color: #fffbeb;
}
.axiom-diff--modified del {
  color: #b45309;
  text-decoration: line-through;
  background-color: #fef3c7;
  padding: 2px 6px;
  border-radius: 4px;
}
.axiom-diff--modified ins {
  color: #15803d;
  text-decoration: none;
  font-weight: 600;
  background-color: #dcfce7;
  padding: 2px 6px;
  border-radius: 4px;
}

/* Mobile Stacked View: 375px */
@media (max-width: 640px) {
  .axiom-diff-table thead {
    display: none; /* Ẩn thead trên mobile */
  }
  .axiom-diff-table, 
  .axiom-diff-table tbody, 
  .axiom-diff-table tr, 
  .axiom-diff-table td, 
  .axiom-diff-table th {
    display: block;
    width: 100%;
  }
  .axiom-diff-row {
    margin-bottom: 16px;
    border: 1px solid #e2e8f0;
    border-radius: 8px;
    padding: 8px;
  }
  .axiom-cell-current::before {
    content: "Hiện tại: ";
    font-weight: 600;
    color: #64748b;
  }
  .axiom-cell-proposed::before {
    content: "Đề xuất: ";
    font-weight: 600;
    color: #1e293b;
  }
}
```

---

## 6. Context7 Citations & Tham Chiếu Kỹ Thuật

- **W3C WAI-ARIA Authoring Practices Guide (APG) — Table and Grid Pattern**:  
  [https://github.com/w3c/wai-aria-practices/blob/main/ARIA/apg/patterns/table/table-pattern.md](https://github.com/w3c/wai-aria-practices/blob/main/ARIA/apg/patterns/table/table-pattern.md)  
  *Trích dẫn: Bố cục bảng ngữ nghĩa `<table>` với `scope="col"` và `scope="row"` cung cấp cấu trúc rõ ràng cho trình đọc màn hình.*
- **HTML5 Specification — The `<del>` and `<ins>` Elements**:  
  [https://html.spec.whatwg.org/multipage/edits.html](https://html.spec.whatwg.org/multipage/edits.html)  
  *Trích dẫn: Thẻ chuẩn ngữ nghĩa mô tả nội dung văn bản bị xóa hoặc được thêm mới trong tài liệu.*
- **WCAG 2.2 Success Criterion 1.3.1 (Info and Relationships)** & **Criterion 1.4.1 (Use of Color)**:  
  *Đảm bảo thông tin và quan hệ cấu trúc không phụ thuộc đơn thuần vào hình ảnh trực quan hoặc màu sắc.*
