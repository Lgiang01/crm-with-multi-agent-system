"""
Rejection Service for Agent Runtime (WP3).
Enforces INVAR-P05-04: Zero Domain DB Mutation on Rejection.
"""

import logging
import uuid
from typing import Any, Dict, Optional, Union
from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import transaction
from django.utils import timezone

from agent_runtime.ledger import canonical_json_hash
from agent_runtime.models import (
    ActionProposal,
    OutboxEvent,
    OutboxStatus,
    ProposalStatus,
    RunStatus,
)
from agent_runtime.policy.actor_context import ActorContext
from agent_runtime.sidecar_client.client import SidecarClient
from agent_runtime.dto.sidecar_dtos import AgentRunResumeRequestDTO
from common.utils.helpers import get_department_id

from .exceptions import (
    CrossDepartmentAccess,
    InsufficientPermission,
    InvalidRejectionReason,
    ProposalNotClaimable,
    RevisionConflict,
)

logger = logging.getLogger(__name__)
User = get_user_model()

REJECTABLE_STATUSES = {
    ProposalStatus.PROPOSED,
    ProposalStatus.PARTIALLY_APPROVED,
    'WAITING_HUMAN',
    'POLICY_CHECKED',
    'ALLOW_BOUNDED',
}



def resolve_actor_context(actor: Union[Any, ActorContext]) -> ActorContext:
    """Normalize user or ActorContext into an ActorContext."""
    if isinstance(actor, ActorContext):
        return actor
    return ActorContext.from_user(actor)


def is_admin(actor: ActorContext) -> bool:
    """Verify if actor has Admin / Superoperator privileges."""
    return bool(
        actor.is_superuser
        or actor.is_superoperator
        or 'superoperators' in actor.groups
        or getattr(actor.user, 'is_superuser', False)
    )


def is_chief(actor: ActorContext) -> bool:
    """Verify if actor has Chief privileges."""
    return bool(actor.is_chief or 'chiefs' in actor.groups)


def resolve_proposal_department_id(proposal: ActionProposal) -> Optional[int]:
    """Resolves the department ID associated with a proposal."""
    # 1. From proposal target
    if proposal.target:
        dept_id = getattr(proposal.target, 'department_id', None)
        if dept_id is not None:
            return dept_id
        if hasattr(proposal.target, 'department') and proposal.target.department:
            return proposal.target.department.id
        if hasattr(proposal.target, 'owner') and proposal.target.owner:
            owner_dept_id = get_department_id(proposal.target.owner)
            if owner_dept_id is not None:
                return owner_dept_id

    # 2. From proposal run
    if proposal.run:
        if proposal.run.department_id:
            return proposal.run.department_id
        if proposal.run.department:
            return proposal.run.department.id
        if proposal.run.actor:
            actor_dept_id = get_department_id(proposal.run.actor)
            if actor_dept_id is not None:
                return actor_dept_id

    return None


