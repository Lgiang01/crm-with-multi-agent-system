# RecSys-MLops Documentation Reconciliation

**Date**: 2026-09-25 23:11
**Severity**: Medium
**Component**: Multi-Agent CRM architecture and migration documentation
**Status**: Resolved

## What Happened

We audited RecSys-MLops and rewrote 14 Multi-Agent CRM documents accuracy-first. The resulting plan is `plans/260925-multi-agent-crm-strangler`, split into seven phases. It defines a Django control plane, an LLM sidecar with no CRM database access, a separately scoped PostgreSQL+pgvector migration, Gemini API hybrid use, and rollout from read-only through shadow, draft, approval, and bounded auto execution. No production code was implemented.

## The Brutal Truth

The previous documentation was too willing to describe a destination without proving the dangerous transitions. That is how teams turn “AI assistance” into an unreviewable write path at 2am. Rewriting fourteen documents was tedious, but less tedious than repairing CRM data after a sidecar gets authority it never earned.

## Technical Details

The red-team gates now require writer quiescence across IMAP, mass-mail, VoIP, and Django Admin; complete command/effect parity including `save_related` and non-Admin ingress; a PostgreSQL locking proof; and a named sidecar security owner responsible for authentication, revocation, and egress. A `NEEDS_ATTENTION` reconciler is required for unresolved or partially applied effects.

Documentation validation remains incomplete: the MkDocs build was not run because `mkdocs` is absent in this environment (`mkdocs: command not found`).

## What We Tried

We chose a strangler rollout rather than a direct replacement. A direct autonomous-write deployment was rejected because it skips the evidence needed to prove ingress coverage, transactional behavior, and operator control.

## Root Cause Analysis

The root mistake was treating model capability as system authority. Gemini can propose actions; that does not make it safe to write CRM state. The missing boundaries were explicit ownership, full ingress accounting, and a recoverable effect lifecycle.

## Lessons Learned

Every write-capable integration needs a complete inventory of write paths, not an Admin-only happy path. “Read-only first” is useful only if shadow comparisons, approval gates, locking evidence, and reconciliation are defined before implementation.

## Next Steps

- Architecture owner: execute the seven-phase strangler plan before enabling any automated write path.
- Sidecar security owner: document auth, revocation, and egress controls before sidecar deployment.
- Documentation owner: install MkDocs and run the build within the next documentation-validation pass; fix all build failures before calling the docs verified.
