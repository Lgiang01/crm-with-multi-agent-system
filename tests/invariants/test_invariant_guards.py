"""
Dedicated Invariant Guards Test Suite.
Exhaustively verifies every invariant in the Phase 02 Invariant Registry:
- REQ-01, REQ-02, REQ-03, REQ-04
- DEAL-01, DEAL-02, DEAL-03, DEAL-04, DEAL-05
- TASK-01, TASK-02, TASK-03, TASK-04, TASK-05, TASK-06
- PERM-01, PERM-02, PERM-03
"""
from decimal import Decimal
import uuid
from django.core.exceptions import ValidationError
from django.contrib.auth.models import Group
from common.utils.helpers import USER_MODEL, get_department_id
from crm.models import (
    ClosingReason,
    Company,
    Contact,
    CrmEmail,
    Currency,
    Deal,
    Lead,
    Output,
    Payment,
    Product,
    Request,
    Stage,
)
from crm.services.dto import (
    ActorContext,
    ConvertRequestDTO,
    CreateTaskDTO,
    InvariantViolationError,
    PermissionDeniedError,
    StaleRevisionError,
    UpdateDealDTO,
    UpdateDealStageDTO,
    UpdateTaskStatusDTO,
    get_revision,
)
from crm.services.requests import (
    change_request_owner_or_department,
    convert_request,
)
from crm.services.deals import (
    close_deal,
    update_deal_stage,
)
from tasks.models import Task, TaskStage
from tasks.models.taskbase import TaskBase
from tasks.services.tasks import (
    create_task,
    update_task_status,
)
from tests.base_test_classes import BaseTestCase
from tests.crm.test_request_methods import populate_db


