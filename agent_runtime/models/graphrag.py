import json
import uuid
from typing import Any, List, Optional

from django.core.exceptions import ValidationError
from django.db import models
from django.utils.translation import gettext_lazy as _
from pgvector.django import VectorField
from pgvector.django.vector import Vector

from .enums import GraphEntityType, GraphRelationType
from .knowledge_index import KnowledgeIndexRun


class VectorCompatibleField(VectorField):
    """
    Enhanced VectorField compatible with pgvector (PostgreSQL) and SQLite fallback.
    Safely serializes/deserializes Python lists, numpy arrays, and JSON/text representations.
    Validates vector dimensions when dimension validation is performed.
    """
    description = _('Compatible Vector Field')

    def db_type(self, connection: Any) -> str:
        if connection.vendor == 'postgresql':
            if self.dimensions is None:
                return 'vector'
            return 'vector(%d)' % self.dimensions
        return 'text'

    def to_python(self, value: Any) -> Optional[List[float]]:
        if value is None:
            return None
        if isinstance(value, list):
            return [float(x) for x in value]
        if hasattr(value, 'tolist') and callable(value.tolist):
            return [float(x) for x in value.tolist()]
        if isinstance(value, (tuple, set)):
            return [float(x) for x in value]
        if isinstance(value, Vector):
            return value.to_list()
        if isinstance(value, str):
            s = value.strip()
            if not s:
                return None
            if s.startswith('[') and s.endswith(']'):
                try:
                    parsed = json.loads(s)
                    if isinstance(parsed, list):
                        return [float(x) for x in parsed]
                except Exception:
                    pass
                elements = [x.strip() for x in s[1:-1].split(',') if x.strip()]
                return [float(x) for x in elements]
            return Vector._from_db(value)
        return Vector._from_db(value)

    def from_db_value(self, value: Any, expression: Any, connection: Any) -> Optional[List[float]]:
        return self.to_python(value)

    def get_prep_value(self, value: Any) -> Optional[str]:
        if value is None:
            return None
        if hasattr(value, 'tolist') and callable(value.tolist):
            value = value.tolist()
        if isinstance(value, (list, tuple)):
            return f'[{",".join(str(float(v)) for v in value)}]'
        if isinstance(value, Vector):
            return value.to_text()
        return Vector._to_db(value)

    def validate(self, value: Any, model_instance: Any) -> None:
        super().validate(value, model_instance)
        if value is not None and self.dimensions is not None:
            length = len(value) if hasattr(value, '__len__') else None
            if length is not None and length != self.dimensions:
                raise ValidationError(
                    _(f'Expected vector of {self.dimensions} dimensions, got {length}.'),
                    code='invalid_dimensions'
                )


class GraphRAGChunk(models.Model):
    """
    Atomic text chunk unit partitioned from help.Paragraph or crm.Product.
    Acts as the grounding evidence for entities and relations in GraphRAG-lite.
    """
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
        verbose_name=_('Chunk ID')
    )
    index_run = models.ForeignKey(
        KnowledgeIndexRun,
        on_delete=models.CASCADE,
        related_name='chunks',
        verbose_name=_('Knowledge Index Run')
    )
    source_model = models.CharField(
        max_length=100,
        verbose_name=_('Source Model')
    )
    source_id = models.CharField(
        max_length=64,
        verbose_name=_('Source ID')
    )
    source_revision = models.CharField(
        max_length=64,
        db_index=True,
        verbose_name=_('Source Revision')
    )
    chunk_index = models.PositiveIntegerField(
        default=0,
        verbose_name=_('Chunk Index')
    )
    text_content = models.TextField(
        verbose_name=_('Text Content')
    )
    token_count = models.PositiveIntegerField(
        default=0,
        verbose_name=_('Token Count')
    )
    embedding = VectorCompatibleField(
        dimensions=768,
        null=True,
        blank=True,
        verbose_name=_('Embedding')
    )
    allowed_groups = models.JSONField(
        default=list,
        blank=True,
        verbose_name=_('Allowed Groups'),
        help_text=_('List of group IDs allowed to access this chunk.')
    )
    is_public = models.BooleanField(
        default=False,
        verbose_name=_('Is Public')
    )
    is_draft = models.BooleanField(
        default=False,
        verbose_name=_('Is Draft')
    )
    is_unverified = models.BooleanField(
        default=False,
        verbose_name=_('Is Unverified')
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        db_index=True,
        verbose_name=_('Created At')
    )

    class Meta:
        verbose_name = _('GraphRAG Chunk')
        verbose_name_plural = _('GraphRAG Chunks')
        ordering = ['chunk_index']
        indexes = [
            models.Index(
                fields=['index_run', 'source_model', 'source_id'],
                name='idx_chunk_run_src_model_id',
            ),
            models.Index(
                fields=['source_revision'],
                name='idx_chunk_source_revision',
            ),
            models.Index(
                fields=['index_run', 'is_public'],
                name='idx_chunk_run_is_public',
            ),
        ]

    def __str__(self):
        return f"GraphRAGChunk {self.id} ({self.source_model}:{self.source_id}#{self.chunk_index})"


