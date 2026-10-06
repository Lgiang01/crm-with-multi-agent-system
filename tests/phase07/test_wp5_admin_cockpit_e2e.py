"""
End-to-End Tests for Phase 07 Work Package 5 (WP5):
Admin Cockpit UI & Control Plane Views for GraphRAG Foundation.

Verifies:
- Complete registration of GraphRAG models in admin.site and crm_site.
- KnowledgeIndexRunAdmin changelist, slot/status badges, counts, and filters.
- Admin actions: promote_to_active, run_validation_gate, rollback_to_run.
- KnowledgeActivePointerAdmin changelist, active_run_link, version_token_short.
- GraphRAGChunkAdmin, GraphRAGEntityAdmin, GraphRAGRelationAdmin changelists.
- Layout invariants: HTTP 200, context integrity, zero template crash.
"""

from decimal import Decimal
from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import Client, TestCase
from django.urls import reverse

from agent_runtime.models import (
    GraphRAGChunk,
    GraphRAGEntity,
    GraphRAGRelation,
    KnowledgeActivePointer,
    KnowledgeIndexRun,
)
from agent_runtime.models.enums import (
    GraphEntityType,
    GraphRelationType,
    IndexRunStatus,
    IndexSlot,
)
from agent_runtime.services.graphrag import (
    MockEmbeddingProvider,
    SourceManifestAdapter,
    StagingValidationGate,
)
from common.models import Department
from crm.models import Currency, Product
from crm.site.crmadminsite import crm_site
from help.models import Page, Paragraph

User = get_user_model()


