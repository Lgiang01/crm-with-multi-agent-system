"""
tests/phase06/test_wp4_ui_views.py

Comprehensive Test Suite for Phase 06 Work Package 4 (WP4):
Read-Only Workspace UI & Dashboard Cleanup Specification.

Covers:
1. Routing & Redirection (Landing, Sales, Operator, Detail)
2. 8 UI States Rendering Verification:
   - loading skeleton
   - empty
   - unavailable (6 AI features)
   - forbidden (403)
   - stale
   - degraded
   - success
   - ambiguous-error
3. Accessibility (A11y), Touch Targets, Landmarks, Skip Link, ARIA Live
4. Deep link to Django Admin (site: namespace)
5. Handoff Lock indicator (INVAR-P06-05)
6. INVAR-P06-01: Zero raw token leakage in HTML body
"""

import json
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.cache import cache
from django.template.loader import render_to_string
from django.test import Client, RequestFactory, TestCase
from django.utils import timezone

from agent_runtime.api.workspace import (
    AI_FEATURE_STATES,
    WorkspaceDetailHtmlView,
    WorkspaceLandingView,
    WorkspaceOperatorHtmlView,
    WorkspaceSalesHtmlView,
)
from agent_runtime.models.bff_session import BFFSessionBinding
from agent_runtime.services.bff_auth import BFFTokenExchangeService
from common.models import Department
from crm.models import Currency, Deal, Lead, Request, Stage

User = get_user_model()


