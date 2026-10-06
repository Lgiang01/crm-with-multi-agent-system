"""
tests/phase06/test_wp0_actor_context_sync.py

Unit tests verifying FINDING-03: Full synchronization between ActorContext and UserMiddleware:
- Additional role flags (is_task_operator, is_department_head, is_accountant)
- Upgrading operators with >1 department group to is_superoperator=True
- Session department override reading for chief/superuser/superoperator switching departments
"""
from datetime import date

from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser, Group
from django.test import RequestFactory, TestCase

from agent_runtime.policy.actor_context import ActorContext, check_actor_permission
from agent_runtime.policy.exceptions import PermissionDeniedError
from common.models import Department
from crm.models import Deal, Stage

User = get_user_model()


class TestWP0ActorContextSync(TestCase):
    """
    Test suite for WP0 Red-Team bug fix:
    FINDING-03: ActorContext synchronization with UserMiddleware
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
        self.group_accountants, _ = Group.objects.get_or_create(name='accountants')

        # Departments
        self.dept_alpha = Department.objects.create(name="Alpha Dept")
        self.dept_beta = Department.objects.create(name="Beta Dept")

        # Users
        self.user_taskop = User.objects.create_user(
            username="actor_taskop", password="password123", email="taskop@test.local"
        )
        self.user_taskop.groups.add(self.group_task_operators)

        self.user_depthead = User.objects.create_user(
            username="actor_depthead", password="password123", email="depthead@test.local"
        )
        self.user_depthead.groups.add(self.group_dept_heads, self.dept_alpha)

        self.user_accountant = User.objects.create_user(
            username="actor_accountant", password="password123", email="accountant@test.local"
        )
        self.user_accountant.groups.add(self.group_accountants)

        self.operator_single = User.objects.create_user(
            username="actor_op_single", password="password123", email="single@test.local"
        )
        self.operator_single.groups.add(self.group_operators, self.dept_alpha)

        self.operator_multi = User.objects.create_user(
            username="actor_op_multi", password="password123", email="multi@test.local"
        )
        self.operator_multi.groups.add(self.group_operators, self.dept_alpha, self.dept_beta)

        self.chief_user = User.objects.create_user(
            username="actor_chief", password="password123", email="chief@test.local"
        )
        self.chief_user.groups.add(self.group_chiefs, self.dept_alpha)

        self.superuser = User.objects.create_superuser(
            username="actor_super", password="password123", email="super@test.local"
        )

        # Stage & Deal in Beta Dept
        self.stage_beta = Stage.objects.create(name="Beta Stage", department=self.dept_beta, index_number=1)
        self.deal_beta = Deal.objects.create(
            name="Beta Deal",
            ticket="tk_beta",
            stage=self.stage_beta,
            department=self.dept_beta,
            owner=self.operator_multi,
            next_step_date=date(2026, 10, 15),
        )

    def test_actor_context_has_task_operator_flag(self):
        """ActorContext resolves is_task_operator=True from 'task_operators' group."""
        actor = ActorContext.from_user(self.user_taskop)
        self.assertTrue(hasattr(actor, 'is_task_operator'))
        self.assertTrue(actor.is_task_operator)
        self.assertFalse(actor.is_operator)

    def test_actor_context_has_department_head_flag(self):
        """ActorContext resolves is_department_head=True from 'department heads' group."""
        actor = ActorContext.from_user(self.user_depthead)
        self.assertTrue(hasattr(actor, 'is_department_head'))
        self.assertTrue(actor.is_department_head)
        self.assertEqual(actor.department_id, self.dept_alpha.id)

    def test_actor_context_has_accountant_flag(self):
        """ActorContext resolves is_accountant=True from 'accountants' group."""
        actor = ActorContext.from_user(self.user_accountant)
        self.assertTrue(hasattr(actor, 'is_accountant'))
        self.assertTrue(actor.is_accountant)

    def test_actor_context_upgrades_multi_dept_operator_to_superoperator(self):
        """
        FINDING-03: Operators with >1 department group are upgraded to is_superoperator=True
        and is_operator=False, identical to UserMiddleware logic.
        """
        actor = ActorContext.from_user(self.operator_multi)
        self.assertTrue(actor.is_superoperator, "Multi-department operator must be upgraded to superoperator")
        self.assertFalse(actor.is_operator, "Upgraded operator must not remain is_operator=True")

    def test_actor_context_single_dept_operator_remains_operator(self):
        """Operator with exactly 1 department group remains is_operator=True, not superoperator."""
        actor = ActorContext.from_user(self.operator_single)
        self.assertTrue(actor.is_operator)
        self.assertFalse(actor.is_superoperator)
        self.assertEqual(actor.department_id, self.dept_alpha.id)

    def test_actor_context_session_department_override_for_chief(self):
        """
        FINDING-03: When chief switches department via session['department_id'],
        ActorContext respects that session department.
        """
        request = self.factory.get('/site/')
        request.user = self.chief_user
        request.session = {'department_id': self.dept_beta.id}

        actor = ActorContext.from_user(self.chief_user, request=request)
        self.assertEqual(actor.department_id, self.dept_beta.id)
        self.assertTrue(actor.is_chief)

    def test_actor_context_session_department_all_for_chief(self):
        """When chief selects 'all' in session, department_id resolves to None (global view)."""
        request = self.factory.get('/site/')
        request.user = self.chief_user
        request.session = {'department_id': 'all'}

        actor = ActorContext.from_user(self.chief_user, request=request)
        self.assertIsNone(actor.department_id)

    def test_actor_context_home_department_when_no_session_override(self):
        """When chief has no session override, department_id resolves to home department."""
        actor = ActorContext.from_user(self.chief_user)
        self.assertEqual(actor.department_id, self.dept_alpha.id)

    def test_actor_context_from_request_object_directly(self):
        """ActorContext.from_user accepts a request instance as first argument."""
        request = self.factory.get('/site/')
        request.user = self.chief_user
        request.session = {'department_id': self.dept_beta.id}

        actor = ActorContext.from_user(request)
        self.assertEqual(actor.username, "actor_chief")
        self.assertEqual(actor.department_id, self.dept_beta.id)

    def test_actor_context_superuser_session_override(self):
        """Superuser with session department override resolves that department_id."""
        request = self.factory.get('/site/')
        request.user = self.superuser
        request.session = {'department_id': self.dept_alpha.id}

        actor = ActorContext.from_user(self.superuser, request=request)
        self.assertTrue(actor.is_superuser)
        self.assertEqual(actor.department_id, self.dept_alpha.id)

    def test_actor_context_upgraded_superoperator_permission_check(self):
        """Upgraded superoperator has global permission on cross-department objects."""
        actor = ActorContext.from_user(self.operator_multi)
        self.assertTrue(actor.is_superoperator)
        has_perm = check_actor_permission(actor, self.deal_beta)
        self.assertTrue(has_perm, "Superoperator must have permission on deal in Beta Dept")

    def test_actor_context_unauthenticated_raises_error(self):
        """Unauthenticated user raises PermissionDeniedError with code UNAUTHENTICATED_ACTOR."""
        anon = AnonymousUser()
        with self.assertRaises(PermissionDeniedError) as ctx:
            ActorContext.from_user(anon)
        self.assertEqual(ctx.exception.reason_code, 'UNAUTHENTICATED_ACTOR')

        with self.assertRaises(PermissionDeniedError):
            ActorContext.from_user(None)
