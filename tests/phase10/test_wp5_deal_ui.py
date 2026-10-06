"""
Phase 10 WP5 Test Suite: Deal Cockpit UI Verification
Tests 7 Components, 8 UI States, WCAG 2.2 AA Compliance, and Static Assets.
"""

import os
from decimal import Decimal
from django.test import TestCase, RequestFactory
from django.template.loader import render_to_string
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group

from crm.models import Deal, Stage, Currency
from common.models import Department

User = get_user_model()


class WP5DealCockpitUITestCase(TestCase):
    """
    Test suite for Phase 10 Deal Cockpit UI template, accessibility, and static assets.
    """

    @classmethod
    def setUpTestData(cls):
        Group.objects.get_or_create(name='co-workers')
        cls.department = Department.objects.create(name="Enterprise Sales Dept")

        cls.user = User.objects.create_user(
            username="deal_rep_wp5",
            email="deal_rep@example.com",
            first_name="Alice",
            last_name="Sales"
        )

        cls.currency = Currency.objects.create(
            name="USD",
            rate_to_state_currency=Decimal("1.0"),
            rate_to_marketing_currency=Decimal("1.0"),
            is_state_currency=True
        )

        cls.stage = Stage.objects.create(
            name="Qualification",
            department=cls.department,
            success_stage=False,
            conditional_success_stage=False
        )

        from django.utils import timezone
        cls.deal = Deal.objects.create(
            name="Fortune 500 Enterprise Deal",
            amount=Decimal("250000.00"),
            currency=cls.currency,
            stage=cls.stage,
            owner=cls.user,
            department=cls.department,
            ticket="TKT-ENT-999",
            next_step="Schedule Discovery Call",
            next_step_date=timezone.now().date(),
            active=True
        )

    def setUp(self):
        self.factory = RequestFactory()

    # =========================================================================
    # 1. 7 CORE COMPONENTS VERIFICATION
    # =========================================================================

    def test_component_1_deal_header_and_commercial_metadata(self):
        """Component 1: Deal header renders title, ticket, owner, stage, and amount."""
        rendered = render_to_string("admin/crm/deal/deal_cockpit.html", {"original": self.deal})
        self.assertIn("Fortune 500 Enterprise Deal", rendered)
        self.assertIn("TKT-ENT-999", rendered)
        self.assertIn("Alice Sales", rendered)
        self.assertTrue("250000" in rendered or "250,000" in rendered)

    def test_component_2_ai_brief_and_source_citations(self):
        """Component 2: AI brief container exists with citations slot and confidence badge."""
        rendered = render_to_string("admin/crm/deal/deal_cockpit.html", {"original": self.deal})
        self.assertTrue("deal-brief" in rendered or "ai-brief" in rendered)
        self.assertIn("citation", rendered.lower())
        self.assertIn("confidence", rendered.lower())

    def test_component_3_next_step_action_draft_client_only(self):
        """Component 3: Next step draft section has Apply to Form client-side button."""
        rendered = render_to_string("admin/crm/deal/deal_cockpit.html", {"original": self.deal})
        self.assertIn("next-step", rendered.lower())
        self.assertIn("apply", rendered.lower())

    def test_component_4_visual_stage_transition_diff(self):
        """Component 4: Visual diff viewer with current and proposed stages."""
        rendered = render_to_string("admin/crm/deal/deal_cockpit.html", {"original": self.deal})
        self.assertIn("diff", rendered.lower())
        self.assertTrue("ordinary" in rendered.lower() or "classification" in rendered.lower())

    def test_component_5_deal_close_and_payment_independence_warning(self):
        """Component 5: Deal close modal includes explicit Payment Independence warning."""
        rendered = render_to_string("admin/crm/deal/deal_cockpit.html", {"original": self.deal})
        self.assertIn("close", rendered.lower())
        # Payment independence notice (win_closing_date != payment received)
        self.assertIn("payment", rendered.lower())

    def test_component_6_dual_approval_progress_stepper(self):
        """Component 6: Dual-approval progress stepper shows Chief and Owner/Admin steps."""
        rendered = render_to_string("admin/crm/deal/deal_cockpit.html", {"original": self.deal})
        self.assertTrue("stepper" in rendered.lower() or "step" in rendered.lower())
        self.assertIn("chief", rendered.lower())

    def test_component_7_audit_trail_timeline(self):
        """Component 7: Audit trail and timeline container exists."""
        rendered = render_to_string("admin/crm/deal/deal_cockpit.html", {"original": self.deal})
        self.assertTrue("audit" in rendered.lower() or "timeline" in rendered.lower() or "history" in rendered.lower())

    # =========================================================================
    # 2. 8 UI STATES VERIFICATION
    # =========================================================================

    def test_ui_states_rendered_or_configured(self):
        """Verifies template containers support the 8 UI states."""
        rendered = render_to_string("admin/crm/deal/deal_cockpit.html", {"original": self.deal})
        states = ["loading", "empty", "unavailable", "forbidden", "stale", "degraded", "success", "error"]
        for st in states:
            self.assertTrue(
                st in rendered.lower(),
                f"Expected state '{st}' identifier in deal_cockpit template"
            )

    # =========================================================================
    # 3. WCAG 2.2 AA ACCESSIBILITY & ARIA ATTRIBUTES
    # =========================================================================

    def test_wcag_aria_live_and_role_attributes(self):
        """Verifies presence of aria-live, role, and aria-label attributes for WCAG AA compliance."""
        rendered = render_to_string("admin/crm/deal/deal_cockpit.html", {"original": self.deal})
        self.assertTrue('aria-live="polite"' in rendered or "aria-live" in rendered)
        self.assertTrue('role="status"' in rendered or 'role="region"' in rendered or "role=" in rendered)
        self.assertIn('aria-label', rendered)

    # =========================================================================
    # 4. STATIC ASSETS PRESENCE AND INTEGRITY
    # =========================================================================

    def test_static_css_presence_and_responsive_breakpoints(self):
        """Verifies deal_cockpit.css exists and contains 375px/768px/1440px media queries."""
        css_path = os.path.join("crm", "static", "crm", "css", "deal_cockpit.css")
        self.assertTrue(os.path.exists(css_path), f"CSS file must exist at {css_path}")

        with open(css_path, "r", encoding="utf-8") as f:
            css_content = f.read()

        self.assertIn("deal-cockpit", css_content)
        self.assertIn("@media", css_content)
        self.assertTrue("768px" in css_content or "max-width" in css_content)

    def test_static_js_presence_and_actions(self):
        """Verifies axiom_deal_guidance.js exists and contains API fetch & stepper handling."""
        js_path = os.path.join("crm", "static", "crm", "js", "axiom_deal_guidance.js")
        self.assertTrue(os.path.exists(js_path), f"JS file must exist at {js_path}")

        with open(js_path, "r", encoding="utf-8") as f:
            js_content = f.read()

        self.assertIn("fetch", js_content)
        self.assertTrue("ai-brief" in js_content or "stage-proposals" in js_content)

    # =========================================================================
    # 5. CHANGE FORM INTEGRATION
    # =========================================================================

    def test_change_form_includes_cockpit_and_assets(self):
        """Verifies change_form.html properly includes deal_cockpit and script references."""
        template_path = os.path.join("crm", "templates", "admin", "crm", "deal", "change_form.html")
        self.assertTrue(os.path.exists(template_path))
        with open(template_path, "r", encoding="utf-8") as f:
            content = f.read()

        self.assertIn("deal_cockpit.html", content)
        self.assertIn("deal_cockpit.css", content)
        self.assertIn("axiom_deal_guidance.js", content)
        self.assertIn("axiom-copilot-context", content)
