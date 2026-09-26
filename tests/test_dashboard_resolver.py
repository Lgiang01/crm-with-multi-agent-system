from unittest.mock import Mock
from django.test import TestCase, RequestFactory
from django.contrib.auth.models import AnonymousUser

from common.site.dashboard import (
    resolve_dashboard_kind,
    get_dashboard_context,
    KIND_ADMIN_OPS,
    KIND_CHIEF,
    KIND_OPERATOR,
    KIND_SALES,
    KIND_TASK,
    KIND_GENERAL,
)


class DashboardResolverTestCase(TestCase):
    """
    Unit test matrix for primary dashboard role resolver and context contract.
    Ensures deterministic precedence and scope safety.
    """

    def test_superuser_resolves_to_admin_ops(self):
        user = Mock(is_superuser=True, is_superoperator=False, is_chief=False,
                    is_operator=False, is_manager=False, is_task_operator=False)
        self.assertEqual(resolve_dashboard_kind(user), KIND_ADMIN_OPS)

    def test_superoperator_resolves_to_admin_ops(self):
        user = Mock(is_superuser=False, is_superoperator=True, is_chief=True,
                    is_operator=False, is_manager=False, is_task_operator=False)
        self.assertEqual(resolve_dashboard_kind(user), KIND_ADMIN_OPS)

    def test_chief_resolves_to_chief(self):
        user = Mock(is_superuser=False, is_superoperator=False, is_chief=True,
                    is_operator=False, is_manager=True, is_task_operator=False)
        self.assertEqual(resolve_dashboard_kind(user), KIND_CHIEF)

    def test_operator_resolves_to_operator(self):
        user = Mock(is_superuser=False, is_superoperator=False, is_chief=False,
                    is_operator=True, is_manager=True, is_task_operator=False)
        self.assertEqual(resolve_dashboard_kind(user), KIND_OPERATOR)

    def test_manager_resolves_to_sales(self):
        user = Mock(is_superuser=False, is_superoperator=False, is_chief=False,
                    is_operator=False, is_manager=True, is_task_operator=True)
        self.assertEqual(resolve_dashboard_kind(user), KIND_SALES)

    def test_task_operator_resolves_to_task(self):
        user = Mock(is_superuser=False, is_superoperator=False, is_chief=False,
                    is_operator=False, is_manager=False, is_task_operator=True)
        self.assertEqual(resolve_dashboard_kind(user), KIND_TASK)

    def test_regular_user_resolves_to_general(self):
        user = Mock(is_superuser=False, is_superoperator=False, is_chief=False,
                    is_operator=False, is_manager=False, is_task_operator=False)
        self.assertEqual(resolve_dashboard_kind(user), KIND_GENERAL)

    def test_dashboard_context_contract_superuser(self):
        rf = RequestFactory()
        request = rf.get('/vi/123/')
        request.user = Mock(is_superuser=True, is_superoperator=False, is_chief=False,
                            is_operator=False, is_manager=False, is_task_operator=False,
                            department_id=None)
        
        ctx = get_dashboard_context(request)
        self.assertEqual(ctx['kind'], KIND_ADMIN_OPS)
        self.assertIn('generated_at', ctx)
        self.assertEqual(str(ctx['scope']), "Toàn hệ thống")
        self.assertIsInstance(ctx['modules'], dict)
        self.assertIsInstance(ctx['links'], dict)

    def test_dashboard_context_contract_scoped_user(self):
        rf = RequestFactory()
        request = rf.get('/vi/123/')
        request.user = Mock(is_superuser=False, is_superoperator=False, is_chief=False,
                            is_operator=False, is_manager=True, is_task_operator=False,
                            department_id=4)
        
        ctx = get_dashboard_context(request)
        self.assertEqual(ctx['kind'], KIND_SALES)
        self.assertEqual(ctx['scope'], "Department #4")
