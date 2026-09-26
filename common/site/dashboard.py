"""
common/site/dashboard.py

Pure server-side resolver and context builder for role-based dashboard.
Source of truth: AS-IS Django permissions and common/utils/usermiddleware.py.
"""
from typing import Dict, Any, Optional
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from django.http import HttpRequest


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

    context = {
        'kind': kind,
        'generated_at': timezone.now(),
        'scope': scope_label,
        'modules': {},
        'links': {},
    }
    return context
