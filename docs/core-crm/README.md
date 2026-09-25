# 🏛️ Tài Liệu Phân Hệ CRM Nền Tảng (Core CRM Platform)

> **Phân loại trạng thái: AS-IS Documentation**  
> Thư mục này tập hợp toàn bộ tài liệu đặc tả, hướng dẫn vận hành và cẩm nang triển khai của **nền tảng CRM nguyên khối (Monolith Django-CRM)** hiện hữu. Đây là tầng dữ liệu và nghiệp vụ chân lý (*Business Truth*) mà Hệ sinh thái Multi-Agent AI vận hành xung quanh.

---

## 🗺️ Bản Đồ Tài Liệu CRM Nền Tảng

Hệ thống tài liệu được phân chia thành 3 nhóm chuyên biệt:

```text
docs/core-crm/
├── README.md                                 # Bản đồ điều hướng tài liệu CRM nền tảng (Tệp này)
├── crm_system_overview.md                    # Tổng quan nền tảng, cơ chế lọc, phân quyền & tìm kiếm
├── installation_and_configuration_guide.md   # Cẩm nang cài đặt chi tiết trên môi trường Linux/Production
├── django-crm_user_guide.md                  # Cẩm nang người dùng cuối toàn diện cho các vai trò
└── [Tài liệu phân hệ chuyên sâu]:
    ├── crm_app_features.md                   # Phân hệ CRM lõi (Requests, Leads, Deals, Payments, Shipments)
    ├── django-crm_task_features.md           # Phân hệ Công việc (Tasks, Subtasks, Projects, Phân cấp)
    ├── django-crm_memo_features.md           # Phân hệ Tờ trình nội bộ (Office Memos & Resolutions)
    └── django-crm_analytics_app_overview.md  # Phân hệ Báo cáo (Funnel, Doanh thu & Ảnh chụp định kỳ)
```

---

## 📚 Nhóm 1: Tổng Quan & Hướng Dẫn Vận Hành Hệ Thống

| Tài Liệu | Nội Dung Chính | Đối Tượng Phù Hợp |
|:---|:---|:---:|
| **[Tổng Quan Hệ Thống CRM](crm_system_overview.md)** | Bức tranh tổng thể về CRM: cơ chế phân quyền vai trò (RBAC), thanh lọc đa tầng bên phải, tìm kiếm định danh theo mã ID/Ticket, khung chat trao đổi nội bộ gắn liền Deal/Task. | Toàn bộ nhân sự & Quản trị viên |
| **[Hướng Dẫn Cài Đặt & Cấu Hình](installation_and_configuration_guide.md)** | Hướng dẫn triển khai môi trường máy chủ chuẩn Production: cài đặt dependencies, cấu hình PostgreSQL, NGINX Reverse Proxy, Gunicorn Daemon, và bảo mật hệ thống. | Quản trị viên Hệ thống / DevOps |
| **[Cẩm Nang Người Dùng Toàn Diện](django-crm_user_guide.md)** | Hướng dẫn thao tác thực hành từng bước trên giao diện Web: tạo yêu cầu, chuyển đổi cơ hội, phân công công việc, xuất dữ liệu và đổi mật khẩu. | Nhân viên Kinh doanh & Điều phối viên |

---

## ⚙️ Nhóm 2: Chi Tiết Các Phân Hệ Nghiệp Vụ Cốt Lõi

Dưới đây là các tài liệu mô tả chi tiết từng Django App nền tảng trong mã nguồn:

### 1. [Phân Hệ CRM Lõi (crm_app_features.md)](crm_app_features.md)
* **Ứng dụng Django**: `crm/`
* **Đối tượng nghiệp vụ**: `Request`, `Lead`, `Contact`, `Company`, `Deal`, `Product`, `Payment`, `Shipment`.
* **Năng lực cốt lõi**:
  - Tiếp nhận Yêu cầu thương mại tự động từ Web form / Email; bộ lọc loại trừ tên miền email miễn phí.
  - Vòng đời Cơ hội bán hàng (Deals): di chuyển qua các giai đoạn, quản lý lý do đóng deal (Won/Lost).
  - Quản lý Báo giá, Đa tiền tệ với tỷ giá tự động và kiểm soát các đợt thanh toán (Payments).
  - Lệnh đóng gói và giao hàng (Shipments).

### 2. [Phân Hệ Quản Lý Công Việc (django-crm_task_features.md)](django-crm_task_features.md)
* **Ứng dụng Django**: `tasks/`
* **Đối tượng nghiệp vụ**: `Task`, `Project`, `TaskStage`.
* **Năng lực cốt lõi**:
  - Quản lý công việc đa cấp: Nhiệm vụ chính và danh sách công việc con (Subtasks).
  - Ràng buộc đóng việc: Công việc con đang hoạt động sẽ chặn đóng công việc cha; hoàn thành toàn bộ công việc con có thể tự động đóng công việc cha.
  - Phân quyền theo người chịu trách nhiệm, người phối hợp và dự án liên kết.

### 3. [Phân Hệ Tờ Trình & Nghị Quyết Nội Bộ (django-crm_memo_features.md)](django-crm_memo_features.md)
* **Ứng dụng Django**: `tasks/`
* **Đối tượng nghiệp vụ**: `Memo`, `Resolution`.
* **Năng lực cốt lõi**:
  - Quy trình Tờ trình điện tử (Office Memo): Nhân viên lập đề xuất ngân sách, chính sách hoặc kiến nghị.
  - Quy trình phê duyệt phân cấp: Cấp quản lý xem xét, ban hành Nghị quyết phê duyệt hoặc từ chối.
  - Lưu trữ lịch sử quyết định bất biến phục vụ công tác thanh tra và kiểm toán nội bộ.

### 4. [Phân Hệ Báo Cáo & Phân Tích Dữ Liệu (django-crm_analytics_app_overview.md)](django-crm_analytics_app_overview.md)
* **Ứng dụng Django**: `analytics/`
* **Đối tượng nghiệp vụ**: `RequestStat`, `DealStat`, `IncomeStat`, `SalesFunnel`, `ConversionStat`, `IncomeStatSnapshot`.
* **Năng lực cốt lõi**:
  - Báo cáo Phễu bán hàng (Sales Funnel) và phân tích tỷ lệ chuyển đổi qua từng giai đoạn.
  - Tổng quan thu nhập (Income Summary): Phân loại doanh thu theo xác suất (Đảm bảo, Xác suất cao, Xác suất thấp).
  - Cơ chế Chụp ảnh doanh thu định kỳ (Snapshots): Đóng băng dữ liệu doanh số tại thời điểm cuối tháng để so sánh tăng trưởng chu kỳ.

---

## 🔗 Liên Kết Đến Kiến Trúc Nâng Cấp Multi-Agent AI (TARGET)

Khi nghiên cứu kiến trúc hiện đại hóa AI của hệ thống, vui lòng tham khảo các tài liệu mục tiêu:

- 📋 **[Đặc Tả Nâng Cấp Tổng Thể Multi-Agent](../multi_agent_crm_upgrade_specification.md)**: Kiến trúc phân tầng Control Plane và LLM Sidecar.
- 🔄 **[Modules, Dataflows & Contracts](../modules_and_dataflows.md)**: Luồng chuyển dịch dữ liệu từ AS-IS sang TARGET.
- 👥 **[Personas & Acceptance Gates](../personas_and_use_cases.md)**: Ma trận 18 ca sử dụng và các cổng an toàn.
- 🤖 **[Bản Đồ 9 AI Agent Chuyên Biệt](../agents/README.md)**: Đặc tả chi tiết từng Agent từ Agent 0 đến Agent 8.
