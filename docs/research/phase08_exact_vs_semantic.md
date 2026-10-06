# Research Report: Exact-vs-Semantic Match Authority Patterns
**Phase**: Phase 08 — Agent 3 Operations  
**Domain**: GraphRAG Hybrid Search Integration vs Deterministic Authority  
**Author**: Subagent-1 (Context7 & Operations Research Specialist)  

---

## 1. Ground Truth Hierarchy: Exact Dominates Semantic

In AI-enhanced CRM systems, combining neural search (GraphRAG vector embeddings) with deterministic SQL lookup creates a tension between recall and precision:
- **Vector search (Recall)**: Discovers candidates who may have misspelled names, domain abbreviations, or semantic affinities (e.g. "TechCorp" vs "Technology Corporation").
- **Deterministic lookup (Precision & Authority)**: Guarantees 100% certainty when digital identifiers match (RFC 2822 normalized email addresses, E.164 phone numbers).

### Core Rule: INVAR-P08-02
Under all circumstances:
$$\text{Confidence}(\text{Exact Match}) = 1.0$$
$$\text{Confidence}(\text{Semantic Match}) \le 0.85$$

1. Exact match candidate receives `is_exact_match_authority = True` and badge `EXACT_MATCH_AUTHORITY`.
2. Vector similarity scores are prohibited from upgrading heuristic candidates to 1.0.
3. If an exact match is discovered, it is sorted at the apex of the candidate list.
4. When only semantic matches are discovered (confidence < 0.85), `verification_required` is set to `True` on the candidate DTO, enforcing human cross-checking before conversion.

---

## 2. Evidence Citation Format

Every candidate match must provide traceable evidence links:
- For exact email match: `contact:<id>:email` or `lead:<id>:email`.
- For phone match: `contact:<id>:phone` or `lead:<id>:phone`.
- For GraphRAG vector match: citations referencing `chunk_id` and `entity_id` from the active Knowledge index run (`Phase 07`).

