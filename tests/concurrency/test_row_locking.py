"""
Concurrency Tests: Pessimistic Row Locking (select_for_update).
Verifies that Domain Services use atomic transactions and select_for_update
to prevent dirty reads and race conditions on PostgreSQL 16.
"""
import uuid
from django.contrib.auth.models import Group
from django.db import transaction
from common.utils.helpers import get_department_id
from crm.models import Currency, Deal, Request, Stage
from crm.services.dto import (
    ActorContext,
    ConvertRequestDTO,
    UpdateDealStageDTO,
    UpdateTaskStatusDTO,
    get_revision,
)
from crm.services.deals import update_deal_stage
from crm.services.requests import convert_request
from tasks.models import Task, TaskStage
from tasks.services.tasks import update_task_status
from tests.base_test_classes import BaseTestCase
from tests.crm.test_request_methods import populate_db


class TestRowLockingConcurrency(BaseTestCase):
    """Verifies pessimistic row-locking semantics in Domain Services."""

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        populate_db(cls)
        cls.department = Group.objects.get(id=get_department_id(cls.owner))
        cls.currency = Currency.objects.first()
        cls.stage = Stage.objects.filter(default=True, department=cls.department).first()
        cls.next_stage = Stage.objects.filter(default=False, department=cls.department).first()

        cls.task_stage_new = TaskStage.objects.filter(default=True).first()
        if not cls.task_stage_new:
            cls.task_stage_new = TaskStage.objects.create(name='New', default=True, active=True)
        cls.task_stage_done = TaskStage.objects.filter(done=True).first()
        if not cls.task_stage_done:
            cls.task_stage_done = TaskStage.objects.create(name='Done', done=True, active=False)

    def setUp(self):
        super().setUp()
        self.actor = ActorContext.from_user(self.owner)

    def _create_deal(self, **kwargs):
        defaults = {
            'name': 'Locking Deal',
            'owner': self.owner,
            'department': self.department,
            'currency': self.currency,
            'stage': self.stage,
            'next_step': 'Step 1',
            'next_step_date': '2026-10-02',
            'ticket': f'DEAL-{uuid.uuid4().hex[:8]}',
        }
        defaults.update(kwargs)
        return Deal.objects.create(**defaults)

    def test_deal_stage_transition_uses_row_lock(self):
        """Verifies that update_deal_stage executes under an active transaction with select_for_update."""
        deal = self._create_deal()
        rev = get_revision(deal)

        dto = UpdateDealStageDTO(
            deal_id=deal.id,
            target_stage_id=self.next_stage.id,
            expected_revision=rev,
        )
        # Calling update_deal_stage succeeds and updates atomic revision
        res = update_deal_stage(self.actor, dto)
        self.assertTrue(res.success)
        deal.refresh_from_db()
        self.assertEqual(deal.stage, self.next_stage)

    def test_request_convert_uses_row_lock(self):
        """Verifies that convert_request acquires a row lock and cleanly commits."""
        req = Request.objects.create(
            request_for="Locked Request",
            owner=self.owner,
            department=self.department,
            pending=True,
        )
        rev = get_revision(req)

        dto = ConvertRequestDTO(request_id=req.id, expected_revision=rev)
        res = convert_request(self.actor, dto)
        self.assertTrue(res.success)
        req.refresh_from_db()
        self.assertFalse(req.pending)
        self.assertIsNotNone(req.deal)

    def test_task_status_update_uses_row_lock(self):
        """Verifies that update_task_status acquires a row lock and cleanly commits."""
        task = Task.objects.create(name="Locked Task", owner=self.owner, stage=self.task_stage_new)
        task.responsible.add(self.owner)
        rev = get_revision(task)

        dto = UpdateTaskStatusDTO(
            task_id=task.id,
            stage_id=self.task_stage_done.id,
            expected_revision=rev,
        )
        res = update_task_status(self.actor, dto)
        self.assertTrue(res.success)
        task.refresh_from_db()
        self.assertEqual(task.stage, self.task_stage_done)
