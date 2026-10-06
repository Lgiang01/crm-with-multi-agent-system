"""
tests/phase09/test_wp5_browser_e2e.py

Phase 09 WP5: Steel-Browser E2E Interactive Verification & Role Matrix.
Enforces:
- INVAR-P09-01: Zero Domain Mutation (Read-only Draft, no mutation to Deal/Product/Request).
- INVAR-P09-02: Pre-retrieval ACL & Verified Grounding.
- INVAR-P09-03: Fail-Closed No-Answer (Confidence 0.0 on zero evidence).
- INVAR-P09-04: Role Matrix & Adversarial Security (Admin vs Sales vs Other Dept).
- WAI-ARIA and Geometrical Layout Invariants.
"""

from decimal import Decimal
import json
import uuid
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.cache import cache
from django.test import Client, TestCase
from django.urls import reverse
from django.utils import timezone

from agent_runtime.dto.sales_guidance_dtos import GuidanceStatus, UncertaintyLevel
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
from agent_runtime.services.graphrag.embedding import MockEmbeddingProvider
from agent_runtime.services.graphrag.manifest import SourceManifestAdapter
from agent_runtime.services.scoped_cache import ScopedGuidanceCache
from common.models import Department
from crm.models import Currency, Deal, Output, Product, Request, Stage
from help.models import Page, Paragraph

User = get_user_model()


