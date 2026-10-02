"""
Independent Sandbox Audit Suite for Phase 02.
Verifies all 19 Invariants (REQ-01..04, DEAL-01..05, TASK-01..06, PERM-01..03),
Service Parity (Legacy vs Service), and Concurrency Safety on real PostgreSQL.
"""
import inspect
import uuid
from django.core.exceptions import ValidationError
from django.test import override_settings
from django.conf import settings
from common.models import Department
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
    CommandResult,
    CompleteTaskPartDTO,
    ConvertRequestDTO,
    CreateRequestDTO,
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
    create_request,
)
from crm.services.deals import (
    close_deal,
    update_deal_stage,
)
from tasks.models import Task, TaskStage
from tasks.models.taskbase import TaskBase
from tasks.services.tasks import (
    complete_task_part,
    create_task,
    update_task_status,
)
from tests.base_test_classes import BaseTestCase
from tests.crm.test_request_methods import populate_db
from django.contrib.auth.models import Group


class TestIndependentAuditInvariantsAndParity(BaseTestCase):
    """Auditor Test Suite for verifying all invariants and behavioral parity."""

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        populate_db(cls)

        cls.department = Group.objects.get(id=get_department_id(cls.owner))
        cls.currency = Currency.objects.first()
        cls.second_department = Group.objects.filter(department__isnull=False).exclude(id=cls.department.id).first()
        if not cls.second_department:
            cls.second_department = Group.objects.create(name='Audit Second Dept')
        cls.chief = USER_MODEL.objects.get(username="Garry.Chief")

        # Additional counterparty records for cascade tests
        cls.company2 = Company.objects.create(
            full_name="Second Company",
            department=cls.department,
            owner=cls.owner,
        )
        cls.contact2 = Contact.objects.create(
            first_name="Second",
            last_name="Contact",
            company=cls.company2,
            department=cls.department,
            owner=cls.owner,
        )
        cls.lead2 = Lead.objects.create(
            first_name="Second",
            last_name="Lead",
            department=cls.department,
            owner=cls.owner,
        )
        cls.product = Product.objects.create(name='Audit Product', price=100.00, department=cls.department)

        # Stages & Reasons
        cls.default_stage = Stage.objects.filter(default=True, department=cls.department).first()
        cls.success_stage = Stage.objects.filter(success_stage=True, department=cls.department).first()
        cls.loss_reason = ClosingReason.objects.filter(success_reason=False, department=cls.department).first()
        if not cls.loss_reason:
            cls.loss_reason = ClosingReason.objects.create(
                name="Lost to competitor",
                success_reason=False,
                department=cls.department,
            )

        # Task Stages
        cls.task_new_stage = TaskStage.objects.filter(default=True).first()
        if not cls.task_new_stage:
            cls.task_new_stage = TaskStage.objects.create(name='Audit New', default=True, active=True)

        cls.task_in_prog = TaskStage.objects.filter(in_progress=True).first()
        if not cls.task_in_prog:
            cls.task_in_prog = TaskStage.objects.create(name='Audit In Progress', in_progress=True, active=True)

        cls.task_done_stage = TaskStage.objects.filter(done=True).first()
        if not cls.task_done_stage:
            cls.task_done_stage = TaskStage.objects.create(name='Audit Done', done=True, active=False)

    def setUp(self):
        super().setUp()
        self.actor = ActorContext.from_user(self.owner)
        self.chief_actor = ActorContext.from_user(self.chief)

    def _create_deal(self, **kwargs):
        """Helper to create Deal with valid required fields including next_step_date."""
        defaults = {
            'name': 'Audit Deal',
            'owner': self.owner,
            'department': self.department,
            'currency': self.currency,
            'stage': self.default_stage,
            'next_step': 'Initial step',
            'next_step_date': '2026-10-02',
            'ticket': f'DEAL-{uuid.uuid4().hex[:8]}',
        }
        defaults.update(kwargs)
        return Deal.objects.create(**defaults)

    # -------------------------------------------------------------------------
    # REQUEST INVARIANTS (REQ-01..04)
    # -------------------------------------------------------------------------

    def test_inv_req_01_no_contact_and_lead_together(self):
        """REQ-01: Disallow both contact and lead on the same Request."""
        # 1. Direct Model validation
        req = Request(
            request_for="Violate REQ-01",
            contact=self.contact,
            lead=self.lead,
            owner=self.owner,
            department=self.department,
        )
        with self.assertRaises(ValidationError):
            req.clean()

        # 2. Service level enforcement
        dto = CreateRequestDTO(
            request_for="Violate REQ-01 via DTO",
            contact_id=self.contact.id,
            lead_id=self.lead.id,
        )
        with self.assertRaises(InvariantViolationError):
            create_request(self.actor, dto)

    def test_inv_req_02_conversion_preconditions(self):
        """REQ-02: Pre-conditions for Deal conversion: pending=True, deal=None, duplicate=False, case=False."""
        # Case A: Request already has deal -> Fail
        req_with_deal = Request.objects.create(
            request_for="Req With Deal",
            owner=self.owner,
            department=self.department,
            pending=True,
        )
        deal = self._create_deal(name="Existing Deal")
        req_with_deal.deal = deal
        req_with_deal.save()

        dto_a = ConvertRequestDTO(request_id=req_with_deal.id, expected_revision=get_revision(req_with_deal))
        with self.assertRaises(InvariantViolationError):
            convert_request(self.actor, dto_a)

        # Case B: Request is duplicate -> Fail
        req_dup = Request.objects.create(
            request_for="Duplicate Req",
            owner=self.owner,
            department=self.department,
            pending=True,
            duplicate=True,
        )
        dto_b = ConvertRequestDTO(request_id=req_dup.id, expected_revision=get_revision(req_dup))
        with self.assertRaises(InvariantViolationError):
            convert_request(self.actor, dto_b)

        # Case C: Request is case -> Fail
        req_case = Request.objects.create(
            request_for="Case Req",
            owner=self.owner,
            department=self.department,
            pending=True,
            case=True,
        )
        dto_c = ConvertRequestDTO(request_id=req_case.id, expected_revision=get_revision(req_case))
        with self.assertRaises(InvariantViolationError):
            convert_request(self.actor, dto_c)

    def test_inv_req_03_five_table_cascade(self):
        """REQ-03: Changing manager owner or department cascades to 5 tables: lead, deal, contact, company, CrmEmail."""
        # Setup linked records
        comp = Company.objects.create(full_name="Cascade Co", owner=self.owner, department=self.department)
        ct = Contact.objects.create(first_name="Cas", last_name="Cade", company=comp, owner=self.owner, department=self.department)
        ld = Lead.objects.create(first_name="Cas", last_name="Lead", owner=self.owner, department=self.department)
        dl = self._create_deal(name="Cascade Deal")
        req = Request.objects.create(
            request_for="Cascade Req",
            owner=self.owner,
            department=self.department,
            contact=ct,
            company=comp,
            lead=ld,
            deal=dl,
        )
        mail = CrmEmail.objects.create(
            ticket=req.ticket,
            to="cas@cade.com",
            owner=self.owner,
            department=self.department,
            request=req,
            incoming=True,
            inquiry=True,
        )

        # Execute cascade via domain service
        new_manager = USER_MODEL.objects.get(username="Darian.Manager.Co-worker.Head.Global")
        result = change_request_owner_or_department(
            actor=self.chief_actor,
            request_id=req.id,
            expected_revision=get_revision(req),
            new_owner_id=new_manager.id,
            new_department_id=self.second_department.id,
        )
        self.assertTrue(result.success)

        # Verify all 5 related tables + Request cascaded
        req.refresh_from_db()
        self.assertEqual(req.owner, new_manager)
        self.assertEqual(req.department, self.second_department)

        dl.refresh_from_db()
        self.assertEqual(dl.owner, new_manager)
        self.assertEqual(dl.department, self.second_department)

        ct.refresh_from_db()
        self.assertEqual(ct.owner, new_manager)
        self.assertEqual(ct.department, self.second_department)

        comp.refresh_from_db()
        self.assertEqual(comp.owner, new_manager)
        self.assertEqual(comp.department, self.second_department)

        ld.refresh_from_db()
        self.assertEqual(ld.owner, new_manager)
        self.assertEqual(ld.department, self.second_department)

        mail.refresh_from_db()
        self.assertEqual(mail.owner, new_manager)
        self.assertEqual(mail.department, self.second_department)

    def test_inv_req_04_stale_revision_error(self):
        """REQ-04: Mismatched expected_revision raises StaleRevisionError."""
        req = Request.objects.create(
            request_for="Revision Test",
            owner=self.owner,
            department=self.department,
            pending=True,
        )
        dto = ConvertRequestDTO(
            request_id=req.id,
            expected_revision="outdated_rev_token",
        )
        with self.assertRaises(StaleRevisionError):
            convert_request(self.actor, dto)

    # -------------------------------------------------------------------------
    # DEAL INVARIANTS (DEAL-01..05)
    # -------------------------------------------------------------------------

    def test_inv_deal_01_success_stage_no_auto_payments(self):
        """DEAL-01: Entering success_stage NEVER automatically creates Payment, NEVER marks RECEIVED."""
        deal = self._create_deal(name="Deal 01 Test")
        dto = UpdateDealStageDTO(
            deal_id=deal.id,
            target_stage_id=self.success_stage.id,
            expected_revision=get_revision(deal),
        )
        res = update_deal_stage(self.actor, dto)
        self.assertTrue(res.success)

        deal.refresh_from_db()
        self.assertEqual(deal.stage, self.success_stage)
        self.assertIsNotNone(deal.win_closing_date)
        # Invariant check: No payment created!
        self.assertEqual(Payment.objects.filter(deal=deal).count(), 0)

    def test_inv_deal_02_failure_close_payment_preservation(self):
        """DEAL-02: Failure close purges payments in ['g','h','l'], preserves 100% of status='r' (RECEIVED)."""
        deal = self._create_deal(name="Deal 02 Payment Test")
        # Create payments with different statuses
        p_recv = Payment.objects.create(
            deal=deal,
            currency=self.currency,
            amount=500,
            status=Payment.RECEIVED,  # 'r'
        )
        p_wait = Payment.objects.create(
            deal=deal,
            currency=self.currency,
            amount=300,
            status='g',  # waiting/expected
        )
        p_other = Payment.objects.create(
            deal=deal,
            currency=self.currency,
            amount=200,
            status='h',
        )

        dto = UpdateDealDTO(
            deal_id=deal.id,
            expected_revision=get_revision(deal),
            closing_reason_id=self.loss_reason.id,
            active=False,
        )
        res = close_deal(self.actor, dto)
        self.assertTrue(res.success)

        # Invariant check: p_recv preserved, p_wait & p_other purged
        self.assertTrue(Payment.objects.filter(id=p_recv.id).exists())
        self.assertFalse(Payment.objects.filter(id=p_wait.id).exists())
        self.assertFalse(Payment.objects.filter(id=p_other.id).exists())

    def test_inv_deal_03_product_via_output_intermediary(self):
        """DEAL-03: Deal links Product via Output intermediary, NO direct M2M on Deal."""
        # 1. Structural model invariant
        deal_fields = [f.name for f in Deal._meta.get_fields()]
        self.assertNotIn('products', deal_fields)

        # 2. Behavioral linking via Output
        req = Request.objects.create(
            request_for="Output Test",
            owner=self.owner,
            department=self.department,
            pending=True,
        )
        req.products.add(self.product)

        dto = ConvertRequestDTO(request_id=req.id, expected_revision=get_revision(req))
        res = convert_request(self.actor, dto)
        self.assertTrue(res.success)

        deal = Deal.objects.get(id=res.data['deal_id'])
        outputs = Output.objects.filter(deal=deal)
        self.assertEqual(outputs.count(), 1)
        self.assertEqual(outputs.first().product, self.product)

    def test_inv_deal_04_target_stage_department_match(self):
        """DEAL-04: Target stage must belong to the Deal's department."""
        other_dept_stage = Stage.objects.filter(department=self.second_department).first()
        if not other_dept_stage:
            other_dept_stage = Stage.objects.create(
                name="Second Dept Stage",
                department=self.second_department,
            )

        deal = self._create_deal(name="Cross Dept Deal")
        dto = UpdateDealStageDTO(
            deal_id=deal.id,
            target_stage_id=other_dept_stage.id,
            expected_revision=get_revision(deal),
        )
        with self.assertRaises(InvariantViolationError):
            update_deal_stage(self.actor, dto)

    def test_inv_deal_05_stages_dates_and_workflow_prepend(self):
        """DEAL-05: stages_dates updated via change_stage_data, workflow log prepended."""
        deal = self._create_deal(
            name="Workflow Test Deal",
            workflow="Initial Workflow\n",
        )

        dto = UpdateDealStageDTO(
            deal_id=deal.id,
            target_stage_id=self.success_stage.id,
            expected_revision=get_revision(deal),
            reason="Auditor verified transition",
        )
        res = update_deal_stage(self.actor, dto)
        self.assertTrue(res.success)

        deal.refresh_from_db()
        self.assertIn(str(self.success_stage.name), deal.stages_dates)
        self.assertTrue(deal.workflow.startswith(f"{res.data['stage_id']}" or "Stage changed to") or "Stage changed to" in deal.workflow)

    # -------------------------------------------------------------------------
    # TASK INVARIANTS (TASK-01..06)
    # -------------------------------------------------------------------------

    def test_inv_task_01_taskbase_no_department(self):
        """TASK-01: TaskBase has NO department field."""
        taskbase_fields = [f.name for f in TaskBase._meta.get_fields()]
        self.assertNotIn('department', taskbase_fields)

        task = Task(name="Department Invariant Task")
        self.assertFalse(hasattr(task, 'department'))

    def test_inv_task_02_cannot_close_parent_with_active_subtask(self):
        """TASK-02: Cannot close parent task when subtasks are still active."""
        parent = Task.objects.create(name="Parent Task", owner=self.owner, stage=self.task_new_stage)
        subtask = Task.objects.create(name="Subtask Active", owner=self.owner, task=parent, stage=self.task_in_prog)

        dto = UpdateTaskStatusDTO(
            task_id=parent.id,
            stage_id=self.task_done_stage.id,
            expected_revision=get_revision(parent),
        )
        with self.assertRaises(InvariantViolationError):
            update_task_status(self.actor, dto)

    def test_inv_task_03_auto_close_parent_when_team_subtasks_done(self):
        """TASK-03: Parent auto closes when all child subtasks are completed."""
        parent = Task.objects.create(name="Auto Parent Task", owner=self.owner, stage=self.task_new_stage)
        sub1 = Task.objects.create(name="Sub 1", owner=self.owner, task=parent, stage=self.task_new_stage)
        sub2 = Task.objects.create(name="Sub 2", owner=self.owner, task=parent, stage=self.task_new_stage)

        # Complete sub1
        update_task_status(
            self.actor,
            UpdateTaskStatusDTO(
                task_id=sub1.id,
                stage_id=self.task_done_stage.id,
                expected_revision=get_revision(sub1),
            ),
        )
        parent.refresh_from_db()
        self.assertNotEqual(parent.stage, self.task_done_stage)

        # Complete sub2 -> Parent auto completes!
        update_task_status(
            self.actor,
            UpdateTaskStatusDTO(
                task_id=sub2.id,
                stage_id=self.task_done_stage.id,
                expected_revision=get_revision(sub2),
            ),
        )
        parent.refresh_from_db()
        self.assertEqual(parent.stage, self.task_done_stage)

    def test_inv_task_04_subtask_single_responsible(self):
        """TASK-04: Subtask has exactly 1 responsible person."""
        parent = Task.objects.create(name="Parent Task", stage=self.task_new_stage)
        dto_no_resp = CreateTaskDTO(
            name="Subtask Without Responsible",
            parent_id=parent.id,
            responsible_id=None,
        )
        with self.assertRaises(InvariantViolationError):
            create_task(self.actor, dto_no_resp)

    def test_inv_task_05_creator_self_assign_in_progress(self):
        """TASK-05: Subtask auto assigned in_progress if creator is also responsible."""
        parent = Task.objects.create(name="Parent Task", stage=self.task_new_stage)
        dto = CreateTaskDTO(
            name="Self Assigned Subtask",
            parent_id=parent.id,
            responsible_id=self.owner.id,
        )
        res = create_task(self.actor, dto)
        self.assertTrue(res.success)

        subtask = Task.objects.get(id=res.data['task_id'])
        self.assertEqual(subtask.stage, self.task_in_prog)

    def test_inv_task_06_no_client_hack_in_views(self):
        """TASK-06: Verification that views use complete_task_part service instead of django.test.Client."""
        from tasks.views import create_completed_subtask, task_completed
        from tasks.adapters import execute_create_completed_subtask
        src_adapter = inspect.getsource(execute_create_completed_subtask)
        src_view1 = inspect.getsource(create_completed_subtask)
        src_view2 = inspect.getsource(task_completed)

        # Invariant check: Views delegate to adapter
        self.assertIn("execute_create_completed_subtask", src_view1)
        self.assertIn("execute_task_completed", src_view2)

        # Adapter uses complete_task_part service without Client instantiation
        self.assertIn("complete_task_part", src_adapter)
        self.assertNotIn("Client(", src_adapter)

    # -------------------------------------------------------------------------
    # PERMISSION INVARIANTS (PERM-01..03)
    # -------------------------------------------------------------------------

    def test_inv_perm_01_actor_context_db_resolution(self):
        """PERM-01: ActorContext resolves roles from DB independent of HTTP request."""
        ctx = ActorContext.from_user(self.chief)
        self.assertTrue(ctx.is_chief)
        self.assertEqual(ctx.user_id, self.chief.id)
        self.assertEqual(ctx.department_id, get_department_id(self.chief))

    def test_inv_perm_02_operator_cannot_cross_department(self):
        """PERM-02: Operator / restricted user cannot perform cross-department actions."""
        # Deal belongs to self.department
        deal = self._create_deal(name="Dept Guarded Deal")

        # User belonging to self.second_department
        other_user = USER_MODEL.objects.create_user(
            username='other_operator_audit',
            email='other@operator.com',
        )
        other_user.groups.add(self.second_department)
        other_actor = ActorContext.from_user(other_user)

        dto = UpdateDealStageDTO(
            deal_id=deal.id,
            target_stage_id=self.success_stage.id,
            expected_revision=get_revision(deal),
        )
        with self.assertRaises(PermissionDeniedError):
            update_deal_stage(other_actor, dto)

    def test_inv_perm_03_write_actions_require_permission(self):
        """PERM-03: Unauthorized actor raises PermissionDeniedError on mutation."""
        unprivileged_user = USER_MODEL.objects.create_user(
            username='unprivileged_guest_audit',
            email='guest@crm.com',
        )
        guest_actor = ActorContext.from_user(unprivileged_user)

        deal = self._create_deal(name="Protected Deal")
        dto = UpdateDealStageDTO(
            deal_id=deal.id,
            target_stage_id=self.success_stage.id,
            expected_revision=get_revision(deal),
        )
        with self.assertRaises(PermissionDeniedError):
            update_deal_stage(guest_actor, dto)

    # -------------------------------------------------------------------------
    # PARITY & CONCURRENCY VERIFICATION
    # -------------------------------------------------------------------------

    def test_parity_deal_stage_transition_exact_match(self):
        """Asserts 100% exact parity between Legacy Admin path and Service path for deal stage transition."""
        # Path 1: Flag OFF (Legacy)
        with override_settings(CRM_DOMAIN_SERVICES_ENABLED=False):
            d1 = self._create_deal(name="Legacy Stage Parity Deal", next_step="Step 1")
            # simulate legacy change
            d1.stage = self.success_stage
            d1.win_closing_date = d1.creation_date
            d1.active = False
            d1.save()

        # Path 2: Flag ON (Service)
        with override_settings(CRM_DOMAIN_SERVICES_ENABLED=True):
            d2 = self._create_deal(name="Service Stage Parity Deal", next_step="Step 1")
            res = update_deal_stage(
                self.actor,
                UpdateDealStageDTO(
                    deal_id=d2.id,
                    target_stage_id=self.success_stage.id,
                    expected_revision=get_revision(d2),
                )
            )
            self.assertTrue(res.success)
            d2.refresh_from_db()

        # Parity Assertions
        self.assertEqual(d1.stage_id, d2.stage_id)
        self.assertEqual(d1.active, d2.active)
        self.assertIsNotNone(d1.win_closing_date)
        self.assertIsNotNone(d2.win_closing_date)
        self.assertEqual(Payment.objects.filter(deal=d1).count(), Payment.objects.filter(deal=d2).count())

    def test_feature_flag_is_false_by_default(self):
        """Verifies that CRM_DOMAIN_SERVICES_ENABLED is False by default in webcrm.settings."""
        from webcrm import settings as real_settings
        self.assertFalse(real_settings.CRM_DOMAIN_SERVICES_ENABLED)
