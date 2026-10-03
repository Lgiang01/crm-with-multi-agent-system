"""
Approval Service for Agent Runtime (WP3).
Implements the 9-step atomic approval process enforcing INVAR-P05-02, PERM-02, and INVAR-03.
"""

import logging
import uuid
from typing import Any, Dict, Optional, Union
from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import transaction
from django.utils import timezone

from agent_runtime.ledger import (
    check_idempotency_replay,
    claim_and_execute,
    format_cached_result,
)
from agent_runtime.models import (
    ActionProposal,
    LedgerStatus,
    ProposalStatus,
    ToolInvocation,
)
from agent_runtime.policy.actor_context import ActorContext
from agent_runtime.sidecar_client.client import SidecarClient
from agent_runtime.dto.sidecar_dtos import AgentRunResumeRequestDTO
from common.utils.helpers import get_department_id

from .exceptions import (
    AlreadyClaimed,
    CrossDepartmentAccess,
    InsufficientPermission,
    ProposalNotClaimable,
    RevisionConflict,
)

logger = logging.getLogger(__name__)
User = get_user_model()

CLAIMABLE_STATUSES = {
    ProposalStatus.PROPOSED,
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


class ApprovalService:
    """
    Service coordinating human approval of ActionProposals, delegating to
    Execution Ledger, and dispatching Human-in-the-Loop resume to the reasoning sidecar.
    """

    def __init__(self, sidecar_client: Optional[SidecarClient] = None):
        self._sidecar_client = sidecar_client

    @property
    def sidecar_client(self) -> SidecarClient:
        if self._sidecar_client is None:
            self._sidecar_client = SidecarClient()
        return self._sidecar_client

    @classmethod
    def approve_proposal(
        cls,
        proposal_id: Union[str, uuid.UUID],
        actor: Union[Any, ActorContext],
        expected_revision: Optional[int] = None,
        idempotency_key: Optional[str] = None,
        sidecar_client: Optional[SidecarClient] = None,
    ) -> Dict[str, Any]:
        """Classmethod helper to approve a proposal directly."""
        service = cls(sidecar_client=sidecar_client)
        return service.approve(
            proposal_id=proposal_id,
            actor=actor,
            expected_revision=expected_revision,
            idempotency_key=idempotency_key,
        )

    def approve(
        self,
        proposal_id: Union[str, uuid.UUID],
        actor: Union[Any, ActorContext],
        expected_revision: Optional[int] = None,
        idempotency_key: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Executes the 9-step atomic approval workflow.

        Step 1: Check idempotency prior to row lock.
        Step 2: Lock ActionProposal row with select_for_update() inside transaction.atomic().
        Step 3: Verify proposal.status in ['WAITING_HUMAN', 'POLICY_CHECKED', 'ALLOW_BOUNDED', 'PROPOSED'].
        Step 4: Verify actor permission (Admin -> any, Chief -> within department only, else InsufficientPermission).
        Step 5: Verify optimistic locking revision == expected_revision (if provided).
        Step 6: Verify no active claim by another user (zombie claim > 300s allowed).
        Step 7: Update claimed_by, claimed_at, status -> APPROVED, increment revision.
        Step 8: Delegate to claim_and_execute() to run domain service and create OutboxEvent in the same transaction.
        Step 9: Call SidecarClient().resume_run() and return cached result on replay.
        """
        actor_ctx = resolve_actor_context(actor)

        # Step 1: Pre-lock idempotency check
        is_replayed, invocation = check_idempotency_replay(proposal_id, idempotency_key=idempotency_key)
        if is_replayed and invocation is not None:
            cached = format_cached_result(invocation)
            cached['proposal_id'] = str(proposal_id)
            if invocation.run_id:
                cached['run_id'] = str(invocation.run_id)
            return cached

        # Check proposal existence
        proposal_peek = ActionProposal.objects.filter(id=proposal_id).first()
        if proposal_peek is None:
            raise ProposalNotClaimable(f"ActionProposal {proposal_id} does not exist.")

        # Atomic transaction block for steps 2 - 7
        with transaction.atomic():
            try:
                proposal = (
                    ActionProposal.objects.select_for_update()
                    .select_related('run')
                    .get(id=proposal_id)
                )
            except ActionProposal.DoesNotExist:
                raise ProposalNotClaimable(f"ActionProposal {proposal_id} does not exist.")

            # Step 9 (under lock): Re-check idempotency to handle concurrent double-click race
            existing_inv = (
                ToolInvocation.objects.select_for_update()
                .filter(proposal=proposal)
                .first()
            )
            if existing_inv and existing_inv.status == LedgerStatus.COMPLETED:
                cached = format_cached_result(existing_inv)
                cached['proposal_id'] = str(proposal.id)
                cached['run_id'] = str(proposal.run_id)
                return cached

            if proposal.status == ProposalStatus.EXECUTED:
                if existing_inv:
                    cached = format_cached_result(existing_inv)
                else:
                    cached = {
                        'status': proposal.status,
                        'success': True,
                        'result': proposal.sanitized_input,
                        'result_payload': proposal.sanitized_input,
                        'outbox_event_id': None,
                        'invocation_id': None,
                        'meta': {
                            'replayed': True,
                            'cached': True,
                        },
                    }
                cached['proposal_id'] = str(proposal.id)
                cached['run_id'] = str(proposal.run_id)
                return cached

            # Step 2: Verify proposal status
            is_valid_status = (
                proposal.status in CLAIMABLE_STATUSES
                or (
                    proposal.run
                    and proposal.run.status in CLAIMABLE_STATUSES
                    and proposal.status in (ProposalStatus.PROPOSED, ProposalStatus.APPROVED)
                )
            )
            if not is_valid_status:
                raise ProposalNotClaimable(
                    f"Proposal {proposal.id} is in status '{proposal.status}' "
                    f"(expected one of {sorted(CLAIMABLE_STATUSES)})."
                )

            # Step 3: Verify actor permission (INVAR-P05-02)
            if is_admin(actor_ctx):
                pass
            elif is_chief(actor_ctx):
                proposal_dept_id = resolve_proposal_department_id(proposal)
                if actor_ctx.department_id is None or proposal_dept_id != actor_ctx.department_id:
                    raise CrossDepartmentAccess(
                        f"Chief of department {actor_ctx.department_id} cannot approve proposal "
                        f"for department {proposal_dept_id}."
                    )
            else:
                raise InsufficientPermission(
                    f"Actor '{actor_ctx.username}' lacks permission to approve proposals (Admin or Chief required)."
                )

            # Step 4: Verify revision == expected_revision (optimistic locking)
            if expected_revision is not None and proposal.revision != expected_revision:
                raise RevisionConflict(
                    f"Stale revision on proposal {proposal.id}: expected {expected_revision}, "
                    f"current {proposal.revision}.",
                    expected_revision=expected_revision,
                    current_revision=proposal.revision,
                )

            now = timezone.now()

            # Step 5: Verify no existing claim OR claim by same actor (Zombie claim > 300s allowed)
            if proposal.claimed_by_id is not None and proposal.claimed_by_id != actor_ctx.user_id:
                if proposal.claimed_at is not None:
                    claim_age_seconds = (now - proposal.claimed_at).total_seconds()
                    if claim_age_seconds <= 300:
                        raise AlreadyClaimed(
                            f"Proposal {proposal.id} is actively claimed by user {proposal.claimed_by_id} "
                            f"at {proposal.claimed_at} ({claim_age_seconds:.1f}s ago).",
                            claimed_by=proposal.claimed_by_id,
                        )
                    logger.warning(
                        "Zombie claim detected for proposal %s by user %s (age %.1fs > 300s). Re-claiming.",
                        proposal.id,
                        proposal.claimed_by_id,
                        claim_age_seconds,
                    )
                else:
                    raise AlreadyClaimed(
                        f"Proposal {proposal.id} is actively claimed by user {proposal.claimed_by_id}.",
                        claimed_by=proposal.claimed_by_id,
                    )

            # Step 6: Set claimed_by + claimed_at = now, update status -> APPROVED, increment revision
            proposal.claimed_by = actor_ctx.user
            proposal.claimed_at = now
            proposal.approved_by = actor_ctx.user
            proposal.status = ProposalStatus.APPROVED
            proposal.revision += 1
            proposal.save(update_fields=['claimed_by', 'claimed_at', 'approved_by', 'status', 'revision'])

            # Step 7: Delegate to claim_and_execute (ledger) inside same transaction
            execution_result = claim_and_execute(
                proposal_id=proposal.id,
                idempotency_key=idempotency_key,
                actor_context=actor_ctx,
            )

        # Step 8: Call SidecarClient().resume_run to complete HITL lifecycle
        if self.sidecar_client is not None:
            try:
                resume_dto = AgentRunResumeRequestDTO(
                    run_id=proposal.run_id,
                    proposal_id=proposal.id,
                    tool_call_id=proposal.tool_call_id,
                    decision="APPROVED",
                    ledger_status=execution_result.get("status"),
                    result_payload=execution_result.get("result_payload") or execution_result.get("result"),
                    rejection_reason=None,
                )
                self.sidecar_client.resume_run(
                    run_id=proposal.run_id,
                    resume_payload=resume_dto,
                )
            except Exception as exc:
                logger.warning(
                    "SidecarClient.resume_run encountered an error for run %s: %s",
                    proposal.run_id,
                    exc,
                )
                if getattr(settings, "SIDECAR_STRICT_RESUME", False):
                    raise

        execution_result['proposal_id'] = str(proposal.id)
        execution_result['run_id'] = str(proposal.run_id)
        return execution_result
