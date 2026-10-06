"""
Unit and Integration Tests for Phase 07 Work Package 2 (WP2):
- SourceManifestAdapter: Whitelist, Global Denylist, Paragraph/Product filtering, canonical SHA-256, ACL mapping.
- TextChunker: text chunking, token estimation, empty/boundary handling.
- Ontology: canonical slug generation, entity/relation structures.
- OntologyExtractor: entity and relation inference, strict evidence chunk binding (zero dangling relations).
- Embedding Providers: MockEmbeddingProvider 768d, L2 norm unit normalization, determinism, zero NaN/Inf.
- StagingValidationGate: 4-dimension validation (Counts, Vectors, Golden QA, Adversarial ACL), pass/fail transitions.
- CASPromotionService: atomic CAS swap, pointer version increment, status progression, concurrency mismatch, sub-100ms rollback.
- Management Commands: build_knowledge_index, validate_knowledge_index, promote_knowledge_pointer via call_command.
"""

import hashlib
import math
import uuid
from decimal import Decimal
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase, TransactionTestCase
from django.utils import timezone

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
from agent_runtime.services.graphrag import (
    CASPromotionService,
    DenylistedSourceError,
    MockEmbeddingProvider,
    OntologyExtractor,
    SourceManifestAdapter,
    StagingValidationGate,
    StagingValidationNotPassedError,
    TextChunker,
    UnauthorizedSourceError,
    VersionTokenMismatchError,
    generate_canonical_slug,
    get_embedding_provider,
)
from common.models import Department
from crm.models import Currency, Product
from help.models import Page, Paragraph

User = get_user_model()


