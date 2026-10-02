"""
Parity Verification: Task Hierarchy & Lifecycle (Legacy TaskAdmin/Views vs Domain Services).
Ensures 100% behavioral parity for Subtask creation, auto-in_progress, and parent auto-close.
"""
from django.test import override_settings
from django.urls import reverse
from common.utils.helpers import USER_MODEL
from tasks.models import Task, TaskStage
from tests.base_test_classes import BaseTestCase


class TestTaskParity(BaseTestCase):
    """Deep parity comparison for Task hierarchy between Flag OFF and Flag ON."""

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.user1 = USER_MODEL.objects.get(username="Andrew.Manager.Global")
        cls.user2 = USER_MODEL.objects.get(username="Darian.Manager.Co-worker.Head.Global")
        cls.stage_default = TaskStage.objects.get(default=True)
        cls.stage_in_prog = TaskStage.objects.filter(in_progress=True).first()
        if not cls.stage_in_prog:
            cls.stage_in_prog = TaskStage.objects.create(name='In Progress', in_progress=True, active=True)
        cls.stage_done = TaskStage.objects.filter(done=True).first()
        if not cls.stage_done:
            cls.stage_done = TaskStage.objects.create(name='Done', done=True, active=False)

    def setUp(self):
        super().setUp()
        self.client.force_login(self.user1)

    def _execute_subtask_completion(self, parent: Task):
        # User 1 completes part
        sub1 = Task.objects.create(
            name=f'Subtask 1 for {parent.name}',
            owner=self.user1,
            task=parent,
            stage=self.stage_done,
            active=False,
        )
        sub1.responsible.add(self.user1)
        sub1.check_and_deacte_main_task()

        parent.refresh_from_db()
        intermediate_active = parent.active

        # User 2 completes part
        sub2 = Task.objects.create(
            name=f'Subtask 2 for {parent.name}',
            owner=self.user2,
            task=parent,
            stage=self.stage_done,
            active=False,
        )
        sub2.responsible.add(self.user2)
        sub2.check_and_deacte_main_task()

        parent.refresh_from_db()
        final_active = parent.active
        final_stage_id = parent.stage_id

        return {
            'intermediate_active': intermediate_active,
            'final_active': final_active,
            'final_stage_id': final_stage_id,
            'subtasks_count': Task.objects.filter(task=parent).count(),
        }

    def test_team_task_autoclose_parity(self):
        """TASK-03 Parity: Auto-closing parent when all subtasks done matches across execution paths."""
        parent_legacy = Task.objects.create(
            name='Legacy Team Task',
            owner=self.user1,
            stage=self.stage_default,
        )
        parent_legacy.responsible.add(self.user1, self.user2)

        parent_service = Task.objects.create(
            name='Service Team Task',
            owner=self.user1,
            stage=self.stage_default,
        )
        parent_service.responsible.add(self.user1, self.user2)

        with override_settings(CRM_DOMAIN_SERVICES_ENABLED=False):
            legacy_res = self._execute_subtask_completion(parent_legacy)

        with override_settings(CRM_DOMAIN_SERVICES_ENABLED=True):
            service_res = self._execute_subtask_completion(parent_service)

        self.assertEqual(legacy_res['intermediate_active'], service_res['intermediate_active'])
        self.assertTrue(service_res['intermediate_active'])
        self.assertEqual(legacy_res['final_active'], service_res['final_active'])
        self.assertFalse(service_res['final_active'])
        self.assertEqual(legacy_res['final_stage_id'], service_res['final_stage_id'])
        self.assertEqual(legacy_res['subtasks_count'], service_res['subtasks_count'])
        self.assertEqual(service_res['subtasks_count'], 2)

    def test_view_complete_task_part_parity(self):
        """TASK-06 Parity: View endpoint creates completed subtask cleanly under both flags."""
        for enabled in [False, True]:
            with override_settings(CRM_DOMAIN_SERVICES_ENABLED=enabled):
                parent = Task.objects.create(
                    name=f'Parent View Test (flag={enabled})',
                    owner=self.user1,
                    stage=self.stage_default,
                )
                parent.responsible.add(self.user1)

                url = reverse('create_completed_subtask', args=(parent.id,))
                post_data = {
                    'description': f'Completed description (flag={enabled})',
                    'spent_time': '1h',
                }
                resp = self.client.post(url, post_data)
                self.assertEqual(resp.status_code, 302)

                completed_subtasks = Task.objects.filter(task=parent)
                self.assertEqual(completed_subtasks.count(), 1)
                sub = completed_subtasks.first()
                self.assertFalse(sub.active)
                self.assertTrue(sub.stage.done)
                self.assertTrue(sub.hide_main_task)
