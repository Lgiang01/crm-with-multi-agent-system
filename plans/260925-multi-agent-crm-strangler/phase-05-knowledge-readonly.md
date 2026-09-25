---
phase: 5
title: "Knowledge Read-Only and Staged Index"
status: pending
priority: P2
effort: "5-7d"
dependencies: [1, 3, 4]
---

# Phase 5: Knowledge Read-Only and Staged Index

## Overview

Build ACL-filtered local retrieval and limited relational traversal for approved paragraphs/products. It stays read-only and excludes global/community GraphRAG features.

## Requirements

- Approved source selection respects Paragraph groups/language/draft/verification and Product scope.
- Source revisions/access labels/index run IDs travel through chunk/entity/relation/citation.
- Local or approved low-risk embedding provider; model/dimension metadata pinned.
- Staging index promotion with one active pointer per scope and rollback evidence.

## Related Code Files

- Create: knowledge models/migrations, indexer task, source manifest, retrieval service, citation DTOs and tests.
- Modify: admin/source hooks only to enqueue eligible source changes after transaction commit.
- Create: golden retrieval and ACL/revocation test fixtures.

## Implementation Steps

1. Define PostgreSQL/pgvector migrations and source/index schemas; no raw production DDL.
2. Implement publishability/source manifest service.
3. Implement chunking, embedding adapter and validated entity/relation extraction for staging run.
4. Implement retrieval with actor access filtering before ranking, bounded candidates and 1–2 hop traversal.
5. Build citation revalidation against source record/revision/access.
6. Implement row-locked active-pointer promotion/rollback and immutable run evidence.
7. Create golden queries, denial tests, source-revocation tests and model-dimension reindex tests.

## Success Criteria

- [ ] Unauthorized/draft/unverified/revoked source cannot surface.
- [ ] Every answer has verifiable source revision and index run ID, or fails closed.
- [ ] Exactly one active pointer exists per scope.
- [ ] Failed staging run cannot serve traffic.
- [ ] No Deal/payment/contact/private mail/chat data enters global index.

## Risk Assessment

Knowledge access leak is higher risk than low recall. Favor fail-closed retrieval, explicit corpus allowlist and simple local search over Global/Leiden complexity.