class SourceManifestAdapterTestCase(TestCase):
    """Test suite for SourceManifestAdapter Whitelist, Denylist, filtering, hashing, and ACLs."""

    def setUp(self):
        self.adapter = SourceManifestAdapter()
        self.help_page = Page.objects.create(
            title="CRM Documentation Page",
            app_label="help",
            model="paragraph"
        )
        self.group_sales = Group.objects.create(name="Sales Team P07")
        self.group_support = Group.objects.create(name="Support Team P07")
        self.dept_sales = Department.objects.create(name="Sales Department P07")
        self.currency_vnd = Currency.objects.create(
            name="VND"
        )

    def test_manifest_whitelist_and_denylist_enforcement(self):
        """Verify strict enforcement of Whitelist and Global Denylist."""
        # Whitelisted models pass validation
        self.adapter.validate_source('help.paragraph')
        self.adapter.validate_source('crm.product')

        # Global Denylist triggers DenylistedSourceError
        denied_sources = [
            'crm.deal',
            'crm.payment',
            'crm.contact',
            'crm.lead',
            'crm.crmemail',
            'chat.chatmessage',
            'voip',
            'audit',
        ]
        for src in denied_sources:
            with self.assertRaises(DenylistedSourceError):
                self.adapter.validate_source(src)
            # Must also satisfy PermissionError and ValueError assertions
            with self.assertRaises(PermissionError):
                self.adapter.validate_source(src)
            with self.assertRaises(ValueError):
                self.adapter.validate_source(src)

        # Unknown model triggers UnauthorizedSourceError
        with self.assertRaises(UnauthorizedSourceError):
            self.adapter.validate_source('unknown.model')

    def test_manifest_paragraph_draft_and_unverified_exclusion(self):
        """Verify draft=True and verification_required=True paragraphs are strictly excluded."""
        # Eligible paragraph
        p_valid = Paragraph.objects.create(
            document=self.help_page,
            title="Valid Published Paragraph",
            content="Official sales guidelines.",
            language_code="en",
            draft=False,
            verification_required=False,
        )
        # Ineligible: draft=True
        Paragraph.objects.create(
            document=self.help_page,
            title="Draft Paragraph",
            content="Draft notes.",
            language_code="en",
            draft=True,
            verification_required=False,
        )
        # Ineligible: verification_required=True
        Paragraph.objects.create(
            document=self.help_page,
            title="Unverified Paragraph",
            content="Pending verification.",
            language_code="en",
            draft=False,
            verification_required=True,
        )
        # Ineligible: both True
        Paragraph.objects.create(
            document=self.help_page,
            title="Draft & Unverified",
            content="Internal scratchpad.",
            language_code="en",
            draft=True,
            verification_required=True,
        )

        extracted = self.adapter.extract_paragraphs()
        self.assertEqual(len(extracted), 1)
        self.assertEqual(extracted[0]['source_id'], str(p_valid.id))
        self.assertEqual(extracted[0]['source_model'], 'help.paragraph')

    def test_manifest_paragraph_canonical_sha256_hash(self):
        """Verify exact SHA-256 canonical hash calculation for help.Paragraph."""
        p = Paragraph.objects.create(
            document=self.help_page,
            title="Pricing Policy Q4",
            content="Discount up to 25% for enterprise clients.",
            language_code="en",
            draft=False,
            verification_required=False,
        )
        p.groups.add(self.group_sales, self.group_support)

        calculated_hash = self.adapter.calculate_paragraph_hash(p)

        # Expected canonical formula:
        group_ids = sorted([str(self.group_sales.id), str(self.group_support.id)])
        expected_str = f"{p.id}:{p.title}:{p.content}:{p.language_code}:{p.document_id}:{','.join(group_ids)}"
        expected_hash = hashlib.sha256(expected_str.encode('utf-8')).hexdigest()

        self.assertEqual(calculated_hash, expected_hash)

    def test_manifest_paragraph_allowed_groups_and_is_public(self):
        """Verify paragraph ACL mapping: public if no groups, restricted when groups attached."""
        # Public paragraph (no groups assigned)
        p_pub = Paragraph.objects.create(
            document=self.help_page,
            title="Public Overview",
            content="Public company introduction.",
            language_code="en",
            draft=False,
            verification_required=False,
        )
        items_pub = self.adapter.extract_paragraphs(queryset=Paragraph.objects.filter(id=p_pub.id))
        self.assertTrue(items_pub[0]['is_public'])
        self.assertEqual(items_pub[0]['allowed_groups'], [])

        # Restricted paragraph
        p_res = Paragraph.objects.create(
            document=self.help_page,
            title="Confidential Sales Bonus",
            content="Sales bonus scheme.",
            language_code="en",
            draft=False,
            verification_required=False,
        )
        p_res.groups.add(self.group_sales)
        items_res = self.adapter.extract_paragraphs(queryset=Paragraph.objects.filter(id=p_res.id))
        self.assertFalse(items_res[0]['is_public'])
        self.assertEqual(items_res[0]['allowed_groups'], [self.group_sales.id])

    def test_manifest_product_on_sale_only(self):
        """Verify only products with on_sale=True are extracted."""
        prod_active = Product.objects.create(
            name="CloudCRM Pro",
            description="Professional CRM software",
            on_sale=True,
            price=Decimal("1200000.00"),
            currency=self.currency_vnd,
        )
        Product.objects.create(
            name="Deprecated Legacy CRM",
            description="Outdated system",
            on_sale=False,
            price=Decimal("500000.00"),
            currency=self.currency_vnd,
        )

        extracted = self.adapter.extract_products()
        self.assertEqual(len(extracted), 1)
        self.assertEqual(extracted[0]['source_id'], str(prod_active.id))
        self.assertEqual(extracted[0]['metadata']['name'], "CloudCRM Pro")

    def test_manifest_product_canonical_sha256_hash(self):
        """Verify exact SHA-256 canonical hash calculation for crm.Product."""
        prod = Product.objects.create(
            name="CloudCRM Starter",
            description="Starter edition for small teams",
            department=self.dept_sales,
            on_sale=True,
            price=Decimal("500000.00"),
            currency=self.currency_vnd,
        )
        calculated_hash = self.adapter.calculate_product_hash(prod)

        expected_str = f"{prod.id}:{prod.name}:{prod.description}:{prod.department_id}:{prod.price}:{prod.currency}"
        expected_hash = hashlib.sha256(expected_str.encode('utf-8')).hexdigest()

        self.assertEqual(calculated_hash, expected_hash)

    def test_manifest_product_allowed_groups_by_department(self):
        """Verify product ACL mapping inherits from department_id."""
        prod_with_dept = Product.objects.create(
            name="Enterprise Connector",
            department=self.dept_sales,
            on_sale=True,
        )
        item_dept = self.adapter.extract_products(
            queryset=Product.objects.filter(id=prod_with_dept.id)
        )[0]
        self.assertFalse(item_dept['is_public'])
        self.assertEqual(item_dept['allowed_groups'], [self.dept_sales.id])

        prod_no_dept = Product.objects.create(
            name="Public CRM Community Edition",
            department=None,
            on_sale=True,
        )
        item_no_dept = self.adapter.extract_products(
            queryset=Product.objects.filter(id=prod_no_dept.id)
        )[0]
        self.assertTrue(item_no_dept['is_public'])
        self.assertEqual(item_no_dept['allowed_groups'], [])

    def test_manifest_summary_structure(self):
        """Verify extract_all generates structured manifest dict with revision hashes and counts."""
        Paragraph.objects.create(
            document=self.help_page,
            title="Public Guide",
            content="Public guide content.",
            draft=False,
            verification_required=False,
        )
        Product.objects.create(
            name="VoIP Pro",
            description="VoIP connector module",
            on_sale=True,
        )

        items, manifest = self.adapter.extract_all()
        self.assertEqual(len(items), 2)
        self.assertIn('sources', manifest)
        self.assertEqual(manifest['sources']['help.paragraph']['count'], 1)
        self.assertEqual(manifest['sources']['crm.product']['count'], 1)
        self.assertEqual(manifest['total_items'], 2)
        self.assertEqual(len(manifest['sources']['help.paragraph']['revisions']), 1)
        self.assertEqual(len(manifest['sources']['crm.product']['revisions']), 1)


