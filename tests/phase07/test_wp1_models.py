"""
Tests for Phase 07 (GraphRAG-lite Foundation) Work Package 1 (WP1):
- Enums: GraphEntityType, GraphRelationType, IndexRunStatus.ROLLBACK
- KnowledgeIndexRun: scope, distance_metric, ROLLBACK status, constraints
- GraphRAGChunk: creation, fields, default values, vector serialization/deserialization
- GraphRAGEntity: creation, fields, unique_together constraint
- GraphRAGRelation: creation, fields, M2M evidence chunks, unique_together constraint
- Cascade deletion from KnowledgeIndexRun
- VectorCompatibleField dimensions validation and edge cases
- JSONField allowed_groups storage and querying
"""

import uuid
import numpy as np
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.test import TestCase, TransactionTestCase

from agent_runtime.models import (
    GraphEntityType,
    GraphRAGChunk,
    GraphRAGEntity,
    GraphRAGRelation,
    GraphRelationType,
    IndexRunStatus,
    IndexSlot,
    KnowledgeIndexRun,
    VectorCompatibleField,
)
from pgvector.django.vector import Vector


class GraphRAGEnumsTestCase(TestCase):
    """Test suite for GraphRAG-lite enums and status extensions."""

    def test_graph_entity_type_enum_members_and_values(self):
        """Verify all 5 required GraphEntityType taxonomy members and values."""
        expected_types = {
            'PRODUCT': 'PRODUCT',
            'POLICY': 'POLICY',
            'SLA': 'SLA',
            'REQUIREMENT': 'REQUIREMENT',
            'FEATURE': 'FEATURE',
        }
        for attr_name, expected_val in expected_types.items():
            self.assertTrue(hasattr(GraphEntityType, attr_name))
            self.assertEqual(getattr(GraphEntityType, attr_name).value, expected_val)

        choices_dict = dict(GraphEntityType.choices)
        self.assertEqual(len(choices_dict), 5)
        self.assertEqual(choices_dict['PRODUCT'], 'Product')
        self.assertEqual(choices_dict['POLICY'], 'Policy')
        self.assertEqual(choices_dict['SLA'], 'SLA')
        self.assertEqual(choices_dict['REQUIREMENT'], 'Requirement')
        self.assertEqual(choices_dict['FEATURE'], 'Feature')

    def test_graph_relation_type_enum_members_and_values(self):
        """Verify all 5 required GraphRelationType ontology members and values."""
        expected_relations = {
            'COMPATIBLE_WITH': 'COMPATIBLE_WITH',
            'REQUIRES': 'REQUIRES',
            'GOVERNED_BY': 'GOVERNED_BY',
            'SUPERSEDES': 'SUPERSEDES',
            'PART_OF': 'PART_OF',
        }
        for attr_name, expected_val in expected_relations.items():
            self.assertTrue(hasattr(GraphRelationType, attr_name))
            self.assertEqual(getattr(GraphRelationType, attr_name).value, expected_val)

        choices_dict = dict(GraphRelationType.choices)
        self.assertEqual(len(choices_dict), 5)
        self.assertEqual(choices_dict['COMPATIBLE_WITH'], 'Compatible With')
        self.assertEqual(choices_dict['REQUIRES'], 'Requires')
        self.assertEqual(choices_dict['GOVERNED_BY'], 'Governed By')
        self.assertEqual(choices_dict['SUPERSEDES'], 'Supersedes')
        self.assertEqual(choices_dict['PART_OF'], 'Part Of')

    def test_index_run_status_rollback_member(self):
        """Verify IndexRunStatus includes ROLLBACK lifecycle status."""
        self.assertTrue(hasattr(IndexRunStatus, 'ROLLBACK'))
        self.assertEqual(IndexRunStatus.ROLLBACK.value, 'ROLLBACK')
        self.assertEqual(IndexRunStatus.ROLLBACK.label, 'Rollback')
        self.assertIn('ROLLBACK', IndexRunStatus.values)


