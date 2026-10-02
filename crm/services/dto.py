"""
Data Transfer Objects and Execution Context for Domain Services.
Enforces Invariants: PERM-01, PERM-02, PERM-03, REQ-04.
"""
from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Any, Dict, List, Optional
from django.contrib.auth import get_user_model
from common.utils.helpers import get_department_id


class ServiceError(Exception):
    """Base exception for domain services."""
    pass


class StaleRevisionError(ServiceError):
    """Raised when expected_revision does not match the current entity revision (REQ-04)."""
    pass


class InvariantViolationError(ServiceError):
    """Raised when an explicit business invariant is violated."""
    pass


class PermissionDeniedError(ServiceError):
    """Raised when actor does not have permission to execute command (PERM-02, PERM-03)."""
    pass


class EntityNotFoundError(ServiceError):
    """Raised when an expected entity does not exist in DB."""
    pass


def get_revision(obj: Any) -> str:
    """
    Returns deterministic revision token based on update_date.
    Uses microsecond precision integer timestamp to ensure monotonic updates.
    """
    if hasattr(obj, 'update_date') and obj.update_date:
        return str(int(obj.update_date.timestamp() * 1000000))
    return "0"


@dataclass
class ActorContext:
    """
    Represents authenticated execution actor.
    PERM-01: Roles and permissions are resolved directly from DB, never trusting raw HTTP headers.
    """
    user: Any
    user_id: int
    department_id: Optional[int]
    is_chief: bool = False
    is_superoperator: bool = False
    is_operator: bool = False
    is_manager: bool = False
    is_superuser: bool = False

    @classmethod
    def from_user(cls, user: Any) -> 'ActorContext':
        """
        Build ActorContext directly from DB query without relying on HTTP request/session.
        """
        if not user or not user.is_authenticated:
            raise PermissionDeniedError("Actor must be authenticated")

        # Query groups directly from DB
        group_names = set(user.groups.values_list('name', flat=True))
        dept_id = get_department_id(user)

        return cls(
            user=user,
            user_id=user.id,
            department_id=dept_id,
            is_chief=('chiefs' in group_names),
            is_superoperator=('superoperators' in group_names),
            is_operator=('operators' in group_names),
            is_manager=('managers' in group_names),
            is_superuser=bool(user.is_superuser),
        )


def check_actor_permission(actor: ActorContext, obj: Any) -> bool:
    """
    Evaluates whether actor has permission to mutate obj.
    PERM-01: DB-resolved roles.
    PERM-02: Operators cannot mutate cross-department.
    PERM-03: Every write action must pass clarify_permission logic.
    """
    if actor.is_superuser or actor.is_chief or actor.is_superoperator:
        return True

    # Operator role check (PERM-02: no cross-department operation)
    if actor.is_operator:
        obj_dept_id = getattr(obj, 'department_id', None)
        if obj_dept_id is not None and obj_dept_id == actor.department_id:
            return True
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

    # Check for responsible persons on Task
    if hasattr(obj, 'responsible') and hasattr(obj.responsible, 'filter'):
        if obj.responsible.filter(id=actor.user_id).exists():
            return True

    # If actor is manager in the same department
    if actor.is_manager and getattr(obj, 'department_id', None) == actor.department_id:
        return True

    return False


@dataclass
class CommandResult:
    """
    Deterministic result contract returned by all domain services.
    """
    success: bool
    data: Dict[str, Any] = field(default_factory=dict)
    message: str = ''
    errors: Dict[str, Any] = field(default_factory=dict)
    revision: str = ''


@dataclass
class CreateRequestDTO:
    """Input payload for creating a Request."""
    request_for: str
    first_name: str = ''
    last_name: str = ''
    middle_name: str = ''
    email: str = ''
    phone: str = ''
    company_name: str = ''
    website: str = ''
    country_id: Optional[int] = None
    city_name: str = ''
    lead_source_id: Optional[int] = None
    product_ids: List[int] = field(default_factory=list)
    raw_message: str = ''
    lead_id: Optional[int] = None
    contact_id: Optional[int] = None
    company_id: Optional[int] = None
    department_id: Optional[int] = None
    owner_id: Optional[int] = None
    pending: bool = True
    idempotency_key: str = ''


@dataclass
class ConvertRequestDTO:
    """Input payload for converting Request to Deal (REQ-02, REQ-04)."""
    request_id: int
    expected_revision: str
    target_stage_id: Optional[int] = None
    idempotency_key: str = ''


@dataclass
class UpdateDealStageDTO:
    """Input payload for Deal stage transition (DEAL-01, DEAL-04, DEAL-05)."""
    deal_id: int
    target_stage_id: int
    expected_revision: str
    reason: str = ''
    evidence_refs: List[Any] = field(default_factory=list)
    idempotency_key: str = ''


@dataclass
class UpdateDealDTO:
    """Input payload for updating Deal state or closing it (DEAL-02)."""
    deal_id: int
    expected_revision: str
    closing_reason_id: Optional[int] = None
    active: Optional[bool] = None
    success: Optional[bool] = None
    idempotency_key: str = ''


@dataclass
class CreateTaskDTO:
    """Input payload for creating Task / Subtask (TASK-01, TASK-04, TASK-05)."""
    name: str
    description: str = ''
    parent_id: Optional[int] = None
    responsible_id: Optional[int] = None
    participant_ids: List[int] = field(default_factory=list)
    co_owner_ids: List[int] = field(default_factory=list)
    expected_parent_revision: str = ''
    deadline: Optional[datetime] = None
    idempotency_key: str = ''


@dataclass
class UpdateTaskStatusDTO:
    """Input payload for updating Task status (TASK-02, TASK-03)."""
    task_id: int
    stage_id: int
    expected_revision: str
    idempotency_key: str = ''


@dataclass
class CompleteTaskPartDTO:
    """Input payload for completing a task part / subtask directly (TASK-06)."""
    parent_task_id: int
    description: str = ''
    spent_time: str = ''
    expected_parent_revision: str = ''
    idempotency_key: str = ''
