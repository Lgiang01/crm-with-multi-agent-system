---
phase: 2
title: "Service Extraction Parity"
status: pending
priority: P1
effort: "5-8d"
dependencies: []
---

# Phase 2: Service Extraction Parity

## Overview

Extract shared transaction-bound domain operations from Django Admin without changing visible CRM behavior. Admin remains primary caller until parity is proven; no LLM integration in this phase.

## Requirements

- Preserve Request conversion/matching behavior from `crm/site/requestadmin.py:256`.
- Preserve Deal workflow/closing/stage semantics from `crm/site/dealadmin.py:419`.
- Preserve Task parent/subtask/notification behavior from `tasks/site/taskadmin.py:228`, `tasks/site/taskadmin.py:293` and `tasks/models/task.py`.
- Preserve all command effects beyond `save_model`: `save_related`, form/button intent, M2M/files, notifications, email/request links and non-Admin ingress.
- Derive actor and object permission using existing request/permission semantics.

## Related Code Files

- Create: `crm/services/requests.py`, `crm/services/deals.py`, `tasks/services/tasks.py`.
- Modify: `crm/site/requestadmin.py`, `crm/site/dealadmin.py`, `tasks/site/taskadmin.py`, `tasks/site/tasksbasemodeladmin.py`.
- Create/modify: targeted tests under `tests/crm/` and `tests/tasks/`.

## Implementation Steps

1. Publish a command/effect matrix before extraction: `save_model`, `save_related`, button/form intent, M2M/file changes, notification/email side effects, request product effects and non-Admin ingress such as email-created Requests.
2. Write characterization tests for complete Request commands: owner assignment, dedup/link behavior, pending/deal conversion, CRM email links, notifications, M2M/file effects and field propagation.
3. Extract request operations behind explicit actor/context parameters; switch a RequestAdmin command only after its full matrix and behavior tests pass.
4. Write characterization tests for complete Deal commands: stage change, workflow text, closing reason, payment deletion on unsuccessful close, request product effects, owner/department effects and `save_related` behavior.
5. Extract Deal service with `transaction.atomic` and no new auto-payment behavior. Characterization work may run on SQLite, but any Admin switch relying on record locks waits for Phase 1 PostgreSQL concurrency/idempotency proof.
6. Characterize complete Task commands: creation/completion, parent workflow/stage, M2M/files, auto-close and notifications; extract minimal operations without inventing department fields.
7. Add API-independent service contracts; block any future agent tool whose complete command parity is absent.
8. Compare Admin and non-Admin ingress before/after state transitions using fixtures and test snapshots.

## Success Criteria

- [ ] Command/effect matrix covers Admin `save_model`/`save_related`, UI intent, M2M/files, notifications and non-Admin ingress.
- [ ] Existing Admin URLs/forms preserve complete command behavior in regression tests.
- [ ] PostgreSQL concurrency/idempotency tests pass before any lock-dependent Admin service switch.
- [ ] Services have actor/context inputs and no hidden request globals.
- [ ] No service accepts caller-provided authority without server verification.
- [ ] Successful Deal transition never implies payment received.
- [ ] Task service honors current priority and parent/subtask rules.

## Risk Assessment

Extraction changes the stable core. Keep diffs narrow, one domain at a time, and stop/revert if characterizations disagree. This phase unlocks future safe writes but does not enable them.
