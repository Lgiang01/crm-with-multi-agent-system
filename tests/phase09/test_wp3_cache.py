"""
tests/phase09/test_wp3_cache.py

Test Suite for Phase 09 WP3: Scoped Guidance Cache Service.
Enforces High-Performance Scoped Caching with Natural CAS Pointer Invalidation.
Covers:
1. Cache hit and miss lifecycle
2. Cross-actor scope isolation (prevent ACL leakage)
3. Normalized query hashing (whitespace & case insensitive)
4. Natural pointer invalidation (CAS token swap auto-busts old cache)
5. Invalidate by actor functionality
6. Invalidate all functionality
7. Default TTL configuration & custom timeout
8. Full SalesGuidanceResponseDTO serialization & deserialization roundtrip
9. Graceful fallback when KnowledgeActivePointer is unindexed
"""

import uuid
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.cache import cache
from django.test import TestCase

from agent_runtime.dto.sales_guidance_dtos import (
    CitationDTO,
    GuidanceStatus,
    ProductFitDraftDTO,
    ProductFitItemDTO,
    ProductFitStatus,
    SalesGuidanceResponseDTO,
    UncertaintyLevel,
)
from agent_runtime.models.enums import IndexRunStatus, IndexSlot
from agent_runtime.models.knowledge_index import (
    KnowledgeActivePointer,
    KnowledgeIndexRun,
)
from agent_runtime.policy.actor_context import ActorContext
from agent_runtime.services.scoped_cache import ScopedGuidanceCache
from common.models import Department

User = get_user_model()