class KnowledgeIndexRunWP1TestCase(TestCase):
    """Test suite for updated KnowledgeIndexRun model fields and status."""

    def test_knowledge_index_run_defaults(self):
        """Verify default values of scope, distance_metric, and status on KnowledgeIndexRun."""
        run = KnowledgeIndexRun.objects.create()
        self.assertEqual(run.scope, 'global')
        self.assertEqual(run.distance_metric, 'cosine')
        self.assertEqual(run.slot, IndexSlot.BLUE)
        self.assertEqual(run.status, IndexRunStatus.BUILDING)
        self.assertEqual(run.dimensions, 768)

    def test_knowledge_index_run_with_rollback_status(self):
        """Verify KnowledgeIndexRun can be created with and transition to ROLLBACK status."""
        run = KnowledgeIndexRun.objects.create(status=IndexRunStatus.ROLLBACK)
        run.refresh_from_db()
        self.assertEqual(run.status, IndexRunStatus.ROLLBACK)

    def test_knowledge_index_run_custom_scope_and_distance_metric(self):
        """Verify custom scope and distance metric values persist correctly."""
        run = KnowledgeIndexRun.objects.create(
            scope='crm.catalog',
            distance_metric='inner_product',
            slot=IndexSlot.GREEN,
            status=IndexRunStatus.ACTIVE
        )
        run.refresh_from_db()
        self.assertEqual(run.scope, 'crm.catalog')
        self.assertEqual(run.distance_metric, 'inner_product')
        self.assertEqual(run.slot, IndexSlot.GREEN)
        self.assertEqual(run.status, IndexRunStatus.ACTIVE)