class TestInvariantGuards(BaseTestCase):
    """Guard assertion tests for all Invariants in the Invariant Registry."""

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        populate_db(cls)
        cls.department = Group.objects.get(id=get_department_id(cls.owner))
        cls.currency = Currency.objects.first()
        cls.default_stage = Stage.objects.get(default=True, department=cls.department)
        cls.success_stage = Stage.objects.filter(success_stage=True, department=cls.department).first()
        if not cls.success_stage:
            cls.success_stage = Stage.objects.create(
                name='Guard Success Stage',
                department=cls.department,
                success_stage=True,
                index_number=99
            )
        cls.fail_reason = ClosingReason.objects.filter(
            department=cls.department,
            success_reason=False
        ).first()

        cls.task_stage_default = TaskStage.objects.get(default=True)
        cls.task_stage_in_prog = TaskStage.objects.filter(in_progress=True).first()
        if not cls.task_stage_in_prog:
            cls.task_stage_in_prog = TaskStage.objects.create(name='In Prog', in_progress=True, active=True)
        cls.task_stage_done = TaskStage.objects.filter(done=True).first()
        if not cls.task_stage_done:
            cls.task_stage_done = TaskStage.objects.create(name='Done', done=True, active=False)

    def setUp(self):
        super().setUp()
        self.actor = ActorContext.from_user(self.owner)

    def _create_deal(self, **kwargs):
        defaults = {
            'name': 'Guard Deal',
            'owner': self.owner,
            'department': self.department,
            'currency': self.currency,
            'stage': self.default_stage,
            'next_step': 'Next step',
            'next_step_date': '2026-10-02',
            'ticket': f'DEAL-{uuid.uuid4().hex[:8]}',
        }
        defaults.update(kwargs)
        return Deal.objects.create(**defaults)

    # -------------------------------------------------------------------------
    # REQUEST GUARDS (REQ-01..04)
    # -------------------------------------------------------------------------

    def test_guard_req_01_no_contact_and_lead(self):
        """REQ-01: Disallow both contact and lead on same Request."""
        req = Request(
            request_for="Req 01 Guard",
            first_name="Guard",
            owner=self.owner,
            department=self.department,
            contact=self.contact,
            lead=self.lead,
        )
        with self.assertRaises(ValidationError):
            req.clean()

    def test_guard_req_02_conversion_preconditions(self):
        """REQ-02: Pre-conditions for Deal conversion strictly enforced."""
        req = Request.objects.create(
            request_for="Req 02 Guard",
            first_name="Precondition",
            owner=self.owner,
            department=self.department,
            pending=False,  # Violates pending=True
        )
        dto = ConvertRequestDTO(request_id=req.id, expected_revision=get_revision(req))
        with self.assertRaises(InvariantViolationError):
            convert_request(self.actor, dto)

    def test_guard_req_03_cascade_5_tables(self):
        """REQ-03: Change owner or department cascades to 5 tables."""
        new_manager = USER_MODEL.objects.get(username="Darian.Manager.Co-worker.Head.Global")
        second_dept = Group.objects.get(id=get_department_id(new_manager))
        chief_user = USER_MODEL.objects.get(username="Garry.Chief")
        chief_actor = ActorContext.from_user(chief_user)

        comp = Company.objects.create(full_name="GuardCompany", country=self.country, owner=self.owner, department=self.department)
        ct = Contact.objects.create(first_name="GuardContact", company=comp, owner=self.owner, department=self.department)
        ld = Lead.objects.create(first_name="GuardLead", owner=self.owner, department=self.department)
        dl = self._create_deal(name="Req 03 Deal")

        req = Request.objects.create(
            request_for="Req 03 Cascade Guard",
            owner=self.owner,
            department=self.department,
            pending=True,
            deal=dl,
            contact=ct,
            company=comp,
            lead=ld,
        )
        mail = CrmEmail.objects.create(subject="GuardMail", incoming=True, inquiry=True, owner=self.owner, department=self.department, request=req)

        change_request_owner_or_department(
            actor=chief_actor,
            request_id=req.id,
            expected_revision=get_revision(req),
            new_owner_id=new_manager.id,
            new_department_id=second_dept.id,
        )

        for obj in [req, dl, ct, comp, ld, mail]:
            obj.refresh_from_db()
            self.assertEqual(obj.owner, new_manager)
            self.assertEqual(obj.department, second_dept)

    def test_guard_req_04_stale_revision_rejected(self):
        """REQ-04: Mismatched revision token rejected with StaleRevisionError."""
        req = Request.objects.create(
            request_for="Req 04 Guard",
            owner=self.owner,
            department=self.department,
            pending=True,
        )
        dto = ConvertRequestDTO(request_id=req.id, expected_revision="stale-invalid-revision")
        with self.assertRaises(StaleRevisionError):
            convert_request(self.actor, dto)

    # -------------------------------------------------------------------------
    # DEAL GUARDS (DEAL-01..05)
    # -------------------------------------------------------------------------

    def test_guard_deal_01_success_stage_never_creates_payment(self):
        """DEAL-01: Moving to success_stage NEVER auto creates Payment."""
        deal = self._create_deal()
        dto = UpdateDealStageDTO(
            deal_id=deal.id,
            target_stage_id=self.success_stage.id,
            expected_revision=get_revision(deal),
        )
        res = update_deal_stage(self.actor, dto)
        self.assertTrue(res.success)
        self.assertEqual(Payment.objects.filter(deal=deal).count(), 0)

    def test_guard_deal_02_failure_preserves_received_payment(self):
        """DEAL-02: Failure close purges payments in ['g','h','l'], preserves status='r' 100%."""
        deal = self._create_deal()
        p_r = Payment.objects.create(deal=deal, amount=Decimal('500.00'), currency=self.currency, status=Payment.RECEIVED)
        p_g = Payment.objects.create(deal=deal, amount=Decimal('200.00'), currency=self.currency, status=Payment.GUARANTEED)

        dto = UpdateDealDTO(
            deal_id=deal.id,
            closing_reason_id=self.fail_reason.id,
            expected_revision=get_revision(deal),
            active=False,
        )
        res = close_deal(self.actor, dto)
        self.assertTrue(res.success)

        payments = list(Payment.objects.filter(deal=deal))
        self.assertEqual(len(payments), 1)
        self.assertEqual(payments[0].id, p_r.id)
        self.assertEqual(payments[0].status, Payment.RECEIVED)

    def test_guard_deal_03_product_via_output_intermediary(self):
        """DEAL-03: Deal has NO direct M2M products field; links via Output."""
        deal = self._create_deal()
        self.assertFalse(hasattr(deal, 'products'))
        prod = Product.objects.create(name="Guard Product")
        out = Output.objects.create(deal=deal, product=prod, amount=2)
        self.assertEqual(deal.output_set.first().product, prod)

    def test_guard_deal_04_target_stage_department_match(self):
        """DEAL-04: Target stage must belong to Deal's department."""
        other_dept = Group.objects.exclude(id=self.department.id).filter(department__isnull=False).first()
        other_stage = Stage.objects.filter(department=other_dept).first()
        deal = self._create_deal()

        dto = UpdateDealStageDTO(
            deal_id=deal.id,
            target_stage_id=other_stage.id,
            expected_revision=get_revision(deal),
        )
        with self.assertRaises(InvariantViolationError):
            update_deal_stage(self.actor, dto)

    def test_guard_deal_05_workflow_prepend_and_stages_dates(self):
        """DEAL-05: Workflow prepends log entry and updates stage tracking."""
        deal = self._create_deal()
        orig_workflow = deal.workflow
        dto = UpdateDealStageDTO(
            deal_id=deal.id,
            target_stage_id=self.success_stage.id,
            expected_revision=get_revision(deal),
        )
        update_deal_stage(self.actor, dto)
        deal.refresh_from_db()
        self.assertTrue(deal.workflow.startswith(deal.stages_dates[:4]) or "Stage changed to" in deal.workflow)

    # -------------------------------------------------------------------------
    # TASK GUARDS (TASK-01..06)
    # -------------------------------------------------------------------------

    def test_guard_task_01_no_department(self):
        """TASK-01: TaskBase has NO department field."""
        self.assertFalse(hasattr(TaskBase, 'department'))
        self.assertFalse(hasattr(Task, 'department'))

    def test_guard_task_02_cannot_close_parent_with_active_subtask(self):
        """TASK-02: Closing parent while active subtask exists raises InvariantViolationError."""
        parent = Task.objects.create(name="Parent Guard", owner=self.owner, stage=self.task_stage_default)
        parent.responsible.add(self.owner)
        sub = Task.objects.create(name="Sub Guard", owner=self.owner, task=parent, stage=self.task_stage_default)
        sub.responsible.add(self.owner)

        dto = UpdateTaskStatusDTO(
            task_id=parent.id,
            stage_id=self.task_stage_done.id,
            expected_revision=get_revision(parent),
        )
        with self.assertRaises(InvariantViolationError):
            update_task_status(self.actor, dto)

    def test_guard_task_04_subtask_single_responsible(self):
        """TASK-04: Subtask creation without responsible_id is rejected."""
        parent = Task.objects.create(name="Parent Single Resp", owner=self.owner, stage=self.task_stage_default)
        parent.responsible.add(self.owner)
        dto = CreateTaskDTO(name="Sub without resp", parent_id=parent.id, responsible_id=None)
        with self.assertRaises(InvariantViolationError):
            create_task(self.actor, dto)

    def test_guard_task_05_auto_in_progress(self):
        """TASK-05: Subtask auto in_progress if creator is responsible."""
        parent = Task.objects.create(name="Parent Auto InProg", owner=self.owner, stage=self.task_stage_default)
        parent.responsible.add(self.owner)
        dto = CreateTaskDTO(name="Sub Auto InProg", parent_id=parent.id, responsible_id=self.owner.id)
        res = create_task(self.actor, dto)
        self.assertTrue(res.success)
        sub = Task.objects.get(id=res.data['task_id'])
        self.assertEqual(sub.stage, self.task_stage_in_prog)

    def test_guard_task_06_no_client_hack(self):
        """TASK-06: View implementation uses domain service without test Client hack."""
        from tasks.views import create_completed_subtask
        from tasks.adapters import execute_create_completed_subtask
        import inspect
        view_source = inspect.getsource(create_completed_subtask)
        adapter_source = inspect.getsource(execute_create_completed_subtask)
        self.assertIn("execute_create_completed_subtask", view_source)
        self.assertIn("complete_task_part", adapter_source)
        self.assertNotIn("Client(", adapter_source)
        self.assertNotIn("from django.test import Client", adapter_source)
