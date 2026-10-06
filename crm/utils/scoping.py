"""
crm/utils/scoping.py

Shared CRM queryset scoping helper.
Ensures single source of truth between CrmModelAdmin and Dashboard.
"""
from common.utils.helpers import get_department_id


def get_crm_scoped_queryset(qs, user):
    """
    Scope CRM queryset according to user department or superoperator groups.
    Matches CrmModelAdmin.get_queryset() behavior exactly.
    Fail-closed scoping: non-global users without department_id resolve via
    get_department_id(user), or get qs.none() if no department found.
    Global users: is_superuser, is_chief, is_superoperator, is_accountant.
    """
    if not user or not getattr(user, 'is_authenticated', False):
        return qs.none()

    department_id = getattr(user, 'department_id', None)
    if department_id:
        return qs.filter(department_id=department_id)

    is_global = any((
        getattr(user, 'is_superuser', False),
        getattr(user, 'is_chief', False),
        getattr(user, 'is_superoperator', False),
        getattr(user, 'is_accountant', False),
    ))

    if is_global:
        if getattr(user, 'is_superoperator', False):
            return qs.filter(
                department__in=user.groups.filter(
                    department__isnull=False
                )
            )
        return qs

    # Fail-closed scoping for non-global user:
    # If user.department_id is None (e.g. XMLHttpRequest skipped UserMiddleware),
    # fallback to get_department_id(user). If still None, return qs.none().
    fallback_dept_id = get_department_id(user) if hasattr(user, 'groups') else None
    if fallback_dept_id:
        return qs.filter(department_id=fallback_dept_id)

    return qs.none()