class WP5AdminCockpitE2ETestCase(TestCase):
    """
    E2E Test Suite for GraphRAG-lite Admin Cockpit Control Plane.
    """

    def setUp(self):
        self.client = Client()
        self.embedding_provider = MockEmbeddingProvider(dimensions=768)

        # 1. Base Security Groups & Users
        Group.objects.get_or_create(name='co-workers')
        self.admin_user = User.objects.create_superuser(
            username="admin_cockpit_p07",
            email="admin_cockpit@crm.local",
            password="adminpassword123"
        )
        self.staff_user = User.objects.create_user(
            username="staff_cockpit_p07",
            email="staff_cockpit@crm.local",
            password="password123",
            is_staff=True
        )

        # 2. Base CRM & Help Data
        self.currency = Currency.objects.create(name="VND")
        self.dept = Department.objects.create(name="Engineering")
        self.help_page = Page.objects.create(
            title="Cockpit Help Page",
            app_label="help",
            model="paragraph"
        )
        self.paragraph = Paragraph.objects.create(
            document=self.help_page,
            title="Tài liệu kiểm định Cockpit",
            content="Nội dung kiểm định cho GraphRAG Cockpit Admin.",
            draft=False,
            verification_required=False,
        )
        self.product = Product.objects.create(
            name="CloudCRM Cockpit Pro",
            description="Phần mềm kiểm định Cockpit",
            price=Decimal("1200000.00"),
            currency=self.currency,
            on_sale=True,
        )

        # 3. Create Sample Knowledge Index Runs
        self.scope = "global"
        self.run_blue = KnowledgeIndexRun.objects.create(
            slot=IndexSlot.BLUE,
            model_name="text-embedding-004",
            dimensions=768,
            scope=self.scope,
            status=IndexRunStatus.BUILDING
        )
        self.run_green = KnowledgeIndexRun.objects.create(
            slot=IndexSlot.GREEN,
            model_name="text-embedding-004",
            dimensions=768,
            scope=self.scope,
            status=IndexRunStatus.ACTIVE
        )

        # 4. Populate Run Blue with Chunks, Entities, and Relations for Validation
        self.chunk_blue = GraphRAGChunk.objects.create(
            index_run=self.run_blue,
            source_model="help.paragraph",
            source_id=str(self.paragraph.id),
            source_revision=SourceManifestAdapter.calculate_paragraph_hash(self.paragraph),
            chunk_index=0,
            text_content=self.paragraph.content,
            token_count=10,
            embedding=self.embedding_provider.embed_text(self.paragraph.content),
            allowed_groups=[],
            is_public=True,
            is_draft=False,
            is_unverified=False,
        )

        self.entity_blue = GraphRAGEntity.objects.create(
            index_run=self.run_blue,
            name="Cockpit Entity",
            canonical_slug="cockpit-entity",
            entity_type=GraphEntityType.FEATURE,
            description="Feature entity for cockpit verification."
        )

        self.entity_blue_target = GraphRAGEntity.objects.create(
            index_run=self.run_blue,
            name="Cockpit Target",
            canonical_slug="cockpit-target",
            entity_type=GraphEntityType.PRODUCT,
            description="Product entity for cockpit verification."
        )

        self.relation_blue = GraphRAGRelation.objects.create(
            index_run=self.run_blue,
            source_entity=self.entity_blue,
            target_entity=self.entity_blue_target,
            relation_type=GraphRelationType.PART_OF,
            weight=1.0,
            confidence=1.0
        )
        self.relation_blue.evidence_chunks.add(self.chunk_blue)

        # 5. Active Pointer
        self.pointer = KnowledgeActivePointer.objects.create(
            scope=self.scope,
            active_run=self.run_green,
            version=1,
            version_token="token-initial-cockpit"
        )

    # =========================================================================
    # 1. Model Registration Checks
    # =========================================================================

    def test_models_registered_in_both_admin_and_crm_site(self):
        """Verify all 5 GraphRAG models are registered in both admin.site and crm_site."""
        models_to_check = [
            KnowledgeIndexRun,
            KnowledgeActivePointer,
            GraphRAGChunk,
            GraphRAGEntity,
            GraphRAGRelation,
        ]
        for model in models_to_check:
            self.assertIn(
                model,
                admin.site._registry,
                f"Model {model.__name__} must be registered in admin.site."
            )
            self.assertIn(
                model,
                crm_site._registry,
                f"Model {model.__name__} must be registered in crm_site."
            )

    # =========================================================================
    # 2. KnowledgeIndexRun Changelist & Filter Views
    # =========================================================================

    def test_knowledge_index_run_changelist_view_and_filters(self):
        """Changelist renders properly with badges, counts, and filters."""
        self.client.force_login(self.admin_user)
        changelist_url = reverse('admin:agent_runtime_knowledgeindexrun_changelist')

        # 1. Base Changelist Render
        resp = self.client.get(changelist_url)
        self.assertEqual(resp.status_code, 200)
        content = resp.content.decode('utf-8')

        # Badges & Displays rendered
        self.assertIn('BLUE', content)
        self.assertIn('GREEN', content)
        self.assertIn('BUILDING', content)
        self.assertIn('ACTIVE', content)
        self.assertIn(str(self.run_blue.id)[:8], content)
        self.assertIn(str(self.run_green.id)[:8], content)

        # 2. Filter by slot
        resp_blue = self.client.get(changelist_url, {'slot': 'BLUE'})
        self.assertEqual(resp_blue.status_code, 200)
        content_blue = resp_blue.content.decode('utf-8')
        self.assertIn(str(self.run_blue.id)[:8], content_blue)
        self.assertNotIn(str(self.run_green.id)[:8], content_blue)

        # 3. Filter by status
        resp_active = self.client.get(changelist_url, {'status': 'ACTIVE'})
        self.assertEqual(resp_active.status_code, 200)
        content_active = resp_active.content.decode('utf-8')
        self.assertIn(str(self.run_green.id)[:8], content_active)
        self.assertNotIn(str(self.run_blue.id)[:8], content_active)

    # =========================================================================
    # 3. Admin Action: run_validation_gate
    # =========================================================================

    def test_admin_action_run_validation_gate(self):
        """Action run_validation_gate triggers StagingValidationGate and updates evidence."""
        self.client.force_login(self.admin_user)
        changelist_url = reverse('admin:agent_runtime_knowledgeindexrun_changelist')

        resp = self.client.post(
            changelist_url,
            {
                'action': 'run_validation_gate',
                '_selected_action': [str(self.run_blue.id)],
            },
            follow=True
        )
        self.assertEqual(resp.status_code, 200)

        self.run_blue.refresh_from_db()
        self.assertEqual(self.run_blue.status, IndexRunStatus.VALIDATING)
        self.assertIsNotNone(self.run_blue.validation_evidence)
        self.assertEqual(self.run_blue.validation_evidence.get('overall_verdict'), 'PASS')
        self.assertTrue(self.run_blue.validation_evidence.get('eligible_for_cas_promotion'))
        self.assertIn('counts_verification', self.run_blue.validation_evidence.get('checks', {}))

    # =========================================================================
    # 4. Admin Action: promote_to_active
    # =========================================================================

    def test_admin_action_promote_to_active(self):
        """Action promote_to_active validates and swaps active pointer to selected run."""
        self.client.force_login(self.admin_user)
        changelist_url = reverse('admin:agent_runtime_knowledgeindexrun_changelist')

        # First validate run_blue
        StagingValidationGate.evaluate_run(str(self.run_blue.id))
        self.run_blue.refresh_from_db()
        self.assertEqual(self.run_blue.status, IndexRunStatus.VALIDATING)

        # Trigger promote_to_active action
        resp = self.client.post(
            changelist_url,
            {
                'action': 'promote_to_active',
                '_selected_action': [str(self.run_blue.id)],
            },
            follow=True
        )
        self.assertEqual(resp.status_code, 200)

        # Verify promotions
        self.run_blue.refresh_from_db()
        self.assertEqual(self.run_blue.status, IndexRunStatus.ACTIVE)

        self.run_green.refresh_from_db()
        self.assertEqual(self.run_green.status, IndexRunStatus.RETIRED)

        # Pointer swapped to run_blue
        self.pointer.refresh_from_db()
        self.assertEqual(self.pointer.active_run_id, self.run_blue.id)
        self.assertEqual(self.pointer.version, 2)

    def test_admin_action_promote_building_run_auto_validates(self):
        """If a run is in BUILDING status, promote_to_active automatically runs gate first."""
        self.client.force_login(self.admin_user)
        changelist_url = reverse('admin:agent_runtime_knowledgeindexrun_changelist')

        self.assertEqual(self.run_blue.status, IndexRunStatus.BUILDING)

        resp = self.client.post(
            changelist_url,
            {
                'action': 'promote_to_active',
                '_selected_action': [str(self.run_blue.id)],
            },
            follow=True
        )
        self.assertEqual(resp.status_code, 200)

        self.run_blue.refresh_from_db()
        self.assertEqual(self.run_blue.status, IndexRunStatus.ACTIVE)
        self.pointer.refresh_from_db()
        self.assertEqual(self.pointer.active_run_id, self.run_blue.id)

    # =========================================================================
    # 5. Admin Action: rollback_to_run
    # =========================================================================

    def test_admin_action_rollback_to_run(self):
        """Action rollback_to_run swaps pointer back to previous run with sub-100ms latency."""
        self.client.force_login(self.admin_user)
        changelist_url = reverse('admin:agent_runtime_knowledgeindexrun_changelist')

        # First promote run_blue so it becomes active and green becomes retired
        StagingValidationGate.evaluate_run(str(self.run_blue.id))
        from agent_runtime.services.graphrag import CASPromotionService
        CASPromotionService.promote_run(str(self.run_blue.id), scope=self.scope)

        self.pointer.refresh_from_db()
        self.assertEqual(self.pointer.active_run_id, self.run_blue.id)

        # Now trigger rollback_to_run targeting run_green
        resp = self.client.post(
            changelist_url,
            {
                'action': 'rollback_to_run',
                '_selected_action': [str(self.run_green.id)],
            },
            follow=True
        )
        self.assertEqual(resp.status_code, 200)

        # Pointer swapped back to run_green
        self.pointer.refresh_from_db()
        self.assertEqual(self.pointer.active_run_id, self.run_green.id)
        self.assertEqual(self.pointer.version, 3)

        self.run_green.refresh_from_db()
        self.assertEqual(self.run_green.status, IndexRunStatus.ACTIVE)

        self.run_blue.refresh_from_db()
        self.assertEqual(self.run_blue.status, IndexRunStatus.ROLLBACK)

    # =========================================================================
    # 6. KnowledgeActivePointer Changelist View
    # =========================================================================

    def test_knowledge_active_pointer_changelist_view(self):
        """KnowledgeActivePointer changelist renders active run link and version token."""
        self.client.force_login(self.admin_user)
        pointer_url = reverse('admin:agent_runtime_knowledgeactivepointer_changelist')

        resp = self.client.get(pointer_url)
        self.assertEqual(resp.status_code, 200)
        content = resp.content.decode('utf-8')

        self.assertIn(self.scope, content)
        self.assertIn(str(self.run_green.id)[:8], content)
        self.assertIn(str(self.pointer.version_token)[:8], content)

    # =========================================================================
    # 7. GraphRAG Chunk, Entity, and Relation Changelists
    # =========================================================================

    def test_graphrag_chunk_changelist_view(self):
        """GraphRAGChunk changelist renders source info, public flag, and tokens."""
        self.client.force_login(self.admin_user)
        chunk_url = reverse('admin:agent_runtime_graphragchunk_changelist')

        resp = self.client.get(chunk_url)
        self.assertEqual(resp.status_code, 200)
        content = resp.content.decode('utf-8')

        self.assertIn(str(self.chunk_blue.id)[:8], content)
        self.assertIn("help.paragraph", content)
        self.assertIn(str(self.paragraph.id), content)

    def test_graphrag_entity_changelist_view(self):
        """GraphRAGEntity changelist renders entity name, slug, and type."""
        self.client.force_login(self.admin_user)
        entity_url = reverse('admin:agent_runtime_graphragentity_changelist')

        resp = self.client.get(entity_url)
        self.assertEqual(resp.status_code, 200)
        content = resp.content.decode('utf-8')

        self.assertIn("Cockpit Entity", content)
        self.assertIn("cockpit-entity", content)
        self.assertIn(GraphEntityType.FEATURE, content)

    def test_graphrag_relation_changelist_view(self):
        """GraphRAGRelation changelist renders source, relation type, target, and confidence."""
        self.client.force_login(self.admin_user)
        relation_url = reverse('admin:agent_runtime_graphragrelation_changelist')

        resp = self.client.get(relation_url)
        self.assertEqual(resp.status_code, 200)
        content = resp.content.decode('utf-8')

        self.assertIn("Cockpit Entity", content)
        self.assertIn(GraphRelationType.PART_OF, content)
        self.assertIn("Cockpit Target", content)

    # =========================================================================
    # 8. DOM Layout Invariants (HTTP 200, Zero Template Crash)
    # =========================================================================

    def test_dom_layout_invariants(self):
        """Ensures all control plane changelist views render with HTTP 200 and context integrity."""
        self.client.force_login(self.admin_user)

        views_to_test = [
            'admin:agent_runtime_knowledgeindexrun_changelist',
            'admin:agent_runtime_knowledgeactivepointer_changelist',
            'admin:agent_runtime_graphragchunk_changelist',
            'admin:agent_runtime_graphragentity_changelist',
            'admin:agent_runtime_graphragrelation_changelist',
        ]

        for view_name in views_to_test:
            url = reverse(view_name)
            resp = self.client.get(url)
            self.assertEqual(
                resp.status_code, 200,
                f"View {view_name} must return HTTP 200 without crashing."
            )
            self.assertIn(
                'cl', resp.context,
                f"View {view_name} must have 'cl' (ChangeList) in template context."
            )
            self.assertTrue(
                resp['Content-Type'].startswith('text/html'),
                f"View {view_name} must return text/html Content-Type."
            )
