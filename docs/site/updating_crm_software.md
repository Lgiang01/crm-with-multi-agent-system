## Cập Nhật Phần Mềm CRM

Hệ thống mã nguồn mở **crm-with-multi-agent-system** liên tục được tối ưu hóa, nâng cấp các phân hệ AI Agent và sửa lỗi.  
Để đảm bảo hệ thống vận hành ổn định, bạn nên tuân thủ quy trình cập nhật chuẩn mực sau:

### 1. Tách Biệt Cấu Hình Cá Nhân Hóa (local_settings.py)
Để tránh bị ghi đè các cấu hình riêng khi kéo mã nguồn mới về, hãy lưu cấu hình riêng vào tệp `webcrm/local_settings.py`. Trong tệp này, thêm dòng:
```python
from .settings import *
# Khai báo các thiết lập ghi đè riêng của bạn ở đây
```
Khi khởi chạy hệ thống, chỉ định tệp cấu hình này:
```bash
python manage.py runserver --settings=webcrm.local_settings
```

### 2. Áp Dụng Migration Cho Cơ Sở Dữ Liệu
Mỗi bản phát hành mới có thể bổ sung các bảng hoặc trường dữ liệu mới. Luôn chạy lệnh áp dụng migration:
```bash
python manage.py migrate --settings=webcrm.local_settings
```

### 3. Thu Thập Tệp Tĩnh (Static Files)
Trên máy chủ sản xuất, sau khi cập nhật mã nguồn cần chạy lệnh thu thập static files:
```bash
python manage.py collectstatic --noinput --settings=webcrm.local_settings
```

!!! Tip "Mẹo thực hành"
    Luôn ghi chú rõ ràng các đoạn code mà bạn tự sửa đổi hoặc mở rộng. Điều này giúp việc giải quyết xung đột (conflict) khi merge phiên bản mới diễn ra nhanh chóng và an toàn.