class TextChunkerTestCase(TestCase):
    """Test suite for TextChunker."""

    def setUp(self):
        self.chunker = TextChunker(chunk_size=200, chunk_overlap=20)

    def test_chunk_text_empty_and_short(self):
        """Verify empty text returns empty list, and short text returns single chunk with index 0."""
        self.assertEqual(self.chunker.chunk_text(""), [])
        self.assertEqual(self.chunker.chunk_text("   \n\t  "), [])

        short_text = "This is a short single-sentence text."
        chunks = self.chunker.chunk_text(short_text)
        self.assertEqual(len(chunks), 1)
        self.assertEqual(chunks[0]['chunk_index'], 0)
        self.assertEqual(chunks[0]['text_content'], short_text)
        self.assertGreater(chunks[0]['token_count'], 0)

    def test_chunk_text_long_sliding_window(self):
        """Verify long text is broken into multiple chunks with sequential indices."""
        long_paragraph = (
            "CloudCRM Pro delivers state-of-the-art contact center capabilities. "
            "Our solution seamlessly connects VoIP gateways, automated ticketing queues, "
            "and machine learning-driven lead scoring algorithms.\n\n"
            "System administrators can configure granular role-based access control rules "
            "to restrict sensitive deal and payment views across distinct corporate branches. "
            "Real-time webhook events notify external enterprise resource planning tools."
        ) * 3

        chunks = self.chunker.chunk_text(long_paragraph, chunk_size=150, chunk_overlap=20)
        self.assertGreater(len(chunks), 1)

        # Check sequential chunk indices
        for i, c in enumerate(chunks):
            self.assertEqual(c['chunk_index'], i)
            self.assertGreater(c['token_count'], 0)
            self.assertTrue(len(c['text_content']) > 0)

    def test_token_estimation(self):
        """Verify token estimation heuristic returns non-zero for words."""
        self.assertEqual(TextChunker.estimate_token_count(""), 0)
        self.assertEqual(TextChunker.estimate_token_count("one two three four five"), 5)


