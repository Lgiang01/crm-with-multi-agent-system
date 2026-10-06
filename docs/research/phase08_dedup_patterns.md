# Research Report: Entity Resolution & Deduplication Patterns in Multi-Agent CRM
**Phase**: Phase 08 — Agent 3 Operations  
**Domain**: CRM Intake, Deduplication Hierarchy, and Shadow Evaluation  
**Author**: Subagent-1 (Context7 & Operations Research Specialist)  

---

## 1. Deduplication Hierarchy & Authority Precedence

In enterprise CRM systems, resolving counterparties from unstructured or semi-structured inbound requests requires a strict match hierarchy rather than a flat similarity threshold.

```
┌────────────────────────────────────────────────────────┐
│ 1. EXACT MATCH AUTHORITY (Confidence: 1.0)            │
│    - Email exact match (parsed addr lowercase)         │
│    - Phone digits normalization (E.164 / cleaned)      │
│    - Tag: EXACT_MATCH_AUTHORITY                        │
│    - Overrides any heuristic or vector score           │
├────────────────────────────────────────────────────────┤
│ 2. DETERMINISTIC HEURISTIC (Confidence: 0.85 - 0.95)   │
│    - Exact Company Name match                          │
│    - First name + Last name phonetic / normalized      │
│    - Secondary email or phone match                    │
├────────────────────────────────────────────────────────┤
│ 3. SEMANTIC VECTOR RETRIEVAL (Confidence: 0.60 - 0.84) │
│    - Phase 07 GraphRAG embeddings (text-embedding-004) │
│    - Candidate discovery only; CANNOT override 1.0     │
│    - Triggers verification_required = True             │
└────────────────────────────────────────────────────────┘
```

### Precedence Invariants
- **INVAR-P08-02 (Exact Match Dominance)**: When an exact email or phone match exists in the database, its confidence score is permanently fixed to `1.0`. It receives the `EXACT_MATCH_AUTHORITY` tag and ranks #1 among all candidates. Semantic vectors from GraphRAG may propose supplementary candidates, but can never dethrone an exact match.
- **Conflict Resolution**: If both an exact Contact and an exact Lead are found for an inbound Request, the system does not silently merge them (enforcing `INVAR-P08-04`). Instead, both are presented to the operator with clear evidence citations so the human can decide which relationship to link.

---

## 2. Shadow Evaluation & Zero Source Mutation

### Invariant INVAR-P08-01
Under `SHADOW` and `DRAFT` rollout modes:
- **Zero Database Writes**: No rows inserted, updated, or deleted in `crm_request`, `crm_contact`, `crm_lead`, `crm_deal`, or `crm_company`.
- **Zero Ledger Records**: No execution claims written to `ToolInvocation` or `ExecutionLedger`.
- **Zero Outbox Events**: No events published to `OutboxEvent`.
- **Measurement**: Dedup accuracy and candidate rankings are computed strictly in-memory or persisted solely in non-mutating query logs for offline calibration.

---

## 3. Anti-Patterns to Prevent
1. **Auto-Merge without Human Approval**: Merging duplicate contacts or companies automatically leads to catastrophic data loss (e.g. combining two different people who share a generic company email). General merge is explicitly banned by `STATIC_DENY_MUTATIONS`.
2. **Threshold Drift**: Allowing vector cosine similarity (>0.82) to automatically create domain links causes hallucinations when customer names are generic. Semantic scores only nominate candidates for human review.
3. **Cross-Department Data Leakage**: Candidates belonging to another department must be filtered out unless the operator has multi-department or chief privileges (`PERM-02`).

