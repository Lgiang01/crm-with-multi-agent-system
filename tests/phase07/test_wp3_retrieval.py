"""
Unit and Integration Tests for Phase 07 Work Package 3 (WP3):
- HybridRetrievalEngine: Pre-retrieval ACL filtering, vector cosine search, seed entity identification.
- 1-2 Hop Graph Traversal: Cycle guard, hop ceiling, edge ACL verification.
- Policy Supersession: Pruning of outdated policies via SUPERSEDES relations.
- CitationSynthesizer & CitationDTO: Real-time canonical content hash post-verification,
  stale revision pruning, live ACL verification, PII and secrets redaction.
- Fail-Closed Guarantees: NO_RELEVANT_KNOWLEDGE on evidence gap, HANDOFF_REQUIRED on policy conflict.
- Performance Invariant: Retrieval latency benchmark < 200ms (INVAR-P07-08).
- REST API: POST /internal/v1/graphrag/retrieve authentication, validation, and payload schema.
"""

import hashlib
import json
import time
from datetime import datetime, timezone as dt_timezone
from decimal import Decimal
from typing import List

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import Client, TestCase
from django.utils import timezone
from pydantic import ValidationError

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
from agent_runtime.services.graphrag import (
    CitationDTO,
    CitationSynthesizer,
    HybridRetrievalEngine,
    KnowledgeSynthesisResponseDTO,
    MockEmbeddingProvider,
    RetrievalContext,
    SourceManifestAdapter,
    build_knowledge_acl_filter,
    is_chunk_accessible_by_actor,
)
from common.models import Department
from crm.models import Currency, Product
from help.models import Page, Paragraph

User = get_user_model()


