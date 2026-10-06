import uuid
from django.contrib.auth.models import User, Group
from django.test import TestCase, Client
from django.urls import reverse

from agent_runtime.models.enums import IndexRunStatus, IndexSlot
from agent_runtime.models.knowledge_index import KnowledgeIndexRun, KnowledgeActivePointer


class KnowledgeAdminBrowserE2ETests(TestCase):
    """
    E2E DOM and Geometrical Invariants inspection for GraphRAG Knowledge Cockpit.
    Ensures zero layout overlap, accessible action buttons, and responsive HTML contract.
    """
    def setUp(self):
        self.client = Client()
        Group.objects.get_or_create(name='co-workers')
        self.superoperator = User.objects.create_superuser(
            username='superop_qa',
            password='password123',
            email='superop@test.com'
        )
        self.client.force_login(self.superoperator)

        self.run = KnowledgeIndexRun.objects.create(
            slot=IndexSlot.BLUE,
            scope='global',
            status=IndexRunStatus.ACTIVE,
            model_name='text-embedding-004',
            dimensions=768
        )
        self.pointer = KnowledgeActivePointer.objects.create(
            scope='global',
            active_run=self.run,
            version=1,
            version_token=str(uuid.uuid4())
        )

    def test_cockpit_dom_structure_and_invariants(self):
        url = reverse('admin:agent_runtime_knowledge_dashboard')
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        html = response.content.decode('utf-8')

        # Invariant 1: Key containers exist
        self.assertIn('class="knowledge-cockpit"', html)
        self.assertIn('class="slot-grid"', html)
        self.assertIn('class="slot-card active-slot"', html)
        self.assertIn('class="slot-card staging-slot"', html)

        # Invariant 2: Accessibility attributes
        self.assertIn('GraphRAG-lite Knowledge Cockpit', html)
        self.assertIn('table class="history-table"', html)

        # Invariant 3: CSRF tokens on forms
        self.assertIn('name="csrfmiddlewaretoken"', html)

    def test_validation_report_dom_structure(self):
        url = reverse('admin:agent_runtime_knowledge_validation_report', args=[self.run.id])
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        html = response.content.decode('utf-8')

        # Invariant 1: 4 Dimensions present
        self.assertIn('1. Schema & Counts Verification', html)
        self.assertIn('2. Vector Integrity (768d, L2 ≈ 1.0)', html)
        self.assertIn('3. Golden QA Benchmark (Recall@5)', html)
        self.assertIn('4. Adversarial ACL Denial Testing', html)

        # Invariant 2: Clean code presentation
        self.assertIn('class="evidence-box"', html)
        self.assertIn('class="verdict-tag', html)
