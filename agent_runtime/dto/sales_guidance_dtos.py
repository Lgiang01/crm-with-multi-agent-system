"""
Sales Guidance Data Transfer Objects (DTOs) for Phase 09.
Enforces strict invariants:
- INVAR-P09-01: Zero Domain Mutation (Read-only Draft, forbidden APPLIED state)
- INVAR-P09-02: Strict Pre-Retrieval ACL & Verified Citations Grounding
- INVAR-P09-03: Fail-Closed No-Answer (Zero fabricated confidence on evidence gap)
- Pydantic V2 strict immutability (frozen=True, extra='forbid')
"""

from datetime import datetime, timezone as dt_timezone
from enum import Enum
import re
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


# =============================================================================
# ENUMS
# =============================================================================

class ProductFitStatus(str, Enum):
    """Compatibility classification for recommended products or solution packages."""
    COMPATIBLE = "COMPATIBLE"
    PARTIAL_FIT = "PARTIAL_FIT"
    INCOMPATIBLE = "INCOMPATIBLE"
    UNKNOWN = "UNKNOWN"


class UncertaintyLevel(str, Enum):
    """Uncertainty tier reflecting evidence density, fresh policy data, and assumptions."""
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    UNKNOWN = "UNKNOWN"


class GuidanceStatus(str, Enum):
    """Execution outcome status for cited sales guidance reasoning."""
    GROUNDED_ANSWER = "GROUNDED_ANSWER"
    NO_RELEVANT_KNOWLEDGE = "NO_RELEVANT_KNOWLEDGE"
    HANDOFF_REQUIRED = "HANDOFF_REQUIRED"
    ERROR = "ERROR"


# =============================================================================
# PII & CLEAN STRING UTILITIES
# =============================================================================

_SECRET_PATTERNS = [
    (re.compile(r'Bearer\s+[A-Za-z0-9_\-\.=]+', re.IGNORECASE), '[REDACTED_TOKEN]'),
    (re.compile(r'password\s*=\s*[^\s,;]+', re.IGNORECASE), '[REDACTED_CREDENTIAL]'),
    (re.compile(r'secret_key\s*=\s*[^\s,;]+', re.IGNORECASE), '[REDACTED_SECRET]'),
    (re.compile(r'client_secret\s*=\s*[^\s,;]+', re.IGNORECASE), '[REDACTED_SECRET]'),
    (re.compile(r'sk-[a-zA-Z0-9_\-]+', re.IGNORECASE), '[REDACTED_SECRET]'),
    (re.compile(r'secret:\s*[^\s,;]+', re.IGNORECASE), '[REDACTED_SECRET]'),
]

_EMAIL_PATTERN = re.compile(r'[\w\.-]+@[\w\.-]+\.\w+')
_PHONE_PATTERN = re.compile(
    r'(?:\+?84|0)(?:3[2-9]|5[689]|7[06-9]|8[1-9]|9[0-9])[0-9]{7}\b|\b\d{3}[-.]?\d{3}[-.]?\d{4}\b'
)


def scrub_pii(text: str) -> str:
    """
    Sanitizes raw strings by masking emails, phone numbers, and credential tokens.
    """
    if not text:
        return ""
    clean = text
    for pat, mask in _SECRET_PATTERNS:
        clean = pat.sub(mask, clean)
    clean = _EMAIL_PATTERN.sub('[REDACTED_EMAIL]', clean)
    clean = _PHONE_PATTERN.sub('[REDACTED_PHONE]', clean)
    for s in ['bearer ', 'password=', 'secret_key', 'client_secret']:
        if s in clean.lower():
            clean = re.sub(re.escape(s), '[REDACTED]', clean, flags=re.IGNORECASE)
    return clean.strip()


def validate_clean_string(value: str, field_name: str = "field") -> str:
    """
    Ensures string is non-empty after stripping and free of unmasked secrets.
    """
    if not isinstance(value, str):
        raise ValueError(f"{field_name} must be a string")
    stripped = value.strip()
    if not stripped:
        raise ValueError(f"{field_name} must not be empty or whitespace only")
    lower_val = stripped.lower()
    for s in ['bearer ', 'password=', 'secret_key', 'client_secret']:
        if s in lower_val:
            raise ValueError(f"{field_name} contains forbidden sensitive credential substring: '{s}'")
    return stripped


# =============================================================================
# CITATION DTO
# =============================================================================

