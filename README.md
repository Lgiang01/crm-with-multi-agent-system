<p align="right">
  <b>Tiếng Việt</b> | <a href="docs/README/README-english.md">English</a>
</p>

# crm-with-multi-agent-system

## Hệ Thống Quản Trị Quan Hệ Khách Hàng (CRM) Thế Hệ Mới Tích Hợp Multi-Agent AI Đa Kênh

**crm-with-multi-agent-system** là nền tảng Quản trị Quan hệ Khách hàng (CRM) cấp doanh nghiệp được xây dựng trên nền tảng [Python](https://www.python.org) và [Django](https://www.djangoproject.com), được nâng cấp toàn diện với **Kiến trúc Multi-Agent AI gồm 9 Agent chuyên biệt**, Tương tác Đa kênh Số (Omnichannel Social Messaging), Trợ lý AI Nội bộ (Staff Copilot) và Tổng đài Thoại VoIP.

* **Tác giả & Quản trị dự án:** [Jimmy](https://github.com/NotJimmy97)  
* **Email liên hệ:** nhattunguyen97@gmail.com  
* **Kho mã nguồn (Repository):** [https://github.com/NotJimmy97/crm-with-multi-agent-system](https://github.com/NotJimmy97/crm-with-multi-agent-system)  
* **Trạng thái dự án:** Sẵn sàng vận hành & Đang phát triển nâng cấp hệ thống AI  

---

## 🌟 Điểm Nhấn Kiến Trúc Multi-Agent AI

Hệ thống hiện đại hóa mô hình CRM nguyên khối (Monolith) truyền thống thành một hệ sinh thái AI tự hành, cộng tác nhịp nhàng giữa Người và Máy (Human-AI Collaboration), đáp ứng quy mô hoạt động B2B và B2C tải cao.

```
[Khách hàng Đa kênh] ──► [Webhook Gateway] ──► [Agent 1: Orchestrator Router]
(Zalo / FB / Tele / Mail)                               │
                                                        ▼
                                          ┌───────────────────────────┐
                                          │  Agent 0: Sentinel Overseer│
                                          └─────────────┬─────────────┘
                                                        │
         ┌───────────────────┬──────────────────────────┼──────────────────────────┬───────────────────┐
         ▼                   ▼                          ▼                          ▼                   ▼
[Agent 2: CS & RAG]  [Agent 4: Sales Intel]  [Agent 6: Copilot & Handoff]  [Agent 5: Tasks]  [Agent 8: Marketing]
         │                   │                          │                          │                   │
         └───────────────────┴──────────────────────────┼──────────────────────────┴───────────────────┘
                                                        ▼
                                             [Django Core CRM Models]
                                       (Deals, Requests, Leads, Tasks, VoIP)
```

### 🤖 Bản Đồ 9 AI Agent Chuyên Biệt (TO-BE)

1. **Agent 0: Supervisor & Sentinel Agent (Giám Sát & Quản Trị An Toàn)**:
   - Giám sát luồng suy luận, kiểm duyệt an toàn nội dung, chấm điểm chất lượng giao dịch (CTQS - Composite Transaction-Quality Score) và điều phối chuyển giao người thật (Human Handoff Overseer).
2. **Agent 1: Orchestrator & Omnichannel Router Agent (Điều Phối & Phân Tuyến Đa Kênh)**:
   - Phân loại ý định 2 giai đoạn (Two-stage Classification), bóc tách thực thể và điều phối tác vụ chính xác đến từng Agent chuyên trách.
3. **Agent 2: Customer Service & Knowledge Agent (Dịch Vụ Khách Hàng & RAG Tri Thức)**:
   - Quy trình Hybrid RAG 4 bước, truy vấn cơ sở tri thức FAQ/Chính sách/Bảng giá, tự động gợi ý sản phẩm phù hợp theo nhu cầu khách hàng.
4. **Agent 3: Operations & Admin Workflow Agent (Vận Hành & Khử Trùng Lặp)**:
   - Khử trùng lặp khách hàng bằng vector ngữ nghĩa (Vector Dedup), tự động chuyển giai đoạn giao dịch (Deal Stage), phân tích cảm xúc và truy vấn dữ liệu ngôn ngữ tự nhiên (NLQ).
5. **Agent 4: Lead & Sales Intelligence Agent (Trí Tuệ Bán Hàng & Chấm Điểm Tiềm Năng)**:
   - Chấm điểm khách hàng tiềm năng dự đoán (Predictive Scoring), tính toán xác suất chốt deal (Win Probability) và đề xuất hành động tối ưu tiếp theo (Next Best Action - NBA).
6. **Agent 5: Task & Workflow Execution Agent (Thực Thi Công Việc & Tờ Trình)**:
   - Tự động bóc tách công việc từ Tờ trình (Office Memo Decomposition), cân bằng tải năng suất nhân sự và cảnh báo trễ hạn công việc.
7. **Agent 6: Omnichannel Social Messaging & Staff Copilot Agent (Mạng Xã Hội Đa Kênh & Trợ Lý Nhân Viên)**:
   - Phản hồi tự động 24/7 trên Facebook Messenger, Zalo OA, Telegram, Web LiveChat; cơ chế Human Handoff mượt mà khi khách hàng yêu cầu gặp tư vấn viên; gợi ý câu trả lời thông minh (Smart Reply) cho nhân viên.
8. **Agent 7: VoIP Voice & Telephony Agent (Tổng Đài Thoại VoIP & Bóc Băng Cuộc Gọi)**:
   - Tích hợp tổng đài IP Zadarma, nhận diện danh tính người gọi khi đổ chuông (Screen Pop), bóc băng giọng nói thành văn bản bằng Whisper STT và tự động tạo ticket/lead trong CRM.
9. **Agent 8: Marketing & Massmail Agent (Tiếp Thị & Email Hàng Loạt Thông Minh)**:
   - Tự động phân khúc tệp khách hàng động, hỗ trợ viết nội dung email bằng AI, kiểm soát hạn ngạch gửi mail tránh dính spam blacklist.

---

## 💼 Bản Đồ Năng Lực Nghiệp Vụ CRM

| Bán Hàng & Khách Hàng (Sales Pipeline) | Công Việc & Nội Bộ (Tasks & Collaboration) | Đa Kênh & Tiếp Thị (Omnichannel & Marketing) |
| :--- | :--- | :--- |
| • Quản lý Yêu cầu (Request) & Lead<br>• Đường ống Cơ hội (Deal Pipeline)<br>• Cấu trúc Công ty (Company) & Người liên hệ<br>• Quản lý Báo giá, Thanh toán & Giao hàng<br>• Hỗ trợ Đa tiền tệ & Tỷ giá tự động | • Quản lý Công việc & Dự án phân cấp<br>• Hệ thống Tờ trình nội bộ (Office Memo)<br>• Khung chat trao đổi gắn liền với Deal/Task<br>• Lịch nhắc việc tự động & Đính kèm tài liệu<br>• Phân quyền chặt chẽ theo Phòng ban | • Tiếp thị Email hàng loạt (MailingOut)<br>• Nhắn tin Đa kênh (Zalo, Messenger, Telegram)<br>• Tích hợp Tổng đài Thoại IP Zadarma<br>• Tự động ghi âm & Chuyển đổi cuộc gọi thành văn bản<br>• Báo cáo Phễu bán hàng & Phân tích Doanh thu |

---

## 🚀 Hướng Dẫn Cài Đặt & Khởi Chạy

### Yêu Cầu Môi Trường

* **Python:** 3.12+ (hoặc 3.13)
* **Cơ sở dữ liệu:** PostgreSQL 14+ / MySQL 8.0+ / SQLite (cho môi trường thử nghiệm)
* **Redis:** Cần thiết cho hàng đợi Celery và Agent nền xử lý bất đồng bộ

### Các Bước Cài Đặt Nhanh

1. **Sao chép mã nguồn (Clone repository):**
   ```bash
   git clone https://github.com/NotJimmy97/crm-with-multi-agent-system.git
   cd crm-with-multi-agent-system
   ```

2. **Khởi tạo và kích hoạt môi trường ảo:**
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```

3. **Cài đặt các gói phụ thuộc:**
   ```bash
   pip install -U pip
   pip install -r requirements.txt
   ```

4. **Khởi tạo cơ sở dữ liệu và áp dụng migration:**
   ```bash
   python manage.py migrate
   ```

5. **Tạo tài khoản Quản trị tối cao (Superuser):**
   ```bash
   python manage.py createsuperuser
   ```

6. **Chạy máy chủ phát triển (Development Server):**
   ```bash
   python manage.py runserver
   ```
   Truy cập giao diện quản trị CRM tại: `http://127.0.0.1:8000/admin/`.

---

## 📁 Cấu Trúc Thư Mục Dự Án

```
├── analytics/     # Báo cáo thống kê, phễu chuyển đổi & ảnh chụp doanh thu định kỳ
├── chat/          # Hệ thống nhắn tin nội bộ gắn liền với từng Deal hoặc Task
├── common/        # Abstract models, phân quyền phòng ban, nhắc việc & tệp tin
├── crm/           # Ứng dụng CRM lõi: Request, Lead, Contact, Company, Deal, Payment, Shipment
├── docs/          # Toàn bộ tài liệu kỹ thuật, hướng dẫn sử dụng & đặc tả Multi-Agent
├── help/          # Cơ sở tri thức tích hợp & tài liệu hướng dẫn trực tuyến
├── locale/        # Đa ngôn ngữ (hơn 20 ngôn ngữ, bản dịch tiếng Việt chuẩn xác)
├── massmail/      # Chiến dịch Email marketing hàng loạt, mẫu thư & quản lý gửi
├── quality/       # Hệ thống đánh giá tín hiệu chất lượng giao dịch (CTQS)
├── settings/      # Cấu hình danh sách đen email/công ty & tham số hệ thống
├── tasks/         # Quản lý công việc phân cấp, dự án & quy trình Tờ trình (Memo)
├── voip/          # Tích hợp thoại IP Zadarma, webhook & cuộc gọi lại
└── webcrm/        # Thư mục gốc Django, định tuyến URL, cấu hình ASGI/WSGI
```

---

## 📄 Bản Quyền & Sở Hữu Trí Tuệ

Mã nguồn được phân phối theo giấy phép **GNU Affero General Public License v3.0 (AGPL-3.0)**.  
Chi tiết xin xem tại tệp [LICENSE](LICENSE).

* **crm-with-multi-agent-system** © 2026 Jimmy ([@NotJimmy97](https://github.com/NotJimmy97)).
* Phát triển và kế thừa trên nền tảng mở Django-CRM, © 2024-2026 Vadym Kharchenko.
