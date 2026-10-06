"""
Phase 10 Baseline Characterisation Tests: Deal Domain Service State.
Captures verbatim Phase 09 behavior of update_deal_stage and close_deal services,
enforcing DEAL-01, DEAL-02, DEAL-04, DEAL-05 before Phase 10 Deal Guidance changes.
"""

from decimal import Decimal
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import TestCase
from django.utils import timezone

from common.models import Department
from crm.adapters import execute_deal_admin_save_model
from crm.models import (
    ClosingReason,
    Company,
    Contact,
    Currency,
    Deal,
    Payment,
    Stage,
)
from crm.services.deals import close_deal, update_deal_stage
from crm.services.dto import (
    ActorContext,
    EntityNotFoundError,
    InvariantViolationError,
    PermissionDeniedError,
    StaleRevisionError,
    UpdateDealDTO,
    UpdateDealStageDTO,
    get_revision,
)

User = get_user_model()


class TestPhase10DealServiceStateBaseline(TestCase):
    """
    Characterisation tests capturing the exact contracts and invariants of Deal domain services.
    """

    def setUp(self):
        super().setUp()
        self.coworkers_group, _ = Group.objects.get_or_create(name="co-workers")
        self.dept_sales = Department.objects.create(name="Sales Dept Baseline P10")
        self.dept_other = Department.objects.create(name="Support Dept Baseline P10")

        self.sales_rep = User.objects.create_user(
            username="rep_p10_baseline",
            email="rep@crm.local",
            password="password123",
            is_staff=True,
        )
        self.sales_rep.groups.add(self.coworkers_group)
        self.sales_rep.groups.add(self.dept_sales)
        self.actor = ActorContext.from_user(self.sales_rep)

        self.other_rep = User.objects.create_user(
            username="other_rep_p10",
            email="other@crm.local",
            password="password123",
            is_staff=True,
        )
        self.other_rep.groups.add(self.coworkers_group)
        self.other_rep.groups.add(self.dept_other)
        self.other_actor = ActorContext.from_user(self.other_rep)

        self.currency = Currency.objects.create(
            name="USD",
            rate_to_state_currency=Decimal("1.0"),
            rate_to_marketing_currency=Decimal("1.0"),
            is_state_currency=True,
            is_marketing_currency=True,
        )

        self.company = Company.objects.create(
            full_name="Global Tech P10",
            owner=self.sales_rep,
            department=self.dept_sales,
        )
        self.contact = Contact.objects.create(
            first_name="Alice",
            last_name="Johnson",
            email="alice@globaltech.local",
            company=self.company,
            owner=self.sales_rep,
            department=self.dept_sales,
        )

        # Department sales stages
        self.stage_lead = Stage.objects.create(
            name="Stage 1 - Lead",
            department=self.dept_sales,
            default=True,
            index_number=10,
        )
        self.stage_negotiation = Stage.objects.create(
            name="Stage 2 - Negotiation",
            department=self.dept_sales,
            default=False,
            index_number=50,
        )
        self.stage_won = Stage.objects.create(
            name="Stage 3 - Won",
            department=self.dept_sales,
            default=False,
            success_stage=True,
            index_number=90,
        )
        self.stage_conditional = Stage.objects.create(
            name="Stage 2.5 - Signed",
            department=self.dept_sales,
            default=False,
            conditional_success_stage=True,
            index_number=75,
        )

        # Department other stage (for cross-department testing)
        self.stage_other_dept = Stage.objects.create(
            name="Other Dept Stage",
            department=self.dept_other,
            default=True,
            index_number=10,
        )

        # Closing reasons
        self.reason_won = ClosingReason.objects.create(
            name="Won Contract Finalized",
            department=self.dept_sales,
            success_reason=True,
            index_number=1,
        )
        self.reason_lost = ClosingReason.objects.create(
            name="Lost Price Objection",
            department=self.dept_sales,
            success_reason=False,
            index_number=2,
        )

        self.deal = Deal.objects.create(
            name="Baseline P10 SaaS Contract",
            owner=self.sales_rep,
            department=self.dept_sales,
            company=self.company,
            contact=self.contact,
            currency=self.currency,
            stage=self.stage_lead,
            amount=Decimal("50000.00"),
            next_step="Send product demo",
            next_step_date=timezone.now().date(),
            active=True,
        )

    # -------------------------------------------------------------------------
    # DEAL-05: Stage Transitions & Workflow Recording
    # -------------------------------------------------------------------------
    def test_deal_05_update_deal_stage_records_stages_dates_and_workflow(self):
        """DEAL-05: Transitioning stage updates stages_dates and prepends to workflow log."""
        rev = get_revision(self.deal)
        dto = UpdateDealStageDTO(
            deal_id=self.deal.id,
            target_stage_id=self.stage_negotiation.id,
            expected_revision=rev,
            reason="Client agreed to demo",
        )

        result = update_deal_stage(self.actor, dto)

        self.assertTrue(result.success)
        self.deal.refresh_from_db()
        self.assertEqual(self.deal.stage_id, self.stage_negotiation.id)
        self.assertIn(self.stage_negotiation.name, self.deal.stages_dates)
        self.assertIn("Stage changed to Stage 2 - Negotiation (Client agreed to demo)", self.deal.workflow)
        self.assertTrue(self.deal.active)
        self.assertIsNone(self.deal.win_closing_date)

    def test_update_deal_stage_same_stage_is_idempotent_noop(self):
        """Transitioning to the current stage skips mutation and returns unchanged revision."""
        rev = get_revision(self.deal)
        dto = UpdateDealStageDTO(
            deal_id=self.deal.id,
            target_stage_id=self.stage_lead.id,
            expected_revision=rev,
        )

        result = update_deal_stage(self.actor, dto)

        self.assertTrue(result.success)
        self.assertEqual(result.message, "Deal stage is already current.")
        self.deal.refresh_from_db()
        self.assertEqual(self.deal.stage_id, self.stage_lead.id)

    # -------------------------------------------------------------------------
    # DEAL-01: Success Stage Enforces No Payment Generation/Mutation
    # -------------------------------------------------------------------------
    def test_deal_01_entering_success_stage_never_creates_or_modifies_payments(self):
        """
        DEAL-01: Entering success_stage sets win_closing_date and deactivates deal,
        but NEVER automatically creates any Payment, and NEVER mutates payment statuses.
        """
        # Pre-create a guaranteed payment to verify it remains untouched
        p_guaranteed = Payment.objects.create(
            deal=self.deal,
            amount=Decimal("25000.00"),
            currency=self.currency,
            status=Payment.GUARANTEED,
        )
        self.assertEqual(Payment.objects.filter(deal=self.deal).count(), 1)

        rev = get_revision(self.deal)
        dto = UpdateDealStageDTO(
            deal_id=self.deal.id,
            target_stage_id=self.stage_won.id,
            expected_revision=rev,
        )

        result = update_deal_stage(self.actor, dto)

        self.assertTrue(result.success)
        self.deal.refresh_from_db()
        self.assertEqual(self.deal.stage_id, self.stage_won.id)
        self.assertFalse(self.deal.active)
        self.assertIsNotNone(self.deal.win_closing_date)

        # Invariant DEAL-01 check: exactly 1 payment remains, status UNCHANGED
        payments = list(Payment.objects.filter(deal=self.deal))
        self.assertEqual(len(payments), 1)
        self.assertEqual(payments[0].id, p_guaranteed.id)
        self.assertEqual(payments[0].status, Payment.GUARANTEED)  # Not mutated to RECEIVED!

    def test_deal_01_entering_conditional_success_stage_sets_win_closing_date(self):
        """Conditional success stage also sets win_closing_date and active=False without payment mutation."""
        rev = get_revision(self.deal)
        dto = UpdateDealStageDTO(
            deal_id=self.deal.id,
            target_stage_id=self.stage_conditional.id,
            expected_revision=rev,
        )

        result = update_deal_stage(self.actor, dto)

        self.assertTrue(result.success)
        self.deal.refresh_from_db()
        self.assertEqual(self.deal.stage_id, self.stage_conditional.id)
        self.assertFalse(self.deal.active)
        self.assertIsNotNone(self.deal.win_closing_date)
        self.assertEqual(Payment.objects.filter(deal=self.deal).count(), 0)

    # -------------------------------------------------------------------------
    # DEAL-04: Cross-Department Boundary Guard
    # -------------------------------------------------------------------------
    def test_deal_04_target_stage_cross_department_raises_invariant_violation(self):
        """DEAL-04: Target stage must belong to Deal's department; otherwise raises InvariantViolationError."""
        rev = get_revision(self.deal)
        dto = UpdateDealStageDTO(
            deal_id=self.deal.id,
            target_stage_id=self.stage_other_dept.id,
            expected_revision=rev,
        )

        with self.assertRaises(InvariantViolationError) as ctx:
            update_deal_stage(self.actor, dto)

        self.assertIn("DEAL-04", str(ctx.exception))
        self.assertIn("does not belong to Deal department", str(ctx.exception))

    # -------------------------------------------------------------------------
    # DEAL-02: Deal Closing & Payment Cleanup
    # -------------------------------------------------------------------------
    def test_deal_02_failure_close_purges_unreceived_payments_and_preserves_received(self):
        """
        DEAL-02: Closing deal as lost deletes unreceived payments (g, h, l)
        while 100% preserving payments with status='r' (RECEIVED).
        """
        p_received = Payment.objects.create(
            deal=self.deal,
            amount=Decimal("10000.00"),
            currency=self.currency,
            status=Payment.RECEIVED,
        )
        p_guaranteed = Payment.objects.create(
            deal=self.deal,
            amount=Decimal("15000.00"),
            currency=self.currency,
            status=Payment.GUARANTEED,
        )
        p_high_prob = Payment.objects.create(
            deal=self.deal,
            amount=Decimal("20000.00"),
            currency=self.currency,
            status=Payment.HIGH_PROBABILITY,
        )
        p_low_prob = Payment.objects.create(
            deal=self.deal,
            amount=Decimal("5000.00"),
            currency=self.currency,
            status=Payment.LOW_PROBABILITY,
        )

        rev = get_revision(self.deal)
        dto = UpdateDealDTO(
            deal_id=self.deal.id,
            expected_revision=rev,
            closing_reason_id=self.reason_lost.id,
        )

        result = close_deal(self.actor, dto)

        self.assertTrue(result.success)
        self.deal.refresh_from_db()
        self.assertFalse(self.deal.active)
        self.assertEqual(self.deal.closing_reason_id, self.reason_lost.id)
        self.assertIsNotNone(self.deal.closing_date)
        self.assertIn("Deal closed as lost", self.deal.workflow)

        # Invariant DEAL-02 verification:
        remaining_payments = list(Payment.objects.filter(deal=self.deal))
        self.assertEqual(len(remaining_payments), 1)
        self.assertEqual(remaining_payments[0].id, p_received.id)
        self.assertEqual(remaining_payments[0].status, Payment.RECEIVED)

        # Unreceived payments purged
        self.assertFalse(Payment.objects.filter(id__in=[p_guaranteed.id, p_high_prob.id, p_low_prob.id]).exists())

    def test_close_deal_as_won_sets_win_closing_date_and_transitions_stage(self):
        """Closing deal as won sets closing_reason, transitions to success stage, and preserves all payments."""
        p_guaranteed = Payment.objects.create(
            deal=self.deal,
            amount=Decimal("50000.00"),
            currency=self.currency,
            status=Payment.GUARANTEED,
        )

        rev = get_revision(self.deal)
        dto = UpdateDealDTO(
            deal_id=self.deal.id,
            expected_revision=rev,
            closing_reason_id=self.reason_won.id,
        )

        result = close_deal(self.actor, dto)

        self.assertTrue(result.success)
        self.deal.refresh_from_db()
        self.assertFalse(self.deal.active)
        self.assertEqual(self.deal.stage_id, self.stage_won.id)
        self.assertIsNotNone(self.deal.win_closing_date)
        self.assertIsNotNone(self.deal.closing_date)
        self.assertIn("Deal closed as won", self.deal.workflow)

        # Payments preserved
        self.assertTrue(Payment.objects.filter(id=p_guaranteed.id).exists())

    def test_close_deal_deactivate_without_reason_marks_inactive(self):
        """Deactivating deal directly sets active=False and closes without mutating payments."""
        rev = get_revision(self.deal)
        dto = UpdateDealDTO(
            deal_id=self.deal.id,
            expected_revision=rev,
            active=False,
        )

        result = close_deal(self.actor, dto)

        self.assertTrue(result.success)
        self.deal.refresh_from_db()
        self.assertFalse(self.deal.active)
        self.assertIsNotNone(self.deal.closing_date)
        self.assertIn("Deal deactivated.", self.deal.workflow)

    # -------------------------------------------------------------------------
    # Concurrency & Permissions Guards
    # -------------------------------------------------------------------------
    def test_deal_stale_revision_guard_on_stage_update_and_close(self):
        """Stale revision raises StaleRevisionError on both update_deal_stage and close_deal."""
        dto_stage = UpdateDealStageDTO(
            deal_id=self.deal.id,
            target_stage_id=self.stage_negotiation.id,
            expected_revision="stale_rev_999",
        )
        with self.assertRaises(StaleRevisionError):
            update_deal_stage(self.actor, dto_stage)

        dto_close = UpdateDealDTO(
            deal_id=self.deal.id,
            expected_revision="stale_rev_999",
            closing_reason_id=self.reason_won.id,
        )
        with self.assertRaises(StaleRevisionError):
            close_deal(self.actor, dto_close)

    def test_deal_actor_permission_denied_for_unauthorized_user(self):
        """Actor lacking permission to modify deal raises PermissionDeniedError."""
        rev = get_revision(self.deal)
        dto = UpdateDealStageDTO(
            deal_id=self.deal.id,
            target_stage_id=self.stage_negotiation.id,
            expected_revision=rev,
        )
        with self.assertRaises(PermissionDeniedError):
            update_deal_stage(self.other_actor, dto)

    def test_deal_entity_not_found_for_missing_ids(self):
        """Non-existent deal or stage raises EntityNotFoundError."""
        dto_bad_deal = UpdateDealStageDTO(
            deal_id=999999,
            target_stage_id=self.stage_negotiation.id,
            expected_revision="rev_placeholder",
        )
        with self.assertRaises(EntityNotFoundError):
            update_deal_stage(self.actor, dto_bad_deal)

        dto_bad_stage = UpdateDealStageDTO(
            deal_id=self.deal.id,
            target_stage_id=999999,
            expected_revision=get_revision(self.deal),
        )
        with self.assertRaises(EntityNotFoundError):
            update_deal_stage(self.actor, dto_bad_stage)

    # -------------------------------------------------------------------------
    # DealAdmin Adapter Delegation
    # -------------------------------------------------------------------------
    def test_deal_admin_adapter_save_model_delegates_to_domain_services(self):
        """
        DealAdmin save_model hook (execute_deal_admin_save_model) delegates stage
        and closing changes to update_deal_stage and close_deal.
        """
        from unittest.mock import MagicMock
        from django.contrib.admin.sites import AdminSite
        from crm.site.dealadmin import DealAdmin

        admin_site = AdminSite()
        model_admin = DealAdmin(Deal, admin_site)

        # Setup mock request
        mock_request = MagicMock()
        mock_request.user = self.sales_rep

        # Simulate form changing stage
        mock_form = MagicMock()
        mock_form.changed_data = ['stage']
        mock_form.instance = self.deal

        # Change stage on in-memory object
        self.deal.stage = self.stage_negotiation
        self.deal.stage_id = self.stage_negotiation.id

        result = execute_deal_admin_save_model(
            model_admin=model_admin,
            request=mock_request,
            obj=self.deal,
            form=mock_form,
            change=True,
        )

        self.assertTrue(result)
        self.deal.refresh_from_db()
        self.assertEqual(self.deal.stage_id, self.stage_negotiation.id)
        self.assertIn(self.stage_negotiation.name, self.deal.stages_dates)
