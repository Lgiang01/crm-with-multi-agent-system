## Dịch Giao Diện CRM Sang Các Ngôn Ngữ Khác

Hệ thống hỗ trợ cơ chế đa ngôn ngữ (i18n) hoàn chỉnh của Django, cho phép người dùng tùy chọn ngôn ngữ hiển thị giao diện:
- Danh sách ngôn ngữ được kích hoạt trong biến `LANGUAGES` và ngôn ngữ mặc định `LANGUAGE_CODE` tại tệp `webcrm/settings.py`.

### Thêm Bản Dịch Ngôn Ngữ Mới
1. Thêm mã ngôn ngữ vào danh sách `LANGUAGES` (ví dụ tiếng Nhật `ja`, tiếng Đức `de`).
2. Chạy lệnh tạo tệp thông điệp bản dịch:
   ```bash
   python manage.py makemessages -l ja
   ```
3. Mở tệp bản dịch `locale/ja/LC_MESSAGES/django.po` để dịch các chuỗi văn bản.
4. Biên dịch tệp ngôn ngữ sang nhị phân:
   ```bash
   python manage.py compilemessages
   ```
5. Khởi động lại máy chủ CRM để áp dụng ngôn ngữ mới.
