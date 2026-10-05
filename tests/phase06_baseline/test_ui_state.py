"""
Phase 06 Baseline Characterisation Suite: UI State.
Captures Admin Site, BaseSite, and Dashboard behaviors prior to Phase 06 SPA / BFF changes:
- HTTP 200 status and context contracts for site:index and admin:index views.
- Role-based dashboard kind and template resolution (admin_ops, chief, sales, operator, task).
- FINDING-04: Static prototype widgets in ai_copilot_drawer.html (mock score 88, static text).
- FINDING-05: Template / URL namespace divergence (site: vs admin:).
- Empty-state rendering without 500 error (capturing FINDING-03 task_workload error state).
"""

from pathlib import Path
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import TestCase, Client
from django.urls import reverse

from common.models import Department
from common.site.dashboard import (
    resolve_dashboard_kind,
    KIND_ADMIN_OPS,
    KIND_CHIEF,
    KIND_OPERATOR,
    KIND_SALES,
    KIND_TASK,
    KIND_GENERAL,
)

User = get_user_model()


class TestPhase05UIStateBaseline(TestCase):
    """Characterisation tests for Phase 05 UI and Dashboard state."""

    def setUp(self):
        # Guarantee co-workers group exists to prevent user_creation_handler DoesNotExist
        Group.objects.get_or_create(name="co-workers")

        self.group_chiefs, _ = Group.objects.get_or_create(name="chiefs")
        self.group_managers, _ = Group.objects.get_or_create(name="managers")
        self.group_operators, _ = Group.objects.get_or_create(name="operators")
        self.group_task_operators, _ = Group.objects.get_or_create(name="task_operators")

        # Department inherits from Group in this CRM
        self.dept_sales = Department.objects.create(name="Sales")
        self.dept_support = Department.objects.create(name="Support")

        self.password = "secure_test_pass_123"

        # Superuser / Admin
        self.admin_user = User.objects.create_superuser(
            username="admin_ui_user",
            email="admin_ui@example.com",
            password=self.password,
        )

        # Chief (needs chiefs group + department)
        self.chief_user = User.objects.create_user(
            username="chief_ui_user",
            email="chief_ui@example.com",
            password=self.password,
            is_staff=True,
        )
        self.chief_user.groups.add(self.group_chiefs, self.dept_sales)

        # Sales Manager (needs managers group + department)
        self.sales_user = User.objects.create_user(
            username="sales_ui_user",
            email="sales_ui@example.com",
            password=self.password,
            is_staff=True,
        )
        self.sales_user.groups.add(self.group_managers, self.dept_sales)

        # Operator (needs operators group + department)
        self.operator_user = User.objects.create_user(
            username="op_ui_user",
            email="op_ui@example.com",
            password=self.password,
            is_staff=True,
        )
        self.operator_user.groups.add(self.group_operators, self.dept_sales)

        # Task Operator (needs task_operators group + department)
        self.task_user = User.objects.create_user(
            username="task_ui_user",
            email="task_ui@example.com",
            password=self.password,
            is_staff=True,
        )
        self.task_user.groups.add(self.group_task_operators, self.dept_sales)

        self.client = Client()

    def test_admin_and_site_index_view_status_and_context(self):
        """
        Verify site:index and admin:index views return HTTP 200 with their respective context contracts.
        BaseSite (site:index) injects 'dashboard', 'app_list', and 'title'.
        Standard AdminSite (admin:index) injects 'app_list' and 'title'.
        """
        self.client.login(username=self.admin_user.username, password=self.password)

        # BaseSite site:index
        site_url = reverse("site:index")
        site_resp = self.client.get(site_url)
        self.assertEqual(site_resp.status_code, 200)
        self.assertIn("dashboard", site_resp.context)
        self.assertIn("app_list", site_resp.context)
        self.assertIn("title", site_resp.context)
        self.assertIn("kind", site_resp.context["dashboard"])
        self.assertEqual(site_resp.context["dashboard"]["kind"], KIND_ADMIN_OPS)

        # AdminSite admin:index
        admin_url = reverse("admin:index")
        admin_resp = self.client.get(admin_url)
        self.assertEqual(admin_resp.status_code, 200)
        self.assertIn("app_list", admin_resp.context)
        self.assertIn("title", admin_resp.context)

    def test_dashboard_kind_resolution_across_roles(self):
        """resolve_dashboard_kind deterministically resolves the primary dashboard kind."""
        self.assertEqual(resolve_dashboard_kind(self.admin_user), KIND_ADMIN_OPS)

        class MockUser:
            pass

        chief = MockUser()
        chief.is_chief = True
        self.assertEqual(resolve_dashboard_kind(chief), KIND_CHIEF)

        sales = MockUser()
        sales.is_manager = True
        self.assertEqual(resolve_dashboard_kind(sales), KIND_SALES)

        operator = MockUser()
        operator.is_operator = True
        self.assertEqual(resolve_dashboard_kind(operator), KIND_OPERATOR)

        task_op = MockUser()
        task_op.is_task_operator = True
        self.assertEqual(resolve_dashboard_kind(task_op), KIND_TASK)

        plain = MockUser()
        self.assertEqual(resolve_dashboard_kind(plain), KIND_GENERAL)

    def test_role_based_dashboard_template_inclusion(self):
        """
        Verify site:index renders the appropriate dashboard template for each role:
        admin_ops -> admin_dashboard.html
        chief -> chief_dashboard.html
        sales -> sales_dashboard.html
        operator -> operator_dashboard.html
        task -> task_dashboard.html
        """
        roles_and_templates = [
            (self.admin_user, "admin/dashboards/admin_dashboard.html", KIND_ADMIN_OPS),
            (self.chief_user, "admin/dashboards/chief_dashboard.html", KIND_CHIEF),
            (self.sales_user, "admin/dashboards/sales_dashboard.html", KIND_SALES),
            (self.operator_user, "admin/dashboards/operator_dashboard.html", KIND_OPERATOR),
            (self.task_user, "admin/dashboards/task_dashboard.html", KIND_TASK),
        ]

        site_url = reverse("site:index")
        for user, expected_template, expected_kind in roles_and_templates:
            self.client.login(username=user.username, password=self.password)
            response = self.client.get(site_url)
            self.assertEqual(
                response.status_code,
                200,
                f"Failed for user {user.username}",
            )
            self.assertEqual(
                response.context["dashboard"]["kind"],
                expected_kind,
                f"Expected kind {expected_kind} for {user.username}, got {response.context['dashboard']['kind']}",
            )
            template_names = [t.name for t in response.templates if t.name]
            self.assertIn(
                expected_template,
                template_names,
                f"Template {expected_template} not used for {user.username} (got {template_names})",
            )
            self.client.logout()

    def test_finding_04_copilot_drawer_contains_static_mock_data(self):
        """
        FINDING-04: Verify templates/admin/includes/ai_copilot_drawer.html contains hardcoded
        prototype widgets (health score 88, static Enterprise copy) rather than dynamic context bindings.
        """
        template_path = Path(__file__).resolve().parent.parent.parent / "templates" / "admin" / "includes" / "ai_copilot_drawer.html"
        self.assertTrue(template_path.exists(), "ai_copilot_drawer.html must exist")

        content = template_path.read_text(encoding="utf-8")

        # Static mock score
        self.assertIn('<span class="meter-score">88</span>', content)
        self.assertIn('<span class="meter-total">/100</span>', content)

        # Static prototype descriptions
        self.assertIn("Khách hàng có tỷ lệ tương tác cao qua email", content)
        self.assertIn("Enterprise", content)

        # Confirms absence of dynamic score variables like {{ copilot.score }} or {{ health_score }}
        self.assertNotIn("{{ copilot.score }}", content)
        self.assertNotIn("{{ health_score }}", content)

    def test_finding_05_template_namespace_divergence(self):
        """
        FINDING-05: Verify URL namespace divergence between BaseSite (site:) and AdminSite (admin:).
        BaseSite.index patches LogEntry.get_admin_url with 'site:%s_%s_change'
        AdminSite.index patches LogEntry.get_admin_url with 'admin:%s_%s_change'
        """
        crmsite_path = Path(__file__).resolve().parent.parent.parent / "common" / "site" / "crmsite.py"
        self.assertTrue(crmsite_path.exists())
        code = crmsite_path.read_text(encoding="utf-8")

        self.assertIn("get_url('site:%s_%s_change')", code)
        self.assertIn("get_url('admin:%s_%s_change')", code)

    def test_empty_state_rendering_no_500_and_captures_finding_03(self):
        """
        Verify that in an empty CRM database, site:index renders HTTP 200 without throwing 500.
        Also captures FINDING-03: task_workload state is 'error' due to Non-relational FieldError
        on select_related('stage', 'priority').
        """
        # Test empty state with operator
        self.client.login(username=self.operator_user.username, password=self.password)
        resp_op = self.client.get(reverse("site:index"))
        self.assertEqual(resp_op.status_code, 200)
        self.assertIn("operator_intake", resp_op.context["dashboard"]["modules"])
        self.assertEqual(resp_op.context["dashboard"]["modules"]["operator_intake"]["state"], "empty")
        self.client.logout()

        # Test empty state with task operator (captures FINDING-03)
        self.client.login(username=self.task_user.username, password=self.password)
        resp_task = self.client.get(reverse("site:index"))
        self.assertEqual(resp_task.status_code, 200)

        modules = resp_task.context["dashboard"]["modules"]
        self.assertIn("task_workload", modules)

        # FINDING-03 verification: FieldError causes task_workload state == 'error'
        task_workload = modules["task_workload"]
        self.assertEqual(task_workload["state"], "error")
        self.assertIn("Non-relational field given in select_related: 'priority'", task_workload["error_message"])
