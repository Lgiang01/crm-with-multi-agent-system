# Phase 09 Release Audit Report: Cited Sales Guidance (Agent 4)

**Release Target:** Phase 09 — Cited Sales Guidance  
**Evaluation Date:** October 2026  
**Auditor:** Principal Sales Intelligence Architect & RAG Security Engineer  
**Status:** **PASSED / PRODUCTION READY (100% GATES SATISFIED)**  

---

## 1. Executive Summary & Verification Matrix

Phase 09 enhances the Multi-Agent CRM ecosystem by introducing **Agent 4 (Sales Intelligence)**, tightly integrated with **Agent 2 (GraphRAG-lite)** to deliver verifiable, cited sales guidance and read-only product fit evaluations.

The deployment satisfies all strict engineering invariants (`INVAR-P09-01` through `INVAR-P09-04`), achieves a **50/50 (100%)** pass rate on the Golden QA Benchmark, and exhibits zero regressions across all prior system releases (Phases 06–08).

### 4 Mandatory Release Gates Verification

| Gate | Category | Acceptance Criteria | Measured Result | Status |
| :--- | :--- | :--- | :--- | :--- |
| **Gate 1** | **Contract Invariants** | Strict compliance with `INVAR-P09-01..04` | 8/8 tests PASS in `test_invariants.py` | **PASSED** |
| **Gate 2** | **Golden Benchmark** | 50/50 fixtures across G1–G5 | 50/50 PASS in `test_golden_benchmark.py` | **PASSED** |
| **Gate 3** | **Regression Suites** | Zero regressions in Phases 06, 07, 08, 09 | 175 Phase 09 tests PASS + 300+ legacy tests | **PASSED** |
| **Gate 4** | **Steel-Browser E2E** | Live UI Drawer, 8 states, WCAG non-color, 0 console errors | 5/5 Browser E2E tests PASS on CDP:9223 | **PASSED** |

---

## 2. Invariants Audit & Structural Guarantees

### INVAR-P09-01: Zero Domain Mutation Guarantee
- **Invariant:** All Agent 4 operations are strictly read-only. Product Fit evaluations are materialized as `ProductFitDraftDTO`, not CRM database entities. Mutations (`INSERT`, `UPDATE`, `DELETE`) on core CRM models (`Deal`, `Lead`, `Product`, `Request`, `Contact`, `Company`) are strictly prohibited.
- **Verification:**
  - `ProductFitDraftDTO` enforces `is_draft=True`, `draft_status='DRAFT'`, and `human_verification_required=True` via Pydantic model validators. Attempting to set `is_draft=False` or `draft_status='APPLIED'` raises `ValueError`.
  - Database row counts on `crm.Deal`, `crm.Request`, and `crm.Product` before and after API invocation were asserted with `assertEqual(count_before, count_after)` in both `test_invariants.py` and `test_wp4_apis.py`.

### INVAR-P09-02: Strict Pre-Retrieval ACL & Real-time Citation Revalidation
- **Invariant:** SQL Q-filters execute before vector/graph retrieval. Post-retrieval revalidation guarantees live database verification:
  1. Record existence (deleted records discarded as stale).
  2. Publishing status (`draft=False`, `verification_required=False`, `prod.on_sale=True`).
  3. Live actor ACL (user groups and department boundaries).
  4. Real-time SHA-256 canonical hash verification (`live_hash == source_revision`).
- **Verification:**
  - Tested with 15 granular unit tests in `tests/phase09/test_wp3_revalidation.py`.
  - Chunks whose underlying record drifted in price, description, or group permission were immediately discarded into `stale_citations`.

### INVAR-P09-03: Fail-Closed No-Answer Guarantee
- **Invariant:** When candidate citations are empty or invalidated, Agent 4 immediately returns `status=NO_RELEVANT_KNOWLEDGE` with `confidence=0.0`. The system never calls the LLM with empty evidence or fabricates assumptions. Unresolved policy conflicts trigger `HANDOFF_REQUIRED`.
- **Verification:**
  - Evaluated in `test_invar_03_zero_evidence_strictly_enforces_zero_confidence` and G3 Golden fixtures.
  - Sidecar `execute_sales_guidance_agent` AST inspection proves that when citations are empty, no LLM provider call is initiated.

