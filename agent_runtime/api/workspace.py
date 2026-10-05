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

import json
import logging
from decimal import Decimal
from typing import Any, Dict, List, Optional

from django.conf import settings
from django.contrib import admin
from django.contrib.contenttypes.models import ContentType
from django.db.models import Q
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.decorators import method_decorator
from django.views import View
from django.views.decorators.http import require_GET

from agent_runtime.api.envelope import api_error, api_success
from agent_runtime.kill_switch import require_workspace_bff
from agent_runtime.models.action_proposal import ActionProposal
from agent_runtime.models.agent_release import AgentRelease
from agent_runtime.models.agent_run import AgentRun
from agent_runtime.models.policy_decision import PolicyDecision
from agent_runtime.policy.actor_context import ActorContext, check_actor_permission
from agent_runtime.services.bff_auth import BFFTokenExchangeService
from agent_runtime.services.handoff_isolation import HandoffIsolationService
from agent_runtime.services.redaction import RedactionService
from agent_runtime.services.shadow_eval import ShadowEvaluationService
from agent_runtime.services.workspace_projection import (
    WorkspaceProjectionService,
    resolve_currency_symbol,
)
from common.site.dashboard import resolve_dashboard_kind
from common.utils.helpers import get_department_id
from crm.models import Deal, Lead, Request, Stage
from crm.services.dto import get_revision
from crm.utils.clarify_permission import clarify_permission
from crm.utils.scoping import get_crm_scoped_queryset
from tasks.models import Task
from tasks.utils.scoping import get_task_scoped_queryset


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


# ==============================================================================
# WP3: Workspace Detail & Deep Link Endpoint
# GET /workspace/<str:record_type>/<str:record_id>
# GET /api/v1/workspace/<str:record_type>/<str:record_id>
# ==============================================================================
SUPPORTED_DETAIL_RECORD_TYPES = {
    "deal",
    "request",
    "task",
    "run",
    "proposal",
}


def resolve_admin_url(
    record_type: str,
    obj_id: Any,
    actor: Any,
    actor_ctx: ActorContext,
) -> Optional[str]:
    """
    Resolve Django Admin change URL via namespace 'site:' if actor has administrative/staff rights.
    """
    has_admin_access = bool(
        getattr(actor, "is_staff", False)
        or actor_ctx.is_superuser
        or actor_ctx.is_chief
        or actor_ctx.is_manager
        or actor_ctx.is_operator
        or actor_ctx.is_superoperator
        or actor_ctx.is_task_operator
    )
    if not has_admin_access:
        return None

    url_mapping = {
        "deal": ("site:crm_deal_change", f"/crm/deal/{obj_id}/change/"),
        "request": ("site:crm_request_change", f"/crm/request/{obj_id}/change/"),
        "task": ("site:tasks_task_change", f"/tasks/task/{obj_id}/change/"),
        "run": (
            "site:agent_runtime_agentrun_change",
            f"/admin/agent_runtime/agentrun/{obj_id}/change/",
        ),
        "proposal": (
            "site:agent_runtime_actionproposal_change",
            f"/admin/agent_runtime/actionproposal/{obj_id}/change/",
        ),
    }

    if record_type in url_mapping:
        name, fallback = url_mapping[record_type]
        try:
            return reverse(name, args=(obj_id,))
        except Exception:
            return fallback

    return None


