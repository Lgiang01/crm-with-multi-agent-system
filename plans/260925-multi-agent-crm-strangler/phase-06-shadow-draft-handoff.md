---
phase: 6
title: "Shadow, Draft and Human Handoff"
status: pending
priority: P1
effort: "5-8d"
dependencies: [3, 4, 5]
---

# Phase 6: Shadow, Draft and Human Handoff

## Overview

Release internal staff-only AI behavior in shadow and draft modes. Add approval UI/flow before any bounded automation; customer external send remains disabled.

## Requirements

- Shadow output never changes CRM records or sends messages.
- Staff draft shows evidence, source scope, proposal version and policy verdict.
- Approval/rejection uses atomic control-plane claim.
- Handoff has durable state/assignment/audit; no external channel connector required initially.

## Related Code Files

- Create: staff-facing proposal/status views or minimal API/UI adapter, HandoffCase workflow, sidecar integration paths.
- Modify: Django admin/templates only if a minimal internal review surface is selected.
- Create: end-to-end tests for shadow/draft/approval/rejection/recovery.

## Implementation Steps

1. Choose internal staff review surface that minimally extends current Django Admin; do not build unrelated frontend modernization.
2. Add read-only knowledge query and draft summary/reply proposal views.
3. Display proposal diff, evidence, policy reason, release version, actor/record scope and terminal audit outcome.
4. Implement HandoffCase state/assignment/release with authorized staff only.
5. Ensure HUMAN_CONTROL means draft-only; no auto external send.
6. Run shadow evaluation against representative internal fixtures; compare proposal to human existing outcome without auto mutation.
7. Establish phase exit thresholds from observed errors/ACL/citation/approval behavior, not invented business metrics.

## Success Criteria

- [ ] Staff can reject/approve proposal once with visible audit result.
- [ ] Reject produces no CRM write.
- [ ] Handoff blocks automated output and is recoverable.
- [ ] Shadow mode can be disabled with no business-data rollback.
- [ ] UI behavior is verified in browser before acceptance.

## Risk Assessment

Draft UI can appear authoritative. Make uncertainty/evidence/policy status explicit and ensure staff retains final decision.
