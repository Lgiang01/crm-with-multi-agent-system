"""
common/site/dashboard.py

Pure server-side resolver and context builder for role-based dashboard.
Source of truth: AS-IS Django permissions, common/utils/usermiddleware.py,
crm/utils/scoping.py, and tasks/utils/scoping.py.
"""
from typing import Dict, Any, Optional
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from django.http import HttpRequest
from django.db.models import Q

from crm.utils.scoping import get_crm_scoped_queryset
from tasks.utils.scoping import get_task_scoped_queryset


KIND_ADMIN_OPS = 'admin_ops'
KIND_CHIEF = 'chief'
KIND_OPERATOR = 'operator'
KIND_SALES = 'sales'
KIND_TASK = 'task'
KIND_GENERAL = 'general'


def resolve_dashboard_kind(user) -> str:
    """
    Deterministic precedence resolver for primary dashboard composition.
    Authority remains Django session, groups, and permissions.
    Precedence:
    1. is_superuser -> admin_ops
    2. is_superoperator -> admin_ops
    3. is_chief -> chief
    4. is_operator -> operator
    5. is_manager -> sales
    6. is_task_operator -> task
    7. fallback -> general
    """
    if getattr(user, 'is_superuser', False):
        return KIND_ADMIN_OPS
    if getattr(user, 'is_superoperator', False):
        return KIND_ADMIN_OPS
    if getattr(user, 'is_chief', False):
        return KIND_CHIEF
    if getattr(user, 'is_operator', False):
        return KIND_OPERATOR
    if getattr(user, 'is_manager', False):
        return KIND_SALES
    if getattr(user, 'is_task_operator', False):
        return KIND_TASK
    return KIND_GENERAL


def build_sales_modules(user, request) -> Dict[str, Any]:
    """
    Build server-side scoped sales data:
    - Scoped own/co-owned Deals
    - Configured Stages funnel with currency-safe sums
    - Next steps urgent deal list
    - Scoped Leads count
    """
    from crm.models import Deal, Lead, Stage

    modules = {}
    try:
        deal_qs = get_crm_scoped_queryset(Deal.objects.all(), user)
        my_deals = deal_qs.filter(Q(owner=user) | Q(co_owner=user))
        lead_qs = get_crm_scoped_queryset(Lead.objects.all(), user)

        total_deals = my_deals.count()
        total_leads = lead_qs.count()

        # Dynamic stages from database ordered by index_number
        stages_qs = Stage.objects.all().order_by('index_number')
        department_id = getattr(user, 'department_id', None)
        if department_id:
            dept_stages = stages_qs.filter(department=department_id)
            if dept_stages.exists():
                stages_qs = dept_stages

        funnel = []
        for stg in stages_qs:
            stg_deals = my_deals.filter(stage=stg)
            count = stg_deals.count()
            currencies = {}
            for d in stg_deals.select_related('currency'):
                curr_symbol = d.currency.symbol if (d.currency and getattr(d.currency, 'symbol', None)) else '₫'
                currencies[curr_symbol] = currencies.get(curr_symbol, 0) + (d.amount or 0)

            funnel.append({
                'stage': stg,
                'name': stg.name,
                'count': count,
                'currencies': currencies,
            })

        next_steps = my_deals.filter(
            next_step_date__isnull=False
        ).select_related('stage', 'currency').order_by('next_step_date')[:5]

        modules['sales_pipeline'] = {
            'state': 'ready' if total_deals > 0 or total_leads > 0 else 'empty',
            'total_deals': total_deals,
            'total_leads': total_leads,
            'funnel': funnel,
            'next_steps': list(next_steps),
        }
    except Exception as e:
        modules['sales_pipeline'] = {
            'state': 'error',
            'error_message': str(e),
        }
    return modules


def build_task_modules(user, request) -> Dict[str, Any]:
    """
    Build server-side scoped task workload:
    - Scoped Task queryset via get_task_scoped_queryset
    - Overdue count
    - Upcoming assigned tasks
    """
    from tasks.models import Task

    modules = {}
    try:
        task_qs = get_task_scoped_queryset(Task.objects.all(), user, Task, request)
        total_tasks = task_qs.count()

        today = timezone.now().date()
        overdue_count = task_qs.filter(due_date__lt=today).count()
        upcoming_tasks = task_qs.select_related('stage', 'owner', 'project').order_by('due_date')[:8]

        modules['task_workload'] = {
            'state': 'ready' if total_tasks > 0 else 'empty',
            'total_tasks': total_tasks,
            'overdue_count': overdue_count,
            'tasks': list(upcoming_tasks),
        }
    except Exception as e:
        modules['task_workload'] = {
            'state': 'error',
            'error_message': str(e),
        }
    return modules


def build_operator_modules(user, request) -> Dict[str, Any]:
    """
    Build server-side scoped operator intake:
    - Scoped Request queue
    """
    from crm.models import Request

    modules = {}
    try:
        req_qs = get_crm_scoped_queryset(Request.objects.all(), user)
        total_requests = req_qs.count()
        recent_requests = req_qs.order_by('-creation_date')[:8]

        modules['operator_intake'] = {
            'state': 'ready' if total_requests > 0 else 'empty',
            'total_requests': total_requests,
            'requests': list(recent_requests),
        }
    except Exception as e:
        modules['operator_intake'] = {
            'state': 'error',
            'error_message': str(e),
        }
    return modules


