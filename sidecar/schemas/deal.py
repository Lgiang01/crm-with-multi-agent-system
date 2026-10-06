"""
sidecar/schemas/deal.py

Pydantic V2 DTO schemas for Phase 10: Deal Guidance Node & Contracts.
Enforces:
- INVAR-P04-01: Zero DB access from sidecar (100% in-memory reasoning, no Django ORM dependencies).
- INVAR-P10-01: Every output is strictly an untrusted observation/draft (is_draft=True).
- INVAR-P10-02: Sidecar cannot classify stage_classification (reserved for server-side authoritative lookup).
- INVAR-P10-03: Sidecar cannot decide requires_dual_approval (reserved for server policy engine).
- INVAR-P10-04: Sidecar cannot infer win_closing_date or payment received.
"""

from enum import Enum
from typing import Any, Dict, List, Literal, Optional, Union
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from sidecar.schemas.citation import CitationDTO
from sidecar.schemas.sales import UncertaintyTier, compute_context_hash


class DealQueryType(str, Enum):
    """Supported query intentions for Deal Guidance reasoning."""
    SUMMARY = "SUMMARY"
    NEXT_STEP = "NEXT_STEP"
    STAGE_PROPOSAL = "STAGE_PROPOSAL"
    CLOSE_PROPOSAL = "CLOSE_PROPOSAL"


class DealGuidanceStatus(str, Enum):
    """Outcome status for Deal Guidance reasoning."""
    SUCCESS = "SUCCESS"
    NO_RELEVANT_KNOWLEDGE = "NO_RELEVANT_KNOWLEDGE"
    HANDOFF_REQUIRED = "HANDOFF_REQUIRED"


class DealNextStepDraftDTO(BaseModel):
    """
    Read-only next actionable step draft for a Deal.
    INVAR-P10-01: is_draft must always be True.
    """
    model_config = ConfigDict(extra="forbid", frozen=True)

    deal_id: int = Field(..., ge=1, description="Primary key of Deal.")
    recommended_action: str = Field(..., min_length=1, description="Recommended next action text.")
    target_date: Optional[str] = Field(default=None, description="Suggested target completion date (YYYY-MM-DD).")
    rationale: str = Field(default="", description="Grounded justification citing evidence.")
    citation_ids: List[str] = Field(default_factory=list, description="References to verified CitationDTO identifiers.")
    is_draft: bool = Field(default=True, description="Always True. Untrusted draft marker.")
    notice: str = Field(
        default="Bản nháp gợi ý từ AI - Chỉ đọc, chưa áp dụng vào CRM.",
        description="Advisory notice."
    )

    @model_validator(mode="after")
    def validate_invariants(self) -> "DealNextStepDraftDTO":
        if self.is_draft is not True:
            raise ValueError("INVAR-P10-01: is_draft must always be True for DealNextStepDraftDTO.")
        return self


class DealStageProposalDTO(BaseModel):
    """
    Read-only stage transition proposal draft.
    INVAR-P10-01: is_draft must always be True.
    INVAR-P10-02: Sidecar MUST NOT self-classify stage_classification.
    INVAR-P10-03: Sidecar MUST NOT self-determine requires_dual_approval.
    """
    model_config = ConfigDict(extra="forbid", frozen=True)

    deal_id: int = Field(..., ge=1, description="Primary key of Deal.")
    target_stage_id: int = Field(..., ge=1, description="Target Stage PK.")
    reason: str = Field(default="", description="Grounded justification citing evidence.")
    citation_ids: List[str] = Field(default_factory=list, description="References to verified CitationDTO identifiers.")
    is_draft: bool = Field(default=True, description="Always True. Untrusted draft marker.")
    notice: str = Field(
        default="Bản nháp gợi ý từ AI - Cần người dùng và hệ thống kiểm soát chính sách phê duyệt.",
        description="Advisory notice."
    )

    @model_validator(mode="after")
    def validate_invariants(self) -> "DealStageProposalDTO":
        if self.is_draft is not True:
            raise ValueError("INVAR-P10-01: is_draft must always be True for DealStageProposalDTO.")
        return self


