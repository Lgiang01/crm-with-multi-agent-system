<div align="right">
  <b>Tiếng Việt</b> | <a href="docs/README/README-english.md">English</a>
</div>

<div align="center">

# ⚡ Enterprise CRM with Multi-Agent AI System
### Nền Tảng Quản Trị Khách Hàng Doanh Nghiệp Tích Hợp Hệ Sinh Thái 9 AI Agent Tự Hành & Kiểm Soát An Toàn (HITL)

[![Python](https://img.shields.io/badge/Python-3.12%2B-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![Django](https://img.shields.io/badge/Django-5.x-092E20?style=flat-square&logo=django&logoColor=white)](https://www.djangoproject.com/)
[![Multi-Agent](https://img.shields.io/badge/Architecture-Decoupled_Control_Plane_%2B_LLM_Sidecar-7C3AED?style=flat-square&logo=diagram-next&logoColor=white)](docs/multi_agent_crm_upgrade_specification.md)
[![Safety Gate](https://img.shields.io/badge/Governance-Deterministic_HITL_Gated-059669?style=flat-square&logo=shield&logoColor=white)](docs/agents/agent_0_supervisor.md)
[![Database](https://img.shields.io/badge/Database-PostgreSQL_%2B_pgvector-336791?style=flat-square&logo=postgresql&logoColor=white)](docs/modules_and_dataflows.md)
[![License](https://img.shields.io/badge/License-AGPL_v3.0-E11D48?style=flat-square&logo=open-source-initiative&logoColor=white)](LICENSE)

<p align="center">
  <a href="#-crm-web-experience--ui-showcase"><b>Giao Diện Vận Hành</b></a> •
  <a href="#-system-overview"><b>Tổng Quan Hệ Thống</b></a> •
  <a href="#-architecture"><b>Kiến Trúc Multi-Agent</b></a> •
  <a href="#-bản-đồ-9-ai-agent-chuyên-biệt"><b>Bản Đồ 9 AI Agent</b></a> •
  <a href="#-bản-đồ-năng-lực-nghiệp-vụ-crm"><b>Năng Lực Nghiệp Vụ</b></a> •
  <a href="#-hướng-dẫn-cài-đặt--vận-hành"><b>Cài Đặt Nhanh</b></a> •
  <a href="#-thư-viện-tài-liệu-kỹ-thuật"><b>Tài Liệu Chi Tiết</b></a>
</p>

---

</div>

## 🛍️ Business Domain & Triết Lý Thiết Kế

**crm-with-multi-agent-system** là nền tảng Quản trị Quan hệ Khách hàng (CRM) cấp doanh nghiệp được xây dựng trên nền tảng **Python / Django**, kế thừa tính ổn định của kiến trúc nguyên khối (Monolith) và được hiện đại hóa toàn diện với **Hệ sinh thái Multi-Agent AI gồm 9 Agent chuyên biệt**, Tương tác Đa kênh Số (Omnichannel Social Messaging), Trợ lý Nhân viên Nội bộ (Staff Copilot) và Tổng đài Thoại VoIP.

Khác với các giải pháp AI tích hợp lỏng lẻo (blind wrappers), dự án được xây dựng dựa trên các **nguyên tắc bất biến (Invariants) khắt khe**:

> [!IMPORTANT]
> 1. **Django is Business Truth**: LLM Sidecar **hoàn toàn không sở hữu credential kết nối database CRM, không có ORM và không can thiệp ModelAdmin**. Mọi thay đổi dữ liệu kinh doanh đều phải đi qua Domain Services và Django Control Plane.
> 2. **Deterministic Policy & Immutable Ledger**: Agent 0 đóng vai trò chốt chặn giám sát an toàn độc lập. Mọi đề xuất hành động (`ActionProposal`) từ AI được gán khóa định danh duy nhất `(run_id, tool_call_id)` và lưu trữ bất biến trước khi được nhân viên phê duyệt.
> 3. **Lộ trình Triển khai 5 Trạng thái (Progressive Rollout)**: Mọi tính năng AI vận hành tuần tự qua 5 cấp độ:  
>    `READ_ONLY` ➔ `SHADOW` ➔ `DRAFT` ➔ `APPROVAL` ➔ `BOUNDED_AUTO`. Tuyệt đối không tự động hóa hành động rủi ro cao.
> 4. **Khử Tác Dụng Phụ Nghiệp Vụ (No Unintended Side-Effects)**: Chuyển giai đoạn Deal không bao giờ được suy diễn là đã nhận thanh toán. Việc ghi nhận thanh toán hoặc chốt Won/Lost bắt buộc cần bằng chứng xác thực và thao tác duyệt của con người.

---

## 📝 System Overview

Hệ thống được tổ chức thành 5 trụ cột kiến trúc vững chắc:

- **Core CRM Engine (Django Control Plane):** Quản lý chu trình khách hàng B2B/B2C trọn vẹn: Yêu cầu (Request), Tiềm năng (Lead), Cơ hội (Deal), Công ty (Company), Người liên hệ (Contact), Sản phẩm & Báo giá, Quản lý Thanh toán & Giao hàng. Hệ thống hỗ trợ đa tiền tệ với tỷ giá quy đổi tự động và phân quyền phòng ban nghiêm ngặt (RBAC).
- **Multi-Agent AI Ecosystem (LLM Sidecar):** Cụm 9 AI Agent chuyên biệt hoạt động trên môi trường cô lập (LangGraph / Gemini), phụ trách bóc tách ý định, truy vấn tri thức RAG, chấm điểm khách hàng tiềm năng, phát hiện khách hàng trùng lặp bằng vector ngữ nghĩa và soạn thảo phản hồi thông minh.
- **Omnichannel & Social Communications:** Tiếp nhận và đồng bộ luồng hội thoại thời gian thực qua Webhook từ Zalo Official Account, Facebook Messenger, Telegram và Web LiveChat; cơ chế chuyển giao người thật (Human Handoff) không gián đoạn khi phát hiện ý định phức tạp hoặc yêu cầu tư vấn viên.
- **VoIP Telephony & Whisper STT:** Tích hợp tổng đài ảo Zadarma PBX, tự động nhận diện danh tính người gọi khi đổ chuông (Screen Pop), bóc băng cuộc gọi âm thanh sang văn bản bằng Whisper STT và tự động tóm tắt tạo Ticket/Lead vào CRM.
- **Enterprise Operations & Collaboration:** Hệ thống quản lý công việc phân cấp (Hierarchical Tasks), quy trình phê duyệt Tờ trình nội bộ (Office Memo Workflow), khung chat nội bộ gắn liền theo ngữ cảnh từng Deal/Task, và phân hệ báo cáo phân tích phễu chuyển đổi kèm ảnh chụp doanh thu định kỳ.

---

## 🎬 CRM Web Experience & UI Showcase

Hệ thống cung cấp trải nghiệm quản trị trực quan, tốc độ phản hồi cao cùng thanh công cụ lọc đa tầng hỗ trợ xử lý hàng chục ngàn bản ghi thương mại.

<div align="center">
  <table>
    <tr>
      <td width="50%" align="center">
        <b>Đường Ống Quản Trị Cơ Hội Bán Hàng (Deals Pipeline)</b><br>
        <i>Theo dõi tiến độ giao dịch, hạn xử lý, lọc đa tầng theo phòng ban & quốc gia</i><br><br>
        <img src="docs/pics/deals_screenshot.png" alt="Deals Pipeline Dashboard" width="100%">
      </td>
      <td width="50%" align="center">
        <b>Báo Cáo Phân Tích & Ảnh Chụp Doanh Thu (Income Summary)</b><br>
        <i>Thống kê doanh thu theo xác suất, lịch sử thanh toán & biểu đồ so sánh chu kỳ</i><br><br>
        <img src="docs/pics/income_summary_screenshot.png" alt="Analytics Income Summary" width="100%">
      </td>
    </tr>
  </table>
</div>

---

## 📚 Table of Contents

1. [🛍️ Business Domain & Triết Lý Thiết Kế](#️-business-domain--triết-lý-thiết-kế)
2. [📝 System Overview](#-system-overview)
3. [🎬 CRM Web Experience & UI Showcase](#-crm-web-experience--ui-showcase)
4. [🏗️ Architecture](#️-architecture)
   - [Kiến Trúc Tổng Thể: Control Plane & LLM Sidecar](#1-kiến-trúc-tổng-thể-decoupled-control-plane--llm-sidecar)
   - [Luồng Kiểm Soát An Toàn, Phê Duyệt & Human Handoff](#2-luồng-kiểm-soát-an-toàn-phê-duyệt--human-handoff)
   - [Đường Ống Tiếp Nhận & Phân Tuyến Đa Kênh 2 Giai Đoạn](#3-đường-ống-tiếp-nhận--phân-tuyến-đa-kênh-2-giai-đoạn)
5. [🤖 Bản Đồ 9 AI Agent Chuyên Biệt](#-bản-đồ-9-ai-agent-chuyên-biệt)
6. [💼 Bản Đồ Năng Lực Nghiệp Vụ CRM](#-bản-đồ-năng-lực-nghiệp-vụ-crm)
7. [🚀 Hướng Dẫn Cài Đặt & Vận Hành](#-hướng-dẫn-cài-đặt--vận-hành)
8. [📁 Cấu Trúc Thư Mục Repository](#-cấu-trúc-thư-mục-repository)
9. [🗂️ Thư Viện Tài Liệu Kỹ Thuật](#️-thư-viện-tài-liệu-kỹ-thuật)
10. [📄 Bản Quyền & Giấy Phép](#-bản-quyền--giấy-phép)

---

## 🏗️ Architecture

### 1. Kiến Trúc Tổng Thể: Decoupled Control Plane & LLM Sidecar

Hệ thống tách biệt hoàn toàn giữa **Tầng Thực Thi Nghiệp Vụ (Django Control Plane)** và **Tầng Suy Luận Trí Tuệ (LLM Sidecar)** thông qua hợp đồng dữ liệu có phiên bản (Authenticated Versioned Contract).

```mermaid
flowchart TB
  subgraph INGRESS["Cổng Tương Tác & Ingress Layer"]
    direction LR
    OmniUser["Khách Hàng Đa Kênh<br/>(Zalo / FB / Telegram / Web)"]
    VoIPIn["Tổng Đài Thoại<br/>(Zadarma PBX)"]
    Staff["Nhân Viên / Quản Trị<br/>(Django Admin / UI)"]
  end

  subgraph DJANGO_CP["Django Control Plane (Core Truth & Safety Guard)"]
    direction TB
    Gate["Webhook Gateway & Request Intake"]
    Agent0["Agent 0: Supervisor & Sentinel<br/>• Deterministic Policy & PII Filter<br/>• CTQS Scoring & Audit Trail"]
    Agent1["Agent 1: Orchestrator Ingress<br/>• 2-Stage Intent Classification<br/>• Proposal Dispatcher & Ledger"]
    
    subgraph LEDGER["Sổ Cái Bất Biến & Nghiệp Vụ (PostgreSQL)"]
      AppProposal[("ActionProposal<br/>(run_id, tool_call_id)")]
      InvLedger[("ToolInvocation Ledger")]
      DomainSvc["Domain Services Layer<br/>(Request / Deal / Task / Lead)"]
      CRMData[("Core CRM Database<br/>PostgreSQL + pgvector")]
    end

    Gate --> Agent0
    Staff --> Agent0
    Agent0 --> Agent1
    Agent1 --> AppProposal
    AppProposal --> DomainSvc
    DomainSvc --> InvLedger
    DomainSvc --> CRMData
  end

  subgraph CONTRACT["Giao Thức Liên Lạc (Authenticated DTO Contract)"]
    direction TB
    SecContract{"JSON Schema DTO<br/>Actor Scope + Read Context<br/>No Direct DB Credentials"}
  end

  subgraph LLM_SIDECAR["LLM Sidecar (LangGraph Reasoning Engine)"]
    direction TB
    LGraph["LangGraph Workflow Runtime"]
    
    subgraph AGENTS["Các Node Năng Lực Chuyên Biệt"]
      direction TB
      A2["Agent 2: Knowledge RAG"]
      A3["Agent 3: Operations & Dedup"]
      A4["Agent 4: Sales Intelligence"]
      A5["Agent 5: Task Management"]
      A6["Agent 6: Copilot & Handoff"]
      A7["Agent 7: VoIP Telephony"]
      A8["Agent 8: Marketing & Mail"]
    end
    
    GeminiModel["Google Gemini / LLM Provider"]
    
    LGraph --> AGENTS
    AGENTS <--> GeminiModel
  end

  INGRESS --> Gate
  VoIPIn --> Gate
  Agent1 <--> SecContract <--> LGraph

  classDef ingress fill:#f8fafc,stroke:#64748b,color:#0f172a;
  classDef django fill:#eff6ff,stroke:#2563eb,color:#1e3a8a;
  classDef ledger fill:#f0fdf4,stroke:#16a34a,color:#14532d;
  classDef sidecar fill:#faf5ff,stroke:#9333ea,color:#581c87;
  classDef contract fill:#fffbeb,stroke:#d97706,color:#78350f;

  class OmniUser,VoIPIn,Staff ingress;
  class Gate,Agent0,Agent1 django;
  class AppProposal,InvLedger,DomainSvc,CRMData ledger;
  class LGraph,A2,A3,A4,A5,A6,A7,A8,GeminiModel sidecar;
  class SecContract contract;
```

---

### 2. Luồng Kiểm Soát An Toàn, Phê Duyệt & Human Handoff

Mọi đề xuất can thiệp vào dữ liệu kinh doanh đều phải tuân thủ nghiêm ngặt cỗ máy trạng thái 5 giai đoạn:

```mermaid
flowchart TD
  Event["Sự Kiện Đến (Inbound Event)"] --> Intake["Tạo Bản Ghi AgentRun (Durable Run ID)"]
  Intake --> PolicyCheck{"Agent 0 Kiểm Duyệt<br/>• Quyền Actor hợp lệ?<br/>• Có vi phạm PII / Security?<br/>• Đủ bằng chứng (Evidence)?"}

  PolicyCheck -->|Vi Phạm / Rủi Ro Cao| Blocked["Chặn Thực Thi (BLOCKED)<br/>Ghi Sổ Cái Kiểm Toán Audit Trail"]
  PolicyCheck -->|Yêu Cầu Chuyển Giao| Handoff["Tạo Hồ Sơ Human Handoff<br/>Khóa Tự Động Gửi Tin Nhắn Ngoài"]

  PolicyCheck -->|Hợp Lệ| ModeRoute{"Trạng Thái Triển Khai<br/>Của Tính Năng?"}

  ModeRoute -->|READ_ONLY| ExecRead["Trả Kết Quả Kèm Trích Dẫn Nguồn (Citations)"]
  ModeRoute -->|SHADOW| ExecShadow["Chạy Ngầm Đánh Giá Hiệu Năng (Shadow Metric)"]
  ModeRoute -->|DRAFT| ExecDraft["Soạn Bản Nháp (Draft) Cho Nhân Viên Xem"]
  ModeRoute -->|APPROVAL| HumanReview{"Nhân Viên Có Quyền<br/>Phê Duyệt Đề Xuất?"}

  HumanReview -->|Từ Chối| Rejected["Hủy Đề Xuất (REJECTED)"]
  HumanReview -->|Chấp Thuận| AtomicClaim["Atomic Claim Duy Nhất<br/>Khóa Ngăn Double-Execution"]

  AtomicClaim --> DomainExec["Thực Thi Qua Django Domain Service"]
  DomainExec --> SuccessGate{"Thành Công?"}
  SuccessGate -->|Thành Công| Completed["Ghi Nhận COMPLETED Vào ToolInvocation"]
  SuccessGate -->|Mơ Hồ / Quá Giờ| Attention["Đưa Vào Hàng Đợi NEEDS_ATTENTION<br/>Tuyệt Đối Không Retry Tự Động"]

  classDef start fill:#f8fafc,stroke:#475569,color:#0f172a;
  classDef check fill:#fffbeb,stroke:#d97706,color:#78350f;
  classDef safe fill:#f0fdf4,stroke:#16a34a,color:#14532d;
  classDef danger fill:#fef2f2,stroke:#dc2626,color:#7f1d1d;
  classDef flow fill:#eff6ff,stroke:#2563eb,color:#1e3a8a;

  class Event,Intake start;
  class PolicyCheck,ModeRoute,HumanReview,SuccessGate check;
  class ExecRead,ExecShadow,ExecDraft,AtomicClaim,DomainExec,Completed safe;
  class Blocked,Handoff,Rejected danger;
  class Attention flow;
```

---

### 3. Đường Ống Tiếp Nhận & Phân Tuyến Đa Kênh 2 Giai Đoạn

Đảm bảo độ trễ thấp nhất cho các yêu cầu thông thường và phân luồng thông minh cho các tác vụ nghiệp vụ phức tạp:

```mermaid
flowchart LR
  subgraph CHANNELS["Đa Kênh Tương Tác"]
    Zalo["Zalo OA"]
    FB["Facebook Messenger"]
    Tele["Telegram Bot"]
    Web["Web LiveChat"]
  end

  subgraph STAGE1["Giai Đoạn 1: Deterministic Triage (Cực Nhanh)"]
    IdempCheck{"Kiểm Tra Trùng Lặp<br/>Idempotency Key"}
    HeuristicRegex["Phân Tích Cú Pháp & Regex<br/>(Tra cứu Ticket, Tra cứu Đơn)"]
    DirectReply["Phản Hồi Tức Thì (Sub-50ms)"]
  end

  subgraph STAGE2["Giai Đoạn 2: Semantic Intent Routing (LLM)"]
    SidecarRouter["Agent 1 Ingress Router<br/>Phân Tích Ý Định & Thực Thể"]
    CSDesk["Agent 2: Dịch Vụ Khách Hàng (FAQ/RAG)"]
    SalesDesk["Agent 4: Tư Vấn Bán Hàng & Chốt Deal"]
    StaffDesk["Agent 6: Copilot & Hỗ Trợ Nhân Viên"]
  end

  CHANNELS --> IdempCheck
  IdempCheck -->|Sự Kiện Cũ| Ignore["Bỏ Qua Trùng Lặp"]
  IdempCheck -->|Hợp Lệ| HeuristicRegex
  HeuristicRegex -->|Khớp Cú Pháp Chuẩn| DirectReply
  HeuristicRegex -->|Cần Suy Luận| SidecarRouter

  SidecarRouter -->|Hỏi Giá / Thông Tin SP| CSDesk
  SidecarRouter -->|Nhu Cầu Báo Giá / Mua Hàng| SalesDesk
  SidecarRouter -->|Hỗ Trợ Kỹ Thuật Phức Tạp| StaffDesk

  classDef chan fill:#f1f5f9,stroke:#64748b,color:#0f172a;
  classDef fast fill:#ecfdf5,stroke:#059669,color:#064e3b;
  classDef slow fill:#f5f3ff,stroke:#7c3aed,color:#3b0764;

  class Zalo,FB,Tele,Web chan;
  class IdempCheck,HeuristicRegex,DirectReply,Ignore fast;
  class SidecarRouter,CSDesk,SalesDesk,StaffDesk slow;
```

---

## 🤖 Bản Đồ 9 AI Agent Chuyên Biệt

Bảng ma trận năng lực và ranh giới an toàn của 9 AI Agent trong hệ thống:

| ID | Tên Agent & Trách Nhiệm | Trạng Thái Ban Đầu | Ranh Giới An Toàn Bất Biến (Permanent Boundary) | Đặc Tả Kỹ Thuật |
|:---|:---|:---:|:---|:---:|
| **Agent 0** | **Supervisor & Sentinel Agent**<br>Giám sát an toàn, kiểm duyệt PII, chấm điểm CTQS, quản trị chuyển giao người thật | `DETERMINISTIC` | Chỉ ghi nhận audit và chặn rủi ro; tuyệt đối không trực tiếp can thiệp dữ liệu kinh doanh. | [Chi tiết ➔](docs/agents/agent_0_supervisor.md) |
| **Agent 1** | **Orchestrator & Omnichannel Router**<br>Phân loại ý định 2 giai đoạn, bóc tách thực thể và điều phối tác vụ | `SHADOW` | Chỉ đề xuất phân tuyến; không tự ý tạo hành động ngoài danh mục tool đã đăng ký. | [Chi tiết ➔](docs/agents/agent_1_orchestrator.md) |
| **Agent 2** | **Customer Service & Knowledge Agent**<br>Truy vấn tri thức RAG 4 bước, đối soát chính sách và gợi ý sản phẩm | `READ_ONLY` | Chỉ trả về thông tin có trích dẫn nguồn (citations) từ kho tài liệu đã được kiểm duyệt. | [Chi tiết ➔](docs/agents/agent_2_graphrag_knowledge.md) |
| **Agent 3** | **Operations & Workflow Agent**<br>Khử trùng lặp thực thể bằng vector, chuyển giai đoạn Deal và phân tích NLQ | `APPROVAL` | Đính kèm / gộp khách hàng hoặc đổi trạng thái Deal bắt buộc phải có nhân viên phê duyệt. | [Chi tiết ➔](docs/agents/agent_3_operations.md) |
| **Agent 4** | **Lead & Sales Intelligence Agent**<br>Chấm điểm khách hàng tiềm năng, dự báo tỷ lệ thắng và đề xuất Next-Best-Action | `READ_ONLY` | Chỉ giải thích yếu tố thúc đẩy điểm số; không tự động sửa đổi nhãn hay ghi đè dữ liệu CRM. | [Chi tiết ➔](docs/agents/agent_4_sales_intelligence.md) |
| **Agent 5** | **Task & Workflow Execution Agent**<br>Bóc tách công việc từ Tờ trình (Memo), cân đối tải và cảnh báo trễ hạn | `DRAFT` | Chỉ tạo công việc ở trạng thái nháp; quản lý phụ trách xác nhận trước khi giao việc. | [Chi tiết ➔](docs/agents/agent_5_task_management.md) |
| **Agent 6** | **Omnichannel Messaging & Copilot**<br>Tương tác đa kênh 24/7, gợi ý câu trả lời thông minh (Smart Reply) cho nhân viên | `DRAFT` | Nhân viên phải trực tiếp bấm gửi tin nhắn cho khách hàng; không tự động gửi ngoài. | [Chi tiết ➔](docs/agents/agent_6_omnichannel_copilot.md) |
| **Agent 7** | **VoIP Telephony & Whisper STT**<br>Screen pop danh tính người gọi, bóc băng cuộc gọi và tạo Ticket tự động | `PHASE 3B` | Bóc băng và tóm tắt cuộc gọi chỉ tạo bản ghi nháp để điện thoại viên xác nhận. | [Chi tiết ➔](docs/agents/agent_7_voip_telephony.md) |
| **Agent 8** | **Marketing & Massmail Agent**<br>Phân khúc tệp gửi mail động, hỗ trợ viết nội dung và kiểm soát hạn ngạch tránh spam | `DRAFT` | Đóng băng snapshot danh sách người nhận và nội dung thư; gửi đi cần duyệt thủ công. | [Chi tiết ➔](docs/agents/agent_8_marketing.md) |

---

## 💼 Bản Đồ Năng Lực Nghiệp Vụ CRM

Hệ thống cung cấp bộ công cụ quản trị hoàn chỉnh phục vụ toàn diện các phòng ban trong doanh nghiệp:

<div align="center">
  <table>
    <thead>
      <tr>
        <th width="25%">🎯 Bán Hàng & Khách Hàng</th>
        <th width="25%">📋 Công Việc & Tờ Trình</th>
        <th width="25%">💬 Đa Kênh & Tiếp Thị</th>
        <th width="25%">📊 Tài Chính & Báo Cáo</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td valign="top">
          • <b>Quản lý Yêu cầu (Request)</b>: Tiếp nhận tự động từ Web, Mail, Zalo, FB.<br>
          • <b>Đường ống Cơ hội (Deals)</b>: Quản lý theo từng bước (Kanban / List).<br>
          • <b>Cơ sở dữ liệu B2B/B2C</b>: Cấu trúc Công ty, Chi nhánh & Danh bạ liên hệ.<br>
          • <b>Quản lý Sản phẩm</b>: Bảng giá, nhóm hàng & catalog sản phẩm dịch vụ.<br>
          • <b>Khử trùng lặp tự động</b>: Nhận diện khách hàng qua Email/SĐT/Tên.
        </td>
        <td valign="top">
          • <b>Quản lý Công việc phân cấp</b>: Phân công nhiệm vụ, thời hạn, ưu tiên.<br>
          • <b>Tờ trình nội bộ (Office Memo)</b>: Trình duyệt ngân sách, chính sách, đề xuất.<br>
          • <b>Nghị quyết (Resolutions)</b>: Lưu vết kết luận phê duyệt của cấp lãnh đạo.<br>
          • <b>Khung chat theo ngữ cảnh</b>: Trao đổi riêng biệt trong từng Deal/Task.<br>
          • <b>Lịch nhắc việc cá nhân</b>: Hẹn giờ thông báo cuộc gọi & công việc.
        </td>
        <td valign="top">
          • <b>Mạng xã hội Đa kênh</b>: Tích hợp Zalo OA, Messenger, Telegram.<br>
          • <b>Tổng đài Thoại Zadarma</b>: Tự động ghi âm & nhận diện cuộc gọi đến.<br>
          • <b>Email Marketing hàng loạt</b>: Quản lý hàng đợi gửi, danh sách từ chối.<br>
          • <b>Bộ lọc Spam thông minh</b>: Tự động ngăn chặn tên miền giả mạo.<br>
          • <b>Cơ sở tri thức Help Online</b>: Hướng dẫn nghiệp vụ tích hợp sẵn.
        </td>
        <td valign="top">
          • <b>Đa tiền tệ linh hoạt</b>: Tự động quy đổi tỷ giá theo đồng tiền cơ sở.<br>
          • <b>Hóa đơn & Thanh toán</b>: Đối soát các đợt thanh toán theo Deal.<br>
          • <b>Lệnh xuất hàng (Shipment)</b>: Quản lý đóng gói và giao hàng.<br>
          • <b>Ảnh chụp doanh thu định kỳ</b>: Lưu trữ snapshot doanh thu hàng tháng.<br>
          • <b>Phễu chuyển đổi (Funnel)</b>: Báo cáo tỷ lệ rớt deal qua từng giai đoạn.
        </td>
      </tr>
    </tbody>
  </table>
</div>

---

## 🚀 Hướng Dẫn Cài Đặt & Vận Hành

### Yêu Cầu Môi Trường
* **Hệ điều hành:** Linux (Ubuntu 22.04+ / Debian 12+) hoặc macOS / WSL2
* **Python:** 3.12+ (hỗ trợ tối ưu trên 3.12 và 3.13)
* **Cơ sở dữ liệu:** PostgreSQL 14+ (khuyến nghị cho môi trường sản xuất) hoặc SQLite (cho phát triển nhanh)
* **Hàng đợi & Bộ nhớ đệm:** Redis 7+ (phục vụ Celery và Agent background tasks)

### Cài Đặt Nhanh Trong 5 Bước

```bash
# 1. Sao chép kho mã nguồn
git clone https://github.com/NotJimmy97/crm-with-multi-agent-system.git
cd crm-with-multi-agent-system

# 2. Khởi tạo và kích hoạt môi trường ảo Python
python3 -m venv .venv
source .venv/bin/activate

# 3. Cập nhật pip và cài đặt phụ thuộc
pip install --upgrade pip
pip install -r requirements.txt

# 4. Khởi tạo cơ sở dữ liệu và thực hiện migration
python manage.py migrate

# 5. Tạo tài khoản quản trị cao cấp (Superuser)
python manage.py createsuperuser
```

### Khởi Chạy Máy Chủ Phát Triển

```bash
# Khởi chạy máy chủ Django CRM
python manage.py runserver 0.0.0.0:8000
```

> [!TIP]
> Truy cập giao diện quản trị trung tâm tại: `http://127.0.0.1:8000/admin/`  
> Đăng nhập bằng tài khoản Quản trị vừa tạo để bắt đầu cấu hình danh mục sản phẩm, người dùng và phòng ban.

<details>
<summary><b>🔧 Cấu hình biến môi trường nâng cao (.env)</b></summary>

Tạo tệp `.env` tại thư mục gốc của dự án để cấu hình các dịch vụ mở rộng:

```ini
# Cấu hình Django Core
DEBUG=True
SECRET_KEY=your-super-secret-django-key
ALLOWED_HOSTS=127.0.0.1,localhost

# Cấu hình Cơ sở dữ liệu (PostgreSQL)
# DATABASE_URL=postgres://crm_user:crm_password@localhost:5432/crm_db

# Cấu hình Redis & Celery
REDIS_URL=redis://localhost:6379/0

# Cấu hình Khóa API LLM (Google Gemini)
GEMINI_API_KEY=your_gemini_api_key_here

# Cấu hình Webhook Tổng Đài Zadarma
ZADARMA_API_KEY=your_zadarma_api_key
ZADARMA_API_SECRET=your_zadarma_api_secret
```
</details>

---

## 📁 Cấu Trúc Thư Mục Repository

```txt
├── analytics/         # Phân hệ Báo cáo: Thống kê phễu chuyển đổi & ảnh chụp doanh thu định kỳ
├── chat/              # Phân hệ Chat: Khung trao đổi nội bộ gắn liền với từng Deal hoặc Task
├── common/            # Phân hệ Dùng chung: Base models, phân quyền phòng ban, nhắc việc & tệp tin
├── crm/               # Phân hệ CRM Lõi: Request, Lead, Contact, Company, Deal, Payment, Shipment
├── docs/              # Tài liệu Kỹ thuật Toàn diện: Đặc tả 9 Agent, luồng dữ liệu & kiến trúc
│   ├── agents/        # Tài liệu đặc tả kỹ thuật chi tiết của từng Agent (Agent 0 -> Agent 8)
│   ├── pics/          # Ảnh chụp màn hình giao diện thực tế và tư liệu đồ họa
│   └── site/          # Tài liệu hướng dẫn sử dụng cho từng vai trò người dùng CRM
├── help/              # Phân hệ Hỗ trợ: Cơ sở tri thức tích hợp & tài liệu hướng dẫn trực tuyến
├── locale/            # Đa ngôn ngữ: Hơn 20 ngôn ngữ giao diện (Bản dịch tiếng Việt chuẩn hóa)
├── massmail/          # Phân hệ Email Marketing: Chiến dịch gửi thư hàng loạt, quản lý mẫu & danh sách hủy
├── quality/           # Phân hệ Chất lượng: Đánh giá tín hiệu giao dịch thương mại (CTQS Engine)
├── settings/          # Phân hệ Cài đặt: Danh sách đen email/công ty & cấu hình tham số hệ thống
├── tasks/             # Phân hệ Công việc: Quản lý công việc phân cấp, dự án & quy trình Tờ trình (Memo)
├── voip/              # Phân hệ Tổng đài: Tích hợp tổng đài ảo Zadarma, Webhook & điều hướng cuộc gọi
└── webcrm/            # Cấu hình Gốc Django: Định tuyến URL tập trung, thiết lập WSGI/ASGI & Settings
```

---

## 🗂️ Thư Viện Tài Liệu Kỹ Thuật

Toàn bộ hệ thống tài liệu và đặc tả kỹ thuật được quản lý tập trung và liên kết trực tiếp:

### 1. Đặc Tả Kiến Trúc & Luồng Dữ Liệu Multi-Agent (TARGET)
| Hạng Mục Tài Liệu | Nội Dung Bao Phủ | Liên Kết |
|:---|:---|:---:|
| **Master Upgrade Specification** | Kiến trúc nâng cấp tổng thể, bài học từ RecSys-MLops, quyết định phân tầng Control Plane và LLM Sidecar | [Xem tài liệu ➔](docs/multi_agent_crm_upgrade_specification.md) |
| **Modules, Dataflows & Contracts** | Khảo sát mô hình hiện tại (AS-IS), thiết kế mục tiêu (TARGET), cấu trúc hợp đồng DTO và sự kiện | [Xem tài liệu ➔](docs/modules_and_dataflows.md) |
| **Personas & Use Cases** | Ma trận 18 ca sử dụng, ánh xạ vai trò thực tế vào quyền Django, cổng kiểm thử Acceptance Gates | [Xem tài liệu ➔](docs/personas_and_use_cases.md) |

### 2. Tài Liệu Phân Hệ CRM Nền Tảng (AS-IS Core CRM)
| Hạng Mục Tài Liệu | Nội Dung Bao Phủ | Liên Kết |
|:---|:---|:---:|
| **Core CRM Index** | Bản đồ điều hướng toàn bộ tài liệu các phân hệ CRM nền tảng hiện hữu | [Khám phá phân hệ ➔](docs/core-crm/README.md) |
| **CRM System Overview** | Tổng quan các tính năng nền tảng của hệ thống CRM, bộ lọc nâng cao, phân quyền và điều hướng | [Xem tài liệu ➔](docs/core-crm/crm_system_overview.md) |
| **Installation & Configuration** | Hướng dẫn triển khai chi tiết cho môi trường Linux, cấu hình NGINX, Gunicorn, PostgreSQL và Redis | [Xem tài liệu ➔](docs/core-crm/installation_and_configuration_guide.md) |
| **User Guide** | Cẩm nang hướng dẫn người dùng cuối toàn diện cho các vai trò vận hành | [Xem tài liệu ➔](docs/core-crm/django-crm_user_guide.md) |

### 3. Đặc Tả Chi Tiết 9 AI Agent
| Agent | Tên Gọi & Trách Nhiệm | Hồ Sơ Đặc Tả |
|:---|:---|:---:|
| **Agent 0** | Giám sát An toàn, Kiểm duyệt PII & Chấm điểm Giao dịch (CTQS) | [docs/agents/agent_0_supervisor.md](docs/agents/agent_0_supervisor.md) |
| **Agent 1** | Điều phối Trung tâm & Phân tuyến Tin nhắn Đa kênh 2 giai đoạn | [docs/agents/agent_1_orchestrator.md](docs/agents/agent_1_orchestrator.md) |
| **Agent 2** | Dịch vụ Khách hàng & Truy vấn Tri thức Hybrid RAG 4 bước | [docs/agents/agent_2_graphrag_knowledge.md](docs/agents/agent_2_graphrag_knowledge.md) |
| **Agent 3** | Vận hành Nghiệp vụ, Khử trùng lặp Khách hàng & Phân tích NLQ | [docs/agents/agent_3_operations.md](docs/agents/agent_3_operations.md) |
| **Agent 4** | Trí tuệ Bán hàng, Chấm điểm Lead Dự đoán & Next Best Action | [docs/agents/agent_4_sales_intelligence.md](docs/agents/agent_4_sales_intelligence.md) |
| **Agent 5** | Quản lý Công việc & Tự động Bóc tách Tác vụ từ Tờ trình (Memo) | [docs/agents/agent_5_task_management.md](docs/agents/agent_5_task_management.md) |
| **Agent 6** | Mạng xã hội Đa kênh 24/7 & Trợ lý Soạn thảo Cho Nhân viên (Copilot) | [docs/agents/agent_6_omnichannel_copilot.md](docs/agents/agent_6_omnichannel_copilot.md) |
| **Agent 7** | Tổng đài Thoại VoIP Zadarma & Bóc băng Cuộc gọi Whisper STT | [docs/agents/agent_7_voip_telephony.md](docs/agents/agent_7_voip_telephony.md) |
| **Agent 8** | Tiếp thị Thông minh, Phân khúc Tệp Động & Email Marketing Hàng loạt | [docs/agents/agent_8_marketing.md](docs/agents/agent_8_marketing.md) |

---

## 📄 Bản Quyền & Giấy Phép

Mã nguồn của dự án được phân phối chính thức theo giấy phép **GNU Affero General Public License v3.0 (AGPL-3.0)**.  
Chi tiết đầy đủ về các điều khoản phân phối và phát triển kế thừa xin xem tại tệp [LICENSE](LICENSE).

* **crm-with-multi-agent-system** © 2026 Jimmy ([@NotJimmy97](https://github.com/NotJimmy97)).
* Kế thừa và phát triển từ nền tảng mã nguồn mở Django-CRM, © 2024-2026 Vadym Kharchenko.

---

<div align="center">
  <sub>Xây dựng với niềm đam mê dành cho AI Tự Hành & Kiến Trúc Phần Mềm Doanh Nghiệp Bền Vững.</sub>
</div>
