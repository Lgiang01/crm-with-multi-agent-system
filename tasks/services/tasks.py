"""
Task Domain Service (WP3).
Enforces Invariants: TASK-01, TASK-02, TASK-03, TASK-04, TASK-05, TASK-06, PERM-01, PERM-02, PERM-03.
"""
from datetime import timedelta
from typing import Optional
from django.db import transaction
from django.utils.dateparse import parse_duration
from django.utils.translation import gettext as _
from common.utils.helpers import get_today, USER_MODEL
from crm.services.dto import (
    ActorContext,
    CommandResult,
    CompleteTaskPartDTO,
    CreateTaskDTO,
    EntityNotFoundError,
    InvariantViolationError,
    PermissionDeniedError,
    StaleRevisionError,
    UpdateTaskStatusDTO,
    check_actor_permission,
    get_revision,
)
from tasks.models import Task, TaskStage


def create_task(actor: ActorContext, dto: CreateTaskDTO) -> CommandResult:
    """
    Creates a new Task or Subtask.
    Enforces TASK-01: TaskBase has NO department field. Never set department.
    Enforces TASK-04: Subtask must have exactly 1 responsible person.
    Enforces TASK-05: Subtask auto assigned in_progress stage if creator is the responsible person.
    """
    with transaction.atomic():
        parent = None
        if dto.parent_id:
            try:
                parent = Task.objects.select_for_update().get(id=dto.parent_id)
            except Task.DoesNotExist:
                raise EntityNotFoundError(f"Parent Task {dto.parent_id} does not exist.")

            # Expected parent revision check
            if dto.expected_parent_revision and dto.expected_parent_revision != get_revision(parent):
                raise StaleRevisionError(
                    f"Stale revision on parent task {parent.id}. "
                    f"Expected {dto.expected_parent_revision}, got {get_revision(parent)}."
                )

            # Enforce TASK-04: Subtask must have exactly 1 responsible
            if not dto.responsible_id:
                raise InvariantViolationError("TASK-04: Subtask must have exactly 1 responsible person.")

        # Stage resolution
        stage = TaskStage.objects.filter(default=True).first()
        if not stage:
            stage = TaskStage.objects.first()

        # Enforce TASK-05: Auto in_progress if creator is the responsible person on a subtask
        if dto.parent_id and dto.responsible_id == actor.user_id:
            in_prog_stage = TaskStage.objects.filter(in_progress=True).first()
            if in_prog_stage:
                stage = in_prog_stage

        # Create Task (TASK-01: department is NOT set, TaskBase has no department field)
        task = Task(
            name=dto.name,
            description=dto.description,
            owner=actor.user,
            task=parent,
            stage=stage,
            due_date=dto.deadline,
        )
        task.save()

        # Set responsible persons
        if dto.parent_id:
            # Enforce TASK-04: Subtask has exactly 1 responsible
            try:
                resp_user = USER_MODEL.objects.get(id=dto.responsible_id)
            except USER_MODEL.DoesNotExist:
                raise EntityNotFoundError(f"User {dto.responsible_id} does not exist.")
            task.responsible.set([resp_user])
        else:
            # Parent task: can have single or multiple responsibles
            if dto.responsible_id:
                task.responsible.set([dto.responsible_id])
            elif dto.participant_ids:
                task.responsible.set(dto.participant_ids)

        if dto.co_owner_ids:
            task.co_owner.set(dto.co_owner_ids)

    return CommandResult(
        success=True,
        data={
            'task_id': task.id,
            'parent_id': parent.id if parent else None,
            'stage_id': task.stage_id,
            'stage_name': task.stage.name if task.stage else '',
            'responsible_count': task.responsible.count(),
        },
        message=_("Task created successfully."),
        revision=get_revision(task),
    )