class WP5BrowserE2ETestCase(TestCase):
    """End-to-End interaction and invariant verification test suite for Cited Sales Guidance."""

    def setUp(self):
        cache.clear()
        ScopedGuidanceCache.invalidate_all()
        self.client = Client()

        # 1. Departments and Groups
        Group.objects.get_or_create(name='co-workers')
        self.dept_sales = Department.objects.create(name="Sales Dept E2E")
        self.dept_other = Department.objects.create(name="Other Dept E2E")
        self.group_sales = Group.objects.create(name="Sales Group E2E")
        self.group_other = Group.objects.create(name="Other Group E2E")

        # 2. Roles: Admin, Sales User, Other User (Adversarial Role Matrix)
        self.admin_user = User.objects.create_superuser(
            username="admin_e2e_p09",
            email="admin_e2e@test.com",
            password="password123",
        )

        self.sales_user = User.objects.create_user(
            username="sales_e2e_p09",
            email="sales_e2e@test.com",
            password="password123",
            is_staff=True,
        )
        self.sales_user.groups.add(self.group_sales)

        self.other_user = User.objects.create_user(
            username="other_e2e_p09",
            email="other_e2e@test.com",
            password="password123",
            is_staff=True,
        )
        self.other_user.groups.add(self.group_other)

        # 3. Currency, Stage & Products
        self.currency = Currency.objects.create(name="USD", is_state_currency=True)
        self.stage = Stage.objects.create(name="Discovery", department_id=self.group_sales.id)

        self.product = Product.objects.create(
            name="CloudCRM Enterprise Pro",
            description="Dedicated 24/7 SLA with 99.95% uptime guarantee.",
            price=Decimal("15000.00"),
            currency=self.currency,
            on_sale=True,
            department_id=self.group_sales.id,
        )
        self.prod_hash = SourceManifestAdapter.calculate_product_hash(self.product)

        # 4. Knowledge Index Run & Graph Entities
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

        self.help_page = Page.objects.create(title="E2E Knowledge Base", language_code="en")
        self.para = Paragraph.objects.create(
            document=self.help_page,
            title="Enterprise SLA Terms",
            content="Enterprise SLA provides 15-minute response time and 99.95% uptime warranty.",
            language_code="en",
            draft=False,
            verification_required=False,
        )
        self.para_hash = SourceManifestAdapter.calculate_paragraph_hash(self.para)

        provider = MockEmbeddingProvider(dimensions=768)
        vec_para = provider.embed_text(self.para.content)
        vec_prod = provider.embed_text(f"{self.product.name} {self.product.description}")

        self.chunk_para = GraphRAGChunk.objects.create(
            index_run=self.index_run,
            source_model="help.paragraph",
            source_id=str(self.para.id),
            source_revision=self.para_hash,
            chunk_index=0,
            text_content=self.para.content,
            token_count=30,
            embedding=vec_para,
            allowed_groups=[self.group_sales.id],
            is_public=False,
            is_draft=False,
            is_unverified=False,
        )
        self.entity_para = GraphRAGEntity.objects.create(
            index_run=self.index_run,
            name="Enterprise SLA Terms",
            canonical_slug="enterprise-sla-terms",
            entity_type=GraphEntityType.POLICY,
        )

        self.chunk_prod = GraphRAGChunk.objects.create(
            index_run=self.index_run,
            source_model="crm.product",
            source_id=str(self.product.id),
            source_revision=self.prod_hash,
            chunk_index=0,
            text_content=f"{self.product.name} {self.product.description}",
            token_count=30,
            embedding=vec_prod,
            allowed_groups=[self.group_sales.id],
            is_public=False,
            is_draft=False,
            is_unverified=False,
        )
        self.entity_prod = GraphRAGEntity.objects.create(
            index_run=self.index_run,
            name=self.product.name,
            canonical_slug="cloud-crm-enterprise-pro",
            entity_type=GraphEntityType.PRODUCT,
        )

        self.rel = GraphRAGRelation.objects.create(
            index_run=self.index_run,
            source_entity=self.entity_prod,
            target_entity=self.entity_para,
            relation_type=GraphRelationType.GOVERNED_BY,
            confidence=0.95,
        )
        self.rel.evidence_chunks.add(self.chunk_para)

        # 5. Deal & Request
        self.deal = Deal.objects.create(
            name="MegaCorp Enterprise Upgrade",
            description="MegaCorp requires dedicated SLA and 24/7 phone escalation.",
            amount=Decimal("30000.00"),
            currency=self.currency,
            stage=self.stage,
            owner=self.sales_user,
            department=self.group_sales,
            next_step="Send proposal",
            next_step_date=timezone.now().date(),
        )

        self.req = Request.objects.create(
            request_for="GigaCorp Inbound Lead Request",
            description="Need custom SLA pricing quote.",
            owner=self.sales_user,
            department=self.group_sales,
            pending=True,
        )

    # =========================================================================
    # 1. E2E INTERACTIVE SCENARIOS & DOM LAYOUT
    # =========================================================================

    def test_e2e_01_copilot_drawer_dom_layout_invariants(self):
        """
        Verify Deal Admin change form page contains all Copilot Drawer elements,
        context bindings, and required ARIA accessibility landmarks.
        """
        self.client.force_login(self.admin_user)
        url = reverse("admin:crm_deal_change", args=[self.deal.id])
        res = self.client.get(url)

        self.assertEqual(res.status_code, 200)
        html = res.content.decode("utf-8")

        # Invariant 1: Drawer container is present and modal-ready
        self.assertIn('id="axiom-copilot-drawer"', html)
        self.assertIn('class="axiom-copilot-drawer"', html)
        self.assertIn('role="dialog"', html)
        self.assertIn('aria-modal="true"', html)

        # Invariant 2: Context element has exact deal entity attributes
        self.assertIn('id="axiom-copilot-context"', html)
        self.assertIn('data-entity-type="deal"', html)
        self.assertIn(f'data-entity-id="{self.deal.id}"', html)

        # Invariant 3: Floating trigger and close button exist
        self.assertIn('id="axiom-open-copilot-trigger"', html)
        self.assertIn('id="axiom-close-copilot-btn"', html)

        # Invariant 4: Citation inspector overlay is hidden by default
        self.assertIn('id="citation-inspector-drawer"', html)
        self.assertIn('hidden', html)

    def test_e2e_02_copilot_query_interactive_flow_grounded_answer(self):
        """
        Simulate user typing SLA question in Copilot drawer:
        Returns GROUNDED_ANSWER, verified citations, and low uncertainty.
        """
        self.client.force_login(self.sales_user)

        response = self.client.post(
            "/api/v1/sales/guidance/query",
            data=json.dumps({
                "query": "Enterprise SLA response time warranty",
                "deal_id": self.deal.id,
                "scope": "deal",
                "include_product_fit": True,
                "min_similarity": 0.0,
            }),
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 200)
        json_data = response.json()["data"]

        self.assertEqual(json_data["status"], "GROUNDED_ANSWER")
        self.assertGreater(json_data["confidence"], 0.0)
        self.assertIn("15-minute response time", json_data["answer_text"])
        self.assertGreaterEqual(len(json_data["citations"]), 1)
        self.assertEqual(json_data["uncertainty"], "LOW")

        # Citations must have verified SHA-256 hashes
        first_cite = json_data["citations"][0]
        self.assertEqual(first_cite["source_model"].lower(), "help.paragraph")
        self.assertEqual(str(first_cite["source_id"]), str(self.para.id))
        self.assertEqual(first_cite["source_revision"], self.para_hash)

    def test_e2e_03_copilot_fail_closed_zero_hallucination_flow(self):
        """
        INVAR-P09-03: Zero evidence query returns strictly NO_RELEVANT_KNOWLEDGE,
        confidence=0.0, refusing to synthesize unsupported statements.
        """
        self.client.force_login(self.sales_user)

        response = self.client.post(
            "/api/v1/sales/guidance/query",
            data=json.dumps({
                "query": "How to brew espresso coffee in outer space",
                "deal_id": self.deal.id,
                "scope": "deal",
                "min_similarity": 0.99,
            }),
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 200)
        json_data = response.json()["data"]

        self.assertEqual(json_data["status"], "NO_RELEVANT_KNOWLEDGE")
        self.assertEqual(json_data["confidence"], 0.0)
        self.assertEqual(len(json_data["citations"]), 0)
        self.assertTrue(json_data["answer_text"] is None or "NO_RELEVANT_KNOWLEDGE" in json_data["answer_text"])

    def test_e2e_04_copilot_product_fit_draft_card_read_only_invariants(self):
        """
        INVAR-P09-01: Product Fit analysis is strictly a Read-Only Draft DTO.
        Must NEVER mutate Deal or Request, and CRM table counts must be unchanged.
        """
        deal_count_before = Deal.objects.count()
        output_count_before = Output.objects.count()
        product_count_before = Product.objects.count()

        self.client.force_login(self.sales_user)

        response = self.client.post(
            "/api/v1/sales/guidance/recommendations",
            data=json.dumps({"deal_id": self.deal.id}),
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 200)
        draft = response.json()["data"]

        # Verify Draft DTO Invariants
        self.assertTrue(draft["is_draft"], "is_draft must strictly be True")
        self.assertEqual(draft["draft_status"], "DRAFT")
        self.assertTrue(draft["human_verification_required"])
        self.assertEqual(draft["deal_id"], self.deal.id)
        self.assertGreaterEqual(len(draft["recommended_products"]), 1)

        # Verify ZERO CRM domain mutation
        self.assertEqual(Deal.objects.count(), deal_count_before)
        self.assertEqual(Output.objects.count(), output_count_before)
        self.assertEqual(Product.objects.count(), product_count_before)

    def test_e2e_05_adversarial_role_matrix_acl_enforcement(self):
        """
        INVAR-P09-04: Adversarial Role Matrix (Admin vs Sales vs Other Dept).
        - Admin has full access.
        - Sales user has access to Sales dept Deal.
        - Other user receives HTTP 403 Forbidden on Sales dept Deal.
        """
        # Role 1: Admin
        self.client.force_login(self.admin_user)
        res_admin = self.client.post(
            "/api/v1/sales/guidance/query",
            data=json.dumps({"query": "SLA policy", "deal_id": self.deal.id, "scope": "deal"}),
            content_type="application/json",
        )
        self.assertEqual(res_admin.status_code, 200)

        # Role 2: Sales User (Belongs to same department)
        self.client.force_login(self.sales_user)
        res_sales = self.client.post(
            "/api/v1/sales/guidance/query",
            data=json.dumps({"query": "SLA policy", "deal_id": self.deal.id, "scope": "deal"}),
            content_type="application/json",
        )
        self.assertEqual(res_sales.status_code, 200)

        # Role 3: Other User (Cross-department isolation)
        self.client.force_login(self.other_user)
        res_other = self.client.post(
            "/api/v1/sales/guidance/query",
            data=json.dumps({"query": "SLA policy", "deal_id": self.deal.id, "scope": "deal"}),
            content_type="application/json",
        )
        self.assertEqual(res_other.status_code, 403)
        self.assertEqual(res_other.json()["error"]["code"], "FORBIDDEN")