class CitationDTO(BaseModel):
    """
    Canonical Data Transfer Object representing an auditable knowledge citation.
    Enforces strict zero-secret validation and SHA-256 revision integrity.
    INVAR-P09-02: Immutable post-verification citation.
    """
    model_config = ConfigDict(frozen=True, extra='forbid')

    citation_id: str = Field(
        ...,
        description="Unique citation identifier (e.g. 'cite_help_paragraph_123_0')"
    )
    source_model: str = Field(
        ...,
        pattern=r'^(help\.paragraph|crm\.product)$',
        description="Whitelisted source model identifier."
    )
    source_id: str = Field(
        ...,
        description="Primary key (PK) of source record in CRM database."
    )
    source_revision: str = Field(
        ...,
        min_length=64,
        max_length=64,
        description="SHA-256 canonical hash of the source content at indexing time."
    )
    graph_path: List[str] = Field(
        default_factory=list,
        description="Associated graph traversal nodes/edges path."
    )
    safe_snippet: str = Field(
        ...,
        min_length=1,
        max_length=2000,
        description="Safe text snippet sanitized from PII and confidential secrets."
    )
    verified_at: datetime = Field(
        default_factory=lambda: datetime.now(dt_timezone.utc),
        description="UTC timestamp of real-time database post-verification."
    )
    confidence_score: float = Field(
        default=1.0,
        ge=0.0,
        le=1.0,
        description="Retrieval confidence or cosine similarity score."
    )

    @field_validator('safe_snippet')
    @classmethod
    def validate_no_raw_secrets(cls, value: str) -> str:
        """Ensures safe snippet contains zero sensitive API tokens or passwords."""
        return validate_clean_string(value, field_name="safe_snippet")


# =============================================================================
# REQUEST DTO
# =============================================================================

class SalesGuidanceRequestDTO(BaseModel):
    """
    Request payload for cited sales guidance and product fit analysis.
    Validates query constraints and record context dependencies.
    """
    model_config = ConfigDict(frozen=True, extra='forbid')

    query: str = Field(
        ...,
        min_length=1,
        max_length=2000,
        description="Customer or sales query needing guidance or product recommendations."
    )
    deal_id: Optional[int] = Field(
        default=None,
        ge=1,
        description="Optional Deal primary key for scoped contextual guidance."
    )
    request_id: Optional[int] = Field(
        default=None,
        ge=1,
        description="Optional Request primary key for scoped contextual guidance."
    )
    scope: str = Field(
        default="global",
        max_length=50,
        description="Query scope: 'global', 'deal', 'request', or 'record'."
    )
    top_k: int = Field(
        default=5,
        ge=1,
        le=50,
        description="Maximum number of candidate citations to retrieve."
    )
    min_similarity: float = Field(
        default=0.5,
        ge=0.0,
        le=1.0,
        description="Minimum vector cosine similarity threshold."
    )
    include_product_fit: bool = Field(
        default=True,
        description="Whether to perform product fit evaluation alongside knowledge retrieval."
    )

    @field_validator('query')
    @classmethod
    def validate_query(cls, value: str) -> str:
        return validate_clean_string(value, field_name="query")

    @model_validator(mode='after')
    def validate_record_context(self) -> 'SalesGuidanceRequestDTO':
        """
        Enforces record context validation:
        If scope requires record context (not 'global'), either deal_id or request_id must be provided.
        """
        record_context_scopes = {'deal', 'request', 'record', 'scoped'}
        if self.scope == 'deal' and self.deal_id is None:
            raise ValueError("Scope 'deal' requires deal_id.")
        elif self.scope == 'request' and self.request_id is None:
            raise ValueError("Scope 'request' requires request_id.")
        elif self.scope in record_context_scopes:
            if self.deal_id is None and self.request_id is None:
                raise ValueError(
                    f"Scope '{self.scope}' requires either deal_id or request_id to be provided."
                )
        return self


# =============================================================================
# PRODUCT FIT ITEM DTO
# =============================================================================