def build_audit_context(norm_type: str, obj: Any) -> Dict[str, Any]:
    """
    Assemble audit context for workspace detail view:
    - run_status
    - policy_decisions (verdict, reason_code)
    - related action proposals
    - evidence & citations
    """
    run_status = None
    decisions: List[Dict[str, Any]] = []
    proposals: List[Dict[str, Any]] = []
    evidence: List[str] = []
    citation: List[str] = []

    if norm_type == "run":
        run = obj
        run_status = run.status
        for pd in PolicyDecision.objects.filter(run=run).order_by("-decided_at")[:10]:
            decisions.append({
                "id": str(pd.id),
                "verdict": pd.verdict,
                "reason_code": pd.reason_code,
                "policy_version": pd.policy_version,
                "decided_at": pd.decided_at.isoformat(),
            })
        for p in ActionProposal.objects.filter(run=run).order_by("-created_at")[:10]:
            proposals.append({
                "id": str(p.id),
                "action_key": p.action_key,
                "status": p.status,
                "risk_tier": p.risk_tier,
                "created_at": p.created_at.isoformat(),
            })
            if p.evidence_revision_ids:
                evidence.extend(p.evidence_revision_ids)
        if run.input_event_key:
            citation.append(run.input_event_key)

    elif norm_type == "proposal":
        proposal = obj
        run = getattr(proposal, "run", None)
        run_status = run.status if run else None
        for pd in PolicyDecision.objects.filter(proposal=proposal).order_by("-decided_at")[:10]:
            decisions.append({
                "id": str(pd.id),
                "verdict": pd.verdict,
                "reason_code": pd.reason_code,
                "policy_version": pd.policy_version,
                "decided_at": pd.decided_at.isoformat(),
            })
        proposals.append({
            "id": str(proposal.id),
            "action_key": proposal.action_key,
            "status": proposal.status,
            "risk_tier": proposal.risk_tier,
            "created_at": proposal.created_at.isoformat(),
        })
        if proposal.evidence_revision_ids:
            evidence.extend(proposal.evidence_revision_ids)
            citation.extend(proposal.evidence_revision_ids)

    else:
        # Deal, Request, Task
        try:
            ct = ContentType.objects.filter(model=norm_type).first()
            if ct:
                runs = AgentRun.objects.filter(
                    target_content_type=ct,
                    target_object_id=str(obj.id),
                ).order_by("-created_at")[:5]

                if runs.exists():
                    run_status = runs[0].status
                    for r in runs:
                        for pd in PolicyDecision.objects.filter(run=r).order_by("-decided_at")[:5]:
                            decisions.append({
                                "id": str(pd.id),
                                "verdict": pd.verdict,
                                "reason_code": pd.reason_code,
                                "policy_version": pd.policy_version,
                                "decided_at": pd.decided_at.isoformat(),
                            })
                        for p in ActionProposal.objects.filter(run=r).order_by("-created_at")[:5]:
                            proposals.append({
                                "id": str(p.id),
                                "action_key": p.action_key,
                                "status": p.status,
                                "risk_tier": p.risk_tier,
                                "created_at": p.created_at.isoformat(),
                            })
                            if p.evidence_revision_ids:
                                evidence.extend(p.evidence_revision_ids)
        except Exception as exc:
            logger.warning(
                "Error fetching audit context for %s %s: %s",
                norm_type,
                getattr(obj, "id", None),
                exc,
            )

    # Deduplicate lists while preserving order
    evidence_clean = list(dict.fromkeys(evidence))
    citation_clean = list(dict.fromkeys(citation or evidence_clean))

    return {
        "run_status": run_status,
        "policy_decisions": decisions,
        "proposals": proposals,
        "evidence": evidence_clean,
        "citation": citation_clean,
    }


