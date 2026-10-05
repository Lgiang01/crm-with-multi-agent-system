"""
Atomic Claim and Execution Engine for Execution Ledger (WP4).
Implements 9-step atomic execution workflow enforcing INVAR-03 and INVAR-04.
"""
import datetime
import logging
import uuid
from typing import Any, Dict, Optional
from django.db import transaction
from django.utils import timezone

from agent_runtime.dispatcher import invoke_domain_service, resolve_actor_context
from agent_runtime.models.action_proposal import ActionProposal
from agent_runtime.models.enums import LedgerStatus, OutboxStatus, PolicyVerdict, ProposalStatus, RunStatus
from agent_runtime.models.outbox_event import OutboxEvent
from agent_runtime.models.tool_invocation import ToolInvocation
from crm.services.dto import (
    ActorContext,
    EntityNotFoundError,
    InvariantViolationError,
    PermissionDeniedError,
    StaleRevisionError,
)
from agent_runtime.kill_switch import KillSwitchActiveError, is_control_plane_enabled
from .exceptions import (
    AlreadyClaimed,
    AmbiguousExecutionError,
    ConflictError,
    ProposalNotApproved,
)
from .idempotency import (
    canonical_json_hash,
    check_idempotency_replay,
    format_cached_result,
)

logger = logging.getLogger(__name__)


