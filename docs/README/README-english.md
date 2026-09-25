<div align="right">
  <a href="../../README.md">Tiếng Việt</a> | <b>English</b>
</div>

<div align="center">

# ⚡ Enterprise CRM with Multi-Agent AI System
### Next-Generation Enterprise CRM Platform Powered by an Autonomous 9-Agent Multi-AI Ecosystem & Human-in-the-Loop Governance

[![Python](https://img.shields.io/badge/Python-3.12%2B-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![Django](https://img.shields.io/badge/Django-5.x-092E20?style=flat-square&logo=django&logoColor=white)](https://www.djangoproject.com/)
[![Multi-Agent](https://img.shields.io/badge/Architecture-Decoupled_Control_Plane_%2B_LLM_Sidecar-7C3AED?style=flat-square&logo=diagram-next&logoColor=white)](../multi_agent_crm_upgrade_specification.md)
[![Safety Gate](https://img.shields.io/badge/Governance-Deterministic_HITL_Gated-059669?style=flat-square&logo=shield&logoColor=white)](../agents/agent_0_supervisor.md)
[![Database](https://img.shields.io/badge/Database-PostgreSQL_%2B_pgvector-336791?style=flat-square&logo=postgresql&logoColor=white)](../modules_and_dataflows.md)
[![License](https://img.shields.io/badge/License-AGPL_v3.0-E11D48?style=flat-square&logo=open-source-initiative&logoColor=white)](../../LICENSE)

<p align="center">
  <a href="#-crm-web-experience--ui-showcase"><b>UI Showcase</b></a> •
  <a href="#-system-overview"><b>System Overview</b></a> •
  <a href="#-architecture"><b>Architecture</b></a> •
  <a href="#-9-specialized-ai-agents-topology"><b>9 AI Agents</b></a> •
  <a href="#-core-crm-business-capabilities"><b>Capabilities</b></a> •
  <a href="#-quickstart--installation"><b>Quickstart</b></a> •
  <a href="#-technical-documentation-library"><b>Documentation</b></a>
</p>

---

</div>

## 🛍️ Business Domain & Design Philosophy

**crm-with-multi-agent-system** is an enterprise-grade Customer Relationship Management (CRM) platform built on **Python / Django**, modernizing proven monolithic reliability with an autonomous **9-Agent Multi-AI Architecture**, Omnichannel Social Messaging, Staff Copilot, and VoIP Telephony.

Unlike superficial AI wrappers, this system is engineered around **strict architectural invariants**:

> [!IMPORTANT]
> 1. **Django is Business Truth**: The LLM Sidecar **holds no direct database credentials, ORM models, or ModelAdmin access**. All business mutations must flow through verified Django Domain Services.
> 2. **Deterministic Policy & Immutable Ledger**: Agent 0 operates as an independent safety sentinel. Every AI action proposal (`ActionProposal`) is bound to a unique `(run_id, tool_call_id)` and immutably recorded before staff approval.
> 3. **5-State Progressive Rollout**: Capabilities advance systematically through five distinct operational gates:  
>    `READ_ONLY` ➔ `SHADOW` ➔ `DRAFT` ➔ `APPROVAL` ➔ `BOUNDED_AUTO`. High-risk operations are never automated blindly.
> 4. **Zero Unintended Side-Effects**: Updating a deal stage never infers payment receipt. Recording payments and closing deals as Won/Lost strictly require explicit human confirmation and immutable audit evidence.

---

## 📝 System Overview

The system is structured across 5 core pillars:

- **Core CRM Engine (Django Control Plane):** End-to-end B2B/B2C lifecycle management covering Requests, Leads, Deals, Companies, Contacts, Product Catalogs, Invoicing, Payments, and Shipments with automated multi-currency conversion and strict departmental RBAC.
- **Multi-Agent AI Ecosystem (LLM Sidecar):** 9 specialized agents operating in an isolated runtime (LangGraph / Gemini), handling two-stage intent classification, Hybrid RAG knowledge retrieval, predictive lead scoring, semantic vector deduplication, and contextual drafts.
- **Omnichannel & Social Messaging:** Real-time bi-directional webhook integrations with Zalo OA, Facebook Messenger, Telegram, and Web LiveChat, backed by seamless Human Handoff (HITL) whenever complex inquiries or human intervention is required.
- **VoIP Telephony & Whisper STT:** Integrated Zadarma PBX with instant Caller ID screen pops, Whisper speech-to-text call transcription, automated audio summarization, and ticket generation.
- **Enterprise Operations & Collaboration:** Hierarchical task management, executive Office Memo approval workflows, contextual chat tied to deals and tasks, and conversion analytics with periodic financial snapshots.

---

## 🎬 CRM Web Experience & UI Showcase

The platform delivers a responsive management interface with multi-level filtering capable of managing tens of thousands of commercial records.

<div align="center">
  <table>
    <tr>
      <td width="50%" align="center">
        <b>Commercial Deals Pipeline Dashboard</b><br>
        <i>Real-time transaction tracking, deadlines, and multi-tier department filtering</i><br><br>
        <img src="../pics/deals_screenshot.png" alt="Deals Pipeline Dashboard" width="100%">
      </td>
      <td width="50%" align="center">
        <b>Analytics Engine & Income Snapshots</b><br>
        <i>Probability-weighted revenue forecasting, payment history, and period comparisons</i><br><br>
        <img src="../pics/income_summary_screenshot.png" alt="Analytics Income Summary" width="100%">
      </td>
    </tr>
  </table>
</div>

---

## 📚 Table of Contents

1. [🛍️ Business Domain & Design Philosophy](#️-business-domain--design-philosophy)
2. [📝 System Overview](#-system-overview)
3. [🎬 CRM Web Experience & UI Showcase](#-crm-web-experience--ui-showcase)
4. [🏗️ Architecture](#️-architecture)
   - [Overall Architecture: Decoupled Control Plane & LLM Sidecar](#1-overall-architecture-decoupled-control-plane--llm-sidecar)
   - [Safety Gating, Approval & Human Handoff Workflow](#2-safety-gating-approval--human-handoff-workflow)
   - [Two-Stage Inbound Triage & Routing Pipeline](#3-two-stage-inbound-triage--routing-pipeline)
5. [🤖 9 Specialized AI Agents Topology](#-9-specialized-ai-agents-topology)
6. [💼 Core CRM Business Capabilities](#-core-crm-business-capabilities)
7. [🚀 Quickstart & Installation](#-quickstart--installation)
8. [📁 Repository Anatomy](#-repository-anatomy)
9. [🗂️ Technical Documentation Library](#️-technical-documentation-library)
10. [📄 License & Credits](#-license--credits)

---

## 🏗️ Architecture

### 1. Overall Architecture: Decoupled Control Plane & LLM Sidecar

The architecture strictly isolates **Business Truth (Django Control Plane)** from **Reasoning (LLM Sidecar)** via an authenticated, versioned contract.

```mermaid
flowchart TB
  subgraph INGRESS["Ingress & Interaction Layer"]
    direction LR
    OmniUser["Omnichannel Customers<br/>(Zalo / FB / Telegram / Web)"]
    VoIPIn["Telephony PBX<br/>(Zadarma Webhooks)"]
    Staff["Staff & Operations<br/>(Django Admin / UI)"]
  end

  subgraph DJANGO_CP["Django Control Plane (Core Truth & Safety Guard)"]
    direction TB
    Gate["Webhook Gateway & Request Intake"]
    Agent0["Agent 0: Supervisor & Sentinel<br/>• Deterministic Policy & PII Redaction<br/>• CTQS Audit & Safety Guardrails"]
    Agent1["Agent 1: Orchestrator Ingress<br/>• 2-Stage Intent Classification<br/>• Proposal Dispatcher & Ledger"]
    
    subgraph LEDGER["Immutable Ledger & Business Truth (PostgreSQL)"]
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

  subgraph CONTRACT["Contract Layer (Authenticated DTO)"]
    direction TB
    SecContract{"JSON Schema DTO<br/>Actor Scope + Read Context<br/>Zero DB Credentials"}
  end

  subgraph LLM_SIDECAR["LLM Sidecar (LangGraph Reasoning Engine)"]
    direction TB
    LGraph["LangGraph Workflow Runtime"]
    
    subgraph AGENTS["Specialized Capability Nodes"]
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

### 2. Safety Gating, Approval & Human Handoff Workflow

Every mutation proposed by AI passes through an audited state machine:

```mermaid
flowchart TD
  Event["Inbound Event Received"] --> Intake["Create AgentRun Record (Durable Run ID)"]
  Intake --> PolicyCheck{"Agent 0 Evaluation<br/>• Actor Scope Authorized?<br/>• PII / Security Cleared?<br/>• Source Evidence Verified?"}

  PolicyCheck -->|Violation / High Risk| Blocked["Halt Execution (BLOCKED)<br/>Record Audit Trail"]
  PolicyCheck -->|Escalation Required| Handoff["Open Human Handoff Case<br/>Disable External Auto-Messaging"]

  PolicyCheck -->|Policy Passed| ModeRoute{"Capability Rollout State?"}

  ModeRoute -->|READ_ONLY| ExecRead["Return Cited Result with Citations"]
  ModeRoute -->|SHADOW| ExecShadow["Execute Shadow Telemetry & Metrics"]
  ModeRoute -->|DRAFT| ExecDraft["Generate Internal Staff Draft"]
  ModeRoute -->|APPROVAL| HumanReview{"Authorized Staff<br/>Approves Proposal?"}

  HumanReview -->|Reject| Rejected["Mark Proposal REJECTED"]
  HumanReview -->|Approve| AtomicClaim["Atomic Claim (Prevent Double Execution)"]

  AtomicClaim --> DomainExec["Execute via Django Domain Service"]
  DomainExec --> SuccessGate{"Execution Success?"}
  SuccessGate -->|Pass| Completed["Log COMPLETED to ToolInvocation Ledger"]
  SuccessGate -->|Timeout / Ambiguous| Attention["Move to NEEDS_ATTENTION Queue<br/>Never Blindly Retry"]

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

### 3. Two-Stage Inbound Triage & Routing Pipeline

```mermaid
flowchart LR
  subgraph CHANNELS["Inbound Channels"]
    Zalo["Zalo OA"]
    FB["Facebook Messenger"]
    Tele["Telegram Bot"]
    Web["Web LiveChat"]
  end

  subgraph STAGE1["Stage 1: Deterministic Triage (Sub-50ms)"]
    IdempCheck{"Idempotency Gate<br/>Duplicate Check"}
    HeuristicRegex["Regex & Keyword Matcher<br/>(Ticket ID / Order Lookups)"]
    DirectReply["Immediate Direct Response"]
  end

  subgraph STAGE2["Stage 2: Semantic Intent Routing (LLM)"]
    SidecarRouter["Agent 1 Ingress Router<br/>Intent & Entity Extraction"]
    CSDesk["Agent 2: Customer Service (RAG/FAQ)"]
    SalesDesk["Agent 4: Sales Intelligence (Quote/Deal)"]
    StaffDesk["Agent 6: Copilot & Staff Support"]
  end

  CHANNELS --> IdempCheck
  IdempCheck -->|Duplicate| Ignore["Discard Duplicate"]
  IdempCheck -->|Fresh Event| HeuristicRegex
  HeuristicRegex -->|Exact Query Match| DirectReply
  HeuristicRegex -->|Uncertain / Natural Query| SidecarRouter

  SidecarRouter -->|Pricing & Product Info| CSDesk
  SidecarRouter -->|Procurement & Inquiries| SalesDesk
  SidecarRouter -->|Complex / Technical Support| StaffDesk

  classDef chan fill:#f1f5f9,stroke:#64748b,color:#0f172a;
  classDef fast fill:#ecfdf5,stroke:#059669,color:#064e3b;
  classDef slow fill:#f5f3ff,stroke:#7c3aed,color:#3b0764;

  class Zalo,FB,Tele,Web chan;
  class IdempCheck,HeuristicRegex,DirectReply,Ignore fast;
  class SidecarRouter,CSDesk,SalesDesk,StaffDesk slow;
```

---

## 🤖 9 Specialized AI Agents Topology

| Agent ID | Name & Role | Initial Mode | Permanent Safety Boundary | Specification |
|:---|:---|:---:|:---|:---:|
| **Agent 0** | **Supervisor & Sentinel Agent**<br>Security guardrails, PII redaction, CTQS scoring, Human Handoff supervision | `DETERMINISTIC` | Only records audit trails and enforces blocks; never directly mutates CRM business state. | [Details ➔](../agents/agent_0_supervisor.md) |
| **Agent 1** | **Orchestrator & Omnichannel Router**<br>Two-stage intent classification, entity extraction, and task routing | `SHADOW` | Proposes routes only; cannot dispatch unregistered tools or bypass server authorization. | [Details ➔](../agents/agent_1_orchestrator.md) |
| **Agent 2** | **Customer Service & Knowledge Agent**<br>4-step Hybrid RAG engine, policy verification, and product compatibility | `READ_ONLY` | Strictly limited to verified citations from the approved knowledge corpus. | [Details ➔](../agents/agent_2_graphrag_knowledge.md) |
| **Agent 3** | **Operations & Workflow Agent**<br>Semantic vector deduplication, deal stage updates, and NLQ analytics | `APPROVAL` | Attaching/merging customer entities or deal transitions always requires human sign-off. | [Details ➔](../agents/agent_3_operations.md) |
| **Agent 4** | **Lead & Sales Intelligence Agent**<br>Predictive lead scoring, win-probability forecasting, and Next-Best-Action | `READ_ONLY` | Produces explanatory factors only; never automatically writes tags or modifies records. | [Details ➔](../agents/agent_4_sales_intelligence.md) |
| **Agent 5** | **Task & Workflow Execution Agent**<br>Office memo task decomposition, workload balancing, and overdue alerts | `DRAFT` | Drafts tasks only; authorized managers must confirm assignments before activation. | [Details ➔](../agents/agent_5_task_management.md) |
| **Agent 6** | **Omnichannel Messaging & Copilot**<br>24/7 social engagement, staff Smart Reply, and Human-in-the-Loop handoff | `DRAFT` | Outbound external messages must be confirmed and dispatched manually by staff. | [Details ➔](../agents/agent_6_omnichannel_copilot.md) |
| **Agent 7** | **VoIP Telephony & Whisper STT**<br>Caller ID screen pop, speech-to-text call transcription, and auto-ticketing | `PHASE 3B` | Call transcripts and summaries are created as drafts for operator verification. | [Details ➔](../agents/agent_7_voip_telephony.md) |
| **Agent 8** | **Marketing & Massmail Agent**<br>Dynamic audience segmentation, AI copywriting, and deliverability control | `DRAFT` | Freezes recipient lists and templates; final campaign dispatch requires explicit approval. | [Details ➔](../agents/agent_8_marketing.md) |

---

## 💼 Core CRM Business Capabilities

<div align="center">
  <table>
    <thead>
      <tr>
        <th width="25%">🎯 Sales & Customers</th>
        <th width="25%">📋 Tasks & Collaboration</th>
        <th width="25%">💬 Omnichannel & Voice</th>
        <th width="25%">📊 Finance & Analytics</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td valign="top">
          • <b>Request Intake</b>: Auto-capture from Web, Email, Social.<br>
          • <b>Deals Pipeline</b>: Kanban and multi-stage deal tracking.<br>
          • <b>B2B/B2C Hierarchy</b>: Multi-branch companies and contacts.<br>
          • <b>Product Catalog</b>: Tiered price lists and inventory groups.<br>
          • <b>Automated Deduplication</b>: Heuristic and vector contact matching.
        </td>
        <td valign="top">
          • <b>Hierarchical Tasks</b>: Subtasks, dependencies, due dates.<br>
          • <b>Office Memos (Tờ trình)</b>: Internal budget and policy approvals.<br>
          • <b>Resolutions</b>: Executive sign-off and decision history.<br>
          • <b>Contextual Chat</b>: Dedicated thread per deal or task.<br>
          • <b>Reminders</b>: Scheduled personal alerts for calls and tasks.
        </td>
        <td valign="top">
          • <b>Social Messaging</b>: Zalo OA, Messenger, Telegram.<br>
          • <b>Zadarma PBX VoIP</b>: Call recording and screen pop ID.<br>
          • <b>Massmail Engine</b>: Campaign queues and unsubscribe tracking.<br>
          • <b>Spam Guard</b>: Disposable domain blocking.<br>
          • <b>Online Knowledge Base</b>: Built-in contextual help.
        </td>
        <td valign="top">
          • <b>Multi-Currency</b>: Automatic exchange rate conversions.<br>
          • <b>Invoicing & Payments</b>: Installment and milestone tracking.<br>
          • <b>Shipments</b>: Packaging and fulfillment tracking.<br>
          • <b>Revenue Snapshots</b>: Month-over-month financial freezes.<br>
          • <b>Conversion Funnel</b>: Drop-off and win-rate analytics.
        </td>
      </tr>
    </tbody>
  </table>
</div>

---

## 🚀 Quickstart & Installation

### Prerequisites
* **OS:** Linux (Ubuntu 22.04+ / Debian 12+), macOS, or WSL2
* **Python:** 3.12+ (tested on 3.12 and 3.13)
* **Database:** PostgreSQL 14+ (recommended for production) or SQLite (for quick evaluation)
* **Queue / Cache:** Redis 7+ (for Celery and background agent workers)

### Quick Setup

```bash
# 1. Clone repository
git clone https://github.com/NotJimmy97/crm-with-multi-agent-system.git
cd crm-with-multi-agent-system

# 2. Create and activate virtual environment
python3 -m venv .venv
source .venv/bin/activate

# 3. Upgrade pip and install dependencies
pip install --upgrade pip
pip install -r requirements.txt

# 4. Apply database migrations
python manage.py migrate

# 5. Create superuser administrator
python manage.py createsuperuser
```

### Launch Development Server

```bash
# Start Django development server
python manage.py runserver 0.0.0.0:8000
```

> [!TIP]
> Access the administration dashboard at: `http://127.0.0.1:8000/admin/`  
> Sign in using your newly created superuser credentials.

---

## 📁 Repository Anatomy

```txt
├── analytics/         # Conversion analytics & periodic revenue snapshots
├── chat/              # Contextual deal and task discussion threads
├── common/            # Shared base models, department RBAC, reminders & attachments
├── crm/               # Core CRM: Requests, Leads, Contacts, Companies, Deals, Payments, Shipments
├── docs/              # Technical specifications, architecture blueprints & agent designs
│   ├── agents/        # Dedicated technical specifications for Agent 0 through Agent 8
│   ├── pics/          # Screenshots, diagrams, and graphic assets
│   └── site/          # User and administrator role manuals
├── help/              # Built-in contextual knowledge base & help documentation
├── locale/            # Internationalization supporting 20+ languages
├── massmail/          # Email marketing campaigns, templates & deliverability controls
├── quality/           # Transaction quality signaling engine (CTQS)
├── settings/          # Blacklists, system parameters & configuration
├── tasks/             # Hierarchical tasks, projects & Office Memo approval workflows
├── voip/              # Zadarma VoIP PBX integration, webhooks & callbacks
└── webcrm/            # Django root configuration, URL routing, WSGI/ASGI settings
```

---

## 🗂️ Technical Documentation Library

### 1. Multi-Agent AI Architecture Specifications (TARGET)
| Document | Scope & Coverage | Link |
|:---|:---|:---:|
| **Master Upgrade Specification** | Decoupled Control Plane & LLM Sidecar architecture, design patterns, and lessons learned from RecSys-MLops | [Read Specification ➔](../multi_agent_crm_upgrade_specification.md) |
| **Modules, Dataflows & Contracts** | AS-IS codebase audit, TARGET design models, DTO schemas, and event lifecycle | [Read Specification ➔](../modules_and_dataflows.md) |
| **Personas & Use Cases** | 18 operational use cases, permission mappings, and acceptance gates | [Read Specification ➔](../personas_and_use_cases.md) |
| **9 AI Agents Specifications** | Detailed capability, safety boundaries, and prompt designs for Agent 0 through Agent 8 | [Browse Directory ➔](../agents/README.md) |

### 2. Core CRM Platform Documentation (AS-IS Monolith CRM)
| Document | Scope & Coverage | Link |
|:---|:---|:---:|
| **Core CRM Index** | Complete navigation and index of core monolithic Django-CRM apps | [Explore Index ➔](../core-crm/README.md) |
| **CRM System Overview** | Core CRM application features, advanced filter panel, and role management | [Read Overview ➔](../core-crm/crm_system_overview.md) |
| **Installation & Configuration** | Production deployment guide with NGINX, Gunicorn, PostgreSQL, and Redis | [Read Guide ➔](../core-crm/installation_and_configuration_guide.md) |
| **User Guide** | Comprehensive end-user guide covering Requests, Deals, Tasks, and Settings | [Read Guide ➔](../core-crm/django-crm_user_guide.md) |

---

## 📄 License & Credits

Distributed under the **GNU Affero General Public License v3.0 (AGPL-3.0)**.  
See the [LICENSE](../../LICENSE) file for complete licensing terms.

* **crm-with-multi-agent-system** © 2026 Jimmy ([@NotJimmy97](https://github.com/NotJimmy97)).
* Based upon and developed from open-source Django-CRM, © 2024-2026 Vadym Kharchenko.

---

<div align="center">
  <sub>Built with passion for Autonomous Multi-Agent AI & Resilient Enterprise Architecture.</sub>
</div>
