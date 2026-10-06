"""
Agent Runtime domain services.
"""

from agent_runtime.services.approval import ApprovalService
from agent_runtime.services.rejection import RejectionService
from agent_runtime.services.exceptions import (
    AlreadyClaimed,
    CrossDepartmentAccess,
    GovernanceError,
    InsufficientPermission,
    InvalidRejectionReason,
    ProposalNotClaimable,
    RevisionConflict,
)
from agent_runtime.services.diff import (
    DiffField,
    DiffService,
    ProposalDiff,
)
from agent_runtime.services.projection import (
    GovernanceProjectionService,
    ProjectedProposal,
)
from agent_runtime.services.proposal_ingest import (
    AgentRunNotFoundError,
    ProposalIngestError,
    ProposalIngestService,
)
from agent_runtime.services.redaction import (
    DEFAULT_DEPARTMENT_RESTRICTED_FIELDS,
    DEFAULT_SENSITIVE_FIELDS,
    REDACTED_LABEL,
    RedactionService,
)

__all__ = [
    "ApprovalService",
    "RejectionService",
    "GovernanceError",
    "ProposalNotClaimable",
    "RevisionConflict",
    "AlreadyClaimed",
    "InsufficientPermission",
    "CrossDepartmentAccess",
    "InvalidRejectionReason",
    "ProposalIngestService",
    "ProposalIngestError",
    "AgentRunNotFoundError",
    "RedactionService",
    "REDACTED_LABEL",
    "DEFAULT_SENSITIVE_FIELDS",
    "DEFAULT_DEPARTMENT_RESTRICTED_FIELDS",
    "DiffService",
    "ProposalDiff",
    "DiffField",
    "GovernanceProjectionService",
    "ProjectedProposal",
    "WorkspaceProjectionService",
    "ProjectedDeal",
    "ProjectedRequest",
    "ProjectedTask",
    "ShadowEvaluationService",
    "HandoffIsolationService",
]

from agent_runtime.services.workspace_projection import (
    ProjectedDeal,
    ProjectedRequest,
    ProjectedTask,
    WorkspaceProjectionService,
)
from agent_runtime.services.shadow_eval import ShadowEvaluationService
from agent_runtime.services.handoff_isolation import HandoffIsolationService


try:
    from agent_runtime.services.reconciliation import (
        InsufficientEvidenceError,
        InvalidStateError,
        ProposalNotFoundError,
        ReconciliationConflictError,
        ReconciliationError,
        ReconciliationPermissionError,
        ReconciliationService,
        ResolutionType,
    )
    __all__.extend([
        "ReconciliationService",
        "ResolutionType",
        "ReconciliationError",
        "InsufficientEvidenceError",
        "InvalidStateError",
        "ReconciliationPermissionError",
        "ReconciliationConflictError",
        "ProposalNotFoundError",
    ])
except ImportError:
    pass

try:
    from agent_runtime.services.release_control import (
        CannotRevokeOnlyActiveReleaseError,
        KnowledgePointerNotFoundError,
        KnowledgeRunNotFoundError,
        ReleaseControlError,
        ReleaseControlService,
        ReleaseNotFoundError,
        ReleasePermissionError,
        StaleVersionError,
        VersionTokenMismatchError,
    )
    __all__.extend([
        "ReleaseControlService",
        "ReleaseControlError",
        "ReleaseNotFoundError",
        "StaleVersionError",
        "CannotRevokeOnlyActiveReleaseError",
        "ReleasePermissionError",
        "VersionTokenMismatchError",
        "KnowledgePointerNotFoundError",
        "KnowledgeRunNotFoundError",
    ])
except ImportError:
    pass

# Phase 09 WP3: Sales Guidance, Citation Revalidation & Scoped Cache
from agent_runtime.services.citation_revalidation import CitationRevalidationGate
from agent_runtime.services.scoped_cache import ScopedGuidanceCache
from agent_runtime.services.sales_guidance import SalesGuidanceService

# Phase 10 WP3: Deal Guidance & Stage Classification
from agent_runtime.services.deal_stage_classification import (
    classify_deal_stage,
    requires_dual_approval,
    validate_stage_transition,
)
from agent_runtime.services.deal_guidance import (
    create_deal_close_proposal,
    create_deal_stage_proposal,
    create_next_step_draft,
    get_deal_summary,
)

__all__.extend([
    "CitationRevalidationGate",
    "ScopedGuidanceCache",
    "SalesGuidanceService",
    "classify_deal_stage",
    "requires_dual_approval",
    "validate_stage_transition",
    "get_deal_summary",
    "create_next_step_draft",
    "create_deal_stage_proposal",
    "create_deal_close_proposal",
])

