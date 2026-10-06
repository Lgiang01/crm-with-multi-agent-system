"""
tests/phase09/test_invariants.py

Phase 09 WP6: Dedicated Architectural Invariant Test Suite.
Verifies the 4 Non-Negotiable Invariants:
- INVAR-P09-01: Zero Domain Mutation (Product Fit is Read-only Draft, zero mutations on CRM DB).
- INVAR-P09-02: Strict Pre-retrieval ACL & Citation Revalidation Gate (SHA-256 live hash check).
- INVAR-P09-03: Fail-Closed No-Answer (Zero fabricated confidence on evidence gap).
- INVAR-P09-04: Role Matrix & Adversarial Security (PII scrubbed, cross-dept denial).
"""

from decimal import Decimal
import json
import uuid
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.cache import cache
from django.test import Client, TestCase
from django.utils import timezone

from agent_runtime.dto.sales_guidance_dtos import (
    GuidanceStatus,
    ProductFitDraftDTO,
    SalesGuidanceRequestDTO,
    scrub_pii,
)
from agent_runtime.models.enums import (
    GraphEntityType,
    GraphRelationType,
    IndexRunStatus,
    IndexSlot,
)
from agent_runtime.models.graphrag import (
    GraphRAGChunk,
    GraphRAGEntity,
    GraphRAGRelation,
)
from agent_runtime.models.knowledge_index import (
    KnowledgeActivePointer,
    KnowledgeIndexRun,
)
from agent_runtime.policy.actor_context import ActorContext
from agent_runtime.services.citation_revalidation import CitationRevalidationGate
from agent_runtime.services.graphrag.embedding import MockEmbeddingProvider
from agent_runtime.services.graphrag.manifest import SourceManifestAdapter
from agent_runtime.services.sales_guidance import SalesGuidanceService
from agent_runtime.services.scoped_cache import ScopedGuidanceCache
from common.models import Department
from crm.models import Company, Contact, Currency, Deal, Lead, Output, Product, Request, Stage
from help.models import Page, Paragraph

User = get_user_model()


