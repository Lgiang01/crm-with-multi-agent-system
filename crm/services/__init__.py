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
    DedupCandidateDTO,
    DedupProposalDTO,
    CreateConversionProposalDTO,
    ConversionProposalDTO,
    OperatorIntakeContextDTO,
)
from crm.services.intake import (
    get_operator_intake_context,
    create_conversion_proposal,
)
from crm.services.dedup import (
    evaluate_dedup_candidates,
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
    'DedupCandidateDTO',
    'DedupProposalDTO',
    'CreateConversionProposalDTO',
    'ConversionProposalDTO',
    'OperatorIntakeContextDTO',
    'get_operator_intake_context',
    'evaluate_dedup_candidates',
    'create_conversion_proposal',
]
