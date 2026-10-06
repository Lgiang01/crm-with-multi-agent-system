"""
Deal Guidance Domain Service (Phase 10 WP3).
Enforces:
- INVAR-P10-01: Zero DB Mutations on Deal Summary & Next Step Drafts (Read-only operations)
- INVAR-P10-03: Server-Side Authoritative Classification for Stage Proposals
- INVAR-P10-05: Pessimistic Row-Locking on Deal & ActionProposal mutations
- INVAR-P10-06: Stale Revision Detection (HTTP 409 Conflict)
- DEAL-01: Won closing preserves existing payments without auto-creating new ones
- DEAL-02: Lost closing preserves received payments ('r') and liquidates scheduled ('g','h','l')
"""

import hashlib
import logging
import uuid
from typing import Any, Dict, Optional, Union

from django.contrib.auth import get_user_model
from django.contrib.contenttypes.models import ContentType
from django.db import transaction
from django.utils import timezone

from agent_runtime.dto.deal_guidance_dtos import (
    DealCloseProposalDTO,
    DealStageProposalDTO,
    DealSummaryDTO,
    NextStepDraftDTO,
)
from agent_runtime.models import (
    ActionProposal,
    AgentRun,
    ProposalStatus,
    RiskTier,
    RunStatus,
    StageClassification,
)
from agent_runtime.policy.actor_context import ActorContext, check_actor_permission
from agent_runtime.services.deal_stage_classification import (
    classify_deal_stage,
    requires_dual_approval,
    validate_stage_transition,
)
from crm.models import ClosingReason, Deal, Payment, Stage
from crm.services.dto import (
    EntityNotFoundError,
    PermissionDeniedError,
    StaleRevisionError,
    get_revision,
)

logger = logging.getLogger(__name__)
User = get_user_model()


def resolve_actor_context(actor: Union[Any, ActorContext]) -> ActorContext:
    """Normalizes User or ActorContext into an ActorContext."""
    if isinstance(actor, ActorContext):
        return actor
    return ActorContext.from_user(actor)


def get_deal_summary(deal_id: int, actor: Any) -> DealSummaryDTO:
    """
    Read-only snapshot of a Deal for AI Sidecar and UI rendering (INVAR-P10-01).
    Guarantees ZERO database mutations on Deal, Payments, or any CRM entity.
    """
    actor_ctx = resolve_actor_context(actor)

    try:
        deal = (
            Deal.objects.select_related('stage', 'closing_reason', 'owner', 'currency')
            .get(id=deal_id)
        )
    except Deal.DoesNotExist:
        raise EntityNotFoundError(f"Deal with ID {deal_id} does not exist.")

    if not check_actor_permission(actor_ctx, deal):
        raise PermissionDeniedError(
            f"Actor '{actor_ctx.username}' does not have permission to view Deal {deal_id}."
        )

    # Compute payment metrics strictly read-only
    received_count = Payment.objects.filter(deal=deal, status=Payment.RECEIVED).count()
    scheduled_count = Payment.objects.filter(
        deal=deal,
        status__in=[Payment.GUARANTEED, Payment.HIGH_PROBABILITY, Payment.LOW_PROBABILITY],
    ).count()

    # Workflow history lines
    workflow_lines = [
        line.strip() for line in (deal.workflow or "").splitlines() if line.strip()
    ]

    return DealSummaryDTO(
        deal_id=deal.id,
        name=deal.name,
        ticket=deal.ticket or None,
        department_id=deal.department_id,
        owner_id=deal.owner_id,
        owner_name=deal.owner.get_full_name() or deal.owner.username if deal.owner else None,
        current_stage_id=deal.stage_id if deal.stage_id is not None else 0,
        current_stage_name=deal.stage.name if deal.stage else "No Stage",
        amount=float(deal.amount) if deal.amount is not None else None,
        currency=deal.currency.name if deal.currency else "USD",
        active=deal.active,
        win_closing_date=deal.win_closing_date,
        closing_date=deal.closing_date,
        closing_reason_id=deal.closing_reason_id,
        closing_reason_name=deal.closing_reason.name if deal.closing_reason else None,
        created_at=deal.creation_date,
        workflow=workflow_lines,
        received_payments_count=received_count,
        scheduled_payments_count=scheduled_count,
    )


