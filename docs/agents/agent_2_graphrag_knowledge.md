# Agent 2 — GraphRAG-lite knowledge

## Status

**TARGET — not implemented.** Current default database is SQLite. PostgreSQL + pgvector, graph tables, index lifecycle and embedding pipeline require separate migration/delivery evidence.

## Scope

MVP is **local retrieval plus 1–2 hop relational traversal**. It does not include Leiden communities, community reports, Global Search or DRIFT Search. Add those only after their data model, quality benchmark and operating cost are accepted.

## Existing source models

| Source | Existing access facts |
|---|---|
| `help.Paragraph` | group visibility, language, `draft`, `verification_required`: `help/models.py:89` |
| `crm.Product` | CRM product model and department/base scope: `crm/models/product.py:29` |

Target ingestion includes only explicitly publishable revisions compatible with the requesting actor. Do not globally index Deal, Payment, Contact, private email, chat, call transcript or raw audit content.

## TARGET index contract

Each source snapshot/chunk/entity/relation stores:

- source model, primary key, canonical revision/content hash;
- source access labels and extraction time;
- `index_run_id`, scope and active-pointer version;
- embedding provider/model/dimension/normalization/distance metric;
- extraction schema and relation validation result.

Citations return source model/ID/revision, chunk ID, index run ID, graph path when applicable and safe snippet. Django re-checks source access before returning citation text.

## Embeddings

Use a configurable provider adapter. Default target for sensitive corpus is local/replaceable embeddings. Gemini embeddings are allowed only for an approved low-risk corpus after provider plan, retention, region and DPA review. Model/dimension changes force a new run/full reindex; never hard-code undocumented dimensions into schema.

## TARGET staged lifecycle

```text
source manifest → staging build → schema/count/vector/ACL/golden-query validation
→ conditional active-pointer promotion → immutable history
```

One active index pointer per scope. Promotion and rollback use one transaction with row lock/conditional version update; rollback changes pointer, never deletes run evidence. A failed stage remains non-serving.

## Query behavior

- actor scope filters source labels **before** vector ranking;
- retrieval caps candidates and traversal depth;
- missing citation, stale run or revoked access returns fail-closed no-answer/handoff;
- generated summaries are derived output, never source-of-truth facts.

## Required tests

- Paragraph group/language/draft/verification exclusion;
- Product scope exclusion;
- source revision/revocation invalidation;
- citation/index-run integrity;
- cross-scope denial before ranking;
- vector model/dimension migration;
- concurrent promotion/rollback and one active pointer;
- golden retrieval quality and latency measured in declared environment.

## References

- [Master GraphRAG target](../multi_agent_crm_upgrade_specification.md#6-graphrag-lite-target)
- [Knowledge delivery status](../site/ai-delivery-status.md)
