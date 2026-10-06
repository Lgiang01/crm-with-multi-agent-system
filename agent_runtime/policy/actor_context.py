"""
Server-derived Actor Context and Permission Enforcement.
Enforces Invariants: INVAR-01 (Server-derived authority), PERM-01 (DB-resolved roles),
PERM-02 (Cross-department isolation), PERM-03 (Domain permission verification).
"""
from dataclasses import dataclass, field
from typing import Any, Optional, FrozenSet
from django.contrib.auth import get_user_model
from common.utils.helpers import get_department_id
from .exceptions import PermissionDeniedError


@dataclass(frozen=True)
class ActorContext:
    """
    Immutable execution actor context.
    INVAR-01 / PERM-01: Roles and permissions are resolved directly from DB,
    never trusting raw HTTP headers or client assertions.
    """
    user: Any
    user_id: int
    department_id: Optional[int]
    is_chief: bool = False
    is_superoperator: bool = False
    is_operator: bool = False
    is_manager: bool = False
    is_superuser: bool = False
    is_task_operator: bool = False
    is_department_head: bool = False
    is_accountant: bool = False
    groups: FrozenSet[str] = field(default_factory=frozenset)
    username: str = ''

    @classmethod
    def from_user(cls, user: Any, request: Optional[Any] = None, session: Optional[Any] = None) -> 'ActorContext':
        """
        Build ActorContext directly from DB query without relying on client claims.
        INVAR-01: Server-derived authority.
        Synchronized with UserMiddleware:
        - Resolves role flags (is_task_operator, is_department_head, is_accountant).
        - Upgrades operator with >1 department group to is_superoperator=True, is_operator=False.
        - Supports reading session['department_id'] for chief/superuser/superoperator/accountant
          when switching departments.
        """
        if hasattr(user, 'user') and hasattr(user, 'session'):
            # A request object was passed as first argument
            request = user
            user = request.user

        if not user or not getattr(user, 'is_authenticated', False):
            raise PermissionDeniedError("Actor must be authenticated", reason_code='UNAUTHENTICATED_ACTOR')

        # Query groups directly from DB
        if hasattr(user, 'groups'):
            group_names = frozenset(user.groups.values_list('name', flat=True))
        else:
            group_names = frozenset()

        is_superoperator = ('superoperators' in group_names)
        is_operator = ('operators' in group_names)
        is_chief = ('chiefs' in group_names)
        is_manager = ('managers' in group_names)
        is_accountant = ('accountants' in group_names)
        is_task_operator = ('task_operators' in group_names)
        is_department_head = ('department heads' in group_names)
        is_superuser = bool(getattr(user, 'is_superuser', False))

        if is_operator and hasattr(user, 'groups'):
            departments_count = user.groups.filter(department__isnull=False).count()
            if departments_count > 1:
                is_superoperator = True
                is_operator = False

        # Session department resolution for global roles (or any authenticated actor)
        if session is None and request is not None:
            session = getattr(request, 'session', None)
        if session is None:
            session = getattr(user, 'session', None) or getattr(getattr(user, '_request', None), 'session', None)

        session_dept_id = None
        has_session_override = False
        if session:
            s_val = session.get('department_id')
            if s_val == 'all':
                session_dept_id = None
                has_session_override = True
            elif s_val:
                try:
                    session_dept_id = int(s_val)
                    has_session_override = True
                except (ValueError, TypeError):
                    pass

        if has_session_override:
            dept_id = session_dept_id
        elif getattr(user, 'department_id', None) is not None:
            dept_id = user.department_id
        elif hasattr(user, 'groups') and not is_superuser:
            dept_id = get_department_id(user)
        else:
            dept_id = None

        return cls(
            user=user,
            user_id=getattr(user, 'id', None) or getattr(user, 'pk', 0),
            department_id=dept_id,
            is_chief=is_chief,
            is_superoperator=is_superoperator,
            is_operator=is_operator,
            is_manager=is_manager,
            is_superuser=is_superuser,
            is_task_operator=is_task_operator,
            is_department_head=is_department_head,
            is_accountant=is_accountant,
            groups=group_names,
            username=getattr(user, 'username', ''),
        )

    @classmethod
    def from_request(cls, request: Any) -> 'ActorContext':
        """
        Convenience factory resolving ActorContext directly from an HTTP request.
        Raises PermissionDeniedError if request.user is unauthenticated.
        """
        return cls.from_user(request)

    def check_permission(self, obj: Any) -> bool:
        """Convenience method delegating to check_actor_permission."""
        return check_actor_permission(self, obj)


def check_actor_permission(actor: ActorContext, obj: Any) -> bool:
    """
    Evaluates whether actor has permission to access or mutate obj.
    PERM-01: DB-resolved roles.
    PERM-02: Operators cannot mutate cross-department.
    PERM-03: Every write action must pass domain permission checks.
    """
    if actor.is_superuser or actor.is_chief or actor.is_superoperator:
        return True

    # Operator role check (PERM-02: strict cross-department denial)
    if actor.is_operator:
        obj_dept_id = getattr(obj, 'department_id', None)
        if obj_dept_id is None and hasattr(obj, 'owner') and obj.owner:
            obj_dept_id = get_department_id(obj.owner)
        if obj_dept_id is not None and actor.department_id is not None:
            return obj_dept_id == actor.department_id
        return False

    # Owner / Co-owner check
    if hasattr(obj, 'owner_id'):
        if actor.user_id == obj.owner_id:
            return True
        if hasattr(obj, 'co_owner_id') and obj.co_owner_id and actor.user_id == obj.co_owner_id:
            return True
        if hasattr(obj, 'co_owner') and hasattr(obj.co_owner, 'filter'):
            if obj.co_owner.filter(id=actor.user_id).exists():
                return True

    # Responsible persons on Task
    if hasattr(obj, 'responsible') and hasattr(obj.responsible, 'filter'):
        if obj.responsible.filter(id=actor.user_id).exists():
            return True

    # Manager in the same department
    if actor.is_manager:
        obj_dept_id = getattr(obj, 'department_id', None)
        if obj_dept_id is None and hasattr(obj, 'owner') and obj.owner:
            obj_dept_id = get_department_id(obj.owner)
        if obj_dept_id is not None and actor.department_id is not None and obj_dept_id == actor.department_id:
            return True

    return False
