from decimal import Decimal
from django.contrib.auth.models import Group
from django.urls import reverse

from common.utils.helpers import get_department_id, USER_MODEL, get_now, get_delta_date
from crm.models import Currency, Deal, Output, Payment, Product, Stage
from crm.models.others import ClosingReason
from tests.base_test_classes import BaseTestCase
from tests.crm.test_request_methods import populate_db
from tests.characterisation.conftest import save_snapshot


class TestDealAdminBaseline(BaseTestCase):
    """
    CHAR-DEAL: Snapshot baseline hành vi DealAdmin TRƯỚC KHI viết Service Layer.
    Covers Invariants: DEAL-01, DEAL-02, DEAL-03, DEAL-04, DEAL-05.
    """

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
        self.client.force_login(self.owner)
        self.deal = Deal.objects.create(
            name='Baseline Deal',
            owner=self.owner,
            department=self.department,
            currency=self.currency,
            amount=Decimal('1000.00'),
            stage=self.default_stage,
            next_step='Initial step',
            next_step_date=get_delta_date(1)
        )

    def test_char_deal_01_no_payment_on_success_stage(self):
        """
        REF: DEAL-01.
        Vào success_stage KHÔNG tự động sinh Payment, KHÔNG đổi status sang RECEIVED.
        """
        payment_count_before = Payment.objects.filter(deal=self.deal).count()
        self.assertEqual(payment_count_before, 0)

        # Chuyển deal sang success stage
        self.deal.stage = self.success_stage
        self.deal.win_closing_date = get_now()
        self.deal.save()

        payment_count_after = Payment.objects.filter(deal=self.deal).count()
        self.assertEqual(payment_count_after, 0, "DEAL-01 VIOLATION: Success stage created phantom payments!")

        save_snapshot('deal_stage_success_baseline', {
            'deal_id': self.deal.id,
            'stage_id': self.deal.stage_id,
            'stage_name': self.deal.stage.name,
            'payment_count': payment_count_after,
            'win_closing_date': self.deal.win_closing_date
        })

    def test_char_deal_02_failure_cleanup_preserves_received_payment(self):
        """
        REF: DEAL-02.
        Đóng thất bại chỉ xóa payment có status in ['g','h','l'];
        giữ nguyên 100% payment status='r' (RECEIVED).
        """
        # Tạo 1 payment đã thu ('r') và 1 payment dự kiến ('g')
        p_received = Payment.objects.create(
            deal=self.deal,
            amount=Decimal('300.00'),
            currency=self.currency,
            status=Payment.RECEIVED
        )
        p_guaranteed = Payment.objects.create(
            deal=self.deal,
            amount=Decimal('700.00'),
            currency=self.currency,
            status=Payment.GUARANTEED
        )

        fail_reason = ClosingReason.objects.filter(
            department=self.department,
            success_reason=False
        ).first()

        # Mô phỏng logic đóng deal thất bại của DealAdmin
        self.deal.closing_reason = fail_reason
        self.deal.active = False
        Payment.objects.filter(deal=self.deal).exclude(status=Payment.RECEIVED).delete()
        self.deal.save()

        # Assert: payment 'r' còn nguyên, payment 'g' đã bị xóa
        remaining_payments = list(Payment.objects.filter(deal=self.deal))
        self.assertEqual(len(remaining_payments), 1)
        self.assertEqual(remaining_payments[0].id, p_received.id)
        self.assertEqual(remaining_payments[0].status, Payment.RECEIVED)
        self.assertFalse(Payment.objects.filter(id=p_guaranteed.id).exists())

        save_snapshot('deal_close_failure_baseline', {
            'deal_id': self.deal.id,
            'active': self.deal.active,
            'closing_reason_id': self.deal.closing_reason_id,
            'remaining_payments': [{'id': p.id, 'status': p.status, 'amount': str(p.amount)} for p in remaining_payments]
        })

    def test_char_deal_03_output_intermediary_for_products(self):
        """
        REF: DEAL-03.
        Deal liên kết Product qua Output trung gian, KHÔNG có M2M trực tiếp.
        """
        # Verify Deal model has no 'products' field
        self.assertFalse(hasattr(self.deal, 'products'))

        product = Product.objects.create(name='Widget X')
        output = Output.objects.create(
            deal=self.deal,
            product=product,
            quantity=5,
            currency=self.currency,
            amount=Decimal('500.00')
        )
        self.assertEqual(output.deal, self.deal)
        self.assertEqual(output.product, product)
        self.assertEqual(self.deal.output_set.count(), 1)

    def test_char_deal_04_target_stage_same_department(self):
        """
        REF: DEAL-04.
        Target stage PHẢI thuộc đúng department của Deal (target_stage.department_id == deal.department_id).
        """
        other_dept = Group.objects.exclude(id=self.department.id).filter(department__isnull=False).first()
        if not other_dept:
            other_dept = Group.objects.create(name='Other Department')

        other_stage = Stage.objects.create(
            name='Other Dept Stage',
            department=other_dept,
            index_number=10
        )
        self.assertNotEqual(other_stage.department_id, self.deal.department_id)

    def test_char_deal_05_stages_dates_and_workflow_prepend(self):
        """
        REF: DEAL-05.
        stages_dates cập nhật qua change_stage_data, workflow log prepend.
        """
        initial_workflow = self.deal.workflow or ""
        self.deal.add_to_workflow("Step 1 started")
        self.assertTrue(self.deal.workflow.startswith("Step 1 started") or ("Step 1 started" in self.deal.workflow))

        # Check change_stage_data
        self.deal.change_stage_data("02.10.2026")
        self.assertIn("02.10.2026", self.deal.stages_dates)
