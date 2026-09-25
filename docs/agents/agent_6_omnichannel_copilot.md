# Agent 6 — omnichannel and staff copilot

## Status

**TARGET — not implemented.** `ChatMessage` is an internal GenericForeignKey message model. It has no external channel, provider message ID, conversation session, handoff mode, assignment or dedupe state: `chat/models.py:12`.

## Initial scope

Start internal, read-only staff assistance: summarize authorized existing material and produce draft replies. No customer-facing automatic reply, social connector, WebSocket handoff, external send or generic note mutation is enabled in initial delivery.

## TARGET conversation model

Before omnichannel release, persist:

- `channel`, provider event/message ID and unique replay key;
- conversation identity, customer link confidence and authorization scope;
- control mode, assignee/team, transition reason and audit;
- immutable message/reference revision and outbound outbox correlation;
- handoff/proposal/run IDs.

Provider signature validation occurs before durable enqueue. Sidecar cannot directly send or write CRM.

## Handoff invariant

```text
AI_ASSISTED → handoff proposal → authorized assignment → HUMAN_CONTROL
```

During `HUMAN_CONTROL`, all AI output is draft only. No automatic reassurance is sent after lock. A product-approved acknowledgement, if any, is separately approved/audited before transition. Human release back to AI is explicit and recorded.

## Internal-note boundary

A target note API allowlists only Deal/Request targets initially, loads object under authenticated permission, assigns attributable actor/system source, records conversation/evidence reference and writes structured advisory fields. It never accepts arbitrary `ContentType`, arbitrary object ID, anonymous ownership or unverified note content.

## Draft reply boundary

Draft may use source-approved knowledge citations. It must not quote unsupported pricing/delivery/contract terms. Staff sees evidence, data scope and draft version, then manually edits/sends through existing or future authorized channel flow.

## Required tests

- duplicate channel event processed once;
- invalid provider signature rejected;
- cross-record/cross-department access denied;
- HUMAN_CONTROL never auto-sends;
- handoff assignment/release authorization;
- internal note allowlist and audit;
- provider/outbox failure has no duplicate external message;
- prompt injection cannot select write/external tool.

## References

- [Handoff policy](../personas_and_use_cases.md#4-human-handoff-policy)
- [Master sidecar boundary](../multi_agent_crm_upgrade_specification.md#32-ownership-rules)