class WP3RetrievalTestCase(TestCase):
    """
    Test suite for Hybrid Retrieval Engine, Citation Synthesizer,
    Edge ACL Verification, Policy Supersession, and API Boundary.
    """

    def setUp(self):
        self.embedding_provider = MockEmbeddingProvider(dimensions=768)
        self.engine = HybridRetrievalEngine(embedding_provider=self.embedding_provider)
        self.synthesizer = CitationSynthesizer()
        self.client = Client()

        # 1. Base Organization & Groups
        self.group_coworkers, _ = Group.objects.get_or_create(name='co-workers')
        self.dept_sales = Department.objects.create(name="Sales Dept P07")
        self.group_sales = Group.objects.create(name="Sales Group P07")
        self.group_enterprise = Group.objects.create(name="Enterprise Group P07")
        self.group_other = Group.objects.create(name="Other Group P07")

        # 2. Actors
        self.admin_user = User.objects.create_superuser(
            username="admin_p07",
            email="admin@example.com",
            password="adminpassword123"
        )
        self.admin_actor = ActorContext.from_user(self.admin_user)

        self.sales_user = User.objects.create_user(
            username="sales_user_p07",
            email="sales@example.com",
            password="password123"
        )
        self.sales_user.groups.add(self.group_sales)
        self.sales_actor = ActorContext.from_user(self.sales_user)

        self.unauthorized_user = User.objects.create_user(
            username="unauthorized_p07",
            email="unauthorized@example.com",
            password="password123"
        )
        self.unauthorized_user.groups.add(self.group_other)
        self.unauthorized_actor = ActorContext.from_user(self.unauthorized_user)

        # 3. Knowledge Index Run & Active Pointer
        self.scope = "global"
        self.run = KnowledgeIndexRun.objects.create(
            slot=IndexSlot.BLUE,
            model_name="text-embedding-004",
            dimensions=768,
            scope=self.scope,
            status=IndexRunStatus.ACTIVE
        )
        self.pointer = KnowledgeActivePointer.objects.create(
            scope=self.scope,
            active_run=self.run,
            version=1,
            version_token="token-initial-v1"
        )

        # 4. Source Models (Page, Paragraph, Product)
        self.currency = Currency.objects.create(name="VND")
        self.help_page = Page.objects.create(
            title="CloudCRM Documentation",
            app_label="help",
            model="paragraph"
        )

        # 4.1 Public Paragraph
        self.para_public = Paragraph.objects.create(
            document=self.help_page,
            title="Tổng quan CloudCRM Pro",
            content="CloudCRM Pro là hệ thống quản trị quan hệ khách hàng tối ưu.",
            draft=False,
            verification_required=False,
        )
        self.para_public_hash = SourceManifestAdapter.calculate_paragraph_hash(self.para_public)

        # 4.2 Restricted Paragraph (Sales only)
        self.para_restricted = Paragraph.objects.create(
            document=self.help_page,
            title="Chính sách chiết khấu nội bộ",
            content="Chiết khấu tối đa 20% cho hợp đồng thanh toán trước 12 tháng.",
            draft=False,
            verification_required=False,
        )
        self.para_restricted.groups.add(self.group_sales)
        self.para_restricted_hash = SourceManifestAdapter.calculate_paragraph_hash(self.para_restricted)

        # 4.3 Public Product
        self.product_cloudcrm = Product.objects.create(
            name="CloudCRM Pro",
            description="Phần mềm quản lý khách hàng CloudCRM Pro",
            on_sale=True,
            price=Decimal("1500000.00"),
            currency=self.currency,
        )
        self.product_cloudcrm_hash = SourceManifestAdapter.calculate_product_hash(self.product_cloudcrm)

        # 5. Populate Knowledge Chunks
        self.chunk_public = GraphRAGChunk.objects.create(
            index_run=self.run,
            source_model="help.paragraph",
            source_id=str(self.para_public.id),
            source_revision=self.para_public_hash,
            chunk_index=0,
            text_content=self.para_public.content,
            token_count=20,
            embedding=self.embedding_provider.embed_text(self.para_public.content),
            allowed_groups=[],
            is_public=True,
            is_draft=False,
            is_unverified=False,
        )

        self.chunk_restricted = GraphRAGChunk.objects.create(
            index_run=self.run,
            source_model="help.paragraph",
            source_id=str(self.para_restricted.id),
            source_revision=self.para_restricted_hash,
            chunk_index=0,
            text_content=self.para_restricted.content,
            token_count=25,
            embedding=self.embedding_provider.embed_text(self.para_restricted.content),
            allowed_groups=[self.group_sales.id],
            is_public=False,
            is_draft=False,
            is_unverified=False,
        )

        self.chunk_product = GraphRAGChunk.objects.create(
            index_run=self.run,
            source_model="crm.product",
            source_id=str(self.product_cloudcrm.id),
            source_revision=self.product_cloudcrm_hash,
            chunk_index=0,
            text_content=f"{self.product_cloudcrm.name}\n{self.product_cloudcrm.description}",
            token_count=30,
            embedding=self.embedding_provider.embed_text(f"{self.product_cloudcrm.name}\n{self.product_cloudcrm.description}"),
            allowed_groups=[],
            is_public=True,
            is_draft=False,
            is_unverified=False,
        )

        # 6. Populate Knowledge Entities
        self.entity_product = GraphRAGEntity.objects.create(
            index_run=self.run,
            name="CloudCRM Pro",
            canonical_slug="cloudcrm-pro",
            entity_type=GraphEntityType.PRODUCT,
            description="Core CRM software product."
        )

        self.entity_feature = GraphRAGEntity.objects.create(
            index_run=self.run,
            name="Phân quyền RBAC",
            canonical_slug="phan-quyen-rbac",
            entity_type=GraphEntityType.FEATURE,
            description="Role-based access control."
        )

        self.entity_policy_old = GraphRAGEntity.objects.create(
            index_run=self.run,
            name="Chính sách chiết khấu 2025",
            canonical_slug="chinh-sach-chiet-khau-2025",
            entity_type=GraphEntityType.POLICY,
            description="Old discount policy (superseded)."
        )

        self.entity_policy_new = GraphRAGEntity.objects.create(
            index_run=self.run,
            name="Chính sách chiết khấu 2026",
            canonical_slug="chinh-sach-chiet-khau-2026",
            entity_type=GraphEntityType.POLICY,
            description="Active discount policy 2026."
        )

        # 7. Populate Knowledge Relations
        # Product -> Governed By -> Policy Old
        self.rel_gov_old = GraphRAGRelation.objects.create(
            index_run=self.run,
            source_entity=self.entity_product,
            target_entity=self.entity_policy_old,
            relation_type=GraphRelationType.GOVERNED_BY,
            weight=1.0,
            confidence=1.0
        )
        self.rel_gov_old.evidence_chunks.add(self.chunk_public, self.chunk_restricted)

        # Feature -> Part Of -> Product
        self.rel_part_of = GraphRAGRelation.objects.create(
            index_run=self.run,
            source_entity=self.entity_feature,
            target_entity=self.entity_product,
            relation_type=GraphRelationType.PART_OF,
            weight=1.0,
            confidence=1.0
        )
        self.rel_part_of.evidence_chunks.add(self.chunk_product)

        # Policy New -> SUPERSEDES -> Policy Old
        self.rel_supersedes = GraphRAGRelation.objects.create(
            index_run=self.run,
            source_entity=self.entity_policy_new,
            target_entity=self.entity_policy_old,
            relation_type=GraphRelationType.SUPERSEDES,
            weight=1.0,
            confidence=1.0
        )
        self.rel_supersedes.evidence_chunks.add(self.chunk_public, self.chunk_restricted)

    # =========================================================================
    # 1. Pre-Retrieval ACL Filter Tests (INVAR-P07-01: Zero ACL Drift)
    # =========================================================================

    def test_build_knowledge_acl_filter_superuser(self):
        """Superuser gets visibility over public & restricted docs without drafts."""
        q_filter = build_knowledge_acl_filter(self.admin_actor)
        accessible_chunks = GraphRAGChunk.objects.filter(index_run=self.run).filter(q_filter)
        chunk_ids = set(accessible_chunks.values_list('id', flat=True))

        self.assertIn(self.chunk_public.id, chunk_ids)
        self.assertIn(self.chunk_restricted.id, chunk_ids)
        self.assertIn(self.chunk_product.id, chunk_ids)

    def test_build_knowledge_acl_filter_regular_user_with_groups(self):
        """Sales actor in group can access public chunks and group-restricted chunks."""
        q_filter = build_knowledge_acl_filter(self.sales_actor)
        accessible_chunks = GraphRAGChunk.objects.filter(index_run=self.run).filter(q_filter)
        chunk_ids = set(accessible_chunks.values_list('id', flat=True))

        self.assertIn(self.chunk_public.id, chunk_ids)
        self.assertIn(self.chunk_restricted.id, chunk_ids)
        self.assertIn(self.chunk_product.id, chunk_ids)

    def test_build_knowledge_acl_filter_unauthorized_user_blocked(self):
        """Actor outside group is 100% blocked from restricted chunks (Zero ACL Drift)."""
        q_filter = build_knowledge_acl_filter(self.unauthorized_actor)
        accessible_chunks = GraphRAGChunk.objects.filter(index_run=self.run).filter(q_filter)
        chunk_ids = set(accessible_chunks.values_list('id', flat=True))

        self.assertIn(self.chunk_public.id, chunk_ids)
        self.assertIn(self.chunk_product.id, chunk_ids)
        # CRITICAL: Restricted chunk MUST NOT be present
        self.assertNotIn(self.chunk_restricted.id, chunk_ids)

    def test_is_chunk_accessible_in_memory_defense(self):
        """In-memory ACL check returns False for unauthorized actor and draft chunks."""
        self.assertTrue(is_chunk_accessible_by_actor(self.chunk_public, self.unauthorized_actor))
        self.assertFalse(is_chunk_accessible_by_actor(self.chunk_restricted, self.unauthorized_actor))
        self.assertTrue(is_chunk_accessible_by_actor(self.chunk_restricted, self.sales_actor))

        # Draft chunks always return False
        draft_chunk = GraphRAGChunk(
            is_draft=True,
            is_public=True,
            source_model="help.paragraph"
        )
        self.assertFalse(is_chunk_accessible_by_actor(draft_chunk, self.admin_actor))

    # =========================================================================
    # 2. Vector Cosine Similarity Search & Threshold Tests
    # =========================================================================

    def test_vector_cosine_search_top_k_and_similarity_ordering(self):
        """Engine retrieves Top-K chunks sorted by cosine similarity above min threshold."""
        query = "CloudCRM Pro hệ thống quản lý khách hàng"
        ctx = self.engine.retrieve(
            query_text=query,
            actor=self.sales_actor,
            scope=self.scope,
            top_k=2,
            min_similarity=0.1
        )
        self.assertLessEqual(len(ctx.chunks), 2)
        self.assertGreater(len(ctx.chunks), 0)

        # Check sorting by similarity descending
        scores = [ctx.chunk_scores[str(c.id)] for c in ctx.chunks]
        self.assertEqual(scores, sorted(scores, reverse=True))

    def test_vector_search_respects_min_similarity_floor(self):
        """Unrelated query with high min_similarity floor yields zero chunks."""
        query = "công thức hóa học phản ứng hạt nhân uranium"
        ctx = self.engine.retrieve(
            query_text=query,
            actor=self.sales_actor,
            scope=self.scope,
            top_k=5,
            min_similarity=0.9999  # Unreachable threshold
        )
        self.assertEqual(len(ctx.chunks), 0)
        self.assertEqual(len(ctx.entities), 0)

    # =========================================================================
    # 3. Seed Entities & 1-2 Hop Graph Traversal Tests
    # =========================================================================

    def test_seed_entities_identification(self):
        """Entities grounded by top chunks are correctly identified as seed entities."""
        ctx = self.engine.retrieve(
            query_text=self.para_public.content,
            actor=self.sales_actor,
            scope=self.scope,
            top_k=5,
            min_similarity=0.2
        )
        seed_names = {e.name for e in ctx.seed_entities}
        self.assertIn("CloudCRM Pro", seed_names)

    def test_graph_traversal_1_hop(self):
        """1-hop traversal discovers immediate neighboring entities."""
        ctx = self.engine.retrieve(
            query_text="CloudCRM Pro",
            actor=self.sales_actor,
            scope=self.scope,
            top_k=5,
            min_similarity=0.2,
            max_hops=1
        )
        entity_names = {e.name for e in ctx.entities}
        self.assertIn("CloudCRM Pro", entity_names)
        self.assertIn("Phân quyền RBAC", entity_names)

    def test_graph_traversal_depth_limit_excludes_far_hops(self):
        """max_hops=0 returns strictly the seed entities with zero expanded neighbors."""
        ctx = self.engine.retrieve(
            query_text="CloudCRM Pro",
            actor=self.sales_actor,
            scope=self.scope,
            top_k=5,
            min_similarity=0.2,
            max_hops=0
        )
        self.assertEqual(len(ctx.relations), 0)

    def test_edge_acl_filtering_blocks_restricted_edges(self):
        """Edge supported exclusively by restricted chunk cannot be traversed by unauthorized actor."""
        # Create a secret entity & relation supported ONLY by chunk_restricted
        secret_entity = GraphRAGEntity.objects.create(
            index_run=self.run,
            name="Bí mật nội bộ Sales",
            canonical_slug="bi-mat-noi-bo-sales",
            entity_type=GraphEntityType.POLICY,
            description="Secret internal policy"
        )
        secret_rel = GraphRAGRelation.objects.create(
            index_run=self.run,
            source_entity=self.entity_product,
            target_entity=secret_entity,
            relation_type=GraphRelationType.GOVERNED_BY,
            weight=1.0,
            confidence=1.0
        )
        secret_rel.evidence_chunks.add(self.chunk_restricted)

        # 1. Sales actor CAN traverse this edge
        sales_ctx = self.engine.retrieve(
            query_text="CloudCRM Pro",
            actor=self.sales_actor,
            scope=self.scope,
            top_k=5,
            min_similarity=0.2,
            max_hops=2
        )
        sales_entity_names = {e.name for e in sales_ctx.entities}
        self.assertIn("Bí mật nội bộ Sales", sales_entity_names)

        # 2. Unauthorized actor CANNOT traverse this edge
        unauth_ctx = self.engine.retrieve(
            query_text="CloudCRM Pro",
            actor=self.unauthorized_actor,
            scope=self.scope,
            top_k=5,
            min_similarity=0.2,
            max_hops=2
        )
        unauth_entity_names = {e.name for e in unauth_ctx.entities}
        self.assertNotIn("Bí mật nội bộ Sales", unauth_entity_names)

    def test_cycle_guard_prevents_infinite_recursion(self):
        """Graph with cyclical relations (A -> B and B -> A) terminates safely."""
        cycle_entity_a = GraphRAGEntity.objects.create(
            index_run=self.run,
            name="Module A",
            canonical_slug="module-a",
            entity_type=GraphEntityType.FEATURE
        )
        cycle_entity_b = GraphRAGEntity.objects.create(
            index_run=self.run,
            name="Module B",
            canonical_slug="module-b",
            entity_type=GraphEntityType.FEATURE
        )
        rel_a_b = GraphRAGRelation.objects.create(
            index_run=self.run,
            source_entity=cycle_entity_a,
            target_entity=cycle_entity_b,
            relation_type=GraphRelationType.COMPATIBLE_WITH
        )
        rel_a_b.evidence_chunks.add(self.chunk_public)

        rel_b_a = GraphRAGRelation.objects.create(
            index_run=self.run,
            source_entity=cycle_entity_b,
            target_entity=cycle_entity_a,
            relation_type=GraphRelationType.COMPATIBLE_WITH
        )
        rel_b_a.evidence_chunks.add(self.chunk_public)

        traversed_entities, traversed_relations = self.engine._traverse_graph(
            active_run=self.run,
            seed_entities=[cycle_entity_a],
            actor=self.admin_actor,
            max_hops=2
        )
        traversed_names = {e.name for e in traversed_entities}
        self.assertIn("Module A", traversed_names)
        self.assertIn("Module B", traversed_names)

    # =========================================================================
    # 4. Policy Supersession Pruning Tests
    # =========================================================================

    def test_policy_supersession_prunes_outdated_policy(self):
        """Outdated policy entity is pruned when superseded by a newer policy."""
        ctx = self.engine.retrieve(
            query_text="Chính sách chiết khấu",
            actor=self.admin_actor,
            scope=self.scope,
            top_k=5,
            min_similarity=0.2,
            max_hops=2
        )
        active_entity_names = {e.name for e in ctx.entities}
        superseded_names = {e.name for e in ctx.superseded_entities}

        # Policy Old must be pruned from active entities
        self.assertNotIn("Chính sách chiết khấu 2025", active_entity_names)
        # Policy Old must be tracked in superseded_entities
        self.assertIn("Chính sách chiết khấu 2025", superseded_names)
        # Policy New remains active
        self.assertIn("Chính sách chiết khấu 2026", active_entity_names)

    # =========================================================================
    # 5. Real-Time Canonical Hash Post-Verification (INVAR-P07-03)
    # =========================================================================

    def test_post_verification_stale_paragraph_hash_rejected(self):
        """Modifying live Paragraph content makes canonical hash mismatch -> Chunk rejected."""
        # Baseline: before update, verification succeeds
        ctx_before = self.engine.retrieve(
            query_text=self.para_public.content,
            actor=self.sales_actor,
            scope=self.scope
        )
        res_before = self.synthesizer.verify_and_synthesize(ctx_before, self.sales_actor)
        self.assertEqual(res_before.status, "GROUNDED_ANSWER")
        self.assertGreater(len(res_before.citations), 0)

        # Admin updates live paragraph content in DB (without re-indexing)
        self.para_public.content = "Nội dung đã bị sửa đổi trái phép sau khi index!"
        self.para_public.save()

        # Re-verify: Live hash does not match chunk.source_revision -> Discarded!
        res_after = self.synthesizer.verify_and_synthesize(ctx_before, self.sales_actor)
        self.assertEqual(res_after.status, "NO_RELEVANT_KNOWLEDGE")
        self.assertEqual(res_after.reason_code, "NO_VERIFIED_EVIDENCE")

    def test_post_verification_stale_product_hash_rejected(self):
        """Modifying live Product price makes canonical hash mismatch -> Chunk rejected."""
        ctx = self.engine.retrieve(
            query_text="CloudCRM Pro",
            actor=self.sales_actor,
            scope=self.scope
        )
        # Modify product price in live database
        self.product_cloudcrm.price = Decimal("99999999.00")
        self.product_cloudcrm.save()

        res = self.synthesizer.verify_and_synthesize(ctx, self.sales_actor)
        verified_prod_citations = [c for c in res.citations if c.source_model == "crm.product"]
        self.assertEqual(len(verified_prod_citations), 0)

    def test_post_verification_deleted_paragraph_rejected(self):
        """Deleted Paragraph in DB is immediately rejected during post-verification."""
        ctx = self.engine.retrieve(
            query_text=self.para_public.content,
            actor=self.sales_actor,
            scope=self.scope
        )
        # Delete live record
        self.para_public.delete()

        res = self.synthesizer.verify_and_synthesize(ctx, self.sales_actor)
        para_citations = [c for c in res.citations if c.source_model == "help.paragraph"]
        self.assertEqual(len(para_citations), 0)

    def test_post_verification_draft_paragraph_rejected(self):
        """Paragraph switched to draft=True in DB is rejected during post-verification."""
        ctx = self.engine.retrieve(
            query_text=self.para_public.content,
            actor=self.sales_actor,
            scope=self.scope
        )
        self.para_public.draft = True
        self.para_public.save()

        res = self.synthesizer.verify_and_synthesize(ctx, self.sales_actor)
        para_citations = [c for c in res.citations if c.source_model == "help.paragraph"]
        self.assertEqual(len(para_citations), 0)

    def test_post_verification_off_sale_product_rejected(self):
        """Product switched to on_sale=False in DB is rejected during post-verification."""
        ctx = self.engine.retrieve(
            query_text="CloudCRM Pro",
            actor=self.sales_actor,
            scope=self.scope
        )
        self.product_cloudcrm.on_sale = False
        self.product_cloudcrm.save()

        res = self.synthesizer.verify_and_synthesize(ctx, self.sales_actor)
        prod_citations = [c for c in res.citations if c.source_model == "crm.product"]
        self.assertEqual(len(prod_citations), 0)

    def test_post_verification_revoked_group_rejected(self):
        """Actor removed from group on live record is rejected during post-verification."""
        ctx = self.engine.retrieve(
            query_text=self.para_restricted.content,
            actor=self.sales_actor,
            scope=self.scope
        )
        # Revoke sales group from user
        self.sales_user.groups.clear()
        refreshed_sales_actor = ActorContext.from_user(self.sales_user)

        res = self.synthesizer.verify_and_synthesize(ctx, refreshed_sales_actor)
        restricted_citations = [c for c in res.citations if c.source_id == str(self.para_restricted.id)]
        self.assertEqual(len(restricted_citations), 0)

    # =========================================================================
    # 6. Fail-Closed Guarantees (INVAR-P07-02: 0.0% Hallucination)
    # =========================================================================

    def test_fail_closed_zero_citations_returns_no_relevant_knowledge(self):
        """Evidence gap strictly returns NO_RELEVANT_KNOWLEDGE without hallucination."""
        empty_ctx = RetrievalContext(
            chunks=[],
            entities=[],
            relations=[],
            superseded_entities=[],
            seed_entities=[],
            chunk_scores={},
            active_index_run_id=str(self.run.id),
            active_version=1,
            execution_time_ms=5.0
        )
        res = self.synthesizer.verify_and_synthesize(empty_ctx, self.sales_actor)
        self.assertEqual(res.status, "NO_RELEVANT_KNOWLEDGE")
        self.assertEqual(len(res.citations), 0)

    def test_fail_closed_ambiguous_policy_conflict_returns_handoff_required(self):
        """Two competing policies without SUPERSEDES edge trigger HANDOFF_REQUIRED."""
        policy_alpha = GraphRAGEntity.objects.create(
            index_run=self.run,
            name="Chính sách chiết khấu A",
            canonical_slug="chinh-sach-chiet-khau-a",
            entity_type=GraphEntityType.POLICY
        )
        policy_beta = GraphRAGEntity.objects.create(
            index_run=self.run,
            name="Chính sách chiết khấu B",
            canonical_slug="chinh-sach-chiet-khau-b",
            entity_type=GraphEntityType.POLICY
        )

        conflict_ctx = RetrievalContext(
            chunks=[self.chunk_public],
            entities=[policy_alpha, policy_beta],
            relations=[],  # No SUPERSEDES relation!
            superseded_entities=[],
            seed_entities=[policy_alpha, policy_beta],
            chunk_scores={str(self.chunk_public.id): 0.95},
            active_index_run_id=str(self.run.id),
            active_version=1,
            execution_time_ms=10.0
        )
        res = self.synthesizer.verify_and_synthesize(conflict_ctx, self.sales_actor)
        self.assertEqual(res.status, "HANDOFF_REQUIRED")
        self.assertEqual(res.reason_code, "POLICY_CONFLICT")

    # =========================================================================
    # 7. PII and Sensitive Secrets Redaction Tests
    # =========================================================================

    def test_pii_redaction_email_and_phone(self):
        """Emails and phone numbers are scrubbed from citations snippets."""
        raw_text = "Liên hệ chuyên viên: support@crm.vn hoặc 0912345678 để hỗ trợ."
        clean_text = CitationSynthesizer.redact_pii(raw_text)

        self.assertNotIn("support@crm.vn", clean_text)
        self.assertIn("[REDACTED_EMAIL]", clean_text)
        self.assertNotIn("0912345678", clean_text)
        self.assertIn("[REDACTED_PHONE]", clean_text)

    def test_pii_redaction_bearer_token_and_passwords(self):
        """API bearer tokens and password strings are stripped from safe snippets."""
        raw_text = "Cấu hình Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9 và password=SecretPass!123"
        clean_text = CitationSynthesizer.redact_pii(raw_text)

        self.assertNotIn("Bearer ", clean_text)
        self.assertIn("[REDACTED_TOKEN]", clean_text)
        self.assertIn("[REDACTED_CREDENTIAL]", clean_text)
        self.assertNotIn("password=", clean_text)

    # =========================================================================
    # 8. CitationDTO Validation & Immutability Tests
    # =========================================================================

    def test_citation_dto_immutability(self):
        """CitationDTO is frozen and cannot be modified after construction."""
        dto = CitationDTO(
            citation_id="cite_test_1",
            source_model="help.paragraph",
            source_id="100",
            source_revision="a" * 64,
            safe_snippet="Safe text snippet",
            confidence_score=0.9
        )
        with self.assertRaises(ValidationError):
            dto.safe_snippet = "Modified text"

    def test_citation_dto_rejects_raw_secrets(self):
        """CitationDTO field validator rejects unredacted secrets."""
        with self.assertRaises(ValidationError):
            CitationDTO(
                citation_id="cite_test_fail",
                source_model="help.paragraph",
                source_id="100",
                source_revision="b" * 64,
                safe_snippet="Contains Bearer token123",
                confidence_score=0.9
            )

    # =========================================================================
    # 9. Performance Benchmark (INVAR-P07-08: P95 Latency < 200ms)
    # =========================================================================

    def test_retrieval_latency_benchmark_under_200ms(self):
        """Hybrid retrieval latency is measured and guaranteed < 200ms."""
        query = "CloudCRM Pro hệ thống quản lý khách hàng chính sách"

        durations = []
        for _ in range(5):
            t0 = time.perf_counter()
            ctx = self.engine.retrieve(
                query_text=query,
                actor=self.sales_actor,
                scope=self.scope,
                top_k=5,
                min_similarity=0.2,
                max_hops=2
            )
            elapsed_ms = (time.perf_counter() - t0) * 1000.0
            durations.append(elapsed_ms)

        avg_latency = sum(durations) / len(durations)
        self.assertLess(avg_latency, 200.0, f"Average latency {avg_latency}ms exceeds 200ms threshold")
        self.assertLess(ctx.execution_time_ms, 200.0)

    # =========================================================================
    # 10. API Endpoint Tests (POST /internal/v1/graphrag/retrieve)
    # =========================================================================

    def test_api_retrieve_unauthenticated_returns_401(self):
        """Anonymous request to internal retrieval endpoint returns 401."""
        response = self.client.post(
            "/internal/v1/graphrag/retrieve",
            data=json.dumps({"query": "CloudCRM Pro"}),
            content_type="application/json"
        )
        self.assertEqual(response.status_code, 401)
        data = response.json()
        self.assertFalse(data["success"])
        self.assertEqual(data["error"]["code"], "UNAUTHENTICATED")

    def test_api_retrieve_invalid_json_returns_400(self):
        """Malformed JSON payload returns 400."""
        self.client.force_login(self.sales_user)
        response = self.client.post(
            "/internal/v1/graphrag/retrieve",
            data="invalid-json-body",
            content_type="application/json"
        )
        self.assertEqual(response.status_code, 400)
        data = response.json()
        self.assertFalse(data["success"])
        self.assertEqual(data["error"]["code"], "INVALID_JSON")

    def test_api_retrieve_empty_query_returns_400(self):
        """Blank or empty query field returns 400."""
        self.client.force_login(self.sales_user)
        response = self.client.post(
            "/internal/v1/graphrag/retrieve",
            data=json.dumps({"query": "   "}),
            content_type="application/json"
        )
        self.assertEqual(response.status_code, 400)
        data = response.json()
        self.assertFalse(data["success"])
        self.assertEqual(data["error"]["code"], "INVALID_QUERY")

    def test_api_retrieve_success_grounded_answer(self):
        """Authorized user gets 200 with grounded citations and subgraph nodes."""
        self.client.force_login(self.sales_user)
        response = self.client.post(
            "/internal/v1/graphrag/retrieve",
            data=json.dumps({
                "query": "Tổng quan CloudCRM Pro",
                "scope": "global",
                "top_k": 3,
                "min_similarity": 0.1
            }),
            content_type="application/json"
        )
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertTrue(payload["success"])
        data = payload["data"]

        self.assertEqual(data["status"], "GROUNDED_ANSWER")
        self.assertGreater(len(data["citations"]), 0)
        self.assertIn("subgraph", data)
        self.assertIn("nodes", data["subgraph"])
        self.assertIn("edges", data["subgraph"])
        self.assertEqual(data["active_version"], 1)
        self.assertLess(data["execution_time_ms"], 200.0)

    def test_api_retrieve_unauthorized_user_zero_drift(self):
        """Unauthorized user gets NO_RELEVANT_KNOWLEDGE when querying restricted topics."""
        self.client.force_login(self.unauthorized_user)
        response = self.client.post(
            "/internal/v1/graphrag/retrieve",
            data=json.dumps({
                "query": self.para_restricted.content,
                "scope": "global",
                "top_k": 5,
                "min_similarity": 0.5
            }),
            content_type="application/json"
        )
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertTrue(payload["success"])
        data = payload["data"]

        # No restricted citations returned
        self.assertEqual(data["status"], "NO_RELEVANT_KNOWLEDGE")
        self.assertEqual(len(data["citations"]), 0)

    def test_retrieval_no_active_pointer_fail_closed(self):
        """Retrieval on non-existent scope returns empty context safely without exceptions."""
        ctx = self.engine.retrieve(
            query_text="CloudCRM Pro",
            actor=self.sales_actor,
            scope="non_existent_scope"
        )
        self.assertEqual(len(ctx.chunks), 0)
        self.assertEqual(len(ctx.entities), 0)
        self.assertEqual(ctx.active_version, 0)
