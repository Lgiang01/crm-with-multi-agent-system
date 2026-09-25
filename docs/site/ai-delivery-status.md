# AI modernization delivery status

## Purpose

This page separates shipped CRM behavior from planned multi-agent architecture. Update a row to **Implemented** only with code, migration, test and deploy evidence.

| Capability | Status | Evidence / condition |
|---|---|---|
| Django Admin CRM | Implemented | Existing apps in `webcrm/settings.py` |
| SQLite default database | Implemented | `webcrm/settings.py:27-45` |
| Request/Deal Admin workflows | Implemented | `crm/site/requestadmin.py`, `crm/site/dealadmin.py` |
| Existing massmail sender | Implemented | `massmail/utils/sendmassmail.py` |
| Zadarma call-end webhook | Implemented | `voip/views/voipwebhook.py` |
| PostgreSQL + pgvector | Planned | Separate migration rehearsal, restore proof, integration tests required |
| Django agent control plane | Planned | Models, migrations, policy tests, audit tests required |
| LangGraph/Gemini sidecar | Planned | Authenticated contract, provider review, redaction and recovery tests required |
| GraphRAG-lite local retrieval | Planned | Approved corpus, source ACL, staged index and citation tests required |
| Human handoff / omnichannel | Planned | Conversation/event/outbox/idempotency model required |
| Bounded internal automation | Planned | Per-tool approval/idempotency/rollback gate required |
| VoIP STT/screen pop | Deferred Phase 3B | Provider event contract, privacy, load and end-to-end tests required |
| AI marketing dispatch | Deferred | Approval snapshot, suppression, delivery/audit tests required |

## Architecture documents

Canonical TARGET design files are maintained in repository `docs/` beside this published status page. They are implementation guidance, not published capability claims.

## Release rule

Architecture documents are TARGET specifications. Existing code, migrations, tests and deployment configuration are implementation truth.
