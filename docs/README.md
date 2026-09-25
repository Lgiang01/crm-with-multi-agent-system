# Thư Mục Tài Liệu crm-with-multi-agent-system

Thư mục này chứa toàn bộ tài nguyên tài liệu hướng dẫn kỹ thuật và vận hành cho dự án **[crm-with-multi-agent-system](https://github.com/NotJimmy97/crm-with-multi-agent-system)**.  
Dù bạn là người dùng mới cần hướng dẫn cài đặt hay nhà phát triển muốn đóng góp tính năng, thư mục này cung cấp đầy đủ thông tin chi tiết và tài liệu cần thiết.

---

## 📁 Cấu Trúc Thư Mục

- **/README/**:  
  Chứa bản dịch tiếng Anh của tài liệu tổng quan chính (`README-english.md`).
- **/pics/**:  
  Các tệp hình ảnh, sơ đồ và ảnh chụp màn hình minh họa tính năng hệ thống.
- **/site/**:  
  Mã nguồn tài liệu chính thức được xây dựng bằng **MkDocs** với chủ đề Material / ReadTheDocs.
- **`multi_agent_crm_upgrade_specification.md`**:  
  Tài liệu thiết kế kiến trúc kỹ thuật nâng cấp hệ thống Multi-Agent AI 9 Agent chuyên biệt (phiên bản 8.0).

---

## 📚 Danh Mục Tài Liệu Hướng Dẫn Kỹ Thuật

Các tài liệu chi tiết bằng tiếng Việt:

1. **`multi_agent_crm_upgrade_specification.md`**:  
   Đặc tả kiến trúc toàn diện 9 AI Agents, cơ chế Human Handoff, Staff Copilot, VoIP Telephony và Webhook Gateway đa kênh.
2. **`installation_and_configuration_guide.md`**:  
   Hướng dẫn chi tiết từng bước cài đặt và cấu hình hệ thống trên môi trường phát triển cục bộ và máy chủ sản xuất (Production).
3. **`django-crm_user_guide.md`**:  
   Cẩm nang người dùng toàn diện dành cho Quản trị viên (Admin), Ban Giám đốc, Nhân viên tiếp nhận (Operator) và Nhân viên Kinh doanh (Sales Rep).
4. **`crm_system_overview.md`**:  
   Tổng quan kiến trúc nền tảng CRM, các phân hệ cốt lõi và luồng dữ liệu nghiệp vụ.
5. **`crm_app_features.md`**:  
   Chi tiết các tính năng quản lý khách hàng, yêu cầu (Request), cơ hội bán hàng (Deal), thanh toán và vận chuyển.
6. **`django-crm_task_features.md`**:  
   Tính năng quản lý công việc phân cấp, dự án và phân quyền phòng ban.
7. **`django-crm_memo_features.md`**:  
   Quy trình xử lý Tờ trình nội bộ (Office Memo), phê duyệt và chuyển tiếp ý kiến.
8. **`django-crm_analytics_app_overview.md`**:  
   Hệ thống báo cáo quản trị, phễu bán hàng (Sales Funnel) và phân tích chuyển đổi doanh thu.
9. **`pull_request_template.md`**:  
   Mẫu chuẩn khi tạo yêu cầu kéo mã nguồn (Pull Request).

---

## 🛠️ Dành Cho Nhà Phát Triển Đóng Góp

Mọi đóng góp nhằm hoàn thiện tài liệu và hệ thống đều được chào đón!

### Xem Trước Tài Liệu Trực Tiếp (MkDocs Local Preview)

```bash
# Cài đặt thư viện mkdocs nếu chưa có
pip install -r docs/site/requirements.txt

# Khởi chạy máy chủ tài liệu cục bộ
mkdocs serve
```

Truy cập trình duyệt tại: `http://127.0.0.1:8000/`.

---

**Tác giả & Duy trì dự án:** [Jimmy](https://github.com/NotJimmy97) — Email: nhattunguyen97@gmail.com
