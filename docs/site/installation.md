## Cài Đặt Phần Mềm CRM

Để triển khai phần mềm CRM, bạn cần cài đặt:
[<img src="../icons/python-logo.svg" alt="python logo" width="30" height="30"> Python](https://www.python.org/){target="_blank"} phiên bản 3.10 trở lên (khuyến nghị 3.12+).  
Để làm quen và thử nghiệm ban đầu, bạn có thể sử dụng cơ sở dữ liệu SQLite3 tích hợp sẵn (cấu hình mặc định), nhưng SQLite không phù hợp cho môi trường vận hành thực tế.  
Phần mềm CRM này được tối ưu hóa và tương thích hoàn toàn với các cơ sở dữ liệu cấp doanh nghiệp:

- [<img src="../icons/mysql_logo.svg" alt="mysql logo" width="30" height="30"> MySQL](https://www.mysql.com/){target="_blank"} phiên bản 8.0.11+
- [<img src="../icons/postgresql_logo.svg" alt="postgresql logo" width="30" height="30"> PostgreSQL](https://www.postgresql.org){target="_blank"} phiên bản 14+

Bạn có thể tải hoặc nhân bản mã nguồn dự án qua Git.

### Sao Chép Mã Nguồn (Clone Repository)

Để sao chép kho mã nguồn về máy tính hoặc máy chủ, hãy đảm bảo hệ thống đã cài đặt [Git](https://git-scm.com/downloads){target="_blank"}:

```bash
git clone https://github.com/NotJimmy97/crm-with-multi-agent-system.git
```

Thư mục dự án sẽ được tải về với tên `crm-with-multi-agent-system`.

### Tải Gói Mã Nguồn Nén (ZIP)

Bạn cũng có thể tải toàn bộ mã nguồn dưới dạng tệp nén ZIP và giải nén vào thư mục mong muốn:

<a class="btn button" href="https://github.com/NotJimmy97/crm-with-multi-agent-system/archive/refs/heads/main.zip" style="margin-left: 20%">Tải Gói Mã Nguồn CRM (.zip)</a>

### Cài Đặt Các Gói Phụ Thuộc (Requirements)

Khuyến nghị khởi tạo và kích hoạt môi trường ảo Python biệt lập:

| Thao tác | Linux / macOS                  | Windows (PowerShell/CMD)  |
|----------|--------------------------------|---------------------------|
| Khởi tạo | `python3 -m venv .venv`        | `py -m venv .venv`        |
| Kích hoạt| `source .venv/bin/activate`    | `.venv\Scripts\activate`  |

#### Cài đặt các thư viện cần thiết:

```bash
pip install -U pip
pip install -r requirements.txt
```

Nếu triển khai trên môi trường sản xuất (Production), cần cấu hình thêm Web Server chuyên dụng như [Nginx](https://nginx.org/) hoặc [Apache](https://httpd.apache.org/) kết hợp cùng Gunicorn hoặc uWSGI.

!!! Important "Lưu ý quan trọng"

    Hãy bấm **Star ⭐️** cho repository trên GitHub để ủng hộ sự phát triển của dự án:  
    Nhấn nút "Star" tại góc trên cùng bên phải của [GitHub Repository crm-with-multi-agent-system](https://github.com/NotJimmy97/crm-with-multi-agent-system/){target="_blank"}.
