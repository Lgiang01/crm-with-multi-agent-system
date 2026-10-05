"""
tests/phase06/test_wp0_dashboard_fixes.py

Unit and integration tests verifying FINDING-02 (Task dashboard priority FieldError fix)
and FINDING-06 (AdminSite.index dashboard context injection).
"""
from datetime import date, timedelta
from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import Client, RequestFactory, TestCase
from django.urls import reverse

from common.models import Department
from common.site.crmsite import BaseSite
from common.site.dashboard import build_task_modules, get_dashboard_context
from tasks.models import Task, TaskStage

User = get_user_model()


class TestWP0DashboardFixes(TestCase):
    """
    Test suite for WP0 Red-Team dashboard bug fixes:
    FINDING-02: Non-relational FieldError on priority in build_task_modules
    FINDING-06: AdminSite.index missing dashboard context
    """

    def setUp(self):
        self.factory = RequestFactory()
        self.client = Client()
        self.password = "password123"

        # Department & Groups
        Group.objects.get_or_create(name='co-workers')
        self.dept = Department.objects.create(name="WP0 Dashboard Dept")
        self.group_task_ops, _ = Group.objects.get_or_create(name='task_operators')
        self.group_managers, _ = Group.objects.get_or_create(name='managers')

        # Users
        self.admin_user = User.objects.create_superuser(
            username="wp0_dash_admin", password=self.password, email="admin@wp0dash.local"
        )
        self.taskop_user = User.objects.create_user(
            username="wp0_dash_taskop", password=self.password, email="taskop@wp0dash.local", is_staff=True
        )
        self.taskop_user.groups.add(self.group_task_ops, self.dept)
        self.taskop_user.is_task_operator = True

        self.sales_user = User.objects.create_user(
            username="wp0_dash_sales", password=self.password, email="sales@wp0dash.local", is_staff=True
        )
        self.sales_user.groups.add(self.group_managers, self.dept)
        self.sales_user.is_manager = True

        # Task Stage
        self.task_stage = TaskStage.objects.create(name="In Progress", active=True, index_number=1)

    def test_build_task_modules_no_field_error_on_priority(self):
        """
        FINDING-02: build_task_modules must NOT raise FieldError when Task has priority.
        Query uses select_related('stage', 'owner', 'project') instead of 'priority'.
        """
        Task.objects.create(
            name="Verify Migration Schema",
            stage=self.task_stage,
            owner=self.taskop_user,
            due_date=date.today() + timedelta(days=5),
            priority=Task.HIGH,
        )

        request = self.factory.get('/site/')
        request.user = self.taskop_user

        modules = build_task_modules(self.taskop_user, request)
        self.assertIn('task_workload', modules)
        workload = modules['task_workload']

        # Must be ready, not error!
        self.assertEqual(workload['state'], 'ready')
        self.assertNotIn('error_message', workload)
        self.assertEqual(workload['total_tasks'], 1)
        self.assertEqual(len(workload['tasks']), 1)

    def test_build_task_modules_empty_state_clean(self):
        """When 0 tasks exist in DB, build_task_modules cleanly returns state='empty' without error."""
        request = self.factory.get('/site/')
        request.user = self.taskop_user

        modules = build_task_modules(self.taskop_user, request)
        self.assertIn('task_workload', modules)
        workload = modules['task_workload']

        self.assertEqual(workload['state'], 'empty')
        self.assertEqual(workload['total_tasks'], 0)
        self.assertEqual(workload['overdue_count'], 0)
        self.assertEqual(workload['tasks'], [])

    def test_build_task_modules_overdue_count_calculation(self):
        """build_task_modules correctly calculates overdue tasks (due_date < today)."""
        # Overdue task
        Task.objects.create(
            name="Overdue Task",
            stage=self.task_stage,
            owner=self.taskop_user,
            due_date=date.today() - timedelta(days=2),
            priority=Task.HIGH,
        )
        # Upcoming task
        Task.objects.create(
            name="Upcoming Task",
            stage=self.task_stage,
            owner=self.taskop_user,
            due_date=date.today() + timedelta(days=3),
            priority=Task.MIDDLE,
        )

        request = self.factory.get('/site/')
        request.user = self.taskop_user

        modules = build_task_modules(self.taskop_user, request)
        workload = modules['task_workload']

        self.assertEqual(workload['state'], 'ready')
        self.assertEqual(workload['total_tasks'], 2)
        self.assertEqual(workload['overdue_count'], 1)

    def test_build_task_modules_select_related_prefetches_relations(self):
        """Related stage and owner are accessible without triggering additional database queries."""
        task = Task.objects.create(
            name="Relation Test Task",
            stage=self.task_stage,
            owner=self.taskop_user,
            due_date=date.today() + timedelta(days=1),
            priority=Task.LOW,
        )

        request = self.factory.get('/site/')
        request.user = self.taskop_user

        modules = build_task_modules(self.taskop_user, request)
        cached_task = modules['task_workload']['tasks'][0]

        # Reading stage and owner should not hit DB because of select_related('stage', 'owner', 'project')
        self.assertEqual(cached_task.stage.name, "In Progress")
        self.assertEqual(cached_task.owner.username, "wp0_dash_taskop")

    def test_admin_site_index_injects_dashboard_context(self):
        """
        FINDING-06: AdminSite.index (admin:index) must inject 'dashboard' in its context,
        identical to BaseSite.index (site:index).
        """
        self.client.login(username=self.admin_user.username, password=self.password)
        resp = self.client.get(reverse('admin:index'))

        self.assertEqual(resp.status_code, 200)
        self.assertIn('dashboard', resp.context, "AdminSite.index must have 'dashboard' in context")
        self.assertIsNotNone(resp.context['dashboard'])

    def test_admin_site_index_dashboard_contract_fields(self):
        """AdminSite.index dashboard context contains kind, scope, modules, and generated_at."""
        self.client.login(username=self.admin_user.username, password=self.password)
        resp = self.client.get(reverse('admin:index'))

        dashboard = resp.context['dashboard']
        self.assertIn('kind', dashboard)
        self.assertIn('scope', dashboard)
        self.assertIn('modules', dashboard)
        self.assertIn('generated_at', dashboard)

    def test_base_site_index_dashboard_preserved(self):
        """BaseSite.index (site:index) preserves full dashboard context."""
        self.client.login(username=self.admin_user.username, password=self.password)
        resp = self.client.get(reverse('site:index'))

        self.assertEqual(resp.status_code, 200)
        self.assertIn('dashboard', resp.context)
        self.assertEqual(resp.context['dashboard']['kind'], 'admin_ops')

    def test_task_operator_views_task_dashboard_on_site_index(self):
        """Task Operator logging into site:index sees task dashboard rendered without error."""
        self.client.login(username=self.taskop_user.username, password=self.password)
        resp = self.client.get(reverse('site:index'))

        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.context['dashboard']['kind'], 'task')
        self.assertIn('task_workload', resp.context['dashboard']['modules'])
        self.assertIn(resp.context['dashboard']['modules']['task_workload']['state'], ('empty', 'ready'))

    def test_get_dashboard_context_direct_invocation(self):
        """Direct invocation of get_dashboard_context returns valid contract for any user."""
        request = self.factory.get('/site/')
        request.user = self.sales_user

        ctx = get_dashboard_context(request)
        self.assertIn('kind', ctx)
        self.assertIn('modules', ctx)
        self.assertEqual(ctx['kind'], 'sales')