class OntologyAndExtractionTestCase(TestCase):
    """Test suite for canonical slug generation, ontology taxonomy, and extraction with evidence binding."""

    def setUp(self):
        self.extractor = OntologyExtractor()
        self.index_run = KnowledgeIndexRun.objects.create(
            scope='test_ontology',
            slot=IndexSlot.BLUE,
            status=IndexRunStatus.BUILDING,
        )

    def test_canonical_slug_generation(self):
        """Verify slugify behavior across ascii, vietnamese unicode, and symbols."""
        self.assertEqual(generate_canonical_slug("CloudCRM Pro"), "cloudcrm-pro")
        self.assertEqual(generate_canonical_slug("Chính Sách Chiết Khấu"), "chinh-sach-chiet-khau")
        self.assertEqual(generate_canonical_slug(""), "unnamed-entity")
        self.assertEqual(generate_canonical_slug("   "), "unnamed-entity")

    def test_ontology_extractor_extracts_all_five_entity_types(self):
        """Verify extractor identifies PRODUCT, POLICY, SLA, REQUIREMENT, FEATURE."""
        sample_text = (
            "Gói sản phẩm CloudCRM Enterprise.\n"
            "- Chính sách chiết khấu thanh toán hàng năm 20%.\n"
            "- Cam kết SLA phản hồi khẩn cấp 1h 24/7.\n"
            "- Yêu cầu cấu hình tối thiểu 10 User Seats và PostgreSQL 16.\n"
            "- Tính năng phân quyền RBAC đa chi nhánh và Webhook API."
        )
        entities = self.extractor.extract_entities_from_text(
            sample_text,
            source_model='help.paragraph',
            metadata={'title': 'Chính sách và Tính năng CloudCRM Enterprise'}
        )

        found_types = {e.entity_type for e in entities}
        self.assertIn(GraphEntityType.PRODUCT, found_types)
        self.assertIn(GraphEntityType.POLICY, found_types)
        self.assertIn(GraphEntityType.SLA, found_types)
        self.assertIn(GraphEntityType.REQUIREMENT, found_types)
        self.assertIn(GraphEntityType.FEATURE, found_types)

    def test_ontology_extractor_extracts_all_five_relation_types(self):
        """Verify extractor infers PART_OF, REQUIRES, GOVERNED_BY, SUPERSEDES, COMPATIBLE_WITH."""
        sample_text = (
            "Sản phẩm CloudCRM Pro và VoIP Connector tương thích với nhau.\n"
            "Chính sách giá 2026 thay thế cho Chính sách giá 2024.\n"
            "Sản phẩm CloudCRM Pro yêu cầu tối thiểu 10 User Seats.\n"
            "Sản phẩm CloudCRM Pro cam kết SLA phản hồi 2h.\n"
            "Tính năng Webhook API là bộ phận của gói CloudCRM Pro."
        )
        entities = self.extractor.extract_entities_from_text(sample_text)
        relations = self.extractor.extract_relations_from_text(sample_text, entities, chunk_id="test-chunk-1")

        found_rel_types = {r.relation_type for r in relations}
        self.assertIn(GraphRelationType.PART_OF, found_rel_types)
        self.assertIn(GraphRelationType.REQUIRES, found_rel_types)
        self.assertIn(GraphRelationType.GOVERNED_BY, found_rel_types)
        self.assertIn(GraphRelationType.SUPERSEDES, found_rel_types)
        self.assertIn(GraphRelationType.COMPATIBLE_WITH, found_rel_types)

    def test_ontology_extractor_strict_evidence_chunks_binding(self):
        """Verify 100% of persisted relations are bound to evidence_chunks (No dangling relations)."""
        chunk = GraphRAGChunk.objects.create(
            index_run=self.index_run,
            source_model='crm.product',
            source_id='101',
            source_revision='dummy_hash',
            chunk_index=0,
            text_content=(
                "Sản phẩm CloudCRM Pro.\n"
                "- Tính năng phân quyền RBAC.\n"
                "- Yêu cầu tối thiểu 5 User Seats.\n"
                "- Cam kết SLA 99.9% uptime."
            ),
            token_count=30,
            embedding=[0.0] * 768,
        )

        persisted_entities, persisted_relations = self.extractor.extract_and_persist(
            self.index_run,
            [chunk]
        )

        self.assertGreater(len(persisted_entities), 0)
        self.assertGreater(len(persisted_relations), 0)

        # Invariant Verification: Every single relation MUST have evidence_chunks >= 1
        for rel in persisted_relations:
            evidence_count = rel.evidence_chunks.count()
            self.assertGreaterEqual(
                evidence_count,
                1,
                f"Dangling relation detected: {rel} has 0 evidence chunks!"
            )
            self.assertIn(chunk, rel.evidence_chunks.all())


