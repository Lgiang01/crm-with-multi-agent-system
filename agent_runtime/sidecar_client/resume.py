"""
SidecarClient helper for resuming an interrupted AgentRun (WP4 HITL closure).
"""

import uuid
from typing import TYPE_CHECKING, Any, Dict, Optional, Union
import httpx
from pydantic import ValidationError

from agent_runtime.dto.sidecar_dtos import (
    AgentRunResponseDTO,
    AgentRunResumeRequestDTO,
)
from agent_runtime.sidecar_client.client import (
    SidecarClientError,
    SidecarConnectionError,
    SidecarKillSwitchActiveError,
    SidecarResponseError,
    SidecarTimeoutError,
)

if TYPE_CHECKING:
    from agent_runtime.sidecar_client.client import SidecarClient


def resume_agent_run(
    client: "SidecarClient",
    run_id: Union[str, uuid.UUID],
    resume_payload: Union[Dict[str, Any], AgentRunResumeRequestDTO],
    timeout_seconds: Optional[float] = None,
    custom_jti: Optional[str] = None,
) -> AgentRunResponseDTO:
    """
    Synchronously dispatch a Human-in-the-Loop resume decision to the Sidecar.

    - Generates a new JWT token with fresh JTI and nonce to prevent replay collisions.
    - Signs token with Ed25519 private key.
    - POSTs to /v1/agent-runs/{run_id}/resume.
    - Validates response schema and returns AgentRunResponseDTO.
    """
    if not client.is_enabled():
        raise SidecarKillSwitchActiveError("Sidecar reasoning is disabled via SIDECAR_ENABLED=False")

    timeout = timeout_seconds or client.default_timeout_seconds

    # Validate payload fail-closed
    if isinstance(resume_payload, AgentRunResumeRequestDTO):
        payload_dict = resume_payload.model_dump(mode="json")
    elif isinstance(resume_payload, dict):
        try:
            validated = AgentRunResumeRequestDTO.model_validate(resume_payload)
            payload_dict = validated.model_dump(mode="json")
        except ValidationError as e:
            raise SidecarClientError(f"Invalid resume request payload: {e}") from e
    else:
        raise TypeError(f"Unsupported resume_payload type: {type(resume_payload)}")

    token = client.signer.generate_token(run_id=run_id, custom_jti=custom_jti)
    url = f"{client.base_url}/v1/agent-runs/{run_id}/resume"

    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
        "Accept": "application/json",
        "X-Request-ID": str(uuid.uuid4()),
    }

    try:
        with httpx.Client(timeout=timeout) as http_client:
            response = http_client.post(url, json=payload_dict, headers=headers)
    except httpx.TimeoutException as e:
        raise SidecarTimeoutError(f"Sidecar resume timed out after {timeout}s: {e}") from e
    except httpx.NetworkError as e:
        raise SidecarConnectionError(f"Failed to connect to sidecar at {url}: {e}") from e
    except httpx.HTTPError as e:
        raise SidecarClientError(f"HTTP client error during resume: {e}") from e

    if response.status_code != 200:
        raise SidecarResponseError(
            status_code=response.status_code,
            message=response.text,
        )

    try:
        return AgentRunResponseDTO.model_validate(response.json())
    except ValidationError as e:
        raise SidecarClientError(f"Sidecar response schema validation failed: {e}") from e
