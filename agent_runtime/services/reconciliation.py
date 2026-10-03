"""
Reconciliation Service for Agent Runtime Governance (WP5).
Resolves NEEDS_ATTENTION proposals and runs via deterministic admin/ops overrides.

Resolution Types:
1. OVERRIDE_APPROVE: Admin force-approve proposal (requires evidence_note >= 10 chars,
   creates PolicyDecision with reason_code="ADMIN_OVERRIDE", triggers claim_and_execute,
   updates status to APPROVED/EXECUTED).
2. OVERRIDE_REJECT: Admin force-reject proposal (requires evidence_note >= 10 chars,
   zero domain mutation INVAR-P05-04, updates proposal.status = REJECTED, run.status = CANCELLED).
3. FORCE_CANCEL: Cancel run without proposal execution for orphaned/broken runs,
   preserves audit trail.

Enforces:
- Row locking with select_for_update() inside transaction.atomic()
- Strict role and department scope authorization
- Minimum 10 characters for audit evidence note
- Append-only PolicyDecision creation
- Transactional OutboxEvent creation
"""
import logging
from typing import Any, Dict, Optional, Union
from django.db import transaction
from django.utils import timezone

from agent_runtime.ledger.claim import claim_and_execute
from agent_runtime.ledger.idempotency import canonical_json_hash
from agent_runtime.models.action_proposal import ActionProposal
from agent_runtime.models.agent_run import AgentRun
from agent_runtime.models.enums import (
    OutboxStatus,
    PolicyVerdict,
    ProposalStatus,
    RunStatus,
)
from agent_runtime.models.outbox_event import OutboxEvent
from agent_runtime.models.policy_decision import PolicyDecision
from agent_runtime.policy.actor_context import ActorContext

logger = logging.getLogger(__name__)


class ReconciliationError(Exception):
    """Base exception for all reconciliation errors."""
    pass


class ProposalNotFoundError(ReconciliationError, LookupError):
    """Raised when an ActionProposal cannot be found."""
    pass


class InsufficientEvidenceError(ReconciliationError, ValueError):
    """Raised when audit evidence note is missing or fewer than 10 characters."""
    pass


class ReconciliationPermissionError(ReconciliationError, PermissionError):
    """Raised when actor does not have authority to reconcile proposals."""
    def __init__(self, message: str, reason_code: str = 'PERMISSION_DENIED'):
        super().__init__(message)
        self.reason_code = reason_code


class InvalidStateError(ReconciliationError, ValueError):
    """Raised when proposal or run is not in NEEDS_ATTENTION state."""
    pass


class ReconciliationConflictError(ReconciliationError, RuntimeError):
    """Raised when a concurrent reconciliation race is detected."""
    pass


class ResolutionType:
    """Canonical reconciliation resolution types."""
    OVERRIDE_APPROVE = 'OVERRIDE_APPROVE'
    OVERRIDE_REJECT = 'OVERRIDE_REJECT'
    FORCE_CANCEL = 'FORCE_CANCEL'


VALID_RESOLUTIONS = {
    ResolutionType.OVERRIDE_APPROVE,
    ResolutionType.OVERRIDE_REJECT,
    ResolutionType.FORCE_CANCEL,
}


def _resolve_actor(actor: Any) -> ActorContext:
    """Resolve an actor argument to an ActorContext instance."""
    if actor is None:
        raise ReconciliationPermissionError(
            "Actor is required for reconciliation.",
            reason_code="UNAUTHENTICATED_ACTOR"
        )
    if isinstance(actor, ActorContext):
        return actor
    if hasattr(actor, 'is_authenticated'):
        if not actor.is_authenticated:
            raise ReconciliationPermissionError(
                "Actor must be authenticated.",
                reason_code="UNAUTHENTICATED_ACTOR"
            )
        return ActorContext.from_user(actor)
    raise ReconciliationPermissionError(
        f"Cannot resolve ActorContext from actor of type {type(actor)}.",
        reason_code="INVALID_ACTOR"
    )


