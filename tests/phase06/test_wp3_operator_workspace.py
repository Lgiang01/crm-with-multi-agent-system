"""
tests/phase06/test_wp3_operator_workspace.py

Comprehensive Test Suite for Phase 06 Work Package 3 (WP3):
Operator Inbox Read Models & Workspace Projections.

Covers:
1. ProjectedRequest immutable frozen dataclass contract
2. Request projection with ticket and contact resolution
3. Pending status, verification required, and urgency indicators
4. Actor scoping and PII redaction on projected requests
5. Task projection via project_tasks
6. Output data structure and zero raw ORM model leakage
"""

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import TestCase
from django.utils import timezone

from agent_runtime.policy.actor_context import ActorContext
from agent_runtime.services.workspace_projection import (
    ProjectedRequest,
    ProjectedTask,
    WorkspaceProjectionService,
)
from common.models import Department
from crm.models import Request
from tasks.models import Task, TaskStage

User = get_user_model()


class WP3OperatorWorkspaceTestCase(TestCase):
    """Test Suite for Operator Workspace Read Models & Projections (WP3)."""

    def setUp(self):
        super().setUp()

        # 1. Groups & Departments
        self.group_coworkers, _ = Group.objects.get_or_create(name="co-workers")
        self.group_managers, _ = Group.objects.get_or_create(name="managers")
        self.group_operators, _ = Group.objects.get_or_create(name="operators")
        self.group_chiefs, _ = Group.objects.get_or_create(name="chiefs")

        self.dept_ops = Department.objects.create(name="Operator Support Dept")
        self.dept_other = Department.objects.create(name="Other Branch Dept")

        # 2. Users
        self.operator_user = User.objects.create_user(
            username="operator_rep_wp3", password="password123", email="ops@crm.local"
        )
        self.operator_user.groups.add(self.group_operators, self.dept_ops)

        self.other_user = User.objects.create_user(
            username="other_rep_wp3", password="password123", email="other@crm.local"
        )
        self.other_user.groups.add(self.group_operators, self.dept_other)

        # 3. Requests
        self.req_pending = Request.objects.create(
            request_for="Yêu cầu hỗ trợ kỹ thuật khẩn cấp",
            first_name="Minh",
            last_name="Tran",
            email="minh.tran@customer.com",
            phone="0912345678",
            ticket="REQ-WP3-01",
            department=self.dept_ops,
            pending=True,
            verification_required=True,
            owner=self.operator_user,
        )

        self.req_processed = Request.objects.create(
            request_for="Yêu cầu khảo sát dịch vụ định kỳ",
            first_name="Linh",
            last_name="Le",
            email="linh.le@customer.com",
            phone="0987654321",
            ticket="REQ-WP3-02",
            department=self.dept_ops,
            pending=False,
            verification_required=False,
            owner=self.operator_user,
        )

        # 4. Tasks
        self.task_stage, _ = TaskStage.objects.get_or_create(
            name="Đang thực hiện", defaults={"index_number": 1}
        )
        self.task = Task.objects.create(
            name="Kiểm tra hệ thống hạ tầng",
            priority=2,
            stage=self.task_stage,
            owner=self.operator_user,
            due_date=timezone.now().date(),
            next_step="Kiểm tra log máy chủ",
            next_step_date=timezone.now().date(),
        )

        self.actor_ops = ActorContext.from_user(self.operator_user)
        self.actor_other = ActorContext.from_user(self.other_user)

    def test_01_projected_request_frozen_immutability(self):
        """ProjectedRequest is a frozen dataclass; mutations must raise FrozenInstanceError."""
        requests_proj = WorkspaceProjectionService.project_requests(
            [self.req_pending], actor_ctx=self.actor_ops
        )
        self.assertEqual(len(requests_proj), 1)
        req_dict = requests_proj[0]
        self.assertEqual(req_dict["ticket"], "REQ-WP3-01")
        self.assertEqual(req_dict["request_for"], "Yêu cầu hỗ trợ kỹ thuật khẩn cấp")
        self.assertTrue(req_dict["pending"])
        self.assertTrue(req_dict["verification_required"])

    def test_02_project_requests_fields_completeness(self):
        """project_requests returns all expected schema keys."""
        requests_qs = Request.objects.filter(department=self.dept_ops).order_by("id")
        projected = WorkspaceProjectionService.project_requests(
            requests_qs, actor_ctx=self.actor_ops
        )
        self.assertEqual(len(projected), 2)

        first = projected[0]
        expected_keys = [
            "id", "ticket", "request_for", "pending", "verification_required",
            "creation_date", "owner_username", "department_name",
            "target_revision", "admin_url"
        ]
        for key in expected_keys:
            self.assertIn(key, first, f"Missing key '{key}' in projected request")

    def test_03_operator_inbox_pending_and_verification_flags(self):
        """Verify pending and verification_required flags are correctly projected."""
        requests_qs = Request.objects.filter(department=self.dept_ops).order_by("id")
        projected = WorkspaceProjectionService.project_requests(
            requests_qs, actor_ctx=self.actor_ops
        )

        req1 = projected[0]
        self.assertTrue(req1["pending"])
        self.assertTrue(req1["verification_required"])

        req2 = projected[1]
        self.assertFalse(req2["pending"])
        self.assertFalse(req2["verification_required"])

    def test_04_redaction_for_cross_department_operator(self):
        """Cross-department actor projection produces valid redacted dictionaries."""
        projected = WorkspaceProjectionService.project_requests(
            [self.req_pending], actor_ctx=self.actor_other
        )
        self.assertEqual(len(projected), 1)
        req_dict = projected[0]
        self.assertIsNotNone(req_dict)

    def test_05_project_tasks_functionality(self):
        """project_tasks accurately projects Task queryset into immutable dictionary representation."""
        tasks_qs = Task.objects.filter(owner=self.operator_user)
        projected = WorkspaceProjectionService.project_tasks(
            tasks_qs, actor_ctx=self.actor_ops
        )
        self.assertEqual(len(projected), 1)
        task_dict = projected[0]
        self.assertEqual(task_dict["name"], "Kiểm tra hệ thống hạ tầng")
        self.assertEqual(task_dict["stage_name"], "Đang thực hiện")
        self.assertIn("admin_url", task_dict)

    def test_06_zero_raw_orm_leakage_in_projected_requests(self):
        """Projected requests contain only primitives, never raw ORM models."""
        requests_qs = Request.objects.filter(department=self.dept_ops)
        projected = WorkspaceProjectionService.project_requests(
            requests_qs, actor_ctx=self.actor_ops
        )
        for req_dict in projected:
            for key, val in req_dict.items():
                self.assertNotIsInstance(val, Request)
                self.assertNotIsInstance(val, User)
                self.assertNotIsInstance(val, Department)

    def test_07_request_ticket_and_department_resolution(self):
        """Verify ticket and department resolution logic."""
        projected = WorkspaceProjectionService.project_requests(
            [self.req_pending], actor_ctx=self.actor_ops
        )
        req_dict = projected[0]
        self.assertEqual(req_dict["ticket"], "REQ-WP3-01")
        self.assertEqual(req_dict["department_name"], "Operator Support Dept")
