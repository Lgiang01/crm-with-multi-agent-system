"""
Sidecar DTO schemas package.
"""

from sidecar.schemas.enums import (
    SidecarAgentType,
    SidecarActionType,
    ExecutionState,
)
from sidecar.schemas.request import (
    ContextBudgetDTO,
    SanitizedContextDTO,
    AgentRunRequestDTO,
)
from sidecar.schemas.response import (
    ActionProposalDTO,
    StepExecutionDTO,
    AgentRunResponseDTO,
)
from sidecar.schemas.citation import CitationDTO
from sidecar.schemas.resume import AgentRunResumeRequestDTO
from sidecar.schemas.operations import (
    CandidateMatchDTO,
    DedupRankingDTO,
    RequestConversionPayloadDTO,
    ConversionProposalDTO as SidecarConversionProposalDTO,
)
from sidecar.schemas.sales import (
    UncertaintyTier,
    CompatibilityStatus,
    ProductCompatibilityItemDTO,
    ProductFitItemDTO,
    ProductFitDraftDTO,
    SalesGuidancePayloadDTO,
    compute_context_hash,
)
from sidecar.schemas.deal import (
    DealQueryType,
    DealGuidanceStatus,
    DealNextStepDraftDTO,
    DealStageProposalDTO,
    DealCloseProposalDTO,
    DealGuidanceRequestDTO,
    DealGuidanceResponseDTO,
)

__all__ = [
    "SidecarAgentType",
    "SidecarActionType",
    "ExecutionState",
    "ContextBudgetDTO",
    "SanitizedContextDTO",
    "AgentRunRequestDTO",
    "ActionProposalDTO",
    "StepExecutionDTO",
    "AgentRunResponseDTO",
    "AgentRunResumeRequestDTO",
    "CitationDTO",
    "CandidateMatchDTO",
    "DedupRankingDTO",
    "RequestConversionPayloadDTO",
    "SidecarConversionProposalDTO",
    "UncertaintyTier",
    "CompatibilityStatus",
    "ProductCompatibilityItemDTO",
    "ProductFitItemDTO",
    "ProductFitDraftDTO",
    "SalesGuidancePayloadDTO",
    "compute_context_hash",
    "DealQueryType",
    "DealGuidanceStatus",
    "DealNextStepDraftDTO",
    "DealStageProposalDTO",
    "DealCloseProposalDTO",
    "DealGuidanceRequestDTO",
    "DealGuidanceResponseDTO",
]