def handle_workspace_detail(request: Any, record_type: str, record_id: str):
    """
    Core handler for workspace detail deep link:
    GET /workspace/<record_type>/<record_id> & GET /api/v1/workspace/<record_type>/<record_id>

    Enforces:
    - @require_GET and @require_workspace_bff kill switch
    - Dual Authentication (BFF Token / Django Session)
    - Anti-enumeration resistance: Returns HTTP 403 FORBIDDEN_SCOPE
      for both out-of-scope and non-existent records.
    - Zero DB Mutation (INVAR-P06-02)
    - Handoff External Send Lock check (INVAR-P06-05)
    - Redaction via RedactionService.redact_dict
    """
    # 1. Dual Authentication: BFF Token Header vs Django Session
    actor, auth_err = authenticate_workspace_actor(request)
    if auth_err:
        return auth_err

    # 2. Resolve ActorContext
    actor_ctx = ActorContext.from_user(actor, request=request)
    sync_actor_attributes(actor, actor_ctx)

    # 3. Normalize record type
    norm_type = str(record_type).lower().strip()
    if norm_type.endswith("s") and norm_type[:-1] in SUPPORTED_DETAIL_RECORD_TYPES:
        norm_type = norm_type[:-1]

    if norm_type not in SUPPORTED_DETAIL_RECORD_TYPES:
        return api_error(
            code="FORBIDDEN_SCOPE",
            message=f"Access denied: Record type '{record_type}' is unsupported or outside authorized scope.",
            status_code=403,
        )

    # Helper for anti-enumeration rejection (strictly identical 403 for missing & out-of-scope)
    def forbidden_scope_response():
        return api_error(
            code="FORBIDDEN_SCOPE",
            message="Record access denied or not found in scope",
            status_code=403,
        )

    obj = None
    target_revision = ""
    target_dept_id = None
    raw_data: Dict[str, Any] = {}

    # 4. Resolve and ACL-check object
    if norm_type == "deal":
        is_sales_only = actor_ctx.is_manager and not (
            actor_ctx.is_superuser or actor_ctx.is_chief or actor_ctx.is_superoperator
        )
        deal_base_qs = get_crm_scoped_queryset(Deal.objects.all(), actor)
        deal_qs = (
            deal_base_qs.filter(Q(owner=actor) | Q(co_owner=actor))
            if is_sales_only
            else deal_base_qs
        )

        if record_id.isdigit():
            obj = (
                deal_qs.filter(pk=int(record_id))
                .select_related(
                    "stage", "currency", "owner", "co_owner", "department"
                )
                .first()
            )
        else:
            obj = (
                deal_qs.filter(ticket=record_id)
                .select_related(
                    "stage", "currency", "owner", "co_owner", "department"
                )
                .first()
            )

        if not obj:
            return forbidden_scope_response()

        if not (
            check_actor_permission(actor_ctx, obj)
            or clarify_permission(request, obj)
        ):
            return forbidden_scope_response()

        target_revision = get_revision(obj)
        target_dept_id = getattr(obj, "department_id", None) or (
            get_department_id(obj.owner) if getattr(obj, "owner", None) else None
        )

        curr_code = obj.currency.name if obj.currency else None
        curr_sym = (
            resolve_currency_symbol(obj.currency) if obj.currency else "₫"
        )
        amt_str = (
            f"{Decimal(obj.amount):.2f}"
            if obj.amount is not None
            else "0.00"
        )

        raw_data = {
            "id": obj.id,
            "name": obj.name or "",
            "ticket": obj.ticket or "",
            "stage_id": (
                obj.stage_id
                if getattr(obj, "stage_id", None)
                else (obj.stage.id if getattr(obj, "stage", None) else None)
            ),
            "stage_name": (
                obj.stage.name if getattr(obj, "stage", None) else None
            ),
            "next_step": obj.next_step or "",
            "next_step_date": (
                obj.next_step_date.isoformat()
                if getattr(obj, "next_step_date", None)
                else None
            ),
            "amount": amt_str,
            "currency_code": curr_code,
            "currency_symbol": curr_sym,
            "owner_username": (
                obj.owner.username if getattr(obj, "owner", None) else None
            ),
            "co_owner_username": (
                obj.co_owner.username
                if getattr(obj, "co_owner", None)
                else None
            ),
            "active": bool(obj.active),
            "important": bool(obj.important),
            "description": getattr(obj, "description", "") or "",
            "closing_date": (
                obj.closing_date.isoformat()
                if getattr(obj, "closing_date", None)
                else None
            ),
            "creation_date": (
                obj.creation_date.isoformat()
                if getattr(obj, "creation_date", None)
                else None
            ),
            "update_date": (
                obj.update_date.isoformat()
                if getattr(obj, "update_date", None)
                else None
            ),
            "department_id": target_dept_id,
        }

    elif norm_type == "request":
        req_qs = get_crm_scoped_queryset(Request.objects.all(), actor)
        if record_id.isdigit():
            obj = (
                req_qs.filter(pk=int(record_id))
                .select_related(
                    "lead_source", "department", "owner", "lead", "company"
                )
                .first()
            )
        else:
            obj = (
                req_qs.filter(ticket=record_id)
                .select_related(
                    "lead_source", "department", "owner", "lead", "company"
                )
                .first()
            )

        if not obj:
            return forbidden_scope_response()

        if not (
            check_actor_permission(actor_ctx, obj)
            or clarify_permission(request, obj)
        ):
            return forbidden_scope_response()

        target_revision = get_revision(obj)
        target_dept_id = getattr(obj, "department_id", None) or (
            get_department_id(obj.owner) if getattr(obj, "owner", None) else None
        )

        client_type_str = None
        if getattr(obj, "client_type", None):
            client_type_str = str(obj.client_type)
        elif getattr(obj, "lead", None) and getattr(obj.lead, "type", None):
            client_type_str = (
                getattr(obj.lead.type, "name", None) or str(obj.lead.type)
            )
        elif getattr(obj, "company", None) and getattr(obj.company, "type", None):
            client_type_str = (
                getattr(obj.company.type, "name", None)
                or str(obj.company.type)
            )

        raw_data = {
            "id": obj.id,
            "ticket": obj.ticket or "",
            "request_for": obj.request_for or "",
            "lead_source_name": (
                obj.lead_source.name if getattr(obj, "lead_source", None) else None
            ),
            "client_type": client_type_str,
            "pending": bool(obj.pending),
            "subsequent": bool(obj.subsequent),
            "duplicate": bool(obj.duplicate),
            "verification_required": bool(obj.verification_required),
            "receipt_date": (
                obj.receipt_date.isoformat()
                if getattr(obj, "receipt_date", None)
                else None
            ),
            "creation_date": (
                obj.creation_date.isoformat()
                if getattr(obj, "creation_date", None)
                else None
            ),
            "owner_username": (
                obj.owner.username if getattr(obj, "owner", None) else None
            ),
            "department_name": (
                obj.department.name
                if getattr(obj, "department", None)
                else None
            ),
            "department_id": target_dept_id,
            "comment": getattr(obj, "comment", "") or "",
            "description": getattr(obj, "description", "") or "",
        }

    elif norm_type == "task":
        if not record_id.isdigit():
            return forbidden_scope_response()

        task_base_qs = get_task_scoped_queryset(Task.objects.all(), actor)
        obj = (
            task_base_qs.filter(pk=int(record_id))
            .select_related("stage", "owner")
            .first()
        )

        if not obj:
            return forbidden_scope_response()

        if not check_actor_permission(actor_ctx, obj):
            return forbidden_scope_response()

        target_revision = get_revision(obj)
        target_dept_id = getattr(obj, "department_id", None) or (
            get_department_id(obj.owner) if getattr(obj, "owner", None) else None
        )

        priority_label = (
            obj.get_priority_display()
            if hasattr(obj, "get_priority_display")
            else str(obj.priority)
        )

        raw_data = {
            "id": obj.id,
            "name": obj.name or "",
            "priority_label": priority_label,
            "stage_id": getattr(obj, "stage_id", None),
            "stage_name": obj.stage.name if getattr(obj, "stage", None) else None,
            "due_date": (
                obj.due_date.isoformat()
                if getattr(obj, "due_date", None)
                else None
            ),
            "next_step": obj.next_step or "",
            "next_step_date": (
                obj.next_step_date.isoformat()
                if getattr(obj, "next_step_date", None)
                else None
            ),
            "owner_username": (
                obj.owner.username if getattr(obj, "owner", None) else None
            ),
            "creation_date": (
                obj.creation_date.isoformat()
                if getattr(obj, "creation_date", None)
                else None
            ),
            "description": getattr(obj, "description", "") or "",
            "department_id": target_dept_id,
        }

    elif norm_type == "run":
        try:
            obj = (
                AgentRun.objects.select_related(
                    "actor", "department", "release"
                )
                .filter(pk=record_id)
                .first()
            )
        except Exception:
            obj = None

        if not obj:
            return forbidden_scope_response()

        is_allowed = False
        if actor_ctx.is_superuser:
            is_allowed = True
        elif actor_ctx.is_chief:
            if (
                actor_ctx.department_id is None
                or obj.department_id is None
                or obj.department_id == actor_ctx.department_id
            ):
                is_allowed = True
        elif obj.actor_id == actor.id:
            is_allowed = True
        elif (
            actor_ctx.department_id is not None
            and obj.department_id == actor_ctx.department_id
        ):
            is_allowed = True

        if not is_allowed:
            return forbidden_scope_response()

        target_revision = obj.target_revision
        target_dept_id = obj.department_id

        raw_data = {
            "id": str(obj.id),
            "actor_username": obj.actor.username if obj.actor else None,
            "department_id": obj.department_id,
            "target_content_type": (
                str(obj.target_content_type)
                if obj.target_content_type
                else None
            ),
            "target_object_id": (
                str(obj.target_object_id) if obj.target_object_id else None
            ),
            "target_revision": obj.target_revision,
            "status": obj.status,
            "source_channel": obj.source_channel,
            "token_budget": obj.token_budget,
            "tokens_used": obj.tokens_used,
            "error_message": obj.error_message,
            "created_at": (
                obj.created_at.isoformat() if obj.created_at else None
            ),
            "completed_at": (
                obj.completed_at.isoformat() if obj.completed_at else None
            ),
        }

    elif norm_type == "proposal":
        try:
            obj = (
                ActionProposal.objects.select_related(
                    "run", "run__actor", "run__department"
                )
                .filter(pk=record_id)
                .first()
            )
        except Exception:
            obj = None

        if not obj:
            return forbidden_scope_response()

        run_obj = obj.run
        is_allowed = False
        if actor_ctx.is_superuser:
            is_allowed = True
        elif actor_ctx.is_chief:
            if (
                actor_ctx.department_id is None
                or run_obj.department_id is None
                or run_obj.department_id == actor_ctx.department_id
            ):
                is_allowed = True
        elif run_obj.actor_id == actor.id:
            is_allowed = True
        elif (
            actor_ctx.department_id is not None
            and run_obj.department_id == actor_ctx.department_id
        ):
            is_allowed = True

        if not is_allowed:
            return forbidden_scope_response()

        target_revision = obj.target_revision or str(obj.revision)
        target_dept_id = run_obj.department_id

        raw_data = {
            "id": str(obj.id),
            "run_id": str(obj.run_id),
            "tool_call_id": obj.tool_call_id,
            "action_key": obj.action_key,
            "risk_tier": obj.risk_tier,
            "status": obj.status,
            "sanitized_input": obj.sanitized_input,
            "evidence_revision_ids": obj.evidence_revision_ids,
            "target_content_type": (
                str(obj.target_content_type)
                if obj.target_content_type
                else None
            ),
            "target_object_id": (
                str(obj.target_object_id) if obj.target_object_id else None
            ),
            "target_revision": obj.target_revision,
            "revision": obj.revision,
            "rejection_reason": obj.rejection_reason,
            "created_at": (
                obj.created_at.isoformat() if obj.created_at else None
            ),
            "resolved_at": (
                obj.resolved_at.isoformat() if obj.resolved_at else None
            ),
        }

    # 5. Redaction via RedactionService.redact_dict
    redacted_data = RedactionService.redact_dict(
        raw_data,
        actor=actor_ctx,
        target_department_id=target_dept_id,
    )

    # 6. Admin URL via namespace site:
    obj_pk = obj.id if hasattr(obj, "id") else record_id
    admin_url = resolve_admin_url(norm_type, obj_pk, actor, actor_ctx)

    # 7. Handoff Isolation Lock (INVAR-P06-05)
    handoff_lock = HandoffIsolationService.get_handoff_status_summary(
        target_type=norm_type,
        target_id=obj_pk,
        run_id=obj.id if norm_type == "run" else getattr(obj, "run_id", None),
    )

    # 8. Shadow Evaluation (INVAR-P06-02: Zero DB mutation)
    shadow_eval = ShadowEvaluationService.run_shadow_evaluation(
        record_type=norm_type,
        record_id=obj_pk,
    )

    # 9. Audit Context
    audit_context = build_audit_context(norm_type, obj)

    # 10. Assemble and return standard envelope
    return api_success(
        data={
            "record_type": norm_type,
            "record_id": str(record_id),
            "data": redacted_data,
            "target_revision": target_revision,
            "handoff_lock": handoff_lock,
            "shadow_evaluation": shadow_eval,
            "audit_context": audit_context,
            "admin_url": admin_url,
        }
    )


