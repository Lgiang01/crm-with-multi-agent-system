"""
Phase 10 Baseline Characterisation Tests: Payment Independence State.
Captures the Phase 09 contract where Deal win_closing_date is strictly independent
of Payment received status (win_closing_date != payment received).
Enforces Invariants DEAL-01, DEAL-02, and Payment lifecycle boundaries before Phase 10.
"""

from datetime import date
from decimal import Decimal
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import TestCase
from django.utils import timezone

from common.models import Department
from crm.models import (
    ClosingReason,
    Company,
    Contact,
    Currency,
    Deal,
    Payment,
    Rate,
    Stage,
)
from crm.services.deals import close_deal, update_deal_stage
from crm.services.dto import (
    ActorContext,
    UpdateDealDTO,
    UpdateDealStageDTO,
    get_revision,
)

User = get_user_model()


class TestPhase10PaymentStateBaseline(TestCase):
    """
    Characterisation tests verifying Payment model schema and the strict independence
    between Deal win closing and Payment receipt.
    """

    def setUp(self):
        super().setUp()
        self.coworkers_group, _ = Group.objects.get_or_create(name="co-workers")
        self.dept_sales = Department.objects.create(name="Sales Dept Payment Baseline P10")

        self.sales_rep = User.objects.create_user(
            username="rep_p10_pay",
            email="rep_pay@crm.local",
            password="password123",
            is_staff=True,
        )
        self.sales_rep.groups.add(self.coworkers_group)
        self.sales_rep.groups.add(self.dept_sales)
        self.actor = ActorContext.from_user(self.sales_rep)

        self.currency = Currency.objects.create(
            name="USD",
            rate_to_state_currency=Decimal("1.0"),
            rate_to_marketing_currency=Decimal("1.0"),
            is_state_currency=True,
            is_marketing_currency=True,
        )

        self.company = Company.objects.create(
            full_name="Payment Test Enterprise P10",
            owner=self.sales_rep,
            department=self.dept_sales,
        )
        self.contact = Contact.objects.create(
            first_name="Charles",
            last_name="Payne",
            email="charles@paytest.local",
            company=self.company,
            owner=self.sales_rep,
            department=self.dept_sales,
        )

        self.stage_initial = Stage.objects.create(
            name="Stage 1 - Discovery",
            department=self.dept_sales,
            default=True,
            index_number=10,
        )
        self.stage_won = Stage.objects.create(
            name="Stage 4 - Closed Won",
            department=self.dept_sales,
            default=False,
            success_stage=True,
            index_number=90,
        )

        self.reason_won = ClosingReason.objects.create(
            name="Contract Signed Won",
            department=self.dept_sales,
            success_reason=True,
            index_number=1,
        )
        self.reason_lost = ClosingReason.objects.create(
            name="Budget Cancelled Lost",
            department=self.dept_sales,
            success_reason=False,
            index_number=2,
        )

        self.deal = Deal.objects.create(
            name="Enterprise Multi-Payment Contract",
            owner=self.sales_rep,
            department=self.dept_sales,
            company=self.company,
            contact=self.contact,
            currency=self.currency,
            stage=self.stage_initial,
            amount=Decimal("100000.00"),
            next_step="Invoice issuance",
            next_step_date=timezone.now().date(),
            active=True,
        )

    # -------------------------------------------------------------------------
    # Schema Snapshot: Payment Model Fields & Status Choices
    # -------------------------------------------------------------------------
    def test_payment_model_schema_and_choices(self):
        """Verify Payment model field inventory and status choices in Phase 09."""
        field_names = {f.name for f in Payment._meta.get_fields()}
        expected_fields = {
            "id",
            "deal",
            "amount",
            "currency",
            "payment_date",
            "status",
            "contract_number",
            "invoice_number",
            "order_number",
            "through_representation",
        }
        for field in expected_fields:
            self.assertIn(field, field_names, f"Payment model missing expected field: {field}")

        # Choices mapping
        self.assertEqual(Payment.RECEIVED, "r")
        self.assertEqual(Payment.GUARANTEED, "g")
        self.assertEqual(Payment.HIGH_PROBABILITY, "h")
        self.assertEqual(Payment.LOW_PROBABILITY, "l")

        status_values = {choice[0] for choice in Payment.STATUS_CHOICES}
        self.assertEqual(status_values, {"r", "g", "h", "l"})

    # -------------------------------------------------------------------------
    # Invariant: win_closing_date != payment received
    # -------------------------------------------------------------------------
    def test_deal_won_without_payments_leaves_zero_payments(self):
        """
        A Deal can be closed as Won (win_closing_date set) with 0 payments.
        Domain service NEVER auto-generates payments on won transition.
        """
        self.assertEqual(Payment.objects.filter(deal=self.deal).count(), 0)

        rev = get_revision(self.deal)
        dto = UpdateDealStageDTO(
            deal_id=self.deal.id,
            target_stage_id=self.stage_won.id,
            expected_revision=rev,
        )
        result = update_deal_stage(self.actor, dto)

        self.assertTrue(result.success)
        self.deal.refresh_from_db()

        # Deal is won and inactive
        self.assertIsNotNone(self.deal.win_closing_date)
        self.assertFalse(self.deal.active)
        self.assertEqual(self.deal.stage_id, self.stage_won.id)

        # Invariant: exactly 0 payments exist; win != payment
        self.assertEqual(Payment.objects.filter(deal=self.deal).count(), 0)

    def test_deal_won_preserves_unreceived_payment_statuses(self):
        """
        When Deal transitions to success stage or is closed won, existing payments
        retain their existing statuses (e.g., GUARANTEED, HIGH_PROBABILITY).
        No automatic promotion to RECEIVED occurs.
        """
        p_guaranteed = Payment.objects.create(
            deal=self.deal,
            amount=Decimal("40000.00"),
            currency=self.currency,
            status=Payment.GUARANTEED,
        )
        p_high_prob = Payment.objects.create(
            deal=self.deal,
            amount=Decimal("60000.00"),
            currency=self.currency,
            status=Payment.HIGH_PROBABILITY,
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

        # Deal is closed won
        self.assertIsNotNone(self.deal.win_closing_date)
        self.assertEqual(self.deal.stage_id, self.stage_won.id)

        # Invariant: Payment statuses remain untouched
        p_guaranteed.refresh_from_db()
        p_high_prob.refresh_from_db()
        self.assertEqual(p_guaranteed.status, Payment.GUARANTEED)
        self.assertEqual(p_high_prob.status, Payment.HIGH_PROBABILITY)
        self.assertEqual(Payment.objects.filter(deal=self.deal, status=Payment.RECEIVED).count(), 0)

    def test_received_payment_on_active_deal_does_not_mutate_deal_win_state(self):
        """
        Receiving a payment (advance payment) on an active Deal does NOT mutate
        deal.win_closing_date, deal.stage, or deal.active.
        """
        initial_stage_id = self.deal.stage_id
        self.assertIsNone(self.deal.win_closing_date)
        self.assertTrue(self.deal.active)

        # Sales records an advance payment as RECEIVED
        p_received = Payment.objects.create(
            deal=self.deal,
            amount=Decimal("20000.00"),
            currency=self.currency,
            status=Payment.RECEIVED,
        )

        self.deal.refresh_from_db()

        # Invariant: Deal remains active in initial stage with win_closing_date=None
        self.assertTrue(self.deal.active)
        self.assertEqual(self.deal.stage_id, initial_stage_id)
        self.assertIsNone(self.deal.win_closing_date)
        self.assertIsNone(self.deal.closing_date)

    def test_payment_received_creates_rate_record_independently(self):
        """
        Payment.save() creates Rate record when status=RECEIVED if not present,
        without altering any Deal attributes.
        """
        payment_date = date(2026, 10, 15)
        # Verify no Rate exists for this date + currency
        Rate.objects.filter(currency=self.currency, payment_date=payment_date).delete()

        p = Payment.objects.create(
            deal=self.deal,
            amount=Decimal("15000.00"),
            currency=self.currency,
            status=Payment.RECEIVED,
            payment_date=payment_date,
        )

        # Rate auto-generated by Payment.save()
        rate = Rate.objects.filter(currency=self.currency, payment_date=payment_date).first()
        self.assertIsNotNone(rate)
        self.assertEqual(rate.rate_to_state_currency, Decimal("1.0"))

        # Deal state intact
        self.deal.refresh_from_db()
        self.assertIsNone(self.deal.win_closing_date)

    def test_deal_02_lost_close_preserves_received_payment_amount_and_integrity(self):
        """
        DEAL-02: Deal closed as lost deletes non-received payments ('g', 'h', 'l')
        while preserving RECEIVED ('r') payments exactly intact.
        """
        p_received = Payment.objects.create(
            deal=self.deal,
            amount=Decimal("25000.00"),
            currency=self.currency,
            status=Payment.RECEIVED,
            contract_number="CTR-P10-001",
        )
        p_guaranteed = Payment.objects.create(
            deal=self.deal,
            amount=Decimal("75000.00"),
            currency=self.currency,
            status=Payment.GUARANTEED,
            contract_number="CTR-P10-002",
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
        self.assertIsNone(self.deal.win_closing_date)
        self.assertIsNotNone(self.deal.closing_date)

        # Guaranteed payment deleted
        self.assertFalse(Payment.objects.filter(id=p_guaranteed.id).exists())

        # Received payment preserved with 100% integrity
        p_remaining = Payment.objects.get(id=p_received.id)
        self.assertEqual(p_remaining.status, Payment.RECEIVED)
        self.assertEqual(p_remaining.amount, Decimal("25000.00"))
        self.assertEqual(p_remaining.contract_number, "CTR-P10-001")
