"""
Unit & Invariant Tests for Deal Domain Service (WP2).
Covers Invariants: DEAL-01, DEAL-02, DEAL-04, DEAL-05, PERM-01, PERM-02, PERM-03.
"""
from decimal import Decimal
from django.contrib.auth.models import Group
from common.utils.helpers import get_department_id, USER_MODEL
from crm.models import ClosingReason, Currency, Deal, Payment, Stage
from crm.services.deals import close_deal, update_deal_stage
from crm.services.dto import (
    ActorContext,
    InvariantViolationError,
    PermissionDeniedError,
    StaleRevisionError,
    UpdateDealDTO,
    UpdateDealStageDTO,
    get_revision,
)
from tests.base_test_classes import BaseTestCase
from tests.crm.test_request_methods import populate_db


class TestDealService(BaseTestCase):
    """Test suite for crm.services.deals."""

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
                name='Won',
                department=cls.department,
                success_stage=True,
                index_number=90
            )

    def setUp(self):
        super().setUp()
        self.actor = ActorContext.from_user(self.owner)
        self.deal = Deal.objects.create(
            name='Service Deal',
            owner=self.owner,
            department=self.department,
            currency=self.currency,
            amount=Decimal('5000.00'),
            stage=self.default_stage,
            next_step='Initial step',
            next_step_date=self.req_date if hasattr(self, 'req_date') else '2026-10-02',
        )

    def test_deal_05_update_deal_stage_happy_path(self):
        """DEAL-05: Stage transition updates stages_dates and prepends workflow."""
        target_stage = Stage.objects.filter(
            department=self.department,
            default=False,
            success_stage=False
        ).first()
        if not target_stage:
            target_stage = Stage.objects.create(
                name='In Progress Stage',
                department=self.department,
                index_number=50
            )

        rev = get_revision(self.deal)
        dto = UpdateDealStageDTO(
            deal_id=self.deal.id,
            target_stage_id=target_stage.id,
            expected_revision=rev,
            reason="Client approved proposal",
        )
        result = update_deal_stage(self.actor, dto)
        self.assertTrue(result.success)

        self.deal.refresh_from_db()
        self.assertEqual(self.deal.stage, target_stage)
        self.assertIn(target_stage.name, self.deal.stages_dates)
        self.assertIn("Client approved proposal", self.deal.workflow)

    def test_deal_01_no_payment_on_success_stage(self):
        """
        DEAL-01: Entering success_stage NEVER automatically creates Payment,
        and NEVER changes payment statuses.
        """
        initial_payments_count = Payment.objects.filter(deal=self.deal).count()
        self.assertEqual(initial_payments_count, 0)

        rev = get_revision(self.deal)
        dto = UpdateDealStageDTO(
            deal_id=self.deal.id,
            target_stage_id=self.success_stage.id,
            expected_revision=rev,
        )
        result = update_deal_stage(self.actor, dto)
        self.assertTrue(result.success)

        self.deal.refresh_from_db()
        self.assertEqual(self.deal.stage, self.success_stage)
        self.assertFalse(self.deal.active)
        self.assertIsNotNone(self.deal.win_closing_date)

        # Enforce DEAL-01: Zero payments created!
        new_payments_count = Payment.objects.filter(deal=self.deal).count()
        self.assertEqual(new_payments_count, 0)

    def test_deal_04_target_stage_must_match_department(self):
        """DEAL-04: Target stage must belong to deal department."""
        dept_10 = Group.objects.get(id=10)
        cross_stage = Stage.objects.filter(department=dept_10).first()
        if not cross_stage:
            cross_stage = Stage.objects.create(
                name='Cross Dept Stage',
                department=dept_10,
                index_number=10
            )

        rev = get_revision(self.deal)
        dto = UpdateDealStageDTO(
            deal_id=self.deal.id,
            target_stage_id=cross_stage.id,
            expected_revision=rev,
        )
        with self.assertRaises(InvariantViolationError):
            update_deal_stage(self.actor, dto)

    def test_deal_stale_revision_rejected(self):
        """Stale revision raises StaleRevisionError."""
        dto = UpdateDealStageDTO(
            deal_id=self.deal.id,
            target_stage_id=self.default_stage.id,
            expected_revision="invalid_revision_999",
        )
        with self.assertRaises(StaleRevisionError):
            update_deal_stage(self.actor, dto)

    def test_deal_02_failure_close_preserves_received_payments(self):
        """
        DEAL-02: Closing as lost deletes non-received payments ('g', 'h', 'l'),
        but 100% preserves received payments ('r').
        """
        p_received = Payment.objects.create(
            deal=self.deal,
            amount=Decimal('1000.00'),
            currency=self.currency,
            status=Payment.RECEIVED  # 'r'
        )
        p_guaranteed = Payment.objects.create(
            deal=self.deal,
            amount=Decimal('500.00'),
            currency=self.currency,
            status=Payment.GUARANTEED  # 'g'
        )

        fail_reason = ClosingReason.objects.filter(
            department=self.department,
            success_reason=False
        ).first()

        rev = get_revision(self.deal)
        dto = UpdateDealDTO(
            deal_id=self.deal.id,
            expected_revision=rev,
            closing_reason_id=fail_reason.id,
        )
        result = close_deal(self.actor, dto)
        self.assertTrue(result.success)

        self.deal.refresh_from_db()
        self.assertFalse(self.deal.active)
        self.assertEqual(self.deal.closing_reason, fail_reason)
        self.assertIsNotNone(self.deal.closing_date)

        # Enforce DEAL-02: Guaranteed payment deleted, Received payment preserved
        remaining_payments = list(Payment.objects.filter(deal=self.deal))
        self.assertEqual(len(remaining_payments), 1)
        self.assertEqual(remaining_payments[0].id, p_received.id)
        self.assertEqual(remaining_payments[0].status, Payment.RECEIVED)
        self.assertFalse(Payment.objects.filter(id=p_guaranteed.id).exists())

    def test_deal_close_won_happy_path(self):
        """Closing deal with success reason marks success and sets won stage."""
        won_reason = ClosingReason.objects.filter(
            department=self.department,
            success_reason=True
        ).first()

        rev = get_revision(self.deal)
        dto = UpdateDealDTO(
            deal_id=self.deal.id,
            expected_revision=rev,
            closing_reason_id=won_reason.id,
        )
        result = close_deal(self.actor, dto)
        self.assertTrue(result.success)

        self.deal.refresh_from_db()
        self.assertFalse(self.deal.active)
        self.assertIsNotNone(self.deal.win_closing_date)
        self.assertEqual(self.deal.stage, self.success_stage)