@method_decorator(require_GET, name="dispatch")
@method_decorator(require_workspace_bff, name="dispatch")
class WorkspaceDetailView(View):
    """
    Class-based view for GET /workspace/<str:record_type>/<str:record_id>
    and GET /api/v1/workspace/<str:record_type>/<str:record_id>.
    """

    def get(self, request, record_type, record_id, *args, **kwargs):
        return handle_workspace_detail(request, record_type, record_id)


@require_GET
@require_workspace_bff
def workspace_detail_view(request, record_type, record_id):
    """
    Function-based view for GET /workspace/<str:record_type>/<str:record_id>
    and GET /api/v1/workspace/<str:record_type>/<str:record_id>.
    """
    return handle_workspace_detail(request, record_type, record_id)


# ==============================================================================
# WP4: Workspace Read-Only HTML Views & Landing Dispatch
# ==============================================================================

def handle_workspace_landing(request: Any):
    """
    Landing dispatcher for /workspace.
    Redirects to /workspace/sales or /workspace/operator based on resolved persona kind.
    """
    actor, auth_err = authenticate_workspace_actor(request)
    if auth_err:
        return redirect("/admin/login/?next=/workspace")

    actor_ctx = ActorContext.from_user(actor, request=request)
    sync_actor_attributes(actor, actor_ctx)

    if (actor_ctx.is_operator or actor_ctx.is_superoperator) and not (
        actor_ctx.is_manager or actor_ctx.is_chief or actor_ctx.is_superuser
    ):
        return redirect("/workspace/operator")
    return redirect("/workspace/sales")


