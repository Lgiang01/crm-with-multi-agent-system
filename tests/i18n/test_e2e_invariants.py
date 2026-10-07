"""
tests/i18n/test_e2e_invariants.py

Verification suite for Work Package 5 (Steel-Browser & E2E Invariants Verification):
- Verifies Adversarial Role Matrix (Superuser Admin, Garry Chief, Alice Sales).
- Verifies Layout & State Invariants across views.
- Asserts strict adherence to Vietnamese approved glossary:
  - Deal -> Thương vụ
  - Lead -> Khách hàng tiềm năng
  - Workspace -> Không gian làm việc (strict prohibition of 'Bàn làm việc')
  - Action Proposal -> Đề xuất hành động
"""

from django.test import TestCase, Client
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils import translation

User = get_user_model()


class TestE2EInvariantsLocalization(TestCase):
    """End-to-end integration and invariants test across user roles and views."""

    def setUp(self):
        super().setUp()
        translation.activate('vi')
        self.client = Client()

        from django.contrib.auth.models import Group
        from common.models import Department
        coworkers_group, _ = Group.objects.get_or_create(name='co-workers')
        managers_group, _ = Group.objects.get_or_create(name='managers')
        operators_group, _ = Group.objects.get_or_create(name='operators')
        dept_sales, _ = Department.objects.get_or_create(name='Global sales')

        # Retrieve or create test users
        self.admin_user, _ = User.objects.get_or_create(
            username="admin_e2e",
            defaults={"is_staff": True, "is_superuser": True}
        )
        self.chief_user, _ = User.objects.get_or_create(
            username="chief_e2e",
            defaults={"is_staff": True}
        )
        self.chief_user.groups.add(coworkers_group, operators_group, dept_sales)

        self.sales_user, _ = User.objects.get_or_create(
            username="sales_e2e",
            defaults={"is_staff": True}
        )
        self.sales_user.groups.add(coworkers_group, managers_group, dept_sales)

    def tearDown(self):
        translation.deactivate()
        super().tearDown()

    def test_role_admin_dashboard_invariants(self):
        """Admin user dashboard must be in Vietnamese and adhere to glossary invariants."""
        self.client.force_login(self.admin_user)
        response = self.client.get('/vi/123/')
        self.assertEqual(response.status_code, 200)
        content = response.content.decode('utf-8')

        # Invariants
        self.assertIn("Không gian làm việc", content)
        self.assertNotIn("Bàn làm việc", content)
        self.assertIn("Thương vụ", content)
        self.assertIn("Khách hàng tiềm năng", content)

    def test_role_sales_workspace_invariants(self):
        """Sales workspace view must render Vietnamese labels and preserve invariants."""
        self.client.force_login(self.sales_user)
        response = self.client.get('/workspace/sales')
        self.assertEqual(response.status_code, 200)
        content = response.content.decode('utf-8')

        self.assertIn("Kinh doanh của tôi", content)
        self.assertIn("Không gian làm việc", content)
        self.assertNotIn("Bàn làm việc", content)
        self.assertIn("Tổng số thương vụ", content)
        self.assertIn("Khách hàng tiềm năng", content)

    def test_role_operator_workspace_invariants(self):
        """Operator workspace view must render Vietnamese labels."""
        self.client.force_login(self.chief_user)
        response = self.client.get('/workspace/operator')
        self.assertEqual(response.status_code, 200)
        content = response.content.decode('utf-8')

        self.assertIn("Hộp thư trực ban", content)
        self.assertIn("Không gian làm việc", content)
        self.assertNotIn("Bàn làm việc", content)

    def test_action_proposal_queue_invariants(self):
        """Governance ActionProposal queue must contain Vietnamese HITL labels."""
        self.client.force_login(self.admin_user)
        response = self.client.get('/vi/123/agent_runtime/actionproposal/')
        self.assertEqual(response.status_code, 200)
        content = response.content.decode('utf-8')

        self.assertIn("Đề xuất hành động", content)
        self.assertIn("Môi trường thực thi Agent", content)
        self.assertNotIn("Bàn làm việc", content)