class DealCloseProposalDTO(BaseModel):
    """
    Read-only deal closing proposal draft.
    INVAR-P10-01: is_draft must always be True.
    INVAR-P10-04: Sidecar MUST NOT infer win_closing_date or payment received.
    """
    model_config = ConfigDict(extra="forbid", frozen=True)

    deal_id: int = Field(..., ge=1, description="Primary key of Deal.")
    closing_reason_id: Optional[int] = Field(default=None, ge=1, description="Optional ClosingReason PK.")
    closing_reason_code: Optional[str] = Field(default=None, description="Optional ClosingReason code or text.")
    reason: str = Field(default="", description="Grounded justification citing evidence.")
    citation_ids: List[str] = Field(default_factory=list, description="References to verified CitationDTO identifiers.")
    is_draft: bool = Field(default=True, description="Always True. Untrusted draft marker.")
    notice: str = Field(
        default="Bản nháp gợi ý từ AI - Cần người dùng phê duyệt trước khi đóng deal.",
        description="Advisory notice."
    )

    @model_validator(mode="after")
    def validate_invariants(self) -> "DealCloseProposalDTO":
        if self.is_draft is not True:
            raise ValueError("INVAR-P10-01: is_draft must always be True for DealCloseProposalDTO.")
        return self


class DealGuidanceRequestDTO(BaseModel):
    """
    Incoming request DTO for Deal Guidance reasoning.
    Strictly validated with extra='forbid' and frozen=True.
    """
    model_config = ConfigDict(extra="forbid", frozen=True)

    deal_id: int = Field(..., ge=1, description="Primary key of the deal being analyzed.")
    query_type: Union[DealQueryType, str] = Field(
        default=DealQueryType.SUMMARY,
        description="Query intention: 'SUMMARY', 'NEXT_STEP', 'STAGE_PROPOSAL', 'CLOSE_PROPOSAL'.",
    )
    deal_context: Dict[str, Any] = Field(
        default_factory=dict,
        description="Sanitized contextual attributes of the deal.",
    )
    actor_context: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Actor identity and role context.",
    )
    target_stage_id: Optional[int] = Field(
        default=None,
        ge=1,
        description="Optional target stage ID for STAGE_PROPOSAL query.",
    )
    close_reason: Optional[Union[Dict[str, Any], str, int]] = Field(
        default=None,
        description="Optional close reason specification for CLOSE_PROPOSAL query.",
    )
    citations: List[Union[CitationDTO, str, Dict[str, Any]]] = Field(
        default_factory=list,
        description="Verified knowledge citations grounding this request.",
    )
    prompt: Optional[str] = Field(
        default=None,
        description="Optional specific user query or instruction.",
    )

    @field_validator("query_type", mode="before")
    @classmethod
    def normalize_query_type(cls, value: Any) -> Any:
        if isinstance(value, str):
            upper_val = value.strip().upper()
            valid_types = {t.value for t in DealQueryType}
            if upper_val in valid_types:
                return DealQueryType(upper_val)
            raise ValueError(
                f"Invalid query_type '{value}'. Must be one of: {sorted(valid_types)}"
            )
        return value


