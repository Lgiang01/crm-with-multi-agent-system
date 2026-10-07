import uuid
from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

from .enums import ApprovalRole


class ProposalApproval(models.Model):
    """
    Individual digital signature/decision record for multi-party governance (INVAR-P10-01).
    Tracks independent approvals by Chief, Record Owner, or Admin with strict separation of duties.
    """
    DECISION_CHOICES = [
        ('APPROVED', _('Approved')),
        ('REJECTED', _('Rejected')),
    ]

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
        verbose_name=_('Approval ID')
    )
    proposal = models.ForeignKey(
        'agent_runtime.ActionProposal',
        on_delete=models.CASCADE,
        related_name='approvals',
        verbose_name=_('Action Proposal')
    )
    approver = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='proposal_approvals',
        verbose_name=_('Approver')
    )
    approval_role = models.CharField(
        max_length=20,
        choices=ApprovalRole.choices,
        verbose_name=_('Approval Role')
    )
    decision = models.CharField(
        max_length=20,
        choices=DECISION_CHOICES,
        default='APPROVED',
        verbose_name=_('Decision')
    )
    note = models.TextField(
        blank=True,
        default='',
        verbose_name=_('Note')
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        db_index=True,
        verbose_name=_('Created At')
    )

    class Meta:
        verbose_name = _('Proposal Approval')
        verbose_name_plural = _('Proposal Approvals')
        ordering = ['created_at']
        indexes = [
            models.Index(fields=['proposal', 'created_at'], name='idx_approval_prop_created'),
            models.Index(fields=['approver', 'created_at'], name='idx_approval_appr_created'),
        ]
        constraints = [
            # Each proposal has at most one approval per role
            models.UniqueConstraint(
                fields=['proposal', 'approver', 'approval_role'],
                name='uq_proposal_approver_role'
            ),
            # Each approver user can only sign once per proposal (anti self-approval INVAR-P10-01/INVAR-P10-03)
            models.UniqueConstraint(
                fields=['proposal', 'approver'],
                name='uq_proposal_approver_user'
            ),
        ]

    def __str__(self):
        return f"ProposalApproval {self.id} (Proposal: {self.proposal_id}, Role: {self.approval_role}, Decision: {self.decision})"
