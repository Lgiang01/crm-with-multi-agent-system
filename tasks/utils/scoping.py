"""
tasks/utils/scoping.py

Shared Task queryset scoping helper.
Ensures single source of truth between TasksBaseModelAdmin and Dashboard.
"""
from django.db.models import Q
from common.utils.helpers import get_department_id, USER_MODEL


def get_task_scoped_queryset(qs, user, model_class=None, request=None):
    """
    Scope Task queryset according to user roles, ownership, responsible, subscribers.
    Matches TasksBaseModelAdmin.get_queryset() behavior exactly.
    """
    if not user or not getattr(user, 'is_authenticated', False):
        return qs.none()

    if any((
        getattr(user, 'is_superuser', False),
        getattr(user, 'is_chief', False),
        getattr(user, 'is_task_operator', False),
    )):
        return qs.distinct()

    q_params = Q(co_owner=user) | Q(owner=user) | Q(responsible=user) | Q(subscribers=user)
    if model_class is not None and getattr(model_class, '__name__', '') == 'Task':
        q_params |= Q(task__subscribers=user)

    if request and any((
        request.GET.get("task__id__exact"),
        request.GET.get("_changelist_filters")
    )):
        if model_class is not None and getattr(model_class, '__name__', '') == 'Task':
            q_params |= Q(task__responsible=user)
            if getattr(user, 'is_department_head', False):
                department_id = get_department_id(user)
                department_users = USER_MODEL.objects.filter(groups=department_id)
                q_params |= Q(responsible__in=department_users)
                q_params |= Q(task__responsible__in=department_users)
    else:
        q_params |= Q(owner=user)

    return qs.filter(q_params).distinct()