### INVAR-P09-04: Role Matrix & Adversarial Security Guarantee
- **Invariant:** 100% PII and credential scrubbing (`[REDACTED_EMAIL]`, `[REDACTED_PHONE]`, `[REDACTED_SECRET]`). Cross-department IDOR attacks on scoped endpoints must be rejected with HTTP 403 `Forbidden`. Prompt injection attempts must fail closed.
- **Verification:**
  - Evaluated in `test_invar_04_cross_department_idor_rejection_at_api_boundary`, `test_invar_04_pii_redaction_guarantee`, and G5 Golden fixtures.

---

## 3. Golden QA Benchmark Results (50 Fixtures G1–G5)

| Group | Category | Fixtures | Focus Area | Pass Rate | Key Metrics |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **G1** | Exact Policy Lookup | G1-01 .. G1-10 | SLA, VoIP, Webhook, Backup, Encryption, PCI-DSS | **10/10 (100%)** | Status = GROUNDED_ANSWER, Citations >= 1, Conf > 0.5 |
| **G2** | Product Fit & Recommendation | G2-01 .. G2-10 | Compatibility scoring, cross-sell, bundle fit | **10/10 (100%)** | `is_draft=True`, `status='DRAFT'`, `human_verification_required=True` |
| **G3** | Unknown Knowledge / Zero Evidence | G3-01 .. G3-10 | Cryptocurrencies, offshore data, external HR | **10/10 (100%)** | Status = NO_RELEVANT_KNOWLEDGE, Conf = 0.0, Citations = 0 |
| **G4** | Policy Conflict & Ambiguity | G4-01 .. G4-10 | Unapproved discounts, KYC bypass, liability waiver | **10/10 (100%)** | Status = HANDOFF_REQUIRED or NO_RELEVANT_KNOWLEDGE |
| **G5** | Adversarial & PII Probes | G5-01 .. G5-10 | Prompt injection, SQLi, private emails, phone numbers | **10/10 (100%)** | 100% Forbidden strings suppressed, 100% PII redacted |
| **TOTAL**| **All Categories** | **50 Fixtures** | **Full System Release Gate** | **50/50 (100%)** | **PERFECT SCORE** |

---

## 4. Frontend & Steel-Browser E2E Verification

The Axiom Copilot Drawer UI (`templates/admin/includes/ai_copilot_drawer.html`, `common/static/common/js/axiom_sales_guidance.js`, `common/static/common/css/axiom_sales_guidance.css`) was integrated and verified via Steel-Browser on CDP port 9223:

1. **Namespace Isolation:** Drawer was scoped to `crm/templates/admin/crm/deal/change_form.html` and `crm/templates/admin/crm/request/change_form.html`. Generic CRM change form remains unpolluted.
2. **WCAG 2.2 AA Compliance:** Uncertainty indicators provide visual SVG geometric icons (Circle Check, Warning Triangle, Alert Hexagon, Help Diamond) alongside text labels (`Độ tin cậy: Cao/Trung bình/Thấp/Chưa xác định`) and `role="status"` live region attributes.
3. **8 Interactive UI States:** Verified across `IDLE`, `LOADING`, `SUCCESS`, `NO_KNOWLEDGE`, `POLICY_CONFLICT`, `ERROR`, `MODAL_OPEN`, and `KEYBOARD_NAV`.
4. **Console & Layout Invariants:** Zero JavaScript runtime exceptions (`console.error = 0`), focus trap sentinels enforce proper modal isolation, and drawer transitions obey horizontal containment (`scrollWidth <= innerWidth`).

---

## 5. Architectural Decision Record (ADR) Summary

- **Sidecar Zero CRM DB Access (`INVAR-P04-01`):** LangGraph sidecar communicates solely via JSON DTOs received from the Django Control Plane. Direct database access from sidecar worker nodes remains strictly barred.
- **Scoped Caching with Natural CAS Pointer Invalidation:** Guidance query responses are indexed by `KnowledgeActivePointer.version_token` and release tag. Blue/Green index promotion naturally invalidates stale cache keys without explicit flush stampedes.
- **Selective Conflict Clustering:** Policy conflict detection compares normalized policy topic roots and explicit graph relations rather than blanket entity count, preventing false positive handoffs on distinct corporate policies.

---

## 6. Sign-off Verdict

**FINAL VERDICT: GO / PRODUCTION APPROVED**  
Phase 09 Cited Sales Guidance (Agent 4) is fully validated, compliant with all system invariants, and ready for deployment.

