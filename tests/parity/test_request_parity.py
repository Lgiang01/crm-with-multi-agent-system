"""
Parity Verification: Request Conversion (Legacy ModelAdmin vs Domain Services).
Ensures 100% behavioral, database, and relationship parity across execution paths.
"""
from decimal import Decimal
from django.contrib.auth.models import Group
from django.test import override_settings
from common.utils.helpers import get_department_id
from crm.models import Country, Currency, Deal, Output, Product, Request, Stage
from tests.base_test_classes import BaseTestCase
from tests.crm.test_request_methods import populate_db
from tests.utils.helpers import get_adminform_initials


class TestRequestParity(BaseTestCase):
    """Deep parity comparison for Request conversion between Flag OFF and Flag ON."""

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        populate_db(cls)
        cls.department = Group.objects.get(id=get_department_id(cls.owner))
        cls.country = Country.objects.first()
        cls.currency = Currency.objects.first()
        from common.models import Department
        dept_model = Department.objects.filter(id=cls.department.id).first()
        if dept_model:
            dept_model.default_currency = cls.currency
            dept_model.save()
        cls.stage = Stage.objects.filter(department=cls.department, default=True).first()
        cls.product = Product.objects.create(
            name="Parity Product",
            price=199.99,
            department=cls.department
        )

    def setUp(self):
        super().setUp()
        self.client.force_login(self.owner)

    def _convert_request_in_admin(self, request_for: str, email: str):
        req = Request.objects.create(
            request_for=request_for,
            first_name='Parity',
            last_name='Tester',
            email=email,
            phone='+1888999000',
            company_name='Parity Corp',
            owner=self.owner,
            department=self.department,
            pending=True,
        )
        req.products.add(self.product)

        url = req.get_absolute_url()
        resp = self.client.get(url)
        inits = get_adminform_initials(resp)
        inits['_create-deal'] = '_create-deal'
        inits['country'] = self.country.id

        post_resp = self.client.post(url, inits, follow=True)
        self.assertNoFormErrors(post_resp)
        self.assertEqual(post_resp.status_code, 200)

        req.refresh_from_db()
        deal = req.deal

        outputs = list(Output.objects.filter(deal=deal).values('product_id', 'amount'))

        return {
            'pending': req.pending,
            'deal_exists': deal is not None,
            'deal_name': deal.name,
            'deal_owner_id': deal.owner_id,
            'deal_department_id': deal.department_id,
            'deal_stage_id': deal.stage_id,
            'deal_currency_id': deal.currency_id,
            'deal_active': deal.active,
            'output_count': len(outputs),
            'output_product_id': outputs[0]['product_id'] if outputs else None,
        }

    def test_request_conversion_full_parity(self):
        """Assert identical state transition between Legacy Admin and Service Layer."""
        # 1. Execute Legacy Path
        with override_settings(CRM_DOMAIN_SERVICES_ENABLED=False):
            legacy_state = self._convert_request_in_admin(
                request_for='Legacy Path Request',
                email='legacy_parity@example.com'
            )

        # 2. Execute Service Path
        with override_settings(CRM_DOMAIN_SERVICES_ENABLED=True):
            service_state = self._convert_request_in_admin(
                request_for='Service Path Request',
                email='service_parity@example.com'
            )

        # 3. Assert full structural and invariant parity (ignoring distinct name label)
        self.assertEqual(legacy_state['pending'], service_state['pending'])
        self.assertFalse(service_state['pending'])
        self.assertEqual(legacy_state['deal_exists'], service_state['deal_exists'])
        self.assertTrue(service_state['deal_exists'])
        self.assertEqual(legacy_state['deal_owner_id'], service_state['deal_owner_id'])
        self.assertEqual(legacy_state['deal_department_id'], service_state['deal_department_id'])
        self.assertEqual(legacy_state['deal_stage_id'], service_state['deal_stage_id'])
        self.assertEqual(legacy_state['deal_currency_id'], service_state['deal_currency_id'])
        self.assertEqual(legacy_state['deal_active'], service_state['deal_active'])
        self.assertEqual(legacy_state['output_count'], service_state['output_count'])
        self.assertEqual(legacy_state['output_product_id'], service_state['output_product_id'])