def create_next_step_draft(
    deal_id: int,
    actor: Any,
    draft_data: Dict[str, Any],
) -> NextStepDraftDTO:
    """
    Generates an AI next-step draft recommendation for Deal reps.
    Strictly read-only with ZERO database mutations (INVAR-P10-01).
    Enforces is_draft=True and human_verification_required=True.
    """
    actor_ctx = resolve_actor_context(actor)

    try:
        deal = Deal.objects.get(id=deal_id)
    except Deal.DoesNotExist:
        raise EntityNotFoundError(f"Deal with ID {deal_id} does not exist.")

    if not check_actor_permission(actor_ctx, deal):
        raise PermissionDeniedError(
            f"Actor '{actor_ctx.username}' does not have permission to view Deal {deal_id}."
        )

    proposed_action = (
        draft_data.get('proposed_action')
        or draft_data.get('action')
        or 'SCHEDULE_NEXT_STEP'
    )
    rec_step = (
        draft_data.get('recommended_step')
        or draft_data.get('recommended_next_step')
        or draft_data.get('next_step')
        or 'Review opportunity terms and follow up with decision maker.'
    )
    rationale = (
        draft_data.get('rationale')
        or 'AI proposal synthesized from recent pipeline interactions.'
    )
    confidence = float(draft_data.get('confidence', 0.85))
    citations = draft_data.get('citations') or []
    key_assumptions = draft_data.get('key_assumptions') or []

    return NextStepDraftDTO(
        deal_id=deal.id,
        proposed_action=proposed_action,
        recommended_step=rec_step,
        rationale=rationale,
        confidence=confidence,
        citations=citations,
        key_assumptions=key_assumptions,
        is_draft=True,
        human_verification_required=True,
    )


def create_deal_stage_proposal(
    deal_id: int,
    target_stage_id: int,
    actor: Any,
    reason: str,
    client_context: Optional[Dict[str, Any]] = None,
) -> ActionProposal:
    """
    Creates an ActionProposal to transition Deal to a target Stage.
    Enforces:
    - Pessimistic row locking on Deal via select_for_update() inside transaction.atomic() (INVAR-P10-05).
    - Optimistic revision checking via Deal microsecond hash (INVAR-P10-06).
    - Server-side authoritative stage classification (INVAR-P10-02/INVAR-P10-03).
    - DEAL-04 department boundary matching.
    - Sets requires_dual_approval=True and risk_tier='CRITICAL' if terminal/conditional success stage.
    """
    client_ctx = client_context or {}
    actor_ctx = resolve_actor_context(actor)

    with transaction.atomic():
        try:
            deal = Deal.objects.select_for_update().get(id=deal_id)
        except Deal.DoesNotExist:
            raise EntityNotFoundError(f"Deal with ID {deal_id} does not exist.")

        if not check_actor_permission(actor_ctx, deal):
            raise PermissionDeniedError(
                f"Actor '{actor_ctx.username}' does not have permission to propose stage changes for Deal {deal_id}."
            )

        current_rev = get_revision(deal)
        expected_rev = client_ctx.get('expected_revision')
        if expected_rev and expected_rev != current_rev:
            raise StaleRevisionError(
                f"Stale revision on Deal {deal_id}. Expected {expected_rev}, current {current_rev}."
            )

        try:
            target_stage = Stage.objects.get(id=target_stage_id)
        except Stage.DoesNotExist:
            raise EntityNotFoundError(f"Target stage with ID {target_stage_id} does not exist.")

        # Validate stage transition invariants (DEAL-04 and non-identical stage)
        validate_stage_transition(deal, target_stage, actor_ctx)

        # Server-side authoritative classification
        classification = classify_deal_stage(target_stage)
        dual_appr = requires_dual_approval(classification)
        risk_tier = RiskTier.CRITICAL if dual_appr else RiskTier.HIGH

        # Validate proposal DTO
        dto = DealStageProposalDTO(
            deal_id=deal.id,
            current_stage_id=deal.stage_id if deal.stage_id is not None else 0,
            target_stage_id=target_stage.id,
            reason=reason,
            proposed_classification=classification,
            requires_dual_approval=dual_appr,
            risk_tier=risk_tier,
            citations=client_ctx.get('citations', []),
            is_draft=True,
            human_verification_required=True,
        )

        sanitized_input = {
            'deal_id': deal.id,
            'current_stage_id': deal.stage_id,
            'target_stage_id': target_stage.id,
            'expected_revision': current_rev,
            'reason': reason,
            'classification': classification.value,
            'requires_dual_approval': dual_appr,
        }

        # Resolve or create AgentRun
        run = None
        if 'run' in client_ctx and isinstance(client_ctx['run'], AgentRun):
            run = client_ctx['run']
        elif 'run_id' in client_ctx:
            run = AgentRun.objects.filter(id=client_ctx['run_id']).first()

        if run is None:
            actor_user = getattr(actor_ctx, 'user', None) or User.objects.filter(id=actor_ctx.user_id).first()
            run = AgentRun.objects.create(
                actor=actor_user,
                department_id=deal.department_id,
                target_content_type=ContentType.objects.get_for_model(Deal),
                target_object_id=str(deal.id),
                target_revision=current_rev,
                status=RunStatus.WAITING_HUMAN,
                idempotency_key_hash=hashlib.sha256(
                    f"deal_stage_prop:{deal.id}:{target_stage.id}:{timezone.now().isoformat()}:{uuid.uuid4().hex}".encode()
                ).hexdigest(),
            )

        tool_call_id = client_ctx.get('tool_call_id') or f"call_{uuid.uuid4().hex[:12]}"
        evidence_ids = client_ctx.get('evidence_ids') or client_ctx.get('evidence_revision_ids') or []

        proposal = ActionProposal.objects.create(
            run=run,
            tool_call_id=tool_call_id,
            action_key='CRM_UPDATE_DEAL_STAGE',
            risk_tier=risk_tier,
            sanitized_input=sanitized_input,
            target_content_type=ContentType.objects.get_for_model(Deal),
            target_object_id=str(deal.id),
            target_revision=current_rev,
            evidence_revision_ids=evidence_ids,
            status=ProposalStatus.PROPOSED,
        )

    return proposal


