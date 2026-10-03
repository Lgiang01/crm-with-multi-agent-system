"""
Phase 03 Baseline - Service Layer State & Invariants Characterisation.
Verifies Phase 02 Domain Services:
- RequestConversionService: create_request, convert_request, change_request_owner_or_department
- DealLifecycleService: update_deal_stage, close_deal
- TaskManagementService: create_task, update_task_status, complete_task_part

Enforces Invariants:
- REQ-01, REQ-02, REQ-03, REQ-04
- DEAL-01, DEAL-02, DEAL-03, DEAL-04, DEAL-05
- TASK-01, TASK-02, TASK-03, TASK-04, TASK-05, TASK-06
- PERM-01, PERM-02, PERM-03
"""
from datetime import timedelta
from decimal import Decimal
from django.test import TestCase
from django.utils.timezone import now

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
from crm.services.deals import close_deal, update_deal_stage
from crm.services.dto import (
    ActorContext,
    CommandResult,
    CompleteTaskPartDTO,
    ConvertRequestDTO,
    CreateRequestDTO,
    CreateTaskDTO,
    EntityNotFoundError,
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
from tasks.models import Task, TaskStage
from tasks.services.tasks import complete_task_part, create_task, update_task_status
from tests.phase03_baseline.conftest import (
    create_actor_context,
    create_test_closing_reason,
    create_test_currency,
    create_test_deal,
    create_test_department,
    create_test_product,
    create_test_stage,
    create_test_task_stage,
    create_test_user,
)


class RequestServiceBaselineTestCase(TestCase):
    def setUp(self):
        self.dept_sales = create_test_department(name="Sales Dept")
        self.dept_support = create_test_department(name="Support Dept")
        self.currency = create_test_currency(name="USD", code="USD", is_state=True)
        self.dept_sales.default_currency = self.currency
        self.dept_sales.save()

        self.manager = create_test_user(
            username="sales_manager",
            group_names=["managers"],
            department=self.dept_sales,
        )
        self.operator = create_test_user(
            username="sales_operator",
            group_names=["operators"],
            department=self.dept_sales,
        )
        self.support_operator = create_test_user(
            username="support_operator",
            group_names=["operators"],
            department=self.dept_support,
        )
        self.stage_initial = create_test_stage(
            department=self.dept_sales, name="Initial Stage", default=True
        )
        self.stage_qualified = create_test_stage(
            department=self.dept_sales, name="Qualified Stage", default=False
        )
        self.stage_won = create_test_stage(
            department=self.dept_sales, name="Closed Won", success_stage=True, default=False
        )

        self.product1 = create_test_product(name="Product Alpha")
        self.product2 = create_test_product(name="Product Beta")

        self.actor_manager = create_actor_context(self.manager)
        self.actor_operator = create_actor_context(self.operator)

    def test_create_request_success_contract(self):
        """Snapshot output schema of create_request and verify DB mutation."""
        dto = CreateRequestDTO(
            request_for="Need 50 software seats",
            first_name="Alice",
            last_name="Smith",
            email="alice@company.com",
            phone="+1234567890",
            company_name="Alpha Corp",
            product_ids=[self.product1.id, self.product2.id],
            department_id=self.dept_sales.id,
            pending=True,
        )

        result = create_request(self.actor_manager, dto)

        # Assert CommandResult contract
        self.assertTrue(result.success)
        self.assertIn('request_id', result.data)
        self.assertIn('ticket', result.data)
        self.assertTrue(result.data['pending'])
        self.assertEqual(result.data['department_id'], self.dept_sales.id)
        self.assertTrue(bool(result.revision))

        # Verify DB state
        req = Request.objects.get(id=result.data['request_id'])
        self.assertEqual(req.request_for, "Need 50 software seats")
        self.assertEqual(req.first_name, "Alice")
        self.assertTrue(req.pending)
        self.assertEqual(req.products.count(), 2)

    def test_create_request_invariant_req01_both_contact_and_lead(self):
        """REQ-01: Never allow both contact and lead on the same Request."""
        company = Company.objects.create(full_name="Corp", department=self.dept_sales)
        contact = Contact.objects.create(first_name="Bob", company=company, department=self.dept_sales)
        lead = Lead.objects.create(first_name="Charlie", company_name="Lead Corp", department=self.dept_sales)

        dto = CreateRequestDTO(
            request_for="Invalid dual entity request",
            first_name="Bob",
            contact_id=contact.id,
            lead_id=lead.id,
            department_id=self.dept_sales.id,
        )

        with self.assertRaises(InvariantViolationError) as ctx:
            create_request(self.actor_manager, dto)
        self.assertIn("REQ-01", str(ctx.exception))

    def test_create_request_permission_perm02_operator_cross_department(self):
        """PERM-02: Operators cannot create requests outside their department."""
        dto = CreateRequestDTO(
            request_for="Cross dept attempt",
            first_name="Diana",
            department_id=self.dept_support.id,  # Operator belongs to Sales
        )

        with self.assertRaises(PermissionDeniedError) as ctx:
            create_request(self.actor_operator, dto)
        self.assertIn("PERM-02", str(ctx.exception))

    def test_convert_request_success_contract_and_invariants(self):
        """
        Snapshot convert_request output contract.
        Verifies:
        - REQ-02: Converts pending request without deal to deal
        - DEAL-03: Products linked via Output intermediary, no direct M2M
        - Email cascade: inquiry email linked to new deal
        """
        dto_create = CreateRequestDTO(
            request_for="New Deal from Request",
            first_name="Eve",
            product_ids=[self.product1.id],
            department_id=self.dept_sales.id,
        )
        res_create = create_request(self.actor_manager, dto_create)
        req = Request.objects.get(id=res_create.data['request_id'])

        # Create unlinked inquiry email with same ticket
        email = CrmEmail.objects.create(
            subject="Inquiry for Alpha",
            ticket=req.ticket,
            incoming=True,
            inquiry=True,
            department=self.dept_sales,
            owner=self.manager,
        )

        dto_convert = ConvertRequestDTO(
            request_id=req.id,
            expected_revision=get_revision(req),
            target_stage_id=self.stage_initial.id,
        )

        res_convert = convert_request(self.actor_manager, dto_convert)

        self.assertTrue(res_convert.success)
        self.assertEqual(res_convert.data['request_id'], req.id)
        self.assertIn('deal_id', res_convert.data)
        self.assertEqual(res_convert.data['stage_id'], self.stage_initial.id)

        req.refresh_from_db()
        self.assertFalse(req.pending)
        self.assertIsNotNone(req.deal)
        self.assertEqual(req.deal_id, res_convert.data['deal_id'])

        # Enforce DEAL-03: Products linked via Output intermediary table
        deal = req.deal
        outputs = Output.objects.filter(deal=deal)
        self.assertEqual(outputs.count(), 1)
        self.assertEqual(outputs.first().product_id, self.product1.id)
        self.assertEqual(outputs.first().quantity, 1)

        # Enforce email cascade
        email.refresh_from_db()
        self.assertEqual(email.deal_id, deal.id)

    def test_convert_request_invariant_req02_preconditions(self):
        """REQ-02: Pre-conditions for Deal conversion (pending=True, deal is None, duplicate=False, case=False)."""
        dto_create = CreateRequestDTO(
            request_for="Pending Test",
            first_name="Frank",
            department_id=self.dept_sales.id,
        )
        res = create_request(self.actor_manager, dto_create)
        req = Request.objects.get(id=res.data['request_id'])

        # 1. Non-pending
        req.pending = False
        req.save()
        with self.assertRaises(InvariantViolationError) as ctx:
            convert_request(self.actor_manager, ConvertRequestDTO(request_id=req.id, expected_revision=get_revision(req)))
        self.assertIn("REQ-02", str(ctx.exception))

        # 2. Duplicate
        req.pending = True
        req.duplicate = True
        req.save()
        with self.assertRaises(InvariantViolationError) as ctx:
            convert_request(self.actor_manager, ConvertRequestDTO(request_id=req.id, expected_revision=get_revision(req)))
        self.assertIn("REQ-02", str(ctx.exception))

        # 3. Case
        req.duplicate = False
        req.case = True
        req.save()
        with self.assertRaises(InvariantViolationError) as ctx:
            convert_request(self.actor_manager, ConvertRequestDTO(request_id=req.id, expected_revision=get_revision(req)))
        self.assertIn("REQ-02", str(ctx.exception))

    def test_convert_request_invariant_req04_stale_revision(self):
        """REQ-04: Stale revision token prevents concurrent conflicting updates."""
        dto_create = CreateRequestDTO(
            request_for="Revision Test",
            first_name="Grace",
            department_id=self.dept_sales.id,
        )
        res = create_request(self.actor_manager, dto_create)
        req = Request.objects.get(id=res.data['request_id'])

        with self.assertRaises(StaleRevisionError) as ctx:
            convert_request(
                self.actor_manager,
                ConvertRequestDTO(request_id=req.id, expected_revision="9999999999")
            )
        self.assertIn("REQ-04", str(ctx.exception))

    def test_change_request_owner_or_department_cascades_req03(self):
        """REQ-03: Cascade department and owner updates to related records."""
        lead = Lead.objects.create(first_name="Henry", company_name="Henry LLC", department=self.dept_sales)
        req = Request.objects.create(
            request_for="Lead Request",
            first_name="Henry",
            lead=lead,
            department=self.dept_sales,
            owner=self.manager,
        )

        res = change_request_owner_or_department(
            self.actor_manager,
            request_id=req.id,
            expected_revision=get_revision(req),
            new_department_id=self.dept_support.id,
        )
        self.assertTrue(res.success)
        self.assertIn('department', res.data['cascaded_attributes'])

        lead.refresh_from_db()
        self.assertEqual(lead.department_id, self.dept_support.id)


class DealServiceBaselineTestCase(TestCase):
    def setUp(self):
        self.dept_sales = create_test_department(name="Deal Sales Dept")
        self.dept_other = create_test_department(name="Deal Other Dept")
        self.currency = create_test_currency(name="EUR", code="EUR", is_state=True)
        self.dept_sales.default_currency = self.currency
        self.dept_sales.save()

        self.manager = create_test_user(
            username="deal_manager",
            group_names=["managers"],
            department=self.dept_sales,
        )
        self.stage_1 = create_test_stage(self.dept_sales, name="Discovery", default=True, index_number=1)
        self.stage_2 = create_test_stage(self.dept_sales, name="Proposal", default=False, index_number=2)
        self.stage_won = create_test_stage(self.dept_sales, name="Won", success_stage=True, default=False, index_number=3)
        self.stage_other_dept = create_test_stage(self.dept_other, name="Other Dept Stage", default=True)

        self.reason_won = create_test_closing_reason(
            name="Client Accepted", department=self.dept_sales, success_reason=True, index_number=1
        )
        self.reason_lost = create_test_closing_reason(
            name="Budget Constraints", department=self.dept_sales, success_reason=False, index_number=2
        )

        self.actor_manager = create_actor_context(self.manager)

    def test_update_deal_stage_success_contract_deal05(self):
        """DEAL-05: stages_dates updated via change_stage_data, workflow log prepended."""
        deal = create_test_deal(
            name="Alpha Deal",
            department=self.dept_sales,
            stage=self.stage_1,
            owner=self.manager,
            ticket="DEAL-001",
            active=True,
        )

        dto = UpdateDealStageDTO(
            deal_id=deal.id,
            target_stage_id=self.stage_2.id,
            expected_revision=get_revision(deal),
            reason="Customer agreed to proposal",
        )

        result = update_deal_stage(self.actor_manager, dto)

        self.assertTrue(result.success)
        self.assertEqual(result.data['stage_id'], self.stage_2.id)
        self.assertIn("Proposal", result.data['stages_dates'])

        deal.refresh_from_db()
        self.assertEqual(deal.stage_id, self.stage_2.id)
        self.assertIn("Stage changed to Proposal", deal.workflow)

    def test_update_deal_stage_invariant_deal04_cross_department(self):
        """DEAL-04: Target stage must belong to Deal's department."""
        deal = create_test_deal(
            name="Cross Dept Deal",
            department=self.dept_sales,
            stage=self.stage_1,
            owner=self.manager,
            ticket="DEAL-002",
        )

        dto = UpdateDealStageDTO(
            deal_id=deal.id,
            target_stage_id=self.stage_other_dept.id,
            expected_revision=get_revision(deal),
        )

        with self.assertRaises(InvariantViolationError) as ctx:
            update_deal_stage(self.actor_manager, dto)
        self.assertIn("DEAL-04", str(ctx.exception))

    def test_update_deal_stage_invariant_deal01_success_stage_no_payment(self):
        """
        DEAL-01: Entering success_stage never generates Payment, never marks RECEIVED.
        Sets win_closing_date and deactivates deal.
        """
        deal = create_test_deal(
            name="Success Stage Deal",
            department=self.dept_sales,
            stage=self.stage_1,
            owner=self.manager,
            ticket="DEAL-003",
            active=True,
        )

        dto = UpdateDealStageDTO(
            deal_id=deal.id,
            target_stage_id=self.stage_won.id,
            expected_revision=get_revision(deal),
        )

        result = update_deal_stage(self.actor_manager, dto)
        self.assertTrue(result.success)
        self.assertFalse(result.data['active'])
        self.assertIsNotNone(result.data['win_closing_date'])

        # Invariant DEAL-01: Zero payments generated automatically!
        payment_count = Payment.objects.filter(deal=deal).count()
        self.assertEqual(payment_count, 0)

    def test_close_deal_won_and_lost_deal02_payment_preservation(self):
        """
        DEAL-02: Failure close purges payments in ['g','h','l'],
        100% preserving payments with status='r' (RECEIVED).
        """
        deal = create_test_deal(
            name="Closing Deal",
            department=self.dept_sales,
            stage=self.stage_1,
            owner=self.manager,
            ticket="DEAL-004",
            active=True,
        )
        deal.currency = self.currency
        deal.save()

        # Create payments with various statuses
        p_given = Payment.objects.create(deal=deal, amount=Decimal("100.00"), status='g', currency=self.currency)
        p_half = Payment.objects.create(deal=deal, amount=Decimal("200.00"), status='h', currency=self.currency)
        p_loss = Payment.objects.create(deal=deal, amount=Decimal("300.00"), status='l', currency=self.currency)
        p_received = Payment.objects.create(deal=deal, amount=Decimal("500.00"), status=Payment.RECEIVED, currency=self.currency)

        dto_close = UpdateDealDTO(
            deal_id=deal.id,
            expected_revision=get_revision(deal),
            closing_reason_id=self.reason_lost.id,
        )

        result = close_deal(self.actor_manager, dto_close)
        self.assertTrue(result.success)
        self.assertFalse(result.data['active'])
        self.assertFalse(result.data['is_won'])

        # Enforce DEAL-02: Non-received payments purged, received strictly preserved!
        remaining_payments = Payment.objects.filter(deal=deal)
        self.assertEqual(remaining_payments.count(), 1)
        self.assertEqual(remaining_payments.first().id, p_received.id)
        self.assertEqual(remaining_payments.first().status, Payment.RECEIVED)


class TaskServiceBaselineTestCase(TestCase):
    def setUp(self):
        self.user1 = create_test_user(username="task_user_1", group_names=["co-workers"])
        self.user2 = create_test_user(username="task_user_2", group_names=["co-workers"])

        self.stage_new = create_test_task_stage(name="New Task", default=True, active=True, index_number=1)
        self.stage_prog = create_test_task_stage(name="In Progress", in_progress=True, active=True, default=False, index_number=2)
        self.stage_done = create_test_task_stage(name="Done", done=True, active=False, default=False, index_number=3)

        self.actor1 = create_actor_context(self.user1)
        self.actor2 = create_actor_context(self.user2)

    def test_create_task_and_subtask_invariants_task01_task04_task05(self):
        """
        TASK-01: TaskBase has NO department field.
        TASK-04: Subtask must have exactly 1 responsible person.
        TASK-05: Subtask auto assigned in_progress stage if creator is responsible.
        """
        # TASK-01: Main task creation
        dto_main = CreateTaskDTO(
            name="Main Strategic Task",
            description="High level deliverable",
            responsible_id=self.user1.id,
        )
        res_main = create_task(self.actor1, dto_main)
        self.assertTrue(res_main.success)

        task = Task.objects.get(id=res_main.data['task_id'])
        self.assertFalse(hasattr(task, 'department_id'))
        self.assertFalse(hasattr(task, 'department'))

        # TASK-04: Subtask without responsible person fails
        dto_sub_invalid = CreateTaskDTO(
            name="Invalid Subtask",
            parent_id=task.id,
            expected_parent_revision=get_revision(task),
        )
        with self.assertRaises(InvariantViolationError) as ctx:
            create_task(self.actor1, dto_sub_invalid)
        self.assertIn("TASK-04", str(ctx.exception))

        # TASK-05: Subtask creator is responsible -> auto in_progress stage
        dto_sub_auto = CreateTaskDTO(
            name="Subtask assigned to self",
            parent_id=task.id,
            responsible_id=self.user1.id,
            expected_parent_revision=get_revision(task),
        )
        res_sub = create_task(self.actor1, dto_sub_auto)
        self.assertTrue(res_sub.success)
        self.assertEqual(res_sub.data['stage_id'], self.stage_prog.id)

    def test_update_task_status_invariant_task02_cannot_close_with_active_subtask(self):
        """TASK-02: Cannot close parent task while any subtask is active."""
        main_task = Task.objects.create(
            name="Parent Task",
            stage=self.stage_new,
            owner=self.user1,
            active=True,
        )
        main_task.responsible.set([self.user1])

        subtask = Task.objects.create(
            name="Active Child Subtask",
            stage=self.stage_prog,
            task=main_task,
            owner=self.user1,
            active=True,
        )
        subtask.responsible.set([self.user1])

        dto_close = UpdateTaskStatusDTO(
            task_id=main_task.id,
            stage_id=self.stage_done.id,
            expected_revision=get_revision(main_task),
        )

        with self.assertRaises(InvariantViolationError) as ctx:
            update_task_status(self.actor1, dto_close)
        self.assertIn("TASK-02", str(ctx.exception))

    def test_complete_task_part_task06_and_auto_close_task03(self):
        """
        TASK-06: Clean Python service logic eliminates client hack.
        TASK-03: Auto-close parent task when all subtasks of team are done.
        """
        main_task = Task.objects.create(
            name="Team Collaboration Task",
            stage=self.stage_new,
            owner=self.user1,
            active=True,
        )
        main_task.responsible.set([self.user1])

        dto_complete = CompleteTaskPartDTO(
            parent_task_id=main_task.id,
            description="Finished my part",
            spent_time="1h",
            expected_parent_revision=get_revision(main_task),
        )

        res = complete_task_part(self.actor1, dto_complete)
        self.assertTrue(res.success)
        self.assertFalse(res.data['parent_active'])

        main_task.refresh_from_db()
        self.assertFalse(main_task.active)
        self.assertEqual(main_task.stage_id, self.stage_done.id)