class MockEmbeddingProviderTestCase(TestCase):
    """Test suite for MockEmbeddingProvider."""

    def setUp(self):
        self.provider = MockEmbeddingProvider(dimensions=768)

    def test_mock_embedding_provider_dimensionality_and_l2_norm(self):
        """Verify vector has exact 768 dimensions and L2 norm ≈ 1.0 (tolerance < 0.001)."""
        texts = [
            "CloudCRM Pro sales and deal automation.",
            "Short string",
            "Chính sách bảo mật dữ liệu khách hàng theo tiêu chuẩn ISO 27001.",
            "",
        ]
        for t in texts:
            vec = self.provider.embed_text(t)
            self.assertEqual(len(vec), 768)
            sum_sq = sum(x * x for x in vec)
            l2_norm = math.sqrt(sum_sq)
            self.assertAlmostEqual(l2_norm, 1.0, places=3)

    def test_mock_embedding_provider_deterministic_and_no_nan_inf(self):
        """Verify deterministic repeatability and absence of NaN or Inf values."""
        input_text = "Deterministic vector generation test text."
        vec1 = self.provider.embed_text(input_text)
        vec2 = self.provider.embed_text(input_text)

        self.assertEqual(vec1, vec2)

        for val in vec1:
            self.assertFalse(math.isnan(val))
            self.assertFalse(math.isinf(val))

    def test_get_embedding_provider_factory(self):
        """Verify factory returns proper provider instance."""
        p_mock = get_embedding_provider('mock')
        self.assertIsInstance(p_mock, MockEmbeddingProvider)
        self.assertEqual(p_mock.dimensions, 768)


class StagingValidationGateTestCase(TestCase):
    """Test suite for StagingValidationGate 4-dimension validation checks."""

    def setUp(self):
        self.run = KnowledgeIndexRun.objects.create(
            scope='test_gate',
            slot=IndexSlot.GREEN,
            status=IndexRunStatus.BUILDING,
            dimensions=768,
        )
        self.embedder = MockEmbeddingProvider(dimensions=768)

    def _setup_valid_index(self):
        """Helper to create a fully compliant index run."""
        chunk = GraphRAGChunk.objects.create(
            index_run=self.run,
            source_model='crm.product',
            source_id='1',
            source_revision='rev1',
            chunk_index=0,
            text_content="Sản phẩm CloudCRM Pro với cam kết SLA 24/7 và chính sách chiết khấu.",
            token_count=15,
            embedding=self.embedder.embed_text("Sản phẩm CloudCRM Pro với cam kết SLA 24/7 và chính sách chiết khấu."),
            allowed_groups=[],
            is_public=True,
        )
        e_prod = GraphRAGEntity.objects.create(
            index_run=self.run,
            name="CloudCRM Pro",
            canonical_slug="cloudcrm-pro",
            entity_type=GraphEntityType.PRODUCT,
        )
        e_sla = GraphRAGEntity.objects.create(
            index_run=self.run,
            name="SLA 24/7",
            canonical_slug="sla-24-7",
            entity_type=GraphEntityType.SLA,
        )
        rel = GraphRAGRelation.objects.create(
            index_run=self.run,
            source_entity=e_prod,
            target_entity=e_sla,
            relation_type=GraphRelationType.GOVERNED_BY,
        )
        rel.evidence_chunks.add(chunk)
        return chunk, e_prod, e_sla, rel

    def test_staging_validation_gate_pass(self):
        """Verify complete pass on valid index with chunks, entities, bound relations, and normalized vectors."""
        self._setup_valid_index()

        evidence = StagingValidationGate.evaluate_run(str(self.run.id))
        self.assertEqual(evidence['overall_verdict'], 'PASS')
        self.assertTrue(evidence['eligible_for_cas_promotion'])

        self.run.refresh_from_db()
        self.assertEqual(self.run.status, IndexRunStatus.VALIDATING)
        self.assertEqual(self.run.validation_evidence['overall_verdict'], 'PASS')

    def test_staging_validation_gate_reject_dangling_relations(self):
        """Verify gate rejects index runs containing relations without evidence chunks."""
        _, _, _, rel = self._setup_valid_index()
        # Remove evidence chunk to simulate dangling relation
        rel.evidence_chunks.clear()

        evidence = StagingValidationGate.evaluate_run(str(self.run.id))
        self.assertEqual(evidence['overall_verdict'], 'FAIL')
        self.assertFalse(evidence['eligible_for_cas_promotion'])
        self.assertEqual(evidence['checks']['counts_verification']['dangling_relations_count'], 1)

        self.run.refresh_from_db()
        self.assertEqual(self.run.status, IndexRunStatus.FAILED)

    def test_staging_validation_gate_reject_vector_dimension_mismatch(self):
        """Verify gate rejects index runs with invalid vector dimensionality."""
        chunk, _, _, _ = self._setup_valid_index()
        # Set invalid 512-dimension vector
        chunk.embedding = [0.1] * 512
        chunk.save(update_fields=['embedding'])

        evidence = StagingValidationGate.evaluate_run(str(self.run.id))
        self.assertEqual(evidence['overall_verdict'], 'FAIL')
        self.assertFalse(evidence['checks']['vector_integrity']['passed'])

        self.run.refresh_from_db()
        self.assertEqual(self.run.status, IndexRunStatus.FAILED)

    def test_staging_validation_gate_reject_empty_index(self):
        """Verify gate rejects index runs with zero chunks or entities."""
        evidence = StagingValidationGate.evaluate_run(str(self.run.id))
        self.assertEqual(evidence['overall_verdict'], 'FAIL')
        self.assertFalse(evidence['eligible_for_cas_promotion'])

        self.run.refresh_from_db()
        self.assertEqual(self.run.status, IndexRunStatus.FAILED)


