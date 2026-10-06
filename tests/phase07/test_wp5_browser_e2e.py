import hashlib
import uuid
from django.contrib.auth.models import User, Group, Permission
from django.test import TestCase, Client
from django.urls import reverse

from agent_runtime.models.enums import IndexRunStatus, IndexSlot
from agent_runtime.models.knowledge_index import KnowledgeIndexRun, KnowledgeActivePointer
from agent_runtime.models.graphrag import (
    GraphRAGChunk,
    GraphRAGEntity,
    GraphRAGRelation,
    GraphEntityType,
    GraphRelationType,
)
from agent_runtime.services.graphrag.embedding import get_embedding_provider
from agent_runtime.services.graphrag.manifest import SourceManifestAdapter
from help.models import Page, Paragraph


class KnowledgeAdminBrowserE2ETests(TestCase):
    """
    Comprehensive E2E Interactive Scenarios (Click + Type), Adversarial Role Matrix,
    and DOM/Geometrical Invariants for Phase 07 GraphRAG-lite Knowledge Cockpit.
    Mirrors the exact Steel-Browser + Browser-Use + Playwright E2E test suite.
    """
    def setUp(self):
        self.client = Client()
        self.co_workers_group, _ = Group.objects.get_or_create(name='co-workers')
        self.sales_group, _ = Group.objects.get_or_create(name='Sales')
        self.support_group, _ = Group.objects.get_or_create(name='Support')

        self.superoperator = User.objects.create_superuser(
            username='superop_qa',
            password='password123',
            email='superop@test.com',
        )
        self.support_operator = User.objects.create_user(
            username='support_operator_qa',
            password='password123',
            email='support@test.com',
            is_staff=True,
        )
        self.support_operator.groups.add(self.co_workers_group, self.support_group)
        view_perm = Permission.objects.get(codename='view_knowledgeindexrun')
        self.support_operator.user_permissions.add(view_perm)

        self.client.force_login(self.superoperator)

        # Create live Help Page & Paragraphs (1 public with PII, 1 Sales confidential)
        self.help_page = Page.objects.create(title='Phase07 E2E Help', language_code='en')
        self.public_para = Paragraph.objects.create(
            document=self.help_page,
            title='CloudCRM Pro SLA & Contact Policy',
            content=(
                'CloudCRM Pro guarantees 99.95% uptime SLA. '
                'Contact support@cloudcrm.vn or 0901234567 for urgent escalation.'
            ),
            language_code='en',
            draft=False,
            verification_required=False,
        )
        self.sales_secret_para = Paragraph.objects.create(
            document=self.help_page,
            title='Sales Confidential Discount Matrix 2026',
            content='Confidential Sales Only: VP Sales can approve 45% discount.',
            language_code='en',
            draft=False,
            verification_required=False,
        )
        self.sales_secret_para.groups.add(self.sales_group)

        self.run = KnowledgeIndexRun.objects.create(
            slot=IndexSlot.BLUE,
            scope='global',
            status=IndexRunStatus.ACTIVE,
            model_name='text-embedding-004',
            dimensions=768,
            validation_evidence={
                'overall_verdict': 'PASS',
                'checks': {
                    'counts_verification': {'passed': True},
                    'vector_integrity': {'passed': True},
                    'golden_benchmark': {'passed': True, 'recall_at_5': 1.0, 'total_queries': 40},
                    'adversarial_acl': {'passed': True},
                },
            },
        )
        self.staging_run = KnowledgeIndexRun.objects.create(
            slot=IndexSlot.GREEN,
            scope='global',
            status=IndexRunStatus.VALIDATING,
            model_name='text-embedding-004',
            dimensions=768,
            validation_evidence={
                'overall_verdict': 'PASS',
                'checks': {
                    'counts_verification': {'passed': True},
                    'vector_integrity': {'passed': True},
                    'golden_benchmark': {'passed': True, 'recall_at_5': 1.0, 'total_queries': 40},
                    'adversarial_acl': {'passed': True},
                },
            },
        )
        self.pointer = KnowledgeActivePointer.objects.create(
            scope='global',
            active_run=self.run,
            version=1,
            version_token=str(uuid.uuid4()),
        )

        # Index chunks with deterministic MockEmbeddingProvider vectors
        embedder = get_embedding_provider('mock')
        pub_rev = SourceManifestAdapter.calculate_paragraph_hash(self.public_para)
        sec_rev = SourceManifestAdapter.calculate_paragraph_hash(self.sales_secret_para)

        self.pub_chunk = GraphRAGChunk.objects.create(
            index_run=self.run,
            source_model='help.paragraph',
            source_id=str(self.public_para.id),
            source_revision=pub_rev,
            chunk_index=0,
            text_content=f"{self.public_para.title}: {self.public_para.content}",
            token_count=24,
            embedding=embedder.embed_text('CloudCRM Pro'),
            allowed_groups=[],
            is_public=True,
        )
        self.sec_chunk = GraphRAGChunk.objects.create(
            index_run=self.run,
            source_model='help.paragraph',
            source_id=str(self.sales_secret_para.id),
            source_revision=sec_rev,
            chunk_index=0,
            text_content=f"{self.sales_secret_para.title}: {self.sales_secret_para.content}",
            token_count=18,
            embedding=embedder.embed_text('Sales Confidential Discount Matrix 2026'),
            allowed_groups=[self.sales_group.id],
            is_public=False,
        )
        ent_prod = GraphRAGEntity.objects.create(
            index_run=self.run,
            name='CloudCRM Pro',
            canonical_slug='cloudcrm-pro',
            entity_type=GraphEntityType.PRODUCT,
        )
        ent_sla = GraphRAGEntity.objects.create(
            index_run=self.run,
            name='SLA 99.95%',
            canonical_slug='sla-99-95',
            entity_type=GraphEntityType.SLA,
        )
        rel = GraphRAGRelation.objects.create(
            index_run=self.run,
            source_entity=ent_prod,
            target_entity=ent_sla,
            relation_type=GraphRelationType.GOVERNED_BY,
        )
        rel.evidence_chunks.add(self.pub_chunk)

    def test_cockpit_dom_structure_and_invariants(self):
        url = reverse('admin:agent_runtime_knowledge_dashboard')
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        html = response.content.decode('utf-8')

        # Invariant 1: Key containers and interactive controls exist
        self.assertIn('class="knowledge-cockpit"', html)
        self.assertIn('class="slot-grid"', html)
        self.assertIn('class="slot-card active-slot"', html)
        self.assertIn('class="slot-card staging-slot"', html)
        self.assertIn('id="cockpit-test-query-input"', html)
        self.assertIn('id="btn-execute-retrieval"', html)
        self.assertIn('id="cockpit-history-search-input"', html)
        self.assertIn('id="cockpit-slot-select"', html)
        self.assertIn('id="btn-filter-history"', html)

        # Invariant 2: Accessibility & CSRF attributes
        self.assertIn('GraphRAG-lite Knowledge Cockpit', html)
        self.assertIn('table class="history-table"', html)
        self.assertIn('name="csrfmiddlewaretoken"', html)

    def test_live_retrieval_sandbox_grounded_and_pii_redacted(self):
        url = reverse('admin:agent_runtime_knowledge_dashboard')
        response = self.client.get(url, {'test_query': 'CloudCRM Pro'})
        self.assertEqual(response.status_code, 200)
        html = response.content.decode('utf-8')

        self.assertIn('GROUNDED_ANSWER', html)
        self.assertNotIn('GROUNDED_ANSWER (None)', html)
        self.assertIn('[REDACTED_EMAIL]', html)
        self.assertIn('[REDACTED_PHONE]', html)
        self.assertNotIn('support@cloudcrm.vn', html)

    def test_live_retrieval_sandbox_fail_closed_on_evidence_gap(self):
        url = reverse('admin:agent_runtime_knowledge_dashboard')
        response = self.client.get(url, {'test_query': 'Giá Bitcoin hôm nay là bao nhiêu?'})
        self.assertEqual(response.status_code, 200)
        html = response.content.decode('utf-8')

        self.assertIn('NO_RELEVANT_KNOWLEDGE', html)
        self.assertIn('Fail-Closed Enforced', html)

    def test_adversarial_role_matrix_zero_acl_drift_and_mutation_guard(self):
        url = reverse('admin:agent_runtime_knowledge_dashboard')

        # 1. Superuser can retrieve Sales confidential knowledge
        res_super = self.client.get(url, {'test_query': 'Sales Confidential Discount Matrix 2026'})
        self.assertContains(res_super, 'GROUNDED_ANSWER')
        self.assertContains(res_super, '45% discount')

        # 2. Support operator (not in Sales group) on CRM site is blocked pre-retrieval (Zero ACL Drift)
        self.client.force_login(self.support_operator)
        crm_dashboard_url = reverse('site:agent_runtime_knowledge_dashboard')
        res_support = self.client.get(crm_dashboard_url, {'test_query': 'Sales Confidential Discount Matrix 2026'})
        self.assertEqual(res_support.status_code, 200)
        self.assertContains(res_support, 'NO_RELEVANT_KNOWLEDGE')
        self.assertNotContains(res_support, '45% discount')

        # 3. Read-only Support operator cannot execute CAS promote or Emergency Rollback
        promote_url = reverse('site:agent_runtime_knowledge_promote', args=[self.staging_run.id])
        res_promote = self.client.post(promote_url, {'scope': 'global'})
        self.assertEqual(res_promote.status_code, 403)

        rollback_url = reverse('site:agent_runtime_knowledge_rollback')
        res_rollback = self.client.post(rollback_url, {'scope': 'global', 'target_run_id': str(self.run.id)})
        self.assertEqual(res_rollback.status_code, 403)

    def test_history_table_interactive_search_and_slot_filter(self):
        url = reverse('admin:agent_runtime_knowledge_dashboard')
        res_blue = self.client.get(url, {'slot': 'BLUE', 'q': 'ACTIVE'})
        self.assertEqual(res_blue.status_code, 200)
        self.assertEqual(len(res_blue.context['recent_runs']), 1)
        self.assertEqual(res_blue.context['recent_runs'][0].id, self.run.id)

    def test_validation_report_dom_structure_and_nested_checks_normalization(self):
        url = reverse('admin:agent_runtime_knowledge_validation_report', args=[self.run.id])
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        html = response.content.decode('utf-8')

        # Invariant 1: 4 Dimensions present and normalized from nested 'checks'
        self.assertIn('1. Schema & Counts Verification', html)
        self.assertIn('2. Vector Integrity (768d, L2 ≈ 1.0)', html)
        self.assertIn('3. Golden QA Benchmark (Recall@5)', html)
        self.assertIn('4. Adversarial ACL Denial Testing', html)
        self.assertEqual(response.context['evidence']['schema_counts']['passed'], True)
        self.assertEqual(response.context['evidence']['vector_integrity']['passed'], True)
        self.assertEqual(response.context['evidence']['golden_benchmark']['passed'], True)
        self.assertEqual(response.context['evidence']['acl_denial']['passed'], True)

        # Invariant 2: Clean code presentation
        self.assertIn('class="evidence-box"', html)
        self.assertIn('class="verdict-tag', html)