@method_decorator(require_GET, name="dispatch")
@method_decorator(require_workspace_bff, name="dispatch")
class WorkspaceLandingView(View):
    """Class-based view for GET /workspace landing."""

    def get(self, request, *args, **kwargs):
        return handle_workspace_landing(request)


@require_GET
@require_workspace_bff
def workspace_landing_view(request):
    """Function-based view for GET /workspace landing."""
    return handle_workspace_landing(request)


def handle_workspace_sales_html(request: Any):
    """
    HTML View Handler for Sales My Work: GET /workspace/sales.
    Reuses handle_workspace_deals for scoping, filtering, and data projection.
    """
    actor, auth_err = authenticate_workspace_actor(request)
    if auth_err:
        return render(
            request,
            "agent_runtime/workspace/components/forbidden.html",
            {
                "forbidden_message": "Yêu cầu đăng nhập hoặc phiên làm việc không hợp lệ.",
                "is_unauthenticated": True,
                "status_code": 401,
            },
            status=401,
        )

    actor_ctx = ActorContext.from_user(actor, request=request)
    sync_actor_attributes(actor, actor_ctx)

    resp = handle_workspace_deals(request)
    if resp.status_code == 403:
        return render(
            request,
            "agent_runtime/workspace/components/forbidden.html",
            {
                "actor_username": actor.username if hasattr(actor, "username") else str(actor),
                "actor_role": getattr(actor_ctx, "role", "User"),
                "forbidden_message": "Bạn không có quyền truy cập dữ liệu bán hàng trong phạm vi này.",
            },
            status=403,
        )
    elif resp.status_code != 200:
        return render(
            request,
            "agent_runtime/workspace/components/ambiguous_error.html",
            {
                "actor_username": actor.username if hasattr(actor, "username") else str(actor),
                "actor_role": getattr(actor_ctx, "role", "User"),
            },
            status=resp.status_code,
        )

    try:
        content_data = json.loads(resp.content.decode("utf-8"))
        payload = content_data.get("data", {})
    except Exception:
        payload = {}

    stages_qs = Stage.objects.all().order_by("index_number")
    if actor_ctx.department_id:
        dept_stages = stages_qs.filter(department_id=actor_ctx.department_id)
        if dept_stages.exists():
            stages_qs = dept_stages
    if stages_qs.exclude(name__iexact="request").exists():
        stages_qs = stages_qs.exclude(name__iexact="request")

    context = {
        "active_nav": "sales",
        "actor_username": actor.username if hasattr(actor, "username") else str(actor),
        "actor_role": (
            "Superuser" if actor_ctx.is_superuser
            else "Superoperator" if actor_ctx.is_superoperator
            else "Chief" if actor_ctx.is_chief
            else "Manager" if actor_ctx.is_manager
            else "Operator" if actor_ctx.is_operator
            else "User"
        ),
        "actor_dept_name": f"Dept #{actor_ctx.department_id}" if actor_ctx.department_id else "Global",
        "scope_label": (
            f"Phòng ban #{actor_ctx.department_id}" if actor_ctx.department_id
            else "Tất cả phòng ban (Global)"
        ),
        "total_deals": payload.get("total_deals", 0),
        "total_leads": payload.get("total_leads", 0),
        "funnel": payload.get("funnel", []),
        "deals": payload.get("items", []),
        "ai_features": AI_FEATURE_STATES,
        "stages_list": stages_qs,
        "query_q": request.GET.get("q", "").strip(),
        "current_stage": request.GET.get("stage", ""),
        "urgent_only": request.GET.get("urgent") in ("true", "1", "True", True),
        "current_page": payload.get("pagination", {}).get("page", 1),
    }
    return render(request, "agent_runtime/workspace/sales.html", context)