def update_task_status(actor: ActorContext, dto: UpdateTaskStatusDTO) -> CommandResult:
    """
    Updates the stage / status of a Task or Subtask.
    Enforces TASK-02: Cannot close parent task while any subtask is active.
    Enforces TASK-03: Auto-close parent task when all subtasks of team are done.
    """
    with transaction.atomic():
        try:
            task = Task.objects.select_for_update().get(id=dto.task_id)
        except Task.DoesNotExist:
            raise EntityNotFoundError(f"Task {dto.task_id} does not exist.")

        # Check permissions (PERM-01, PERM-03)
        if not check_actor_permission(actor, task):
            raise PermissionDeniedError("PERM-03: Actor does not have permission to update this Task.")

        current_rev = get_revision(task)
        if dto.expected_revision and dto.expected_revision != current_rev:
            raise StaleRevisionError(
                f"Stale revision on Task {dto.task_id}. Expected {dto.expected_revision}, got {current_rev}."
            )

        try:
            target_stage = TaskStage.objects.get(id=dto.stage_id)
        except TaskStage.DoesNotExist:
            raise EntityNotFoundError(f"TaskStage {dto.stage_id} does not exist.")

        # Enforce TASK-02: Cấm đóng task cha khi còn subtask active
        is_closing_action = target_stage.done or (not target_stage.active)
        if is_closing_action and task.task is None:
            # Check if there are active subtasks
            active_subtasks = Task.objects.filter(task=task, active=True)
            if active_subtasks.exists():
                raise InvariantViolationError(
                    f"TASK-02: Cannot close parent task {task.id} while {active_subtasks.count()} subtasks are still active."
                )

        task.stage = target_stage

        if target_stage.done:
            task.active = False
            task.closing_date = get_today()
            task.next_step = _("Done")
            task.next_step_date = get_today()
            task.add_to_workflow(f"{_('Task closed with stage')}: {target_stage.name}")
        elif target_stage.active:
            task.active = True

        task.save()

        # Enforce TASK-03: Tự động đóng task cha khi toàn bộ subtask của team done
        if task.task is not None and target_stage.done:
            task.check_and_deacte_main_task()

    return CommandResult(
        success=True,
        data={
            'task_id': task.id,
            'stage_id': task.stage_id,
            'active': task.active,
            'closing_date': task.closing_date.isoformat() if task.closing_date else None,
        },
        message=_("Task status updated successfully."),
        revision=get_revision(task),
    )


def complete_task_part(actor: ActorContext, dto: CompleteTaskPartDTO) -> CommandResult:
    """
    Completes a task part / subtask directly.
    Enforces TASK-06: Clean Python service logic that permanently eliminates
                      the django.test.Client hack in create_completed_subtask.py.
    Enforces TASK-03: Triggers check_and_deacte_main_task on parent.
    """
    with transaction.atomic():
        try:
            parent = Task.objects.select_for_update().get(id=dto.parent_task_id)
        except Task.DoesNotExist:
            raise EntityNotFoundError(f"Parent Task {dto.parent_task_id} does not exist.")

        if dto.expected_parent_revision and dto.expected_parent_revision != get_revision(parent):
            raise StaleRevisionError(
                f"Stale revision on parent task {parent.id}. Expected {dto.expected_parent_revision}, got {get_revision(parent)}."
            )

        # Check for active subtasks by this user
        has_active_subtask = Task.objects.filter(
            task=parent,
            responsible=actor.user,
            active=True
        ).exists()
        if has_active_subtask:
            raise InvariantViolationError(
                _("The task cannot be marked as completed because you have an active subtask.")
            )

        done_stage = TaskStage.objects.filter(done=True).first()
        if not done_stage:
            done_stage = TaskStage.objects.create(name="Done", done=True, active=False)

        lead_time = timedelta(minutes=0)
        if dto.spent_time:
            if isinstance(dto.spent_time, timedelta):
                lead_time = dto.spent_time
            elif isinstance(dto.spent_time, str):
                parsed = parse_duration(dto.spent_time)
                if parsed:
                    lead_time = parsed
                elif dto.spent_time.endswith('h'):
                    try:
                        lead_time = timedelta(hours=float(dto.spent_time[:-1]))
                    except ValueError:
                        pass

        subtask = Task.objects.create(
            name=parent.name,
            description=f"{dto.description or parent.description}\n({actor.user.username})",
            owner=actor.user,
            task=parent,
            stage=done_stage,
            active=False,
            hide_main_task=True,
            closing_date=get_today(),
            lead_time=lead_time,
            next_step=_("Done"),
            next_step_date=get_today(),
        )
        subtask.responsible.set([actor.user])

        # Enforce TASK-03: Auto-deactivate main task if all team subtasks are done
        subtask.check_and_deacte_main_task()

        parent.refresh_from_db()

    return CommandResult(
        success=True,
        data={
            'subtask_id': subtask.id,
            'parent_task_id': parent.id,
            'parent_active': parent.active,
            'parent_stage_id': parent.stage_id,
        },
        message=_("Subtask part completed successfully."),
        revision=get_revision(parent),
    )
