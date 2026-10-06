import uuid
from django.contrib.auth.models import User, Group
from django.test import TestCase, Client
from django.urls import reverse

from agent_runtime.models.enums import IndexRunStatus, IndexSlot
from agent_runtime.models.knowledge_index import KnowledgeIndexRun, KnowledgeActivePointer
from agent_runtime.models.graphrag import GraphRAGChunk, GraphRAGEntity, GraphRAGRelation, GraphEntityType, GraphRelationType


class KnowledgeAdminCockpitUITests(TestCase):
    def setUp(self):
        self.client = Client()
        Group.objects.get_or_create(name='co-workers')
        self.admin_user = User.objects.create_superuser(
            username='admin_cockpit',
            password='password123',
            email='admin@test.com'
        )
        self.client.force_login(self.admin_user)

        # 1. Create Active Run
        self.active_run = KnowledgeIndexRun.objects.create(
            slot=IndexSlot.GREEN,
            scope='global',
            status=IndexRunStatus.ACTIVE,
            model_name='text-embedding-004',
            dimensions=768,
            validation_evidence={'overall_verdict': 'PASS'}
        )
        self.active_pointer = KnowledgeActivePointer.objects.create(
            scope='global',
            active_run=self.active_run,
            version=1,
            version_token=str(uuid.uuid4())
        )

        # 2. Create Staging Run
        self.staging_run = KnowledgeIndexRun.objects.create(
            slot=IndexSlot.BLUE,
            scope='global',
            status=IndexRunStatus.VALIDATING,
            model_name='text-embedding-004',
            dimensions=768,
            validation_evidence={
                'overall_verdict': 'PASS',
                'schema_counts': {'passed': True},
                'vector_integrity': {'passed': True},
                'golden_benchmark': {'passed': True, 'recall_score': '100.0%'},
                'acl_denial': {'passed': True},
            }
        )

        # Create sample chunks, entities, relations for runs
        for run in [self.active_run, self.staging_run]:
            chunk = GraphRAGChunk.objects.create(
                index_run=run,
                source_model='help.paragraph',
                source_id='101',
                source_revision='rev-1',
                text_content='CloudCRM Pro overview',
                token_count=10,
                is_public=True
            )
            entity = GraphRAGEntity.objects.create(
                index_run=run,
                name='CloudCRM Pro',
                canonical_slug='cloudcrm-pro',
                entity_type=GraphEntityType.PRODUCT
            )
            rel = GraphRAGRelation.objects.create(
                index_run=run,
                source_entity=entity,
                target_entity=entity,
                relation_type=GraphRelationType.COMPATIBLE_WITH
            )
            rel.evidence_chunks.add(chunk)

    def test_dashboard_view_renders_successfully(self):
        url = reverse('admin:agent_runtime_knowledge_dashboard')
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'admin/knowledge/dashboard.html')
        self.assertContains(response, 'GraphRAG-lite Knowledge Cockpit')
        self.assertContains(response, 'ACTIVE SLOT')
        self.assertContains(response, 'STAGING CANDIDATE SLOT')
        self.assertContains(response, str(self.active_run.id))
        self.assertContains(response, str(self.staging_run.id))

    def test_validation_report_view_renders_successfully(self):
        url = reverse('admin:agent_runtime_knowledge_validation_report', args=[self.staging_run.id])
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'admin/knowledge/validation_report.html')
        self.assertContains(response, 'Staging Validation Gate Report')
        self.assertContains(response, str(self.staging_run.id))
        self.assertContains(response, 'Schema & Counts Verification')
        self.assertContains(response, 'Vector Integrity (768d, L2 ≈ 1.0)')

    def test_promote_view_executes_cas_promotion(self):
        url = reverse('admin:agent_runtime_knowledge_promote', args=[self.staging_run.id])
        response = self.client.post(url, {
            'scope': 'global',
            'expected_version_token': self.active_pointer.version_token
        })
        self.assertEqual(response.status_code, 302)
        self.active_pointer.refresh_from_db()
        self.assertEqual(self.active_pointer.active_run_id, self.staging_run.id)
        self.assertEqual(self.active_pointer.version, 2)

    def test_rollback_view_executes_emergency_rollback(self):
        # First promote staging to active
        promote_url = reverse('admin:agent_runtime_knowledge_promote', args=[self.staging_run.id])
        self.client.post(promote_url, {
            'scope': 'global',
            'expected_version_token': self.active_pointer.version_token
        })
        self.active_pointer.refresh_from_db()
        self.assertEqual(self.active_pointer.active_run_id, self.staging_run.id)

        # Now trigger rollback to the old active_run
        rollback_url = reverse('admin:agent_runtime_knowledge_rollback')
        response = self.client.post(rollback_url, {
            'scope': 'global',
            'target_run_id': str(self.active_run.id)
        })
        self.assertEqual(response.status_code, 302)
        self.active_pointer.refresh_from_db()
        self.assertEqual(self.active_pointer.active_run_id, self.active_run.id)

    def test_non_staff_forbidden_from_dashboard(self):
        non_staff = User.objects.create_user(username='regular_user', password='password123')
        self.client.force_login(non_staff)
        url = reverse('admin:agent_runtime_knowledge_dashboard')
        response = self.client.get(url)
        # Should redirect to admin login
        self.assertEqual(response.status_code, 302)
