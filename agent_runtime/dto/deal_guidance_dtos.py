"""
Deal Guidance Data Transfer Objects (DTOs) for Phase 10.
Enforces strict invariants:
- INVAR-P10-01: Identity Separation & Read-only Deal Summary
- INVAR-P10-02: Fast-Fail on Rejection & Authoritative Gate
- INVAR-P10-03: Server-Side Authoritative Classification (Client/Sidecar cannot self-classify)
- INVAR-P10-04: Governance Equivalence of Conditional Success (Conditional == Success -> Dual-Approval & CRITICAL)
- DEAL-01: Success Stage Never Auto-Creates Payment
- DEAL-02: Failure Close Preserves Received Payments, Liquidates Scheduled
- Pydantic V2 strict immutability (frozen=True, extra='forbid')
"""

from datetime import datetime, timezone as dt_timezone
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from agent_runtime.models.enums import RiskTier, StageClassification


class DealSummaryDTO(BaseModel):
    """
    Read-only snapshot of a Deal for AI Sidecar context injection and UI rendering (INVAR-P10-01).
    Immutable (frozen=True, extra='forbid') to guarantee zero client-side domain mutation.
    """
    model_config = ConfigDict(frozen=True, extra='forbid')

    deal_id: int = Field(
        ...,
        description="Unique primary key of the Deal in CRM."
    )
    name: str = Field(
        ...,
        description="Deal title / project name."
    )
    ticket: Optional[str] = Field(
        default=None,
        description="Ticket / tracking reference code."
    )
    department_id: int = Field(
        ...,
        description="Department ID to which the Deal belongs (DEAL-04 boundary)."
    )
    owner_id: Optional[int] = Field(
        default=None,
        description="Assigned sales owner user ID."
    )
    owner_name: Optional[str] = Field(
        default=None,
        description="Assigned sales owner display name."
    )
    current_stage_id: int = Field(
        ...,
        description="Current stage identifier."
    )
    current_stage_name: str = Field(
        ...,
        description="Current stage human-readable name."
    )
    amount: Optional[float] = Field(
        default=None,
        ge=0.0,
        description="Monetary amount / pipeline valuation."
    )
    currency: str = Field(
        default="USD",
        description="Currency ISO code."
    )
    active: bool = Field(
        default=True,
        description="Whether the Deal is actively open in the sales pipeline."
    )
    win_closing_date: Optional[datetime] = Field(
        default=None,
        description="Won milestone timestamp when deal entered success/conditional success."
    )
    closing_date: Optional[datetime] = Field(
        default=None,
        description="Final terminal closing timestamp."
    )
    closing_reason_id: Optional[int] = Field(
        default=None,
        description="Closing reason ID if deal is closed."
    )
    closing_reason_name: Optional[str] = Field(
        default=None,
        description="Closing reason human-readable name if closed."
    )
    created_at: Optional[datetime] = Field(
        default=None,
        description="Timestamp when deal was created."
    )
    workflow: List[str] = Field(
        default_factory=list,
        description="Recent audit workflow history entries."
    )
    received_payments_count: int = Field(
        default=0,
        ge=0,
        description="Number of confirmed payments ('r' - RECEIVED) preserved under DEAL-02."
    )
    scheduled_payments_count: int = Field(
        default=0,
        ge=0,
        description="Number of scheduled/pending payments ('g','h','l') subject to liquidation."
    )

    @property
    def is_won(self) -> bool:
        """Returns True if deal has reached a winning commercial milestone."""
        return self.win_closing_date is not None

    @property
    def is_closed(self) -> bool:
        """Returns True if deal is inactive and has a terminal closing date."""
        return not self.active and self.closing_date is not None


class NextStepDraftDTO(BaseModel):
    """
    AI-synthesized next step recommendation draft for Deal reps.
    Strictly enforces is_draft=True and human_verification_required=True.
    """
    model_config = ConfigDict(frozen=True, extra='forbid')

    deal_id: int = Field(
        ...,
        description="Target Deal primary key."
    )
    proposed_action: str = Field(
        ...,
        description="High-level proposed action name, e.g. 'SCHEDULE_DISCOVERY_CALL'."
    )
    recommended_step: str = Field(
        ...,
        description="Actionable guidance description for the sales representative."
    )
    rationale: str = Field(
        ...,
        description="Evidence-grounded explanation justifying the recommended step."
    )
    confidence: float = Field(
        default=0.0,
        ge=0.0,
        le=1.0,
        description="Confidence score between 0.0 and 1.0."
    )
    citations: List[str] = Field(
        default_factory=list,
        description="Knowledge or policy citations supporting the recommendation."
    )
    key_assumptions: List[str] = Field(
        default_factory=list,
        description="Explicit assumptions made during synthesis."
    )
    is_draft: bool = Field(
        default=True,
        description="Strictly True. Draft recommendations cannot auto-mutate CRM domain."
    )
    human_verification_required: bool = Field(
        default=True,
        description="Strictly True. Mandatory human verification before action."
    )
    generated_at: datetime = Field(
        default_factory=lambda: datetime.now(dt_timezone.utc),
        description="UTC generation timestamp."
    )

    @field_validator("proposed_action", "recommended_step", "rationale")
    @classmethod
    def validate_non_empty_strings(cls, v: str, info) -> str:
        stripped = v.strip()
        if not stripped:
            raise ValueError(f"{info.field_name} must not be empty or whitespace only.")
        return stripped

    @model_validator(mode='after')
    def validate_invariants(self) -> 'NextStepDraftDTO':
        if self.is_draft is not True:
            raise ValueError("is_draft must strictly be True (INVAR-P10-01 Zero Domain Mutation).")
        if self.human_verification_required is not True:
            raise ValueError("human_verification_required must strictly be True.")
        return self


