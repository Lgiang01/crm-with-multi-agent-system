import uuid
from django.conf import settings
from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType
from django.db import models
from django.utils.translation import gettext_lazy as _

from .enums import ProposalStatus, RiskTier


class ActionProposal(models.Model):
    """
    Proposed tool action emitted by an Agent, subject to deterministic policy checks
    and Human-in-the-Loop (HITL) approval before execution.

    Reverse Relations:
    - approvals: RelatedManager[ProposalApproval] for dual-party governance records.
    """
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
        verbose_name=_('Proposal ID')
    )
    run = models.ForeignKey(
        'agent_runtime.AgentRun',
        on_delete=models.CASCADE,
        related_name='proposals',
        verbose_name=_('Agent Run')
    )
    tool_call_id = models.CharField(
        max_length=255,
        verbose_name=_('Tool Call ID'),
        help_text=_('Unique tool call identifier from sidecar/graph execution.')
    )
    action_key = models.CharField(
        max_length=100,
        db_index=True,
        verbose_name=_('Action Key'),
        help_text=_('Static action registry key, e.g. crm.convert_request.')
    )
    risk_tier = models.CharField(
        max_length=20,
        choices=RiskTier.choices,
        default=RiskTier.HIGH,
        db_index=True,
        verbose_name=_('Risk Tier')
    )
    sanitized_input = models.JSONField(
        default=dict,
        blank=True,
        verbose_name=_('Sanitized Input'),
        help_text=_('Input parameters validated and cleaned server-side.')
    )
    evidence_revision_ids = models.JSONField(
        default=list,
        blank=True,
        verbose_name=_('Evidence Revision IDs'),
        help_text=_('Revision hashes/tokens providing provenance justification.')
    )
    status = models.CharField(
        max_length=30,
        choices=ProposalStatus.choices,
        default=ProposalStatus.PROPOSED,
        db_index=True,
        verbose_name=_('Status')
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
        verbose_name=_('Target Revision')
    )
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='approved_proposals',
        verbose_name=_('Approved By')
    )
    claimed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='claimed_proposals',
        verbose_name=_('Claimed By')
    )
    claimed_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name=_('Claimed At')
    )
    rejected_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='rejected_proposals',
        verbose_name=_('Rejected By')
    )
    revision = models.PositiveIntegerField(
        default=1,
        verbose_name=_('Revision')
    )
    rejection_reason = models.TextField(
        blank=True,
        default='',
        verbose_name=_('Rejection Reason')
    )
    reconciliation_note = models.TextField(
        blank=True,
        default='',
        verbose_name=_('Reconciliation Note')
    )
    expires_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name=_('Expires At')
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
        verbose_name = _('Action Proposal')
        verbose_name_plural = _('Action Proposals')
        ordering = ['-created_at']
        indexes = [
            models.Index(
                fields=['status', 'created_at'],
                name='idx_prop_status_created'
            ),
            models.Index(
                fields=['status', 'risk_tier', 'created_at'],
                name='idx_prop_stat_risk_created'
            ),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=['run', 'tool_call_id'],
                name='uq_action_proposal_run_tool_call'
            ),
            models.CheckConstraint(
                condition=models.Q(risk_tier__in=RiskTier.values),
                name='chk_action_proposal_risk_tier'
            ),
            models.CheckConstraint(
                condition=models.Q(status__in=ProposalStatus.values),
                name='chk_action_proposal_status'
            ),
        ]

    def __str__(self):
        return f"ActionProposal {self.id} ({self.action_key} - {self.status})"

    @property
    def requires_dual_approval(self) -> bool:
        """
        Server-side evaluation of whether this proposal requires dual-party approval (INVAR-P10-01).
        Terminal deal closings, or stage transitions into SUCCESS/CONDITIONAL_SUCCESS strictly require dual approval.
        """
        if self.action_key in ('CRM_CLOSE_DEAL', 'crm.close_deal', 'deal.close'):
            return True
        if isinstance(self.sanitized_input, dict):
            if self.sanitized_input.get('requires_dual_approval') is True:
                return True
            classification = self.sanitized_input.get('classification')
            if classification in ('SUCCESS_STAGE', 'CONDITIONAL_SUCCESS_STAGE'):
                return True
        return False