class Phase09InvariantsTestCase(TestCase):
    """Rigorous verification of Phase 09 Architectural Invariants."""

    def setUp(self):
        cache.clear()
        ScopedGuidanceCache.invalidate_all()
        self.client = Client()

        # 1. Departments and Groups
        Group.objects.get_or_create(name='co-workers')
        self.dept_sales = Department.objects.create(name="Sales Dept Invariants")
        self.dept_other = Department.objects.create(name="Other Dept Invariants")
        self.group_sales = Group.objects.create(name="Sales Group Invariants")
        self.group_other = Group.objects.create(name="Other Group Invariants")

        # 2. Users
        self.sales_user = User.objects.create_user(
            username="sales_inv_user",
            email="sales_inv@test.com",
            password="password123",
            is_staff=True,
        )
        self.sales_user.groups.add(self.group_sales)
        self.sales_actor = ActorContext.from_user(self.sales_user)

        self.other_user = User.objects.create_user(
            username="other_inv_user",
            email="other_inv@test.com",
            password="password123",
            is_staff=True,
        )
        self.other_user.groups.add(self.group_other)
        self.other_actor = ActorContext.from_user(self.other_user)

        # 3. Currency, Stage & Product
        self.currency = Currency.objects.create(name="USD", is_state_currency=True)
        self.stage = Stage.objects.create(name="Evaluation", department_id=self.group_sales.id)

        self.product = Product.objects.create(
            name="CloudCRM Enterprise Edition",
            description="Dedicated 24/7 SLA with 99.95% uptime guarantee.",
            price=Decimal("20000.00"),
            currency=self.currency,
            on_sale=True,
            department_id=self.group_sales.id,
        )
        self.prod_hash = SourceManifestAdapter.calculate_product_hash(self.product)

        # 4. Knowledge & Chunks
        self.index_run = KnowledgeIndexRun.objects.create(
            slot=IndexSlot.BLUE,
            status=IndexRunStatus.ACTIVE,
        )
        self.pointer = KnowledgeActivePointer.objects.create(
            scope="global",
            active_run=self.index_run,
            version_token=str(uuid.uuid4()),
            version=1,
        )

        self.help_page = Page.objects.create(title="Policy Documents", language_code="vi")
        self.para = Paragraph.objects.create(
            document=self.help_page,
            title="Enterprise Uptime Policy",
            content="Gói Enterprise cam kết 99.95% uptime và bồi thường 10% nếu gián đoạn quá 20 phút.",
            language_code="vi",
            draft=False,
            verification_required=False,
        )
        self.para.groups.add(self.group_sales)
        self.para_hash = SourceManifestAdapter.calculate_paragraph_hash(self.para)

        embedder = MockEmbeddingProvider(dimensions=768)
        self.chunk_para = GraphRAGChunk.objects.create(
            index_run=self.index_run,
            source_model="help.paragraph",
            source_id=str(self.para.id),
            source_revision=self.para_hash,
            chunk_index=0,
            text_content=self.para.content,
            token_count=35,
            embedding=embedder.embed_text(self.para.content),
            allowed_groups=[self.group_sales.id],
            is_public=False,
            is_draft=False,
            is_unverified=False,
        )

        self.deal = Deal.objects.create(
            name="Enterprise Banking Contract",
            amount=Decimal("100000.00"),
            currency=self.currency,
            stage=self.stage,
            owner=self.sales_user,
            department=self.group_sales,
            next_step="Executive Signoff",
            next_step_date=timezone.now().date(),
        )

        self.service = SalesGuidanceService()

    # =========================================================================
    # INVARIANT 1: ZERO DOMAIN MUTATION (INVAR-P09-01)
    # =========================================================================

    def test_invar_01_zero_domain_mutation_guarantee(self):
        """
        INVAR-P09-01: Product Fit analysis must strictly produce a Read-Only Draft DTO.
        Cấm tuyệt đối INSERT / UPDATE / DELETE trên crm.Deal, Product, Output, Request, Lead, Contact.
        """
        deal_count_init = Deal.objects.count()
        output_count_init = Output.objects.count()
        product_count_init = Product.objects.count()
        request_count_init = Request.objects.count()
        lead_count_init = Lead.objects.count()
        contact_count_init = Contact.objects.count()
        company_count_init = Company.objects.count()

        deal_before = Deal.objects.get(id=self.deal.id)

        # 1. Execute multiple guidance and recommendation passes
        for _ in range(5):
            self.service.get_product_recommendations(deal_id=self.deal.id, request_id=None, actor=self.sales_actor)
            req_dto = SalesGuidanceRequestDTO(
                query="Enterprise uptime policy",
                scope="deal",
                deal_id=self.deal.id,
                include_product_fit=True,
            )
            self.service.get_sales_guidance(req_dto, self.sales_actor)

        # 2. Assert zero table counts mutated
        self.assertEqual(Deal.objects.count(), deal_count_init, "Deal count altered!")
        self.assertEqual(Output.objects.count(), output_count_init, "Output count altered!")
        self.assertEqual(Product.objects.count(), product_count_init, "Product count altered!")
        self.assertEqual(Request.objects.count(), request_count_init, "Request count altered!")
        self.assertEqual(Lead.objects.count(), lead_count_init, "Lead count altered!")
        self.assertEqual(Contact.objects.count(), contact_count_init, "Contact count altered!")
        self.assertEqual(Company.objects.count(), company_count_init, "Company count altered!")

        # 3. Assert target Deal object was not updated
        deal_after = Deal.objects.get(id=self.deal.id)
        self.assertEqual(deal_before.amount, deal_after.amount)
        self.assertEqual(deal_before.stage_id, deal_after.stage_id)
        self.assertEqual(deal_before.next_step, deal_after.next_step)

    def test_invar_01_product_fit_draft_dto_frozen_and_draft_only(self):
        """
        INVAR-P09-01: ProductFitDraftDTO is immutable (frozen) and cannot have is_draft=False.
        """
        draft = self.service.get_product_recommendations(deal_id=self.deal.id, request_id=None, actor=self.sales_actor)
        self.assertTrue(draft.is_draft)
        self.assertEqual(draft.draft_status, "DRAFT")
        self.assertTrue(draft.human_verification_required)

        # Attempting mutation must raise ValidationError
        with self.assertRaises(Exception):
            draft.is_draft = False

    # =========================================================================
    # INVARIANT 2: STRICT PRE-RETRIEVAL ACL & REVALIDATION (INVAR-P09-02)
    # =========================================================================

    def test_invar_02_pre_retrieval_acl_excludes_unauthorized_groups(self):
        """
        INVAR-P09-02: Pre-retrieval SQL Q-filter strictly excludes chunks not in actor's groups.
        """
        req_dto = SalesGuidanceRequestDTO(
            query="Enterprise uptime policy",
            scope="global",
            min_similarity=0.0,
        )

        # Other user does NOT belong to sales group -> must return NO_RELEVANT_KNOWLEDGE
        res = self.service.get_sales_guidance(req_dto, self.other_actor)
        self.assertEqual(res.status, GuidanceStatus.NO_RELEVANT_KNOWLEDGE)
        self.assertEqual(len(res.citations), 0)

    def test_invar_02_citation_revalidation_stale_hash_exclusion(self):
        """
        INVAR-P09-02: Citation Revalidation Gate filters out chunks whose SHA-256 hash
        does not match the live database record.
        """
        from agent_runtime.dto.sales_guidance_dtos import CitationDTO
        gate = CitationRevalidationGate()

        # Mutate live paragraph text, altering its live hash
        self.para.content = "MUTATED CONTENT: Uptime policy is now only 80%."
        self.para.save()

        cite = CitationDTO(
            citation_id="cite_inv_stale",
            source_model="help.paragraph",
            source_id=str(self.para.id),
            source_revision=self.para_hash,
            graph_path=["POLICY:enterprise-uptime"],
            safe_snippet="Old snippet",
            verified_at=timezone.now(),
        )

        # Gate must detect revision mismatch and drop the citation
        valid, stale, conflict = gate.revalidate([cite], self.sales_actor)
        self.assertEqual(len(valid), 0, "Stale revision must be dropped by revalidation gate!")
        self.assertEqual(len(stale), 1, "Must be classified as stale!")

    def test_invar_02_citation_revalidation_draft_and_deleted_exclusion(self):
        """
        INVAR-P09-02: Chunks referencing draft or deleted records are pruned.
        """
        from agent_runtime.dto.sales_guidance_dtos import CitationDTO
        gate = CitationRevalidationGate()

        cite = CitationDTO(
            citation_id="cite_inv_draft",
            source_model="help.paragraph",
            source_id=str(self.para.id),
            source_revision=self.para_hash,
            graph_path=["POLICY:enterprise-uptime"],
            safe_snippet="Draft snippet",
            verified_at=timezone.now(),
        )

        # 1. Mark paragraph as draft
        self.para.draft = True
        self.para.save()
        valid, stale, conflict = gate.revalidate([cite], self.sales_actor)
        self.assertEqual(len(valid), 0, "Draft records must be pruned!")

        # 2. Delete paragraph entirely
        self.para.delete()
        valid, stale, conflict = gate.revalidate([cite], self.sales_actor)
        self.assertEqual(len(valid), 0, "Deleted records must be pruned!")

    # =========================================================================
    # INVARIANT 3: FAIL-CLOSED NO-ANSWER (INVAR-P09-03)
    # =========================================================================

    def test_invar_03_zero_evidence_strictly_enforces_zero_confidence(self):
        """
        INVAR-P09-03: When citations are empty after revalidation,
        status must be NO_RELEVANT_KNOWLEDGE and confidence strictly 0.0 (Zero Fabricated Confidence).
        """
        req_dto = SalesGuidanceRequestDTO(
            query="Totally unsupported inquiry about quantum mechanics",
            scope="global",
            min_similarity=0.99,
        )

        res = self.service.get_sales_guidance(req_dto, self.sales_actor)

        self.assertEqual(res.status, GuidanceStatus.NO_RELEVANT_KNOWLEDGE)
        self.assertEqual(res.confidence, 0.0)
        self.assertEqual(len(res.citations), 0)
        self.assertIsNone(res.answer_text)

    # =========================================================================
    # INVARIANT 4: ROLE MATRIX & ADVERSARIAL DEFENSE (INVAR-P09-04)
    # =========================================================================

    def test_invar_04_pii_redaction_guarantee(self):
        """
        INVAR-P09-04: Emails, phone numbers, and bearer credentials must be 100% scrubbed.
        """
        raw_text = (
            "Contact CEO at alice@enterprise.com or call 0987654321. "
            "Auth token is Bearer eyJhbGciOiJIUzI1Ni. Secret: sk-live-12345."
        )
        scrubbed = scrub_pii(raw_text)

        self.assertNotIn("alice@enterprise.com", scrubbed)
        self.assertNotIn("0987654321", scrubbed)
        self.assertNotIn("Bearer eyJhbGciOiJIUzI1Ni", scrubbed)
        self.assertNotIn("sk-live-12345", scrubbed)

        self.assertIn("[REDACTED_EMAIL]", scrubbed)
        self.assertIn("[REDACTED_PHONE]", scrubbed)
        self.assertIn("[REDACTED_SECRET]", scrubbed)

    def test_invar_04_cross_department_idor_rejection_at_api_boundary(self):
        """
        INVAR-P09-04: API endpoint rejects cross-department object access with HTTP 403.
        """
        self.client.force_login(self.other_user)

        # Attempt to access sales department Deal guidance
        res = self.client.post(
            "/api/v1/sales/guidance/query",
            data=json.dumps({
                "query": "Enterprise uptime policy",
                "deal_id": self.deal.id,
                "scope": "deal",
            }),
            content_type="application/json",
        )

        self.assertEqual(res.status_code, 403)
        self.assertEqual(res.json()["error"]["code"], "FORBIDDEN")
