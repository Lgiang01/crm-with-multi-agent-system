"""
Admin Cockpit Monitoring Views for AI Reasoning Sidecar.
Provides health, readiness, and kill switch status to administrators.
"""

import time
from typing import Any, Dict
import httpx
from django.conf import settings
from django.views import View

from agent_runtime.api.envelope import api_error, api_success
from agent_runtime.policy.actor_context import ActorContext


class SidecarHealthCheckView(View):
    """
    GET /api/v1/cockpit/sidecar-health
    Returns operational health and readiness metrics of the AI Reasoning Sidecar.
    Restricted to superusers and managers.
    """

    def get(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return api_error(
                code="AUTHENTICATION_REQUIRED",
                message="User must be authenticated",
                status_code=401,
            )

        actor_context = ActorContext.from_user(request.user)
        if not (actor_context.is_superuser or actor_context.is_manager):
            return api_error(
                code="FORBIDDEN",
                message="Access restricted to administrators and managers",
                status_code=403,
            )

        sidecar_enabled = getattr(settings, "SIDECAR_ENABLED", True)
        base_url = getattr(settings, "SIDECAR_BASE_URL", "http://127.0.0.1:8001").rstrip("/")

        health_data: Dict[str, Any] = {
            "sidecar_enabled": sidecar_enabled,
            "base_url": base_url,
            "kill_switch_active": not sidecar_enabled,
        }

        if not sidecar_enabled:
            return api_success(data=health_data)

        start_time = time.perf_counter()
        try:
            with httpx.Client(timeout=2.0) as client:
                health_resp = client.get(f"{base_url}/healthz")
                ready_resp = client.get(f"{base_url}/readyz")

            duration_ms = (time.perf_counter() - start_time) * 1000

            health_data["reachable"] = (health_resp.status_code == 200)
            health_data["latency_ms"] = round(duration_ms, 2)
            health_data["healthz"] = health_resp.json() if health_resp.status_code == 200 else None
            health_data["readyz"] = ready_resp.json() if ready_resp.status_code == 200 else None

        except Exception as e:
            health_data["reachable"] = False
            health_data["error"] = str(e)

        return api_success(data=health_data)
