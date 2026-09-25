# TÀI LIỆU THIẾT KẾ KỸ THUẬT NÂNG CẤP DỰ ÁN DJANGO-CRM: TÍCH HỢP HỆ THỐNG MULTI-AGENT AI

> **Tên tài liệu**: Technical Architecture & Multi-Agent Integration Specification for Django-CRM Modernization  
> **Phiên bản**: 9.0 (GraphRAG Knowledge Engine, Omnichannel Messaging, VoIP Telephony & Staff Copilot Architecture)  
> **Ngày lập**: 25/09/2026  
> **Phương pháp tiếp cận**: **Hiện trạng Codebase (AS-IS) → Bản đồ Chức năng theo Đối tượng Người dùng → Chiến lược Tích hợp AI Copilot & Human Handoff → Kiến trúc Multi-Agent Toàn diện (TO-BE: 9 Agents) → Động cơ GraphRAG Chuyên sâu → Tool Registry (Method-level Mapping) → Hạ tầng & Lộ trình Phân kỳ**

---

## MỤC LỤC

1. [Tổng quan & Mục tiêu Nâng cấp Dự án](#1-tổng-quan--mục-tiêu-nâng-cấp-dự-án)
   - 1.1. Bối cảnh & Tầm nhìn Chuyển đổi (Monolith CRM → Omnichannel & GraphRAG Multi-Agent Platform)
   - 1.2. Hiện trạng Codebase & Model Inheritance Hierarchy
   - 1.3. Luồng Dữ liệu Nghiệp vụ Sẵn có (Core Data Flows)
2. [Bản đồ Chức năng theo Từng Đối tượng Người dùng (User Personas & Capabilities)](#2-bản-đồ-chức-năng-theo-từng-đối-tượng-người-dùng)
   - 2.1. CRM Administrator (Quản trị hệ thống, Cấu hình Kênh & Tổng đài)
   - 2.2. Company Executives & Department Chiefs (Ban Giám đốc & Trưởng phòng)
   - 2.3. CRM Operator (Nhân viên Tiếp nhận & Điều phối Đa kênh)
   - 2.4. Sales Manager / Sales Rep (Nhân viên Kinh doanh)
   - 2.5. General Employee (Nhân viên các phòng ban)
   - 2.6. External Customer / Lead (Khách hàng & Đối tác Đa kênh)
3. [Chiến lược Tích hợp AI Agent & Mô hình Hợp tác Người - Máy (Human-AI Collaboration)](#3-chiến-lược-tích-hợp-ai-agent--mô-hình-hợp-tác-người---máy)
   - 3.1. Tuyến 1: AI Trực diện Khách hàng Đa kênh trên Nền tảng GraphRAG (Email & Social Messaging)
   - 3.2. Tuyến 2: Cơ chế Chuyển giao Người thật (Human Handoff & Escalation Engine)
   - 3.3. Tuyến 3: AI Trợ lý Nội bộ Hỗ trợ Nhân viên (Internal Staff Copilot)
   - 3.4. Tuyến 4: Phân hệ Thoại VoIP Zadarma (Kế hoạch Nâng cấp Hiệu quả Cao)
   - 3.5. Tuyến 5: Giám sát Quản trị & An toàn Hệ thống (Sentinel Governance)
4. [Kiến trúc Hệ thống Multi-Agent AI (TO-BE Architecture - 9 Agents)](#4-kiến-trúc-hệ-thống-multi-agent-ai-to-be-architecture)
   - 4.1. Sơ đồ Điều phối Tổng thể & Luồng Tương tác Đa kênh
   - 4.2. Lõi Suy luận ReAct Loop Engine
   - 4.3. AGENT 0: Supervisor & Sentinel Agent (Governance, CTQS Audit & Handoff Overseer)
   - 4.4. AGENT 1: Orchestrator & Omnichannel Router Agent (Two-stage Classification, Task Dispatch)
   - 4.5. AGENT 2: Customer Service & GraphRAG Knowledge Agent (Đặc tả Chuyên sâu GraphRAG Engine)
   - 4.6. AGENT 3: Operations & Admin Workflow Agent (Vector Dedup, Deal Stage, Sentiment, NLQ)
   - 4.7. AGENT 4: Lead & Sales Intelligence Agent (Predictive Scoring, Win Prob, Next Best Action)
   - 4.8. AGENT 5: Task & Workflow Execution Agent (Memo Decomp, Capacity Balancing, Overdue Alerting)
   - 4.9. AGENT 6: Omnichannel Social Messaging & Staff Copilot Agent (Zalo, Messenger, Telegram, LiveChat, Human Handoff & Smart Reply)
   - 4.10. AGENT 7: VoIP Voice & Telephony Agent (Zadarma PBX, Whisper STT, Screen Pop & Auto-ticket)
   - 4.11. AGENT 8: Marketing & Massmail Agent (Dynamic Segmentation, Copywriting, Rate Limiting)
5. [Đặc tả Kỹ thuật Động cơ GraphRAG Chuyên sâu (GraphRAG Knowledge Engine)](#5-đặc-tả-kỹ-thuật-động-cơ-graphrag-chuyên-sâu)
   - 5.1. So sánh GraphRAG vs Vector RAG Truyền thống trong Môi trường CRM Doanh nghiệp
   - 5.2. Cấu trúc Mô hình Đồ thị Tri thức (Knowledge Graph Schema: Nodes & Relationships)
   - 5.3. Quy trình Trích xuất Thực thể & Xây dựng Đồ thị (KG Indexing Pipeline)
   - 5.4. Phân cấp Cộng đồng & Báo cáo Tóm tắt (Hierarchical Community Detection & Summaries)
   - 5.5. Cơ chế Truy vấn Tam hợp (Tri-Search Architecture: Local Search, Global Search & DRIFT)
   - 5.6. Gợi ý Sản phẩm Thông minh trên Đồ thị Tri thức (Graph-based Recommendation)
6. [Bảng Tổng hợp Tool Registry & Ánh xạ Codebase (Method-level - 22 Tools)](#6-bảng-tổng-hợp-tool-registry--ánh-xạ-codebase)
7. [Hạ tầng Kỹ thuật, Graph/Vector Database & Webhook Gateway](#7-hạ-tầng-kỹ-thuật-graphvector-database--webhook-gateway)
8. [Lộ trình Triển khai Phân kỳ & Tiêu chí Nghiệm thu](#8-lộ-trình-triển-khai-phân-kỳ--tiêu-chí-nghiệm-thu)

---

## 1. TỔNG QUAN & MỤC TIÊU NÂNG CẤP DỰ ÁN

### 1.1. Bối cảnh & Tầm nhìn Chuyển đổi

Hệ thống **Django-CRM** hiện tại là một nền tảng Monolith MVT thuần túy dựa trên Django Admin. Hệ thống sở hữu mô hình dữ liệu quan hệ (Relational Data Model) hoàn chỉnh cho chu trình B2B/B2C, bao gồm từ tiếp nhận yêu cầu, quản lý đối tác, theo dõi giao dịch (Deals), báo giá, thanh toán đến email marketing, tổng đài IP và báo cáo phân tích.

#### Định hướng Chuyển đổi Đột phá:
1. **Ứng dụng Động cơ GraphRAG (Knowledge Graph Augmented Generation) thay thế Vector RAG truyền thống**:
   - Vector RAG thuần túy (chunking + embedding + cosine similarity) bộc lộ nhược điểm cố hữu ("chunk blindness"): không kết nối được thông tin phân mảnh, không suy luận được mối quan hệ logic đa chặng (multi-hop reasoning) và không thể tổng hợp bức tranh toàn cục về chính sách/sản phẩm doanh nghiệp.
   - **GraphRAG Engine** xây dựng một Đồ thị Tri thức (Knowledge Graph) liên kết chặt chẽ giữa: **Chính sách (`help.Paragraph`) $\leftrightarrow$ Danh mục Sản phẩm (`crm.Product`) $\leftrightarrow$ Ngành nghề (`Industry`) $\leftrightarrow$ Lịch sử Giao dịch (`crm.Deal`, `crm.Output`) $\leftrightarrow$ Điều khoản Thanh toán (`crm.Payment`) $\leftrightarrow$ Quy định Bảo hành & SLA**.
   - Hỗ trợ **Local Search** (truy vấn thực thể chi tiết đa chặng), **Global Search** (tổng hợp bức tranh toàn cục theo phân cấp cộng đồng tri thức) và **DRIFT Hybrid Search**.
2. **Duy trì & Quy hoạch Phân hệ Thoại VoIP Zadarma vào Lộ trình Nâng cấp Nâng cao**:
   - VoIP Zadarma là một tính năng hỗ trợ kinh doanh cực kỳ hiệu quả và có tính ứng dụng thực tiễn rất cao (nhận diện người gọi khi đổ chuông, bóc băng cuộc gọi thành văn bản và tự động tạo ticket).
   - Hệ thống giữ nguyên đầy đủ thiết kế kiến trúc của **Agent 7: VoIP Voice & Telephony Agent**, và đưa vào **Phase nâng cấp tiếp theo (Dedicated Voice Upgrade Phase)** khi các điều kiện hạ tầng tổng đài của doanh nghiệp sẵn sàng.
3. **Mở rộng Kênh Giao tiếp Đa kênh Số (Omnichannel Social Messaging)**:
   - Triển khai ngay phân hệ tương tác số qua **Email** và **Tin nhắn Mạng xã hội của công ty**: **Facebook Messenger, Zalo Official Account (OA), Telegram Bot, Web LiveChat Widget, WhatsApp Business**.
4. **Cơ chế Hỗ trợ Tuyến đầu & Chuyển giao Người thật (Human Handoff / HITL)**:
   - Khách hàng tương tác qua Email hoặc Chat mạng xã hội sẽ nhận được phản hồi tự động 24/7 từ AI Agent dựa trên GraphRAG.
   - Khi vấn đề phức tạp, khiếu nại gay gắt, hoặc **khi khách hàng có yêu cầu trực tiếp cần nhân viên người thật hỗ trợ**, hệ thống tự động kích hoạt **Human Handoff**, chuyển giao phiên hội thoại mượt mà cho nhân viên phụ trách kèm bản tóm tắt ngữ cảnh.
5. **AI Trợ lý Nội bộ Đồng hành cùng Nhân viên (Staff Copilot)**:
   - Khi nhân viên tiếp quản xử lý với khách hàng, AI đóng vai trò Copilot truy vấn GraphRAG gợi ý câu trả lời thông minh (Smart Reply), tra cứu nhanh chính sách/giá, tự động soạn thảo email/báo giá nháp và gợi ý hành động tiếp theo (Next Best Action).

---

### 1.2. Hiện trạng Codebase & Model Inheritance Hierarchy

Hệ thống gồm 11 Django Apps cốt lõi (395 files, 6,115 nodes, 11,832 AST edges):

| Django App | Core Models & Components | Vai trò Nghiệp vụ Hiện tại |
|:---|:---|:---|
| `crm` | `Request`, `Lead`, `Contact`, `Company`, `Deal`, `Payment`, `Shipment`, `Output`, `Product`, `CrmEmail`, `Stage`, `ClosingReason`, `Currency`, `Rate`, `LeadSource`, `Tag` | Quản lý Pipeline bán hàng: Request → Lead/Contact/Company → Deal Pipeline → Thanh toán |
| `tasks` | `Task`, `Memo`, `Project`, `Resolution`, `TaskStage`, `Tag` | Quản lý công việc nội bộ, phân cấp Subtasks và quy trình Tờ trình (Office Memo) |
| `massmail` | `MailingOut`, `EmlMessage`, `EmailAccount`, `MassContact`, `Signature` | Chiến dịch Email Marketing hàng loạt, quản lý mẫu email và kiểm soát hạn ngạch gửi |
| `analytics` | `RequestStat`, `DealStat`, `IncomeStat`, `SalesFunnel`, `ConversionStat`, `OutputStat`, `LeadSourceStat`, `ClosingReasonStat`, `IncomeStatSnapshot` | Báo cáo thống kê quản trị (Proxy models trên bảng `crm`) |
| `common` | `Base`, `Base1`, `Base2`, `Department`, `Reminder`, `UserProfile`, `TheFile` | Abstract models kế thừa, phân quyền phòng ban, nhắc việc và đính kèm file |
| `chat` | `ChatMessage` (GenericForeignKey → Deal/Task) | Hệ thống tin nhắn nội bộ gắn liền với từng Deal hoặc Task |
| `voip` | `Connection`, `ZadarmaAPI` backend, Webhook, Callback | Tích hợp tổng đài thoại IP qua Zadarma PBX |
| `quality` | `TransactionQualitySignal`, `TransactionQualityEvent` | Hệ thống chấm điểm chất lượng giao dịch (CTQS - Composite Transaction-Quality Score) |
| `settings` | `PublicEmailDomain`, `StopPhrase`, `BannedCompanyName`, `MassmailSettings` | Cấu hình hệ thống, danh sách đen (Blacklist) và quy tắc gửi mail |
| `help` | `Page`, `Paragraph` | Cơ sở tri thức (Knowledge Base) và tài liệu hướng dẫn sử dụng (Nguồn nạp GraphRAG) |
| `webcrm` | WSGI config, URL routing, Middleware | Entry point và cấu hình web server |

---

### 1.3. Luồng Dữ liệu Nghiệp vụ Sẵn có (Core Data Flows)

```mermaid
graph TD
    subgraph "1. Inbound Ingestion (Đa kênh & Thoại)"
        WebForm["Website Form (/contact-form/<uuid>/)"] -->|"Tạo tự động"| Req["crm.models.Request<br/>(pending=True, ticket:XXX)"]
        MailImport["Email Client / IMAP Sync"] -->|"Bóc tách Ticket tự động"| Req
        SocialMsg["Tin nhắn MXH (Zalo, Messenger, Telegram)"] -->|"Webhook Gateway chuẩn hóa"| Req
        VoIPCall["Cuộc gọi thoại Zadarma PBX"] -->|"Webhook / Nhập từ cuộc gọi"| Req
    end

    subgraph "2. Processing & Deduplication"
        Req -->|"Đối soát trùng lặp"| Match{"Khớp CSDL?"}
        Match -->|"Đã có"| LinkContact["Gắn vào Contact & Company có sẵn"]
        Match -->|"Chưa có"| NewLead["Tạo mới crm.models.Lead"]
    end

    subgraph "3. Sales Pipeline & GraphRAG Tri thức"
        LinkContact & NewLead -->|"Gán Owner & Khởi tạo Deal"| Deal["crm.models.Deal<br/>(Stage: Default, pending=False)"]
        Deal -->|"Trao đổi Email 2 chiều (Ticket:XXX)"| CrmMail["crm.models.CrmEmail"]
        Deal -->|"Chat đa kênh với khách hàng"| ChatMsg["chat.models.ChatMessage"]
        Deal -->|"Lập danh mục hàng xuất bán"| Output["crm.models.Output & Product"]
        Deal -->|"Lập lịch thu tiền theo xác suất"| Pay["crm.models.Payment<br/>(Guaranteed / High / Low)"]
        Deal -->|"Chuyển Stage & Chốt đơn"| Closing["Stage: Success / ClosingReason<br/>(Ghi vết stages_dates & workflow)"]
        GraphRAG["GraphRAG Knowledge Engine"] -.->|"Hỗ trợ tra cứu tri thức đa chặng"| Deal & ChatMsg
    end

    subgraph "4. Analytics & Quality Governance"
        Deal & Pay & Req -->|"Tổng hợp thời gian thực"| Analytics["analytics Proxy Models<br/>(IncomeStat, SalesFunnel, Conversion)"]
        Deal -->|"Ghi nhận sự kiện chất lượng"| CTQS["quality.TransactionQualityEvent<br/>(Tính điểm CTQS %)"]
    end
```

---

## 2. BẢN ĐỒ CHỨC NĂNG THEO TỪNG ĐỐI TƯỢNG NGƯỜI DÙNG

```mermaid
graph LR
    subgraph Users["CÁC ĐỐI TƯỢNG NGƯỜI DÙNG (USER PERSONAS)"]
        U1["1. CRM Administrator"]
        U2["2. Company Executives / Chiefs"]
        U3["3. CRM Operator"]
        U4["4. Sales Manager / Rep"]
        U5["5. General Employee"]
        U6["6. External Customer / Lead"]
    end

    subgraph Channels["CÁC KÊNH & PHÂN HỆ TƯƠNG ỨNG"]
        U1 --> S1["Quản trị hệ thống, GraphRAG Indexing, Email/Social/VoIP Webhooks, Blacklist"]
        U2 --> S2["Báo cáo Analytics, GraphRAG Global Synthesis, Duyệt Memo, Giao Task, CTQS"]
        U3 --> S3["Tiếp nhận Đa kênh (Web, Mail, Social, Call), Khử trùng lặp, Điều phối Deal"]
        U4 --> S4["Pipeline Deal, Email Ticket, Chat Đa kênh, Staff Copilot, Báo giá, Thu tiền, Massmail"]
        U5 --> S5["Thực thi Task/Subtask, Soạn Memo, Chat nội bộ"]
        U6 --> S6["Form Web, Email hỗ trợ, Chat Zalo/Messenger/Telegram, Hotline Gọi điện"]
    end
```

---

### 2.1. CRM Administrator (Quản trị hệ thống, Cấu hình Kênh & Đồ thị Tri thức)

| Nhóm chức năng | Tác vụ cụ thể trong Codebase | Models / Files liên quan | Thao tác thực tế của Admin |
|:---|:---|:---|:---|
| **Quản trị Tài khoản & Phân quyền** | Thêm người dùng mới, gán vào nhóm phòng ban (`Department`), cấu hình vai trò động (Dynamic Permissions). | `auth.User`, `common.UserProfile`, `common.Department` | Tạo user, gán Group/Department, cấp quyền truy cập hộp thư và kênh chat. |
| **Quản trị Đồ thị Tri thức (GraphRAG)** | Kích hoạt chu trình lập chỉ mục Knowledge Graph (Graph Indexing), quản lý trích xuất Entity/Relationship từ `help.Paragraph` và `crm.Product`. | `help.Page`, `help.Paragraph`, `crm.Product`, GraphRAG Indexer | Chạy script trích xuất thực thể, theo dõi cụm cộng đồng Leiden, cập nhật tài liệu chính sách mới. |
| **Cấu hình Kênh Email & Mạng xã hội** | Thiết lập tài khoản gửi/nhận email (OAuth2/SMTP/IMAP), cấu hình Webhook API Zalo OA, Facebook Messenger, Telegram Bot, LiveChat. | `massmail.EmailAccount`, `settings`, Social Webhook Client | Quản lý OAuth2 refresh tokens, thiết lập webhook URL và verify tokens mạng xã hội. |
| **Cấu hình Tổng đài VoIP Zadarma** | Thiết lập kết nối PBX Zadarma, số máy nhánh SIP, caller ID và định tuyến cuộc gọi (Phase 3B). | `voip.Connection`, `voip.backends.zadarmabackend` | Khai báo API Key/Secret Zadarma, cấp số SIP cho nhân viên bán hàng. |
| **Quản lý Danh mục & Blacklist** | Thiết lập Stage giao dịch, lý do đóng deal (`ClosingReason`), tiền tệ (`Currency`), tỷ giá (`Rate`), quốc gia (`Country`), Public Email Domains, Stop Phrases. | `crm.Stage`, `crm.ClosingReason`, `settings.PublicEmailDomain` | Định nghĩa quy trình chuẩn, ngăn chặn dữ liệu rác và bảo vệ uy tín domain công ty. |

---

### 2.2. Company Executives & Department Chiefs (Ban Giám đốc & Trưởng phòng)

| Nhóm chức năng | Tác vụ cụ thể trong Codebase | Models / Files liên quan | Thao tác thực tế của Lãnh đạo |
|:---|:---|:---|:---|
| **Giám sát Doanh thu & Dòng tiền** | Xem báo cáo `Income Summary`, phân tích doanh thu theo kỳ, xem dự báo dòng tiền 3 tháng tới theo xác suất thanh toán. | `analytics.IncomeStat`, `crm.Payment`, `analytics.IncomeStatSnapshot` | Đọc biểu đồ doanh thu 12 tháng, so sánh cùng kỳ năm trước, đánh giá thanh toán rủi ro. |
| **Phân tích Phễu Bán hàng (Sales Funnel)** | Xem tỷ lệ chuyển đổi qua từng giai đoạn Deal, xác định điểm nghẽn làm mất khách hàng. | `analytics.SalesFunnel`, `crm.Deal`, `crm.Stage` | Đánh giá tỷ lệ rơi rụng giữa các bước đàm phán, tối ưu hóa quy trình bán hàng. |
| **Tổng hợp Tri thức Toàn cục (GraphRAG Global)** | Đặt các câu hỏi tổng quan cấp vĩ mô: *"Tổng hợp tất cả điều khoản thanh toán và rủi ro hợp đồng của dòng sản phẩm X?"* | GraphRAG Community Reports, `crm.Deal`, `crm.Payment` | Nhận báo cáo tổng hợp map-reduce chất lượng cao bao quát toàn bộ dữ liệu doanh nghiệp. |
| **Phê duyệt Tờ trình & Điều hành Task** | Duyệt/hoãn Tờ trình (`Memo`), phân công chỉ đạo công việc cấp cao (`Task`), giám sát tiến độ toàn công ty. | `tasks.Memo`, `tasks.Task`, `tasks.Project` | Phê duyệt đề xuất nội bộ, theo dõi tiến độ hoàn thành các subtask của nhân viên. |
| **Kiểm soát Chất lượng Giao dịch (CTQS)** | Theo dõi chỉ số chất lượng giao dịch per-Deal và các tín hiệu tiêu cực/tích cực. | `quality.TransactionQualityEvent`, `crm.site.dealadmin` | Phát hiện các giao dịch bị phàn nàn hoặc có dấu hiệu vi phạm quy trình bán hàng. |

---

### 2.3. CRM Operator (Nhân viên Tiếp nhận & Điều phối Đa kênh)

| Nhóm chức năng | Tác vụ cụ thể trong Codebase | Models / Files liên quan | Thao tác thực tế của Operator |
|:---|:---|:---|:---|
| **Tiếp nhận Yêu cầu Đa kênh** | Tiếp nhận yêu cầu tự động từ Web Form, Email Import, tin nhắn MXH (Zalo/Messenger), hoặc cuộc gọi hotline đổ về. | `crm.Request`, `crm.views.add_request`, `crm.views.select_emails_import` | Mở danh sách Request mới (`pending=True`), kiểm tra nội dung liên hệ. |
| **Đối soát & Khử trùng lặp Liên hệ** | So khớp email, số điện thoại, tên công ty, social ID với CSDL sẵn có để liên kết hoặc tạo Lead mới. | `crm.models.Request.find_contact_or_lead()`, `crm.models.Request.find_company()` | Kiểm tra mục Relations, gắn đúng Company/Contact cũ hoặc để hệ thống sinh Lead mới. |
| **Chuẩn hóa Thông tin & Bàn giao Deal** | Bổ sung thông tin còn thiếu, chỉ định người phụ trách (`owner`), bấm nút tạo Deal từ Request. | `crm.Request.save()`, `crm.Deal` | Chọn Sales Manager trong dropdown, nhấn "Create Deal", hệ thống tự bỏ cờ `pending`. |

---

### 2.4. Sales Manager / Sales Rep (Nhân viên Kinh doanh)

| Nhóm chức năng | Tác vụ cụ thể trong Codebase | Models / Files liên quan | Thao tác thực tế của Sales Rep |
|:---|:---|:---|:---|
| **Quản lý Pipeline Giao dịch (Deals)** | Tiếp nhận Deal mới, theo dõi trạng thái, chuyển Stage, cập nhật Next Step và Next Step Date. | `crm.Deal`, `crm.Stage`, `crm.site.dealadmin` | Mở Deal, ghi nhật ký trao đổi vào `workflow`, cập nhật hạn chót bước tiếp theo. |
| **Giao tiếp Email Đồng bộ qua Ticket** | Soạn email gửi khách trực tiếp từ CRM (hệ thống tự inject `ticket:XXX`), trao đổi qua hòm thư cá nhân. | `crm.CrmEmail`, `crm.views.create_email`, `crm.views.reply_email` | Gửi thư báo giá từ CRM, sau đó trả lời qua Gmail/Outlook mà CRM vẫn tự động sync. |
| **Chat Đa kênh với Hỗ trợ từ Staff Copilot** | Chat trực tiếp với khách trên Zalo, Messenger, LiveChat; nhận gợi ý câu trả lời từ GraphRAG; xem tóm tắt hội thoại. | `chat.ChatMessage`, Unified Chat Drawer, GraphRAG Engine | Trả lời tin nhắn khách hàng trong vài giây với gợi ý chuẩn xác từ AI Copilot. |
| **Thực hiện Cuộc gọi VoIP** | Bấm gọi trực tiếp (Click-to-Call), nhận cuộc gọi đến với màn hình hiển thị hồ sơ khách (Screen Pop) (Phase 3B). | `voip.views.callback`, `voip.Connection` | Gọi điện chốt hợp đồng, xem lại lịch sử các cuộc gọi trước. |
| **Lập Báo giá & Quản lý Hàng hóa Xuất bán** | Chọn sản phẩm từ danh mục (`Product`), thiết lập số lượng, đơn giá, chiết khấu và tạo phiếu xuất (`Output`). | `crm.Product`, `crm.Output`, `crm.Shipment` | AI tự động gợi ý danh mục hàng đi kèm dựa trên mối quan hệ trên Đồ thị Tri thức. |
| **Quản lý Lịch thu tiền & Chốt Giao dịch** | Tạo các đợt thanh toán (`Payment`), chốt Win/Loss và gán lý do đóng deal (`ClosingReason`). | `crm.Payment`, `crm.ClosingReason`, `crm.Deal.save_model()` | Cập nhật ngày dự kiến tiền về; chốt deal thành công hoặc hủy thanh toán tồn. |
| **Chiến dịch Email Marketing Cá nhân hóa** | Soạn mẫu email (`EmlMessage`), chọn tệp khách hàng (`MailingOut`), kích hoạt gửi phân tán tránh spam. | `massmail.MailingOut`, `massmail.EmlMessage`, `massmail.Signature` | Chạy chiến dịch email marketing với nội dung do AI hỗ trợ cá nhân hóa. |

---

### 2.5. General Employee (Nhân viên các phòng ban)

| Nhóm chức năng | Tác vụ cụ thể trong Codebase | Models / Files liên quan | Thao tác thực tế của Nhân viên |
|:---|:---|:---|:---|
| **Thực thi Công việc (Tasks & Subtasks)** | Nhận nhiệm vụ từ cấp trên, tạo các Subtasks để tự quản lý danh sách việc cần làm (To-Do). | `tasks.Task`, `tasks.TaskStage` | Xem danh sách Task đang phụ trách, cập nhật trạng thái In Progress / Done. |
| **Tự động Hoàn tất Task Cha** | Khi hoàn thành tất cả Subtasks của mình, hệ thống tự kích hoạt kiểm tra và đóng Main Task. | `tasks.models.Task.check_and_deacte_main_task()` | Cập nhật hoàn thành Subtask cuối cùng, Main Task tự động chuyển Done. |
| **Soạn thảo Tờ trình / Đề xuất (Memos)** | Tạo tờ trình nội bộ dạng bản nháp (`Draft`), đính kèm văn bản/tài liệu, đệ trình lên cấp trên (`Pending`). | `tasks.Memo`, `common.TheFile`, `tasks.Resolution` | Soạn nội dung công văn, chọn loại đề xuất (`Resolution`), gửi sếp duyệt. |
| **Thảo luận & Phối hợp qua Chat** | Trao đổi tiến độ, chia sẻ tài liệu trong Task Chat hoặc Memo Chat. | `chat.ChatMessage`, `common.TheFile` | Nhắn tin trao đổi vướng mắc trực tiếp ngay trong giao diện của Task/Memo. |

---

### 2.6. External Customer / Lead (Khách hàng & Đối tác Đa kênh)

| Điểm chạm (Touchpoint) | Tác vụ Khách hàng Thực hiện | Phản hồi từ Hệ thống Django-CRM |
|:---|:---|:---|
| **Website Contact Form** | Điền biểu mẫu liên hệ tại trang web công ty (`/contact-form/<uuid>/`). | Hệ thống tự động tạo `crm.Request` kèm mã Ticket duy nhất. |
| **Email Hỗ trợ / Báo giá** | Gửi email yêu cầu tư vấn đến hòm thư công ty. | AI Agent dựa trên GraphRAG tự động trả lời hoặc IMAP Scanner bóc tách thành Request. |
| **Tin nhắn Mạng xã hội (Zalo, FB, Telegram)** | Nhắn tin vào Fanpage Facebook, Zalo OA hoặc LiveChat Widget. | AI Agent phản hồi tự động thời gian thực; cho phép bấm nút "Gặp nhân viên tư vấn". |
| **Tổng đài Thoại Hotline** | Gọi điện thoại vào số hotline công ty (Phase 3B). | Zadarma PBX kết nối máy nhánh nhân viên, hiển thị thông tin hồ sơ khách. |
| **Hội thoại Email 2 chiều** | Phản hồi lại email của Sales Rep (email có chứa `ticket:XXX`). | IMAP Scanner bóc tách Ticket và gắn email phản hồi thẳng vào Deal. |
| **Hủy Nhận Tin Marketing** | Nhấp vào liên kết Unsubscribe trong email marketing (`/unsubscribe/<uuid>/`). | Hệ thống tự động cập nhật `BaseCounterparty.massmail = False`. |

---

## 3. CHIẾN LƯỢC TÍCH HỢP AI AGENT & MÔ HÌNH HỢP TÁC NGƯỜI - MÁY

Hệ thống AI Agent được thiết kế theo **Mô hình Hợp tác Người - Máy Đa tầng (Multi-tier Human-AI Collaboration)** kết hợp toàn diện giữa Kênh số (Email/Social) và Kênh thoại (VoIP), vận hành trên lõi tri thức **GraphRAG**:

```mermaid
graph TD
    subgraph Tier1["1. TUYẾN 1: AI TRỰC DIỆN KHÁCH HÀNG (GRAPHRAG FRONTLINE AI)"]
        Cust["Khách hàng Đa kênh<br/>(Email / Zalo OA / Messenger / LiveChat)"] -->|"Gửi tin nhắn / Email"| AutoCS["AI Agent Tuyến đầu (Agent 2 & 6)<br/>• GraphRAG Local Search tra cứu chính sách/giá<br/>• Gợi ý sản phẩm tương thích đa chặng<br/>• Tự giải quyết FAQ Requests"]
    end

    subgraph Tier2["2. TUYẾN 2: CHUYỂN GIAO NGƯỜI THẬT (HUMAN HANDOFF)"]
        AutoCS -->|"Kích hoạt Handoff Triggers"| HandoffEngine["Human Handoff & Escalation Engine<br/>1. Khách yêu cầu: 'Cần gặp người thật'<br/>2. Khiếu nại gay gắt (Sentiment < -0.6)<br/>3. Deal lớn / Đàm phán chuyên sâu<br/>4. LLM Confidence thấp (< 0.65)"]
        HandoffEngine -->|"Tóm tắt ngữ cảnh & Chuyển trạng thái"| NotifyStaff["Chuyển phiên sang HUMAN_CONTROL<br/>Bắn WebSocket & Gửi Reminder tới Sales Rep"]
    end

    subgraph Tier3["3. TUYẾN 3: AI TRỢ LÝ NỘI BỘ (STAFF COPILOT)"]
        NotifyStaff --> Staff["Nhân viên tiếp quản hội thoại"]
        Staff <-->|"Hỗ trợ thời gian thực"| StaffCopilot["Staff Copilot (Agent 6)<br/>• Gợi ý Smart Replies dựa trên Graph Tri thức<br/>• Tra cứu nhanh hồ sơ & báo giá CSDL<br/>• Soạn thảo email/báo giá 1-click<br/>• Gợi ý Next Best Action (NBA)"]
    end

    subgraph TierVoIP["4. TUYẾN 4: PHÂN HỆ THOẠI VOIP ZADARMA (ADVANCED TELEPHONY - PHASE 3B)"]
        PhoneCust["Khách gọi Hotline"] --> PBX["Zadarma PBX Server"]
        PBX --> AgentVoIP["Agent 7: VoIP Telephony Agent<br/>• Real-time Screen Pop (<500ms)<br/>• Whisper STT bóc băng cuộc gọi<br/>• LLM tóm tắt & Auto-ticket"]
        AgentVoIP --> Staff
    end

    subgraph TierGov["5. TUYẾN 5: GIÁM SÁT QUẢN TRỊ (CENTRAL GOVERNANCE)"]
        AutoCS & StaffCopilot & AgentVoIP <--> Agent0["Agent 0: Supervisor Sentinel<br/>Giám sát Guardrails, Circuit Breaker & CTQS Audit"]
    end
```

---

## 4. KIẾN TRÚC HỆ THỐNG MULTI-AGENT AI (TO-BE ARCHITECTURE - 9 AGENTS)

```mermaid
graph TD
    Client["Khách hàng / Nhân viên / Admin UI / VoIP"] -->|"REST API / WebSocket / Webhook"| APIGateway["Django Ninja API Gateway Layer"]
    APIGateway -->|"Dispatch Request"| Agent1["AGENT 1: ORCHESTRATOR & ROUTER<br/>Phân loại Intent & Điều phối Tác vụ Đa kênh"]
    
    subgraph "Central Governance Layer (Quản trị Trung tâm)"
        Agent0["AGENT 0: SUPERVISOR & SENTINEL<br/>• Giám sát ReAct Loop & Output Guardrails<br/>• Circuit Breaker & CTQS Audit<br/>• Quản lý Trạng thái Human Handoff"]
    end
    
    Agent1 <-->|"Continuous Inspection"| Agent0
    
    subgraph "Multi-Agent Execution Layer (7 Sub-Agents Chuyên trách)"
        Agent1 --> Agent2["AGENT 2: GRAPHRAG KNOWLEDGE AGENT<br/>GraphRAG Tri-Search + Product KG Rec"]
        Agent1 --> Agent3["AGENT 3: OPERATIONS & WORKFLOW<br/>Deal Transition + Vector Dedup + NLQ"]
        Agent1 --> Agent4["AGENT 4: LEAD & SALES INTEL<br/>Predictive Scoring + Win Prob + NBA"]
        Agent1 --> Agent5["AGENT 5: TASK & WORKFLOW EXEC<br/>Memo Decomposition + Smart Assign"]
        Agent1 --> Agent6["AGENT 6: OMNICHANNEL & COPILOT<br/>Zalo / Messenger / LiveChat + Handoff + Smart Reply"]
        Agent1 --> Agent7["AGENT 7: VOIP TELEPHONY AGENT<br/>Zadarma PBX + Whisper STT + Screen Pop (Phase 3B)"]
        Agent1 --> Agent8["AGENT 8: MARKETING & MASSMAIL<br/>Dynamic Segmentation + AI Copywriting"]
    end
    
    Agent2 & Agent3 & Agent4 & Agent5 & Agent6 & Agent7 & Agent8 <-->|"Runtime Audit"| Agent0
    
    subgraph "Service & Persistence Layer"
        Agent2 & Agent3 & Agent4 & Agent5 & Agent6 & Agent7 & Agent8 -->|"Python Tool Calls"| ToolRegistry["Django Tool Registry (22 Tools)"]
        ToolRegistry --> DjangoORM["Django ORM Service Layer"]
        DjangoORM --> PostgreSQL[("PostgreSQL")]
        Agent2 --> GraphEngine[("GraphRAG Engine (Knowledge Graph + Communities)")]
        Agent2 & Agent3 --> ChromaDB[("ChromaDB Vector Store (384D)")]
        CeleryWorker["Celery Worker Pool (Redis)"] --> DjangoORM
    end
    
    APIGateway --> CeleryWorker
```

---

## 5. ĐẶC TẢ KỸ THUẬT ĐỘNG CƠ GRAPHRAG CHUYÊN SÂU

### 5.1. So sánh GraphRAG vs Vector RAG Truyền thống trong Môi trường CRM Doanh nghiệp

| Khía cạnh so sánh | Vector RAG Truyền thống (Baseline) | GraphRAG Engine (Kiến trúc Đề xuất) |
|:---|:---|:---|
| **Cấu trúc Dữ liệu Lưu trữ** | Các đoạn văn bản cắt rời (Text Chunks) + Vector Embeddings (ChromaDB). | **Đồ thị Tri thức (Knowledge Graph)** gồm Thực thể (Entities), Mối quan hệ (Edges), Văn bản gốc và Phân cấp Cộng đồng (Hierarchical Communities). |
| **Khả năng Suy luận Đa chặng (Multi-hop)** | **Kém**. Thường đứt gãy nếu thông tin nằm ở 2 tài liệu/đoạn khác nhau (vd: Sản phẩm A $\rightarrow$ Ngành Y tế $\rightarrow$ Quy định SLA đặc biệt). | **Xuất sắc**. Duyệt đồ thị $k$-hop traversal kết nối tự nhiên giữa các thực thể liên quan qua các cạnh có nhãn và thuộc tính. |
| **Câu hỏi Tổng hợp Toàn diện (Global Synthesis)** | **Thất bại** (hiện tượng Chunk Blindness). Không thể trả lời câu hỏi: *"Tổng quan các chính sách bảo hành áp dụng cho mọi khách hàng?"*. | **Chính xác & Toàn diện**. Quét qua các **Community Reports** cấp cao bằng thuật toán Map-Reduce để tổng hợp bức tranh toàn cục. |
| **Tính Giải thích được (Explainability)** | Hộp đen. Chỉ trả về điểm số tương đồng cosine, không rõ vì sao đoạn văn được chọn. | **Rõ ràng 100%**. Trích xuất đường đi trên đồ thị (Graph Path: `NodeA -[REL]-> NodeB`), chứng minh nguồn gốc suy luận. |
| **Độ chính xác & Tránh Ảo giác (Hallucination)** | Dễ bị ảo giác khi gặp câu hỏi suy diễn hoặc đối chiếu thông số. | Giảm thiểu ảo giác tối đa nhờ neo chặt ngữ cảnh vào các bộ ba thực thể (Subject - Predicate - Object). |

---

### 5.2. Cấu trúc Mô hình Đồ thị Tri thức (Knowledge Graph Schema)

Đồ thị tri thức CRM liên kết chặt chẽ các thực thể dữ liệu tĩnh và dữ liệu động của doanh nghiệp:

```mermaid
graph LR
    subgraph Nodes["CÁC LOẠI THỰC THỂ (ENTITIES / NODES)"]
        N_Prod["Sản phẩm / Dịch vụ (`crm.Product`)"]
        N_Policy["Chính sách / Quy định (`help.Paragraph`)"]
        N_Ind["Ngành nghề (`crm.Industry`)"]
        N_Term["Điều khoản Bảo hành & SLA"]
        N_Pay["Phương thức & Điều kiện Thanh toán"]
        N_Cust["Phân khúc Khách hàng (VIP, SME, Corp)"]
    end

    N_Policy -->|"APPLIES_TO"| N_Prod
    N_Prod -->|"BELONGS_TO_INDUSTRY"| N_Ind
    N_Prod -->|"REQUIRES"| N_Prod
    N_Prod -->|"COMPATIBLE_WITH"| N_Prod
    N_Prod -->|"GOVERNED_BY"| N_Term
    N_Policy -->|"SPECIFIES_PAYMENT"| N_Pay
    N_Pay -->|"ELIGIBLE_FOR"| N_Cust
    N_Prod -->|"PURCHASED_TOGETHER_WITH"| N_Prod
```

#### Định nghĩa Mối quan hệ (Edges & Weights):
1. `APPLIES_TO`: Chính sách hoặc tài liệu hướng dẫn áp dụng cho Sản phẩm/Dịch vụ nào.
2. `COMPATIBLE_WITH` / `REQUIRES`: Ràng buộc tương thích kỹ thuật hoặc yêu cầu mua kèm giữa các sản phẩm.
3. `GOVERNED_BY`: Sản phẩm chịu sự ràng buộc của điều khoản bảo hành hoặc cam kết SLA nào.
4. `PURCHASED_TOGETHER`: Mối quan hệ sinh ra từ lịch sử giao dịch thực tế (`crm.Output` trong `crm.Deal`), trọng số cạnh là tần suất mua cùng nhau.
5. `TARGETS_INDUSTRY`: Sản phẩm hoặc giải pháp được tối ưu hóa cho ngành nghề cụ thể nào.

---

### 5.3. Quy trình Trích xuất Thực thể & Xây dựng Đồ thị (KG Indexing Pipeline)

```mermaid
sequenceDiagram
    autonumber
    participant Source as Nguồn Dữ liệu (help.Paragraph, crm.Product, crm.Output)
    participant Chunker as Text Chunker (500 tokens, 100 overlap)
    participant Extractor as LLM Entity & Relation Extractor
    participant GraphStore as Graph Store (NetworkX / SQLite-Graph)
    participant Community as Leiden Community Detector
    participant Summarizer as LLM Community Summarizer
    participant VectorStore as ChromaDB (Entity & Summary Embeddings)

    Source->>Chunker: Đọc tài liệu chính sách & thông số sản phẩm
    Chunker->>Extractor: Cung cấp text chunks
    Extractor->>GraphStore: Trích xuất Entities (Name, Type, Description) & Relations (Source, Target, Type, Weight)
    GraphStore->>Community: Chạy thuật toán Leiden phát hiện phân cấp cộng đồng tri thức (C1, C2, C3)
    Community->>Summarizer: Tạo các cụm nút liên kết chặt chẽ
    Summarizer->>GraphStore: Lưu trữ Báo cáo Tóm tắt Cộng đồng (Community Reports)
    Summarizer->>VectorStore: Vector hóa Entities & Community Summaries (all-MiniLM-L6-v2 384D)
```

```python
# graphrag/indexer.py
import json
from dataclasses import dataclass
from typing import List, Dict

@dataclass
class ExtractedEntity:
    name: str
    entity_type: str  # PRODUCT | POLICY | WARRANTY | PAYMENT | INDUSTRY
    description: str

@dataclass
class ExtractedRelationship:
    source: str
    target: str
    relation_type: str  # APPLIES_TO | REQUIRES | COMPATIBLE_WITH | GOVERNED_BY
    description: str
    weight: float

def extract_entities_and_relations(chunk_text: str) -> tuple[List[ExtractedEntity], List[ExtractedRelationship]]:
    """
    Sử dụng LLM trích xuất có cấu trúc các thực thể và quan hệ từ văn bản chính sách/sản phẩm CRM.
    """
    prompt = f"""
    Bạn là chuyên gia trích xuất Đồ thị Tri thức (Knowledge Graph) cho CRM doanh nghiệp.
    Hãy đọc đoạn văn sau và trích xuất:
    1. Danh sách thực thể: Tên, Loại (PRODUCT, POLICY, WARRANTY, PAYMENT, INDUSTRY), Mô tả.
    2. Danh sách mối quan hệ: Nguồn, Đích, Loại quan hệ, Mô tả, Trọng số (0.0 - 1.0).
    
    VĂN BẢN:
    {chunk_text}
    """
    # LLM Structured Output parsing
    return parse_graph_output(llm.generate(prompt, temperature=0.0))
```

---

### 5.4. Phân cấp Cộng đồng & Báo cáo Tóm tắt (Hierarchical Community Detection)

- **Thuật toán Leiden / Louvain**: Phân chia các nút trong đồ thị thành các cụm cộng đồng phân cấp:
  - **Level 0 (Cụm Tổng quan Cấp cao)**: Toàn bộ chính sách kinh doanh và nhóm giải pháp doanh nghiệp.
  - **Level 1 (Cụm Ngành & Dòng Sản phẩm)**: Nhóm sản phẩm phần cứng, nhóm dịch vụ phần mềm, nhóm điều khoản thanh toán.
  - **Level 2 (Cụm Chi tiết Cục bộ)**: Chi tiết thông số dòng máy in A, quy định bảo hành 24 tháng cho khách hàng VIP.
- **Báo cáo Tóm tắt Cộng đồng (Community Reports)**: Mỗi cộng đồng ở từng cấp được LLM phân tích và sinh báo cáo tổng hợp sẵn (chứa tiêu đề, tóm tắt điều hành, các phát hiện quan trọng, các rủi ro và thực thể trung tâm).

---

### 5.5. Cơ chế Truy vấn Tam hợp (Tri-Search Architecture)

GraphRAG cung cấp 3 chế độ tìm kiếm tối ưu hóa cho từng loại câu hỏi của người dùng:

```mermaid
graph TD
    UserQuery["Câu hỏi từ Khách hàng / Nhân viên"] --> Router{"Bộ Định tuyến Truy vấn (Query Router)"}
    
    Router -->|"Câu hỏi chi tiết về Thực thể cụ thể<br/>(Local Entity Query)"| LocalSearch["1. LOCAL SEARCH ENGINE<br/>• Vector Search tìm Seed Entity<br/>• Duyệt k-hop Subgraph (Láng giềng liên kết)<br/>• Trích xuất Text Chunks liên đới<br/>• Trả lời chi tiết, chính xác 100%"]
    
    Router -->|"Câu hỏi tổng quan, so sánh toàn cục<br/>(Global Thematic Query)"| GlobalSearch["2. GLOBAL SEARCH ENGINE<br/>• Quét qua các Community Reports ở Level phù hợp<br/>• Map-Reduce song song từng báo cáo cộng đồng<br/>• Tổng hợp bức tranh lớn toàn diện"]
    
    Router -->|"Câu hỏi phức tạp vừa rộng vừa sâu<br/>(Complex Multi-hop Query)"| DRIFTSearch["3. DRIFT HYBRID SEARCH<br/>• Khởi tạo định hướng từ Community Summaries<br/>• Duyệt lặp đào sâu vào các nhánh thực thể<br/>• Hội tụ câu trả lời cân bằng"]
```

#### Chi tiết Thuật toán Local Search (Entity-Centric):
```python
def graphrag_local_search(query: str, top_entities: int = 3, max_hops: int = 2) -> dict:
    """
    Local Search: Phù hợp cho câu hỏi về một sản phẩm, dịch vụ hoặc chính sách cụ thể.
    Ví dụ: 'Sản phẩm X có được bảo hành đổi trả trong 30 ngày cho ngành Y tế không?'
    """
    # 1. Tìm các Seed Entities gần nhất với query qua Vector Search trên ChromaDB
    query_vector = embedding_model.encode(query)
    seed_nodes = chroma_entity_collection.query(query_vector, n_results=top_entities)
    
    # 2. Duyệt đồ thị tri thức (Graph Traversal) từ Seed Nodes mở rộng k-hop
    subgraph_triplets = []
    relevant_chunks = set()
    for node_id in seed_nodes["ids"][0]:
        subgraph = knowledge_graph.get_k_hop_neighborhood(node_id, k=max_hops)
        subgraph_triplets.extend(subgraph.get_edges())
        relevant_chunks.update(subgraph.get_associated_chunk_ids())
        
    # 3. Tạo Ngữ cảnh Giàu cấu trúc (Structured Context)
    context_text = format_graph_context(subgraph_triplets, relevant_chunks)
    
    # 4. LLM sinh câu trả lời với trích dẫn đường đi trên đồ thị
    prompt = f"""
    Dựa trên Đồ thị Tri thức và các tài liệu chính thức sau, hãy trả lời câu hỏi:
    {context_text}
    CÂU HỎI: {query}
    """
    return {"answer": llm.generate(prompt, temperature=0.1), "graph_path": subgraph_triplets}
```

#### Chi tiết Thuật toán Global Search (Community-Centric):
```python
def graphrag_global_search(query: str, community_level: int = 1) -> dict:
    """
    Global Search: Phù hợp cho câu hỏi tổng hợp mang tính chiến lược hoặc toàn cảnh.
    Ví dụ: 'Tổng hợp tất cả các cam kết bảo hành và điều khoản miễn trừ trên toàn bộ hợp đồng?'
    """
    # 1. Lấy tất cả Community Reports ở level được chỉ định
    reports = knowledge_graph.get_community_reports(level=community_level)
    
    # 2. Map Step: Cho LLM đánh giá và rút trích phát hiện từ từng Community Report song song
    intermediate_answers = []
    for report in reports:
        map_prompt = f"Phân tích báo cáo cộng đồng sau theo câu hỏi: {query}\nBÁO CÁO: {report.summary}"
        ans = llm.generate(map_prompt, temperature=0.0)
        if ans.strip():
            intermediate_answers.append(ans)
            
    # 3. Reduce Step: Tổng hợp các câu trả lời trung gian thành báo cáo toàn diện duy nhất
    reduce_prompt = f"Tổng hợp các phát hiện sau thành câu trả lời hoàn chỉnh cho câu hỏi '{query}':\n" + "\n---\n".join(intermediate_answers)
    final_answer = llm.generate(reduce_prompt, temperature=0.1)
    
    return {"answer": final_answer, "communities_consulted": len(reports)}
```

---

### 5.6. Gợi ý Sản phẩm Thông minh trên Đồ thị Tri thức (Graph-based Recommendation)

GraphRAG nâng cấp thuật toán gợi ý sản phẩm không chỉ dựa trên embedding thô mà dựa trên **Cấu trúc Đồ thị Mua sắm & Tương thích**:

$$\text{Score}(P_i) = w_1 \cdot \text{VectorSim}(P_i, \text{Intent}) + w_2 \cdot \text{GraphCentrality}(P_i, \text{CustomerContext}) + w_3 \cdot \text{CoPurchaseFreq}(P_i, \text{History})$$

- $\text{GraphCentrality}$: Độ đo khoảng cách ngắn nhất trên đồ thị giữa sản phẩm $P_i$ và ngành nghề/phân khúc của khách hàng.
- $\text{CoPurchaseFreq}$: Trọng số cạnh `PURCHASED_TOGETHER` nối giữa các sản phẩm khách đã mua và $P_i$.

---

## 6. BẢNG TỔNG HỢP TOOL REGISTRY & ÁNH XẠ CODEBASE (22 TOOLS)

| # | Agent | Tên Tool | Tham số Đầu vào | Django Models Đích | Codebase Hook / Mapping | Async |
|:---|:---|:---|:---|:---|:---|:---|
| 1 | **Supervisor** | `audit_agent_action` | `agent_id, action_payload, deal_id, signal_name` | `quality.TransactionQualityEvent` | `crm/site/dealadmin.py:497` | No |
| 2 | **Supervisor** | `trigger_circuit_breaker` | `agent_id, reason, severity` | Agent Runtime + `quality.TransactionQualityEvent` | `common/models.py:140 (Reminder)` | No |
| 3 | **Orchestrator** | `dispatch_to_subagent` | `target_agent, action, params, priority` | Multi-Agent Dispatcher | `webcrm/urls.py` | Yes |
| 4 | **Orchestrator** | `get_session_context` | `user_id` | `common.UserProfile`, `Department` | `common/models.py:247` | No |
| 5 | **GraphRAG Svc**| `graphrag_local_search` | `query, top_entities, max_hops` | `help.Paragraph`, Graph Store, ChromaDB | `help/models.py:18` | No |
| 6 | **GraphRAG Svc**| `graphrag_global_search` | `query, community_level` | Community Reports, Graph Store | `help/models.py:18` | No |
| 7 | **GraphRAG Svc**| `recommend_products_graph`| `user_id, intent_text, company_id` | `crm.Product`, `crm.Output`, `crm.Deal` | `crm/models/product.py:12` | No |
| 8 | **Operations** | `deduplicate_counterparty` | `data_payload` | `crm.Company/Contact/Lead` + ChromaDB | `crm/models/request.py:172` | No |
| 9 | **Operations** | `execute_deal_transition` | `deal_id, target_stage_id, closing_reason_id` | `crm.Deal`, `crm.Stage`, `crm.ClosingReason` | `crm/site/dealadmin.py:419` | No |
| 10 | **Operations** | `analyze_sentiment` | `text_content, deal_id` | `crm.CrmEmail`, `quality.TransactionQualityEvent` | `crm/models/deal.py:162` | No |
| 11 | **Operations** | `query_crm_nlq_analytics` | `natural_question, output_format` | `analytics.*` Proxy Models | `analytics/models.py` | No |
| 12 | **Sales Intel** | `calculate_lead_score` | `lead_id` | `crm.Lead`, `crm.Request`, `crm.LeadSource` | `crm/models/lead.py:10` | No |
| 13 | **Sales Intel** | `predict_deal_win_prob` | `deal_id` | `crm.Deal`, `crm.Stage`, `crm.Payment` | `crm/models/deal.py:48` | No |
| 14 | **Task Mgmt** | `decompose_memo_to_tasks` | `memo_id, project_id, auto_assign` | `tasks.Memo`, `tasks.Task`, `TaskStage` | `tasks/models/memo.py:11` | No |
| 15 | **Task Mgmt** | `auto_assign_task` | `task_id, department_id` | `tasks.Task`, `common.Department` | `tasks/models/task.py:13` | No |
| 16 | **Omnichannel** | `send_omnichannel_message`| `recipient_id, platform, message_text, attachments` | `chat.ChatMessage`, Social Webhook Client | `chat/models.py:12` | Yes |
| 17 | **Omnichannel** | `trigger_human_handoff` | `session_id, reason, customer_summary` | `common.Reminder`, `chat.ChatMessage` | `common/models.py:140` | No |
| 18 | **Omnichannel** | `generate_smart_reply_suggestion` | `customer_message, session_context` | GraphRAG Engine, `crm.Product` | `help/models.py:18` | No |
| 19 | **Omnichannel** | `summarize_conversation_thread` | `chat_session_id, max_messages` | `chat.ChatMessage` | `chat/models.py:12` | No |
| 20 | **VoIP Agent** | `process_call_transcript` | `call_id, audio_url, caller_number, callee_number` | `voip.Connection`, `crm.Request` | `voip/views/voipwebhook.py` | Yes |
| 21 | **VoIP Agent** | `lookup_caller_crm_info` | `phone_number` | `crm.Contact`, `crm.Company`, `crm.Lead` | `common/utils/helpers.py` | No |
| 22 | **Marketing** | `generate_smart_campaign` | `segment_id, campaign_goal, tone` | `massmail.MailingOut`, `massmail.EmlMessage` | `massmail/models/email_message.py:13`| No |

---

## 7. HẠ TẦNG KỸ THUẬT, GRAPH/VECTOR DATABASE & WEBHOOK GATEWAY

### 7.1. Kiến trúc Hạ tầng Phân tầng

```
┌─────────────────────────────────────────────────────────────┐
│                      CLIENT LAYER                            │
│   Next.js SPA │ Mobile App │ Django Admin (Legacy Console)   │
└──────────────────────────────┬──────────────────────────────┘
                               │ REST / WebSocket
                               ▼
┌─────────────────────────────────────────────────────────────┐
│                  API LAYER (Django Ninja)                   │
│   /api/v1/orchestrator  │  /api/v1/graphrag     │  /api/v1/omni
│   Authentication: JWT   │  Rate Limiting        │  CORS     │
└──────────────────────────────┬──────────────────────────────┘
                               │
               ┌───────────────┼───────────────┐
               ▼               ▼               ▼
      ┌────────────────┐┌─────────────┐┌───────────────┐
      │  Agent Runtime ││   Celery    ││   WebSocket   │
      │  (ReAct Loop)  ││Worker (Redis││(Channels-Redis│
      └────────┬───────┘└──────┬──────┘└───────┬───────┘
               │               │               │
               ▼               ▼               ▼
┌─────────────────────────────────────────────────────────────┐
│                     SERVICE LAYER                           │
│   Django ORM Service │ GraphRAG Engine │ Tool Registry      │
└──────────────────────────────┬──────────────────────────────┘
                               │
               ┌───────────────┼───────────────┐
               ▼               ▼               ▼
      ┌────────────────┐┌─────────────┐┌───────────────┐
      │   PostgreSQL   ││  GraphRAG   ││ ChromaDB &    │
      │  (Relational)  ││ (KG + Leiden││ Redis Broker  │
      └────────────────┘└─────────────┘└───────────────┘
```

### 7.2. Cấu hình Lưu trữ GraphRAG & Vector Stores

1. **Graph Store Engine**: Sử dụng **NetworkX / SQLite-Graph** (giai đoạn 1 zero-infra) hoặc **Kùzu Graph DB** (hiệu năng cao, nhúng cục bộ trong tiến trình Python, hỗ trợ truy vấn Cypher cực nhanh không cần server phụ).
2. **ChromaDB Collections (384D - all-MiniLM-L6-v2)**:
   - `crm_graph_entities`: Lưu vector tên và mô tả của các Thực thể trong đồ thị (cho bước tìm Seed Node).
   - `crm_community_reports`: Lưu vector tóm tắt của các Báo cáo Cộng đồng (cho Global Search).
   - `crm_document_chunks`: Lưu vector các đoạn text chunks gốc từ `help.Paragraph`.
   - `crm_contacts`, `crm_leads`, `crm_companies`: Phục vụ khử trùng lặp dữ liệu (Deduplication).

---

## 8. LỘ TRÌNH TRIỂN KHAI PHÂN KỲ & TIÊU CHÍ NGHIỆM THU

### Phase 1: API Layer, Async & GraphRAG Pipeline Indexing (Tuần 1 - 2)
- [ ] Cài đặt Django Ninja, cấu hình JWT Authentication & CORS.
- [ ] Thiết lập Celery Worker & Redis Message Broker cho các tác vụ bất đồng bộ.
- [ ] Cài đặt ChromaDB và Kùzu/NetworkX Graph Engine.
- [ ] Xây dựng Graph Indexer Pipeline: Trích xuất Entities/Relations từ `help.Paragraph` và `crm.Product`, chạy thuật toán Leiden phân cụm cộng đồng và sinh Community Reports ban đầu.
- [ ] *Tiêu chí nghiệm thu*: Đồ thị tri thức được tạo lập thành công với $\ge 200$ thực thể và $\ge 500$ quan hệ; chạy thử nghiệm Local Search và Global Search có kết quả chuẩn xác.

### Phase 2: Core Agent Governance & Runtime (Tuần 3 - 4)
- [ ] Xây dựng Lõi ReAct Loop Engine và Tool Registry.
- [ ] Triển khai **Agent 0 (Supervisor)**: Circuit Breaker, Output Guardrails, CTQS Audit Trail, Quản lý Handoff.
- [ ] Triển khai **Agent 1 (Orchestrator)**: Phân loại Intent Đa kênh, Task Dispatcher, Context Management.
- [ ] *Tiêu chí nghiệm thu*: Điều phối lệnh từ chat/webhook tới đúng sub-agent, Agent 0 chặn đứng vòng lặp vô hạn.

### Phase 3A: Triển khai Kênh Số, GraphRAG & Nghiệp vụ Cốt lõi (Tuần 5 - 8)
- [ ] **Agent 2 (GraphRAG Knowledge)**: Tích hợp hoàn chỉnh Local Search, Global Search và gợi ý sản phẩm dựa trên Đồ thị.
- [ ] **Agent 3 (Operations)**: Vector Deduplication (>0.85) + Deal Workflow + Sentiment Escalation + NLQ Analytics.
- [ ] **Agent 4 (Sales Intelligence)**: Predictive Lead Scoring (0-100) + Deal Win Probability + Next Best Action.
- [ ] **Agent 5 (Task Execution)**: Memo Decomposition + Smart Capacity Balancing + Cảnh báo trễ hạn.
- [ ] **Agent 6 (Omnichannel & Copilot)**: Social Webhook Messaging + Human Handoff Engine + Smart Reply Suggestion qua GraphRAG.
- [ ] **Agent 8 (Marketing)**: Phân khúc động + AI Copywriting + Kiểm soát hạn ngạch gửi mail.
- [ ] *Tiêu chí nghiệm thu*: 22 Tools vượt qua kiểm thử đơn vị, luồng Human Handoff chuyển giao mượt mà trong < 1 giây, GraphRAG trả lời câu hỏi đa chặng chính xác $\ge 95\%$.

### Phase 3B: Phân hệ Nâng cao Thoại VoIP Zadarma (Kế hoạch Nâng cấp Tiếp theo)
- [ ] Hoàn thiện kết nối API & Webhook Zadarma PBX.
- [ ] Triển khai **Agent 7 (VoIP Voice & Telephony Agent)**:
  - Tích hợp Whisper STT bóc băng file ghi âm cuộc gọi sau khi kết thúc.
  - Tự động tóm tắt cuộc gọi và sinh Request/Ticket trong CRM.
  - Xây dựng tính năng Real-time Screen Pop tra cứu hồ sơ khách trong < 500ms khi đổ chuông.
- [ ] *Tiêu chí nghiệm thu*: Điện thoại viên nhận cuộc gọi có popup khách hàng tức thì; kết thúc cuộc gọi hệ thống tự sinh ticket và tóm tắt chính xác.

### Phase 4: Frontend Modernization & Copilot UI (Tuần 9 - 10)
- [ ] Xây dựng Next.js SPA giao diện hiện đại kết nối REST API Django Ninja.
- [ ] Tích hợp **AI Copilot Drawer** đa năng kết nối GraphRAG hỗ trợ nhân viên trên mọi màn hình làm việc.
- [ ] Giao diện **Unified Omnichannel Inbox** (quản lý tập trung tin nhắn Zalo, Messenger, Telegram, Email).
- [ ] Giao diện **Screen Pop Widget** hiển thị cuộc gọi thoại VoIP (Phase 3B).
- [ ] Bảng Kanban Deal tương tác kéo thả thời gian thực (WebSocket).
- [ ] *Tiêu chí nghiệm thu*: Người dùng và khách hàng hoàn thành trọn vẹn chu trình tương tác đa kênh và thoại có AI hỗ trợ và chuyển giao người thật thành công.

---

## 9. TÀI LIỆU THAM KHẢO

- **Tài liệu Khảo sát Hiện trạng Codebase**: [`existing_crm_architecture_and_data_flows.md`](file:///home/nhattu/.gemini/antigravity/brain/c581369e-3586-4d53-9ccc-c229a81d367c/existing_crm_architecture_and_data_flows.md)
- **Django CRM Source Code**: `/home/nhattu/WorkSpace/MyProjects/Multi-ai-agent-with-CRM/multi-ai-agent-with-crm/`
- **Microsoft GraphRAG Research**: From Local to Global Search via Hierarchical Community Summaries (2024)
- **LightRAG Research**: Simple and Fast Retrieval-Augmented Generation with Dual-Level Graph Architecture (2024)
- **Django Ninja Docs**: Django Ninja 1.x / Pydantic v2
- **Meta Graph API & Zalo OA Docs**: Webhook Events & Messaging APIs
- **Zadarma API Docs**: Zadarma PBX Webhook & Callback APIs
