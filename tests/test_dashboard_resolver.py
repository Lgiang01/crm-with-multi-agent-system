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

    def test_dashboard_context_chief(self):
        rf = RequestFactory()
        request = rf.get('/vi/123/')
        request.user = Mock(is_superuser=False, is_superoperator=False, is_chief=True,
                            is_operator=False, is_manager=False, is_task_operator=False,
                            department_id=2)
        ctx = get_dashboard_context(request)
        self.assertEqual(ctx['kind'], KIND_CHIEF)
        self.assertIn('chief_aggregate', ctx['modules'])

    def test_dashboard_context_operator(self):
        rf = RequestFactory()
        request = rf.get('/vi/123/')
        request.user = Mock(is_superuser=False, is_superoperator=False, is_chief=False,
                            is_operator=True, is_manager=False, is_task_operator=False,
                            department_id=2)
        ctx = get_dashboard_context(request)
        self.assertEqual(ctx['kind'], KIND_OPERATOR)
        self.assertIn('operator_intake', ctx['modules'])

    def test_dashboard_context_task(self):
        rf = RequestFactory()
        request = rf.get('/vi/123/')
        request.user = Mock(is_superuser=False, is_superoperator=False, is_chief=False,
                            is_operator=False, is_manager=False, is_task_operator=True,
                            department_id=2)
        ctx = get_dashboard_context(request)
        self.assertEqual(ctx['kind'], KIND_TASK)
        self.assertIn('task_workload', ctx['modules'])

    def test_templates_render_without_errors(self):
        from django.template.loader import render_to_string
        template_names = [
            'admin/dashboards/sales_dashboard.html',
            'admin/dashboards/task_dashboard.html',
            'admin/dashboards/operator_dashboard.html',
            'admin/dashboards/chief_dashboard.html',
            'admin/dashboards/admin_dashboard.html',
            'admin/dashboards/general_dashboard.html',
        ]
        context = {
            'dashboard': {
                'scope': 'Test Scope',
                'modules': {
                    'sales_pipeline': {'state': 'ready', 'total_deals': 5, 'total_leads': 3, 'funnel': [], 'next_steps': []},
                    'task_workload': {'state': 'ready', 'total_tasks': 4, 'overdue_count': 1, 'tasks': []},
                    'operator_intake': {'state': 'ready', 'total_requests': 2, 'requests': []},
                    'chief_aggregate': {'state': 'ready', 'total_deals': 10, 'total_leads': 6, 'total_requests': 2, 'funnel': [], 'recent_deals': []},
                    'admin_overview': {'state': 'ready', 'total_deals': 20, 'total_leads': 15, 'total_tasks': 12, 'total_requests': 5, 'overdue_tasks': 2},
                }
            },
            'app_list': [
                {
                    'name': 'CRM',
                    'app_label': 'crm',
                    'app_url': '/admin/crm/',
                    'models': [
                        {'name': 'Giao dịch', 'object_name': 'Deal', 'admin_url': '/admin/crm/deal/', 'add_url': '/admin/crm/deal/add/', 'counter': 5},
                        {'name': 'Khách hàng', 'object_name': 'Lead', 'admin_url': '/admin/crm/lead/', 'add_url': '/admin/crm/lead/add/', 'counter': 3},
                    ]
                }
            ]
        }
        for tmpl in template_names:
            rendered = render_to_string(tmpl, context)
            self.assertTrue(len(rendered) > 0, f"Template {tmpl} rendered empty!")
            self.assertIn('Test Scope', rendered, f"Template {tmpl} missing scope label!")