class GraphRAGChunkModelTestCase(TestCase):
    """Test suite for GraphRAGChunk model creation, defaults, vector handling, and ACL metadata."""

    def setUp(self):
        self.index_run = KnowledgeIndexRun.objects.create(
            slot=IndexSlot.BLUE,
            status=IndexRunStatus.BUILDING
        )

    def test_chunk_creation_and_defaults(self):
        """Verify GraphRAGChunk default values and field assignment."""
        chunk = GraphRAGChunk.objects.create(
            index_run=self.index_run,
            source_model='help.paragraph',
            source_id='101',
            source_revision='rev-sha256-abc123',
            text_content='CloudCRM Pro requires at least 10 user seats.'
        )
        self.assertIsInstance(chunk.id, uuid.UUID)
        self.assertEqual(chunk.chunk_index, 0)
        self.assertEqual(chunk.token_count, 0)
        self.assertFalse(chunk.is_public)
        self.assertFalse(chunk.is_draft)
        self.assertFalse(chunk.is_unverified)
        self.assertEqual(chunk.allowed_groups, [])
        self.assertIsNone(chunk.embedding)
        self.assertIsNotNone(chunk.created_at)

    def test_chunk_with_embedding_as_list(self):
        """Verify 768-dim vector list storage, retrieval, and deserialization."""
        vector_data = [0.01 * (i % 10) for i in range(768)]
        chunk = GraphRAGChunk.objects.create(
            index_run=self.index_run,
            source_model='crm.product',
            source_id='42',
            source_revision='rev-sha256-def456',
            chunk_index=1,
            text_content='Standard support includes 8x5 email ticketing.',
            token_count=12,
            embedding=vector_data
        )
        chunk.refresh_from_db()
        self.assertIsInstance(chunk.embedding, list)
        self.assertEqual(len(chunk.embedding), 768)
        self.assertAlmostEqual(chunk.embedding[0], vector_data[0], places=5)
        self.assertAlmostEqual(chunk.embedding[767], vector_data[767], places=5)

    def test_chunk_with_embedding_as_numpy_array(self):
        """Verify numpy array input to embedding field safely serializes and deserializes."""
        np_vector = np.linspace(-1.0, 1.0, 768, dtype=np.float32)
        chunk = GraphRAGChunk.objects.create(
            index_run=self.index_run,
            source_model='help.paragraph',
            source_id='202',
            source_revision='rev-sha256-np789',
            text_content='SLA Gold guarantees 99.95% uptime and 1h emergency response.',
            embedding=np_vector
        )
        chunk.refresh_from_db()
        self.assertIsInstance(chunk.embedding, list)
        self.assertEqual(len(chunk.embedding), 768)
        self.assertAlmostEqual(chunk.embedding[0], float(np_vector[0]), places=4)
        self.assertAlmostEqual(chunk.embedding[-1], float(np_vector[-1]), places=4)

    def test_chunk_vector_dimensions_validation_success(self):
        """Verify full_clean succeeds when embedding matches declared 768 dimensions."""
        valid_vec = [0.5] * 768
        chunk = GraphRAGChunk(
            index_run=self.index_run,
            source_model='crm.product',
            source_id='1',
            source_revision='rev-1',
            text_content='Test valid vector',
            embedding=valid_vec
        )
        # Should not raise
        chunk.full_clean()

    def test_chunk_vector_dimensions_validation_failure(self):
        """Verify full_clean rejects embeddings with mismatched dimension count."""
        invalid_vec = [0.5] * 128  # Wrong dimensions: 128 instead of 768
        chunk = GraphRAGChunk(
            index_run=self.index_run,
            source_model='crm.product',
            source_id='1',
            source_revision='rev-1',
            text_content='Test invalid vector',
            embedding=invalid_vec
        )
        with self.assertRaises(ValidationError) as ctx:
            chunk.full_clean()
        self.assertIn('embedding', ctx.exception.message_dict)
        self.assertIn('768', str(ctx.exception.message_dict['embedding']))

    def test_chunk_allowed_groups_json_query(self):
        """Verify allowed_groups JSONField storage and filtering."""
        c1 = GraphRAGChunk.objects.create(
            index_run=self.index_run,
            source_model='help.paragraph',
            source_id='1',
            source_revision='rev-1',
            text_content='Sales internal guide',
            allowed_groups=['dept_sales', 'group_managers'],
            is_public=False
        )
        c2 = GraphRAGChunk.objects.create(
            index_run=self.index_run,
            source_model='help.paragraph',
            source_id='2',
            source_revision='rev-2',
            text_content='Support internal guide',
            allowed_groups=['dept_support'],
            is_public=False
        )
        c3 = GraphRAGChunk.objects.create(
            index_run=self.index_run,
            source_model='help.paragraph',
            source_id='3',
            source_revision='rev-3',
            text_content='Public documentation',
            allowed_groups=[],
            is_public=True
        )

        # JSON exact / in filtering
        public_chunks = GraphRAGChunk.objects.filter(index_run=self.index_run, is_public=True)
        self.assertEqual(list(public_chunks), [c3])

        # Backend-compatible JSON querying (PostgreSQL contains vs SQLite exact/string lookup)
        from django.db import connection
        if connection.vendor == 'postgresql':
            sales_chunks = GraphRAGChunk.objects.filter(
                index_run=self.index_run,
                allowed_groups__contains=['dept_sales']
            )
        else:
            sales_chunks = GraphRAGChunk.objects.filter(
                index_run=self.index_run,
                allowed_groups=['dept_sales', 'group_managers']
            )
        self.assertEqual(list(sales_chunks), [c1])


