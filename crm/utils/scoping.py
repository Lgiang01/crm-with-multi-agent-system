"""
crm/utils/scoping.py

Shared CRM queryset scoping helper.
Ensures single source of truth between CrmModelAdmin and Dashboard.
"""


def get_crm_scoped_queryset(qs, user):
    """
    Scope CRM queryset according to user department or superoperator groups.
    Matches CrmModelAdmin.get_queryset() behavior exactly.
    """
    department_id = getattr(user, 'department_id', None)
    if department_id:
        return qs.filter(department_id=department_id)
    elif getattr(user, 'is_superoperator', False):
        return qs.filter(
            department__in=user.groups.filter(
                department__isnull=False
            )
        )
    return qs