@method_decorator(require_GET, name="dispatch")
@method_decorator(require_workspace_bff, name="dispatch")
class WorkspaceSalesHtmlView(View):
    """Class-based view for GET /workspace/sales."""

    def get(self, request, *args, **kwargs):
        return handle_workspace_sales_html(request)


@require_GET
@require_workspace_bff
def workspace_sales_html_view(request):
    """Function-based view for GET /workspace/sales."""
    return handle_workspace_sales_html(request)


def handle_workspace_operator_html(request: Any):
    """
    HTML View Handler for Operator Inbox: GET /workspace/operator.
    Reuses handle_workspace_requests for department scoping and request projection.
    """
    actor, auth_err = authenticate_workspace_actor(request)
    if auth_err:
        return render(
            request,
            "agent_runtime/workspace/components/forbidden.html",
            {
                "forbidden_message": "Yêu cầu đăng nhập hoặc phiên làm việc không hợp lệ.",
                "is_unauthenticated": True,
                "status_code": 401,
            },
            status=401,
        )

    actor_ctx = ActorContext.from_user(actor, request=request)
    sync_actor_attributes(actor, actor_ctx)

    resp = handle_workspace_requests(request)
    if resp.status_code == 403:
        return render(
            request,
            "agent_runtime/workspace/components/forbidden.html",
            {
                "actor_username": actor.username if hasattr(actor, "username") else str(actor),
                "actor_role": getattr(actor_ctx, "role", "User"),
                "forbidden_message": "Bạn không có quyền truy cập hộp thư Operator.",
            },
            status=403,
        )
    elif resp.status_code != 200:
        return render(
            request,
            "agent_runtime/workspace/components/ambiguous_error.html",
            {
                "actor_username": actor.username if hasattr(actor, "username") else str(actor),
                "actor_role": getattr(actor_ctx, "role", "User"),
            },
            status=resp.status_code,
        )

    try:
        content_data = json.loads(resp.content.decode("utf-8"))
        payload = content_data.get("data", {})
    except Exception:
        payload = {}

    context = {
        "active_nav": "operator",
        "actor_username": actor.username if hasattr(actor, "username") else str(actor),
        "actor_role": (
            "Superuser" if actor_ctx.is_superuser
            else "Superoperator" if actor_ctx.is_superoperator
            else "Chief" if actor_ctx.is_chief
            else "Manager" if actor_ctx.is_manager
            else "Operator" if actor_ctx.is_operator
            else "User"
        ),
        "actor_dept_name": f"Dept #{actor_ctx.department_id}" if actor_ctx.department_id else "Global",
        "scope_label": (
            f"Phòng ban #{actor_ctx.department_id}" if actor_ctx.department_id
            else "Tất cả phòng ban (Global)"
        ),
        "total_pending": payload.get("total_pending", 0),
        "total_requests": payload.get("total_requests", 0),
        "requests": payload.get("items", []),
        "filter_mode": request.GET.get("filter", "pending"),
        "query_q": request.GET.get("q", "").strip(),
        "current_page": payload.get("pagination", {}).get("page", 1),
    }
    return render(request, "agent_runtime/workspace/operator.html", context)