class GraphRAGEntityAndRelationTestCase(TransactionTestCase):
    """Test suite for GraphRAGEntity, GraphRAGRelation, M2M bindings, and constraints."""

    def setUp(self):
        self.index_run = KnowledgeIndexRun.objects.create(
            slot=IndexSlot.BLUE,
            status=IndexRunStatus.BUILDING
        )

    def test_entity_creation_and_attributes(self):
        """Verify GraphRAGEntity creation and field persistence."""
        entity = GraphRAGEntity.objects.create(
            index_run=self.index_run,
            name='CloudCRM Pro',
            canonical_slug='cloudcrm-pro',
            entity_type=GraphEntityType.PRODUCT,
            description='Flagship CRM suite for mid-market.'
        )
        self.assertIsInstance(entity.id, uuid.UUID)
        self.assertEqual(entity.name, 'CloudCRM Pro')
        self.assertEqual(entity.canonical_slug, 'cloudcrm-pro')
        self.assertEqual(entity.entity_type, 'PRODUCT')
        self.assertIn('CloudCRM Pro', str(entity))

    def test_entity_unique_together_constraint(self):
        """Verify unique_together on ('index_run', 'canonical_slug', 'entity_type')."""
        GraphRAGEntity.objects.create(
            index_run=self.index_run,
            name='CloudCRM Pro',
            canonical_slug='cloudcrm-pro',
            entity_type=GraphEntityType.PRODUCT
        )

        # Duplicate (index_run, canonical_slug, entity_type) must raise IntegrityError
        with self.assertRaises(IntegrityError):
            GraphRAGEntity.objects.create(
                index_run=self.index_run,
                name='CloudCRM Pro Duplicate',
                canonical_slug='cloudcrm-pro',
                entity_type=GraphEntityType.PRODUCT
            )

        # Same slug with DIFFERENT entity_type must succeed
        ent_feature = GraphRAGEntity.objects.create(
            index_run=self.index_run,
            name='CloudCRM Pro Feature',
            canonical_slug='cloudcrm-pro',
            entity_type=GraphEntityType.FEATURE
        )
        self.assertIsNotNone(ent_feature.id)

        # Same slug and type in DIFFERENT index_run must succeed
        run2 = KnowledgeIndexRun.objects.create(slot=IndexSlot.GREEN)
        ent_run2 = GraphRAGEntity.objects.create(
            index_run=run2,
            name='CloudCRM Pro',
            canonical_slug='cloudcrm-pro',
            entity_type=GraphEntityType.PRODUCT
        )
        self.assertIsNotNone(ent_run2.id)

    def test_relation_creation_and_evidence_chunks_m2m(self):
        """Verify GraphRAGRelation creation and ManyToMany evidence_chunks binding."""
        prod = GraphRAGEntity.objects.create(
            index_run=self.index_run,
            name='CloudCRM Pro',
            canonical_slug='cloudcrm-pro',
            entity_type=GraphEntityType.PRODUCT
        )
        req = GraphRAGEntity.objects.create(
            index_run=self.index_run,
            name='10 Seats Minimum',
            canonical_slug='10-seats-min',
            entity_type=GraphEntityType.REQUIREMENT
        )

        chunk1 = GraphRAGChunk.objects.create(
            index_run=self.index_run,
            source_model='crm.product',
            source_id='1',
            source_revision='rev-p1',
            text_content='Grounding evidence paragraph 1.'
        )
        chunk2 = GraphRAGChunk.objects.create(
            index_run=self.index_run,
            source_model='help.paragraph',
            source_id='50',
            source_revision='rev-h50',
            text_content='Grounding evidence paragraph 2.'
        )

        relation = GraphRAGRelation.objects.create(
            index_run=self.index_run,
            source_entity=prod,
            target_entity=req,
            relation_type=GraphRelationType.REQUIRES,
            weight=1.5,
            confidence=0.98
        )
        relation.evidence_chunks.add(chunk1, chunk2)

        self.assertIsInstance(relation.id, uuid.UUID)
        self.assertEqual(relation.weight, 1.5)
        self.assertEqual(relation.confidence, 0.98)
        self.assertEqual(relation.evidence_chunks.count(), 2)
        self.assertIn(chunk1, relation.evidence_chunks.all())
        self.assertIn(chunk2, relation.evidence_chunks.all())

        # Test reverse relation from chunk
        self.assertEqual(chunk1.supported_relations.count(), 1)
        self.assertEqual(chunk1.supported_relations.first(), relation)

        # Test string representation
        self.assertIn('CloudCRM Pro', str(relation))
        self.assertIn('REQUIRES', str(relation))
        self.assertIn('10 Seats Minimum', str(relation))

    def test_relation_unique_together_constraint(self):
        """Verify unique_together on ('index_run', 'source_entity', 'target_entity', 'relation_type')."""
        ent1 = GraphRAGEntity.objects.create(
            index_run=self.index_run,
            name='CloudCRM Pro',
            canonical_slug='cloudcrm-pro',
            entity_type=GraphEntityType.PRODUCT
        )
        ent2 = GraphRAGEntity.objects.create(
            index_run=self.index_run,
            name='VoIP Module',
            canonical_slug='voip-module',
            entity_type=GraphEntityType.FEATURE
        )

        GraphRAGRelation.objects.create(
            index_run=self.index_run,
            source_entity=ent2,
            target_entity=ent1,
            relation_type=GraphRelationType.PART_OF
        )

        # Duplicate relation must raise IntegrityError
        with self.assertRaises(IntegrityError):
            GraphRAGRelation.objects.create(
                index_run=self.index_run,
                source_entity=ent2,
                target_entity=ent1,
                relation_type=GraphRelationType.PART_OF
            )

        # Different relation_type between same entities must succeed
        rel_diff_type = GraphRAGRelation.objects.create(
            index_run=self.index_run,
            source_entity=ent2,
            target_entity=ent1,
            relation_type=GraphRelationType.REQUIRES
        )
        self.assertIsNotNone(rel_diff_type.id)

    def test_cascade_deletion_from_knowledge_index_run(self):
        """Verify deleting KnowledgeIndexRun cascades to delete chunks, entities, and relations."""
        run = KnowledgeIndexRun.objects.create(slot=IndexSlot.BLUE)

        chunk = GraphRAGChunk.objects.create(
            index_run=run,
            source_model='crm.product',
            source_id='10',
            source_revision='rev-10',
            text_content='Cascade target chunk'
        )
        e1 = GraphRAGEntity.objects.create(
            index_run=run,
            name='Entity A',
            canonical_slug='entity-a',
            entity_type=GraphEntityType.PRODUCT
        )
        e2 = GraphRAGEntity.objects.create(
            index_run=run,
            name='Entity B',
            canonical_slug='entity-b',
            entity_type=GraphEntityType.POLICY
        )
        rel = GraphRAGRelation.objects.create(
            index_run=run,
            source_entity=e1,
            target_entity=e2,
            relation_type=GraphRelationType.GOVERNED_BY
        )
        rel.evidence_chunks.add(chunk)

        chunk_id = chunk.id
        e1_id = e1.id
        e2_id = e2.id
        rel_id = rel.id

        # Delete parent run
        run.delete()

        # All child objects must be removed
        self.assertFalse(GraphRAGChunk.objects.filter(id=chunk_id).exists())
        self.assertFalse(GraphRAGEntity.objects.filter(id=e1_id).exists())
        self.assertFalse(GraphRAGEntity.objects.filter(id=e2_id).exists())
        self.assertFalse(GraphRAGRelation.objects.filter(id=rel_id).exists())