class RejectionService:
    """
    Service coordinating human rejection of ActionProposals.
    Strictly guarantees INVAR-P05-04 (Zero Domain DB Mutation).
    No domain services or CRM / tasks tables are touched.
    """

    def __init__(self, sidecar_client: Optional[SidecarClient] = None):
        self._sidecar_client = sidecar_client

    @property
    def sidecar_client(self) -> SidecarClient:
        if self._sidecar_client is None:
            self._sidecar_client = SidecarClient()
        return self._sidecar_client

    @classmethod
    def reject_proposal(
        cls,
        proposal_id: Union[str, uuid.UUID],
        actor: Union[Any, ActorContext],
        rejection_reason: str,
        expected_revision: Optional[int] = None,
        sidecar_client: Optional[SidecarClient] = None,
    ) -> Dict[str, Any]:
        """Classmethod helper to reject a proposal directly."""
        service = cls(sidecar_client=sidecar_client)
        return service.reject(
            proposal_id=proposal_id,
            actor=actor,
            rejection_reason=rejection_reason,
            expected_revision=expected_revision,
        )

    def reject(
        self,
        proposal_id: Union[str, uuid.UUID],
        actor: Union[Any, ActorContext],
        rejection_reason: str,
        expected_revision: Optional[int] = None,
    ) -> Dict[str, Any]:
        """
        Executes the atomic rejection process.

        Step 1: Validate rejection_reason >= 10 chars.
        Step 2: Lock ActionProposal row with select_for_update() inside transaction.atomic().
        Step 3: Verify proposal.status in ['WAITING_HUMAN', 'POLICY_CHECKED', 'PROPOSED'].
                If already REJECTED -> return idempotent cached result.
        Step 4: Verify actor permission (Admin or Chief within department).
        Step 5: Verify optimistic locking revision == expected_revision (if provided).
        Step 6: Update proposal.status -> REJECTED, proposal.rejected_by, proposal.rejection_reason,
                increment revision, and update run.status -> CANCELLED inside transaction.atomic().
        Step 7: Create OutboxEvent(event_type='governance.proposal_rejected') in same transaction.
        Step 8: Call SidecarClient().resume_run(run_id, decision='REJECTED', rejection_reason=...).
        Step 9: INVAR-P05-04: ZERO domain mutations (never invoke domain services or mutate crm_*/tasks_*).
        """
        # Step 1: Validate rejection reason (>= 10 characters)
        if not rejection_reason or not isinstance(rejection_reason, str) or len(rejection_reason.strip()) < 10:
            raise InvalidRejectionReason(
                "Rejection reason must be at least 10 characters long."
            )

        actor_ctx = resolve_actor_context(actor)

        # Check existence before atomic block
        proposal_peek = ActionProposal.objects.filter(id=proposal_id).first()
        if proposal_peek is None:
            raise ProposalNotClaimable(f"ActionProposal {proposal_id} does not exist.")

        # Step 2: Lock proposal row with select_for_update inside transaction.atomic()
        with transaction.atomic():
            try:
                proposal = (
                    ActionProposal.objects.select_for_update()
                    .select_related('run')
                    .get(id=proposal_id)
                )
            except ActionProposal.DoesNotExist:
                raise ProposalNotClaimable(f"ActionProposal {proposal_id} does not exist.")

            # Idempotency check: if already REJECTED, return cached idempotent response
            if proposal.status == ProposalStatus.REJECTED:
                return {
                    "status": ProposalStatus.REJECTED,
                    "success": True,
                    "proposal_id": str(proposal.id),
                    "run_id": str(proposal.run_id) if proposal.run_id else None,
                    "rejected_by": proposal.rejected_by_id,
                    "rejection_reason": proposal.rejection_reason,
                    "revision": proposal.revision,
                    "outbox_event_id": None,
                    "meta": {
                        "replayed": True,
                        "cached": True,
                    },
                }

            # Step 3: Verify proposal status
            is_valid_status = (
                proposal.status in REJECTABLE_STATUSES
                or (
                    proposal.run
                    and proposal.run.status in REJECTABLE_STATUSES
                    and proposal.status in (ProposalStatus.PROPOSED, ProposalStatus.APPROVED)
                )
            )
            if not is_valid_status:
                raise ProposalNotClaimable(
                    f"Proposal {proposal.id} is in status '{proposal.status}' "
                    f"(expected one of {sorted(REJECTABLE_STATUSES)})."
                )

            # Step 4: Verify actor permission (Admin or Chief within department)
            if is_admin(actor_ctx):
                pass
            elif is_chief(actor_ctx):
                proposal_dept_id = resolve_proposal_department_id(proposal)
                if actor_ctx.department_id is None or proposal_dept_id != actor_ctx.department_id:
                    raise CrossDepartmentAccess(
                        f"Chief of department {actor_ctx.department_id} cannot reject proposal "
                        f"for department {proposal_dept_id}."
                    )
            else:
                raise InsufficientPermission(
                    f"Actor '{actor_ctx.username}' lacks permission to reject proposals (Admin or Chief required)."
                )

            # Step 5: Verify revision
            if expected_revision is not None and proposal.revision != expected_revision:
                raise RevisionConflict(
                    f"Stale revision on proposal {proposal.id}: expected {expected_revision}, "
                    f"current {proposal.revision}.",
                    expected_revision=expected_revision,
                    current_revision=proposal.revision,
                )

            # Step 6: Update proposal and run inside transaction
            now = timezone.now()
            proposal.status = ProposalStatus.REJECTED
            proposal.rejected_by = actor_ctx.user
            proposal.rejection_reason = rejection_reason.strip()
            proposal.revision += 1
            proposal.resolved_at = now
            proposal.save(update_fields=['status', 'rejected_by', 'rejection_reason', 'revision', 'resolved_at'])

            if proposal.run:
                has_pending_siblings = (
                    proposal.run.proposals.exclude(id=proposal.id)
                    .filter(status=ProposalStatus.PROPOSED)
                    .exists()
                )
                if has_pending_siblings:
                    if proposal.run.status not in (RunStatus.WAITING_HUMAN, RunStatus.NEEDS_ATTENTION):
                        proposal.run.status = RunStatus.WAITING_HUMAN
                        proposal.run.save(update_fields=['status', 'updated_at'])
                else:
                    proposal.run.status = RunStatus.CANCELLED
                    proposal.run.completed_at = now
                    proposal.run.save(update_fields=['status', 'completed_at', 'updated_at'])

            # Step 7: Create OutboxEvent in same transaction
            outbox_payload = {
                'run_id': str(proposal.run.id),
                'proposal_id': str(proposal.id),
                'tool_call_id': proposal.tool_call_id,
                'action_key': proposal.action_key,
                'decision': 'REJECTED',
                'rejected_by': actor_ctx.user_id,
                'rejection_reason': rejection_reason.strip(),
                'timestamp': now.isoformat(),
            }
            outbox_event = OutboxEvent.objects.create(
                business_key=f"run:{proposal.run.id}:proposal:{proposal.id}",
                event_type="governance.proposal_rejected",
                schema_version="1.0.0",
                producer="django_control_plane",
                payload=outbox_payload,
                payload_hash=canonical_json_hash(outbox_payload),
                redaction_class="STRICT_PII",
                status=OutboxStatus.PENDING,
            )

        # Step 8: Call SidecarClient().resume_run
        if self.sidecar_client is not None:
            try:
                resume_dto = AgentRunResumeRequestDTO(
                    run_id=proposal.run_id,
                    proposal_id=proposal.id,
                    tool_call_id=proposal.tool_call_id,
                    decision="REJECTED",
                    ledger_status=None,
                    result_payload=None,
                    rejection_reason=rejection_reason.strip(),
                )
                self.sidecar_client.resume_run(
                    run_id=proposal.run_id,
                    resume_payload=resume_dto,
                )
            except Exception as exc:
                logger.warning(
                    "SidecarClient.resume_run failed for run %s: %s",
                    proposal.run_id,
                    exc,
                )
                if getattr(settings, "SIDECAR_STRICT_RESUME", False):
                    raise

        return {
            "status": ProposalStatus.REJECTED,
            "success": True,
            "proposal_id": str(proposal.id),
            "run_id": str(proposal.run_id) if proposal.run_id else None,
            "rejected_by": actor_ctx.user_id,
            "rejection_reason": rejection_reason.strip(),
            "outbox_event_id": str(outbox_event.event_id),
            "revision": proposal.revision,
            "meta": {
                "replayed": False,
                "cached": False,
                "resolved_at": now.isoformat(),
            },
        }
