# Research Report: CRM Intake & Triage Workflow Patterns
**Phase**: Phase 08 — Agent 3 Operations  
**Domain**: Multi-channel Ingestion, PII Redaction, and Scoped Intake DTOs  
**Author**: Subagent-1 (Context7 & Operations Research Specialist)  

---

## 1. Multi-Channel Ingestion Pipeline

CRM intake encompasses three primary ingestion sources:
1. **Web Inbound Forms**: Direct submissions creating `Request` records with `lead_source` set to Web/Direct.
2. **IMAP / Email Ingestion**: Incoming emails parsed via MIME parsers, extracting headers (`From`, `Subject`, `Message-ID`), body, and attachments.
3. **Manual / Phone Entry**: Operator-created requests from direct inquiries.

```
Inbound Channel (Web / Email / Manual)
                │
                ▼
      Request Validation (clean, parseaddr)
                │
                ▼
   Sanitization & PII Redaction Service
                │
                ▼
OperatorIntakeContextDTO (Immutable Domain DTO)
                │
                ▼
   Sidecar Agent 3 (Operations StateGraph)
```

---

## 2. Sanitization & PII Redaction Before AI Processing

Prior to passing request data to LLM reasoning nodes in the Sidecar:
- Email local parts and phone numbers are normalized and redacted where appropriate for third-party inference.
- Internal authorization boundaries (`department_id`, `actor_department_id`) are attached directly to `OperatorIntakeContextDTO`.
- Revisions are stamped with microsecond precision (`revision = get_revision(req)`) to establish optimistic locking grounds (`REQ-04`).

---

## 3. Operator Inbox UX & Queue Management

The Operator Inbox serves as an intake triage workbench:
- Default view filters requests where `pending=True` within the operator's assigned department (`PERM-02`).
- Each request card highlights incoming ticket, customer name, source, and triage tags.
- Direct links allow opening the full triage and dedup cockpit without modifying underlying CRM tables.

