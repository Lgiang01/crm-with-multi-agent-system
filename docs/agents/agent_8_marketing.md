# Agent 8 — marketing and massmail

## Status

**TARGET, deferred beyond initial agent delivery.** Existing massmail delivery is a CRM thread-based workflow, not Celery/AI service.

## AS-IS anchors

- Campaign model: `massmail/models/mailing_out.py`.
- Content model: `massmail.models.EmlMessage`.
- Sender: `massmail/utils/sendmassmail.py:82` with daily account limit and random 15–35 second pause.
- Unsubscribe sets `MassContact.massmail=False` and recipient `massmail=False`: `massmail/views/unsubscribes.py:7`.
- Mailing Admin restricts creation/configuration: `massmail/site/mailingoutadmin.py:63`.

## Initial target scope

AI may propose audience criteria and copy drafts only. It cannot create/send campaign, select SMTP account, change pacing, alter approved copy or override unsubscribe/suppression state.

## Approval snapshot

Before dispatch, Django must create an immutable approval snapshot containing:

- authorized owner/account and campaign scope;
- query/segment definition plus recipient count and resolved recipient IDs/hash;
- suppression/unsubscribe/blacklist result;
- final rendered subject/body/plain text/attachments and template revision;
- valid unsubscribe URL;
- provider/account rate policy;
- approver, timestamp, campaign idempotency key and audit evidence.

A copy revision after approval invalidates approval. Existing sender stays authoritative until an independently tested delivery/outbox migration is accepted.

## TARGET segmentation contract

Segment reads must derive actor scope server-side and use existing recipient `massmail` preference, not invented suppression or Lead-tier fields. Any future scoring/segment field requires migration and source/version documentation.

## Spam/delivery claims

Spam scoring, open/click tracking, hourly caps, delivery rate and automatic copy rewrite are future features. Treat outputs as heuristic drafts, not delivery guarantees. Do not claim Gmail/Outlook placement without external measurement.

## Required gates

- approved snapshot recipient count excludes unsubscribed/blacklisted records;
- campaign replay does not duplicate send;
- account/owner authorization;
- final content change invalidates approval;
- unsubscribe link survives render;
- sender pacing matches documented implementation/policy;
- audit captures dispatch correlation and per-recipient outcome without PII labels;
- provider failure/retry cannot double-send.

## References

- [Massmail AS-IS flow](../modules_and_dataflows.md#54-massmail)
- [Policy matrix](../personas_and_use_cases.md#3-use-case-matrix)
