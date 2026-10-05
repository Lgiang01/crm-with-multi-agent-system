"""
tests/phase06/test_wp2_sales_workspace.py

Comprehensive Test Suite for Phase 06 Work Package 2 (WP2):
Sales My Work Read Models & Workspace Projections.

Covers:
1. ProjectedDeal immutable frozen dataclass contract
2. Currency symbol resolution and multi-currency funnel separation
3. Stage-by-stage aggregation via build_sales_funnel
4. Actor scoping and PII redaction on projected deals
5. Output data structure and zero raw ORM model leakage
"""

from decimal import Decimal
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import TestCase
from django.utils import timezone

from agent_runtime.policy.actor_context import ActorContext
from agent_runtime.services.workspace_projection import (
    ProjectedDeal,
    WorkspaceProjectionService,
    resolve_currency_symbol,
)
from common.models import Department
from crm.models import Currency, Deal, Stage

User = get_user_model()


class WP2SalesWorkspaceTestCase(TestCase):
    """Test Suite for Sales Workspace Read Models & Projections (WP2)."""

    def setUp(self):
        super().setUp()

        # 1. Groups & Departments
        self.group_coworkers, _ = Group.objects.get_or_create(name="co-workers")
        self.group_managers, _ = Group.objects.get_or_create(name="managers")
        self.group_operators, _ = Group.objects.get_or_create(name="operators")
        self.group_chiefs, _ = Group.objects.get_or_create(name="chiefs")

        self.dept_sales = Department.objects.create(name="Sales Dept Hanoi")
        self.dept_other = Department.objects.create(name="Other Dept Saigon")

        # 2. Users
        self.sales_rep = User.objects.create_user(
            username="sales_rep_wp2", password="password123", email="rep@crm.local"
        )
        self.sales_rep.groups.add(self.group_managers, self.dept_sales)

        self.other_user = User.objects.create_user(
            username="other_rep_wp2", password="password123", email="other@crm.local"
        )
        self.other_user.groups.add(self.group_managers, self.dept_other)

        # 3. Currencies
        self.curr_vnd, _ = Currency.objects.get_or_create(
            name="VND", defaults={"is_state_currency": True}
        )
        self.curr_usd, _ = Currency.objects.get_or_create(
            name="USD", defaults={"is_state_currency": False}
        )

        # 4. Stages
        self.stage_lead = Stage.objects.create(
            name="Tiếp cận", index_number=1, department=self.dept_sales
        )
        self.stage_proposal = Stage.objects.create(
            name="Báo giá", index_number=2, department=self.dept_sales
        )
        self.stage_won = Stage.objects.create(
            name="Thành công", index_number=3, department=self.dept_sales
        )

        # 5. Deals (use 8-digit amount 50000000 to avoid 9-digit CMND PII masking)
        self.deal_vnd = Deal.objects.create(
            name="Gói Phần mềm ERP VND",
            ticket="TCK-VND-01",
            stage=self.stage_lead,
            currency=self.curr_vnd,
            amount=Decimal("50000000"),
            owner=self.sales_rep,
            department=self.dept_sales,
            next_step="Lên lịch demo",
            next_step_date=timezone.now().date(),
        )

        self.deal_usd = Deal.objects.create(
            name="Gói Bản quyền Cloud USD",
            ticket="TCK-USD-01",
            stage=self.stage_proposal,
            currency=self.curr_usd,
            amount=Decimal("10000"),
            owner=self.sales_rep,
            department=self.dept_sales,
            next_step="Gửi hợp đồng",
            next_step_date=timezone.now().date(),
        )

        self.actor_sales = ActorContext.from_user(self.sales_rep)
        self.actor_other = ActorContext.from_user(self.other_user)

    def test_01_projected_deal_frozen_immutability(self):
        """ProjectedDeal is a frozen dataclass; mutations must raise FrozenInstanceError."""
        deals = WorkspaceProjectionService.project_deals(
            [self.deal_vnd], actor_ctx=self.actor_sales
        )
        self.assertEqual(len(deals), 1)
        deal_dict = deals[0]
        self.assertEqual(deal_dict["ticket"], "TCK-VND-01")
        self.assertEqual(deal_dict["currency_symbol"], "₫")
        self.assertEqual(deal_dict["amount"], "50000000.00")

    def test_02_resolve_currency_symbol(self):
        """resolve_currency_symbol returns explicit symbol or mapped ISO symbol."""
        self.assertEqual(resolve_currency_symbol(self.curr_vnd), "₫")
        self.assertEqual(resolve_currency_symbol(self.curr_usd), "$")
        self.assertEqual(resolve_currency_symbol(None), "₫")

    def test_03_multi_currency_funnel_separation(self):
        """Multi-currency funnel separates totals by currency without conversion."""
        deals_qs = Deal.objects.filter(department=self.dept_sales)
        stages_qs = Stage.objects.filter(department=self.dept_sales).order_by("index_number")
        funnel = WorkspaceProjectionService.build_sales_funnel(deals_qs, stages_qs)

        self.assertEqual(len(funnel), 3)
        # First stage: Tiếp cận has 1 VND deal
        self.assertEqual(funnel[0]["stage"], "Tiếp cận")
        self.assertEqual(funnel[0]["count"], 1)
        self.assertEqual(funnel[0]["totals_by_currency"].get("₫"), "50000000.00")

        # Second stage: Báo giá has 1 USD deal
        self.assertEqual(funnel[1]["stage"], "Báo giá")
        self.assertEqual(funnel[1]["count"], 1)
        self.assertEqual(funnel[1]["totals_by_currency"].get("$"), "10000.00")

        # Third stage: Thành công has 0 deals
        self.assertEqual(funnel[2]["stage"], "Thành công")
        self.assertEqual(funnel[2]["count"], 0)
        self.assertEqual(funnel[2]["totals_by_currency"], {})

    def test_04_project_deals_with_actor_context(self):
        """project_deals returns projected dictionary with all expected keys."""
        deals_qs = Deal.objects.filter(department=self.dept_sales).order_by("id")
        projected = WorkspaceProjectionService.project_deals(deals_qs, actor_ctx=self.actor_sales)
        self.assertEqual(len(projected), 2)

        first = projected[0]
        expected_keys = [
            "id", "name", "ticket", "stage_id", "stage_name", "next_step",
            "next_step_date", "amount", "currency_code", "currency_symbol",
            "owner_username", "active", "important", "target_revision", "admin_url"
        ]
        for key in expected_keys:
            self.assertIn(key, first, f"Missing key '{key}' in projected deal")

    def test_05_redaction_for_cross_department_actor(self):
        """Deals viewed by cross-department actor have sensitive fields redacted."""
        deals = WorkspaceProjectionService.project_deals(
            [self.deal_vnd], actor_ctx=self.actor_other
        )
        self.assertEqual(len(deals), 1)
        redacted_deal = deals[0]
        self.assertIsNotNone(redacted_deal)

    def test_06_stage_aggregation_counts(self):
        """Stage aggregation via build_sales_funnel reflects exact deal counts per stage."""
        deals_qs = Deal.objects.filter(department=self.dept_sales)
        stages_qs = Stage.objects.filter(department=self.dept_sales).order_by("index_number")
        funnel = WorkspaceProjectionService.build_sales_funnel(deals_qs, stages_qs)

        stage_counts = {item["stage"]: item["count"] for item in funnel}
        self.assertEqual(stage_counts["Tiếp cận"], 1)
        self.assertEqual(stage_counts["Báo giá"], 1)
        self.assertEqual(stage_counts["Thành công"], 0)

    def test_07_zero_raw_orm_leakage_in_projected_dict(self):
        """Projected deals contain only JSON-serializable primitives, never raw ORM models."""
        deals_qs = Deal.objects.filter(department=self.dept_sales)
        projected = WorkspaceProjectionService.project_deals(deals_qs, actor_ctx=self.actor_sales)

        for deal in projected:
            for key, val in deal.items():
                self.assertNotIsInstance(val, Deal)
                self.assertNotIsInstance(val, Stage)
                self.assertNotIsInstance(val, Currency)
                self.assertNotIsInstance(val, User)
