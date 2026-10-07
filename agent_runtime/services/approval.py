"""
Approval Service for Agent Runtime (Phase 10 WP3).
Implements Dual-Party Governance FSM (Four-Eyes Principle / Maker-Checker):
- INVAR-P10-01: Identity Separation (Chief and Record Owner / Admin distinct signatures)
- INVAR-P10-02: Fast-Fail on Rejection (Any counter-party rejection terminates proposal)
- INVAR-P10-03: Anti-Self Approval Guard (No user can sign both roles on the same proposal)
- INVAR-P10-05: Row-Level Pessimistic Locking on ActionProposal and Target Entities
- INVAR-P10-06: Stale Revision Detection (HTTP 409 Conflict)
- Backwards-compatible single-approval execution for low/medium risk actions.
"""

import logging
import uuid
from typing import Any, Dict, Optional, Union

from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import transaction
from django.utils import timezone

from agent_runtime.dto.sidecar_dtos import AgentRunResumeRequestDTO
from agent_runtime.ledger import (
    canonical_json_hash,
    check_idempotency_replay,
    claim_and_execute,
    format_cached_result,
)
from agent_runtime.models import (
    ActionProposal,
    ApprovalRole,
    LedgerStatus,
    OutboxEvent,
    OutboxStatus,
    ProposalApproval,
    ProposalStatus,
    RunStatus,
    ToolInvocation,
)
from agent_runtime.policy.actor_context import ActorContext
from agent_runtime.sidecar_client.client import SidecarClient
from common.utils.helpers import get_department_id
from crm.services.dto import InvariantViolationError

from .exceptions import (
    AlreadyClaimed,
    CrossDepartmentAccess,
    InsufficientPermission,
    InvalidRejectionReason,
    ProposalNotClaimable,
    RevisionConflict,
)

logger = logging.getLogger(__name__)
User = get_user_model()

CLAIMABLE_STATUSES = {
    ProposalStatus.PROPOSED,
    ProposalStatus.PARTIALLY_APPROVED,
    'WAITING_HUMAN',
    'POLICY_CHECKED',
    'ALLOW_BOUNDED',
}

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


def resolve_target_deal(proposal: ActionProposal) -> Optional[Any]:
    """Retrieves target Deal model instance if proposal targets a deal."""
    if proposal.target is not None and hasattr(proposal.target, 'department_id'):
        return proposal.target
    if (
        proposal.target_content_type
        and proposal.target_content_type.model.lower() == 'deal'
        and proposal.target_object_id
    ):
        from crm.models import Deal
        return Deal.objects.filter(id=proposal.target_object_id).first()
    if isinstance(proposal.sanitized_input, dict) and 'deal_id' in proposal.sanitized_input:
        from crm.models import Deal
        return Deal.objects.filter(id=proposal.sanitized_input['deal_id']).first()
    return None


