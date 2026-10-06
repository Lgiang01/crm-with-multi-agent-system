"""
Citation DTO schema for Sidecar API.
INVAR-P04-03 / INVAR-P07-02: Fail-closed on unknown fields via extra='forbid', frozen=True.
"""

from datetime import datetime
from typing import List, Union
from pydantic import BaseModel, ConfigDict, Field, field_validator


class CitationDTO(BaseModel):
    """
    Immutable verified knowledge citation attached to context.
    Strictly validated for knowledge retrieval evidence.
    """
    model_config = ConfigDict(extra="forbid", frozen=True)

    citation_id: str = Field(..., description="Unique citation identifier")
    source_model: str = Field(..., description="Originating source model, e.g. help.paragraph or crm.product")
    source_id: str = Field(..., description="Primary key / identifier of source entity")
    source_revision: str = Field(..., description="Content hash / revision stamp of source")
    graph_path: List[str] = Field(default_factory=list, description="Entity relation path traversed")
    safe_snippet: str = Field(..., description="Sanitized and redacted content snippet")
    verified_at: str = Field(..., description="ISO 8601 timestamp string of verification")

    @field_validator("verified_at", mode="before")
    @classmethod
    def serialize_verified_at(cls, value: Union[str, datetime]) -> str:
        if isinstance(value, datetime):
            return value.isoformat()
        return str(value)
