"""
tests/phase06_baseline/test_scoping_state.py

Phase 06 Baseline Snapshot: Scoping State, UserMiddleware, and ActorContext.
Captures verbatim Phase 05 behavior before Phase 06 Workspace & BFF changes.
Includes characterisation of known baseline defects:
- FINDING-01: AJAX scoping bypass (UserMiddleware skips set_user_department on XMLHttpRequest)
- FINDING-02: ActorContext.from_user divergence from UserMiddleware (multi-dept operator not upgraded, missing role flags)
"""

from datetime import date
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import RequestFactory, TestCase

from agent_runtime.policy.actor_context import ActorContext
from common.models import Department
from common.utils.usermiddleware import UserMiddleware, set_user_department, set_user_groups
from crm.models import Deal, Stage
from crm.utils.scoping import get_crm_scoped_queryset
from tasks.models import Task
from tasks.utils.scoping import get_task_scoped_queryset

User = get_user_model()


class TestPhase05ScopingStateBaseline(TestCase):
    """
    Characterises CRM and Tasks queryset scoping rules and UserMiddleware behavior
    prior to Phase 06 read-only BFF implementation.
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
        self.group_dept_heads, _ = Group.objects.get_or_create(name='department heads')

        # Departments (subclass of Group)
        self.dept_sales = Department.objects.create(name="Sales Dept Baseline P06")
        self.dept_support = Department.objects.create(name="Support Dept Baseline P06")
        self.dept_eng = Department.objects.create(name="Eng Dept Baseline P06")

        # Test Users
        self.admin_user = User.objects.create_superuser(
            username="p06_base_admin", password="password123", email="admin@example.com"
        )
        self.chief_user = User.objects.create_user(
            username="p06_base_chief", password="password123", email="chief@example.com"
        )
        self.chief_user.groups.add(self.group_chiefs, self.dept_sales)
        self.chief_user.is_chief = True

        self.operator_sales = User.objects.create_user(
            username="p06_base_op_sales", password="password123", email="op_sales@example.com"
        )
        self.operator_sales.groups.add(self.group_operators, self.dept_sales)

        self.operator_multi = User.objects.create_user(
            username="p06_base_op_multi", password="password123", email="op_multi@example.com"
        )
        self.operator_multi.groups.add(self.group_operators, self.dept_sales, self.dept_support)

        self.superoperator_user = User.objects.create_user(
            username="p06_base_superop", password="password123", email="superop@example.com"
        )
        self.superoperator_user.groups.add(self.group_superoperators, self.dept_sales, self.dept_support)

        self.task_operator_user = User.objects.create_user(
            username="p06_base_taskop", password="password123", email="taskop@example.com"
        )
        self.task_operator_user.groups.add(self.group_task_operators)

        self.sales_user = User.objects.create_user(
            username="p06_base_sales", password="password123", email="sales@example.com"
        )
        self.sales_user.groups.add(self.group_managers, self.dept_sales)

        # Stages & Deals in different departments
        self.stage_sales = Stage.objects.create(name="Stage Sales", department=self.dept_sales, index_number=1)
        self.stage_support = Stage.objects.create(name="Stage Support", department=self.dept_support, index_number=2)

        self.deal_sales = Deal.objects.create(
            name="Deal in Sales",
            ticket="tk_sales_01",
            stage=self.stage_sales,
            department=self.dept_sales,
            owner=self.operator_sales,
            next_step="Send follow-up proposal",
            next_step_date=date(2026, 10, 15),
        )
        self.deal_support = Deal.objects.create(
            name="Deal in Support",
            ticket="tk_supp_01",
            stage=self.stage_support,
            department=self.dept_support,
            owner=self.superoperator_user,
            next_step="Escalate ticket resolution",
            next_step_date=date(2026, 10, 16),
        )

        # Task Stage & Tasks
        from tasks.models import TaskStage
        self.task_stage = TaskStage.objects.create(name="Open Stage", active=True, index_number=1)

        self.task_sales = Task.objects.create(
            name="Task for Sales",
            stage=self.task_stage,
            owner=self.sales_user,
        )
        self.task_sales.responsible.add(self.sales_user)

        self.task_other = Task.objects.create(
            name="Task for Admin",
            stage=self.task_stage,
            owner=self.admin_user,
        )

    def test_crm_scoping_department_filtered_standard(self):
        """Standard GET request sets user.department_id and scopes to that department only."""
        request = self.factory.get('/crm/deal/')
        request.user = self.operator_sales
        set_user_groups(request, self.operator_sales.groups.all())
        set_user_department(request, self.operator_sales.groups.all())

        self.assertEqual(request.user.department_id, self.dept_sales.id)
        scoped_qs = get_crm_scoped_queryset(Deal.objects.all(), request.user)

        self.assertIn(self.deal_sales, scoped_qs)
        self.assertNotIn(self.deal_support, scoped_qs)
        self.assertEqual(scoped_qs.count(), 1)

    def test_crm_scoping_superoperator_filtered_to_assigned_departments(self):
        """Superoperator is filtered to all departments in their assigned groups."""
        request = self.factory.get('/crm/deal/')
        request.user = self.superoperator_user
        set_user_groups(request, self.superoperator_user.groups.all())
        set_user_department(request, self.superoperator_user.groups.all())

        self.assertTrue(request.user.is_superoperator)
        scoped_qs = get_crm_scoped_queryset(Deal.objects.all(), request.user)

        self.assertIn(self.deal_sales, scoped_qs)
        self.assertIn(self.deal_support, scoped_qs)
        self.assertEqual(scoped_qs.count(), 2)

    def test_crm_scoping_superuser_unfiltered(self):
        """Superuser without department filter sees all deals across departments."""
        request = self.factory.get('/crm/deal/')
        request.user = self.admin_user
        set_user_groups(request, self.admin_user.groups.all())
        set_user_department(request, self.admin_user.groups.all())

        self.assertIsNone(request.user.department_id)
        scoped_qs = get_crm_scoped_queryset(Deal.objects.all(), request.user)
        self.assertEqual(scoped_qs.count(), 2)

    def test_ajax_scoping_bypass_leaks_all_departments(self):
        """
        BASELINE — captures current behavior including known bugs FINDING-01:
        UserMiddleware skips set_user_department when X-Requested-With: XMLHttpRequest is present,
        leaving user.department_id=None and causing get_crm_scoped_queryset to leak all departments.
        """
        request = self.factory.get('/crm/deal/', HTTP_X_REQUESTED_WITH='XMLHttpRequest')
        # Create fresh user instance on request without pre-attached department_id
        user = User.objects.get(id=self.operator_sales.id)
        request.user = user

        groups = user.groups.all()
        set_user_groups(request, groups)
        set_user_department(request, groups)

        # INVARIANT BREAK: department_id is NOT set because request is XMLHttpRequest
        self.assertIsNone(getattr(request.user, 'department_id', None))
        self.assertFalse(getattr(request.user, 'is_superoperator', False))

        # WP0 FIX: Fail-closed scoping ensures user without department_id resolves to assigned
        # department via get_department_id(user), preventing cross-department leaks!
        scoped_qs = get_crm_scoped_queryset(Deal.objects.all(), request.user)
        self.assertEqual(scoped_qs.count(), 1)  # Only Deal in Sales, no leak of Deal in Support!
        self.assertNotIn(self.deal_support, scoped_qs)
        self.assertIn(self.deal_sales, scoped_qs)

    def test_task_scoping_superuser_and_chief_unrestricted(self):
        """Superuser and Chief bypass task scoping restrictions."""
        qs = Task.objects.all()
        admin_qs = get_task_scoped_queryset(qs, self.admin_user)
        chief_qs = get_task_scoped_queryset(qs, self.chief_user)
        self.assertEqual(admin_qs.count(), 2)
        self.assertEqual(chief_qs.count(), 2)

    def test_task_scoping_task_operator_unrestricted(self):
        """Task Operator bypasses task scoping restrictions."""
        request = self.factory.get('/tasks/task/')
        request.user = self.task_operator_user
        set_user_groups(request, self.task_operator_user.groups.all())

        self.assertTrue(request.user.is_task_operator)
        scoped_qs = get_task_scoped_queryset(Task.objects.all(), request.user)
        self.assertEqual(scoped_qs.count(), 2)

    def test_task_scoping_regular_user_ownership_filter(self):
        """Standard user only sees tasks they own, co-own, or are responsible for."""
        request = self.factory.get('/tasks/task/')
        request.user = self.sales_user
        set_user_groups(request, self.sales_user.groups.all())

        scoped_qs = get_task_scoped_queryset(Task.objects.all(), request.user, model_class=Task, request=request)
        self.assertIn(self.task_sales, scoped_qs)
        self.assertNotIn(self.task_other, scoped_qs)
        self.assertEqual(scoped_qs.count(), 1)

    def test_actor_context_from_user_baseline(self):
        """
        WP0 RESOLVED (formerly FINDING-02):
        ActorContext.from_user upgrades multi-dept operator to superoperator (synchronized with UserMiddleware),
        includes is_task_operator and is_department_head attributes, and supports session department override.
        """
        # 1. Multi-department operator in UserMiddleware gets upgraded to superoperator:
        request = self.factory.get('/crm/deal/')
        request.user = self.operator_multi
        set_user_groups(request, self.operator_multi.groups.all())
        self.assertTrue(request.user.is_superoperator)
        self.assertFalse(request.user.is_operator)

        # 2. ActorContext.from_user performs multi-dept upgrade identically:
        actor = ActorContext.from_user(self.operator_multi)
        self.assertFalse(actor.is_operator)
        self.assertTrue(actor.is_superoperator)

        # 3. Has is_task_operator and is_department_head attributes on ActorContext:
        actor_taskop = ActorContext.from_user(self.task_operator_user)
        self.assertTrue(hasattr(actor_taskop, 'is_task_operator'))
        self.assertTrue(actor_taskop.is_task_operator)
        self.assertTrue(hasattr(actor_taskop, 'is_department_head'))
