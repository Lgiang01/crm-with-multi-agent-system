"""
Unit & Invariant Tests for Task Domain Service (WP3).
Covers Invariants: TASK-01, TASK-02, TASK-03, TASK-04, TASK-05, TASK-06, PERM-01.
"""
from common.utils.helpers import USER_MODEL
from crm.services.dto import (
    ActorContext,
    CompleteTaskPartDTO,
    CreateTaskDTO,
    InvariantViolationError,
    StaleRevisionError,
    UpdateTaskStatusDTO,
    get_revision,
)
from tasks.models import Task, TaskStage
from tasks.services.tasks import complete_task_part, create_task, update_task_status
from tests.base_test_classes import BaseTestCase
from tests.crm.test_request_methods import populate_db


class TestTaskService(BaseTestCase):
    """Test suite for tasks.services.tasks."""

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        populate_db(cls)
        cls.default_stage = TaskStage.objects.filter(default=True).first()
        if not cls.default_stage:
            cls.default_stage = TaskStage.objects.create(name='New Task', default=True, active=True)

        cls.in_prog_stage = TaskStage.objects.filter(in_progress=True).first()
        if not cls.in_prog_stage:
            cls.in_prog_stage = TaskStage.objects.create(name='In Progress', in_progress=True, active=True)

        cls.done_stage = TaskStage.objects.filter(done=True).first()
        if not cls.done_stage:
            cls.done_stage = TaskStage.objects.create(name='Done Task', done=True, active=False)

    def setUp(self):
        super().setUp()
        self.actor = ActorContext.from_user(self.owner)

    def test_task_01_taskbase_has_no_department(self):
        """TASK-01: TaskBase has no department field."""
        dto = CreateTaskDTO(
            name="Top Level Task",
            description="Parent description",
            responsible_id=self.owner.id,
        )
        result = create_task(self.actor, dto)
        self.assertTrue(result.success)

        task = Task.objects.get(id=result.data['task_id'])
        self.assertFalse(hasattr(task, 'department'))

    def test_task_04_subtask_single_responsible_enforced(self):
        """TASK-04: Subtask must have exactly 1 responsible person."""
        parent = Task.objects.create(
            name="Parent Task",
            owner=self.owner,
            stage=self.default_stage,
            active=True,
        )
        parent.responsible.add(self.owner)

        # Attempt to create subtask without responsible_id
        dto = CreateTaskDTO(
            name="Subtask without responsible",
            parent_id=parent.id,
            responsible_id=None,
        )
        with self.assertRaises(InvariantViolationError):
            create_task(self.actor, dto)

    def test_task_05_subtask_auto_in_progress_when_creator_is_responsible(self):
        """TASK-05: Subtask auto assigned in_progress if creator is the responsible person."""
        parent = Task.objects.create(
            name="Parent Task 05",
            owner=self.owner,
            stage=self.default_stage,
            active=True,
        )
        parent.responsible.add(self.owner)

        dto = CreateTaskDTO(
            name="Subtask Self Assigned",
            parent_id=parent.id,
            responsible_id=self.owner.id,
        )
        result = create_task(self.actor, dto)
        self.assertTrue(result.success)

        subtask = Task.objects.get(id=result.data['task_id'])
        self.assertEqual(subtask.stage, self.in_prog_stage)

    def test_task_02_cannot_close_parent_task_with_active_subtask(self):
        """TASK-02: Cấm đóng task cha khi còn subtask active."""
        parent = Task.objects.create(
            name="Parent with Active Subtask",
            owner=self.owner,
            stage=self.default_stage,
            active=True,
        )
        parent.responsible.add(self.owner)

        subtask = Task.objects.create(
            name="Active Subtask",
            owner=self.owner,
            task=parent,
            stage=self.in_prog_stage,
            active=True,
        )
        subtask.responsible.add(self.owner)

        rev = get_revision(parent)
        dto = UpdateTaskStatusDTO(
            task_id=parent.id,
            stage_id=self.done_stage.id,
            expected_revision=rev,
        )
        with self.assertRaises(InvariantViolationError):
            update_task_status(self.actor, dto)

    def test_task_03_auto_close_parent_when_team_subtasks_done(self):
        """TASK-03: Tự động đóng task cha khi toàn bộ subtask của team done."""
        worker1 = self.owner
        worker2 = USER_MODEL.objects.get(username="Darian.Manager.Co-worker.Head.Global")

        parent = Task.objects.create(
            name="Team Parent Task",
            owner=self.owner,
            stage=self.default_stage,
            active=True,
        )
        parent.responsible.add(worker1, worker2)

        subtask1 = Task.objects.create(
            name="Subtask 1",
            owner=self.owner,
            task=parent,
            stage=self.done_stage,
            active=False,
        )
        subtask1.responsible.add(worker1)

        subtask2 = Task.objects.create(
            name="Subtask 2",
            owner=worker2,
            task=parent,
            stage=self.in_prog_stage,
            active=True,
        )
        subtask2.responsible.add(worker2)

        # Parent is still active
        parent.refresh_from_db()
        self.assertTrue(parent.active)

        # Worker 2 closes subtask 2
        actor2 = ActorContext.from_user(worker2)
        dto = UpdateTaskStatusDTO(
            task_id=subtask2.id,
            stage_id=self.done_stage.id,
            expected_revision=get_revision(subtask2),
        )
        result = update_task_status(actor2, dto)
        self.assertTrue(result.success)

        # Parent task should now be automatically closed!
        parent.refresh_from_db()
        self.assertEqual(parent.stage, self.done_stage)
        self.assertFalse(parent.active)

    def test_task_06_complete_task_part_clean_python(self):
        """
        TASK-06: Complete task part directly without spinning up django.test.Client.
        """
        parent = Task.objects.create(
            name="Parent for Part Completion",
            owner=self.owner,
            stage=self.default_stage,
            active=True,
        )
        parent.responsible.add(self.owner)

        rev = get_revision(parent)
        dto = CompleteTaskPartDTO(
            parent_task_id=parent.id,
            description="Completed 4 hours of backend refactoring",
            spent_time="4h",
            expected_parent_revision=rev,
        )
        result = complete_task_part(self.actor, dto)
        self.assertTrue(result.success)

        subtask = Task.objects.get(id=result.data['subtask_id'])
        self.assertEqual(subtask.task, parent)
        self.assertEqual(subtask.stage, self.done_stage)
        self.assertFalse(subtask.active)
        self.assertTrue(subtask.hide_main_task)
        from datetime import timedelta
        self.assertEqual(subtask.lead_time, timedelta(hours=4))

        # Parent should also be closed because owner was the only responsible person
        parent.refresh_from_db()
        self.assertEqual(parent.stage, self.done_stage)
        self.assertFalse(parent.active)
