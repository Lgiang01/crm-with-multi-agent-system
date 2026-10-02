"""
Adapters for Tasks ModelAdmin and Views to Domain Services.
Gated by settings.CRM_DOMAIN_SERVICES_ENABLED.
Enforces Invariants: TASK-01..06, PERM-01..03.
"""
from typing import Any, Optional
from django.conf import settings
from crm.services.dto import (
    ActorContext,
    CompleteTaskPartDTO,
    ServiceError,
    UpdateTaskStatusDTO,
    get_revision,
)
from tasks.models import Task, TaskStage
from tasks.services.tasks import (
    complete_task_part,
    update_task_status,
)


def execute_task_admin_save_model(model_admin: Any, request: Any, obj: Any, form: Any, change: bool) -> bool:
    """
    Hook for TaskAdmin.save_model when CRM_DOMAIN_SERVICES_ENABLED is True.
    Delegates task stage transitions and auto parent closing to Domain Services.
    """
    actor = ActorContext.from_user(request.user)

    if change:
        if 'stage' in form.changed_data and obj.stage_id:
            dto = UpdateTaskStatusDTO(
                task_id=obj.id,
                stage_id=obj.stage_id,
                expected_revision=get_revision(obj),
            )
            update_task_status(actor, dto)

    super(type(model_admin), model_admin).save_model(request, obj, form, change)
    return True


def execute_create_completed_subtask(request: Any, object_id: int, user: Any = None) -> Optional[str]:
    """
    Replacement for create_completed_subtask view using complete_task_part service.
    Permanently eliminates django.test.Client mock hack (TASK-06).
    """
    effective_user = user or request.user
    actor = ActorContext.from_user(effective_user)
    try:
        dto = CompleteTaskPartDTO(
            parent_task_id=object_id,
            description="Completed subtask via Service",
        )
        res = complete_task_part(actor, dto)
        if not res.success:
            return res.message
        return None
    except ServiceError as e:
        return str(e)


def execute_task_completed(task: Any, user: Any) -> Optional[str]:
    """
    Replacement for task_completed view using clean domain service.
    Permanently eliminates django.test.Client mock hack (TASK-06).
    """
    actor = ActorContext.from_user(user)
    done_stage = TaskStage.objects.filter(done=True).first()
    if not done_stage:
        return "No done stage configured"

    try:
        dto = UpdateTaskStatusDTO(
            task_id=task.id,
            stage_id=done_stage.id,
            expected_revision=get_revision(task),
        )
        res = update_task_status(actor, dto)
        if not res.success:
            return res.message
        return None
    except ServiceError as e:
        return str(e)