class DealGuidanceResponseDTO(BaseModel):
    """
    Structured outcome DTO for Deal Guidance reasoning.
    Strictly validated with extra='forbid' and frozen=True.
    Enforces INVAR-P10-01, INVAR-P10-02, INVAR-P10-03, INVAR-P10-04.
    """
    model_config = ConfigDict(extra="forbid", frozen=True)

    status: Union[DealGuidanceStatus, str] = Field(
        default=DealGuidanceStatus.SUCCESS,
        description="Outcome status: 'SUCCESS', 'NO_RELEVANT_KNOWLEDGE', 'HANDOFF_REQUIRED'.",
    )
    summary: Optional[str] = Field(
        default=None,
        description="Natural language summary or analysis of the deal.",
    )
    next_step_draft: Optional[Union[DealNextStepDraftDTO, Dict[str, Any], str]] = Field(
        default=None,
        description="Suggested next step draft.",
    )
    stage_proposal: Optional[Union[DealStageProposalDTO, Dict[str, Any]]] = Field(
        default=None,
        description="Suggested stage transition proposal draft.",
    )
    close_proposal: Optional[Union[DealCloseProposalDTO, Dict[str, Any]]] = Field(
        default=None,
        description="Suggested deal closing proposal draft.",
    )
    confidence: float = Field(
        default=1.0,
        ge=0.0,
        le=1.0,
        description="Confidence score between 0.0 and 1.0 (0.0 on evidence gap, 0.5 on handoff).",
    )
    uncertainty_tier: Union[UncertaintyTier, str] = Field(
        default=UncertaintyTier.LOW,
        description="Uncertainty tier (LOW, MEDIUM, HIGH, UNKNOWN).",
    )
    key_assumptions: List[str] = Field(
        default_factory=list,
        description="Explicit business or technical assumptions made during reasoning.",
    )
    citations: List[Union[CitationDTO, str, Dict[str, Any]]] = Field(
        default_factory=list,
        description="List of cited evidence references.",
    )
    grounded_citation_ids: List[str] = Field(
        default_factory=list,
        description="Citation identifiers grounding this response.",
    )
    is_draft: bool = Field(
        default=True,
        description="Always True. Untrusted draft marker (INVAR-P10-01).",
    )
    notice: str = Field(
        default="Bản nháp gợi ý từ AI - Chỉ đọc, chưa áp dụng vào CRM.",
        description="Advisory notice.",
    )
    handoff_reason: Optional[str] = Field(
        default=None,
        description="Reason for human handoff when status is HANDOFF_REQUIRED.",
    )
    model_release: str = Field(
        default="v1.0.0",
        description="Model release identifier.",
    )
    context_hash: str = Field(
        default="",
        description="Deterministic SHA-256 hash of inbound context.",
    )

    @field_validator("status", mode="before")
    @classmethod
    def normalize_status(cls, value: Any) -> Any:
        if isinstance(value, str):
            upper_val = value.strip().upper()
            valid_statuses = {s.value for s in DealGuidanceStatus}
            if upper_val in valid_statuses:
                return DealGuidanceStatus(upper_val)
            raise ValueError(
                f"Invalid status '{value}'. Must be one of: {sorted(valid_statuses)}"
            )
        return value

    @model_validator(mode="before")
    @classmethod
    def sync_aliases_and_citations(cls, data: Any) -> Any:
        if isinstance(data, dict):
            # Sync citations -> grounded_citation_ids
            if "citations" in data and "grounded_citation_ids" not in data:
                cits = data.get("citations", [])
                if isinstance(cits, list):
                    extracted_ids: List[str] = []
                    for c in cits:
                        if hasattr(c, "citation_id"):
                            extracted_ids.append(str(c.citation_id))
                        elif isinstance(c, dict) and "citation_id" in c:
                            extracted_ids.append(str(c["citation_id"]))
                        elif isinstance(c, str):
                            extracted_ids.append(c)
                    data["grounded_citation_ids"] = extracted_ids
            elif "grounded_citation_ids" in data and "citations" not in data:
                data["citations"] = list(data["grounded_citation_ids"])
        return data

    @model_validator(mode="after")
    def validate_invariants(self) -> "DealGuidanceResponseDTO":
        # INVAR-P10-01: Every output is untrusted observation/draft
        if self.is_draft is not True:
            raise ValueError("INVAR-P10-01: is_draft must always be True for DealGuidanceResponseDTO.")

        # INVAR-P10-02 & INVAR-P10-03: Stage proposal must not self-classify or decide dual approval
        if self.stage_proposal is not None:
            forbidden_stage_keys = {
                "stage_classification",
                "is_success_stage",
                "is_conditional_success_stage",
                "requires_dual_approval",
                "requires_chief_approval",
            }
            if isinstance(self.stage_proposal, dict):
                present_forbidden = forbidden_stage_keys.intersection(self.stage_proposal.keys())
                if present_forbidden:
                    raise ValueError(
                        f"INVAR-P10-02/INVAR-P10-03: Sidecar stage_proposal cannot contain server-authoritative "
                        f"fields: {sorted(present_forbidden)}. Classification is strictly server-authoritative."
                    )
            elif hasattr(self.stage_proposal, "__dict__"):
                for key in forbidden_stage_keys:
                    if getattr(self.stage_proposal, key, None) is not None:
                        raise ValueError(
                            f"INVAR-P10-02/INVAR-P10-03: Sidecar stage_proposal cannot contain server-authoritative "
                            f"field '{key}'."
                        )

        # INVAR-P10-04: Sidecar cannot infer win_closing_date or payment received
        forbidden_close_keys = {
            "win_closing_date",
            "payment",
            "payment_received",
            "is_payment_received",
        }
        if self.close_proposal is not None:
            if isinstance(self.close_proposal, dict):
                present_forbidden = forbidden_close_keys.intersection(self.close_proposal.keys())
                if present_forbidden:
                    raise ValueError(
                        f"INVAR-P10-04: Sidecar close_proposal cannot contain financial/milestone "
                        f"fields: {sorted(present_forbidden)}. Sidecar cannot infer payment or win date."
                    )
            elif hasattr(self.close_proposal, "__dict__"):
                for key in forbidden_close_keys:
                    if getattr(self.close_proposal, key, None) is not None:
                        raise ValueError(
                            f"INVAR-P10-04: Sidecar close_proposal cannot contain field '{key}'."
                        )

        return self