def create_deal_close_proposal(
    deal_id: int,
    success_reason: bool,
    close_reason_id: int,
    actor: Any,
    reason: str,
    client_context: Optional[Dict[str, Any]] = None,
) -> ActionProposal:
    """
    Creates an ActionProposal to close a Deal as won or lost.
    Enforces:
    - Pessimistic row locking on Deal via select_for_update() inside transaction.atomic() (INVAR-P10-05).
    - Strictly sets requires_dual_approval=True and risk_tier='CRITICAL' (INVAR-P10-03 & INVAR-P10-06).
    - Preserves payment integrity plan (DEAL-01 & DEAL-02).
    """
    client_ctx = client_context or {}
    actor_ctx = resolve_actor_context(actor)

    with transaction.atomic():
        try:
            deal = Deal.objects.select_for_update().get(id=deal_id)
        except Deal.DoesNotExist:
            raise EntityNotFoundError(f"Deal with ID {deal_id} does not exist.")

        if not check_actor_permission(actor_ctx, deal):
            raise PermissionDeniedError(
                f"Actor '{actor_ctx.username}' does not have permission to propose closing Deal {deal_id}."
            )

        current_rev = get_revision(deal)
        expected_rev = client_ctx.get('expected_revision')
        if expected_rev and expected_rev != current_rev:
            raise StaleRevisionError(
                f"Stale revision on Deal {deal_id}. Expected {expected_rev}, current {current_rev}."
            )

        try:
            closing_reason = ClosingReason.objects.get(id=close_reason_id)
        except ClosingReason.DoesNotExist:
            raise EntityNotFoundError(f"ClosingReason with ID {close_reason_id} does not exist.")

        # Payment preservation accounting plan (DEAL-01, DEAL-02)
        if success_reason:
            preservation_plan = (
                "DEAL-01: Won closing never automatically creates Payment and preserves existing payment statuses."
            )
        else:
            preservation_plan = (
                "DEAL-02: Lost closing preserves all received payments (status='r') and liquidates scheduled payments (status in ['g', 'h', 'l'])."
            )

        # Validate with DTO
        dto = DealCloseProposalDTO(
            deal_id=deal.id,
            closing_reason_id=closing_reason.id,
            closing_reason_name=closing_reason.name,
            is_success_close=bool(success_reason),
            close_reason=reason,
            payment_preservation_plan=preservation_plan,
            requires_dual_approval=True,
            risk_tier=RiskTier.CRITICAL,
            citations=client_ctx.get('citations', []),
            is_draft=True,
            human_verification_required=True,
        )

        sanitized_input = {
            'deal_id': deal.id,
            'expected_revision': current_rev,
            'closing_reason_id': closing_reason.id,
            'closing_reason_name': closing_reason.name,
            'is_success_close': bool(success_reason),
            'success_reason': bool(success_reason),
            'close_reason': reason,
            'reason': reason,
            'payment_preservation_plan': preservation_plan,
            'requires_dual_approval': True,
            'active': False,
        }

        # Resolve or create AgentRun
        run = None
        if 'run' in client_ctx and isinstance(client_ctx['run'], AgentRun):
            run = client_ctx['run']
        elif 'run_id' in client_ctx:
            run = AgentRun.objects.filter(id=client_ctx['run_id']).first()

        if run is None:
            actor_user = getattr(actor_ctx, 'user', None) or User.objects.filter(id=actor_ctx.user_id).first()
            run = AgentRun.objects.create(
                actor=actor_user,
                department_id=deal.department_id,
                target_content_type=ContentType.objects.get_for_model(Deal),
                target_object_id=str(deal.id),
                target_revision=current_rev,
                status=RunStatus.WAITING_HUMAN,
                idempotency_key_hash=hashlib.sha256(
                    f"deal_close_prop:{deal.id}:{closing_reason.id}:{timezone.now().isoformat()}:{uuid.uuid4().hex}".encode()
                ).hexdigest(),
            )

        tool_call_id = client_ctx.get('tool_call_id') or f"call_{uuid.uuid4().hex[:12]}"
        evidence_ids = client_ctx.get('evidence_ids') or client_ctx.get('evidence_revision_ids') or []

        proposal = ActionProposal.objects.create(
            run=run,
            tool_call_id=tool_call_id,
            action_key='CRM_CLOSE_DEAL',
            risk_tier=RiskTier.CRITICAL,
            sanitized_input=sanitized_input,
            target_content_type=ContentType.objects.get_for_model(Deal),
            target_object_id=str(deal.id),
            target_revision=current_rev,
            evidence_revision_ids=evidence_ids,
            status=ProposalStatus.PROPOSED,
        )

    return proposal
