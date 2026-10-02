"""
Parity Verification: Deal Lifecycle (Legacy DealAdmin vs Domain Services).
Ensures 100% behavioral parity for Deal stage transition and failure closing.
"""
from decimal import Decimal
import uuid
from django.contrib.auth.models import Group
from django.test import override_settings
from common.utils.helpers import get_department_id
from crm.models import ClosingReason, Country, Currency, Deal, Output, Payment, Product, Request, Stage
from tests.base_test_classes import BaseTestCase
from tests.crm.test_request_methods import populate_db
from tests.utils.helpers import get_adminform_initials


class TestDealParity(BaseTestCase):
    """Deep parity comparison for Deal lifecycle between Flag OFF and Flag ON."""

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
                name='Won Stage',
                department=cls.department,
                success_stage=True,
                index_number=95
            )
        cls.fail_reason = ClosingReason.objects.filter(
            department=cls.department,
            success_reason=False
        ).first()

    def setUp(self):
        super().setUp()
        self.client.force_login(self.owner)

    def _create_deal(self, name: str) -> Deal:
        req = Request.objects.create(
            request_for=f'Request for {name}',
            first_name='Parity',
            last_name='DealReq',
            owner=self.owner,
            department=self.department,
            pending=False,
        )
        return Deal.objects.create(
            name=name,
            request=req,
            owner=self.owner,
            department=self.department,
            currency=self.currency,
            stage=self.default_stage,
            next_step='Initial step',
            next_step_date='2026-10-02',
            ticket=f'DEAL-{uuid.uuid4().hex[:8]}',
        )

    def _execute_stage_update_in_admin(self, deal: Deal, target_stage: Stage):
        url = deal.get_absolute_url()
        resp = self.client.get(url)
        inits = get_adminform_initials(resp)
        inits['stage'] = target_stage.id

        post_resp = self.client.post(url, inits, follow=True)
        self.assertNoFormErrors(post_resp)
        self.assertEqual(post_resp.status_code, 200)

        deal.refresh_from_db()
        return {
            'stage_id': deal.stage_id,
            'is_success_stage': deal.stage.success_stage,
            'has_win_closing_date': deal.win_closing_date is not None,
            'payments_count': Payment.objects.filter(deal=deal).count(),
        }

    def _execute_failure_close_in_admin(self, deal: Deal):
        # Create 1 received payment ('r') and 1 guaranteed payment ('g')
        p_recv = Payment.objects.create(
            deal=deal,
            amount=Decimal('400.00'),
            currency=self.currency,
            status=Payment.RECEIVED,
        )
        p_guar = Payment.objects.create(
            deal=deal,
            amount=Decimal('600.00'),
            currency=self.currency,
            status=Payment.GUARANTEED,
        )

        url = deal.get_absolute_url()
        resp = self.client.get(url)
        inits = get_adminform_initials(resp)
        inits['closing_reason'] = self.fail_reason.id

        post_resp = self.client.post(url, inits, follow=True)
        self.assertNoFormErrors(post_resp)
        self.assertEqual(post_resp.status_code, 200)

        deal.refresh_from_db()
        remaining_payments = list(Payment.objects.filter(deal=deal).values('id', 'status', 'amount'))

        return {
            'active': deal.active,
            'closing_reason_id': deal.closing_reason_id,
            'remaining_count': len(remaining_payments),
            'received_intact': any(p['id'] == p_recv.id and p['status'] == Payment.RECEIVED for p in remaining_payments),
            'guaranteed_purged': not any(p['id'] == p_guar.id for p in remaining_payments),
        }

    def test_deal_stage_success_parity(self):
        """DEAL-01 Parity: Moving to success_stage behaves identically in Legacy vs Service."""
        deal_legacy = self._create_deal('Legacy Stage Deal')
        deal_service = self._create_deal('Service Stage Deal')

        with override_settings(CRM_DOMAIN_SERVICES_ENABLED=False):
            legacy_res = self._execute_stage_update_in_admin(deal_legacy, self.success_stage)

        with override_settings(CRM_DOMAIN_SERVICES_ENABLED=True):
            service_res = self._execute_stage_update_in_admin(deal_service, self.success_stage)

        self.assertEqual(legacy_res['stage_id'], service_res['stage_id'])
        self.assertTrue(service_res['is_success_stage'])
        self.assertEqual(legacy_res['has_win_closing_date'], service_res['has_win_closing_date'])
        self.assertTrue(service_res['has_win_closing_date'])
        # Invariant DEAL-01: Never auto create payments on success_stage
        self.assertEqual(legacy_res['payments_count'], 0)
        self.assertEqual(service_res['payments_count'], 0)

    def test_deal_failure_close_parity(self):
        """DEAL-02 Parity: Failure close preserves status='r' payments identically in Legacy vs Service."""
        deal_legacy = self._create_deal('Legacy Close Deal')
        deal_service = self._create_deal('Service Close Deal')

        with override_settings(CRM_DOMAIN_SERVICES_ENABLED=False):
            legacy_res = self._execute_failure_close_in_admin(deal_legacy)

        with override_settings(CRM_DOMAIN_SERVICES_ENABLED=True):
            service_res = self._execute_failure_close_in_admin(deal_service)

        self.assertEqual(legacy_res['active'], service_res['active'])
        self.assertFalse(service_res['active'])
        self.assertEqual(legacy_res['closing_reason_id'], service_res['closing_reason_id'])
        self.assertEqual(legacy_res['remaining_count'], service_res['remaining_count'])
        self.assertEqual(service_res['remaining_count'], 1)
        self.assertTrue(legacy_res['received_intact'])
        self.assertTrue(service_res['received_intact'])
        self.assertTrue(legacy_res['guaranteed_purged'])
        self.assertTrue(service_res['guaranteed_purged'])
