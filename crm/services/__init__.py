"""
CRM Domain Services Package
"""
from crm.services.dto import (
    ActorContext,
    CommandResult,
    CreateRequestDTO,
    ConvertRequestDTO,
    UpdateDealStageDTO,
    UpdateDealDTO,
    StaleRevisionError,
    InvariantViolationError,
    PermissionDeniedError,
    EntityNotFoundError,
    get_revision,
    check_actor_permission,
)

__all__ = [
    'ActorContext',
    'CommandResult',
    'CreateRequestDTO',
    'ConvertRequestDTO',
    'UpdateDealStageDTO',
    'UpdateDealDTO',
    'StaleRevisionError',
    'InvariantViolationError',
    'PermissionDeniedError',
    'EntityNotFoundError',
    'get_revision',
    'check_actor_permission',
]