def _check_permission(actor_ctx: ActorContext, run: AgentRun, resolution: str) -> None:
    """
    Enforces authorization:
    - OVERRIDE_APPROVE/REJECT: Admin only (is_superuser, is_chief, or manager within department scope)
    - FORCE_CANCEL: Admin or Ops role (is_operator, is_superoperator, or manager within department scope)
    """
    # Superuser and Chief have global administrative authority
    if actor_ctx.is_superuser or actor_ctx.is_chief:
        return

    run_dept_id = run.department_id
    if run_dept_id is None and hasattr(run, 'department') and run.department:
        run_dept_id = run.department.id

    if resolution in (ResolutionType.OVERRIDE_APPROVE, ResolutionType.OVERRIDE_REJECT):
        # Admin or Manager within scope
        if actor_ctx.is_manager:
            if (
                actor_ctx.department_id is not None
                and run_dept_id is not None
                and actor_ctx.department_id == run_dept_id
            ):
                return
            raise ReconciliationPermissionError(
                f"Cross-department reconciliation rejected: Manager dept {actor_ctx.department_id} "
                f"cannot reconcile Run dept {run_dept_id}.",
                reason_code="CROSS_DEPARTMENT_DENIED"
            )
        raise ReconciliationPermissionError(
            "Only Administrators or Managers within scope can override approve or reject proposals.",
            reason_code="PERMISSION_DENIED"
        )

    elif resolution == ResolutionType.FORCE_CANCEL:
        # Admin or Ops role
        if actor_ctx.is_superoperator:
            return
        if actor_ctx.is_manager or actor_ctx.is_operator:
            if (
                actor_ctx.department_id is not None
                and run_dept_id is not None
                and actor_ctx.department_id == run_dept_id
            ):
                return
            raise ReconciliationPermissionError(
                f"Cross-department cancellation rejected: Ops dept {actor_ctx.department_id} "
                f"cannot cancel Run dept {run_dept_id}.",
                reason_code="CROSS_DEPARTMENT_DENIED"
            )
        raise ReconciliationPermissionError(
            "Only Administrators or Ops roles can force-cancel runs.",
            reason_code="PERMISSION_DENIED"
        )
    else:
        raise ValueError(f"Unknown resolution type: {resolution}")


