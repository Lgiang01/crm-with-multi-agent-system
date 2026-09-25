# Agent 7 — VoIP and telephony

## Status

**TARGET, deferred Phase 3B.** Existing Zadarma integration is `voip/views/voipwebhook.py:22`, not a CRM service. It verifies signature/IP, handles call-end events and ignores `NOTIFY_RECORD`. Screen pop, WebSocket delivery, recording ingestion, STT, diarization, encryption and ticket creation are not implemented.

## AS-IS behavior

- Callback flow exists through `voip/views/callback.py`.
- Webhook looks up phone-linked Contact/Lead and active Deal, then may append call-end text to Deal workflow: `voip/views/voipwebhook.py:30`.
- Current replay/idempotency protection for webhook events is not established.

## TARGET Phase 3B design

```text
provider signature/IP verification
→ durable unique provider-event/call record
→ queue accepted event
→ authorized lookup/draft screen data
→ recording reference + redacted transcript draft
→ human-approved Request/Deal note mutation
```

No automated outgoing calling, voice impersonation, stage change, customer commitment or unreviewed Request creation.

## Security/data requirements

- unique provider event/call IDs prevent replay append;
- signed event captured before enqueue; raw recording URL is not logged broadly;
- recording/transcript access is actor/record scoped and retention-defined;
- PII/payment/credentials redacted before provider-model context;
- transcript/call insights are draft evidence, not authoritative business fact;
- protected outbox/ledger handles external/provider ambiguity.

## Screen-pop target

Screen-pop is read-only and must respect extension/user authorization plus record permission. State latency as a future SLO only after instrumenting provider event arrival, lookup, channel push, browser render, percentile and load.

## STT target

Model/provider, Vietnamese quality, diarization, encryption, retention, consent/legal policy, fallback, cost and evaluation corpus require separate approval. No accuracy percentage is promised in this specification.

## Required Phase 3B gates

- replayed provider event creates no duplicate workflow/request;
- signature/IP invalid event rejected;
- recording/transcript authorization and redaction;
- human approval before CRM mutation;
- event-to-screen telemetry and declared latency SLO;
- provider failure/recovery without duplicate effect.

## References

- [Existing webhook](../../voip/views/voipwebhook.py)
- [Delivery status](../site/ai-delivery-status.md)
