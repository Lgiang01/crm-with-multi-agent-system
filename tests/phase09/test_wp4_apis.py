"""
tests/phase09/test_wp4_apis.py

Comprehensive Test Suite for Phase 09 WP4: Cited Sales Guidance & Product Fit REST APIs.
Enforces:
- INVAR-P09-01: Zero Domain Mutation (Read-only Draft, forbidden APPLIED state, zero CRM mutations)
- INVAR-P09-02: Strict Pre-Retrieval ACL & Verified Citations Grounding
- INVAR-P09-03: Fail-Closed No-Answer (Zero fabricated confidence on evidence gap)
- PERM-02: Cross-department isolation and object-level permission enforcement
- Complete API coverage: Validation, Authentication (401), Not Found (404), Forbidden (403),
  Grounded Answer, Scoped Cache (cached=True), Product Fit Draft, Sanitized Context, PII Scrubbing.
"""

from decimal import Decimal
import json
import uuid
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.cache import cache
from django.test import Client, TestCase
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
from crm.models import Contact, Currency, Deal, Lead, Output, Product, Request
from help.models import Page, Paragraph

User = get_user_model()


class WP4SalesGuidanceAPIsTestCase(TestCase):
    """Integration test suite for Sales Guidance REST APIs."""

    def setUp(self):
        cache.clear()
        ScopedGuidanceCache.invalidate_all()
        self.client = Client()

        # 1. Departments and Groups
        Group.objects.get_or_create(name='co-workers')
        self.dept_sales = Department.objects.create(name="Sales Dept P09 API")
        self.dept_other = Department.objects.create(name="Other Dept P09 API")
        self.group_sales = Group.objects.create(name="Sales Group P09 API")
        self.group_other = Group.objects.create(name="Other Group P09 API")

        # 2. Actors / Users
        self.admin_user = User.objects.create_superuser(
            username="admin_p09_api",
            email="admin_p09@example.com",
            password="password123",
        )

        self.sales_user = User.objects.create_user(
            username="sales_p09_api",
            email="sales_p09@example.com",
            password="password123",
        )
        self.sales_user.groups.add(self.group_sales)

        self.other_user = User.objects.create_user(
            username="other_p09_api",
            email="other_p09@example.com",
            password="password123",
        )
        self.other_user.groups.add(self.group_other)

        # 3. Knowledge Index Run & Active Pointer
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
            department=self.group_sales,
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
            department=self.group_sales,
            description="Looking for high SLA guaranteed cloud solution.",
        )
        self.req.products.add(self.product1)

    def tearDown(self):
        cache.clear()
        ScopedGuidanceCache.invalidate_all()

    # =========================================================================
    # 1. INPUT VALIDATION TESTS
    # =========================================================================

    def test_01_query_empty_body_rejected_400(self):
        """Query endpoint rejects empty request body with HTTP 400 VALIDATION_ERROR."""
        self.client.force_login(self.sales_user)
        response = self.client.post(
            "/api/v1/sales/guidance/query",
            data="",
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 400)
        data = response.json()
        self.assertFalse(data["success"])
        self.assertEqual(data["error"]["code"], "VALIDATION_ERROR")

    def test_02_query_invalid_json_rejected_400(self):
        """Query endpoint rejects malformed JSON with HTTP 400 INVALID_JSON."""
        self.client.force_login(self.sales_user)
        response = self.client.post(
            "/api/v1/sales/guidance/query",
            data="{invalid_json:",
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 400)
        data = response.json()
        self.assertFalse(data["success"])
        self.assertEqual(data["error"]["code"], "INVALID_JSON")

    def test_03_query_missing_required_query_field_400(self):
        """Query endpoint rejects request body missing required 'query' attribute."""
        self.client.force_login(self.sales_user)
        response = self.client.post(
            "/api/v1/sales/guidance/query",
            data=json.dumps({"top_k": 5}),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 400)
        data = response.json()
        self.assertFalse(data["success"])
        self.assertEqual(data["error"]["code"], "VALIDATION_ERROR")

    def test_04_query_record_scope_without_id_rejected_400(self):
        """Query endpoint with scope='deal' but missing deal_id fails validation."""
        self.client.force_login(self.sales_user)
        response = self.client.post(
            "/api/v1/sales/guidance/query",
            data=json.dumps({"query": "Need help with SLA", "scope": "deal"}),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 400)
        data = response.json()
        self.assertFalse(data["success"])
        self.assertEqual(data["error"]["code"], "VALIDATION_ERROR")

    def test_05_recommendations_empty_body_rejected_400(self):
        """Recommendations endpoint rejects empty body with HTTP 400."""
        self.client.force_login(self.sales_user)
        response = self.client.post(
            "/api/v1/sales/guidance/recommendations",
            data="",
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 400)
        data = response.json()
        self.assertFalse(data["success"])
        self.assertEqual(data["error"]["code"], "VALIDATION_ERROR")

    def test_06_recommendations_missing_both_deal_and_request_id_400(self):
        """Recommendations endpoint rejects body without deal_id or request_id."""
        self.client.force_login(self.sales_user)
        response = self.client.post(
            "/api/v1/sales/guidance/recommendations",
            data=json.dumps({}),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 400)
        data = response.json()
        self.assertFalse(data["success"])
        self.assertEqual(data["error"]["code"], "VALIDATION_ERROR")

    def test_07_recommendations_both_deal_and_request_id_rejected_400(self):
        """Recommendations endpoint rejects body providing both deal_id and request_id."""
        self.client.force_login(self.sales_user)
        response = self.client.post(
            "/api/v1/sales/guidance/recommendations",
            data=json.dumps({"deal_id": self.deal.id, "request_id": self.req.id}),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 400)
        data = response.json()
        self.assertFalse(data["success"])
        self.assertEqual(data["error"]["code"], "VALIDATION_ERROR")

    def test_08_context_missing_query_params_rejected_400(self):
        """Context endpoint rejects request without deal_id or request_id parameters."""
        self.client.force_login(self.sales_user)
        response = self.client.get("/api/v1/sales/guidance/context")
        self.assertEqual(response.status_code, 400)
        data = response.json()
        self.assertFalse(data["success"])
        self.assertEqual(data["error"]["code"], "VALIDATION_ERROR")

    def test_09_context_both_deal_and_request_params_rejected_400(self):
        """Context endpoint rejects request specifying both deal_id and request_id."""
        self.client.force_login(self.sales_user)
        response = self.client.get(f"/api/v1/sales/guidance/context?deal_id={self.deal.id}&request_id={self.req.id}")
        self.assertEqual(response.status_code, 400)
        data = response.json()
        self.assertFalse(data["success"])
        self.assertEqual(data["error"]["code"], "VALIDATION_ERROR")

    def test_10_context_invalid_non_numeric_param_rejected_400(self):
        """Context endpoint rejects non-integer parameter values with HTTP 400."""
        self.client.force_login(self.sales_user)
        response = self.client.get("/api/v1/sales/guidance/context?deal_id=not_an_int")
        self.assertEqual(response.status_code, 400)
        data = response.json()
        self.assertFalse(data["success"])
        self.assertEqual(data["error"]["code"], "VALIDATION_ERROR")

    # =========================================================================
    # 2. AUTHENTICATION TESTS (401)
    # =========================================================================

    def test_11_query_unauthenticated_returns_401(self):
        """Unauthenticated caller to query endpoint receives HTTP 401 UNAUTHENTICATED."""
        response = self.client.post(
            "/api/v1/sales/guidance/query",
            data=json.dumps({"query": "What is the uptime guarantee?"}),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 401)
        data = response.json()
        self.assertFalse(data["success"])
        self.assertEqual(data["error"]["code"], "UNAUTHENTICATED")

    def test_12_recommendations_unauthenticated_returns_401(self):
        """Unauthenticated caller to recommendations endpoint receives HTTP 401."""
        response = self.client.post(
            "/api/v1/sales/guidance/recommendations",
            data=json.dumps({"deal_id": self.deal.id}),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 401)
        data = response.json()
        self.assertFalse(data["success"])
        self.assertEqual(data["error"]["code"], "UNAUTHENTICATED")

    def test_13_context_unauthenticated_returns_401(self):
        """Unauthenticated caller to context endpoint receives HTTP 401."""
        response = self.client.get(f"/api/v1/sales/guidance/context?deal_id={self.deal.id}")
        self.assertEqual(response.status_code, 401)
        data = response.json()
        self.assertFalse(data["success"])
        self.assertEqual(data["error"]["code"], "UNAUTHENTICATED")

    # =========================================================================
    # 3. TARGET NOT FOUND TESTS (404)
    # =========================================================================

    def test_14_query_nonexistent_deal_returns_404(self):
        """Query specifying non-existent deal_id returns HTTP 404 NOT_FOUND."""
        self.client.force_login(self.sales_user)
        response = self.client.post(
            "/api/v1/sales/guidance/query",
            data=json.dumps({
                "query": "Check SLA for deal",
                "deal_id": 999999,
                "scope": "deal",
            }),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 404)
        data = response.json()
        self.assertFalse(data["success"])
        self.assertEqual(data["error"]["code"], "NOT_FOUND")

    def test_15_recommendations_nonexistent_deal_returns_404(self):
        """Recommendations with non-existent deal_id returns HTTP 404 NOT_FOUND."""
        self.client.force_login(self.sales_user)
        response = self.client.post(
            "/api/v1/sales/guidance/recommendations",
            data=json.dumps({"deal_id": 999999}),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 404)
        data = response.json()
        self.assertFalse(data["success"])
        self.assertEqual(data["error"]["code"], "NOT_FOUND")

    def test_16_context_nonexistent_request_returns_404(self):
        """Context with non-existent request_id returns HTTP 404 NOT_FOUND."""
        self.client.force_login(self.sales_user)
        response = self.client.get("/api/v1/sales/guidance/context?request_id=999999")
        self.assertEqual(response.status_code, 404)
        data = response.json()
        self.assertFalse(data["success"])
        self.assertEqual(data["error"]["code"], "NOT_FOUND")

    # =========================================================================
    # 4. PERM-02 CROSS-DEPARTMENT ISOLATION & OBJECT ACL (403)
    # =========================================================================

    def test_17_query_deal_cross_department_forbidden_403(self):
        """User from other department querying sales department deal receives HTTP 403."""
        self.client.force_login(self.other_user)
        response = self.client.post(
            "/api/v1/sales/guidance/query",
            data=json.dumps({
                "query": "Check SLA terms",
                "deal_id": self.deal.id,
                "scope": "deal",
            }),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 403)
        data = response.json()
        self.assertFalse(data["success"])
        self.assertEqual(data["error"]["code"], "FORBIDDEN")

    def test_18_query_request_cross_department_forbidden_403(self):
        """User from other department querying sales department request receives HTTP 403."""
        self.client.force_login(self.other_user)
        response = self.client.post(
            "/api/v1/sales/guidance/query",
            data=json.dumps({
                "query": "Check request details",
                "request_id": self.req.id,
                "scope": "request",
            }),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 403)
        data = response.json()
        self.assertFalse(data["success"])
        self.assertEqual(data["error"]["code"], "FORBIDDEN")

    def test_19_recommendations_deal_cross_department_forbidden_403(self):
        """User from other department requesting recommendations for deal receives HTTP 403."""
        self.client.force_login(self.other_user)
        response = self.client.post(
            "/api/v1/sales/guidance/recommendations",
            data=json.dumps({"deal_id": self.deal.id}),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 403)
        data = response.json()
        self.assertFalse(data["success"])
        self.assertEqual(data["error"]["code"], "FORBIDDEN")

    def test_20_recommendations_request_cross_department_forbidden_403(self):
        """User from other department requesting recommendations for request receives HTTP 403."""
        self.client.force_login(self.other_user)
        response = self.client.post(
            "/api/v1/sales/guidance/recommendations",
            data=json.dumps({"request_id": self.req.id}),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 403)
        data = response.json()
        self.assertFalse(data["success"])
        self.assertEqual(data["error"]["code"], "FORBIDDEN")

    def test_21_context_deal_cross_department_forbidden_403(self):
        """User from other department requesting deal context receives HTTP 403."""
        self.client.force_login(self.other_user)
        response = self.client.get(f"/api/v1/sales/guidance/context?deal_id={self.deal.id}")
        self.assertEqual(response.status_code, 403)
        data = response.json()
        self.assertFalse(data["success"])
        self.assertEqual(data["error"]["code"], "FORBIDDEN")

    def test_22_context_request_cross_department_forbidden_403(self):
        """User from other department requesting request context receives HTTP 403."""
        self.client.force_login(self.other_user)
        response = self.client.get(f"/api/v1/sales/guidance/context?request_id={self.req.id}")
        self.assertEqual(response.status_code, 403)
        data = response.json()
        self.assertFalse(data["success"])
        self.assertEqual(data["error"]["code"], "FORBIDDEN")

    # =========================================================================
    # 5. CORE GUIDANCE QUERY FLOWS
    # =========================================================================

    def test_23_query_grounded_answer_success(self):
        """Authorized user query with matching knowledge returns GROUNDED_ANSWER."""
        self.client.force_login(self.sales_user)
        response = self.client.post(
            "/api/v1/sales/guidance/query",
            data=json.dumps({
                "query": "Enterprise SLA uptime guarantee",
                "scope": "global",
                "top_k": 5,
                "min_similarity": 0.0,
                "include_product_fit": True,
            }),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertTrue(payload["success"])
        data = payload["data"]

        self.assertEqual(data["status"], GuidanceStatus.GROUNDED_ANSWER.value)
        self.assertIsNotNone(data["answer_text"])
        self.assertIn("Dựa trên các tài liệu và chính sách", data["answer_text"])
        self.assertGreater(len(data["citations"]), 0)
        self.assertGreater(data["confidence"], 0.0)
        self.assertFalse(data["cached"])

    def test_24_query_scoped_cache_hit_returns_cached_true(self):
        """Repeating identical query within TTL hits ScopedGuidanceCache with cached=True."""
        self.client.force_login(self.sales_user)
        req_payload = {
            "query": "Enterprise SLA uptime guarantee cached test",
            "scope": "global",
            "top_k": 5,
            "min_similarity": 0.0,
        }

        # First call: populates cache
        res1 = self.client.post(
            "/api/v1/sales/guidance/query",
            data=json.dumps(req_payload),
            content_type="application/json",
        )
        self.assertEqual(res1.status_code, 200)
        data1 = res1.json()["data"]
        self.assertFalse(data1["cached"])

        # Second call: must return cached=True
        res2 = self.client.post(
            "/api/v1/sales/guidance/query",
            data=json.dumps(req_payload),
            content_type="application/json",
        )
        self.assertEqual(res2.status_code, 200)
        data2 = res2.json()["data"]
        self.assertTrue(data2["cached"])
        self.assertEqual(data1["status"], data2["status"])

    def test_25_query_no_relevant_knowledge_returns_fail_closed_zero_confidence(self):
        """INVAR-P09-03: Zero evidence query strictly returns NO_RELEVANT_KNOWLEDGE & confidence=0.0."""
        self.client.force_login(self.sales_user)
        response = self.client.post(
            "/api/v1/sales/guidance/query",
            data=json.dumps({
                "query": "Totally unrelated non-existent query about lunar space exploration xyz123",
                "scope": "global",
                "top_k": 5,
                "min_similarity": 0.99,  # High threshold ensures no match
            }),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()["data"]

        self.assertEqual(data["status"], GuidanceStatus.NO_RELEVANT_KNOWLEDGE.value)
        self.assertEqual(data["confidence"], 0.0)
        self.assertEqual(len(data["citations"]), 0)
        self.assertIsNone(data["answer_text"])
        self.assertEqual(data["reason_code"], "NO_RELEVANT_KNOWLEDGE")

    def test_26_query_with_deal_context_scoped(self):
        """Query with deal_id context returns grounded answer with product recommendations."""
        self.client.force_login(self.sales_user)
        response = self.client.post(
            "/api/v1/sales/guidance/query",
            data=json.dumps({
                "query": "Enterprise SLA uptime guarantee for deal",
                "deal_id": self.deal.id,
                "scope": "deal",
                "top_k": 5,
                "min_similarity": 0.0,
                "include_product_fit": True,
            }),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()["data"]
        self.assertEqual(data["status"], GuidanceStatus.GROUNDED_ANSWER.value)
        self.assertIsNotNone(data["product_fit_draft"])
        self.assertEqual(data["product_fit_draft"]["deal_id"], self.deal.id)
        self.assertTrue(data["product_fit_draft"]["is_draft"])

    # =========================================================================
    # 6. PRODUCT RECOMMENDATIONS FLOWS (INVAR-P09-01)
    # =========================================================================

    def test_27_recommendations_deal_returns_draft_dto(self):
        """Recommendations endpoint for Deal returns strictly DRAFT proposal (INVAR-P09-01)."""
        self.client.force_login(self.sales_user)
        response = self.client.post(
            "/api/v1/sales/guidance/recommendations",
            data=json.dumps({"deal_id": self.deal.id}),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertTrue(payload["success"])
        data = payload["data"]

        self.assertEqual(data["deal_id"], self.deal.id)
        self.assertIsNone(data["request_id"])
        self.assertTrue(data["is_draft"])
        self.assertEqual(data["draft_status"], "DRAFT")
        self.assertTrue(data["human_verification_required"])
        self.assertIn("Bản nháp gợi ý từ AI", data["notice"])
        self.assertGreater(len(data["recommended_products"]), 0)

    def test_28_recommendations_request_returns_draft_dto(self):
        """Recommendations endpoint for Request returns strictly DRAFT proposal (INVAR-P09-01)."""
        self.client.force_login(self.sales_user)
        response = self.client.post(
            "/api/v1/sales/guidance/recommendations",
            data=json.dumps({"request_id": self.req.id}),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()["data"]

        self.assertEqual(data["request_id"], self.req.id)
        self.assertIsNone(data["deal_id"])
        self.assertTrue(data["is_draft"])
        self.assertEqual(data["draft_status"], "DRAFT")
        self.assertTrue(data["human_verification_required"])
        self.assertGreater(len(data["recommended_products"]), 0)

    def test_29_url_aliases_resolve_identically(self):
        """Verifies both /sales/guidance/query and /api/v1/sales/guidance/query resolve."""
        self.client.force_login(self.sales_user)
        payload = {"query": "Enterprise SLA uptime guarantee", "min_similarity": 0.0}

        r1 = self.client.post("/sales/guidance/query", data=json.dumps(payload), content_type="application/json")
        r2 = self.client.post("/api/v1/sales/guidance/query", data=json.dumps(payload), content_type="application/json")

        self.assertEqual(r1.status_code, 200)
        self.assertEqual(r2.status_code, 200)
        self.assertEqual(r1.json()["data"]["status"], r2.json()["data"]["status"])

    # =========================================================================
    # 7. CONTEXT ENDPOINT & PII SANITIZATION
    # =========================================================================

    def test_30_context_deal_returns_sanitized_summary(self):
        """Context endpoint returns sanitized Deal summary with interested products."""
        self.client.force_login(self.sales_user)
        response = self.client.get(f"/api/v1/sales/guidance/context?deal_id={self.deal.id}")
        self.assertEqual(response.status_code, 200)
        data = response.json()["data"]

        self.assertEqual(data["id"], self.deal.id)
        self.assertEqual(data["name"], self.deal.name)
        self.assertEqual(data["department"], self.group_sales.name)
        self.assertIn("interested_products", data)
        self.assertEqual(len(data["interested_products"]), 1)
        self.assertEqual(data["interested_products"][0]["name"], self.product1.name)

    def test_31_context_request_returns_sanitized_summary(self):
        """Context endpoint returns sanitized Request summary with interested products."""
        self.client.force_login(self.sales_user)
        response = self.client.get(f"/api/v1/sales/guidance/context?request_id={self.req.id}")
        self.assertEqual(response.status_code, 200)
        data = response.json()["data"]

        self.assertEqual(data["id"], self.req.id)
        self.assertEqual(data["title"], self.req.request_for)
        self.assertEqual(data["department"], self.group_sales.name)
        self.assertEqual(data["status"], "PENDING")
        self.assertIn("interested_products", data)
        self.assertEqual(len(data["interested_products"]), 1)

    def test_32_context_pii_scrubbed_in_output(self):
        """Context endpoint scrubs sensitive emails, phones, and credentials from text."""
        # Create a Deal containing raw PII in name and description
        pii_deal = Deal.objects.create(
            name="Contact CEO via john.doe@secretcorp.com and 0912345678",
            description="Access token is Bearer eyJhbGciOiJIUzI1Ni. Customer secret_key=xyz987",
            amount=Decimal("50000.00"),
            currency=self.currency,
            owner=self.sales_user,
            department=self.group_sales,
            next_step="Follow up",
            next_step_date=timezone.now().date(),
        )

        self.client.force_login(self.sales_user)
        response = self.client.get(f"/api/v1/sales/guidance/context?deal_id={pii_deal.id}")
        self.assertEqual(response.status_code, 200)
        data = response.json()["data"]

        # Ensure no raw PII in output
        self.assertNotIn("john.doe@secretcorp.com", data["title"])
        self.assertNotIn("0912345678", data["title"])
        self.assertIn("[REDACTED_EMAIL]", data["title"])
        self.assertIn("[REDACTED_PHONE]", data["title"])
        self.assertNotIn("eyJhbGciOiJIUzI1Ni", data["description"])
        self.assertNotIn("secret_key=xyz987", data["description"])

    # =========================================================================
    # 8. INVAR-P09-01 ZERO CRM MUTATION VERIFICATION
    # =========================================================================

    def test_33_zero_crm_mutation_invariant_across_all_apis(self):
        """
        INVAR-P09-01 ZERO CRM MUTATION:
        Counts of all CRM domain tables (Deal, Request, Product, Output, Lead, Contact)
        MUST remain strictly identical before and after executing all API operations.
        """
        deal_count_before = Deal.objects.count()
        request_count_before = Request.objects.count()
        product_count_before = Product.objects.count()
        output_count_before = Output.objects.count()
        lead_count_before = Lead.objects.count()
        contact_count_before = Contact.objects.count()

        self.client.force_login(self.sales_user)

        # 1. Execute Query API
        self.client.post(
            "/api/v1/sales/guidance/query",
            data=json.dumps({
                "query": "Enterprise SLA uptime guarantee",
                "deal_id": self.deal.id,
                "scope": "deal",
                "min_similarity": 0.0,
                "include_product_fit": True,
            }),
            content_type="application/json",
        )

        # 2. Execute Recommendations API
        self.client.post(
            "/api/v1/sales/guidance/recommendations",
            data=json.dumps({"deal_id": self.deal.id}),
            content_type="application/json",
        )
        self.client.post(
            "/api/v1/sales/guidance/recommendations",
            data=json.dumps({"request_id": self.req.id}),
            content_type="application/json",
        )

        # 3. Execute Context API
        self.client.get(f"/api/v1/sales/guidance/context?deal_id={self.deal.id}")
        self.client.get(f"/api/v1/sales/guidance/context?request_id={self.req.id}")

        # Assert zero domain mutation
        self.assertEqual(Deal.objects.count(), deal_count_before, "Deal count mutated!")
        self.assertEqual(Request.objects.count(), request_count_before, "Request count mutated!")
        self.assertEqual(Product.objects.count(), product_count_before, "Product count mutated!")
        self.assertEqual(Output.objects.count(), output_count_before, "Output count mutated!")
        self.assertEqual(Lead.objects.count(), lead_count_before, "Lead count mutated!")
        self.assertEqual(Contact.objects.count(), contact_count_before, "Contact count mutated!")
