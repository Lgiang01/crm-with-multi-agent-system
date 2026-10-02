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
## Tài liệu kiến trúc

Canonical TARGET design files are published in this site. They are implementation guidance, not shipped capability claims:
Các tệp thiết kế MỤC TIÊU (TARGET) chuẩn tắc được xuất bản tại đây. Chúng đóng vai trò là hướng dẫn triển khai, không phải tuyên bố về năng lực đã có sẵn trong mã nguồn:

- [Master multi-agent specification](../multi_agent_crm_upgrade_specification.md)
- [LangGraph sidecar execution](../langgraph_sidecar_execution.md)
- [Agent 2 GraphRAG-lite](../agents/agent_2_graphrag_knowledge.md)
- [Canonical Stage I plans](../plans/260928-multi-agent-crm-stage-i/plan.md)
- [Đặc tả tổng thể hệ thống multi-agent](../multi_agent_crm_upgrade_specification.md)
- [Thực thi sidecar LangGraph](../langgraph_sidecar_execution.md)
- [Agent 2 Tri thức GraphRAG-lite](../agents/agent_2_graphrag_knowledge.md)
- [Kế hoạch chuẩn tắc Giai đoạn I (Stage I)](../../plans/260928-multi-agent-crm-stage-i/plan.md)

## Release rule
## Quy tắc phát hành

Architecture documents are TARGET specifications. Existing code, migrations, tests and deployment configuration are implementation truth.
Các tài liệu kiến trúc là đặc tả MỤC TIÊU (TARGET). Mã nguồn, migrations, bộ kiểm thử và cấu hình triển khai thực tế mới là căn cứ xác thực duy nhất cho năng lực hệ thống.
