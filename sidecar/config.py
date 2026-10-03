"""
Sidecar configuration via Pydantic BaseSettings.
INVAR-P04-01: Sidecar config is completely decoupled from Django.
Zero CRM database access. Direct DB connection strings are strictly forbidden.
"""

from pathlib import Path
from typing import Optional
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

_BASE_DIR = Path(__file__).resolve().parent


class SidecarSettings(BaseSettings):
    """
    Sidecar Runtime Configuration.
    Enforces fail-closed validation and process isolation.
    """
    model_config = SettingsConfigDict(
        env_file=(
            str(_BASE_DIR / ".env"),
            "sidecar/.env",
            ".env",
        ),
        env_file_encoding="utf-8",
        extra="forbid",  # INVAR-P04-03: Fail-closed on unknown fields
    )

    # Runtime Network Configuration
    SIDECAR_HOST: str = Field(default="0.0.0.0", description="Bind address")
    SIDECAR_PORT: int = Field(default=8001, description="Sidecar internal listening port")

    # Google Gemini Provider (Enterprise / Vertex AI / Paid Tier)
    GEMINI_API_KEY: str = Field(default="mock-key-dev", description="Gemini API Key or Vertex AI credentials")
    GEMINI_MODEL: str = Field(default="gemini-3.6-flash", description="Pinned model release")
    GEMINI_TIMEOUT_SECONDS: int = Field(default=30, description="Absolute call timeout")
    GEMINI_MAX_OUTPUT_TOKENS: int = Field(default=4096, description="Output token cap")
    GEMINI_REGION: str = Field(default="asia-southeast1", description="Data residency region")
    GEMINI_USE_VERTEX_AI: bool = Field(default=False, description="Use Vertex AI GCP Enterprise backend")

    # Service Authentication (Ed25519 Asymmetric Verification)
    AUTH_PUBLIC_KEY_PATH: str = Field(
        default="sidecar/keys/worker_ed25519.pub",
        description="Path to Django worker Ed25519 public key"
    )
    AUTH_EXPECTED_ISSUER: str = Field(
        default="urn:django:control-plane:worker",
        description="Expected JWT issuer from Django"
    )
    AUTH_EXPECTED_AUDIENCE: str = Field(
        default="urn:sidecar:langgraph:reasoning",
        description="Expected JWT audience for Sidecar"
    )

    # Execution Budget & Safety Limits
    MAX_GRAPH_STEPS: int = Field(default=10, description="Hard recursion limit for StateGraph")
    TOOL_BUDGET: int = Field(default=5, description="Max tool invocations per run")
    TOKEN_CEILING: int = Field(default=15000, description="Max token limit per run")

    # Observability (PII-redacted sink)
    OTEL_EXPORTER_OTLP_ENDPOINT: Optional[str] = Field(default=None, description="OTLP collector endpoint")


settings = SidecarSettings()
