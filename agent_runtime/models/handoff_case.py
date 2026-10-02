import uuid
from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

from .enums import HandoffStatus


class HandoffCase(models.Model):
    """
    Queue item representing an escalation from AI to a human operator or specialist.
    Blocks further automated external messaging until resolved.
    """
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
        verbose_name=_('Case ID')
    )
    run = models.OneToOneField(
        'agent_runtime.AgentRun',
        on_delete=models.CASCADE,
        related_name='handoff_case',
        verbose_name=_('Agent Run')
    )
    case_number = models.CharField(
        max_length=64,
        unique=True,
        db_index=True,
        verbose_name=_('Case Number'),
        help_text=_('Human-readable or ticket-aligned case tracking identifier.')
    )
    status = models.CharField(
        max_length=30,
        choices=HandoffStatus.choices,
        default=HandoffStatus.PENDING,
        db_index=True,
        verbose_name=_('Status')
    )
    reason_code = models.CharField(
        max_length=100,
        db_index=True,
        verbose_name=_('Reason Code'),
        help_text=_('Standardized reason code, e.g. POLICY_BLOCK, UNCERTAIN_EVIDENCE, USER_REQUEST.')
    )
    summary = models.TextField(
        blank=True,
        default='',
        verbose_name=_('Summary'),
        help_text=_('Summary of conversation and reason for escalation.')
    )
    assigned_agent = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='assigned_handoff_cases',
        verbose_name=_('Assigned Agent'),
        help_text=_('Human operator or specialist assigned to manage the handoff.')
    )
    channel = models.CharField(
        max_length=50,
        default='WEB_UI',
        verbose_name=_('Channel')
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        db_index=True,
        verbose_name=_('Created At')
    )
    resolved_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name=_('Resolved At')
    )

    class Meta:
        verbose_name = _('Handoff Case')
        verbose_name_plural = _('Handoff Cases')
        ordering = ['-created_at']
        constraints = [
            models.CheckConstraint(
                condition=models.Q(status__in=HandoffStatus.values),
                name='chk_handoff_case_status'
            ),
        ]

    def __str__(self):
        return f"HandoffCase {self.case_number} ({self.status}) - {self.reason_code}"