class DealStageProposalDTO(BaseModel):
    """
    Structured proposal for transitioning a Deal to a new stage.
    Enforces server-side authoritative classification (INVAR-P10-03)
    and dual-approval requirement for success & conditional success stages (INVAR-P10-04).
    """
    model_config = ConfigDict(frozen=True, extra='forbid')

    deal_id: int = Field(
        ...,
        description="Target Deal primary key."
    )
    current_stage_id: int = Field(
        ...,
        description="Current stage identifier."
    )
    target_stage_id: int = Field(
        ...,
        description="Target stage identifier to transition into."
    )
    reason: str = Field(
        ...,
        description="Business justification explaining the stage progression or revision."
    )
    proposed_classification: StageClassification = Field(
        ...,
        description="Authoritative server-side stage classification (INVAR-P10-03)."
    )
    requires_dual_approval: bool = Field(
        default=False,
        description="Whether transition requires dual-approval (Chief + Deal Owner)."
    )
    risk_tier: RiskTier = Field(
        default=RiskTier.HIGH,
        description="Risk tier governance classification."
    )
    confidence: float = Field(
        default=0.0,
        ge=0.0,
        le=1.0,
        description="Agent confidence score 0.0 to 1.0."
    )
    citations: List[str] = Field(
        default_factory=list,
        description="Audit/evidence revision citations."
    )
    is_draft: bool = Field(
        default=True,
        description="Strictly True. Draft proposal awaiting review."
    )
    human_verification_required: bool = Field(
        default=True,
        description="Strictly True. Mandatory human verification."
    )
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(dt_timezone.utc),
        description="UTC creation timestamp."
    )

    @field_validator("reason")
    @classmethod
    def validate_reason_non_empty(cls, v: str) -> str:
        stripped = v.strip()
        if not stripped:
            raise ValueError("reason must not be empty or whitespace only.")
        return stripped

    @model_validator(mode='after')
    def validate_invariants(self) -> 'DealStageProposalDTO':
        # Target stage cannot be identical to current stage
        if self.target_stage_id == self.current_stage_id:
            raise ValueError("target_stage_id must be different from current_stage_id.")

        # INVAR-P10-04: Conditional success is equivalent to success stage
        # Both require dual approval and CRITICAL risk tier
        if self.proposed_classification in (
            StageClassification.SUCCESS_STAGE,
            StageClassification.CONDITIONAL_SUCCESS_STAGE,
        ):
            if not self.requires_dual_approval:
                raise ValueError(
                    f"INVAR-P10-04: requires_dual_approval must be True when proposed_classification is "
                    f"{self.proposed_classification}."
                )
            if self.risk_tier != RiskTier.CRITICAL:
                raise ValueError(
                    f"INVAR-P10-04: risk_tier must be CRITICAL when proposed_classification is "
                    f"{self.proposed_classification} (got {self.risk_tier})."
                )

        if self.is_draft is not True:
            raise ValueError("is_draft must strictly be True.")
        if self.human_verification_required is not True:
            raise ValueError("human_verification_required must strictly be True.")

        return self


class DealCloseProposalDTO(BaseModel):
    """
    Structured proposal for closing a Deal (Won or Lost).
    Terminal closing always requires dual-approval and an explicit payment preservation plan (DEAL-01, DEAL-02).
    """
    model_config = ConfigDict(frozen=True, extra='forbid')

    deal_id: int = Field(
        ...,
        description="Target Deal primary key."
    )
    closing_reason_id: int = Field(
        ...,
        description="Closing reason catalog entry ID."
    )
    closing_reason_name: str = Field(
        default="",
        description="Human-readable closing reason label."
    )
    is_success_close: bool = Field(
        ...,
        description="True if closing as Won, False if closing as Lost."
    )
    close_reason: str = Field(
        ...,
        description="Detailed explanation justifying closing the deal."
    )
    payment_preservation_plan: str = Field(
        ...,
        description="Explicit accounting plan preserving received payments ('r') and liquidating scheduled ('g','h','l')."
    )
    requires_dual_approval: bool = Field(
        default=True,
        description="Strictly True. Closing a deal always requires dual-approval."
    )
    risk_tier: RiskTier = Field(
        default=RiskTier.CRITICAL,
        description="Strictly CRITICAL for terminal deal closings."
    )
    confidence: float = Field(
        default=0.0,
        ge=0.0,
        le=1.0,
        description="Agent confidence score 0.0 to 1.0."
    )
    citations: List[str] = Field(
        default_factory=list,
        description="Supporting evidence citations."
    )
    is_draft: bool = Field(
        default=True,
        description="Strictly True. Draft proposal awaiting review."
    )
    human_verification_required: bool = Field(
        default=True,
        description="Strictly True. Mandatory human verification."
    )
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(dt_timezone.utc),
        description="UTC creation timestamp."
    )

    @field_validator("close_reason", "payment_preservation_plan")
    @classmethod
    def validate_non_empty_strings(cls, v: str, info) -> str:
        stripped = v.strip()
        if not stripped:
            raise ValueError(f"{info.field_name} must not be empty or whitespace only.")
        return stripped

    @model_validator(mode='after')
    def validate_invariants(self) -> 'DealCloseProposalDTO':
        # Dual-approval is mandatory for all deal close actions
        if self.requires_dual_approval is not True:
            raise ValueError("requires_dual_approval must strictly be True for DealCloseProposalDTO.")

        if self.risk_tier != RiskTier.CRITICAL:
            raise ValueError(f"risk_tier must be CRITICAL for DealCloseProposalDTO (got {self.risk_tier}).")

        if self.is_draft is not True:
            raise ValueError("is_draft must strictly be True.")

        if self.human_verification_required is not True:
            raise ValueError("human_verification_required must strictly be True.")

        return self