class ProductFitItemDTO(BaseModel):
    """
    Detailed evaluation item for an individual recommended product.
    Strictly descriptive data transfer object (non-ORM).
    """
    model_config = ConfigDict(frozen=True, extra='forbid')

    product_id: int = Field(..., ge=1, description="Primary key (PK) of product in CRM.")
    product_name: str = Field(..., min_length=1, max_length=255, description="Commercial product name.")
    fit_status: ProductFitStatus = Field(..., description="Compatibility level.")
    compatibility_score: float = Field(
        default=0.0,
        ge=0.0,
        le=1.0,
        description="Quantified fit score between 0.0 and 1.0."
    )
    fit_reasons: List[str] = Field(
        default_factory=list,
        description="Grounded reasons explaining product recommendation."
    )
    governing_policies: List[str] = Field(
        default_factory=list,
        description="Governing policy codes or titles establishing fit/eligibility."
    )
    citation_ids: List[str] = Field(
        default_factory=list,
        description="References to verified CitationDTO identifiers."
    )
    key_assumptions: List[str] = Field(
        default_factory=list,
        description="Key assumptions made regarding this product recommendation."
    )
    uncertainty_tier: UncertaintyLevel = Field(
        default=UncertaintyLevel.LOW,
        description="Uncertainty tier for this individual product recommendation."
    )

    @field_validator('product_name')
    @classmethod
    def validate_name(cls, value: str) -> str:
        return validate_clean_string(value, field_name="product_name")


# =============================================================================
# PRODUCT FIT DRAFT DTO (INVAR-P09-01 ENFORCEMENT)
# =============================================================================

class ProductFitDraftDTO(BaseModel):
    """
    Read-only draft proposal for product fit recommendation.
    BẤT BIẾN INVAR-P09-01:
    - Luôn luôn là DRAFT (is_draft=True, draft_status='DRAFT').
    - Tuyệt đối cấm tự động lưu hay chuyển sang APPLIED.
    - Bắt buộc kiểm duyệt bởi con người (human_verification_required=True).
    """
    model_config = ConfigDict(frozen=True, extra='forbid')

    deal_id: Optional[int] = Field(default=None, ge=1, description="Target Deal PK if scoped.")
    request_id: Optional[int] = Field(default=None, ge=1, description="Target Request PK if scoped.")
    is_draft: bool = Field(
        default=True,
        description="INVAR-P09-01: Always True. Non-draft state is strictly forbidden."
    )
    draft_status: str = Field(
        default="DRAFT",
        description="INVAR-P09-01: Always 'DRAFT'. Applied or committed states forbidden."
    )
    overall_status: ProductFitStatus = Field(
        ...,
        description="Overall aggregate compatibility verdict."
    )
    recommended_products: List[ProductFitItemDTO] = Field(
        default_factory=list,
        description="List of evaluated product fit items."
    )
    key_assumptions: List[str] = Field(
        default_factory=list,
        description="Critical business assumptions underlying this analysis."
    )
    confidence_level: UncertaintyLevel = Field(
        ...,
        description="Overall uncertainty level of the recommendations."
    )
    total_evidence_count: int = Field(
        default=0,
        ge=0,
        description="Total number of citations and evidence points supporting draft."
    )
    human_verification_required: bool = Field(
        default=True,
        description="INVAR-P09-01: Operator/Sales human review is mandatory before applying."
    )
    generated_at: datetime = Field(
        default_factory=lambda: datetime.now(dt_timezone.utc),
        description="UTC generation timestamp."
    )
    notice: str = Field(
        default="Bản nháp gợi ý từ AI - Chỉ đọc, chưa áp dụng vào CRM. Bắt buộc nhân viên kiểm tra xác nhận.",
        description="Read-only draft advisory notice."
    )

    @model_validator(mode='after')
    def enforce_invar_p09_01(self) -> 'ProductFitDraftDTO':
        """
        Enforces INVAR-P09-01 Zero Domain Mutation invariant:
        is_draft must be True, draft_status must be 'DRAFT', and human verification must be True.
        """
        if self.is_draft is not True:
            raise ValueError(
                "INVAR-P09-01: is_draft must always be True (Draft mode is mandatory for AI recommendations)."
            )
        if self.draft_status != "DRAFT":
            raise ValueError(
                f"INVAR-P09-01: draft_status must always be 'DRAFT' (got '{self.draft_status}'). "
                "Domain mutation is strictly forbidden."
            )
        if self.human_verification_required is not True:
            raise ValueError(
                "INVAR-P09-01: human_verification_required must always be True."
            )
        return self


# =============================================================================
# RESPONSE DTO (INVAR-P09-02 & INVAR-P09-03 ENFORCEMENT)
# =============================================================================

