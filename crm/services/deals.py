"""
Deal Domain Service (WP2).
Enforces Invariants: DEAL-01, DEAL-02, DEAL-03, DEAL-04, DEAL-05, PERM-01, PERM-02, PERM-03.
"""
from typing import Any, Dict, Optional
from django.db import transaction
from django.db.models import Q
from django.utils.formats import date_format
from django.utils.translation import gettext as _
from common.utils.helpers import get_now, get_today
from crm.models import ClosingReason, Deal, Payment, Stage
from crm.services.dto import (
    ActorContext,
    CommandResult,
    EntityNotFoundError,
    InvariantViolationError,
    PermissionDeniedError,
    StaleRevisionError,
    UpdateDealDTO,
    UpdateDealStageDTO,
    check_actor_permission,
    get_revision,
)


def update_deal_stage(actor: ActorContext, dto: UpdateDealStageDTO) -> CommandResult:
    """
    Transitions Deal to target Stage.
    Enforces DEAL-01: Entering success_stage never generates Payment, never marks RECEIVED.
    Enforces DEAL-04: Target stage must belong to Deal's department.
    Enforces DEAL-05: stages_dates updated via change_stage_data, workflow log prepended.
    Enforces PERM-01, PERM-02, PERM-03: DB-resolved permission checks.
    """
    with transaction.atomic():
        try:
            deal = Deal.objects.select_for_update().get(id=dto.deal_id)
        except Deal.DoesNotExist:
            raise EntityNotFoundError(f"Deal {dto.deal_id} does not exist.")

        if not check_actor_permission(actor, deal):
            raise PermissionDeniedError("PERM-03: Actor does not have permission to modify this Deal.")

        current_rev = get_revision(deal)
        if dto.expected_revision and dto.expected_revision != current_rev:
            raise StaleRevisionError(
                f"Stale revision on Deal {dto.deal_id}. Expected {dto.expected_revision}, got {current_rev}."
            )

        try:
            target_stage = Stage.objects.get(id=dto.target_stage_id)
        except Stage.DoesNotExist:
            raise EntityNotFoundError(f"Stage {dto.target_stage_id} does not exist.")

        # Enforce DEAL-04: Target stage must match deal department
        if target_stage.department_id != deal.department_id:
            raise InvariantViolationError(
                f"DEAL-04: Target stage {target_stage.id} (department={target_stage.department_id}) "
                f"does not belong to Deal department {deal.department_id}."
            )

        # Skip mutation if stage is already the same
        if deal.stage_id == target_stage.id:
            return CommandResult(
                success=True,
                data={
                    'deal_id': deal.id,
                    'stage_id': deal.stage_id,
                    'stages_dates': deal.stages_dates,
                    'active': deal.active,
                },
                message=_("Deal stage is already current."),
                revision=current_rev,
            )

        # Enforce DEAL-05: stages_dates updated via change_stage_data, workflow prepended
        formatted_today = date_format(get_today(), format="SHORT_DATE_FORMAT", use_l10n=True)
        deal.stage = target_stage
        deal.change_stage_data(formatted_today)

        reason_str = f" ({dto.reason})" if dto.reason else ""
        deal.add_to_workflow(f"{_('Stage changed to')} {target_stage.name}{reason_str}")

        # Enforce DEAL-01: Entering success_stage NEVER automatically creates Payment,
        # and NEVER alters payment statuses.
        if target_stage.success_stage or getattr(target_stage, 'conditional_success_stage', False):
            deal.win_closing_date = get_now()
            deal.active = False
            # Verify no Payment creation or status mutation occurs here!

        deal.save()

    return CommandResult(
        success=True,
        data={
            'deal_id': deal.id,
            'stage_id': deal.stage_id,
            'stages_dates': deal.stages_dates,
            'win_closing_date': deal.win_closing_date.isoformat() if deal.win_closing_date else None,
            'active': deal.active,
        },
        message=_("Deal stage updated successfully."),
        revision=get_revision(deal),
    )


def close_deal(actor: ActorContext, dto: UpdateDealDTO) -> CommandResult:
    """
    Closes a Deal as won or lost.
    Enforces DEAL-02: Failure close purges payments with status in ['g','h','l'],
                      100% preserving payments with status='r' (RECEIVED).
    Enforces PERM-01, PERM-02, PERM-03.
    """
    with transaction.atomic():
        try:
            deal = Deal.objects.select_for_update().get(id=dto.deal_id)
        except Deal.DoesNotExist:
            raise EntityNotFoundError(f"Deal {dto.deal_id} does not exist.")

        if not check_actor_permission(actor, deal):
            raise PermissionDeniedError("PERM-03: Actor does not have permission to close this Deal.")

        current_rev = get_revision(deal)
        if dto.expected_revision and dto.expected_revision != current_rev:
            raise StaleRevisionError(
                f"Stale revision on Deal {dto.deal_id}. Expected {dto.expected_revision}, got {current_rev}."
            )

        now = get_now()
        today = get_today()
        formatted_today = date_format(today, format="SHORT_DATE_FORMAT", use_l10n=True)

        if dto.closing_reason_id:
            try:
                closing_reason = ClosingReason.objects.get(id=dto.closing_reason_id)
            except ClosingReason.DoesNotExist:
                raise EntityNotFoundError(f"ClosingReason {dto.closing_reason_id} does not exist.")

            deal.closing_reason = closing_reason
            deal.active = False
            deal.closing_date = today

            if closing_reason.success_reason:
                # Won closing
                success_stage = Stage.objects.filter(
                    success_stage=True,
                    department_id=deal.department_id
                ).first()
                if success_stage:
                    deal.stage = success_stage
                    deal.change_stage_data(formatted_today)
                deal.win_closing_date = now
                deal.add_to_workflow(f"{_('Deal closed as won')}: {closing_reason.name}")
            else:
                # Lost closing
                deal.add_to_workflow(f"{_('Deal closed as lost')}: {closing_reason.name}")

                # Enforce DEAL-02: Failure cleanup removes only non-received payments (status in ['g','h','l'])
                # status='r' (RECEIVED) is 100% preserved!
                Payment.objects.filter(deal=deal).exclude(status=Payment.RECEIVED).delete()
        elif dto.active is False:
            deal.active = False
            deal.closing_date = today
            deal.add_to_workflow(_("Deal deactivated."))

        deal.save()

    return CommandResult(
        success=True,
        data={
            'deal_id': deal.id,
            'active': deal.active,
            'closing_reason_id': deal.closing_reason_id,
            'closing_date': deal.closing_date.isoformat() if deal.closing_date else None,
            'is_won': bool(deal.closing_reason and deal.closing_reason.success_reason),
        },
        message=_("Deal closed successfully."),
        revision=get_revision(deal),
    )


def get_deal_department_id(deal: Any) -> int:
    """
    Returns the department ID associated with a Deal or Deal ID.
    Enforces DEAL-04 department boundary queries.
    """
    if isinstance(deal, Deal):
        return deal.department_id
    if isinstance(deal, int):
        deal_obj = Deal.objects.only('department_id').get(id=deal)
        return deal_obj.department_id
    if hasattr(deal, 'department_id'):
        return deal.department_id
    raise ValueError(f"Cannot resolve department ID from deal: {deal}")