def resolve_approval_role(
    proposal: ActionProposal,
    actor_ctx: ActorContext,
    deal: Optional[Any],
    requested_role: Optional[Union[ApprovalRole, str]] = None,
) -> ApprovalRole:
    """
    Resolves and verifies the ApprovalRole for the given actor under Dual-Party governance.
    Enforces role qualifications:
    - CHIEF: Actor must be a Chief in the deal's department or Admin.
    - RECORD_OWNER: Actor must be the assigned owner of the deal or Admin.
    - ADMIN: Actor must have superoperator/admin privileges.
    """
    deal_owner_id = getattr(deal, 'owner_id', None)
    is_owner = deal_owner_id is not None and actor_ctx.user_id == deal_owner_id
    is_admin_user = is_admin(actor_ctx)
    is_chief_user = is_chief(actor_ctx)

    proposal_dept_id = resolve_proposal_department_id(proposal)
    if is_chief_user and not is_admin_user:
        if (
            actor_ctx.department_id is not None
            and proposal_dept_id is not None
            and proposal_dept_id != actor_ctx.department_id
        ):
            is_chief_user = False

    if requested_role is not None:
        role_str = requested_role.value if hasattr(requested_role, 'value') else str(requested_role)
        if role_str == ApprovalRole.CHIEF.value:
            if not (is_chief(actor_ctx) or is_admin_user):
                raise InsufficientPermission(f"Actor '{actor_ctx.username}' lacks Chief permissions.")
            if not is_admin_user and actor_ctx.department_id is not None and proposal_dept_id is not None:
                if proposal_dept_id != actor_ctx.department_id:
                    raise CrossDepartmentAccess(
                        f"Chief of department {actor_ctx.department_id} cannot sign for department {proposal_dept_id}."
                    )
            return ApprovalRole.CHIEF
        elif role_str == ApprovalRole.RECORD_OWNER.value:
            if not (is_owner or is_admin_user):
                raise InsufficientPermission(f"Actor '{actor_ctx.username}' is not the record owner.")
            return ApprovalRole.RECORD_OWNER
        elif role_str == ApprovalRole.ADMIN.value:
            if not is_admin_user:
                raise InsufficientPermission(f"Actor '{actor_ctx.username}' lacks Admin permissions.")
            return ApprovalRole.ADMIN
        else:
            raise ValueError(f"Unknown approval role: {requested_role}")

    # Auto-detection based on prior approvals and actor privileges
    existing_approvals = list(proposal.approvals.filter(decision='APPROVED'))
    if existing_approvals:
        prior = existing_approvals[0]
        if prior.approval_role == ApprovalRole.CHIEF.value:
            if is_owner:
                return ApprovalRole.RECORD_OWNER
            elif is_admin_user:
                return ApprovalRole.ADMIN
            else:
                raise InsufficientPermission("Second approval must be Record Owner or Admin (prior was Chief).")
        elif prior.approval_role == ApprovalRole.RECORD_OWNER.value:
            if is_chief_user:
                return ApprovalRole.CHIEF
            elif is_admin_user:
                return ApprovalRole.ADMIN
            else:
                raise InsufficientPermission("Second approval must be Chief or Admin (prior was Record Owner).")
        elif prior.approval_role == ApprovalRole.ADMIN.value:
            if is_chief_user:
                return ApprovalRole.CHIEF
            elif is_owner:
                return ApprovalRole.RECORD_OWNER
            elif is_admin_user:
                return ApprovalRole.ADMIN
            else:
                raise InsufficientPermission("Second approver lacks Chief, Record Owner, or Admin role.")

    # First approval auto-detection
    if is_chief_user and not is_owner:
        return ApprovalRole.CHIEF
    elif is_owner and not is_chief_user:
        return ApprovalRole.RECORD_OWNER
    elif is_chief_user and is_owner:
        return ApprovalRole.CHIEF
    elif is_admin_user:
        return ApprovalRole.ADMIN
    else:
        raise InsufficientPermission(
            f"Actor '{actor_ctx.username}' lacks Chief, Record Owner, or Admin permissions."
        )


