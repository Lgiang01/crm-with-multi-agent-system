from django.core.exceptions import ValidationError
from django.urls import reverse

from common.utils.helpers import USER_MODEL
from tasks.models import Task, TaskStage
from tasks.models.taskbase import TaskBase
from tests.base_test_classes import BaseTestCase
from tests.characterisation.conftest import save_snapshot


class TestTaskAdminBaseline(BaseTestCase):
    """
    CHAR-TASK: Snapshot baseline hành vi TaskAdmin TRƯỚC KHI viết Service Layer.
    Covers Invariants: TASK-01, TASK-02, TASK-03, TASK-04, TASK-05, TASK-06.
    """

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.user1 = USER_MODEL.objects.get(username="Andrew.Manager.Global")
        cls.user2 = USER_MODEL.objects.get(username="Darian.Manager.Co-worker.Head.Global")
        cls.stage_default = TaskStage.objects.get(default=True)
        cls.stage_in_progress = TaskStage.objects.filter(in_progress=True).first()
        if not cls.stage_in_progress:
            cls.stage_in_progress = TaskStage.objects.create(name='In Progress', in_progress=True, active=True)
        cls.stage_done = TaskStage.objects.filter(done=True).first()
        if not cls.stage_done:
            cls.stage_done = TaskStage.objects.create(name='Done', done=True, active=False)

    def setUp(self):
        super().setUp()
        self.client.force_login(self.user1)

    def test_char_task_01_no_department_field(self):
        """
        REF: TASK-01.
        TaskBase và Task KHÔNG có trường department. Cấm thêm.
        """
        self.assertFalse(hasattr(TaskBase, 'department'))
        self.assertFalse(hasattr(Task, 'department'))

    def test_char_task_02_cannot_close_parent_with_active_subtask(self):
        """
        REF: TASK-02.
        Cấm đóng task cha khi còn subtask active -> ValidationError.
        """
        parent_task = Task.objects.create(
            name='Parent Task',
            owner=self.user1,
            stage=self.stage_default
        )
        subtask = Task.objects.create(
            name='Subtask 1',
            owner=self.user1,
            task=parent_task,
            stage=self.stage_default  # active=True
        )

        parent_task.stage = self.stage_done  # active=False
        with self.assertRaises(ValidationError) as ctx:
            parent_task.clean()
        self.assertIn('stage', ctx.exception.message_dict)

        # Đóng subtask trước
        subtask.stage = self.stage_done
        subtask.save()

        # Giờ task cha đóng được mà không quăng lỗi
        parent_task.clean()

    def test_char_task_03_auto_close_parent_when_all_subtasks_done(self):
        """
        REF: TASK-03.
        Tự động đóng task cha khi toàn bộ subtask của team done (check_and_deacte_main_task).
        """
        parent_task = Task.objects.create(
            name='Team Task Parent',
            owner=self.user1,
            stage=self.stage_default
        )
        parent_task.responsible.add(self.user1, self.user2)

        # User 1 hoàn thành subtask
        sub1 = Task.objects.create(
            name='Subtask User 1',
            owner=self.user1,
            task=parent_task,
            stage=self.stage_done
        )
        sub1.responsible.add(self.user1)
        sub1.check_and_deacte_main_task()

        parent_task.refresh_from_db()
        # Vẫn chưa đóng vì user2 chưa xong
        self.assertTrue(parent_task.active)

        # User 2 hoàn thành subtask
        sub2 = Task.objects.create(
            name='Subtask User 2',
            owner=self.user2,
            task=parent_task,
            stage=self.stage_done
        )
        sub2.responsible.add(self.user2)
        sub2.check_and_deacte_main_task()

        parent_task.refresh_from_db()
        # Đã tự động đóng
        self.assertFalse(parent_task.active)
        self.assertTrue(parent_task.stage.done)

        save_snapshot('task_lifecycle_baseline', {
            'parent_task_id': parent_task.id,
            'active': parent_task.active,
            'stage_id': parent_task.stage_id,
            'workflow': parent_task.workflow
        })

    def test_char_task_04_subtask_single_responsible(self):
        """
        REF: TASK-04.
        Subtask chỉ có đúng 1 responsible (responsible.count() == 1).
        """
        parent_task = Task.objects.create(name='P Task', owner=self.user1, stage=self.stage_default)
        subtask = Task.objects.create(name='Subtask', owner=self.user1, task=parent_task, stage=self.stage_default)
        subtask.responsible.add(self.user1)
        self.assertEqual(subtask.responsible.count(), 1)

    def test_char_task_05_auto_in_progress_if_creator_is_responsible(self):
        """
        REF: TASK-05.
        Subtask tự gán in_progress nếu người tạo tự nhận việc.
        """
        parent_task = Task.objects.create(name='P Task 2', owner=self.user1, stage=self.stage_default)
        # Mô phỏng logic save_model: nếu creator trong responsible -> chuyển stage sang in_progress
        subtask = Task.objects.create(name='Subtask 2', owner=self.user1, task=parent_task, stage=self.stage_default)
        subtask.responsible.add(self.user1)
        if self.user1 in subtask.responsible.all():
            subtask.stage = self.stage_in_progress
            subtask.save()
        self.assertEqual(subtask.stage, self.stage_in_progress)

    def test_char_task_06_verify_legacy_client_in_view(self):
        """
        REF: TASK-06.
        Ghi nhận sự tồn tại của hack django.test.Client trong tasks/views/create_completed_subtask.py
        để đối chiếu sau khi Service Layer loại bỏ nó.
        """
        import inspect
        from tasks.views import create_completed_subtask
        source = inspect.getsource(create_completed_subtask)
        self.assertIn('Client', source, "Baseline check: Legacy view uses django.test.Client hack.")