@method_decorator(require_GET, name="dispatch")
@method_decorator(require_workspace_bff, name="dispatch")
class WorkspaceOperatorHtmlView(View):
    """Class-based view for GET /workspace/operator."""

    def get(self, request, *args, **kwargs):
        return handle_workspace_operator_html(request)


@require_GET
@require_workspace_bff
def workspace_operator_html_view(request):
    """Function-based view for GET /workspace/operator."""
    return handle_workspace_operator_html(request)


def handle_workspace_detail_html(request: Any, record_type: str, record_id: str):
    """
    HTML View Handler for Workspace Detail: GET /workspace/detail/<record_type>/<record_id>.
    Reuses handle_workspace_detail for permissions, handoff lock, shadow eval, and audit context.
    """
    actor, auth_err = authenticate_workspace_actor(request)
    if auth_err:
        return render(
            request,
            "agent_runtime/workspace/components/forbidden.html",
            {
                "forbidden_message": "Yêu cầu đăng nhập hoặc phiên làm việc không hợp lệ.",
                "is_unauthenticated": True,
                "status_code": 401,
            },
            status=401,
        )

    actor_ctx = ActorContext.from_user(actor, request=request)
    sync_actor_attributes(actor, actor_ctx)

    resp = handle_workspace_detail(request, record_type, record_id)
    if resp.status_code == 403:
        return render(
            request,
            "agent_runtime/workspace/components/forbidden.html",
            {
                "actor_username": actor.username if hasattr(actor, "username") else str(actor),
                "actor_role": getattr(actor_ctx, "role", "User"),
                "forbidden_message": "Bản ghi không tồn tại hoặc bạn không có quyền truy cập.",
            },
            status=403,
        )
    elif resp.status_code != 200:
        return render(
            request,
            "agent_runtime/workspace/components/ambiguous_error.html",
            {
                "actor_username": actor.username if hasattr(actor, "username") else str(actor),
                "actor_role": getattr(actor_ctx, "role", "User"),
            },
            status=resp.status_code,
        )

    try:
        content_data = json.loads(resp.content.decode("utf-8"))
        payload = content_data.get("data", {})
    except Exception:
        payload = {}

    context = {
        "active_nav": "detail",
        "actor_username": actor.username if hasattr(actor, "username") else str(actor),
        "actor_role": (
            "Superuser" if actor_ctx.is_superuser
            else "Superoperator" if actor_ctx.is_superoperator
            else "Chief" if actor_ctx.is_chief
            else "Manager" if actor_ctx.is_manager
            else "Operator" if actor_ctx.is_operator
            else "User"
        ),
        "actor_dept_name": f"Dept #{actor_ctx.department_id}" if actor_ctx.department_id else "Global",
        "record_type": payload.get("record_type", record_type),
        "record_id": payload.get("record_id", record_id),
        "data": payload.get("data", {}),
        "target_revision": payload.get("target_revision", ""),
        "handoff_lock": payload.get("handoff_lock", {}),
        "shadow_evaluation": payload.get("shadow_evaluation", {}),
        "audit_context": payload.get("audit_context", {}),
        "admin_url": payload.get("admin_url", ""),
    }
    return render(request, "agent_runtime/workspace/detail.html", context)


@method_decorator(require_GET, name="dispatch")
@method_decorator(require_workspace_bff, name="dispatch")
class WorkspaceDetailHtmlView(View):
    """Class-based view for GET /workspace/detail/<record_type>/<record_id>."""

    def get(self, request, record_type, record_id, *args, **kwargs):
        return handle_workspace_detail_html(request, record_type, record_id)


@require_GET
@require_workspace_bff
def workspace_detail_html_view(request, record_type, record_id):
    """Function-based view for GET /workspace/detail/<record_type>/<record_id>."""
    return handle_workspace_detail_html(request, record_type, record_id)


