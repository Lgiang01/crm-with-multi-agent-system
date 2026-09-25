## Đổi Tên Các Trường Hiển Thị Trong CRM

Nếu doanh nghiệp có nhu cầu đổi tên các thuật ngữ hoặc trường dữ liệu (ví dụ: đổi "Khách hàng" thành "Đối tác", "Tỉnh/Thành" thành "Khu vực"), bạn có thể thực hiện theo 2 cách an toàn mà không làm ảnh hưởng đến logic hệ thống:

1. **Sử dụng hệ thống bản dịch (Khuyến nghị)**:  
   Chỉnh sửa chuỗi văn bản tương ứng trong tệp bản dịch `django.po` của ngôn ngữ đang dùng mà không cần can thiệp vào mã nguồn Python.
2. **Thay đổi thuộc tính `verbose_name` trong Models**:  
   Ví dụ trong tệp `crm/models/base_contact.py`:
   ```python
   class BaseContact(models.Model):
       first_name = models.CharField(
           max_length=100,
           verbose_name="Tên gọi thân mật"  # Tùy biến nhãn hiển thị
       )
   ```
Cả hai cách trên đều bảo đảm tính toàn vẹn 100% của cơ sở dữ liệu và hoạt động của CRM.
