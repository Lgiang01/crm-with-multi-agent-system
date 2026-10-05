import functools
from django.conf import settings
from agent_runtime.api.envelope import api_error

FEATURE_FLAG_GOVERNANCE_COCKPIT = "FEATURE_FLAG_GOVERNANCE_COCKPIT"


class KillSwitchActiveError(Exception):
    """Raised when an operation is attempted while the Control Plane or Governance Cockpit is disabled."""
    pass


def is_control_plane_enabled() -> bool:
    """
    Check if the Django Control Plane is enabled.
    Can be dynamically toggled via settings.CONTROL_PLANE_ENABLED.
    Provides sub-second rollback (< 1s).
    """
    return bool(getattr(settings, 'CONTROL_PLANE_ENABLED', True))


def is_governance_cockpit_enabled() -> bool:
    """
    Check if the Phase 05 Governance Cockpit is enabled.
    Requires both CONTROL_PLANE_ENABLED and FEATURE_FLAG_GOVERNANCE_COCKPIT to be True.
    Executes in < 1ms via in-memory settings check.
    """
    if not is_control_plane_enabled():
        return False
    return bool(getattr(settings, FEATURE_FLAG_GOVERNANCE_COCKPIT, True))


def check_governance_cockpit_enabled() -> None:
    """Raise KillSwitchActiveError if either Control Plane or Governance Cockpit is disabled."""
    if not is_governance_cockpit_enabled():
        raise KillSwitchActiveError(
            "Governance Cockpit is currently disabled via kill switch "
            "(FEATURE_FLAG_GOVERNANCE_COCKPIT=False or CONTROL_PLANE_ENABLED=False)"
        )


def require_control_plane(view_func):
    """
    Decorator for API views to enforce the Control Plane Kill Switch.
    Returns HTTP 503 SERVICE_UNAVAILABLE in < 1ms when disabled.
    """
    @functools.wraps(view_func)
    def wrapped_view(request, *args, **kwargs):
        if not is_control_plane_enabled():
            return api_error(
                code="SERVICE_UNAVAILABLE",
                message="Control Plane is currently disabled via global kill switch (CONTROL_PLANE_ENABLED=False)",
                status_code=503
            )
        return view_func(request, *args, **kwargs)
    return wrapped_view


def require_governance_cockpit(view_func):
    """
    Decorator for Governance Cockpit API views to enforce both CONTROL_PLANE_ENABLED
    and FEATURE_FLAG_GOVERNANCE_COCKPIT kill switches in < 1ms.
    Maintains backward compatibility with CONTROL_PLANE_ENABLED=False (SERVICE_UNAVAILABLE)
    and returns 503 KILL_SWITCH_ACTIVE when FEATURE_FLAG_GOVERNANCE_COCKPIT=False.
    """
    @functools.wraps(view_func)
    def wrapped_view(request, *args, **kwargs):
        if not is_control_plane_enabled():
            return api_error(
                code="SERVICE_UNAVAILABLE",
                message="Control Plane is currently disabled via global kill switch (CONTROL_PLANE_ENABLED=False)",
                status_code=503
            )
        if not bool(getattr(settings, FEATURE_FLAG_GOVERNANCE_COCKPIT, True)):
            return api_error(
                code="KILL_SWITCH_ACTIVE",
                message="Governance Cockpit is currently disabled via kill switch (FEATURE_FLAG_GOVERNANCE_COCKPIT=False)",
                details={
                    "feature_flag": FEATURE_FLAG_GOVERNANCE_COCKPIT,
                    "service_status": "SERVICE_UNAVAILABLE",
                },
                status_code=503
            )
        return view_func(request, *args, **kwargs)
    return wrapped_view


SETTING_WORKSPACE_BFF_ENABLED = "WORKSPACE_BFF_ENABLED"
SETTING_BFF_AUDIENCE_GENERATION = "BFF_AUDIENCE_GENERATION"


def is_workspace_bff_enabled() -> bool:
    """
    Check if the Workspace BFF is enabled.
    Requires CONTROL_PLANE_ENABLED to be True and WORKSPACE_BFF_ENABLED to be True.
    Executes in < 1ms via in-memory settings check (< 10ms latency SLA).
    """
    if not is_control_plane_enabled():
        return False
    return bool(getattr(settings, SETTING_WORKSPACE_BFF_ENABLED, True))


def get_bff_audience_generation() -> int:
    """
    Get the current active audience revocation generation for Workspace BFF.
    Defaults to 1. Bumping this generation instantly revokes all tokens with older generations.
    """
    return int(getattr(settings, SETTING_BFF_AUDIENCE_GENERATION, 1))


def require_workspace_bff(view_func):
    """
    Decorator for Workspace BFF API views to enforce WORKSPACE_BFF_ENABLED kill switch.
    Latency benchmark: executes in < 1ms (SLA < 10ms).
    Returns HTTP 503 SERVICE_UNAVAILABLE when disabled.
    """
    @functools.wraps(view_func)
    def wrapped_view(request, *args, **kwargs):
        if not is_workspace_bff_enabled():
            return api_error(
                code="SERVICE_UNAVAILABLE",
                message="Workspace BFF is currently disabled via kill switch (WORKSPACE_BFF_ENABLED=False or CONTROL_PLANE_ENABLED=False)",
                details={
                    "service": "WORKSPACE_BFF",
                    "status": "DISABLED"
                },
                status_code=503
            )
        return view_func(request, *args, **kwargs)
    return wrapped_view

