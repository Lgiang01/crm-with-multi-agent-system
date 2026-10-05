"""
tests/phase06/test_wp0_scoping_fixes.py

Unit and regression tests verifying FINDING-01 (fail-closed CRM scoping)
and FINDING-07 (distinct Task queryset scoping across all branches).
"""
from datetime import date
from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser, Group
from django.test import RequestFactory, TestCase

from common.models import Department
from common.utils.usermiddleware import set_user_department, set_user_groups
from crm.models import Deal, Stage
from crm.utils.scoping import get_crm_scoped_queryset
from tasks.models import Task, TaskStage
from tasks.utils.scoping import get_task_scoped_queryset

User = get_user_model()


class TestWP0ScopingFixes(TestCase):
    """
    Test suite for WP0 Red-Team bug fixes:
    FINDING-01: Fail-closed scoping in crm/utils/scoping.py
    FINDING-07: .distinct() enforcement in tasks/utils/scoping.py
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
        self.group_accountants, _ = Group.objects.get_or_create(name='accountants')

        # Departments
        self.dept_sales = Department.objects.create(name="WP0 Sales Department")
        self.dept_support = Department.objects.create(name="WP0 Support Department")
        self.dept_hr = Department.objects.create(name="WP0 HR Department")

        # Users
        self.admin_user = User.objects.create_superuser(
            username="wp0_admin", password="password123", email="admin@wp0.local"
        )
        self.chief_user = User.objects.create_user(
            username="wp0_chief", password="password123", email="chief@wp0.local"
        )
        self.chief_user.groups.add(self.group_chiefs, self.dept_sales)
        self.chief_user.is_chief = True

        self.accountant_user = User.objects.create_user(
            username="wp0_accountant", password="password123", email="accountant@wp0.local"
        )
        self.accountant_user.groups.add(self.group_accountants)
        self.accountant_user.is_accountant = True

        self.operator_sales = User.objects.create_user(
            username="wp0_op_sales", password="password123", email="opsales@wp0.local"
        )
        self.operator_sales.groups.add(self.group_operators, self.dept_sales)

        self.superoperator_user = User.objects.create_user(
            username="wp0_superop", password="password123", email="superop@wp0.local"
        )
        self.superoperator_user.groups.add(self.group_superoperators, self.dept_sales, self.dept_support)
        self.superoperator_user.is_superoperator = True

        self.user_no_dept = User.objects.create_user(
            username="wp0_nodept", password="password123", email="nodept@wp0.local"
        )
        self.user_no_dept.groups.add(self.group_managers)  # in managers, but NO department group

        self.task_operator_user = User.objects.create_user(
            username="wp0_taskop", password="password123", email="taskop@wp0.local"
        )
        self.task_operator_user.groups.add(self.group_task_operators)
        self.task_operator_user.is_task_operator = True

        # Stages & Deals
        self.stage_sales = Stage.objects.create(name="Stage Sales", department=self.dept_sales, index_number=1)
        self.stage_support = Stage.objects.create(name="Stage Support", department=self.dept_support, index_number=2)
        self.stage_hr = Stage.objects.create(name="Stage HR", department=self.dept_hr, index_number=3)

        self.deal_sales = Deal.objects.create(
            name="Sales Deal 101",
            ticket="tk_sales_101",
            stage=self.stage_sales,
            department=self.dept_sales,
            owner=self.operator_sales,
            next_step_date=date(2026, 10, 15),
        )
        self.deal_support = Deal.objects.create(
            name="Support Deal 102",
            ticket="tk_supp_102",
            stage=self.stage_support,
            department=self.dept_support,
            owner=self.superoperator_user,
            next_step_date=date(2026, 10, 15),
        )
        self.deal_hr = Deal.objects.create(
            name="HR Deal 103",
            ticket="tk_hr_103",
            stage=self.stage_hr,
            department=self.dept_hr,
            owner=self.admin_user,
            next_step_date=date(2026, 10, 15),
        )

        # Task Stage & Tasks
        self.task_stage = TaskStage.objects.create(name="General Stage", active=True, index_number=1)
        self.task = Task.objects.create(
            name="Multi-role Task",
            stage=self.task_stage,
            owner=self.operator_sales,
            due_date=date(2026, 11, 1),
        )
        # operator_sales is already owner, now add as responsible and subscriber too
        self.task.responsible.add(self.operator_sales)
        self.task.subscribers.add(self.operator_sales)

    # --- CRM Scoping Tests (FINDING-01) ---

    def test_crm_scoping_standard_user_with_department(self):
        """User with user.department_id set gets only records matching that department."""
        self.operator_sales.department_id = self.dept_sales.id
        qs = get_crm_scoped_queryset(Deal.objects.all(), self.operator_sales)
        self.assertEqual(qs.count(), 1)
        self.assertIn(self.deal_sales, qs)
        self.assertNotIn(self.deal_support, qs)
        self.assertNotIn(self.deal_hr, qs)

    def test_crm_scoping_standard_user_without_department_id_resolves_via_groups(self):
        """When user.department_id is None, fail-closed scoping resolves department from user.groups."""
        user = User.objects.get(id=self.operator_sales.id)
        self.assertIsNone(getattr(user, 'department_id', None))

        qs = get_crm_scoped_queryset(Deal.objects.all(), user)
        self.assertEqual(qs.count(), 1)
        self.assertIn(self.deal_sales, qs)
        self.assertNotIn(self.deal_support, qs)

    def test_crm_scoping_user_with_no_department_fails_closed(self):
        """User with no department_id and no department group receives empty queryset (fail-closed)."""
        qs = get_crm_scoped_queryset(Deal.objects.all(), self.user_no_dept)
        self.assertEqual(qs.count(), 0)

    def test_crm_scoping_ajax_request_fail_closed_prevents_leak(self):
        """
        FINDING-01: Simulates AJAX request where UserMiddleware skips set_user_department.
        Fail-closed scoping must resolve user's department and prevent cross-department data leaks.
        """
        request = self.factory.get('/crm/deal/', HTTP_X_REQUESTED_WITH='XMLHttpRequest')
        user = User.objects.get(id=self.operator_sales.id)
        request.user = user

        groups = user.groups.all()
        set_user_groups(request, groups)
        set_user_department(request, groups)

        # Department was NOT set on request.user by middleware due to XMLHttpRequest header
        self.assertIsNone(getattr(request.user, 'department_id', None))

        # BUT get_crm_scoped_queryset fail-closes: scopes to Sales Dept, does NOT leak Support or HR!
        scoped_qs = get_crm_scoped_queryset(Deal.objects.all(), request.user)
        self.assertEqual(scoped_qs.count(), 1)
        self.assertIn(self.deal_sales, scoped_qs)
        self.assertNotIn(self.deal_support, scoped_qs)
        self.assertNotIn(self.deal_hr, scoped_qs)

    def test_crm_scoping_superuser_unrestricted(self):
        """Superuser without department filter sees all deals."""
        self.admin_user.department_id = None
        qs = get_crm_scoped_queryset(Deal.objects.all(), self.admin_user)
        self.assertEqual(qs.count(), 3)

    def test_crm_scoping_chief_unrestricted_without_dept_filter(self):
        """Chief without department filter sees all deals (global scope)."""
        self.chief_user.department_id = None
        qs = get_crm_scoped_queryset(Deal.objects.all(), self.chief_user)
        self.assertEqual(qs.count(), 3)

    def test_crm_scoping_accountant_unrestricted_without_dept_filter(self):
        """Accountant without department filter sees all deals."""
        self.accountant_user.department_id = None
        qs = get_crm_scoped_queryset(Deal.objects.all(), self.accountant_user)
        self.assertEqual(qs.count(), 3)

    def test_crm_scoping_superoperator_scoped_to_assigned_departments(self):
        """Superoperator without department filter sees only deals from their assigned departments."""
        self.superoperator_user.department_id = None
        qs = get_crm_scoped_queryset(Deal.objects.all(), self.superoperator_user)
        self.assertEqual(qs.count(), 2)
        self.assertIn(self.deal_sales, qs)
        self.assertIn(self.deal_support, qs)
        self.assertNotIn(self.deal_hr, qs)

    def test_crm_scoping_superoperator_filtered_when_department_selected(self):
        """Superoperator with department_id set is scoped only to that department."""
        self.superoperator_user.department_id = self.dept_sales.id
        qs = get_crm_scoped_queryset(Deal.objects.all(), self.superoperator_user)
        self.assertEqual(qs.count(), 1)
        self.assertIn(self.deal_sales, qs)
        self.assertNotIn(self.deal_support, qs)

    def test_crm_scoping_unauthenticated_or_anonymous_returns_none(self):
        """Anonymous or unauthenticated user returns qs.none()."""
        anon = AnonymousUser()
        qs1 = get_crm_scoped_queryset(Deal.objects.all(), anon)
        qs2 = get_crm_scoped_queryset(Deal.objects.all(), None)
        self.assertEqual(qs1.count(), 0)
        self.assertEqual(qs2.count(), 0)

    # --- Task Scoping Tests (FINDING-07) ---

    def test_task_scoping_distinct_prevents_duplicates_when_owner_and_responsible(self):
        """
        FINDING-07: When a user is both owner and in responsible list,
        get_task_scoped_queryset returns distinct results without duplicates.
        """
        request = self.factory.get('/tasks/task/')
        request.user = self.operator_sales
        set_user_groups(request, self.operator_sales.groups.all())

        scoped_qs = get_task_scoped_queryset(Task.objects.all(), self.operator_sales, model_class=Task, request=request)
        # Even though user matches owner, responsible, and subscribers, count must be exactly 1
        self.assertEqual(scoped_qs.count(), 1)
        self.assertEqual(list(scoped_qs), [self.task])

    def test_task_scoping_distinct_prevents_duplicates_with_subscribers(self):
        """When user is owner and subscriber, task queryset is distinct."""
        scoped_qs = get_task_scoped_queryset(Task.objects.all(), self.operator_sales, model_class=Task)
        self.assertEqual(scoped_qs.count(), 1)

    def test_task_scoping_superuser_chief_task_operator_distinct(self):
        """Superuser, Chief, and Task Operator branches all call .distinct()."""
        admin_qs = get_task_scoped_queryset(Task.objects.all(), self.admin_user)
        chief_qs = get_task_scoped_queryset(Task.objects.all(), self.chief_user)
        taskop_qs = get_task_scoped_queryset(Task.objects.all(), self.task_operator_user)

        self.assertEqual(admin_qs.count(), 1)
        self.assertEqual(chief_qs.count(), 1)
        self.assertEqual(taskop_qs.count(), 1)

    def test_task_scoping_unauthenticated_user_returns_none(self):
        """Unauthenticated user returns empty task queryset."""
        anon = AnonymousUser()
        qs = get_task_scoped_queryset(Task.objects.all(), anon)
        self.assertEqual(qs.count(), 0)