class ApprovalService:
    """
    Service coordinating human approval of ActionProposals, delegating to
    Execution Ledger, and dispatching Human-in-the-Loop resume to the reasoning sidecar.
    Supports Dual-Party Governance FSM (Chief + Record Owner/Admin).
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
        role: Optional[Union[ApprovalRole, str]] = None,
        note: str = '',
        sidecar_client: Optional[SidecarClient] = None,
    ) -> Dict[str, Any]:
        """Classmethod helper to approve a proposal directly."""
        service = cls(sidecar_client=sidecar_client)
        return service.approve(
            proposal_id=proposal_id,
            actor=actor,
            expected_revision=expected_revision,
            idempotency_key=idempotency_key,
            role=role,
            note=note,
        )

    @classmethod
    def reject_proposal(
        cls,
        proposal_id: Union[str, uuid.UUID],
        actor: Union[Any, ActorContext],
        rejection_reason: str = '',
        role: Optional[Union[ApprovalRole, str]] = None,
        note: str = '',
        expected_revision: Optional[int] = None,
        sidecar_client: Optional[SidecarClient] = None,
    ) -> Dict[str, Any]:
        """Classmethod helper to reject a proposal directly."""
        service = cls(sidecar_client=sidecar_client)
        return service.reject(
            proposal_id=proposal_id,
            actor=actor,
            rejection_reason=rejection_reason,
            role=role,
            note=note,
            expected_revision=expected_revision,
        )

    def approve(
        self,
        proposal_id: Union[str, uuid.UUID],
        actor: Union[Any, ActorContext],
        expected_revision: Optional[int] = None,
        idempotency_key: Optional[str] = None,
        role: Optional[Union[ApprovalRole, str]] = None,
        note: str = '',
    ) -> Dict[str, Any]:
        """
        Executes atomic approval workflow with Dual-Party Governance support.
        - Step 1: Pre-lock idempotency check.
        - Step 2: Pessimistic row locking on ActionProposal.
        - Step 3: FSM state verification (CLAIMABLE_STATUSES).
        - Step 4: Optimistic revision verification.
        - Step 5: Dual-approval dispatch or single-approval execution.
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

            # Under lock idempotency check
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
                    and proposal.status in (
                        ProposalStatus.PROPOSED,
                        ProposalStatus.PARTIALLY_APPROVED,
                        ProposalStatus.APPROVED,
                    )
                )
            )
            if not is_valid_status:
                raise ProposalNotClaimable(
                    f"Proposal {proposal.id} is in status '{proposal.status}' "
                    f"(expected one of {sorted(CLAIMABLE_STATUSES)})."
                )

            # Step 3: Verify revision == expected_revision (optimistic locking)
            if expected_revision is not None and proposal.revision != expected_revision:
                raise RevisionConflict(
                    f"Stale revision on proposal {proposal.id}: expected {expected_revision}, "
                    f"current {proposal.revision}.",
                    expected_revision=expected_revision,
                    current_revision=proposal.revision,
                )

            now = timezone.now()
            deal = resolve_target_deal(proposal)

            # -------------------------------------------------------------
            # DUAL-APPROVAL BRANCH (INVAR-P10-01, INVAR-P10-03)
            # -------------------------------------------------------------
            if proposal.requires_dual_approval:
                # Anti self-approval check: User cannot approve twice on same proposal
                if proposal.approvals.filter(approver=actor_ctx.user, decision='APPROVED').exists():
                    raise InvariantViolationError(
                        f"INVAR-P10-01/INVAR-P10-03: Anti-self approval prohibited. User {actor_ctx.user_id} has already approved this proposal. "
                        f"A second independent approver is strictly required."
                    )

                chosen_role = resolve_approval_role(
                    proposal=proposal,
                    actor_ctx=actor_ctx,
                    deal=deal,
                    requested_role=role,
                )

                existing_approved = list(proposal.approvals.filter(decision='APPROVED'))

                if not existing_approved:
                    # ---------------------------------------------------------
                    # FIRST APPROVAL -> PARTIALLY_APPROVED
                    # ---------------------------------------------------------
                    ProposalApproval.objects.create(
                        proposal=proposal,
                        approver=actor_ctx.user,
                        approval_role=chosen_role,
                        decision='APPROVED',
                        note=note,
                    )
                    proposal.status = ProposalStatus.PARTIALLY_APPROVED
                    proposal.revision += 1
                    proposal.save(update_fields=['status', 'revision'])

                    # Emit OutboxEvent for partial approval
                    outbox_payload = {
                        'proposal_id': str(proposal.id),
                        'run_id': str(proposal.run_id) if proposal.run_id else None,
                        'action_key': proposal.action_key,
                        'approver_id': actor_ctx.user_id,
                        'approval_role': str(chosen_role),
                        'status': ProposalStatus.PARTIALLY_APPROVED.value,
                    }
                    OutboxEvent.objects.create(
                        business_key=f"run:{proposal.run_id}:proposal:{proposal.id}",
                        event_type="PROPOSAL_PARTIALLY_APPROVED",
                        schema_version="1.0.0",
                        producer="django_control_plane",
                        payload=outbox_payload,
                        payload_hash=canonical_json_hash(outbox_payload),
                        redaction_class="STRICT_PII",
                        status=OutboxStatus.PENDING,
                    )

                    return {
                        'status': ProposalStatus.PARTIALLY_APPROVED.value,
                        'is_partially_approved': True,
                        'proposal_id': str(proposal.id),
                        'run_id': str(proposal.run_id) if proposal.run_id else None,
                        'approval_role': str(chosen_role),
                        'approver_id': actor_ctx.user_id,
                        'revision': proposal.revision,
                        'message': (
                            f"Proposal partially approved by {chosen_role}. "
                            f"Awaiting second counter-party approval."
                        ),
                        'success': True,
                    }

                else:
                    # ---------------------------------------------------------
                    # SECOND APPROVAL -> APPROVED & CLAIM_AND_EXECUTE
                    # ---------------------------------------------------------
                    prior = existing_approved[0]

                    # Strict identity separation check
                    if prior.approver_id == actor_ctx.user_id:
                        raise InvariantViolationError(
                            f"INVAR-P10-01/INVAR-P10-03: User {actor_ctx.user_id} has already signed as {prior.approval_role}. "
                            f"An independent second approver is strictly required."
                        )

                    # Role complementarity check
                    if prior.approval_role == ApprovalRole.CHIEF.value and chosen_role not in (
                        ApprovalRole.RECORD_OWNER,
                        ApprovalRole.ADMIN,
                    ):
                        raise InvariantViolationError(
                            f"Second approval must be RECORD_OWNER or ADMIN when first was CHIEF (got {chosen_role})."
                        )
                    if prior.approval_role == ApprovalRole.RECORD_OWNER.value and chosen_role not in (
                        ApprovalRole.CHIEF,
                        ApprovalRole.ADMIN,
                    ):
                        raise InvariantViolationError(
                            f"Second approval must be CHIEF or ADMIN when first was RECORD_OWNER (got {chosen_role})."
                        )

                    ProposalApproval.objects.create(
                        proposal=proposal,
                        approver=actor_ctx.user,
                        approval_role=chosen_role,
                        decision='APPROVED',
                        note=note,
                    )

                    proposal.claimed_by = actor_ctx.user
                    proposal.claimed_at = now
                    proposal.approved_by = actor_ctx.user
                    proposal.status = ProposalStatus.APPROVED
                    proposal.revision += 1
                    proposal.save(update_fields=['claimed_by', 'claimed_at', 'approved_by', 'status', 'revision'])

                    # Emit OutboxEvent for proposal approval completion
                    outbox_payload = {
                        'proposal_id': str(proposal.id),
                        'run_id': str(proposal.run_id) if proposal.run_id else None,
                        'action_key': proposal.action_key,
                        'approver_id': actor_ctx.user_id,
                        'approval_role': str(chosen_role),
                        'status': ProposalStatus.APPROVED.value,
                    }
                    OutboxEvent.objects.create(
                        business_key=f"run:{proposal.run_id}:proposal:{proposal.id}",
                        event_type="PROPOSAL_APPROVED",
                        schema_version="1.0.0",
                        producer="django_control_plane",
                        payload=outbox_payload,
                        payload_hash=canonical_json_hash(outbox_payload),
                        redaction_class="STRICT_PII",
                        status=OutboxStatus.PENDING,
                    )

                    # Delegate to Execution Ledger
                    execution_result = claim_and_execute(
                        proposal_id=proposal.id,
                        idempotency_key=idempotency_key,
                        actor_context=actor_ctx,
                    )

            else:
                # -------------------------------------------------------------
                # SINGLE-APPROVAL BRANCH (Ordinary Proposals)
                # -------------------------------------------------------------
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

                # Zombie claim check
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

                # Record single-approval digital signature
                sig_role = role or (ApprovalRole.ADMIN if is_admin(actor_ctx) else ApprovalRole.CHIEF)
                ProposalApproval.objects.create(
                    proposal=proposal,
                    approver=actor_ctx.user,
                    approval_role=sig_role,
                    decision='APPROVED',
                    note=note,
                )

                proposal.claimed_by = actor_ctx.user
                proposal.claimed_at = now
                proposal.approved_by = actor_ctx.user
                proposal.status = ProposalStatus.APPROVED
                proposal.revision += 1
                proposal.save(update_fields=['claimed_by', 'claimed_at', 'approved_by', 'status', 'revision'])

                execution_result = claim_and_execute(
                    proposal_id=proposal.id,
                    idempotency_key=idempotency_key,
                    actor_context=actor_ctx,
                )

        # Step 8: Resume Sidecar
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
        execution_result['is_partially_approved'] = False
        return execution_result

    def reject(
        self,
        proposal_id: Union[str, uuid.UUID],
        actor: Union[Any, ActorContext],
        rejection_reason: str = '',
        role: Optional[Union[ApprovalRole, str]] = None,
        note: str = '',
        expected_revision: Optional[int] = None,
    ) -> Dict[str, Any]:
        """
        Fast-fail rejection handler for ActionProposals (INVAR-P10-02).
        A single rejection by Chief, Record Owner, or Admin immediately terminates the proposal.
        """
        actor_ctx = resolve_actor_context(actor)

        if not rejection_reason or not rejection_reason.strip() or len(rejection_reason.strip()) < 10:
            raise InvalidRejectionReason("Rejection reason must be at least 10 non-whitespace characters.")

        with transaction.atomic():
            try:
                proposal = (
                    ActionProposal.objects.select_for_update()
                    .select_related('run')
                    .get(id=proposal_id)
                )
            except ActionProposal.DoesNotExist:
                raise ProposalNotClaimable(f"ActionProposal {proposal_id} does not exist.")

            # Optimistic locking check (INVAR-P10-06)
            if expected_revision is not None and proposal.revision != expected_revision:
                raise RevisionConflict(
                    f"Stale revision on proposal {proposal.id}: expected {expected_revision}, "
                    f"current {proposal.revision}.",
                    expected_revision=expected_revision,
                    current_revision=proposal.revision,
                )

            if proposal.status == ProposalStatus.REJECTED:
                return {
                    'status': ProposalStatus.REJECTED.value,
                    'proposal_id': str(proposal.id),
                    'run_id': str(proposal.run_id) if proposal.run_id else None,
                    'rejection_reason': proposal.rejection_reason,
                    'success': True,
                    'meta': {'replayed': True, 'cached': True},
                }

            if proposal.status not in REJECTABLE_STATUSES:
                raise ProposalNotClaimable(
                    f"Proposal {proposal.id} is in status '{proposal.status}' and cannot be rejected."
                )

            deal = resolve_target_deal(proposal)
            deal_owner_id = getattr(deal, 'owner_id', None)
            is_owner = deal_owner_id is not None and actor_ctx.user_id == deal_owner_id
            is_admin_user = is_admin(actor_ctx)
            is_chief_user = is_chief(actor_ctx)

            proposal_dept_id = resolve_proposal_department_id(proposal)
            if is_chief_user and not is_admin_user:
                if (
                    actor_ctx.department_id is not None
                    and proposal_dept_id is not None
                    and proposal_dept_id != actor_ctx.department_id
                ):
                    is_chief_user = False

            if not (is_owner or is_chief_user or is_admin_user):
                raise InsufficientPermission(
                    f"Actor '{actor_ctx.username}' lacks permission to reject this proposal."
                )

            # Determine rejection role
            if role is not None:
                chosen_role = role.value if hasattr(role, 'value') else str(role)
            elif is_chief_user and not is_owner:
                chosen_role = ApprovalRole.CHIEF
            elif is_owner:
                chosen_role = ApprovalRole.RECORD_OWNER
            elif is_admin_user:
                chosen_role = ApprovalRole.ADMIN
            else:
                chosen_role = ApprovalRole.CHIEF

            # Record digital signature record
            existing_signature = proposal.approvals.filter(approver=actor_ctx.user).first()
            if existing_signature:
                existing_signature.decision = 'REJECTED'
                existing_signature.note = note or rejection_reason
                existing_signature.save(update_fields=['decision', 'note'])
            else:
                ProposalApproval.objects.create(
                    proposal=proposal,
                    approver=actor_ctx.user,
                    approval_role=chosen_role,
                    decision='REJECTED',
                    note=note or rejection_reason,
                )

            now = timezone.now()
            proposal.status = ProposalStatus.REJECTED
            proposal.rejection_reason = rejection_reason
            proposal.rejected_by = actor_ctx.user
            proposal.resolved_at = now
            proposal.revision += 1
            proposal.save(update_fields=[
                'status',
                'rejection_reason',
                'rejected_by',
                'resolved_at',
                'revision',
            ])

            if proposal.run:
                proposal.run.status = RunStatus.BLOCKED
                proposal.run.save(update_fields=['status'])

            # Emit OutboxEvent for rejection
            outbox_payload = {
                'proposal_id': str(proposal.id),
                'run_id': str(proposal.run_id) if proposal.run_id else None,
                'action_key': proposal.action_key,
                'rejected_by_id': actor_ctx.user_id,
                'rejection_reason': rejection_reason,
                'status': ProposalStatus.REJECTED.value,
            }
            OutboxEvent.objects.create(
                business_key=f"run:{proposal.run_id}:proposal:{proposal.id}",
                event_type="PROPOSAL_REJECTED",
                schema_version="1.0.0",
                producer="django_control_plane",
                payload=outbox_payload,
                payload_hash=canonical_json_hash(outbox_payload),
                redaction_class="STRICT_PII",
                status=OutboxStatus.PENDING,
            )

        # Resume Sidecar on rejection
        if self.sidecar_client is not None:
            try:
                resume_dto = AgentRunResumeRequestDTO(
                    run_id=proposal.run_id,
                    proposal_id=proposal.id,
                    tool_call_id=proposal.tool_call_id,
                    decision="REJECTED",
                    ledger_status=None,
                    result_payload=None,
                    rejection_reason=rejection_reason,
                )
                self.sidecar_client.resume_run(
                    run_id=proposal.run_id,
                    resume_payload=resume_dto,
                )
            except Exception as exc:
                logger.warning(
                    "SidecarClient.resume_run error on reject for run %s: %s",
                    proposal.run_id,
                    exc,
                )

        return {
            'status': ProposalStatus.REJECTED.value,
            'proposal_id': str(proposal.id),
            'run_id': str(proposal.run_id) if proposal.run_id else None,
            'rejection_reason': rejection_reason,
            'success': True,
            'message': f"Proposal rejected by {chosen_role} ({actor_ctx.username}).",
        }
