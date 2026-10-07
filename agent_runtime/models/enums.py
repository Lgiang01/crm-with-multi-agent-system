from django.db import models
from django.utils.translation import gettext_lazy as _


class RunStatus(models.TextChoices):
    """11 FSM states of AgentRun lifecycle."""
    RECEIVED = 'RECEIVED', _('Received')
    ROUTED = 'ROUTED', _('Routed')
    PROPOSED = 'PROPOSED', _('Proposed')
    POLICY_CHECKED = 'POLICY_CHECKED', _('Policy Checked')
    WAITING_HUMAN = 'WAITING_HUMAN', _('Waiting Human')
    CLAIMED = 'CLAIMED', _('Claimed')
    EXECUTING = 'EXECUTING', _('Executing')
    COMPLETED = 'COMPLETED', _('Completed')
    BLOCKED = 'BLOCKED', _('Blocked')
    CANCELLED = 'CANCELLED', _('Cancelled')
    NEEDS_ATTENTION = 'NEEDS_ATTENTION', _('Needs Attention')


class ProposalStatus(models.TextChoices):
    """Lifecycle statuses for ActionProposal approval."""
    PROPOSED = 'PROPOSED', _('Proposed')
    PARTIALLY_APPROVED = 'PARTIALLY_APPROVED', _('Partially Approved')
    APPROVED = 'APPROVED', _('Approved')
    REJECTED = 'REJECTED', _('Rejected')
    EXECUTED = 'EXECUTED', _('Executed')
    CANCELLED = 'CANCELLED', _('Cancelled')
    EXPIRED = 'EXPIRED', _('Expired')


class ApprovalRole(models.TextChoices):
    """Approval roles for dual-party governance (INVAR-P10-01)."""
    CHIEF = 'CHIEF', _('Chief')
    RECORD_OWNER = 'RECORD_OWNER', _('Record Owner')
    ADMIN = 'ADMIN', _('Admin')


class StageClassification(models.TextChoices):
    """Stage governance classification for deals (INVAR-P10-03, INVAR-P10-04)."""
    ORDINARY = 'ORDINARY', _('Ordinary')
    SUCCESS_STAGE = 'SUCCESS_STAGE', _('Success Stage')
    CONDITIONAL_SUCCESS_STAGE = 'CONDITIONAL_SUCCESS_STAGE', _('Conditional Success Stage')



class RiskTier(models.TextChoices):
    """Risk tiers for policy gating."""
    LOW = 'LOW', _('Low')
    MEDIUM = 'MEDIUM', _('Medium')
    HIGH = 'HIGH', _('High')
    CRITICAL = 'CRITICAL', _('Critical')


class PolicyVerdict(models.TextChoices):
    """Deterministic policy engine verdicts."""
    BLOCKED = 'BLOCKED', _('Blocked')
    REQUIRE_APPROVAL = 'REQUIRE_APPROVAL', _('Require Approval')
    ALLOW_BOUNDED = 'ALLOW_BOUNDED', _('Allow Bounded')
    NEEDS_ATTENTION = 'NEEDS_ATTENTION', _('Needs Attention')


class LedgerStatus(models.TextChoices):
    """Execution ledger state machine."""
    CLAIMED = 'CLAIMED', _('Claimed')
    COMPLETED = 'COMPLETED', _('Completed')
    FAILED = 'FAILED', _('Failed')
    NEEDS_ATTENTION = 'NEEDS_ATTENTION', _('Needs Attention')


class OutboxStatus(models.TextChoices):
    """Transactional outbox delivery statuses."""
    PENDING = 'PENDING', _('Pending')
    LEASED = 'LEASED', _('Leased')
    PROCESSED = 'PROCESSED', _('Processed')
    FAILED = 'FAILED', _('Failed')
    DEAD_LETTER = 'DEAD_LETTER', _('Dead Letter')


class HandoffStatus(models.TextChoices):
    """Human handoff queue statuses."""
    PENDING = 'PENDING', _('Pending')
    ASSIGNED = 'ASSIGNED', _('Assigned')
    RESOLVED = 'RESOLVED', _('Resolved')
    DISMISSED = 'DISMISSED', _('Dismissed')


class IndexSlot(models.TextChoices):
    """Blue/Green slot for zero-downtime knowledge indexing."""
    BLUE = 'BLUE', _('Blue')
    GREEN = 'GREEN', _('Green')


class IndexRunStatus(models.TextChoices):
    """Knowledge index lifecycle statuses."""
    BUILDING = 'BUILDING', _('Building')
    VALIDATING = 'VALIDATING', _('Validating')
    ACTIVE = 'ACTIVE', _('Active')
    RETIRED = 'RETIRED', _('Retired')
    FAILED = 'FAILED', _('Failed')
    ROLLBACK = 'ROLLBACK', _('Rollback')


class GraphEntityType(models.TextChoices):
    """Entity types taxonomy for GraphRAG-lite."""
    PRODUCT = 'PRODUCT', _('Product')
    POLICY = 'POLICY', _('Policy')
    SLA = 'SLA', _('SLA')
    REQUIREMENT = 'REQUIREMENT', _('Requirement')
    FEATURE = 'FEATURE', _('Feature')


class GraphRelationType(models.TextChoices):
    """Directed relation types ontology for GraphRAG-lite."""
    COMPATIBLE_WITH = 'COMPATIBLE_WITH', _('Compatible With')
    REQUIRES = 'REQUIRES', _('Requires')
    GOVERNED_BY = 'GOVERNED_BY', _('Governed By')
    SUPERSEDES = 'SUPERSEDES', _('Supersedes')
    PART_OF = 'PART_OF', _('Part Of')


class RolloutMode(models.TextChoices):
    """
    3 Rollout Modes for Agent 3 Operations (INVAR-P08-01):
    - SHADOW: 0 DB mutation, offline accuracy evaluation
    - DRAFT: 0 DB mutation, UI visible read-only
    - APPROVAL: Gated on Human-in-the-Loop approval once
    BOUNDED_AUTO is explicitly forbidden in Phase 08.
    """
    SHADOW = 'SHADOW', _('Shadow')
    DRAFT = 'DRAFT', _('Draft')
    APPROVAL = 'APPROVAL', _('Approval')
    BOUNDED_AUTO = 'BOUNDED_AUTO', _('Bounded Auto')