class GraphRAGEntity(models.Model):
    """
    Extracted knowledge domain entity (Product, Policy, SLA, Requirement, Feature).
    Bound strictly to a KnowledgeIndexRun and identified by canonical slug and type.
    """
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
        verbose_name=_('Entity ID')
    )
    index_run = models.ForeignKey(
        KnowledgeIndexRun,
        on_delete=models.CASCADE,
        related_name='entities',
        verbose_name=_('Knowledge Index Run')
    )
    name = models.CharField(
        max_length=255,
        verbose_name=_('Name')
    )
    canonical_slug = models.SlugField(
        max_length=255,
        verbose_name=_('Canonical Slug')
    )
    entity_type = models.CharField(
        max_length=32,
        choices=GraphEntityType.choices,
        verbose_name=_('Entity Type')
    )
    description = models.TextField(
        blank=True,
        default='',
        verbose_name=_('Description')
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name=_('Created At')
    )

    class Meta:
        verbose_name = _('GraphRAG Entity')
        verbose_name_plural = _('GraphRAG Entities')
        ordering = ['name']
        unique_together = [('index_run', 'canonical_slug', 'entity_type')]
        indexes = [
            models.Index(fields=['index_run', 'entity_type'], name='idx_entity_run_type'),
        ]

    def __str__(self):
        return f"GraphRAGEntity {self.name} [{self.entity_type}] ({self.canonical_slug})"


class GraphRAGRelation(models.Model):
    """
    Directed relation edge between two GraphRAG entities.
    Must be bound to supporting evidence chunks for auditability and grounding.
    """
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
        verbose_name=_('Relation ID')
    )
    index_run = models.ForeignKey(
        KnowledgeIndexRun,
        on_delete=models.CASCADE,
        related_name='relations',
        verbose_name=_('Knowledge Index Run')
    )
    source_entity = models.ForeignKey(
        GraphRAGEntity,
        on_delete=models.CASCADE,
        related_name='outgoing_relations',
        verbose_name=_('Source Entity')
    )
    target_entity = models.ForeignKey(
        GraphRAGEntity,
        on_delete=models.CASCADE,
        related_name='incoming_relations',
        verbose_name=_('Target Entity')
    )
    relation_type = models.CharField(
        max_length=32,
        choices=GraphRelationType.choices,
        verbose_name=_('Relation Type')
    )
    weight = models.FloatField(
        default=1.0,
        verbose_name=_('Weight')
    )
    confidence = models.FloatField(
        default=1.0,
        verbose_name=_('Confidence')
    )
    evidence_chunks = models.ManyToManyField(
        GraphRAGChunk,
        related_name='supported_relations',
        blank=True,
        verbose_name=_('Evidence Chunks')
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name=_('Created At')
    )

    class Meta:
        verbose_name = _('GraphRAG Relation')
        verbose_name_plural = _('GraphRAG Relations')
        ordering = ['-weight']
        unique_together = [('index_run', 'source_entity', 'target_entity', 'relation_type')]
        indexes = [
            models.Index(fields=['index_run', 'relation_type'], name='idx_relation_run_type'),
        ]

    def __str__(self):
        return f"GraphRAGRelation {self.source_entity.name} -> {self.relation_type} -> {self.target_entity.name}"
