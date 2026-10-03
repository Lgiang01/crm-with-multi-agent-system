import uuid
from django.conf import settings
from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType
from django.db import models
from django.utils.translation import gettext_lazy as _

from .enums import RunStatus


class AgentRun(models.Model):
    """
    Control Plane model representing an autonomous AI execution lifecycle.
    Durable, server-owned source of truth for AI interactions.
    """
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
        verbose_name=_('Run ID')
    )
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='agent_runs',
        verbose_name=_('Actor'),
        help_text=_('Server-derived authenticated user responsible for this execution.')
    )
    department = models.ForeignKey(
        'auth.Group',
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='agent_runs',
        verbose_name=_('Department'),
        help_text=_('Server-derived department/group scope of the actor.')
    )
    target_content_type = models.ForeignKey(
        ContentType,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        verbose_name=_('Target Content Type')
    )
    target_object_id = models.CharField(
        max_length=255,
        null=True,
        blank=True,
        verbose_name=_('Target Object ID')
    )
    target = GenericForeignKey('target_content_type', 'target_object_id')
    target_revision = models.CharField(
        max_length=64,
        blank=True,
        default='',
        verbose_name=_('Target Revision'),
        help_text=_('Revision hash or token of target record when run initiated.')
    )
    idempotency_key_hash = models.CharField(
        max_length=64,
        db_index=True,
        verbose_name=_('Idempotency Key Hash'),
        help_text=_('SHA-256 hash of the idempotency key.')
    )
    context_hash = models.CharField(
        max_length=64,
        blank=True,
        default='',
        verbose_name=_('Context Hash'),
        help_text=_('SHA-256 hash of the sanitized context payload.')
    )
    status = models.CharField(
        max_length=30,
        choices=RunStatus.choices,
        default=RunStatus.RECEIVED,
        db_index=True,
        verbose_name=_('Status')
    )
    release = models.ForeignKey(
        'agent_runtime.AgentRelease',
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='runs',
        verbose_name=_('Agent Release')
    )
    source_channel = models.CharField(
        max_length=50,
        default='WEB_UI',
        verbose_name=_('Source Channel')
    )
    input_event_key = models.CharField(
        max_length=255,
        blank=True,
        default='',
        db_index=True,
        verbose_name=_('Input Event Key')
    )
    resolved_scope = models.JSONField(
        default=dict,
        blank=True,
        verbose_name=_('Resolved Scope')
    )
    token_budget = models.IntegerField(
        default=15000,
        verbose_name=_('Token Budget')
    )
    tokens_used = models.IntegerField(
        default=0,
        verbose_name=_('Tokens Used')
    )
    error_message = models.TextField(
        blank=True,
        default='',
        verbose_name=_('Error Message')
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        db_index=True,
        verbose_name=_('Created At')
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name=_('Updated At')
    )
    completed_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name=_('Completed At')
    )

    class Meta:
        verbose_name = _('Agent Run')
        verbose_name_plural = _('Agent Runs')
        ordering = ['-created_at']
        indexes = [
            models.Index(
                fields=['status', 'department', 'created_at'],
                name='idx_run_stat_dept_created'
            ),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=['actor', 'idempotency_key_hash'],
                name='uq_agent_run_actor_idempotency'
            ),
            models.CheckConstraint(
                condition=models.Q(status__in=RunStatus.values),
                name='chk_agent_run_status'
            ),
        ]

    def __str__(self):
        return f"AgentRun {self.id} ({self.status}) - {self.actor}"
