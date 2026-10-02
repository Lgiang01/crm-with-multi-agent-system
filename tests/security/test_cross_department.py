"""
Security Tests: Department Isolation and Actor Authorization Guards.
Enforces Invariants: PERM-01, PERM-02, PERM-03.
"""
import uuid
from django.contrib.auth.models import Group
from common.utils.helpers import USER_MODEL, get_department_id
from crm.models import Currency, Deal, Request, Stage
from crm.services.dto import (
    ActorContext,
    ConvertRequestDTO,
    CreateRequestDTO,
    PermissionDeniedError,
    UpdateDealStageDTO,
    UpdateTaskStatusDTO,
    get_revision,
)
from crm.services.deals import update_deal_stage
from crm.services.requests import change_request_owner_or_department, convert_request, create_request
from tasks.models import Task, TaskStage
from tasks.services.tasks import update_task_status
from tests.base_test_classes import BaseTestCase
from tests.crm.test_request_methods import populate_db


class TestCrossDepartmentSecurity(BaseTestCase):
    """Enforces strict multi-tenant department boundaries and permission checks."""

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        populate_db(cls)
        cls.department = Group.objects.get(id=get_department_id(cls.owner))
        cls.currency = Currency.objects.first()
        cls.stage = Stage.objects.filter(default=True, department=cls.department).first()

        cls.second_dept = Group.objects.filter(department__isnull=False).exclude(id=cls.department.id).first()
        if not cls.second_dept:
            cls.second_dept = Group.objects.create(name='Security Second Dept')

        # Operator belonging to second_dept
        cls.operator_user = USER_MODEL.objects.get(username="Valeria.Operator.Global")

        # Unprivileged guest user
        cls.guest_user = USER_MODEL.objects.create_user(
            username='unprivileged_security_guest',
            email='guest@crm.sec',
        )

        cls.task_stage = TaskStage.objects.filter(default=True).first()
        if not cls.task_stage:
            cls.task_stage = TaskStage.objects.create(name='Sec New', default=True, active=True)

    def setUp(self):
        super().setUp()
        self.actor = ActorContext.from_user(self.owner)
        self.operator_actor = ActorContext.from_user(self.operator_user)
        self.guest_actor = ActorContext.from_user(self.guest_user)

    def _create_deal(self, **kwargs):
        defaults = {
            'name': 'Security Deal',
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

    def test_operator_cannot_create_request_in_other_department(self):
        """PERM-02: Operator cannot create Request targeted at a different department."""
        # Operator Valeria is in department 9
        dto = CreateRequestDTO(
            request_for="Cross Dept Request",
            first_name="Cross",
            department_id=10,  # Other department
        )
        with self.assertRaises(PermissionDeniedError):
            create_request(self.operator_actor, dto)

    def test_operator_cannot_transfer_request_cross_department(self):
        """PERM-02: Operator cannot transfer Request ownership or department to other department."""
        req = Request.objects.create(
            request_for="Transfer Request",
            owner=self.operator_user,
            department=self.department,
            pending=True,
        )
        with self.assertRaises(PermissionDeniedError):
            change_request_owner_or_department(
                actor=self.operator_actor,
                request_id=req.id,
                expected_revision=get_revision(req),
                new_department_id=self.second_dept.id,
            )

    def test_operator_cannot_mutate_deal_cross_department(self):
        """PERM-02: Operator cannot transition deal stages for a foreign department."""
        foreign_deal = Deal.objects.create(
            name="Foreign Deal",
            department=self.second_dept,
            currency=self.currency,
            next_step="Step 1",
            next_step_date="2026-10-02",
            ticket=f"DEAL-{uuid.uuid4().hex[:8]}",
        )
        dto = UpdateDealStageDTO(
            deal_id=foreign_deal.id,
            target_stage_id=self.stage.id,
            expected_revision=get_revision(foreign_deal),
        )
        with self.assertRaises(PermissionDeniedError):
            update_deal_stage(self.operator_actor, dto)

    def test_guest_cannot_mutate_request(self):
        """PERM-03: Unprivileged user without CRM groups is rejected on Request mutation."""
        req = Request.objects.create(
            request_for="Guest Target Request",
            owner=self.owner,
            department=self.department,
            pending=True,
        )
        dto = ConvertRequestDTO(request_id=req.id, expected_revision=get_revision(req))
        with self.assertRaises(PermissionDeniedError):
            convert_request(self.guest_actor, dto)

    def test_guest_cannot_mutate_deal(self):
        """PERM-03: Unprivileged user without CRM groups is rejected on Deal mutation."""
        deal = self._create_deal()
        dto = UpdateDealStageDTO(
            deal_id=deal.id,
            target_stage_id=self.stage.id,
            expected_revision=get_revision(deal),
        )
        with self.assertRaises(PermissionDeniedError):
            update_deal_stage(self.guest_actor, dto)

    def test_guest_cannot_mutate_task(self):
        """PERM-03: Unprivileged user without task access cannot update task status."""
        task = Task.objects.create(name="Guest Task", stage=self.task_stage)
        dto = UpdateTaskStatusDTO(
            task_id=task.id,
            stage_id=self.task_stage.id,
            expected_revision=get_revision(task),
        )
        with self.assertRaises(PermissionDeniedError):
            update_task_status(self.guest_actor, dto)