class ReconciliationService:
    """
    Service responsible for manual administrative reconciliation of proposals and runs
    stuck in NEEDS_ATTENTION or ambiguous states.
    """

    @classmethod
    def reconcile(
        cls,
        proposal_id: Any,
        resolution: str,
        actor: Any,
        evidence_note: str,
        execute: bool = True,
        idempotency_key: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Executes a 6-step atomic reconciliation:
        1. Lock proposal/run with select_for_update()
        2. Verify status == NEEDS_ATTENTION (or run.status == NEEDS_ATTENTION)
        3. Verify actor permission
        4. Validate evidence_note >= 10 chars
        5. Apply resolution inside transaction.atomic()
        6. Create OutboxEvent and PolicyDecision (append-only)
        """
        # Step 4: Validate evidence note early
        if not evidence_note or len(evidence_note.strip()) < 10:
            raise InsufficientEvidenceError(
                "An audit evidence note of at least 10 characters is mandatory for reconciliation."
            )

        if resolution not in VALID_RESOLUTIONS:
            raise ValueError(
                f"Invalid resolution '{resolution}'. Must be one of {sorted(VALID_RESOLUTIONS)}."
            )

        # Step 3: Resolve actor context
        actor_ctx = _resolve_actor(actor)
        actor_user = getattr(actor_ctx, 'user', None)

        with transaction.atomic():
            # Step 1: Lock proposal and associated run with select_for_update
            try:
                proposal = (
                    ActionProposal.objects.select_for_update()
                    .select_related('run')
                    .get(id=proposal_id)
                )
            except ActionProposal.DoesNotExist:
                raise ProposalNotFoundError(f"ActionProposal {proposal_id} does not exist.")

            run = AgentRun.objects.select_for_update().get(id=proposal.run_id)

            # Idempotency check for FORCE_CANCEL
            if (
                resolution == ResolutionType.FORCE_CANCEL
                and run.status == RunStatus.CANCELLED
                and proposal.status == ProposalStatus.CANCELLED
            ):
                return {
                    'success': True,
                    'idempotent': True,
                    'proposal_id': str(proposal.id),
                    'run_id': str(run.id),
                    'status': proposal.status,
                    'run_status': run.status,
                    'resolution': resolution,
                    'reconciled_by': actor_ctx.username,
                    'evidence_note': proposal.reconciliation_note or evidence_note,
                }

            # Step 2: Verify status is in NEEDS_ATTENTION
            is_needs_attention = (
                run.status == RunStatus.NEEDS_ATTENTION
                or proposal.status == 'NEEDS_ATTENTION'
                or proposal.policy_decisions.filter(verdict=PolicyVerdict.NEEDS_ATTENTION).exists()
                or run.policy_decisions.filter(verdict=PolicyVerdict.NEEDS_ATTENTION).exists()
            )

            if not is_needs_attention:
                raise InvalidStateError(
                    f"ActionProposal {proposal.id} (status: {proposal.status}, "
                    f"run_status: {run.status}) is not in NEEDS_ATTENTION state."
                )

            # Step 3: Verify actor permission against target department
            _check_permission(actor_ctx, run, resolution)

            # Step 5: Apply resolution
            now = timezone.now()
            proposal.reconciliation_note = evidence_note
            proposal.resolved_at = now
            claim_result = None

            if resolution == ResolutionType.OVERRIDE_APPROVE:
                proposal.status = ProposalStatus.APPROVED
                proposal.approved_by = actor_user
                proposal.save(update_fields=[
                    'status',
                    'approved_by',
                    'reconciliation_note',
                    'resolved_at',
                ])

                run.status = RunStatus.POLICY_CHECKED
                run.save(update_fields=['status', 'updated_at'])

                decision_verdict = PolicyVerdict.ALLOW_BOUNDED
                decision_reason = "ADMIN_OVERRIDE"
                outbox_target_status = ProposalStatus.APPROVED

            elif resolution == ResolutionType.OVERRIDE_REJECT:
                proposal.status = ProposalStatus.REJECTED
                proposal.rejected_by = actor_user
                proposal.rejection_reason = evidence_note
                proposal.save(update_fields=[
                    'status',
                    'rejected_by',
                    'rejection_reason',
                    'reconciliation_note',
                    'resolved_at',
                ])

                run.status = RunStatus.CANCELLED
                run.completed_at = now
                run.save(update_fields=['status', 'completed_at', 'updated_at'])

                decision_verdict = PolicyVerdict.BLOCKED
                decision_reason = "ADMIN_OVERRIDE"
                outbox_target_status = ProposalStatus.REJECTED

            elif resolution == ResolutionType.FORCE_CANCEL:
                proposal.status = ProposalStatus.CANCELLED
                proposal.save(update_fields=[
                    'status',
                    'reconciliation_note',
                    'resolved_at',
                ])

                run.status = RunStatus.CANCELLED
                run.completed_at = now
                run.save(update_fields=['status', 'completed_at', 'updated_at'])

                decision_verdict = PolicyVerdict.BLOCKED
                decision_reason = "FORCE_CANCEL"
                outbox_target_status = ProposalStatus.CANCELLED

            # Step 6: Create PolicyDecision (append-only)
            policy_decision = PolicyDecision.objects.create(
                run=run,
                proposal=proposal,
                verdict=decision_verdict,
                reason_code=decision_reason,
                policy_version="1.0.0",
                evaluator_version="ReconciliationService-1.0",
                violation_details={
                    "resolution": resolution,
                    "evidence_note": evidence_note,
                    "actor": actor_ctx.username,
                },
            )

            # Step 6: Create OutboxEvent
            outbox_payload = {
                "proposal_id": str(proposal.id),
                "run_id": str(run.id),
                "resolution": resolution,
                "target_status": outbox_target_status,
                "reconciled_by": actor_ctx.username,
                "evidence_note": evidence_note,
            }
            outbox_event = OutboxEvent.objects.create(
                business_key=f"run:{run.id}:proposal:{proposal.id}:reconciliation",
                event_type="governance.proposal_reconciled",
                schema_version="1.0.0",
                producer="django_control_plane",
                payload=outbox_payload,
                payload_hash=canonical_json_hash(outbox_payload),
                redaction_class="STRICT_PII",
                status=OutboxStatus.PENDING,
            )

            # Trigger claim_and_execute for OVERRIDE_APPROVE if execute is True
            if resolution == ResolutionType.OVERRIDE_APPROVE and execute:
                claim_result = claim_and_execute(
                    proposal_id=proposal.id,
                    actor_context=actor_ctx,
                    idempotency_key=idempotency_key,
                )
                proposal.refresh_from_db()
                run.refresh_from_db()

            return {
                'success': True,
                'idempotent': False,
                'proposal_id': str(proposal.id),
                'run_id': str(run.id),
                'status': proposal.status,
                'run_status': run.status,
                'resolution': resolution,
                'reconciled_by': actor_ctx.username,
                'evidence_note': evidence_note,
                'policy_decision_id': str(policy_decision.id),
                'outbox_event_id': str(outbox_event.event_id),
                'claim_result': claim_result,
            }

    @classmethod
    def override_approve(
        cls,
        proposal_id: Any,
        actor: Any,
        evidence_note: str,
        execute: bool = True,
        idempotency_key: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Convenience method for OVERRIDE_APPROVE."""
        return cls.reconcile(
            proposal_id=proposal_id,
            resolution=ResolutionType.OVERRIDE_APPROVE,
            actor=actor,
            evidence_note=evidence_note,
            execute=execute,
            idempotency_key=idempotency_key,
        )

    @classmethod
    def override_reject(
        cls,
        proposal_id: Any,
        actor: Any,
        evidence_note: str,
    ) -> Dict[str, Any]:
        """Convenience method for OVERRIDE_REJECT."""
        return cls.reconcile(
            proposal_id=proposal_id,
            resolution=ResolutionType.OVERRIDE_REJECT,
            actor=actor,
            evidence_note=evidence_note,
            execute=False,
        )

    @classmethod
    def force_cancel(
        cls,
        proposal_id: Any,
        actor: Any,
        evidence_note: str,
    ) -> Dict[str, Any]:
        """Convenience method for FORCE_CANCEL."""
        return cls.reconcile(
            proposal_id=proposal_id,
            resolution=ResolutionType.FORCE_CANCEL,
            actor=actor,
            evidence_note=evidence_note,
            execute=False,
        )