class VectorCompatibleFieldDirectTestCase(TestCase):
    """Direct unit tests for VectorCompatibleField serialization and dimension validation."""

    def test_direct_clean_and_validation(self):
        """Verify field.clean performs type casting and dimension validation."""
        field = VectorCompatibleField(dimensions=768)

        # Valid list of floats
        cleaned = field.clean([0.1] * 768, None)
        self.assertIsInstance(cleaned, list)
        self.assertEqual(len(cleaned), 768)

        # Valid numpy array
        np_arr = np.zeros(768, dtype=np.float32)
        cleaned_np = field.clean(np_arr, None)
        self.assertIsInstance(cleaned_np, list)
        self.assertEqual(len(cleaned_np), 768)

        # Invalid dimensions raise ValidationError
        with self.assertRaises(ValidationError):
            field.clean([0.1] * 50, None)

        with self.assertRaises(ValidationError):
            field.clean(np.zeros(1024), None)

    def test_direct_to_python_and_prep_value(self):
        """Verify to_python and get_prep_value conversions across formats."""
        field = VectorCompatibleField(dimensions=3)

        # JSON / string bracket format
        val = field.to_python('[1.5, 2.5, 3.5]')
        self.assertEqual(val, [1.5, 2.5, 3.5])

        # None handling
        self.assertIsNone(field.to_python(None))
        self.assertIsNone(field.to_python(''))
        self.assertIsNone(field.get_prep_value(None))

        # Vector object handling
        vec = Vector([1.0, 2.0, 3.0])
        self.assertEqual(field.to_python(vec), [1.0, 2.0, 3.0])

        # Prep value conversion to string format
        prep = field.get_prep_value([1.0, 2.0, 3.0])
        self.assertEqual(prep, '[1.0,2.0,3.0]')

        prep_np = field.get_prep_value(np.array([1.0, 2.0, 3.0]))
        self.assertEqual(prep_np, '[1.0,2.0,3.0]')
