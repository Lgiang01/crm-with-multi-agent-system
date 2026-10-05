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
from django.db.models import Q
from django.utils import timezone
from django.utils.decorators import method_decorator
from django.views import View
from django.views.decorators.http import require_GET

from agent_runtime.api.envelope import api_error, api_success
from agent_runtime.kill_switch import require_workspace_bff
from agent_runtime.models.agent_release import AgentRelease
from agent_runtime.policy.actor_context import ActorContext
from agent_runtime.services.bff_auth import BFFTokenExchangeService
from agent_runtime.services.workspace_projection import WorkspaceProjectionService
from common.site.dashboard import resolve_dashboard_kind
from crm.models import Deal, Lead, Request, Stage
from crm.utils.scoping import get_crm_scoped_queryset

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


def authenticate_workspace_actor(request: Any):
    """
    Dual Authentication helper: BFF Token Header vs Django Session.
    Returns (actor, error_response_or_None).
    """
    has_token = bool(BFFTokenExchangeService.extract_token_from_request(request))
    actor = None

    if has_token:
        valid, err_code, binding = BFFTokenExchangeService.verify_session_binding(request)
        if not valid:
            return None, api_error(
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
            return None, api_error(
                code="AUTH_REQUIRED",
                message="Authentication required. Please authenticate via session or BFF token.",
                status_code=401,
            )

    return actor, None


def sync_actor_attributes(actor: Any, actor_ctx: ActorContext) -> None:
    """Sync role attributes to actor instance if not already augmented."""
    for attr in (
        "is_superuser",
        "is_superoperator",
        "is_chief",
        "is_operator",
        "is_manager",
        "is_task_operator",
    ):
        if not hasattr(actor, attr) or getattr(actor, attr) is None:
            try:
                setattr(actor, attr, getattr(actor_ctx, attr))
            except Exception:
                pass

    # For superoperator and superuser: department_id should remain None unless explicitly scoped,
    # so get_crm_scoped_queryset can query across all their assigned department groups.
    if not (actor_ctx.is_superuser or actor_ctx.is_superoperator):
        if not hasattr(actor, "department_id") or getattr(actor, "department_id", None) is None:
            try:
                setattr(actor, "department_id", actor_ctx.department_id)
            except Exception:
                pass


def handle_workspace_bootstrap(request: Any):
    """
    Core handler for workspace bootstrap payload.
    """
    # 1. Dual Authentication: BFF Token Header vs Django Session
    actor, auth_err = authenticate_workspace_actor(request)
    if auth_err:
        return auth_err

    # 2. Resolve ActorContext and scope (DB-resolved roles)
    actor_ctx = ActorContext.from_user(actor, request=request)
    sync_actor_attributes(actor, actor_ctx)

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


# ==============================================================================
# WP2: Sales Workspace Deals Endpoint
# ==============================================================================
def handle_workspace_deals(request: Any):
    """
    Core handler for Sales Workspace Deals:
    GET /workspace/deals & GET /api/v1/workspace/deals
    """
    # 1. Dual Authentication: BFF Token Header vs Django Session
    actor, auth_err = authenticate_workspace_actor(request)
    if auth_err:
        return auth_err

    # 2. Resolve ActorContext
    actor_ctx = ActorContext.from_user(actor, request=request)
    sync_actor_attributes(actor, actor_ctx)

    # 3. Check role authorization (sales, chief, admin_ops, operator)
    is_allowed = bool(
        actor_ctx.is_superuser
        or actor_ctx.is_chief
        or actor_ctx.is_superoperator
        or actor_ctx.is_manager
        or actor_ctx.is_operator
    )
    if not is_allowed:
        return api_error(
            code="FORBIDDEN",
            message="Access denied: Deals workspace access restricted to sales, chief, operator, and administrator roles.",
            status_code=403,
        )

    # 4. Security: Cross-department parameter check (PERM-02)
    param_dept_id = request.GET.get("department_id")
    if param_dept_id:
        try:
            p_dept_id = int(param_dept_id)
        except (ValueError, TypeError):
            p_dept_id = None
        is_global = bool(
            actor_ctx.is_superuser or actor_ctx.is_chief or actor_ctx.is_superoperator
        )
        if (
            not is_global
            and actor_ctx.department_id is not None
            and p_dept_id != actor_ctx.department_id
        ):
            return api_error(
                code="FORBIDDEN",
                message="Cross-department access denied (PERM-02)",
                status_code=403,
            )

    # 5. CRM Queryset Scoping
    # If user is sales (is_manager): strictly scoped to own or co-owned deals
    is_sales_only = actor_ctx.is_manager and not (
        actor_ctx.is_superuser or actor_ctx.is_chief or actor_ctx.is_superoperator
    )

    deal_base_qs = get_crm_scoped_queryset(Deal.objects.all(), actor)
    if is_sales_only:
        deal_qs = deal_base_qs.filter(Q(owner=actor) | Q(co_owner=actor))
    else:
        deal_qs = deal_base_qs

    # 6. Query Filters
    q = request.GET.get("q", "").strip()
    if q:
        if q.lower().startswith("id") and q[2:].isdigit():
            target_pk = int(q[2:])
            if Deal.objects.filter(pk=target_pk).exists() and not deal_qs.filter(pk=target_pk).exists():
                return api_error(
                    code="FORBIDDEN",
                    message="Cross-department or cross-sales deal access denied",
                    status_code=403,
                )
            deal_qs = deal_qs.filter(pk=target_pk)
        elif q.lower().startswith("ticket:"):
            ticket_val = q[7:].strip()
            if Deal.objects.filter(ticket=ticket_val).exists() and not deal_qs.filter(ticket=ticket_val).exists():
                return api_error(
                    code="FORBIDDEN",
                    message="Cross-department or cross-sales deal access denied",
                    status_code=403,
                )
            deal_qs = deal_qs.filter(ticket=ticket_val)
        elif q.isdigit():
            deal_qs = deal_qs.filter(Q(pk=int(q)) | Q(ticket=q) | Q(name__icontains=q))
        else:
            deal_qs = deal_qs.filter(Q(name__icontains=q) | Q(ticket__icontains=q))

    # Stage filter
    stage_param = request.GET.get("stage")
    if stage_param:
        try:
            deal_qs = deal_qs.filter(stage_id=int(stage_param))
        except (ValueError, TypeError):
            pass

    # Urgent filter (next_step_date <= today)
    urgent_param = request.GET.get("urgent")
    if urgent_param in ("true", "1", "True", True):
        today = timezone.now().date()
        deal_qs = deal_qs.filter(next_step_date__lte=today)

    # 7. Aggregate metrics
    total_deals = deal_qs.count()
    total_leads = get_crm_scoped_queryset(Lead.objects.all(), actor).count()

    # Dynamic stages for funnel
    stages_qs = Stage.objects.all().order_by("index_number")
    if actor_ctx.department_id:
        dept_stages = stages_qs.filter(department=actor_ctx.department_id)
        if dept_stages.exists():
            stages_qs = dept_stages

    funnel = WorkspaceProjectionService.build_sales_funnel(deal_qs, stages_qs)

    # 8. Slicing & Projections
    try:
        limit = min(max(int(request.GET.get("limit", 20)), 1), 50)
    except (ValueError, TypeError):
        limit = 20

    try:
        page = max(int(request.GET.get("page", 1)), 1)
    except (ValueError, TypeError):
        page = 1

    offset = (page - 1) * limit

    paginated_deals = deal_qs.select_related(
        "stage", "currency", "owner", "co_owner", "department"
    ).order_by("-update_date", "-id")[offset : offset + limit]

    items = WorkspaceProjectionService.project_deals(
        paginated_deals, actor_ctx, request=request
    )

    state = "ready" if (total_deals > 0 or total_leads > 0) else "empty"
    unavailable_features = [
        "knowledge_badge",
        "smart_reply",
        "sales_forecast",
        "deal_stage_proposals",
    ]

    return api_success(
        data={
            "state": state,
            "total_deals": total_deals,
            "total_leads": total_leads,
            "funnel": funnel,
            "items": items,
            "unavailable_features": unavailable_features,
        }
    )


@method_decorator(require_GET, name="dispatch")
@method_decorator(require_workspace_bff, name="dispatch")
class WorkspaceDealsView(View):
    """
    Class-based view for GET /workspace/deals & GET /api/v1/workspace/deals.
    """

    def get(self, request, *args, **kwargs):
        return handle_workspace_deals(request)


@require_GET
@require_workspace_bff
def workspace_deals_view(request):
    """
    Function-based view for GET /workspace/deals & GET /api/v1/workspace/deals.
    """
    return handle_workspace_deals(request)


# ==============================================================================
# WP2/WP3: Operator Workspace Requests Endpoint
# ==============================================================================
def handle_workspace_requests(request: Any):
    """
    Core handler for Operator Workspace Requests:
    GET /workspace/requests & GET /api/v1/workspace/requests
    """
    # 1. Dual Authentication: BFF Token Header vs Django Session
    actor, auth_err = authenticate_workspace_actor(request)
    if auth_err:
        return auth_err

    # 2. Resolve ActorContext
    actor_ctx = ActorContext.from_user(actor, request=request)
    sync_actor_attributes(actor, actor_ctx)

    # 3. Check role authorization (operator, superoperator, chief, admin_ops)
    is_allowed = bool(
        actor_ctx.is_superuser
        or actor_ctx.is_chief
        or actor_ctx.is_superoperator
        or actor_ctx.is_operator
    )
    if not is_allowed:
        return api_error(
            code="FORBIDDEN",
            message="Access denied: Operator requests workspace access restricted to operator and administrator roles.",
            status_code=403,
        )

    # 4. Security: Cross-department parameter check (PERM-02)
    param_dept_id = request.GET.get("department_id")
    if param_dept_id:
        try:
            p_dept_id = int(param_dept_id)
        except (ValueError, TypeError):
            p_dept_id = None
        is_global = bool(
            actor_ctx.is_superuser or actor_ctx.is_chief or actor_ctx.is_superoperator
        )
        if (
            not is_global
            and actor_ctx.department_id is not None
            and p_dept_id != actor_ctx.department_id
        ):
            return api_error(
                code="FORBIDDEN",
                message="Cross-department access denied (PERM-02)",
                status_code=403,
            )

    # 5. CRM Queryset Scoping
    req_qs = get_crm_scoped_queryset(Request.objects.all(), actor)

    # Default to pending=True unless ?filter=all
    filter_param = request.GET.get("filter", "pending")
    if filter_param != "all":
        req_qs = req_qs.filter(pending=True)

    # Search filter q
    q = request.GET.get("q", "").strip()
    if q:
        if q.lower().startswith("id") and q[2:].isdigit():
            target_pk = int(q[2:])
            if Request.objects.filter(pk=target_pk).exists() and not req_qs.filter(pk=target_pk).exists():
                return api_error(
                    code="FORBIDDEN",
                    message="Cross-department request access denied",
                    status_code=403,
                )
            req_qs = req_qs.filter(pk=target_pk)
        elif q.lower().startswith("ticket:"):
            ticket_val = q[7:].strip()
            if Request.objects.filter(ticket=ticket_val).exists() and not req_qs.filter(ticket=ticket_val).exists():
                return api_error(
                    code="FORBIDDEN",
                    message="Cross-department request access denied",
                    status_code=403,
                )
            req_qs = req_qs.filter(ticket=ticket_val)
        elif q.isdigit():
            req_qs = req_qs.filter(Q(pk=int(q)) | Q(ticket=q) | Q(request_for__icontains=q))
        else:
            req_qs = req_qs.filter(Q(ticket__icontains=q) | Q(request_for__icontains=q))

    # 6. Slicing & Pagination
    total_requests = req_qs.count()

    try:
        limit = min(max(int(request.GET.get("limit", 20)), 1), 50)
    except (ValueError, TypeError):
        limit = 20

    try:
        page = max(int(request.GET.get("page", 1)), 1)
    except (ValueError, TypeError):
        page = 1

    offset = (page - 1) * limit

    paginated_reqs = req_qs.select_related(
        "lead_source", "department", "owner", "lead", "company"
    ).order_by("-creation_date", "-id")[offset : offset + limit]

    items = WorkspaceProjectionService.project_requests(
        paginated_reqs, actor_ctx, request=request
    )

    state = "ready" if total_requests > 0 else "empty"
    unavailable_features = [
        "ai_dedup_ranking",
        "one_click_ai_conversion",
        "omnichannel_live_queue",
    ]

    return api_success(
        data={
            "state": state,
            "total_requests": total_requests,
            "items": items,
            "unavailable_features": unavailable_features,
        }
    )


@method_decorator(require_GET, name="dispatch")
@method_decorator(require_workspace_bff, name="dispatch")
class WorkspaceRequestsView(View):
    """
    Class-based view for GET /workspace/requests & GET /api/v1/workspace/requests.
    """

    def get(self, request, *args, **kwargs):
        return handle_workspace_requests(request)


@require_GET
@require_workspace_bff
def workspace_requests_view(request):
    """
    Function-based view for GET /workspace/requests & GET /api/v1/workspace/requests.
    """
    return handle_workspace_requests(request)
