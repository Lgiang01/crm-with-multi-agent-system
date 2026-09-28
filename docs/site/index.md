# [<img src="img/django-crm_logo.png" alt="Ảnh chụp màn hình Django CRM" width="50px" align="center" style="float: center"/>](https://github.com/NotJimmy97/crm-with-multi-agent-system/){target="_blank"} Chào Mừng Đến Với Tài Liệu crm-with-multi-agent-system

**[crm-with-multi-agent-system](https://github.com/NotJimmy97/crm-with-multi-agent-system/){target="_blank"}** là ứng dụng Quản trị Quan hệ Khách hàng (CRM) mã nguồn mở với giao diện web hiện đại.  
Hệ thống CRM này được xây dựng trên nền tảng [Django Admin](https://docs.djangoproject.com/en/dev/ref/contrib/admin/){target="_blank"} vững chắc bằng ngôn ngữ lập trình [Python](https://www.python.org/){target="_blank"}. Kiến trúc Multi-Agent AI là lộ trình **TARGET**; xem [trạng thái bàn giao](ai-delivery-status.md) trước khi coi capability AI là đã triển khai.

[<img src="img/django-crm_deals_screenshot_2x1v2.png" alt="Ảnh chụp màn hình CRM Deals" align="center" style="float: center"/>](img/django-crm_deals_screenshot_2x1v2.png){target="_blank"}
<hr/>
<div align="center">
<a class="btn button" href="installation/">Cài đặt CRM</a>
<a class="btn button" href="introduction/">Cẩm nang người dùng</a>
</div><br>

Hệ thống cung cấp giải pháp CRM toàn diện và bao gồm các phân hệ ứng dụng cốt lõi sau:

- __CÔNG VIỆC (TASKS)__: Quản lý công việc phân cấp, dự án và quy trình tờ trình nội bộ (Memos).
- __CRM LÕI (CRM)__: Quản lý toàn diện yêu cầu thương mại (Requests), tiềm năng (Leads), người liên hệ, công ty, cơ hội bán hàng (Deals), sản phẩm, thanh toán.
- __PHÂN TÍCH (ANALYTICS)__: Phễu bán hàng (Sales Funnel), tổng quan thu nhập và 7 báo cáo kinh doanh chuyên sâu.
- __EMAIL TIẾP THỊ (MASS MAIL)__: Phân hệ gửi email marketing hàng loạt tự động với cơ chế kiểm soát hạn ngạch chống spam.

Phân hệ quản lý công việc sẵn sàng sử dụng ngay mà không đòi hỏi cấu hình phức tạp, cho phép từng cá nhân hoặc đội ngũ làm việc với các đối tượng:

- [Công việc (Tasks)](tasks_section.md#tasks) -> Công việc con (Subtasks)
- Dự án (Projects) -> Công việc -> Công việc con
- [Tờ trình (Memos)](tasks_section.md#memos) -> Dự án hoặc Công việc

Mỗi đối tượng trên đều được tích hợp sẵn:

- [<img src="icons/chat-left-text.svg" alt="Biểu tượng Chat" style="vertical-align: sub;" width="17" height="17"> Khung Chat nội bộ](tasks_section.md#chat-in-objects)
- <span style="vertical-align: baseline"><img src="icons/tags.svg" alt="Biểu tượng Tag" width="17" height="17"></span> Thẻ phân loại (Tags)
- <span style="vertical-align: baseline"><img src="icons/alarm.svg" alt="Biểu tượng Chuông" width="17" height="17"></span> Lịch nhắc việc (Reminders)
- [<img src="icons/paperclip.svg" alt="Biểu tượng Đính kèm" style="vertical-align: sub;" width="17" height="17"> Tệp đính kèm](introduction.md#file-object)

Hệ thống thông báo tức thời qua chuông thông báo CRM và Email luôn sẵn sàng. Mặc định mọi người dùng trong hệ thống đều có quyền truy cập phân hệ Công việc này.

Quyền truy cập vào các phân hệ CRM khác được kiểm soát chặt chẽ dựa trên [vai trò người dùng](adding_crm_users.md#user-groups-roles), ví dụ: [Nhân viên kinh doanh](guide_for_sales_manager.md), [Ban Giám đốc](guide_for_company_executives.md), [Quản trị viên](guide_for_crm_administrator.md).  
Để khai thác tối đa sức mạnh của hệ thống, bạn cần thiết lập tích hợp:

- Với các website hoặc cổng thông tin của công ty (nhận form yêu cầu).
- Với hòm thư công ty và hòm thư cá nhân của nhân viên bán hàng (đồng bộ email 2 chiều).
- Khi cần thiết:
    - Tích hợp dịch vụ cập nhật tỷ giá [tiền tệ](currencies.md) tự động.
    - Tích hợp dịch vụ tổng đài thoại VoIP (Zadarma PBX).
