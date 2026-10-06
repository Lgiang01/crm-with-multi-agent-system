"""
Deal Stage Classification Domain Service (Phase 10 WP3).
Enforces Server-Side Authoritative Stage Classification and Governance Gating:
- INVAR-P10-02 / INVAR-P10-03: Server-Side Authoritative Classification (Zero Trust in Client/Sidecar Classification)
- INVAR-P10-04: Governance Equivalence of Conditional Success (Conditional Success == Success -> Dual-Approval & CRITICAL)
- DEAL-04: Target Stage Department Match (Stage must belong to Deal's department)
"""

import logging
from typing import Any, Optional, Union

from agent_runtime.models.enums import StageClassification
from agent_runtime.policy.actor_context import ActorContext, check_actor_permission
from crm.models import Deal, Stage
from crm.services.dto import (
    EntityNotFoundError,
    InvariantViolationError,
    PermissionDeniedError,
)

logger = logging.getLogger(__name__)


def classify_deal_stage(stage: Union[Stage, int]) -> StageClassification:
    """
    Authoritative server-side determination of stage governance classification (INVAR-P10-02, INVAR-P10-03).
    Directly queries database flags:
    - stage.success_stage -> StageClassification.SUCCESS_STAGE
    - stage.conditional_success_stage -> StageClassification.CONDITIONAL_SUCCESS_STAGE
    - otherwise -> StageClassification.ORDINARY

    Client/sidecar assertions are strictly rejected and never trusted.
    """
    if isinstance(stage, int):
        try:
            stage_obj = Stage.objects.get(id=stage)
        except Stage.DoesNotExist:
            raise EntityNotFoundError(f"Stage with ID {stage} does not exist.")
    elif isinstance(stage, Stage):
        stage_obj = stage
    else:
        raise ValueError(f"Expected Stage instance or integer ID, got {type(stage).__name__}")

    if bool(getattr(stage_obj, 'success_stage', False)):
        return StageClassification.SUCCESS_STAGE
    elif bool(getattr(stage_obj, 'conditional_success_stage', False)):
        return StageClassification.CONDITIONAL_SUCCESS_STAGE
    else:
        return StageClassification.ORDINARY


def requires_dual_approval(classification: Union[StageClassification, str, Stage, int]) -> bool:
    """
    Determines if stage classification requires multi-party dual approval (INVAR-P10-04).
    Both SUCCESS_STAGE and CONDITIONAL_SUCCESS_STAGE strictly require dual approval.
    """
    if isinstance(classification, (Stage, int)):
        classification = classify_deal_stage(classification)

    if hasattr(classification, 'value'):
        val = classification.value
    else:
        val = str(classification).strip()

    return val in (
        StageClassification.SUCCESS_STAGE.value,
        StageClassification.CONDITIONAL_SUCCESS_STAGE.value,
        "SUCCESS_STAGE",
        "CONDITIONAL_SUCCESS_STAGE",
        "SUCCESS",
        "CONDITIONAL_SUCCESS",
    )


def validate_stage_transition(
    deal: Deal,
    target_stage: Union[Stage, int],
    actor: Optional[Any] = None,
) -> tuple[Stage, StageClassification]:
    """
    Validates stage transition invariants:
    - Deal must not be closed.
    - Target stage exists in the database.
    - DEAL-04: target_stage.department_id matches deal.department_id.
    - Current stage cannot be identical to target stage.
    - If actor provided: checks actor permission on deal (PERM-01, PERM-03).

    Returns:
        tuple[Stage, StageClassification]: (validated target stage instance, classification)
    """
    if getattr(deal, 'closed', False):
        raise InvariantViolationError(
            f"Cannot change stage on a closed Deal {deal.id}."
        )

    if isinstance(target_stage, int):
        try:
            target_stage_obj = Stage.objects.get(id=target_stage)
        except Stage.DoesNotExist:
            raise EntityNotFoundError(f"Target stage with ID {target_stage} does not exist.")
    elif isinstance(target_stage, Stage):
        target_stage_obj = target_stage
    else:
        raise ValueError(f"Expected Stage instance or integer ID, got {type(target_stage).__name__}")

    # DEAL-04: Department boundary check
    deal_dept_id = getattr(deal, 'department_id', None)
    if target_stage_obj.department_id != deal_dept_id:
        raise InvariantViolationError(
            f"DEAL-04: Department mismatch: Target stage {target_stage_obj.id} (department={target_stage_obj.department_id}) "
            f"does not belong to Deal department {deal_dept_id}."
        )

    # Transition identity check: target cannot be identical to current stage
    if deal.stage_id is not None and deal.stage_id == target_stage_obj.id:
        raise InvariantViolationError(
            f"Target stage {target_stage_obj.id} ({target_stage_obj.name}) is already in stage for Deal {deal.id}."
        )

    # Actor permission check
    if actor is not None:
        if isinstance(actor, ActorContext):
            actor_ctx = actor
        else:
            actor_ctx = ActorContext.from_user(actor)

        if not check_actor_permission(actor_ctx, deal):
            raise PermissionDeniedError(
                f"Actor '{actor_ctx.username}' does not have permission to modify Deal {deal.id}."
            )

    classification = classify_deal_stage(target_stage_obj)
    return target_stage_obj, classification
