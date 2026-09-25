# crm-with-multi-agent-system

## Next-Generation Django CRM with Omnichannel Multi-Agent AI System

**crm-with-multi-agent-system** is an enterprise-grade Customer Relationship Management (CRM) platform built on [Python](https://www.python.org) and [Django](https://www.djangoproject.com), upgraded with an autonomous **9-Agent Multi-AI Architecture**, Omnichannel Social Messaging, Staff Copilot, and VoIP Telephony.

**Author & Maintainer:** [Jimmy](https://github.com/NotJimmy97)  
**Email:** nhattunguyen97@gmail.com  
**Repository:** [https://github.com/NotJimmy97/crm-with-multi-agent-system](https://github.com/NotJimmy97/crm-with-multi-agent-system)  
**Project Status:** Active Development & Stable Foundation  

---

## 🌟 Key Highlights & AI Architecture

This platform modernizes monolithic CRM operations into an intelligent, autonomous multi-agent ecosystem designed for high-concurrency B2B & B2C operations.

### 🤖 9 Specialized AI Agents Architecture (TO-BE)

1. **Supervisor & Sentinel Agent (Agent 0)**: System governance, Composite Transaction-Quality Score (CTQS) audit, security guardrails, and human handoff supervision.
2. **Orchestrator & Omnichannel Router Agent (Agent 1)**: Two-stage intent classification, task dispatching, and cross-channel routing.
3. **Customer Service & Knowledge Agent (Agent 2)**: 4-step Hybrid RAG engine, contextual FAQ retrieval, and automated product recommendations.
4. **Operations & Admin Workflow Agent (Agent 3)**: Semantic vector deduplication, deal stage tracking, sentiment analysis, and Natural Language Querying (NLQ).
5. **Lead & Sales Intelligence Agent (Agent 4)**: Predictive lead scoring, win-probability estimation, and Next Best Action (NBA) suggestions.
6. **Task & Workflow Execution Agent (Agent 5)**: Office memo decomposition, workload/capacity balancing, and automated overdue escalation.
7. **Omnichannel Social Messaging & Staff Copilot Agent (Agent 6)**: 24/7 engagement across Facebook Messenger, Zalo OA, Telegram, and LiveChat with seamless Human Handoff (HITL) and Smart Reply.
8. **VoIP Voice & Telephony Agent (Agent 7)**: Zadarma PBX integration, caller identification, Whisper Speech-to-Text transcription, and automated CRM ticket creation.
9. **Marketing & Massmail Agent (Agent 8)**: Dynamic audience segmentation, AI copywriting, quota monitoring, and deliverability control.

---

## 💼 Core CRM Capabilities

| CRM & Sales Pipeline | Tasks & Collaboration | Omnichannel & Marketing |
| :--- | :--- | :--- |
| • Lead & Request Management<br>• Deal Tracking & Forecasting<br>• Company & Contact Hierarchy<br>• Multi-currency & Payment tracking<br>• Shipment & Output workflows | • Hierarchical Task Manager<br>• Office Memos (Tờ trình)<br>• Internal Deal/Task Chat<br>• Reminders & Document Storage<br>• Role-Based Access Control | • Email Marketing (MailingOut)<br>• Social Messaging (Zalo, Messenger, Telegram)<br>• VoIP Zadarma Integration<br>• Automated STT Call Logging<br>• Live Analytics & Funnel Reports |

---

## 🚀 Getting Started

### Prerequisites

* Python 3.12+ (or 3.13)
* PostgreSQL 14+ / MySQL 8.0+ / SQLite (for development)
* Redis (for Celery & Agent asynchronous task workers)

### Quick Setup

1. **Clone the repository:**
   ```bash
   git clone https://github.com/NotJimmy97/crm-with-multi-agent-system.git
   cd crm-with-multi-agent-system
   ```

2. **Create and activate virtual environment:**
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -U pip
   pip install -r requirements.txt
   ```

4. **Initialize Database & Migrate:**
   ```bash
   python manage.py migrate
   ```

5. **Create Superuser:**
   ```bash
   python manage.py createsuperuser
   ```

6. **Run Development Server:**
   ```bash
   python manage.py runserver
   ```
   Access the admin dashboard at `http://127.0.0.1:8000/admin/`.

---

## 📁 Project Structure

```
├── analytics/     # Business intelligence, conversion funnels & revenue snapshots
├── chat/          # Internal real-time deal/task chat system
├── common/        # Abstract models, departments, reminders & file management
├── crm/           # Core CRM: Leads, Contacts, Companies, Deals, Payments, Shipments
├── docs/          # Specifications, upgrade docs & multi-agent blueprints
├── help/          # Knowledge base & user guidance documentation
├── locale/        # Multi-language localization (20+ languages)
├── massmail/      # Email campaigns, marketing automation & template engine
├── quality/       # CTQS transaction quality evaluation system
├── settings/      # Configuration, system blacklists & massmail rules
├── tasks/         # Internal workflow tasks, projects & office memos
├── voip/          # Telephony integration (Zadarma API, webhooks & callbacks)
└── webcrm/        # Django project root, WSGI/ASGI configuration & routing
```

---

## 📄 License & Intellectual Property

Released under the **GNU Affero General Public License v3.0 (AGPL-3.0)**.  
See the [LICENSE](../../LICENSE) file for complete details.

* **crm-with-multi-agent-system** © 2026 Jimmy ([@NotJimmy97](https://github.com/NotJimmy97)).
* Portions based on open-source Django-CRM, © 2024-2026 Vadym Kharchenko.
