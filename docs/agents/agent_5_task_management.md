# Agent 5 — task and memo capability

## Status

**TARGET — not implemented.** There is no task service, workload engine or SLA cron. Task does not have `department_id`; it inherits `TaskBase`, with priority values Low/Middle/High.

## AS-IS anchors

- Task stage/active behavior: `tasks/models/task.py:13`.
- Active subtasks block parent close: `tasks/models/task.py:53`.
- Completed assigned subtasks can auto-close parent: `tasks/models/task.py:78`.
- Admin task side effects/notifications: `tasks/site/taskadmin.py:228`, `tasks/site/tasksbasemodeladmin.py:394`.

## Initial capability

Memo or text decomposition is **draft only**. Target output includes proposed task text, due-date assumptions, matching constraints, provenance span/source revision, priority mapped to existing `LOW`, `MIDDLE`, `HIGH`, and no assumed assignee authority.

Task creation requires authorized manager confirmation. Django derives authority from existing project/task/owner/responsible/co-owner rules; it does not accept department authority merely because a payload says so.

## TARGET create contract

- immutable source Memo/text revision and selected draft items;
- server-derived actor and allowed parent/project;
- deterministic `memo_id + source_span + normalized_task` idempotency key;
- target assignee authorization/availability validation;
- current priority enum mapping;
- transaction, execution ledger, notification/outbox behavior;
- no delete by agent; cancellation follows an explicit future business workflow.

## Workload and SLA

Workload output begins read-only and explains metric definition. There is no current SLA timer. Any future near-due/overdue monitor needs agreed sources (`due_date`, `next_step_date`, status), recipients, timezone, schedule, alert channel, suppression and measurable SLO. “Every 30 minutes” and “24 hours” are target policy choices, not current behavior.

## Required tests

- decomposition does not create task;
- manager approval creates once under concurrent requests;
- task parent/project/responsible rules match current behavior;
- active subtask close prevention and parent auto-close regression;
- unauthorized assignment rejected;
- source memo revision recorded;
- alert schedule/suppression test before enabling SLA messages.

## References

- [Task flow boundary](../modules_and_dataflows.md#53-tasks)
- [Use-case gates](../personas_and_use_cases.md)
