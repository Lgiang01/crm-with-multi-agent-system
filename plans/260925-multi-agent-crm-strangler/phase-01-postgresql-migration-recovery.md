---
phase: 1
title: "PostgreSQL Migration and Recovery Gate"
status: pending
priority: P1
effort: "3-5d"
dependencies: []
---

# Phase 1: PostgreSQL Migration and Recovery Gate

## Overview

Move database target from current SQLite to PostgreSQL only through a separate rehearsal/cutover project. Enable pgvector only after relational migration safety is proven.

## Requirements

- Preserve all existing Django data, constraints, permissions, admin behavior and file references.
- Establish PostgreSQL 16 target with least-privilege application/migration/backup roles.
- Validate pgvector extension in PostgreSQL-only integration environment.
- Define cutover, rollback, restore, writer-quiescence and replay evidence before production changes.

## Related Code Files

- Modify: `webcrm/settings.py` only after environment/config design is accepted.
- Create: environment-specific deployment configuration, migration/rehearsal scripts, backup/restore runbook, PostgreSQL CI config.
- Verify: existing Django migrations, fixtures and tests.

## Implementation Steps

1. Inventory SQLite schema, data volume, unsupported engine assumptions, raw SQL, regex behavior, constraints and file/media paths.
2. Define PostgreSQL roles: application runtime, migration, backup/restore; prohibit broad shared credentials.
3. Build disposable PostgreSQL rehearsal environment and install pgvector through Django migration, not ad-hoc production SQL.
4. Execute repeatable export/import rehearsal with row counts, checksums, sequence reset, FK validation, permission checks and application smoke suite.
5. Write backup encryption/retention/restore procedure and perform restore into isolated environment.
6. Inventory all writers: boot-time IMAP/import/request creation, massmail sender, VoIP webhook/forwarding, Admin sessions and external inbound endpoints.
7. Name migration operations owner and rollback decision owner. Implement and rehearse stop → drain → fence → cursor/queue capture → target validation → controlled replay for every writer.
8. Define production maintenance window and read-only fence. Do not re-enable IMAP, massmail, VoIP or external delivery until PostgreSQL validation and rollback decision window close.
9. Cut over only after rehearsal artifact, writer-quiescence evidence and full regression suite pass; retain SQLite backup until acceptance period ends.

## Success Criteria

- [ ] Rehearsal restores data with documented row/checksum variance policy.
- [ ] Existing test suite passes against PostgreSQL.
- [ ] pgvector migration applies/reverses in disposable DB.
- [ ] Backup restore run is recorded and repeatable.
- [ ] Production cutover, writer-quiescence and rollback conditions have named owners.
- [ ] IMAP, massmail, VoIP and inbound writer stop/drain/fence/replay rehearsal passes.
- [ ] No external delivery resumes before target validation and rollback-window sign-off.

## Risk Assessment

SQLite/MySQL-compatible behaviors, date/regex differences and sequence handling can break CRM silently. Do not combine this cutover with agent runtime deployment. Rollback is database restoration/cutback before any AI feature release.