class CASPromotionServiceTransactionTestCase(TransactionTestCase):
    """TransactionTestCase suite for CAS atomic pointer swaps, concurrency conflicts, and rollbacks."""

    def setUp(self):
        self.scope = f"test_cas_{uuid.uuid4().hex[:6]}"
        self.run_v1 = KnowledgeIndexRun.objects.create(
            scope=self.scope,
            slot=IndexSlot.BLUE,
            status=IndexRunStatus.VALIDATING,
            dimensions=768,
        )
        self.run_v2 = KnowledgeIndexRun.objects.create(
            scope=self.scope,
            slot=IndexSlot.GREEN,
            status=IndexRunStatus.VALIDATING,
            dimensions=768,
        )

    def test_cas_promotion_service_bootstrap_and_progression(self):
        """Verify bootstrapping first pointer and advancing to subsequent runs atomically."""
        # 1. First promotion (Bootstrap)
        res1 = CASPromotionService.promote_run(
            index_run_id=str(self.run_v1.id),
            scope=self.scope,
        )
        self.assertTrue(res1['success'])
        self.assertEqual(res1['version'], 1)

        pointer = KnowledgeActivePointer.objects.get(scope=self.scope)
        self.assertEqual(pointer.active_run_id, self.run_v1.id)
        self.run_v1.refresh_from_db()
        self.assertEqual(self.run_v1.status, IndexRunStatus.ACTIVE)

        # 2. Second promotion using expected_version_token
        res2 = CASPromotionService.promote_run(
            index_run_id=str(self.run_v2.id),
            scope=self.scope,
            expected_version_token=pointer.version_token,
        )
        self.assertTrue(res2['success'])
        self.assertEqual(res2['version'], 2)

        pointer.refresh_from_db()
        self.assertEqual(pointer.active_run_id, self.run_v2.id)

        # Previous run transitioned to RETIRED
        self.run_v1.refresh_from_db()
        self.assertEqual(self.run_v1.status, IndexRunStatus.RETIRED)

        # Target run transitioned to ACTIVE
        self.run_v2.refresh_from_db()
        self.assertEqual(self.run_v2.status, IndexRunStatus.ACTIVE)

    def test_cas_promotion_service_concurrency_mismatch(self):
        """Verify CAS rejects promotion when version_token does not match expected token."""
        # Setup initial active pointer
        CASPromotionService.promote_run(
            index_run_id=str(self.run_v1.id),
            scope=self.scope,
        )

        # Attempt promotion with stale / incorrect token
        with self.assertRaises(VersionTokenMismatchError):
            CASPromotionService.promote_run(
                index_run_id=str(self.run_v2.id),
                scope=self.scope,
                expected_version_token="stale_or_wrong_uuid_token",
            )

    def test_cas_promotion_service_rejects_unvalidated_run(self):
        """Verify promotion is rejected if target run is not in VALIDATING status."""
        unvalidated_run = KnowledgeIndexRun.objects.create(
            scope=self.scope,
            slot=IndexSlot.GREEN,
            status=IndexRunStatus.BUILDING,
        )
        with self.assertRaises(StagingValidationNotPassedError):
            CASPromotionService.promote_run(
                index_run_id=str(unvalidated_run.id),
                scope=self.scope,
            )

    def test_cas_promotion_rollback_speed_and_status(self):
        """Verify sub-100ms rollback switches pointer and transitions superseded run to ROLLBACK."""
        # 1. Establish Run 1 as active
        CASPromotionService.promote_run(
            index_run_id=str(self.run_v1.id),
            scope=self.scope,
        )
        # 2. Promote Run 2 as active
        pointer = KnowledgeActivePointer.objects.get(scope=self.scope)
        CASPromotionService.promote_run(
            index_run_id=str(self.run_v2.id),
            scope=self.scope,
            expected_version_token=pointer.version_token,
        )

        # 3. Emergency Rollback back to Run 1
        rollback_res = CASPromotionService.rollback_pointer(
            scope=self.scope,
            target_run_id=str(self.run_v1.id),
        )

        self.assertTrue(rollback_res['success'])
        self.assertEqual(rollback_res['active_run_id'], str(self.run_v1.id))
        self.assertLess(rollback_res['latency_ms'], 100.0)

        # Target run is ACTIVE again
        self.run_v1.refresh_from_db()
        self.assertEqual(self.run_v1.status, IndexRunStatus.ACTIVE)

        # Superseded Run 2 is marked as ROLLBACK
        self.run_v2.refresh_from_db()
        self.assertEqual(self.run_v2.status, IndexRunStatus.ROLLBACK)


