import uuid
from django.core.exceptions import PermissionDenied
from django.db import models
from django.utils.translation import gettext_lazy as _

from .enums import PolicyVerdict


class PolicyDecisionQuerySet(models.QuerySet):
    """QuerySet enforcing append-only invariants for PolicyDecision."""

    def update(self, **kwargs):
        raise PermissionDenied("PolicyDecision is append-only and cannot be updated.")

    def delete(self):
        raise PermissionDenied("PolicyDecision is append-only and cannot be deleted.")


class PolicyDecisionManager(models.Manager.from_queryset(PolicyDecisionQuerySet)):
    pass


class PolicyDecision(models.Model):
    """
    Append-only audit record of deterministic Agent 0 policy evaluations.
    Immutable: once created, records cannot be updated or deleted.
    """
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
        verbose_name=_('Decision ID')
    )
    run = models.ForeignKey(
        'agent_runtime.AgentRun',
        on_delete=models.PROTECT,
        related_name='policy_decisions',
        verbose_name=_('Agent Run')
    )
    proposal = models.ForeignKey(
        'agent_runtime.ActionProposal',
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='policy_decisions',
        verbose_name=_('Action Proposal')
    )
    verdict = models.CharField(
        max_length=30,
        choices=PolicyVerdict.choices,
        db_index=True,
        verbose_name=_('Verdict')
    )
    reason_code = models.CharField(
        max_length=100,
        db_index=True,
        verbose_name=_('Reason Code')
    )
    policy_version = models.CharField(
        max_length=50,
        default='1.0.0',
        verbose_name=_('Policy Version')
    )
    scope_hash = models.CharField(
        max_length=64,
        blank=True,
        default='',
        verbose_name=_('Scope Hash'),
        help_text=_('SHA-256 hash of server-derived authorization scope.')
    )
    evidence_hash = models.CharField(
        max_length=64,
        blank=True,
        default='',
        verbose_name=_('Evidence Hash')
    )
    evaluator_version = models.CharField(
        max_length=50,
        blank=True,
        default='Agent0PolicyEngine-1.0',
        verbose_name=_('Evaluator Version')
    )
    violation_details = models.JSONField(
        default=dict,
        blank=True,
        verbose_name=_('Violation Details')
    )
    decided_at = models.DateTimeField(
        auto_now_add=True,
        db_index=True,
        verbose_name=_('Decided At')
    )

    objects = PolicyDecisionManager()

    class Meta:
        verbose_name = _('Policy Decision')
        verbose_name_plural = _('Policy Decisions')
        ordering = ['-decided_at']
        constraints = [
            models.CheckConstraint(
                condition=models.Q(verdict__in=PolicyVerdict.values),
                name='chk_policy_decision_verdict'
            ),
        ]

    def save(self, *args, **kwargs):
        """Append-only enforcement: disallow updating existing records."""
        if not self._state.adding:
            raise PermissionDenied("PolicyDecision is append-only and cannot be updated.")
        if kwargs.get('force_update', False):
            raise PermissionDenied("PolicyDecision is append-only and cannot be updated.")
        if self.pk and PolicyDecision.objects.filter(pk=self.pk).exists():
            raise PermissionDenied("PolicyDecision is append-only and cannot be updated.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        """Append-only enforcement: disallow deleting records."""
        raise PermissionDenied("PolicyDecision is append-only and cannot be deleted.")

    def __str__(self):
        return f"PolicyDecision {self.id}: {self.verdict} ({self.reason_code})"
