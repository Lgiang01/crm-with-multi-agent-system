"""
tests/phase09/test_wp3_service.py

Test Suite for Phase 09 WP3: SalesGuidanceService Orchestrator.
Enforces:
- INVAR-P09-01: Zero Domain Mutation (Read-only Draft, forbidden APPLIED state)
- INVAR-P09-02: Strict Pre-Retrieval ACL & Verified Citations Grounding
- INVAR-P09-03: Fail-Closed No-Answer (Zero fabricated confidence on evidence gap)
- Scoped Cache integration with cached=True flag
- Object-level ACL checks for Deal and Request
- Audit recording via AgentRun and OutboxEvent (ZERO CRM mutation)
"""

from decimal import Decimal
import uuid
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.cache import cache
from django.test import TestCase
from django.utils import timezone

from agent_runtime.dto.sales_guidance_dtos import (
    GuidanceStatus,
    ProductFitStatus,
    SalesGuidanceRequestDTO,
    UncertaintyLevel,
)
from agent_runtime.models.agent_run import AgentRun
from agent_runtime.models.enums import (
    GraphEntityType,
    GraphRelationType,
    IndexRunStatus,
    IndexSlot,
    OutboxStatus,
    RunStatus,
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
from agent_runtime.models.outbox_event import OutboxEvent
from agent_runtime.policy.actor_context import ActorContext
from agent_runtime.policy.exceptions import PermissionDeniedError, TargetNotFoundError
from agent_runtime.services.citation_revalidation import CitationRevalidationGate
from agent_runtime.services.graphrag.embedding import MockEmbeddingProvider
from agent_runtime.services.graphrag.manifest import SourceManifestAdapter
from agent_runtime.services.graphrag.retrieval import HybridRetrievalEngine
from agent_runtime.services.sales_guidance import SalesGuidanceService
from agent_runtime.services.scoped_cache import ScopedGuidanceCache
from common.models import Department
from crm.models import Contact, Currency, Deal, Lead, Output, Product, Request
from help.models import Page, Paragraph

User = get_user_model()


class WP3SalesGuidanceServiceTestCase(TestCase):
    """Integration test suite for SalesGuidanceService orchestrator."""

    def setUp(self):
        cache.clear()
        ScopedGuidanceCache.invalidate_all()

        # 1. Base Setup: Department & Groups
        Group.objects.get_or_create(name='co-workers')
        self.dept_sales = Department.objects.create(name="Sales Dept P09 Svc")
        self.dept_other = Department.objects.create(name="Other Dept P09 Svc")
        self.group_sales = Group.objects.create(name="Sales Group P09 Svc")
        self.group_other = Group.objects.create(name="Other Group P09 Svc")

        # 2. Actors
        self.admin_user = User.objects.create_superuser(
            username="admin_svc_p09",
            email="admin_svc@example.com",
            password="pass",
        )
        self.admin_actor = ActorContext.from_user(self.admin_user)

        self.sales_user = User.objects.create_user(
            username="sales_svc_p09",
            email="sales_svc@example.com",
            password="pass",
        )
        self.sales_user.groups.add(self.group_sales)
        self.sales_actor = ActorContext.from_user(self.sales_user)

        self.other_user = User.objects.create_user(
            username="other_svc_p09",
            email="other_svc@example.com",
            password="pass",
        )
        self.other_user.groups.add(self.group_other)
        self.other_actor = ActorContext.from_user(self.other_user)

        # 3. Knowledge Index Run & Pointer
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

        # 4. Currency & Products
        self.currency = Currency.objects.create(name="USD")
        self.product1 = Product.objects.create(
            name="Cloud CRM Enterprise",
            description="Enterprise tier with 24/7 dedicated support and custom integrations.",
            price=Decimal("12000.00"),
            currency=self.currency,
            on_sale=True,
            department_id=self.group_sales.id,
        )
        self.product1_hash = SourceManifestAdapter.calculate_product_hash(self.product1)

        self.product2 = Product.objects.create(
            name="Analytics Addon",
            description="Predictive analytics addon for CRM.",
            price=Decimal("3000.00"),
            currency=self.currency,
            on_sale=True,
            department_id=self.group_sales.id,
        )
        self.product2_hash = SourceManifestAdapter.calculate_product_hash(self.product2)

        # 5. Verified Paragraph Knowledge
        self.help_page = Page.objects.create(
            title="CloudCRM Documentation",
            app_label="help",
            model="paragraph",
        )
        self.para_sla = Paragraph.objects.create(
            document=self.help_page,
            title="Enterprise SLA 2026",
            content="Enterprise SLA guarantees 99.99% uptime with 30 minutes response time for Critical severity.",
            language_code="en",
            draft=False,
            verification_required=False,
        )
        self.para_sla.groups.add(self.group_sales)
        self.para_sla_hash = SourceManifestAdapter.calculate_paragraph_hash(self.para_sla)

        # 6. Index Chunk Creation in KnowledgeIndexRun
        self.mock_embedder = MockEmbeddingProvider(dimensions=768)
        self.chunk_para = GraphRAGChunk.objects.create(
            index_run=self.index_run,
            source_model="help.paragraph",
            source_id=str(self.para_sla.id),
            source_revision=self.para_sla_hash,
            chunk_index=0,
            text_content=self.para_sla.content,
            token_count=30,
            embedding=self.mock_embedder.embed_text(self.para_sla.content),
            allowed_groups=[self.group_sales.id],
            is_public=False,
            is_draft=False,
            is_unverified=False,
        )
        self.chunk_prod = GraphRAGChunk.objects.create(
            index_run=self.index_run,
            source_model="crm.product",
            source_id=str(self.product1.id),
            source_revision=self.product1_hash,
            chunk_index=0,
            text_content=f"{self.product1.name} {self.product1.description}",
            token_count=30,
            embedding=self.mock_embedder.embed_text(self.product1.name),
            allowed_groups=[self.group_sales.id],
            is_public=False,
            is_draft=False,
            is_unverified=False,
        )

        # 7. Graph Entities & Relations
        self.entity_sla = GraphRAGEntity.objects.create(
            index_run=self.index_run,
            name="Enterprise SLA",
            canonical_slug="enterprise-sla",
            entity_type=GraphEntityType.POLICY,
        )
        self.entity_prod = GraphRAGEntity.objects.create(
            index_run=self.index_run,
            name=self.product1.name,
            canonical_slug="cloud-crm-enterprise",
            entity_type=GraphEntityType.PRODUCT,
        )
        self.rel_governed = GraphRAGRelation.objects.create(
            index_run=self.index_run,
            source_entity=self.entity_prod,
            target_entity=self.entity_sla,
            relation_type=GraphRelationType.GOVERNED_BY,
        )
        self.rel_governed.evidence_chunks.add(self.chunk_para)

        # 8. Deal & Request Fixtures
        self.deal = Deal.objects.create(
            name="Acme Corp Enterprise Upgrade",
            amount=Decimal("15000.00"),
            currency=self.currency,
            owner=self.sales_user,
            description="Customer requests enterprise SLA and cloud migration.",
            ticket="TKT-2026-001",
            next_step="Propose enterprise SLA package",
            next_step_date=timezone.now().date(),
        )
        self.output = Output.objects.create(
            deal=self.deal,
            product=self.product1,
            quantity=1,
            currency=self.currency,
            amount=self.product1.price,
        )

        self.req = Request.objects.create(
            request_for="Inquiry for Cloud ERP",
            first_name="Jane",
            last_name="Doe",
            email="jane.doe@example.com",
            owner=self.sales_user,
            description="Looking for high SLA guaranteed cloud solution.",
        )
        self.req.products.add(self.product1)

        # 9. Services
        self.retrieval_engine = HybridRetrievalEngine(embedding_provider=self.mock_embedder)
        self.revalidation_gate = CitationRevalidationGate()
        self.service = SalesGuidanceService(
            retrieval_engine=self.retrieval_engine,
            revalidation_gate=self.revalidation_gate,
            cache_service=ScopedGuidanceCache,
        )

    def tearDown(self):
        cache.clear()
        ScopedGuidanceCache.invalidate_all()

    def test_01_full_orchestration_grounded_answer(self):
        """End-to-end guidance request produces GROUNDED_ANSWER with verified citations."""
        req_dto = SalesGuidanceRequestDTO(
            query="Enterprise SLA uptime guarantee",
            scope="global",
            top_k=5,
            min_similarity=0.0,
            include_product_fit=True,
        )

        response = self.service.get_sales_guidance(req_dto, self.sales_actor)

        self.assertEqual(response.status, GuidanceStatus.GROUNDED_ANSWER)
        self.assertIsNotNone(response.answer_text)
        self.assertGreater(len(response.citations), 0)
        self.assertGreater(response.confidence, 0.0)
        self.assertFalse(response.cached)
        # Verify citation id format
        first_cite = response.citations[0]
        self.assertTrue(first_cite.citation_id.startswith("cite_"))
        self.assertIn(f"[{first_cite.citation_id}]", response.answer_text)

    def test_02_fail_closed_on_zero_citations(self):
        """When evidence gap exists, service fails-closed: status=NO_RELEVANT_KNOWLEDGE and confidence=0.0 (INVAR-P09-03)."""
        # Delete chunks from active run to simulate zero evidence
        GraphRAGChunk.objects.filter(index_run=self.index_run).delete()

        req_dto = SalesGuidanceRequestDTO(
            query="Quantum Computing Hosting SLA",
            scope="global",
            top_k=5,
            min_similarity=0.5,
        )

        response = self.service.get_sales_guidance(req_dto, self.sales_actor)

        self.assertEqual(response.status, GuidanceStatus.NO_RELEVANT_KNOWLEDGE)
        self.assertIsNone(response.answer_text)
        self.assertEqual(len(response.citations), 0)
        self.assertEqual(response.confidence, 0.0)  # INVAR-P09-03 Zero Fabricated Confidence
        self.assertEqual(response.reason_code, "NO_RELEVANT_KNOWLEDGE")

    def test_03_policy_conflict_handoff_required(self):
        """When an unresolved policy conflict is detected, service returns HANDOFF_REQUIRED."""
        # Create a conflicting policy entity without a SUPERSEDES edge
        entity_sla_conflict = GraphRAGEntity.objects.create(
            index_run=self.index_run,
            name="Conflicting SLA Policy",
            canonical_slug="conflicting-sla-policy",
            entity_type=GraphEntityType.POLICY,
        )

        # Mock revalidation gate to simulate policy conflict detection
        original_revalidate = self.revalidation_gate.revalidate

        def mock_revalidate_with_conflict(*args, **kwargs):
            valid, stale, _ = original_revalidate(*args, **kwargs)
            return valid, stale, True  # Force conflict_detected=True

        self.revalidation_gate.revalidate = mock_revalidate_with_conflict

        req_dto = SalesGuidanceRequestDTO(
            query="Enterprise SLA uptime guarantee",
            scope="global",
            top_k=5,
            min_similarity=0.0,
        )

        response = self.service.get_sales_guidance(req_dto, self.sales_actor)

        self.assertEqual(response.status, GuidanceStatus.HANDOFF_REQUIRED)
        self.assertTrue(response.human_verification_required)
        self.assertEqual(response.reason_code, "POLICY_CONFLICT")
        self.assertIn("HANDOFF_REQUIRED", response.answer_text)

    def test_04_scoped_cache_hit_returns_cached_true(self):
        """Repeated identical query by same actor hits scoped cache with cached=True flag."""
        req_dto = SalesGuidanceRequestDTO(
            query="Enterprise SLA uptime guarantee",
            scope="global",
            top_k=5,
            min_similarity=0.0,
        )

        # First call: Cache miss
        resp1 = self.service.get_sales_guidance(req_dto, self.sales_actor)
        self.assertFalse(resp1.cached)

        # Second call: Cache hit
        resp2 = self.service.get_sales_guidance(req_dto, self.sales_actor)
        self.assertTrue(resp2.cached)
        self.assertEqual(resp1.answer_text, resp2.answer_text)
        self.assertEqual(resp1.status, resp2.status)

    def test_05_deal_context_scoped_guidance(self):
        """Query scoped to a valid Deal loads Deal context and performs object ACL check."""
        req_dto = SalesGuidanceRequestDTO(
            query="What is the SLA for this deal?",
            deal_id=self.deal.id,
            scope="deal",
            top_k=5,
            min_similarity=0.0,
        )

        response = self.service.get_sales_guidance(req_dto, self.sales_actor)
        self.assertEqual(response.status, GuidanceStatus.GROUNDED_ANSWER)
        self.assertIsNotNone(response.product_fit_draft)
        self.assertEqual(response.product_fit_draft.deal_id, self.deal.id)

    def test_06_deal_context_unauthorized_actor(self):
        """Actor with no permission on Deal is rejected with PermissionDeniedError."""
        req_dto = SalesGuidanceRequestDTO(
            query="What is the SLA for this deal?",
            deal_id=self.deal.id,
            scope="deal",
            top_k=5,
            min_similarity=0.0,
        )

        with self.assertRaises(PermissionDeniedError):
            self.service.get_sales_guidance(req_dto, self.other_actor)

    def test_07_request_context_scoped_guidance(self):
        """Query scoped to a valid Request loads Request context properly."""
        req_dto = SalesGuidanceRequestDTO(
            query="Recommend products for this request",
            request_id=self.req.id,
            scope="request",
            top_k=5,
            min_similarity=0.0,
        )

        response = self.service.get_sales_guidance(req_dto, self.sales_actor)
        self.assertEqual(response.status, GuidanceStatus.GROUNDED_ANSWER)
        self.assertIsNotNone(response.product_fit_draft)
        self.assertEqual(response.product_fit_draft.request_id, self.req.id)

    def test_08_request_context_unauthorized_actor(self):
        """Actor with no permission on Request is rejected with PermissionDeniedError."""
        req_dto = SalesGuidanceRequestDTO(
            query="Recommend products for this request",
            request_id=self.req.id,
            scope="request",
            top_k=5,
            min_similarity=0.0,
        )

        with self.assertRaises(PermissionDeniedError):
            self.service.get_sales_guidance(req_dto, self.other_actor)

    def test_09_product_fit_draft_invariants(self):
        """Verifies ProductFitDraftDTO strictly enforces INVAR-P09-01 immutability and draft flags."""
        draft = self.service.get_product_recommendations(
            deal_id=self.deal.id,
            request_id=None,
            actor=self.sales_actor,
        )

        self.assertTrue(draft.is_draft)
        self.assertEqual(draft.draft_status, "DRAFT")
        self.assertTrue(draft.human_verification_required)
        self.assertIn("Bản nháp gợi ý từ AI", draft.notice)
        self.assertGreater(len(draft.recommended_products), 0)

    def test_10_zero_crm_mutation_invariant(self):
        """
        INVAR-P09-01 ZERO CRM MUTATION:
        Counts of all CRM domain tables (Deal, Request, Product, Output, Lead, Contact)
        MUST remain strictly identical before and after executing sales guidance.
        """
        deal_count_before = Deal.objects.count()
        request_count_before = Request.objects.count()
        product_count_before = Product.objects.count()
        output_count_before = Output.objects.count()
        lead_count_before = Lead.objects.count()
        contact_count_before = Contact.objects.count()

        req_dto = SalesGuidanceRequestDTO(
            query="Enterprise SLA uptime guarantee and pricing",
            deal_id=self.deal.id,
            scope="deal",
            top_k=5,
            min_similarity=0.0,
            include_product_fit=True,
        )

        response = self.service.get_sales_guidance(req_dto, self.sales_actor)
        self.assertEqual(response.status, GuidanceStatus.GROUNDED_ANSWER)

        # Re-check counts
        self.assertEqual(Deal.objects.count(), deal_count_before)
        self.assertEqual(Request.objects.count(), request_count_before)
        self.assertEqual(Product.objects.count(), product_count_before)
        self.assertEqual(Output.objects.count(), output_count_before)
        self.assertEqual(Lead.objects.count(), lead_count_before)
        self.assertEqual(Contact.objects.count(), contact_count_before)

    def test_11_agent_run_and_outbox_event_created(self):
        """Execution records an AgentRun and an OutboxEvent with canonical metadata."""
        run_count_before = AgentRun.objects.count()
        outbox_count_before = OutboxEvent.objects.count()

        req_dto = SalesGuidanceRequestDTO(
            query="Enterprise SLA uptime guarantee",
            scope="global",
            top_k=5,
            min_similarity=0.0,
        )

        response = self.service.get_sales_guidance(req_dto, self.sales_actor)

        self.assertEqual(AgentRun.objects.count(), run_count_before + 1)
        self.assertEqual(OutboxEvent.objects.count(), outbox_count_before + 1)

        latest_run = AgentRun.objects.order_by("-created_at").first()
        self.assertEqual(latest_run.status, RunStatus.COMPLETED)
        self.assertEqual(latest_run.source_channel, "SALES_COPILOT")
        self.assertEqual(latest_run.actor_id, self.sales_user.id)

        latest_event = OutboxEvent.objects.order_by("-created_at").first()
        self.assertEqual(latest_event.event_type, "sales_guidance.executed")
        self.assertEqual(latest_event.status, OutboxStatus.PENDING)
        self.assertEqual(latest_event.payload["status"], response.status.value)

    def test_12_get_product_recommendations_standalone(self):
        """Standalone call to get_product_recommendations functions properly."""
        draft = self.service.get_product_recommendations(
            deal_id=None,
            request_id=self.req.id,
            actor=self.sales_actor,
        )

        self.assertIsNotNone(draft)
        self.assertEqual(draft.request_id, self.req.id)
        self.assertEqual(draft.overall_status, ProductFitStatus.COMPATIBLE)
        self.assertTrue(draft.is_draft)

    def test_13_non_existent_deal_raises_not_found(self):
        """Referencing non-existent Deal raises TargetNotFoundError."""
        req_dto = SalesGuidanceRequestDTO(
            query="Pricing info",
            deal_id=999999,
            scope="deal",
        )

        with self.assertRaises(TargetNotFoundError):
            self.service.get_sales_guidance(req_dto, self.sales_actor)
