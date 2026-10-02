# CLAUDE.md - Multi-Agent CRM Technical Navigation & Instructions

## 🗺️ Project Architecture & Invariants
- **Django is Business Truth**: LLM Sidecar never connects directly to the CRM database, ORM, or ModelAdmin. All business state changes pass through Django domain services and deterministic policies.
- **Agent 0 Safety Gating**: Deterministic Python policy gate in Django control plane validates every `ActionProposal` with unique `(run_id, tool_call_id)` key.
- **5-State Rollout**: `READ_ONLY` ➔ `SHADOW` ➔ `DRAFT` ➔ `APPROVAL` ➔ `BOUNDED_AUTO`. High-risk actions (payments, deal won/lost, external messages) always require human approval.
- **LangGraph Sidecar**: Pure stateless proposal engine using Gemini API for reasoning; checkpointing is strictly for execution recovery.

## 📚 Consolidated Documentation Map (~30 Files)
- **Architecture**: [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) (Master spec, seams, ERD, use cases, LangGraph sidecar, roadmap, dashboard plan).
- **Agent Topology**:
  - [`docs/agents/INDEX.md`](docs/agents/INDEX.md) (Capability topology, shared gates, status matrix).
  - [`docs/agents/AGENTS_0_4.md`](docs/agents/AGENTS_0_4.md) (Agent 0 Policy, Agent 1 Orchestrator, Agent 2 GraphRAG, Agent 3 Operations, Agent 4 Sales).
  - [`docs/agents/AGENTS_5_8.md`](docs/agents/AGENTS_5_8.md) (Agent 5 Tasks, Agent 6 Copilot/Handoff, Agent 7 VoIP, Agent 8 Marketing).
- **Technical Topics**:
  - [`docs/graphrag/COMPLETE_GUIDE.md`](docs/graphrag/COMPLETE_GUIDE.md) (GraphRAG-lite architecture, models, extraction, retrieval).
  - [`docs/migration/COMPLETE_RUNBOOK.md`](docs/migration/COMPLETE_RUNBOOK.md) (ADR-001, cutover runbook, writer registry fence).
  - [`docs/api/COMPLETE_SPEC.md`](docs/api/COMPLETE_SPEC.md) (REST/SSE Ingress API contracts).
  - [`docs/frontend/UX_GUIDELINES.md`](docs/frontend/UX_GUIDELINES.md) (AI UX guidelines, thought trace, diff modal).
  - [`docs/core-crm/TECHNICAL_REFERENCE.md`](docs/core-crm/TECHNICAL_REFERENCE.md) (Core CRM monolith apps, models, RBAC, deployment).
  - [`docs/core-crm/USER_MANUAL.md`](docs/core-crm/USER_MANUAL.md) (Full end-user operations manual).
- **Persona User Guides (MkDocs Site)**:
  - [`docs/site/GETTING_STARTED.md`](docs/site/GETTING_STARTED.md) (Overview, onboarding, installation, start server).
  - [`docs/site/ADMIN_GUIDE.md`](docs/site/ADMIN_GUIDE.md) (Settings, user management, permissions, field customization).
  - [`docs/site/SALES_GUIDE.md`](docs/site/SALES_GUIDE.md) (Sales workflows, products, currencies, deal closing).
  - [`docs/site/OPERATIONS_GUIDE.md`](docs/site/OPERATIONS_GUIDE.md) (Request intake, email setup, IMAP4 client, software updates).
  - [`docs/site/TEAM_GUIDE.md`](docs/site/TEAM_GUIDE.md) (Tasks, memos, mass mailing, VoIP telephony, translations).
  - [`docs/site/EXECUTIVE_GUIDE.md`](docs/site/EXECUTIVE_GUIDE.md) (Executive dashboard, AI delivery status).
- **Execution Plans**:
  - [`plans/MASTER_PLAN.md`](plans/MASTER_PLAN.md) (Governance, Stage I & Unified master plans).
  - [`plans/STAGE_I_COMPLETE.md`](plans/STAGE_I_COMPLETE.md) (Phases 01-10 canonical packets for Agents 0-4).
  - [`plans/UNIFIED_COMPLETE.md`](plans/UNIFIED_COMPLETE.md) (Phases 01-15 full lifecycle implementation packets).

## 🛠️ CLI Development Commands
- Run Django dev server: `python manage.py runserver`
- Run test suite: `pytest`
- Build documentation: `~/.local/share/mkdocs-venv/bin/mkdocs build --strict`
- Check migration fence: `python manage.py check_migration_fence`
