import uuid
from django.db import models
from django.utils.translation import gettext_lazy as _

from .enums import IndexRunStatus, IndexSlot


class KnowledgeIndexRun(models.Model):
    """
    Lifecycle tracking for GraphRAG-lite knowledge index generations.
    Supports zero-downtime Blue/Green indexing and validation gating.
    """
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
        verbose_name=_('Index Run ID')
    )
    slot = models.CharField(
        max_length=10,
        choices=IndexSlot.choices,
        default=IndexSlot.BLUE,
        verbose_name=_('Slot')
    )
    model_name = models.CharField(
        max_length=100,
        default='text-embedding-004',
        verbose_name=_('Embedding Model Name')
    )
    dimensions = models.IntegerField(
        default=768,
        verbose_name=_('Dimensions')
    )
    scope = models.CharField(
        max_length=50,
        default='global',
        db_index=True,
        verbose_name=_('Scope')
    )
    distance_metric = models.CharField(
        max_length=20,
        default='cosine',
        verbose_name=_('Distance Metric')
    )
    status = models.CharField(
        max_length=30,
        choices=IndexRunStatus.choices,
        default=IndexRunStatus.BUILDING,
        db_index=True,
        verbose_name=_('Status')
    )
    manifest = models.JSONField(
        default=dict,
        blank=True,
        verbose_name=_('Source Manifest'),
        help_text=_('Metadata of indexed documents, source models, and revisions.')
    )
    validation_evidence = models.JSONField(
        default=dict,
        blank=True,
        verbose_name=_('Validation Evidence'),
        help_text=_('Benchmark evaluation and retrieval sanity check evidence.')
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        db_index=True,
        verbose_name=_('Created At')
    )
    completed_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name=_('Completed At')
    )

    class Meta:
        verbose_name = _('Knowledge Index Run')
        verbose_name_plural = _('Knowledge Index Runs')
        ordering = ['-created_at']
        constraints = [
            models.CheckConstraint(
                condition=models.Q(slot__in=IndexSlot.values),
                name='chk_knowledge_index_slot'
            ),
            models.CheckConstraint(
                condition=models.Q(status__in=IndexRunStatus.values),
                name='chk_knowledge_index_status'
            ),
        ]

    def __str__(self):
        return f"KnowledgeIndexRun {self.id} [{self.slot}] - {self.status}"


class KnowledgeActivePointer(models.Model):
    """
    Atomic pointer to the currently active KnowledgeIndexRun per retrieval scope.
    Uses version_token and version integer for Compare-And-Swap (CAS) locking.
    """
    scope = models.CharField(
        max_length=50,
        primary_key=True,
        verbose_name=_('Scope'),
        help_text=_('Partition scope for the active pointer, e.g. "global", "crm", or "knowledge".')
    )
    active_run = models.ForeignKey(
        KnowledgeIndexRun,
        on_delete=models.PROTECT,
        related_name='active_pointers',
        verbose_name=_('Active Index Run')
    )
    version_token = models.CharField(
        max_length=64,
        default=uuid.uuid4,
        verbose_name=_('Version Token'),
        help_text=_('Opaque version token used for optimistic concurrency / Compare-And-Swap (CAS) locking.')
    )
    version = models.IntegerField(
        default=1,
        verbose_name=_('Sequential Version')
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name=_('Updated At')
    )

    class Meta:
        verbose_name = _('Knowledge Active Pointer')
        verbose_name_plural = _('Knowledge Active Pointers')

    def __str__(self):
        return f"KnowledgeActivePointer [{self.scope}] -> {self.active_run_id} (v{self.version})"
