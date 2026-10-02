"""
Phase 03 Baseline - Admin State & Governance Baseline Characterisation.
Verifies Phase 02 Admin site registrations and attributes for:
- RequestAdmin (crm.admin.RequestAdmin)
- DealAdmin (crm.admin.DealAdmin)
- TaskAdmin (tasks.admin.TaskAdmin)
And verifies the CRM_DOMAIN_SERVICES_ENABLED feature flag baseline.
"""
from django.conf import settings
from django.contrib import admin
from django.contrib.admin.sites import AdminSite
from django.test import RequestFactory, TestCase

from crm.admin import DealAdmin as CrmDealAdmin, RequestAdmin as CrmRequestAdmin
from crm.models import Deal, Request
from crm.site.dealadmin import DealAdmin as SiteDealAdmin
from crm.site.requestadmin import RequestAdmin as SiteRequestAdmin
from tasks.admin import TaskAdmin as CrmTaskAdmin
from tasks.models import Task
from tasks.site.taskadmin import TaskAdmin as SiteTaskAdmin
from tests.phase03_baseline.conftest import (
    create_test_department,
    create_test_user,
)


class AdminStateBaselineTestCase(TestCase):
    def setUp(self):
        self.dept = create_test_department(name="Admin Dept")
        self.user = create_test_user(
            username="admin_test_user",
            group_names=["managers"],
            is_superuser=True,
            department=self.dept,
        )
        self.factory = RequestFactory()
        self.request = self.factory.get("/admin/")
        self.request.user = self.user
        self.request.user.department_id = self.dept.id
        self.request.user.is_manager = True
        self.request.user.is_chief = False
        self.request.user.is_superoperator = False
        self.request.user.is_operator = False

        self.site = AdminSite()
        self.request_admin = CrmRequestAdmin(Request, self.site)
        self.deal_admin = CrmDealAdmin(Deal, self.site)
        self.task_admin = CrmTaskAdmin(Task, self.site)

    def test_admin_registrations_in_default_site(self):
        """Verifies Request, Deal, Task are properly registered in django.contrib.admin.site."""
        self.assertIn(Request, admin.site._registry)
        self.assertIn(Deal, admin.site._registry)
        self.assertIn(Task, admin.site._registry)

        registered_ra = admin.site._registry[Request]
        registered_da = admin.site._registry[Deal]
        registered_ta = admin.site._registry[Task]

        self.assertIsInstance(registered_ra, SiteRequestAdmin)
        self.assertIsInstance(registered_da, SiteDealAdmin)
        self.assertIsInstance(registered_ta, SiteTaskAdmin)

    def test_request_admin_baseline_attributes(self):
        """Snapshot RequestAdmin list_display, search_fields, and core methods."""
        list_display = self.request_admin.get_list_display(self.request)

        # Core columns displayed in Request list
        expected_columns = [
            'request_subject',
            'loyalty',
            'mark_no_products',
            'counterparty',
            'status',
            'content_copy',
        ]
        for col in expected_columns:
            self.assertIn(col, list_display, f"RequestAdmin missing expected column: {col}")

        # Core search fields
        expected_search = ['request_for', 'first_name', 'last_name', 'email', 'ticket']
        for field in expected_search:
            self.assertIn(field, self.request_admin.search_fields, f"RequestAdmin missing search field: {field}")

    def test_deal_admin_baseline_attributes(self):
        """Snapshot DealAdmin list_display, search_fields, and core methods."""
        list_display = self.deal_admin.get_list_display(self.request)

        expected_columns = [
            'dynamic_name',
            'stage',
            'counterparty',
            'marks',
            'act',
        ]
        for col in expected_columns:
            self.assertIn(col, list_display, f"DealAdmin missing expected column: {col}")

        expected_search = ['name', 'next_step', 'ticket']
        for field in expected_search:
            self.assertIn(field, self.deal_admin.search_fields, f"DealAdmin missing search field: {field}")

    def test_task_admin_baseline_attributes(self):
        """Snapshot TaskAdmin list_display, search_fields, and core methods."""
        list_display = self.task_admin.get_list_display(self.request)

        expected_columns = [
            'coloured_name',
            'next_step',
            'priority_field',
            'stage',
            'responsible_list',
            'act',
        ]
        for col in expected_columns:
            self.assertIn(col, list_display, f"TaskAdmin missing expected column: {col}")

        expected_search = ['name', 'description', 'workflow']
        for field in expected_search:
            self.assertIn(field, self.task_admin.search_fields, f"TaskAdmin missing search field: {field}")

    def test_admin_feature_flag_baseline(self):
        """
        Verifies CRM_DOMAIN_SERVICES_ENABLED kill-switch baseline in settings.
        In Phase 02, default is False (ready for 1-second rollback / cutover).
        """
        self.assertTrue(hasattr(settings, 'CRM_DOMAIN_SERVICES_ENABLED'))
        self.assertFalse(settings.CRM_DOMAIN_SERVICES_ENABLED)