class ManagementCommandsTestCase(TestCase):
    """Test suite for CLI management commands."""

    def setUp(self):
        self.help_page = Page.objects.create(
            title="CRM Documentation Management Command",
            app_label="help",
            model="paragraph"
        )
        Paragraph.objects.create(
            document=self.help_page,
            title="Chính sách bảo mật CloudCRM",
            content="Sản phẩm CloudCRM Pro cam kết SLA 24/7 và áp dụng Chính sách bảo mật.",
            draft=False,
            verification_required=False,
        )
        Product.objects.create(
            name="CloudCRM Pro",
            description="Sản phẩm CloudCRM Pro với Tính năng phân quyền RBAC và yêu cầu tối thiểu 5 seats.",
            on_sale=True,
        )

    def test_build_validate_and_promote_commands_flow(self):
        """Verify end-to-end execution of build, validate, and promote CLI commands."""
        # 1. Build knowledge index
        run_id = call_command(
            'build_knowledge_index',
            scope='cli_test_scope',
            slot=IndexSlot.GREEN,
        )
        self.assertTrue(run_id)
        run = KnowledgeIndexRun.objects.get(id=run_id)
        self.assertEqual(run.status, IndexRunStatus.VALIDATING)
        self.assertGreater(run.chunks.count(), 0)

        # 2. Validate knowledge index
        verdict = call_command('validate_knowledge_index', run_id=str(run.id))
        self.assertEqual(verdict, 'PASS')

        # 3. Promote knowledge pointer
        new_token = call_command(
            'promote_knowledge_pointer',
            run_id=str(run.id),
            scope='cli_test_scope',
        )
        self.assertTrue(new_token)

        pointer = KnowledgeActivePointer.objects.get(scope='cli_test_scope')
        self.assertEqual(pointer.active_run_id, run.id)
        run.refresh_from_db()
        self.assertEqual(run.status, IndexRunStatus.ACTIVE)