class SalesGuidanceResponseDTO(BaseModel):
    """
    Standard response contract for Cited Sales Guidance.
    Enforces:
    - INVAR-P09-02: GROUNDED_ANSWER requires at least one verified citation.
    - INVAR-P09-03: NO_RELEVANT_KNOWLEDGE strictly enforces confidence = 0.0 (Zero Fabricated Confidence).
    """
    model_config = ConfigDict(frozen=True, extra='forbid')

    status: GuidanceStatus = Field(
        ...,
        description="Final guidance adjudication status."
    )
    answer_text: Optional[str] = Field(
        default=None,
        description="Grounded guidance answer text. None when NO_RELEVANT_KNOWLEDGE or ERROR."
    )
    citations: List[CitationDTO] = Field(
        default_factory=list,
        description="Verified citations supporting the answer."
    )
    confidence: float = Field(
        default=0.0,
        ge=0.0,
        le=1.0,
        description="Mathematical confidence score (strictly 0.0 when NO_RELEVANT_KNOWLEDGE)."
    )
    uncertainty: UncertaintyLevel = Field(
        default=UncertaintyLevel.LOW,
        description="Uncertainty classification tier."
    )
    product_fit_draft: Optional[ProductFitDraftDTO] = Field(
        default=None,
        description="Optional read-only product fit draft proposal."
    )
    key_assumptions: List[str] = Field(
        default_factory=list,
        description="Explicit business assumptions surfaced during synthesis."
    )
    human_verification_required: bool = Field(
        default=False,
        description="Whether this response requires explicit human verification before acting."
    )
    active_index_run_id: str = Field(
        default="",
        description="Active KnowledgeIndexRun identifier used for retrieval."
    )
    active_version: int = Field(
        default=0,
        ge=0,
        description="Monotonic knowledge index version number."
    )
    context_hash: str = Field(
        default="",
        description="SHA-256 hash of context inputs for deterministic replay."
    )
    model_release: str = Field(
        default="sales-guidance-v1",
        description="Release identifier of the guidance reasoning model/node."
    )
    cached: bool = Field(
        default=False,
        description="Whether response was served from scoped cache."
    )
    reason_code: Optional[str] = Field(
        default=None,
        description="Standard machine-readable reason code (e.g. 'NO_VERIFIED_EVIDENCE', 'POLICY_CONFLICT')."
    )
    handoff_reason: Optional[str] = Field(
        default=None,
        description="Detailed explanation when status is HANDOFF_REQUIRED."
    )
    error_message: Optional[str] = Field(
        default=None,
        description="Diagnostic error message when status is ERROR."
    )
    generated_at: datetime = Field(
        default_factory=lambda: datetime.now(dt_timezone.utc),
        description="UTC response generation timestamp."
    )

    @model_validator(mode='after')
    def validate_invariants(self) -> 'SalesGuidanceResponseDTO':
        """
        Enforces strict safety invariants:
        - INVAR-P09-03: When status is NO_RELEVANT_KNOWLEDGE, confidence must be exactly 0.0.
        - INVAR-P09-02: When status is GROUNDED_ANSWER, must have >= 1 verified citations and non-empty answer.
        - HANDOFF_REQUIRED: Must provide either reason_code or handoff_reason.
        - ERROR: Must provide either error_message or reason_code.
        """
        # INVAR-P09-03 Fail-Closed No-Answer
        if self.status == GuidanceStatus.NO_RELEVANT_KNOWLEDGE:
            if self.confidence != 0.0:
                raise ValueError(
                    f"INVAR-P09-03: confidence must be 0.0 when status is NO_RELEVANT_KNOWLEDGE (got {self.confidence}). "
                    "Zero Fabricated Confidence invariant violated."
                )

        # INVAR-P09-02 Grounded Answer Verification
        if self.status == GuidanceStatus.GROUNDED_ANSWER:
            if not self.citations:
                raise ValueError(
                    "INVAR-P09-02: GROUNDED_ANSWER requires at least one verified citation."
                )
            if not self.answer_text or not self.answer_text.strip():
                raise ValueError(
                    "GROUNDED_ANSWER requires non-empty answer_text."
                )

        # HANDOFF_REQUIRED safety
        if self.status == GuidanceStatus.HANDOFF_REQUIRED:
            if not self.handoff_reason and not self.reason_code:
                raise ValueError(
                    "HANDOFF_REQUIRED status requires either handoff_reason or reason_code to be specified."
                )

        # ERROR safety
        if self.status == GuidanceStatus.ERROR:
            if not self.error_message and not self.reason_code:
                raise ValueError(
                    "ERROR status requires either error_message or reason_code to be specified."
                )

        return self
