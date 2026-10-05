"""
agent_runtime/api/workspace.py

Phase 06 WP1 Workspace Bootstrap Endpoint:
GET /workspace/bootstrap & GET /api/v1/workspace/bootstrap
Enforces:
- @require_GET and @require_workspace_bff kill switch.
- Dual authentication: BFF server token exchange or Django authenticated session.
- Response schema: kind, capabilities, scope, navigation, feature_states, release.
- Zero raw token leakage in response payload.
"""

import logging
from typing import Any, Dict, List

from django.conf import settings
from django.contrib import admin
from django.utils.decorators import method_decorator
from django.views import View
from django.views.decorators.http import require_GET

from agent_runtime.api.envelope import api_error, api_success
from agent_runtime.kill_switch import require_workspace_bff
from agent_runtime.models.agent_release import AgentRelease
from agent_runtime.policy.actor_context import ActorContext
from agent_runtime.services.bff_auth import BFFTokenExchangeService
from common.site.dashboard import resolve_dashboard_kind

logger = logging.getLogger(__name__)

# 6 AI Features strictly marked unavailable in Phase 06 with target rollout phases
AI_FEATURE_STATES: Dict[str, Dict[str, Any]] = {
    "knowledge_badge": {
        "status": "unavailable",
        "target_phase": 9,
        "description": "AI Knowledge Citation Badge",
    },
    "smart_reply": {
        "status": "unavailable",
        "target_phase": 9,
        "description": "AI Smart Reply Draft",
    },
    "request_ai_conversion": {
        "status": "unavailable",
        "target_phase": 8,
        "description": "Request AI Dedup & Conversion",
    },
    "deal_stage_proposals": {
        "status": "unavailable",
        "target_phase": 10,
        "description": "Deal Stage Proposal Engine",
    },
    "task_ai_decomposition": {
        "status": "unavailable",
        "target_phase": 11,
        "description": "Task AI Decomposition",
    },
    "nlq_analytics": {
        "status": "unavailable",
        "target_phase": 12,
        "description": "Natural Language Query Analytics",
    },
}


def resolve_actor_capabilities(actor_ctx: ActorContext) -> List[str]:
    """
    Resolve authorized capabilities based on server-derived ActorContext.
    """
    caps = ["workspace:read"]
    if actor_ctx.is_superuser:
        caps.extend([
            "deals:read",
            "requests:read",
            "tasks:read",
            "admin:access",
            "analytics:read",
            "governance:read",
        ])
    elif actor_ctx.is_chief:
        caps.extend([
            "deals:read",
            "requests:read",
            "tasks:read",
            "chief:overview",
            "analytics:read",
        ])
    elif actor_ctx.is_superoperator or actor_ctx.is_operator:
        caps.extend([
            "requests:read",
            "operator:inbox",
        ])
    elif actor_ctx.is_manager:
        caps.extend([
            "deals:read",
            "sales:pipeline",
        ])
    elif actor_ctx.is_task_operator:
        caps.extend([
            "tasks:read",
            "task:workbench",
        ])
    else:
        caps.extend(["deals:read", "requests:read"])
    return sorted(list(set(caps)))


def sanitize_for_json(val: Any) -> Any:
    """Ensure data is serializable for JsonResponse without proxy/promise leaks."""
    if isinstance(val, dict):
        return {k: sanitize_for_json(v) for k, v in val.items()}
    elif isinstance(val, (list, tuple)):
        return [sanitize_for_json(x) for x in val]
    elif isinstance(val, (int, float, bool, type(None))):
        return val
    return str(val)


def get_filtered_navigation(request: Any, actor: Any) -> List[Dict[str, Any]]:
    """
    Retrieve navigation apps/models filtered strictly by actor permissions.
    """
    orig_user = getattr(request, "user", None)
    try:
        request.user = actor
        app_list = admin.site.get_app_list(request)
        return sanitize_for_json(app_list)
    except Exception as exc:
        logger.warning("Failed to resolve navigation available_apps: %s", exc)
        return []
    finally:
        if orig_user is not None:
            request.user = orig_user


def handle_workspace_bootstrap(request: Any):
    """
    Core handler for workspace bootstrap payload.
    """
    # 1. Dual Authentication: BFF Token Header vs Django Session
    has_token = bool(BFFTokenExchangeService.extract_token_from_request(request))
    actor = None

    if has_token:
        valid, err_code, binding = BFFTokenExchangeService.verify_session_binding(request)
        if not valid:
            return api_error(
                code=err_code or "AUTH_REQUIRED",
                message="Invalid or revoked BFF session binding",
                status_code=401,
            )
        actor = binding.actor
    else:
        # Fallback to standard Django session authentication
        if hasattr(request, "user") and getattr(request.user, "is_authenticated", False):
            actor = request.user
        else:
            return api_error(
                code="AUTH_REQUIRED",
                message="Authentication required. Please authenticate via session or BFF token.",
                status_code=401,
            )

    # 2. Resolve ActorContext and scope (DB-resolved roles)
    actor_ctx = ActorContext.from_user(actor, request=request)

    # Sync role attributes to actor instance if not already augmented
    for attr in ("is_superuser", "is_superoperator", "is_chief", "is_operator", "is_manager", "is_task_operator", "department_id"):
        if not hasattr(actor, attr) or getattr(actor, attr) is None:
            try:
                setattr(actor, attr, getattr(actor_ctx, attr))
            except Exception:
                pass

    # 3. Resolve primary dashboard kind (deterministic from ActorContext)
    kind = resolve_dashboard_kind(actor_ctx)
    is_global = bool(
        actor_ctx.is_superuser
        or actor_ctx.is_chief
        or actor_ctx.is_superoperator
        or (actor_ctx.department_id is None)
    )

    if is_global:
        scope_label = "Toàn hệ thống"
    else:
        scope_label = f"Phòng ban #{actor_ctx.department_id}"

    scope = {
        "scope_label": scope_label,
        "department_id": actor_ctx.department_id,
        "is_global_scope": is_global,
    }

    # 4. Resolve capabilities
    capabilities = resolve_actor_capabilities(actor_ctx)

    # 5. Resolve navigation
    navigation = get_filtered_navigation(request, actor)

    # 6. Active release metadata
    active_release = AgentRelease.objects.filter(is_active=True).first()
    release_info = {
        "release_id": str(active_release.id) if active_release else None,
        "version": active_release.version if active_release else None,
        "name": active_release.name if active_release else None,
        "shadow_evaluation_enabled": bool(getattr(settings, "SHADOW_EVALUATION_ENABLED", False)),
    }

    # 7. Assemble response envelope (Strictly zero raw token)
    response_data = {
        "kind": kind,
        "capabilities": capabilities,
        "scope": scope,
        "navigation": navigation,
        "feature_states": AI_FEATURE_STATES,
        "release": release_info,
    }

    return api_success(data=response_data)


@method_decorator(require_GET, name="dispatch")
@method_decorator(require_workspace_bff, name="dispatch")
class WorkspaceBootstrapView(View):
    """
    Class-based view for GET /workspace/bootstrap & GET /api/v1/workspace/bootstrap.
    """

    def get(self, request, *args, **kwargs):
        return handle_workspace_bootstrap(request)


@require_GET
@require_workspace_bff
def workspace_bootstrap_view(request):
    """
    Function-based view for GET /workspace/bootstrap & GET /api/v1/workspace/bootstrap.
    """
    return handle_workspace_bootstrap(request)
