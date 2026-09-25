---
phase: 4
title: "Sidecar and Gemini Provider Contract"
status: pending
priority: P1
effort: "4-6d"
dependencies: [3]
---

# Phase 4: Sidecar and Gemini Provider Contract

## Overview

Deploy a separate LangGraph/Gemini execution sidecar with no CRM database credentials. It returns validated reads/drafts/proposals; Django remains executor.

## Requirements

- Security owner signs off audience-bound, expiring, replay-resistant service authentication and credential rotation.
- Independent sidecar credentials with no CRM database, Django session, broad endpoint or unrestricted egress access.
- Official Google GenAI SDK behind a provider adapter.
- Pydantic structured output validation; unknown fields fail closed.
- Context minimization, field allowlists and redaction.
- Durable execution checkpoint policy documented separately from business records.

## Related Code Files

- Create: sidecar package/container, provider adapter, LangGraph graph, DTO package, contract tests.
- Create: Django sidecar client/auth configuration and release manifest binding.
- Modify: deployment config/secrets only after security review.

## Implementation Steps

1. Define versioned request/response DTOs for context, read result, draft, proposal, handoff and error.
2. Name security owner; design audience-bound, expiring, replay-resistant service authentication, credential rotation and explicit credential revocation procedure.
3. Enforce sidecar network/identity boundary: no CRM DB URI, no Django session credential, no unrestricted Django endpoint access and allowlisted provider egress only.
4. Implement Gemini adapter with structured output validation, bounded step/tool budget and provider error classification.
5. Implement LangGraph read/proposal graph only; no execute node capable of CRM access.
6. Map thread ID to AgentRun UUID. If persistent checkpointer is used, pin package/backend/version, setup/retention and crash semantics.
7. Implement Django client that validates sidecar response, rejects unsupported proposals and records release/trace correlation.
8. Add redaction tests for prompts/checkpoints/logs, provider failure, credential revocation, denied egress and configuration rollback.

## Success Criteria

- [ ] Security owner accepts service-auth, rotation, revocation and configuration rollback evidence.
- [ ] Sidecar cannot connect to CRM database, invoke Django ORM/Admin, use Django session credentials or reach unallowlisted egress.
- [ ] Invalid/extra output fields are rejected.
- [ ] All sidecar tool-like proposals require Django policy/execution ledger.
- [ ] Provider retention/region/DPA facts are documented only after contract review.
- [ ] Sidecar crash has no CRM mutation.

## Risk Assessment

LangGraph convenience can blur business ownership. Keep graph nodes pure until Django has accepted a proposal; never make checkpoint a source of approval or effect truth.
