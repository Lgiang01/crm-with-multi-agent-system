import uuid
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from .enums import OutboxStatus


class OutboxEvent(models.Model):
    """
    Transactional Outbox pattern event record.
    Committed atomically in the same database transaction as domain mutations.
    """
    event_id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
        verbose_name=_('Event ID')
    )
    business_key = models.CharField(
        max_length=255,
        db_index=True,
        verbose_name=_('Business Key'),
        help_text=_('Correlation key tying event to business entity or run.')
    )
    event_type = models.CharField(
        max_length=100,
        db_index=True,
        verbose_name=_('Event Type'),
        help_text=_('Canonical event type, e.g. agent_run.created, proposal.approved.')
    )
    schema_version = models.CharField(
        max_length=20,
        default='1.0.0',
        verbose_name=_('Schema Version')
    )
    producer = models.CharField(
        max_length=100,
        default='django_control_plane',
        verbose_name=_('Producer')
    )
    payload = models.JSONField(
        default=dict,
        verbose_name=_('Payload')
    )
    payload_hash = models.CharField(
        max_length=64,
        blank=True,
        default='',
        verbose_name=_('Payload Hash')
    )
    redaction_class = models.CharField(
        max_length=50,
        default='STRICT_PII',
        verbose_name=_('Redaction Class'),
        help_text=_('Classification determining PII redaction policy.')
    )
    status = models.CharField(
        max_length=30,
        choices=OutboxStatus.choices,
        default=OutboxStatus.PENDING,
        db_index=True,
        verbose_name=_('Status')
    )
    lease_token = models.CharField(
        max_length=64,
        null=True,
        blank=True,
        db_index=True,
        verbose_name=_('Lease Token'),
        help_text=_('Worker lease token for safe concurrent dispatch.')
    )
    lease_expires_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name=_('Lease Expires At')
    )
    retry_count = models.IntegerField(
        default=0,
        verbose_name=_('Retry Count')
    )
    available_at = models.DateTimeField(
        default=timezone.now,
        db_index=True,
        verbose_name=_('Available At'),
        help_text=_('Timestamp when event is eligible for dispatch / backoff retry.')
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        db_index=True,
        verbose_name=_('Created At')
    )
    processed_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name=_('Processed At')
    )
    error_log = models.TextField(
        blank=True,
        default='',
        verbose_name=_('Error Log')
    )

    class Meta:
        verbose_name = _('Outbox Event')
        verbose_name_plural = _('Outbox Events')
        ordering = ['available_at', 'created_at']
        constraints = [
            models.CheckConstraint(
                condition=models.Q(status__in=OutboxStatus.values),
                name='chk_outbox_event_status'
            ),
        ]

    def __str__(self):
        return f"OutboxEvent {self.event_id}: {self.event_type} ({self.status})"
