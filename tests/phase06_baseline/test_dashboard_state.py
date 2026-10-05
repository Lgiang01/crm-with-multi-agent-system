"""
tests/phase06_baseline/test_dashboard_state.py

Phase 06 Baseline Snapshot: Dashboard Resolver and Context Builder.
Captures verbatim Phase 05 behavior before Phase 06 Workspace & BFF changes.
Includes characterisation of known baseline defects:
- FINDING-03: FieldError in common/site/dashboard.py:132 due to select_related('priority') on non-relational field.
"""

from datetime import date
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import RequestFactory, TestCase

from common.models import Department
from common.site.dashboard import (
    KIND_ADMIN_OPS,
    KIND_CHIEF,
    KIND_GENERAL,
    KIND_OPERATOR,
    KIND_SALES,
    KIND_TASK,
    build_admin_modules,
    build_chief_modules,
    build_operator_modules,
    build_sales_modules,
    build_task_modules,
    get_dashboard_context,
    resolve_dashboard_kind,
)
from crm.models import Deal, Lead, Request, Stage
from tasks.models import Task

User = get_user_model()


class TestPhase05DashboardStateBaseline(TestCase):
    """
    Characterises Dashboard resolver precedence, module builders, and context dictionary contract.
    """

    def setUp(self):
        self.factory = RequestFactory()

        # Groups
        self.group_coworkers, _ = Group.objects.get_or_create(name='co-workers')
        self.group_chiefs, _ = Group.objects.get_or_create(name='chiefs')
        self.group_managers, _ = Group.objects.get_or_create(name='managers')
        self.group_operators, _ = Group.objects.get_or_create(name='operators')
        self.group_superoperators, _ = Group.objects.get_or_create(name='superoperators')
        self.group_task_operators, _ = Group.objects.get_or_create(name='task_operators')

        # Department
        self.dept_sales = Department.objects.create(name="Sales Dept Dashboard P06")

        # Users
        self.admin_user = User.objects.create_superuser(
            username="p06_dash_admin", password="password123", email="admin@example.com"
        )
        self.chief_user = User.objects.create_user(
            username="p06_dash_chief", password="password123", email="chief@example.com"
        )
        self.chief_user.groups.add(self.group_chiefs, self.dept_sales)
        self.chief_user.is_chief = True

        self.operator_user = User.objects.create_user(
            username="p06_dash_op", password="password123", email="op@example.com"
        )
        self.operator_user.groups.add(self.group_operators, self.dept_sales)
        self.operator_user.is_operator = True

        self.superop_user = User.objects.create_user(
            username="p06_dash_superop", password="password123", email="superop@example.com"
        )
        self.superop_user.groups.add(self.group_superoperators, self.dept_sales)
        self.superop_user.is_superoperator = True

        self.sales_user = User.objects.create_user(
            username="p06_dash_sales", password="password123", email="sales@example.com"
        )
        self.sales_user.groups.add(self.group_managers, self.dept_sales)
        self.sales_user.is_manager = True

        self.taskop_user = User.objects.create_user(
            username="p06_dash_taskop", password="password123", email="taskop@example.com"
        )
        self.taskop_user.groups.add(self.group_task_operators)
        self.taskop_user.is_task_operator = True

        self.general_user = User.objects.create_user(
            username="p06_dash_general", password="password123", email="general@example.com"
        )

        # Stage & Deal
        self.stage = Stage.objects.create(name="Discovery Stage P06", department=self.dept_sales, index_number=1)
        self.deal = Deal.objects.create(
            name="Alpha Deal",
            ticket="tk_alpha_01",
            stage=self.stage,
            department=self.dept_sales,
            owner=self.sales_user,
            next_step="Send proposal",
            next_step_date=date(2026, 10, 20),
            amount=50000000,
        )

    def test_resolve_dashboard_kind_for_all_roles(self):
        """Verifies deterministic precedence resolution for all CRM personas."""
        self.assertEqual(resolve_dashboard_kind(self.admin_user), KIND_ADMIN_OPS)
        self.assertEqual(resolve_dashboard_kind(self.superop_user), KIND_ADMIN_OPS)
        self.assertEqual(resolve_dashboard_kind(self.chief_user), KIND_CHIEF)
        self.assertEqual(resolve_dashboard_kind(self.operator_user), KIND_OPERATOR)
        self.assertEqual(resolve_dashboard_kind(self.sales_user), KIND_SALES)
        self.assertEqual(resolve_dashboard_kind(self.taskop_user), KIND_TASK)
        self.assertEqual(resolve_dashboard_kind(self.general_user), KIND_GENERAL)

    def test_build_sales_modules_ready_state(self):
        """build_sales_modules returns ready state and funnel when deals exist."""
        request = self.factory.get('/site/')
        request.user = self.sales_user

        modules = build_sales_modules(self.sales_user, request)
        self.assertIn('sales_pipeline', modules)
        pipeline = modules['sales_pipeline']
        self.assertEqual(pipeline['state'], 'ready')
        self.assertEqual(pipeline['total_deals'], 1)
        self.assertEqual(len(pipeline['funnel']), 1)
        self.assertEqual(pipeline['funnel'][0]['name'], 'Discovery Stage P06')
        self.assertEqual(pipeline['funnel'][0]['count'], 1)

    def test_build_sales_modules_empty_state_when_zero_deals(self):
        """build_sales_modules returns empty state when user owns 0 deals and 0 leads."""
        request = self.factory.get('/site/')
        request.user = self.general_user

        modules = build_sales_modules(self.general_user, request)
        self.assertIn('sales_pipeline', modules)
        pipeline = modules['sales_pipeline']
        self.assertEqual(pipeline['state'], 'empty')
        self.assertEqual(pipeline['total_deals'], 0)

    def test_build_task_modules_priority_field_error(self):
        """
        BASELINE — captures current behavior including known bugs FINDING-03:
        common/site/dashboard.py:132 bug select_related('stage', 'priority') on non-relational
        priority field causes FieldError, resulting in modules['task_workload']['state'] == 'error'.
        """
        # Create a task in the database for the sales user
        from tasks.models import TaskStage
        task_stage = TaskStage.objects.create(name="Open Stage", active=True, index_number=1)
        task = Task.objects.create(
            name="Review P06 Migration Checklist",
            stage=task_stage,
            owner=self.sales_user,
            due_date=date(2026, 10, 25),
            priority=Task.HIGH,
        )
        task.responsible.add(self.sales_user)

        request = self.factory.get('/site/')
        request.user = self.sales_user

        # Invoking build_task_modules triggers select_related('stage', 'priority') on Task queryset
        modules = build_task_modules(self.sales_user, request)

        self.assertIn('task_workload', modules)
        workload = modules['task_workload']

        # INVARIANT BREAK CAPTURED: FieldError caught and stored in state='error'
        self.assertEqual(workload['state'], 'error')
        self.assertIn('priority', workload['error_message'])
        self.assertIn('Non-relational field given in select_related', workload['error_message'])

    def test_build_task_modules_always_errors_due_to_priority_field(self):
        """
        BASELINE — captures current behavior including known bugs FINDING-03:
        Even when 0 tasks exist in DB, list(upcoming_tasks) evaluates the queryset with
        select_related('priority'), which immediately raises FieldError. Thus, task_workload
        always returns state='error' under Phase 05 code.
        """
        request = self.factory.get('/site/')
        request.user = self.taskop_user

        # Even with 0 tasks in DB, query evaluation triggers FieldError
        modules = build_task_modules(self.taskop_user, request)
        self.assertIn('task_workload', modules)
        workload = modules['task_workload']
        self.assertEqual(workload['state'], 'error')
        self.assertIn('Non-relational field given in select_related', workload['error_message'])

    def test_build_operator_modules_ready_and_empty(self):
        """build_operator_modules captures ready state with requests, empty state with zero."""
        request_obj = Request.objects.create(
            request_for="New Enterprise Lead Inquiry",
            first_name="Robert",
            department=self.dept_sales,
            owner=self.operator_user,
        )

        request = self.factory.get('/site/')
        self.operator_user.department_id = self.dept_sales.id
        request.user = self.operator_user

        modules = build_operator_modules(self.operator_user, request)
        self.assertIn('operator_intake', modules)
        intake = modules['operator_intake']
        self.assertEqual(intake['state'], 'ready')
        self.assertGreaterEqual(intake['total_requests'], 1)

    def test_build_chief_modules_structure(self):
        """build_chief_modules returns chief_aggregate module with scoped funnel and totals."""
        request = self.factory.get('/site/')
        self.chief_user.department_id = self.dept_sales.id
        request.user = self.chief_user

        modules = build_chief_modules(self.chief_user, request)
        self.assertIn('chief_aggregate', modules)
        chief_mod = modules['chief_aggregate']
        self.assertEqual(chief_mod['state'], 'ready')
        self.assertIn('total_deals', chief_mod)
        self.assertIn('total_leads', chief_mod)
        self.assertIn('total_requests', chief_mod)
        self.assertIn('funnel', chief_mod)
        self.assertIn('recent_deals', chief_mod)

    def test_build_admin_modules_structure(self):
        """build_admin_modules returns admin_overview module with system counts."""
        request = self.factory.get('/site/')
        request.user = self.admin_user

        modules = build_admin_modules(self.admin_user, request)
        self.assertIn('admin_overview', modules)
        admin_mod = modules['admin_overview']
        self.assertEqual(admin_mod['state'], 'ready')
        self.assertIn('total_deals', admin_mod)
        self.assertIn('total_leads', admin_mod)
        self.assertIn('total_tasks', admin_mod)
        self.assertIn('total_requests', admin_mod)

    def test_get_dashboard_context_contract(self):
        """Verifies context dictionary contract returned by get_dashboard_context."""
        request = self.factory.get('/site/')
        self.sales_user.department_id = self.dept_sales.id
        request.user = self.sales_user

        ctx = get_dashboard_context(request)
        self.assertEqual(ctx['kind'], KIND_SALES)
        self.assertIn('generated_at', ctx)
        self.assertIn('scope', ctx)
        self.assertIn('modules', ctx)
        self.assertIn('links', ctx)
        self.assertIn('sales_pipeline', ctx['modules'])
