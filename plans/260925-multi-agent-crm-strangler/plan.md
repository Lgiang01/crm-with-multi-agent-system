---
title: "Multi-Agent CRM Strangler Delivery"
status: pending
created: 2026-09-25
architecture: "Django control plane + LLM sidecar"
blockedBy: []
blocks: []
---

# Multi-Agent CRM Strangler Delivery

## Overview

Add multi-agent capability without bypassing or rewriting stable Django Admin workflows. Current CRM remains system of record. New AI behavior enters through a strangler boundary: Django owns identity, permission, durable state, audit and execution; an LLM sidecar owns LangGraph/Gemini reasoning and structured proposals only.

## AS-IS facts

- SQLite default: `webcrm/settings.py:27`.
- Request/Deal behavior is concentrated in Admin paths: `crm/site/requestadmin.py:256`, `crm/site/dealadmin.py:419`.
- Permissions are request/object scoped: `crm/utils/clarify_permission.py:6`.
- Background work uses existing threads, not Celery.
- No agent runtime, PostgreSQL/pgvector, LangGraph, Gemini SDK, Django Ninja or sidecar exists.

## Target constraints

- PostgreSQL + pgvector migration is its own reversible, rehearsed delivery gate.
- Sidecar has no CRM database/ORM/ModelAdmin access.
- Every write passes a Django domain service, deterministic policy and execution ledger.
- Rollout: `READ_ONLY → SHADOW → DRAFT → APPROVAL → BOUNDED_AUTO`.
- External sends, won/lost Deal, payment, delete/merge and massmail remain approval-only.
- VoIP STT/screen pop, predictive scoring and AI campaign dispatch are deferred to separate plans.

## Phases

| Phase | Title | Priority | Depends on | Deliverable |
|---:|---|:---:|---|---|
| 1 | PostgreSQL migration and recovery gate | P1 | — | Rehearsed, reversible PostgreSQL target migration |
| 2 | Service extraction parity | P1 | — for characterization; 1 for lock-dependent switch | Complete command/effect parity before service switch |
| 3 | Django control plane | P1 | 1, 2 | Durable run/proposal/policy/audit/execution records |
| 4 | Sidecar contract and provider boundary | P1 | 3 | Authenticated LangGraph/Gemini proposal sidecar |
| 5 | Knowledge read-only and staged index | P2 | 1, 3, 4 | ACL-filtered local GraphRAG-lite retrieval |
| 6 | Shadow, draft and human handoff | P1 | 3, 4, 5 | Staff-only read/draft/approval workflow |
| 7 | Bounded internal automation | P2 | 2, 3, 4, 6 | Per-tool gated internal automation |

## Ownership boundaries

| Area | Owner | Non-owner rule |
|---|---|---|
| CRM business state and writes | Django/domain services | Sidecar cannot access DB/ORM/Admin |
| Authorization and approval | Django authenticated principal | Payload cannot nominate actor/scope |
| Reasoning/drafts/proposals | Gemini through sidecar | Gemini cannot execute a tool |
| Agent lifecycle/audit | Django control-plane records | LangGraph checkpoint not business truth |
| Checkpoint/recovery | sidecar execution store | Cannot prove a write occurred |
| Index serving/promotion | Django knowledge service | Sidecar receives only authorized context |

## Global release gates

- Existing Admin regression suite passes after every service extraction.
- Service parity matrix covers `save_model`, `save_related`, button/form intent, M2M/files, notifications and non-Admin ingress before any command switches caller.
- Backup/restore and migration rehearsal pass before production PostgreSQL cutover.
- IMAP, massmail, VoIP, Admin and other writers have owner-approved stop/drain/fence/cursor/replay evidence before cutover; no external delivery resumes before target validation.
- Cross-department access denial passes.
- Duplicate inbound event and double approval execute once.
- Proposal rejection/external draft produces no side effect.
- Ambiguous post-write error enters `NEEDS_ATTENTION` without retry, has a named reconciler/effect-verification protocol, and blocks further automation while unresolved.
- Sidecar security owner accepts audience-bound expiring auth, credential revocation, restricted egress and configuration rollback evidence.
- Knowledge source revocation blocks retrieval; citations identify source revision/index run.
- Logs/checkpoints/provider context/evals meet redaction policy.
- Each deploy has a tested configuration rollback and a database restore path.

## Deferred scope

- Kubernetes, Kafka, Flink, Spark, Feast, Kubeflow, KServe, A2A, Istio.
- Public social connectors and customer auto-replies.
- Graph community reports, Leiden/Global/DRIFT retrieval.
- VoIP recording/STT/screen-pop.
- Predictive model training and automatic lead/deal scoring.
- AI-driven campaign dispatch and delivery analytics.

## Success criteria

- Existing CRM behavior stays unchanged for all non-AI flows.
- Read-only/draft AI can be disabled without data rollback.
- No component outside Django control plane can mutate CRM state.
- Every enabled write is authorized, idempotent, evidence-linked and recoverable.