def claim_and_execute(
    proposal_id: Any,
    idempotency_key: Optional[str] = None,
    actor_context: Optional[Any] = None,
) -> Dict[str, Any]:
    """
    Executes a 9-step atomic claim and domain service execution process.

    Step 1: Check idempotency prior to row lock (if COMPLETED -> return cached result with meta.replayed=True).
    Step 2: transaction.atomic() + select_for_update() row lock on ActionProposal.
    Step 3: Verify proposal.status (APPROVED or ALLOW_BOUNDED).
    Step 4: Check for zombie claim or active EXECUTING claim.
    Step 5: Create/lease ToolInvocation in CLAIMED state with claim_token and claim_expires_at (30s).
    Step 6: Delegate execution to Phase 02 Domain Services via dispatcher.
    Step 7: Compute SHA-256 result_hash.
    Step 8: Create OutboxEvent in the SAME transaction.atomic() (INVAR-04).
    Step 9: Update ToolInvocation = COMPLETED, ActionProposal = EXECUTED (or COMPLETED).

    Returns:
        Dict[str, Any] containing execution status, result_payload, result_hash, outbox_event_id, and metadata.
    """
    if not is_control_plane_enabled():
        raise KillSwitchActiveError("Control Plane is disabled via kill switch (CONTROL_PLANE_ENABLED=False).")

    # Bước 1: Check idempotency trước khóa dòng (nếu đã COMPLETED -> trả cached result với meta.replayed=true)
    is_replayed, invocation = check_idempotency_replay(proposal_id, idempotency_key=idempotency_key)
    if is_replayed and invocation is not None:
        return format_cached_result(invocation)

    # Check expiration prior to atomic block so status update persists
    proposal_peek = ActionProposal.objects.filter(id=proposal_id).first()
    if proposal_peek is None:
        raise ProposalNotApproved(f"ActionProposal {proposal_id} does not exist.")
    if proposal_peek.expires_at and proposal_peek.expires_at <= timezone.now():
        ActionProposal.objects.filter(id=proposal_id).update(status=ProposalStatus.EXPIRED)
        raise ProposalNotApproved(f"Proposal {proposal_id} has expired at {proposal_peek.expires_at}.")

    # Bước 2: transaction.atomic() + select_for_update() khóa dòng ActionProposal
    with transaction.atomic():
        try:
            proposal = ActionProposal.objects.select_for_update().select_related('run').get(id=proposal_id)
        except ActionProposal.DoesNotExist:
            raise ProposalNotApproved(f"ActionProposal {proposal_id} does not exist.")

        # Re-check idempotency under row lock to handle concurrent double-click race
        existing_inv = ToolInvocation.objects.select_for_update().filter(proposal=proposal).first()
        if existing_inv and existing_inv.status == LedgerStatus.COMPLETED:
            return format_cached_result(existing_inv)

        if proposal.status == ProposalStatus.EXECUTED:
            if existing_inv:
                return format_cached_result(existing_inv)

        # Bước 3: Verify proposal.status (APPROVED hoặc ALLOW_BOUNDED)
        is_approved = (
            proposal.status == ProposalStatus.APPROVED
            or proposal.status == 'ALLOW_BOUNDED'
            or proposal.policy_decisions.filter(verdict=PolicyVerdict.ALLOW_BOUNDED).exists()
        )
        if not is_approved:
            raise ProposalNotApproved(
                f"Proposal {proposal.id} is in status '{proposal.status}' (expected APPROVED or ALLOW_BOUNDED)."
            )

        now = timezone.now()

        # Bước 4: Kiểm tra zombie claim hoặc đang EXECUTING
        if existing_inv is not None:
            if existing_inv.status == LedgerStatus.CLAIMED:
                if existing_inv.claim_expires_at and existing_inv.claim_expires_at > now:
                    raise AlreadyClaimed(
                        f"Proposal {proposal.id} is actively claimed by token {existing_inv.claim_token} "
                        f"until {existing_inv.claim_expires_at}.",
                        claim_token=existing_inv.claim_token,
                        expires_at=existing_inv.claim_expires_at,
                    )
                # Zombie claim detected: claim_expires_at <= now, reclaim below.
                logger.warning(
                    "Zombie claim detected for proposal %s with token %s (expired at %s). Recovering claim.",
                    proposal.id,
                    existing_inv.claim_token,
                    existing_inv.claim_expires_at
                )
            elif existing_inv.status == LedgerStatus.NEEDS_ATTENTION:
                raise AmbiguousExecutionError(
                    f"Proposal {proposal.id} has invocation in NEEDS_ATTENTION state and cannot be claimed automatically."
                )

        # Bước 5: Tạo ToolInvocation ở trạng thái CLAIMED kèm claim_token và claim_expires_at (30s timeout)
        claim_token = uuid.uuid4().hex
        claim_expires_at = now + datetime.timedelta(seconds=30)

        if existing_inv is not None:
            tool_invocation = existing_inv
            tool_invocation.claim_token = claim_token
            tool_invocation.claim_expires_at = claim_expires_at
            tool_invocation.status = LedgerStatus.CLAIMED
            tool_invocation.error_message = ''
            tool_invocation.save(update_fields=['claim_token', 'claim_expires_at', 'status', 'error_message'])
        else:
            tool_invocation = ToolInvocation.objects.create(
                run=proposal.run,
                proposal=proposal,
                tool_call_id=proposal.tool_call_id,
                claim_token=claim_token,
                claim_expires_at=claim_expires_at,
                command_name=proposal.action_key,
                status=LedgerStatus.CLAIMED,
            )

        # Update run status to EXECUTING if not already terminal
        if proposal.run.status not in (RunStatus.COMPLETED, RunStatus.CANCELLED, RunStatus.BLOCKED):
            proposal.run.status = RunStatus.EXECUTING
            proposal.run.save(update_fields=['status', 'updated_at'])

        # Bước 6: Ủy quyền gọi Phase 02 Domain Services qua adapter/dispatcher
        if actor_context is None:
            actor = ActorContext.from_user(proposal.run.actor)
        else:
            actor = resolve_actor_context(actor_context)

        call_input = dict(proposal.sanitized_input or {})
        if idempotency_key and 'idempotency_key' not in call_input:
            call_input['idempotency_key'] = idempotency_key
        if proposal.target_object_id and 'target_id' not in call_input:
            call_input['target_id'] = proposal.target_object_id
            if 'lead_id' not in call_input and proposal.target_content_type and proposal.target_content_type.model == 'lead':
                call_input['lead_id'] = proposal.target_object_id

        # Capture pre-execution target field snapshot for post-execution audit diff (Bug #6)
        before_snapshot: Optional[Dict[str, Any]] = None
        if proposal.target_content_type and proposal.target_object_id:
            try:
                model_cls = proposal.target_content_type.model_class()
                target_obj = model_cls.objects.filter(pk=proposal.target_object_id).first() if model_cls else None
                if target_obj is not None:
                    raw_changes = call_input.get('changes') if isinstance(call_input.get('changes'), dict) else (
                        call_input.get('fields') if isinstance(call_input.get('fields'), dict) else proposal.sanitized_input
                    )
                    if isinstance(raw_changes, dict):
                        before_snapshot = {}
                        for k in raw_changes.keys():
                            if hasattr(target_obj, k):
                                val = getattr(target_obj, k)
                                if hasattr(val, 'pk'):
                                    val = val.pk
                                elif isinstance(val, (datetime.date, datetime.datetime, uuid.UUID)):
                                    val = str(val)
                                before_snapshot[k] = val
                            elif hasattr(target_obj, f"{k}_id"):
                                before_snapshot[k] = getattr(target_obj, f"{k}_id")
                            else:
                                before_snapshot[k] = None
            except (AttributeError, LookupError, ValueError, TypeError) as exc:
                logger.debug("Could not capture before_snapshot for proposal %s: %s", proposal.id, exc)
                before_snapshot = None

        try:
            domain_result = invoke_domain_service(
                command_name=proposal.action_key,
                sanitized_input=call_input,
                actor_context=actor,
            )
        except (StaleRevisionError, InvariantViolationError, PermissionDeniedError, EntityNotFoundError) as err:
            logger.error("Domain service conflict error for proposal %s: %s", proposal.id, err)
            raise ConflictError(f"Domain invariant/conflict error: {err}") from err
        except Exception as exc:
            logger.error("Unexpected domain service execution error for proposal %s: %s", proposal.id, exc)
            raise AmbiguousExecutionError(f"Ambiguous domain execution failure: {exc}") from exc

        # Bước 7: Tính SHA-256 result_hash
        result_hash = canonical_json_hash(domain_result)

        # Bước 8: Tạo OutboxEvent trong CÙNG transaction.atomic() (INVAR-04)
        outbox_payload = {
            'run_id': str(proposal.run.id),
            'proposal_id': str(proposal.id),
            'tool_call_id': proposal.tool_call_id,
            'action_key': proposal.action_key,
            'result_hash': result_hash,
            'result': domain_result,
        }
        if before_snapshot is not None:
            outbox_payload['before_snapshot'] = before_snapshot
        outbox_event = OutboxEvent.objects.create(
            business_key=f"run:{proposal.run.id}:proposal:{proposal.id}",
            event_type="proposal.executed",
            schema_version="1.0.0",
            producer="django_control_plane",
            payload=outbox_payload,
            payload_hash=canonical_json_hash(outbox_payload),
            redaction_class="STRICT_PII",
            status=OutboxStatus.PENDING,
        )

        # Bước 9: Cập nhật ToolInvocation = COMPLETED, ActionProposal = EXECUTED (hoặc COMPLETED)
        completed_timestamp = timezone.now()
        tool_invocation.status = LedgerStatus.COMPLETED
        tool_invocation.result_payload = domain_result
        tool_invocation.result_payload_hash = result_hash
        tool_invocation.outbox_event = outbox_event
        tool_invocation.completed_at = completed_timestamp
        tool_invocation.save(update_fields=[
            'status',
            'result_payload',
            'result_payload_hash',
            'outbox_event',
            'completed_at',
        ])

        proposal.status = ProposalStatus.EXECUTED
        proposal.resolved_at = completed_timestamp
        proposal.save(update_fields=['status', 'resolved_at'])

        if proposal.run.status == RunStatus.EXECUTING:
            has_pending_siblings = (
                proposal.run.proposals.exclude(id=proposal.id)
                .filter(status=ProposalStatus.PROPOSED)
                .exists()
            )
            if has_pending_siblings:
                proposal.run.status = RunStatus.WAITING_HUMAN
                proposal.run.save(update_fields=['status', 'updated_at'])
            else:
                proposal.run.status = RunStatus.COMPLETED
                proposal.run.completed_at = completed_timestamp
                proposal.run.save(update_fields=['status', 'completed_at', 'updated_at'])

        return {
            'status': tool_invocation.status,
            'success': True,
            'result': tool_invocation.result_payload,
            'result_payload': tool_invocation.result_payload,
            'result_hash': tool_invocation.result_payload_hash,
            'result_payload_hash': tool_invocation.result_payload_hash,
            'outbox_event_id': str(outbox_event.event_id),
            'invocation_id': str(tool_invocation.id),
            'meta': {
                'replayed': False,
                'cached': False,
                'claim_token': claim_token,
                'completed_at': completed_timestamp.isoformat(),
            },
        }