class WP3ScopedCacheTestCase(TestCase):
    """Unit tests for ScopedGuidanceCache service."""

    def setUp(self):
        cache.clear()
        ScopedGuidanceCache.invalidate_all()

        # Create Index Run & Active Pointer
        self.index_run = KnowledgeIndexRun.objects.create(
            slot=IndexSlot.BLUE,
            status=IndexRunStatus.ACTIVE,
        )
        self.pointer_token_v1 = str(uuid.uuid4())
        self.pointer = KnowledgeActivePointer.objects.create(
            scope="global",
            active_run=self.index_run,
            version_token=self.pointer_token_v1,
            version=1,
        )

        # Groups & Departments
        Group.objects.get_or_create(name='co-workers')
        self.dept_sales = Department.objects.create(name="Sales Dept P09 Cache")
        self.dept_support = Department.objects.create(name="Support Dept P09 Cache")
        self.group_sales = Group.objects.create(name="Sales Group P09 Cache")
        self.group_support = Group.objects.create(name="Support Group P09 Cache")

        # Actors
        self.sales_user = User.objects.create_user(
            username="sales_c1",
            email="sales1@example.com",
            password="pass",
        )
        self.sales_user.groups.add(self.group_sales)
        self.sales_actor = ActorContext.from_user(self.sales_user)

        self.support_user = User.objects.create_user(
            username="support_c1",
            email="support1@example.com",
            password="pass",
        )
        self.support_user.groups.add(self.group_support)
        self.support_actor = ActorContext.from_user(self.support_user)

    def tearDown(self):
        cache.clear()
        ScopedGuidanceCache.invalidate_all()

    def test_01_cache_hit_and_miss(self):
        """Storing response yields a cache hit with cached=True flag, while unknown query yields miss."""
        key = ScopedGuidanceCache.make_cache_key(self.sales_actor, "chính sách hoàn tiền")
        self.assertIsNone(ScopedGuidanceCache.get_guidance(key))

        response = SalesGuidanceResponseDTO(
            status=GuidanceStatus.GROUNDED_ANSWER,
            answer_text="Chính sách hoàn tiền trong vòng 30 ngày.",
            citations=[
                CitationDTO(
                    citation_id="cite_refund_1",
                    source_model="help.paragraph",
                    source_id="101",
                    source_revision="a" * 64,
                    safe_snippet="Refund policy within 30 days.",
                )
            ],
            confidence=0.9,
            cached=False,
        )

        ScopedGuidanceCache.set_guidance(key, response)

        cached_val = ScopedGuidanceCache.get_guidance(key)
        self.assertIsNotNone(cached_val)
        self.assertTrue(cached_val.cached)
        self.assertEqual(cached_val.status, GuidanceStatus.GROUNDED_ANSWER)
        self.assertEqual(cached_val.answer_text, "Chính sách hoàn tiền trong vòng 30 ngày.")

        # Different query should be a miss
        other_key = ScopedGuidanceCache.make_cache_key(self.sales_actor, "chính sách giao hàng")
        self.assertIsNone(ScopedGuidanceCache.get_guidance(other_key))

    def test_02_actor_scope_isolation(self):
        """Different actors produce isolated cache keys; actor A cannot access actor B's cached entry."""
        query = "báo giá gói doanh nghiệp"
        key_sales = ScopedGuidanceCache.make_cache_key(self.sales_actor, query)
        key_support = ScopedGuidanceCache.make_cache_key(self.support_actor, query)

        self.assertNotEqual(key_sales, key_support)

        response_sales = SalesGuidanceResponseDTO(
            status=GuidanceStatus.GROUNDED_ANSWER,
            answer_text="Giá cho Sales: $4000.",
            citations=[
                CitationDTO(
                    citation_id="cite_price_1",
                    source_model="crm.product",
                    source_id="202",
                    source_revision="b" * 64,
                    safe_snippet="Sales discounted price",
                )
            ],
            confidence=0.95,
        )

        ScopedGuidanceCache.set_guidance(key_sales, response_sales)

        # Sales actor hits cache
        self.assertIsNotNone(ScopedGuidanceCache.get_guidance(key_sales))
        # Support actor misses cache
        self.assertIsNone(ScopedGuidanceCache.get_guidance(key_support))

    def test_03_query_normalization_hash(self):
        """Case variations and extra whitespaces produce the exact same query hash and cache key."""
        q1 = "  Chính Sách   BẢO HÀNH   "
        q2 = "chính sách bảo hành"
        q3 = "Chính   sách bảo  hành\n"

        hash1 = ScopedGuidanceCache.compute_query_hash(q1)
        hash2 = ScopedGuidanceCache.compute_query_hash(q2)
        hash3 = ScopedGuidanceCache.compute_query_hash(q3)

        self.assertEqual(hash1, hash2)
        self.assertEqual(hash2, hash3)

        key1 = ScopedGuidanceCache.make_cache_key(self.sales_actor, q1)
        key2 = ScopedGuidanceCache.make_cache_key(self.sales_actor, q2)
        self.assertEqual(key1, key2)

    def test_04_natural_pointer_invalidation(self):
        """When CAS promotion changes version_token, all previous cache keys naturally orphan."""
        query = "thời gian phản hồi SLA"
        key_v1 = ScopedGuidanceCache.make_cache_key(self.sales_actor, query)

        response = SalesGuidanceResponseDTO(
            status=GuidanceStatus.GROUNDED_ANSWER,
            answer_text="SLA 4 giờ.",
            citations=[
                CitationDTO(
                    citation_id="cite_sla_v1",
                    source_model="help.paragraph",
                    source_id="303",
                    source_revision="c" * 64,
                    safe_snippet="SLA v1 standard",
                )
            ],
            confidence=0.88,
        )
        ScopedGuidanceCache.set_guidance(key_v1, response)
        self.assertIsNotNone(ScopedGuidanceCache.get_guidance(key_v1))

        # CAS Promotion happens: pointer token updates atomically
        new_token_v2 = str(uuid.uuid4())
        self.pointer.version_token = new_token_v2
        self.pointer.version = 2
        self.pointer.save()

        # Next request for the exact same query generates a new key incorporating new_token_v2
        key_v2 = ScopedGuidanceCache.make_cache_key(self.sales_actor, query)
        self.assertNotEqual(key_v1, key_v2)
        self.assertIn(new_token_v2, key_v2)

        # Naturally becomes cache miss without sweeping cache backend!
        self.assertIsNone(ScopedGuidanceCache.get_guidance(key_v2))

    def test_05_invalidate_by_actor(self):
        """Invalidating an actor clears their entries while leaving other actors intact."""
        q = "chính sách chiết khấu"
        key_sales = ScopedGuidanceCache.make_cache_key(self.sales_actor, q)
        key_support = ScopedGuidanceCache.make_cache_key(self.support_actor, q)

        dummy_resp = SalesGuidanceResponseDTO(
            status=GuidanceStatus.NO_RELEVANT_KNOWLEDGE,
            confidence=0.0,
        )

        ScopedGuidanceCache.set_guidance(key_sales, dummy_resp)
        ScopedGuidanceCache.set_guidance(key_support, dummy_resp)

        self.assertIsNotNone(ScopedGuidanceCache.get_guidance(key_sales))
        self.assertIsNotNone(ScopedGuidanceCache.get_guidance(key_support))

        # Invalidate only sales actor
        ScopedGuidanceCache.invalidate_by_actor(self.sales_actor)

        self.assertIsNone(ScopedGuidanceCache.get_guidance(key_sales))
        self.assertIsNotNone(ScopedGuidanceCache.get_guidance(key_support))

    def test_06_invalidate_all(self):
        """Invalidate all flushes all entries."""
        key = ScopedGuidanceCache.make_cache_key(self.sales_actor, "query test")
        ScopedGuidanceCache.set(key, {"hello": "world"})
        self.assertIsNotNone(ScopedGuidanceCache.get(key))

        ScopedGuidanceCache.invalidate_all()
        self.assertIsNone(ScopedGuidanceCache.get(key))

    def test_07_ttl_configuration(self):
        """Verifies default TTL constant and setter timeout acceptance."""
        self.assertEqual(ScopedGuidanceCache.DEFAULT_TTL, 300)
        key = ScopedGuidanceCache.make_cache_key(self.sales_actor, "ttl test")
        ScopedGuidanceCache.set(key, "data", timeout=60)
        self.assertEqual(ScopedGuidanceCache.get(key), "data")

    def test_08_response_dto_roundtrip(self):
        """Verifies full roundtrip serialization including ProductFitDraftDTO and Citations."""
        key = ScopedGuidanceCache.make_cache_key(self.sales_actor, "roundtrip query")
        response = SalesGuidanceResponseDTO(
            status=GuidanceStatus.GROUNDED_ANSWER,
            answer_text="Câu trả lời hoàn chỉnh.",
            citations=[
                CitationDTO(
                    citation_id="cite_roundtrip_1",
                    source_model="crm.product",
                    source_id="505",
                    source_revision="d" * 64,
                    safe_snippet="Product description text",
                    confidence_score=0.92,
                )
            ],
            confidence=0.92,
            uncertainty=UncertaintyLevel.LOW,
            product_fit_draft=ProductFitDraftDTO(
                deal_id=12,
                is_draft=True,
                draft_status="DRAFT",
                overall_status=ProductFitStatus.COMPATIBLE,
                recommended_products=[
                    ProductFitItemDTO(
                        product_id=505,
                        product_name="Product Alpha",
                        fit_status=ProductFitStatus.COMPATIBLE,
                        compatibility_score=0.95,
                    )
                ],
                confidence_level=UncertaintyLevel.LOW,
                total_evidence_count=1,
                human_verification_required=True,
            ),
            key_assumptions=["Giả định 1"],
            human_verification_required=False,
            active_index_run_id=str(self.index_run.id),
            active_version=1,
            cached=False,
        )

        ScopedGuidanceCache.set_guidance(key, response)
        retrieved = ScopedGuidanceCache.get_guidance(key)

        self.assertIsNotNone(retrieved)
        self.assertTrue(retrieved.cached)
        self.assertEqual(retrieved.status, GuidanceStatus.GROUNDED_ANSWER)
        self.assertEqual(len(retrieved.citations), 1)
        self.assertEqual(retrieved.citations[0].citation_id, "cite_roundtrip_1")
        self.assertIsNotNone(retrieved.product_fit_draft)
        self.assertEqual(retrieved.product_fit_draft.deal_id, 12)
        self.assertEqual(retrieved.product_fit_draft.overall_status, ProductFitStatus.COMPATIBLE)

    def test_09_pointer_fallback_unindexed(self):
        """When KnowledgeActivePointer does not exist for scope, fallback token is returned safely."""
        token = ScopedGuidanceCache.get_active_pointer_token(scope="non_existent_scope")
        self.assertEqual(token, "v0_unindexed")
