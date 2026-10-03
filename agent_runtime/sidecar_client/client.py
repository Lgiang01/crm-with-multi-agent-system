"""
HTTP Client for Django Control Plane worker to communicate with AI Reasoning Sidecar.
Enforces Ed25519 authentication, sub-second timeout controls, and fail-closed handling.
"""

import uuid
from typing import Any, Dict, Optional, Union
import httpx
from django.conf import settings

from agent_runtime.sidecar_client.signer import SidecarSigner


class SidecarClientError(Exception):
    """Base exception for all sidecar client errors."""
    pass


class SidecarConnectionError(SidecarClientError):
    """Raised when connection to sidecar fails or is refused."""
    pass


class SidecarTimeoutError(SidecarClientError):
    """Raised when sidecar execution exceeds the configured timeout."""
    pass


class SidecarResponseError(SidecarClientError):
    """Raised when sidecar returns a non-2xx status code."""
    def __init__(self, status_code: int, message: str):
        self.status_code = status_code
        self.message = message
        super().__init__(f"Sidecar returned status {status_code}: {message}")


class SidecarKillSwitchActiveError(SidecarClientError):
    """Raised immediately when SIDECAR_ENABLED is False (latency <10ms)."""
    pass


class SidecarClient:
    """
    Client used by Django background workers to invoke the reasoning sidecar.
    """

    def __init__(
        self,
        base_url: Optional[str] = None,
        signer: Optional[SidecarSigner] = None,
        default_timeout_seconds: float = 30.0,
    ):
        self.base_url = (base_url or getattr(settings, "SIDECAR_BASE_URL", "http://127.0.0.1:8001")).rstrip("/")
        self.signer = signer or SidecarSigner()
        self.default_timeout_seconds = default_timeout_seconds

    def is_enabled(self) -> bool:
        """Check if sidecar invocation is permitted by feature flag / kill switch."""
        return getattr(settings, "SIDECAR_ENABLED", True)

    def execute_run(
        self,
        run_id: Union[str, uuid.UUID],
        request_payload: Dict[str, Any],
        timeout_seconds: Optional[float] = None,
        custom_jti: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Synchronously dispatch an agent reasoning task to the Sidecar.

        INVAR-P04-02: One-way call returning synchronous ResponseDTO.
        Raises:
            SidecarKillSwitchActiveError: if SIDECAR_ENABLED is False (<10ms).
            SidecarTimeoutError: if sidecar does not respond within timeout.
            SidecarConnectionError: if network communication fails.
            SidecarResponseError: if sidecar returns 4xx or 5xx.
        """
        if not self.is_enabled():
            raise SidecarKillSwitchActiveError("Sidecar reasoning is disabled via SIDECAR_ENABLED=False")

        timeout = timeout_seconds or self.default_timeout_seconds
        token = self.signer.generate_token(run_id=run_id, custom_jti=custom_jti)
        url = f"{self.base_url}/v1/agent-runs/{run_id}"

        headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "Accept": "application/json",
            "X-Request-ID": str(uuid.uuid4()),
        }

        try:
            with httpx.Client(timeout=timeout) as client:
                response = client.post(url, json=request_payload, headers=headers)
        except httpx.TimeoutException as e:
            raise SidecarTimeoutError(f"Sidecar timed out after {timeout}s: {e}") from e
        except httpx.NetworkError as e:
            raise SidecarConnectionError(f"Failed to connect to sidecar at {url}: {e}") from e
        except httpx.HTTPError as e:
            raise SidecarClientError(f"HTTP client error: {e}") from e

        if response.status_code != 200:
            raise SidecarResponseError(
                status_code=response.status_code,
                message=response.text,
            )

        return response.json()

    def resume_run(
        self,
        run_id: Union[str, uuid.UUID],
        resume_payload: Union[Dict[str, Any], Any],
        timeout_seconds: Optional[float] = None,
        custom_jti: Optional[str] = None,
    ) -> Any:
        """
        Synchronously dispatch a Human-in-the-Loop resume decision to the Sidecar.
        INVAR-P04-02: Synchronous transport returning validated AgentRunResponseDTO.
        """
        from agent_runtime.sidecar_client.resume import resume_agent_run

        return resume_agent_run(
            client=self,
            run_id=run_id,
            resume_payload=resume_payload,
            timeout_seconds=timeout_seconds,
            custom_jti=custom_jti,
        )
