# Agent 4 — sales intelligence capability

## Status

**TARGET — not implemented.** `Deal.probability` and `TransactionQualityEvent` exist, but no scoring/prediction/NBA service or model is present: `crm/models/deal.py`, `quality/models/transaction_quality.py:30`.

## Purpose

Provide read-only, explainable lead/deal recommendations. It is not an authority to set deal value, close deals, mutate stage or write `next_step` automatically.

## Delivery order

1. descriptive factors and rule-based recommendations;
2. read-only score/probability output with data timestamp;
3. staff draft/acceptance for `next_step`;
4. only after data governance/evaluation: trained score model versioned and monitored.

## Input boundary

Django loads only actor-authorized Lead/Deal data. Sidecar receives sanitized features/context. Every score/probability output must include:

- algorithm/model/version;
- input record revision and feature timestamp;
- factor contributions/evidence references;
- confidence/unknown state;
- limitations and recommended human review.

No `user_id`, department, Lead tier or authority comes from payload. Existing Lead has no persisted AI `tier`; persistence of score/tier requires an explicit target migration and business-owner decision.

## Action policy

| Output | Initial mode |
|---|---|
| score/probability/NBA | read-only draft |
| alert/risk flag | staff-visible draft |
| `next_step` suggestion | staff acceptance required |
| calendar/reminder/task | separate approval and target integration |
| stage/amount/close | forbidden |

## Evaluation

Use versioned historical split only after sufficient, consented data exists. Measure calibration, coverage, false-positive/false-negative impact and drift. Do not promise response times, uplift, HOT/WARM thresholds or win-rate gains before measured evaluation.

## Required tests

- actor cannot score unauthorized record;
- output carries version/factors/revision;
- unknown/missing data produces no fabricated confidence;
- accepted next step creates one ledger entry and preserves Admin behavior;
- model/prompt change requires release/evaluation evidence.

## References

- [Policy matrix](../personas_and_use_cases.md)
- [Delivery gates](../multi_agent_crm_upgrade_specification.md#9-delivery-phases-and-gates)