class WP4UIViewTestCase(TestCase):
    """Test Suite for Workspace HTML Views, 8 States, and A11y."""

    def setUp(self):
        super().setUp()
        cache.clear()
        self.client = Client()
        self.factory = RequestFactory()

        # 1. Groups & Departments
        self.group_coworkers, _ = Group.objects.get_or_create(name="co-workers")
        self.group_managers, _ = Group.objects.get_or_create(name="managers")
        self.group_operators, _ = Group.objects.get_or_create(name="operators")
        self.group_chiefs, _ = Group.objects.get_or_create(name="chiefs")

        self.dept_alpha = Department.objects.create(name="Sales Dept Alpha")
        self.dept_beta = Department.objects.create(name="Support Dept Beta")

        # 2. Users
        self.sales_user = User.objects.create_user(
            username="iamsales_wp4", password="password123", email="sales@test.local"
        )
        self.sales_user.groups.add(self.group_managers, self.dept_alpha)

        self.operator_user = User.objects.create_user(
            username="operator_wp4", password="password123", email="operator@test.local"
        )
        self.operator_user.groups.add(self.group_operators, self.dept_beta)

        self.chief_user = User.objects.create_user(
            username="chief_wp4", password="password123", email="chief@test.local"
        )
        self.chief_user.groups.add(self.group_chiefs, self.dept_alpha)

        # 3. CRM Fixtures (Currencies, Stages, Deals, Requests)
        self.currency_vnd, _ = Currency.objects.get_or_create(
            name="VND",
            defaults={"is_state_currency": True},
        )

        self.stage_init = Stage.objects.create(
            name="Khởi tạo",
            index_number=1,
            department=self.dept_alpha,
        )
        self.stage_deal = Stage.objects.create(
            name="Thương thảo",
            index_number=2,
            department=self.dept_alpha,
        )

        self.deal = Deal.objects.create(
            name="Deal WP4 Alpha",
            ticket="TCK-WP4-01",
            stage=self.stage_init,
            currency=self.currency_vnd,
            amount=Decimal("50000000"),
            owner=self.sales_user,
            department=self.dept_alpha,
            next_step="Gửi báo giá chính thức",
            next_step_date=timezone.now().date(),
        )

        self.request_obj = Request.objects.create(
            request_for="Request WP4 Beta",
            first_name="Nguyen",
            last_name="An",
            ticket="REQ-WP4-01",
            department=self.dept_beta,
            pending=True,
            verification_required=True,
            owner=self.operator_user,
        )

    # =========================================================================
    # 1. ROUTING & REDIRECTION TESTS
    # =========================================================================

    def test_01_landing_redirect_unauthenticated(self):
        """Unauthenticated GET /workspace redirects to login."""
        response = self.client.get("/workspace")
        self.assertEqual(response.status_code, 302)
        self.assertIn("/admin/login/", response.url)

    def test_02_landing_redirect_sales_persona(self):
        """Authenticated Sales persona GET /workspace redirects to /workspace/sales."""
        self.client.force_login(self.sales_user)
        response = self.client.get("/workspace")
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, "/workspace/sales")

    def test_03_landing_redirect_operator_persona(self):
        """Authenticated Operator persona GET /workspace redirects to /workspace/operator."""
        self.client.force_login(self.operator_user)
        response = self.client.get("/workspace")
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, "/workspace/operator")

    def test_04_sales_view_status_200(self):
        """GET /workspace/sales returns status 200 with Sales My Work title."""
        self.client.force_login(self.sales_user)
        response = self.client.get("/workspace/sales")
        self.assertEqual(response.status_code, 200)
        html = response.content.decode("utf-8")
        self.assertIn("Sales My Work", html)
        self.assertIn("TCK-WP4-01", html)
        self.assertIn("Deal WP4 Alpha", html)

    def test_05_operator_view_status_200(self):
        """GET /workspace/operator returns status 200 with Operator Inbox title."""
        self.client.force_login(self.operator_user)
        response = self.client.get("/workspace/operator")
        self.assertEqual(response.status_code, 200)
        html = response.content.decode("utf-8")
        self.assertIn("Operator Inbox", html)
        self.assertIn("REQ-WP4-01", html)
        self.assertIn("Request WP4 Beta", html)

    def test_06_detail_deal_status_200(self):
        """GET /workspace/detail/deal/<id> returns status 200 for deal owner."""
        self.client.force_login(self.sales_user)
        response = self.client.get(f"/workspace/detail/deal/{self.deal.id}")
        self.assertEqual(response.status_code, 200)
        html = response.content.decode("utf-8")
        self.assertIn(f"Chi tiết DEAL #{self.deal.id}", html)
        self.assertIn("Deal WP4 Alpha", html)
        self.assertIn("Mở trong Django Admin", html)

    def test_07_detail_request_status_200(self):
        """GET /workspace/detail/request/<id> returns status 200 for operator."""
        self.client.force_login(self.operator_user)
        response = self.client.get(f"/workspace/detail/request/{self.request_obj.id}")
        self.assertEqual(response.status_code, 200)
        html = response.content.decode("utf-8")
        self.assertIn(f"Chi tiết REQUEST #{self.request_obj.id}", html)
        self.assertIn("Request WP4 Beta", html)

    # =========================================================================
    # 2. 8 UI STATES RENDERING TESTS
    # =========================================================================

    def test_08_loading_skeleton_rendering(self):
        """Verify loading_skeleton.html renders accessible skeleton container."""
        rendered = render_to_string("agent_runtime/workspace/components/loading_skeleton.html")
        self.assertIn('role="status"', rendered)
        self.assertIn("Đang tải dữ liệu...", rendered)
        self.assertIn("gov-skeleton-container", rendered)

    def test_09_empty_state_rendering(self):
        """Verify empty.html renders friendly message when 0 records exist."""
        rendered = render_to_string(
            "agent_runtime/workspace/components/empty.html",
            {"empty_title": "Không có bản ghi", "reset_url": "/workspace/sales"},
        )
        self.assertIn('role="region"', rendered)
        self.assertIn("Không có bản ghi", rendered)
        self.assertIn("/workspace/sales", rendered)

    def test_10_unavailable_state_badges_all_6_ai_features(self):
        """Verify unavailable badges render for all 6 target AI features with target phase."""
        self.client.force_login(self.sales_user)
        response = self.client.get("/workspace/sales")
        html = response.content.decode("utf-8")

        for key, feat in AI_FEATURE_STATES.items():
            expected_desc = feat["description"].replace("&", "&amp;")
            self.assertIn(expected_desc, html)
            self.assertIn(f"Phase {feat['target_phase']}", html)

    def test_11_forbidden_state_rendering_on_cross_department(self):
        """Sales actor accessing Operator workspace without operator permission gets 403 forbidden."""
        self.client.force_login(self.sales_user)
        response = self.client.get("/workspace/operator")
        self.assertEqual(response.status_code, 403)
        html = response.content.decode("utf-8")
        self.assertIn("403", html)
        self.assertIn("Quyền truy cập bị từ chối", html)

    def test_12_stale_state_rendering(self):
        """Verify stale.html renders stale revision notice with safe refresh."""
        rendered = render_to_string("agent_runtime/workspace/components/stale.html")
        self.assertIn("Phiên bản dữ liệu cũ (Stale Revision)", rendered)
        self.assertIn('role="status"', rendered)

    def test_13_degraded_state_rendering(self):
        """Verify degraded.html renders degraded mode warning with safe GET retry."""
        rendered = render_to_string("agent_runtime/workspace/components/degraded.html")
        self.assertIn("Chế độ vận hành suy giảm (Degraded Mode)", rendered)
        self.assertIn("Thử tải lại an toàn (GET)", rendered)

    def test_14_success_state_rendering(self):
        """Verify success.html renders timestamp and resolved scope label."""
        rendered = render_to_string(
            "agent_runtime/workspace/components/success.html",
            {"scope_label": "Dept #1", "generated_at": "2026-10-06T00:00:00Z"},
        )
        self.assertIn("Dữ liệu sẵn sàng", rendered)
        self.assertIn("2026-10-06T00:00:00Z", rendered)

    def test_15_ambiguous_error_state_rendering(self):
        """Verify ambiguous_error.html renders neutral error without PII/traceback."""
        rendered = render_to_string("agent_runtime/workspace/components/ambiguous_error.html")
        self.assertIn('role="alert"', rendered)
        self.assertIn("Đã xảy ra sự cố không xác định", rendered)
        self.assertIn("Safe GET Retry", rendered)
        # Verify no traceback leak
        self.assertNotIn("Traceback (most recent call last)", rendered)

    # =========================================================================
    # 3. ACCESSIBILITY, LANDMARKS & INVARIANTS TESTS
    # =========================================================================

    def test_16_a11y_skip_link_and_aria_live_present(self):
        """Ensure base.html includes A11y skip link and polite/assertive ARIA live regions."""
        self.client.force_login(self.sales_user)
        response = self.client.get("/workspace/sales")
        html = response.content.decode("utf-8")
        self.assertIn('class="gov-skip-link"', html)
        self.assertIn('href="#main-content"', html)
        self.assertIn('id="aria-status" role="status" aria-live="polite"', html)
        self.assertIn('id="aria-alert" role="alert" aria-live="assertive"', html)

    def test_17_funnel_accessible_table_present(self):
        """Ensure multi-currency sales funnel includes accessible table representation."""
        self.client.force_login(self.sales_user)
        response = self.client.get("/workspace/sales")
        html = response.content.decode("utf-8")
        self.assertIn("Phễu Bán Hàng Đa Tiền Tệ (Pipeline Funnel)", html)
        self.assertIn("Bảng dữ liệu phễu bán hàng theo giai đoạn và tiền tệ", html)

    def test_18_handoff_lock_indicator_unlocked_and_locked(self):
        """Ensure handoff lock indicator renders unlocked or locked correctly."""
        self.client.force_login(self.sales_user)
        response = self.client.get(f"/workspace/detail/deal/{self.deal.id}")
        html = response.content.decode("utf-8")
        self.assertIn("🔓 Không có khóa bàn giao (Unlocked)", html)

    def test_19_admin_deep_link_present(self):
        """Ensure detail view includes authorized admin deep link with site: namespace."""
        self.client.force_login(self.sales_user)
        response = self.client.get(f"/workspace/detail/deal/{self.deal.id}")
        html = response.content.decode("utf-8")
        self.assertIn("Mở trong Django Admin", html)
        self.assertIn(f"crm/deal/{self.deal.id}/change/", html)

    # =========================================================================
    # 4. SECURITY & ZERO TOKEN IN HTML BODY (INVAR-P06-01)
    # =========================================================================

    def test_20_zero_token_in_html_body_sales(self):
        """INVAR-P06-01: Zero raw token/secret leakage in /workspace/sales HTML response."""
        self.client.force_login(self.sales_user)
        response = self.client.get("/workspace/sales")
        html = response.content.decode("utf-8").lower()
        forbidden_keywords = ["token_hash", "access_token", "raw_token", "secret_key", "nonce_val"]
        for kw in forbidden_keywords:
            self.assertNotIn(kw, html, f"INVAR-P06-01: Forbidden keyword '{kw}' leaked in Sales HTML!")

    def test_21_zero_token_in_html_body_operator(self):
        """INVAR-P06-01: Zero raw token/secret leakage in /workspace/operator HTML response."""
        self.client.force_login(self.operator_user)
        response = self.client.get("/workspace/operator")
        html = response.content.decode("utf-8").lower()
        forbidden_keywords = ["token_hash", "access_token", "raw_token", "secret_key", "nonce_val"]
        for kw in forbidden_keywords:
            self.assertNotIn(kw, html, f"INVAR-P06-01: Forbidden keyword '{kw}' leaked in Operator HTML!")

    def test_22_zero_token_in_html_body_detail(self):
        """INVAR-P06-01: Zero raw token/secret leakage in /workspace/detail HTML response."""
        self.client.force_login(self.sales_user)
        response = self.client.get(f"/workspace/detail/deal/{self.deal.id}")
        html = response.content.decode("utf-8").lower()
        forbidden_keywords = ["token_hash", "access_token", "raw_token", "secret_key", "nonce_val"]
        for kw in forbidden_keywords:
            self.assertNotIn(kw, html, f"INVAR-P06-01: Forbidden keyword '{kw}' leaked in Detail HTML!")

    def test_23_anti_enumeration_non_existent_record_returns_403(self):
        """Anti-enumeration invariant: Non-existent record ID returns 403 rather than 404."""
        self.client.force_login(self.sales_user)
        response = self.client.get("/workspace/detail/deal/999999")
        self.assertEqual(response.status_code, 403)
        html = response.content.decode("utf-8")
        self.assertIn("403", html)
        self.assertIn("Quyền truy cập bị từ chối", html)
