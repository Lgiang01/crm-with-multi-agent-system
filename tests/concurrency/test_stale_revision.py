"""
Concurrency Tests: Optimistic Concurrency Control and Stale Revision Handling.
Enforces REQ-04 and optimistic locking contracts across Request, Deal, and Task services.
"""
import uuid
from django.contrib.auth.models import Group
from common.utils.helpers import get_department_id, USER_MODEL
from crm.models import Currency, Deal, Request, Stage
from crm.services.dto import (
    ActorContext,
    ConvertRequestDTO,
    StaleRevisionError,
    UpdateDealDTO,
    UpdateDealStageDTO,
    UpdateTaskStatusDTO,
    get_revision,
)
from crm.services.deals import close_deal, update_deal_stage
from crm.services.requests import convert_request
from tasks.models import Task, TaskStage
from tasks.services.tasks import update_task_status
from tests.base_test_classes import BaseTestCase
from tests.crm.test_request_methods import populate_db


class TestStaleRevisionConcurrency(BaseTestCase):
    """Verifies that outdated revisions are blocked under concurrent updates."""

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
            'name': 'Concurrency Deal',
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

    def test_request_conversion_stale_revision_rejected(self):
        """REQ-04: Request conversion rejects outdated revision token."""
        req = Request.objects.create(
            request_for="Concurrent Request",
            owner=self.owner,
            department=self.department,
            pending=True,
        )
        initial_rev = get_revision(req)

        # External modification updates revision
        req.first_name = "Modified externally"
        req.save()
        new_rev = get_revision(req)
        self.assertNotEqual(initial_rev, new_rev)

        # Attempting conversion with old revision fails
        dto = ConvertRequestDTO(request_id=req.id, expected_revision=initial_rev)
        with self.assertRaises(StaleRevisionError):
            convert_request(self.actor, dto)

        # Attempting with fresh revision succeeds
        dto_fresh = ConvertRequestDTO(request_id=req.id, expected_revision=new_rev)
        result = convert_request(self.actor, dto_fresh)
        self.assertTrue(result.success)

    def test_deal_stage_update_stale_revision_rejected(self):
        """Deal stage transition rejects stale revision token."""
        deal = self._create_deal()
        initial_rev = get_revision(deal)

        # External modification
        deal.description = "Updated externally"
        deal.save()
        new_rev = get_revision(deal)
        self.assertNotEqual(initial_rev, new_rev)

        dto = UpdateDealStageDTO(
            deal_id=deal.id,
            target_stage_id=self.next_stage.id,
            expected_revision=initial_rev,
        )
        with self.assertRaises(StaleRevisionError):
            update_deal_stage(self.actor, dto)

    def test_deal_close_stale_revision_rejected(self):
        """Deal close rejects stale revision token."""
        deal = self._create_deal()
        initial_rev = get_revision(deal)

        deal.name = "Renamed externally"
        deal.save()

        dto = UpdateDealDTO(
            deal_id=deal.id,
            expected_revision=initial_rev,
            active=False,
        )
        with self.assertRaises(StaleRevisionError):
            close_deal(self.actor, dto)

    def test_task_status_update_stale_revision_rejected(self):
        """Task status transition rejects stale revision token."""
        task = Task.objects.create(name="Concurrent Task", owner=self.owner, stage=self.task_stage_new)
        task.responsible.add(self.owner)
        initial_rev = get_revision(task)

        task.description = "Task edited concurrently"
        task.save()

        dto = UpdateTaskStatusDTO(
            task_id=task.id,
            stage_id=self.task_stage_done.id,
            expected_revision=initial_rev,
        )
        with self.assertRaises(StaleRevisionError):
            update_task_status(self.actor, dto)
