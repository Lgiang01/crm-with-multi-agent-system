---
phase: 7
title: "Bounded Internal Automation"
status: pending
priority: P2
effort: "6-10d"
dependencies: [2, 3, 4, 6]
---

# Phase 7: Bounded Internal Automation

## Overview

Enable one low-risk internal action at a time only after shadow/draft evidence. Start with a narrowly reversible action; keep external/high-risk operations approval-only.

## Candidate actions

1. internal reminder proposal → approved creation;
2. memo decomposition → approved task creation;
3. non-terminal Deal stage transition from explicit allowlist;
4. Request conversion only after service parity and operator workflow proof.

Choose one candidate per release. Do not combine policy/prompt/tool-schema/model changes in one evaluation.

## Requirements

- Static action registry and explicit risk classification.
- Action-specific authorization/evidence/idempotency/outbox/recovery test.
- Feature disable/rollback that preserves audit/effects.
- Release record with source/tool/policy/provider/index version.

## Related Code Files

- Modify: selected domain service and control-plane registry only.
- Create: action-specific integration/e2e tests and release fixture/evidence.
- Do not modify: external messaging, payment, massmail dispatch, delete/merge paths in this phase.

## Implementation Steps

1. Select first action with business owner and rollback owner.
2. Define exact preconditions, server-derived authorization, source evidence and idempotency key.
3. Implement action through existing extracted service and control-plane execution ledger.
4. Run shadow and approval-only observations; capture failures/false proposals.
5. Define bounded-auto conditions, quota, concurrency cap, alert and kill switch.
6. Enable for restricted actor/scope; monitor audit/error/latency/duplicate indicators.
7. Roll back configuration on gate failure while retaining immutable evidence.

## Success Criteria

- [ ] Per-action test suite covers duplicate, denial, missing evidence, approval and ambiguous timeout.
- [ ] Existing Admin behavior remains regression-safe.
- [ ] Bounded automation can be disabled immediately without replaying effects.
- [ ] No high-risk/external/destructive action is enabled.

## Risk Assessment

The main risk is gradual expansion of a “low-risk” tool into broad authority. Keep one action per release, remove unused tool surface and require fresh review for every scope expansion.
