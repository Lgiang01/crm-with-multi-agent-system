import functools
from django.conf import settings
from agent_runtime.api.envelope import api_error


class KillSwitchActiveError(Exception):
    """Raised when an operation is attempted while the Control Plane is disabled."""
    pass


def is_control_plane_enabled() -> bool:
    """
    Check if the Django Control Plane is enabled.
    Can be dynamically toggled via settings.CONTROL_PLANE_ENABLED.
    Provides sub-second rollback (< 1s).
    """
    return bool(getattr(settings, 'CONTROL_PLANE_ENABLED', True))


def require_control_plane(view_func):
    """
    Decorator for API views to enforce the Kill Switch.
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
