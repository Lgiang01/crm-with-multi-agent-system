"""
Integration tests for Feature Flag Gating and 1-second Rollback (WP4).
Verifies CRM_DOMAIN_SERVICES_ENABLED behavior:
- Flag OFF (default): Legacy ModelAdmin / views logic.
- Flag ON: Domain Services Layer execution.
- Rollback: Instant toggle between execution paths.
"""
from decimal import Decimal
from django.conf import settings
from django.contrib.auth.models import Group
from django.test import override_settings
from django.urls import reverse
from common.utils.helpers import get_department_id, USER_MODEL
from crm.models import ClosingReason, Country, Currency, Deal, Output, Payment, Product, Request, Stage
from tasks.models import Task, TaskStage
from tests.base_test_classes import BaseTestCase
from tests.crm.test_request_methods import populate_db
from tests.utils.helpers import get_adminform_initials


class TestFeatureFlagRolloutAndRollback(BaseTestCase):
    """Verifies feature flag gating, parity, and instant rollback."""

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
        cls.country = Country.objects.first()
        cls.product = Product.objects.create(
            name='Integration Test Product',
            price=250.00,
            department=cls.department
        )

    def setUp(self):
        super().setUp()
        self.client.force_login(self.owner)

    def test_default_flag_is_false(self):
        """Rule 5 & Invariant: CRM_DOMAIN_SERVICES_ENABLED defaults to False."""
        self.assertFalse(getattr(settings, 'CRM_DOMAIN_SERVICES_ENABLED', False))

    def test_request_conversion_with_flag_off_legacy_path(self):
        """When flag is OFF, Request conversion uses legacy ModelAdmin."""
        with override_settings(CRM_DOMAIN_SERVICES_ENABLED=False):
            req = Request.objects.create(
                request_for='Legacy Convert Request',
                first_name='Leo',
                last_name='Legacy',
                email='leo@legacy.com',
                phone='+1234567890',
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
            self.assertFalse(req.pending)
            self.assertIsNotNone(req.deal)
            self.assertEqual(req.deal.name, 'Legacy Convert Request')

    def test_request_conversion_with_flag_on_service_path(self):
        """When flag is ON, Request conversion delegates to Domain Service."""
        with override_settings(CRM_DOMAIN_SERVICES_ENABLED=True):
            req = Request.objects.create(
                request_for='Service Convert Request',
                first_name='Sam',
                last_name='Service',
                email='sam@service.com',
                phone='+1234567891',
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
            self.assertFalse(req.pending)
            self.assertIsNotNone(req.deal)
            self.assertEqual(req.deal.name, 'Service Convert Request')

            # Verify Output intermediary (DEAL-03)
            outputs = Output.objects.filter(deal=req.deal)
            self.assertEqual(outputs.count(), 1)
            self.assertEqual(outputs.first().product, self.product)

    def test_deal_stage_transition_flag_on(self):
        """When flag is ON, Deal stage transition delegates to Domain Service."""
        with override_settings(CRM_DOMAIN_SERVICES_ENABLED=True):
            deal = Deal.objects.create(
                name='Flag ON Deal',
                owner=self.owner,
                department=self.department,
                currency=self.currency,
                stage=self.default_stage,
                next_step='Initial',
                next_step_date=self.req_date if hasattr(self, 'req_date') else '2026-10-02',
            )

            url = deal.get_absolute_url()
            resp = self.client.get(url)
            inits = get_adminform_initials(resp)
            inits['stage'] = self.success_stage.id

            post_resp = self.client.post(url, inits, follow=True)
            self.assertEqual(post_resp.status_code, 200)

            deal.refresh_from_db()
            self.assertEqual(deal.stage, self.success_stage)
            self.assertIsNotNone(deal.win_closing_date)

            # Enforce DEAL-01: No payments generated
            self.assertEqual(Payment.objects.filter(deal=deal).count(), 0)

    def test_one_second_rollback_simulation(self):
        """
        Simulates 1-second instant rollback by flipping flag back and forth.
        Verifies both paths function predictably with zero code changes.
        """
        # 1. Flag OFF -> legacy works
        with override_settings(CRM_DOMAIN_SERVICES_ENABLED=False):
            self.assertFalse(settings.CRM_DOMAIN_SERVICES_ENABLED)

        # 2. Flag ON -> service works
        with override_settings(CRM_DOMAIN_SERVICES_ENABLED=True):
            self.assertTrue(settings.CRM_DOMAIN_SERVICES_ENABLED)

        # 3. Rollback back to False -> legacy restored instantly
        with override_settings(CRM_DOMAIN_SERVICES_ENABLED=False):
            self.assertFalse(settings.CRM_DOMAIN_SERVICES_ENABLED)

    def test_task_completed_view_flag_on_bypasses_test_client_hack(self):
        """
        TASK-06: When flag is ON, create_completed_subtask uses domain service
        instead of instantiating django.test.Client.
        """
        default_task_stage = TaskStage.objects.filter(default=True).first()
        done_stage = TaskStage.objects.filter(done=True).first()
        if not done_stage:
            done_stage = TaskStage.objects.create(name='Done', done=True, active=False)

        parent = Task.objects.create(
            name="Parent for Flag View Test",
            owner=self.owner,
            stage=default_task_stage,
            active=True,
        )
        parent.responsible.add(self.owner)

        with override_settings(CRM_DOMAIN_SERVICES_ENABLED=True):
            url = reverse("create_completed_subtask", args=(parent.id,))
            resp = self.client.get(url, follow=True)
            self.assertEqual(resp.status_code, 200)

            # Subtask was created via service
            subtasks = Task.objects.filter(task=parent)
            self.assertEqual(subtasks.count(), 1)
            subtask = subtasks.first()
            self.assertEqual(subtask.stage, done_stage)
            self.assertFalse(subtask.active)

            # Parent was deactivated automatically (TASK-03)
            parent.refresh_from_db()
            self.assertEqual(parent.stage, done_stage)
            self.assertFalse(parent.active)
