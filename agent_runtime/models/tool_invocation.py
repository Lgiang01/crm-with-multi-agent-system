import uuid
from django.db import models
from django.utils.translation import gettext_lazy as _

from .enums import LedgerStatus


class ToolInvocation(models.Model):
    """
    Execution Ledger entry representing an atomic attempt to invoke a domain command.
    Guarantees idempotency and prevents double-execution.
    """
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
        verbose_name=_('Invocation ID')
    )
    run = models.ForeignKey(
        'agent_runtime.AgentRun',
        on_delete=models.CASCADE,
        related_name='tool_invocations',
        verbose_name=_('Agent Run')
    )
    proposal = models.OneToOneField(
        'agent_runtime.ActionProposal',
        on_delete=models.PROTECT,
        related_name='tool_invocation',
        verbose_name=_('Action Proposal')
    )
    tool_call_id = models.CharField(
        max_length=255,
        verbose_name=_('Tool Call ID'),
        help_text=_('Copied from proposal to enforce idempotency constraint.')
    )
    claim_token = models.CharField(
        max_length=64,
        blank=True,
        default='',
        db_index=True,
        verbose_name=_('Claim Token'),
        help_text=_('Unique token securing row-level execution lease.')
    )
    claim_expires_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name=_('Claim Expires At')
    )
    command_name = models.CharField(
        max_length=100,
        db_index=True,
        verbose_name=_('Command Name'),
        help_text=_('Underlying domain service command, e.g. convert_request.')
    )
    status = models.CharField(
        max_length=30,
        choices=LedgerStatus.choices,
        default=LedgerStatus.CLAIMED,
        db_index=True,
        verbose_name=_('Ledger Status')
    )
    result_payload_hash = models.CharField(
        max_length=64,
        blank=True,
        default='',
        verbose_name=_('Result Payload Hash'),
        help_text=_('SHA-256 hash of canonical domain service result payload.')
    )
    result_payload = models.JSONField(
        default=dict,
        blank=True,
        verbose_name=_('Result Payload')
    )
    error_message = models.TextField(
        blank=True,
        default='',
        verbose_name=_('Error Message')
    )
    outbox_event = models.ForeignKey(
        'agent_runtime.OutboxEvent',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='tool_invocations',
        verbose_name=_('Outbox Event')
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
        verbose_name = _('Tool Invocation')
        verbose_name_plural = _('Tool Invocations')
        ordering = ['-created_at']
        constraints = [
            models.UniqueConstraint(
                fields=['run', 'tool_call_id'],
                name='uq_tool_invocation_run_tool_call'
            ),
            models.CheckConstraint(
                condition=models.Q(status__in=LedgerStatus.values),
                name='chk_tool_invocation_status'
            ),
        ]

    def __str__(self):
        return f"ToolInvocation {self.id}: {self.command_name} ({self.status})"