def get_dashboard_context(request: HttpRequest, extra_context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """
    Build server-side scoped dashboard context contract:
    - kind: primary dashboard kind
    - generated_at: timezone-aware timestamp
    - scope: display-safe label
    - navigation: available_apps from request context if present
    - modules: dictionary of module states and data
    - links: verified authorized routes
    """
    user = request.user
    kind = resolve_dashboard_kind(user)

    # Resolve safe department scope label
    department_id = getattr(user, 'department_id', None)
    if getattr(user, 'is_superuser', False) or department_id is None:
        scope_label = _("Toàn hệ thống")
    else:
        scope_label = f"Department #{department_id}"

def build_chief_modules(user, request) -> Dict[str, Any]:
    """
    Build server-side scoped chief / executive aggregate data:
    - Scoped department Deals & Leads
    - Department-wide Pipeline Funnel
    - Scoped Request intake queue
    """
    from crm.models import Deal, Lead, Request, Stage

    modules = {}
    try:
        deal_qs = get_crm_scoped_queryset(Deal.objects.all(), user)
        lead_qs = get_crm_scoped_queryset(Lead.objects.all(), user)
        req_qs = get_crm_scoped_queryset(Request.objects.all(), user)

        total_deals = deal_qs.count()
        total_leads = lead_qs.count()
        total_requests = req_qs.count()

        # Dynamic stages from database ordered by index_number
        stages_qs = Stage.objects.all().order_by('index_number')
        department_id = getattr(user, 'department_id', None)
        if department_id:
            dept_stages = stages_qs.filter(department=department_id)
            if dept_stages.exists():
                stages_qs = dept_stages

        funnel = []
        for stg in stages_qs:
            stg_deals = deal_qs.filter(stage=stg)
            count = stg_deals.count()
            currencies = {}
            for d in stg_deals.select_related('currency'):
                curr_symbol = d.currency.symbol if (d.currency and getattr(d.currency, 'symbol', None)) else '₫'
                currencies[curr_symbol] = currencies.get(curr_symbol, 0) + (d.amount or 0)

            funnel.append({
                'stage': stg,
                'name': stg.name,
                'count': count,
                'currencies': currencies,
            })

        recent_deals = deal_qs.select_related('stage', 'currency', 'owner').order_by('-creation_date')[:6]
        recent_requests = req_qs.order_by('-creation_date')[:6]

        modules['chief_aggregate'] = {
            'state': 'ready' if (total_deals > 0 or total_leads > 0 or total_requests > 0) else 'empty',
            'total_deals': total_deals,
            'total_leads': total_leads,
            'total_requests': total_requests,
            'funnel': funnel,
            'recent_deals': list(recent_deals),
            'recent_requests': list(recent_requests),
        }
    except Exception as e:
        modules['chief_aggregate'] = {
            'state': 'error',
            'error_message': str(e),
        }
    return modules


def build_admin_modules(user, request) -> Dict[str, Any]:
    """
    Build server-side scoped admin operations overview:
    - Scoped/system Deals, Leads, Tasks, Requests totals
    - Overdue Tasks count
    """
    from crm.models import Deal, Lead, Request
    from tasks.models import Task

    modules = {}
    try:
        deal_qs = get_crm_scoped_queryset(Deal.objects.all(), user)
        lead_qs = get_crm_scoped_queryset(Lead.objects.all(), user)
        req_qs = get_crm_scoped_queryset(Request.objects.all(), user)
        task_qs = get_task_scoped_queryset(Task.objects.all(), user, Task, request)

        today = timezone.now().date()
        total_deals = deal_qs.count()
        total_leads = lead_qs.count()
        total_tasks = task_qs.count()
        total_requests = req_qs.count()
        overdue_tasks = task_qs.filter(due_date__lt=today).count()

        modules['admin_overview'] = {
            'state': 'ready',
            'total_deals': total_deals,
            'total_leads': total_leads,
            'total_tasks': total_tasks,
            'total_requests': total_requests,
            'overdue_tasks': overdue_tasks,
        }
    except Exception as e:
        modules['admin_overview'] = {
            'state': 'error',
            'error_message': str(e),
        }
    return modules


def get_dashboard_context(request: HttpRequest, extra_context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """
    Build server-side scoped dashboard context contract:
    - kind: primary dashboard kind
    - generated_at: timezone-aware timestamp
    - scope: display-safe label
    - navigation: available_apps from request context if present
    - modules: dictionary of module states and data
    - links: verified authorized routes
    """
    user = request.user
    kind = resolve_dashboard_kind(user)

    # Resolve safe department scope label
    department_id = getattr(user, 'department_id', None)
    if getattr(user, 'is_superuser', False) or department_id is None:
        scope_label = _("Toàn hệ thống")
    else:
        scope_label = f"Department #{department_id}"

    modules = {}
    if kind == KIND_SALES:
        modules = build_sales_modules(user, request)
    elif kind == KIND_TASK:
        modules = build_task_modules(user, request)
    elif kind == KIND_OPERATOR:
        modules = build_operator_modules(user, request)
    elif kind == KIND_CHIEF:
        modules = build_chief_modules(user, request)
    elif kind == KIND_ADMIN_OPS:
        modules = build_admin_modules(user, request)

    context = {
        'kind': kind,
        'generated_at': timezone.now(),
        'scope': scope_label,
        'modules': modules,
        'links': {},
    }
    return context

