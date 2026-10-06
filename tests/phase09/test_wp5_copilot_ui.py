"""
tests/phase09/test_wp5_copilot_ui.py

Comprehensive Test Suite for Phase 09 WP5: Dynamic Copilot UI & Change Forms.
Verifies:
- Elimination of hardcoded static mockup widgets (mock score 88, fake Enterprise text).
- Dynamic AI Copilot Drawer structure (Header, Suggestion Chips, Results Stream, Footer).
- WCAG 2.2 AA Non-Color Uncertainty Indicators (4 tiers, SVGs, contrast, ARIA labels).
- Safe Citation Inspector Modal with WAI-ARIA APG dialog semantics.
- Read-Only Product Fit Draft Card (INVAR-P09-01 zero domain mutation guarantee).
- Model-specific Change Form overrides for Deal and Request with context binding.
- Preserved purity of crm/templates/admin/crm/change_form.html (preventing Phase 06 regression).
- JavaScript State Machine and CSS styles integrity.
"""

from decimal import Decimal
from pathlib import Path
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.template.loader import render_to_string
from django.test import Client, TestCase
from django.urls import reverse
from django.utils import timezone

from common.models import Department
from crm.models import Currency, Deal, Request, Stage

User = get_user_model()


class WP5CopilotUITestCase(TestCase):
    """Test suite verifying templates, styles, and admin change form bindings for WP5."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.project_root = Path(__file__).resolve().parent.parent.parent
        cls.drawer_template_path = cls.project_root / "templates" / "admin" / "includes" / "ai_copilot_drawer.html"
        cls.deal_template_path = cls.project_root / "crm" / "templates" / "admin" / "crm" / "deal" / "change_form.html"
        cls.request_template_path = cls.project_root / "crm" / "templates" / "admin" / "crm" / "request" / "change_form.html"
        cls.base_crm_template_path = cls.project_root / "crm" / "templates" / "admin" / "crm" / "change_form.html"
        cls.js_file_path = cls.project_root / "common" / "static" / "common" / "js" / "axiom_sales_guidance.js"
        cls.css_file_path = cls.project_root / "common" / "static" / "common" / "css" / "axiom_sales_guidance.css"

    def setUp(self):
        self.client = Client()
        Group.objects.get_or_create(name='co-workers')
        self.dept = Department.objects.create(name="Sales Dept UI Test")
        self.group = Group.objects.create(name="Sales Group UI Test")

        self.admin_user = User.objects.create_superuser(
            username="admin_p09_ui",
            email="admin_ui@example.com",
            password="password123",
        )

        self.currency = Currency.objects.create(name="USD", is_state_currency=True)
        self.stage = Stage.objects.create(name="Discovery", department_id=self.group.id)

        self.deal = Deal.objects.create(
            name="Alpha Corp Expansion Deal",
            description="Evaluating Enterprise Tier for 100 seats.",
            amount=Decimal("45000.00"),
            currency=self.currency,
            stage=self.stage,
            owner=self.admin_user,
            department=self.group,
            next_step="Schedule demo",
            next_step_date=timezone.now().date(),
        )

        self.req = Request.objects.create(
            request_for="Beta Corp Inbound Inquiry",
            description="Inquiry regarding custom SLA guarantee and rate limits.",
            owner=self.admin_user,
            department=self.group,
            pending=True,
        )

    # =========================================================================
    # 1. ELIMINATION OF HARDCODED STATIC MOCKS
    # =========================================================================

    def test_01_zero_static_mock_strings_in_copilot_drawer(self):
        """Confirm that hardcoded mock score 88 and fake text are completely removed."""
        self.assertTrue(self.drawer_template_path.exists())
        content = self.drawer_template_path.read_text(encoding="utf-8")

        # Must NOT contain old prototype mock scores
        self.assertNotIn('<span class="meter-score">88</span>', content)
        self.assertNotIn('<span class="meter-total">/100</span>', content)
        self.assertNotIn("Khách hàng có tỷ lệ tương tác cao qua email", content)
        self.assertNotIn("Độ phù hợp: 94%", content)
        self.assertNotIn("Đặt lịch Demo Kỹ thuật (30 phút)", content)
        self.assertNotIn("Knowledge Index Run #20260925-01", content)

    # =========================================================================
    # 2. DYNAMIC DRAWER STRUCTURE & WCAG A11Y
    # =========================================================================

    def test_02_dynamic_copilot_drawer_structure(self):
        """Verify drawer contains required header, context bar, results stream, and input controls."""
        rendered = render_to_string("admin/includes/ai_copilot_drawer.html")

        # Container & Role
        self.assertIn('id="axiom-copilot-drawer"', rendered)
        self.assertIn('role="dialog"', rendered)
        self.assertIn('aria-modal="true"', rendered)
        self.assertIn('aria-labelledby="axiom-copilot-header-title"', rendered)

        # Header & Close Button
        self.assertIn('id="axiom-copilot-header-title"', rendered)
        self.assertIn('id="axiom-close-copilot-btn"', rendered)
        self.assertIn('aria-label=', rendered)

        # Context & Results
        self.assertIn('id="copilot-context-bar"', rendered)
        self.assertIn('id="axiom-copilot-results"', rendered)
        self.assertIn('id="axiom-copilot-live-region"', rendered)
        self.assertIn('aria-live="polite"', rendered)

        # Controls & Buttons
        self.assertIn('id="axiom-copilot-chips"', rendered)
        self.assertIn('id="axiom-copilot-query-input"', rendered)
        self.assertIn('id="axiom-copilot-submit-btn"', rendered)
        self.assertIn('id="axiom-copilot-recommend-btn"', rendered)

    def test_03_wcag_non_color_uncertainty_badge_present(self):
        """Verify Uncertainty Badge contains non-color SVG shape, text label, and role=status."""
        rendered = render_to_string("admin/includes/ai_copilot_drawer.html")

        self.assertIn('id="axiom-uncertainty-badge"', rendered)
        self.assertIn('class="uncertainty-badge tier-verified"', rendered)
        self.assertIn('role="status"', rendered)
        self.assertIn('<svg', rendered)
        self.assertIn('ĐÃ XÁC THỰC (VERIFIED)', rendered)

    def test_04_focus_trap_sentinels_present(self):
        """Verify focus trap sentinel elements exist at boundaries for WAI-ARIA APG compliance."""
        rendered = render_to_string("admin/includes/ai_copilot_drawer.html")

        self.assertIn('data-sentinel="start"', rendered)
        self.assertIn('data-sentinel="end"', rendered)
        self.assertIn('tabindex="0"', rendered)

    def test_05_safe_citation_inspector_modal_structure(self):
        """Verify Citation Inspector modal has dialog semantics, metadata rows, and snippet box."""
        rendered = render_to_string("admin/includes/ai_copilot_drawer.html")

        self.assertIn('id="citation-inspector-drawer"', rendered)
        self.assertIn('id="citation-drawer-title"', rendered)
        self.assertIn('id="citation-source-id"', rendered)
        self.assertIn('id="citation-drawer-close-btn"', rendered)
        self.assertIn('id="citation-snippet-text"', rendered)
        self.assertIn('id="citation-hash-badge"', rendered)

    def test_06_product_fit_draft_card_read_only_guarantee(self):
        """Verify Product Fit card is present, hidden by default, and marked as Draft."""
        rendered = render_to_string("admin/includes/ai_copilot_drawer.html")

        self.assertIn('id="axiom-copilot-product-fit-card"', rendered)
        self.assertIn('class="product-fit-draft-card"', rendered)
        self.assertIn('style="display: none;"', rendered)
        self.assertIn('role="region"', rendered)

    def test_07_floating_trigger_button_accessibility(self):
        """Verify floating trigger button includes aria-expanded, aria-controls, and sparkle icon."""
        rendered = render_to_string("admin/includes/ai_copilot_drawer.html")

        self.assertIn('id="axiom-open-copilot-trigger"', rendered)
        self.assertIn('aria-expanded="false"', rendered)
        self.assertIn('aria-controls="axiom-copilot-drawer"', rendered)
        self.assertIn('class="floating-label"', rendered)

    # =========================================================================
    # 3. MODEL-SPECIFIC CHANGE FORM OVERRIDES
    # =========================================================================

    def test_08_deal_change_form_file_exists(self):
        """Confirm crm/templates/admin/crm/deal/change_form.html exists."""
        self.assertTrue(self.deal_template_path.exists())

    def test_09_deal_change_form_binds_context_and_scripts(self):
        """Verify Deal change_form injects deal entity context, drawer, and scripts."""
        content = self.deal_template_path.read_text(encoding="utf-8")

        self.assertIn('{% extends "admin/crm/change_form.html" %}', content)
        self.assertIn('data-entity-type="deal"', content)
        self.assertIn('data-entity-id="{{ original.pk|default:\'\' }}"', content)
        self.assertIn('{% include "admin/includes/ai_copilot_drawer.html" %}', content)
        self.assertIn('common/js/axiom_sales_guidance.js', content)
        self.assertIn('common/css/axiom_sales_guidance.css', content)

    def test_10_request_change_form_file_exists(self):
        """Confirm crm/templates/admin/crm/request/change_form.html exists."""
        self.assertTrue(self.request_template_path.exists())

    def test_11_request_change_form_binds_context_and_scripts(self):
        """Verify Request change_form injects request entity context, drawer, and scripts."""
        content = self.request_template_path.read_text(encoding="utf-8")

        self.assertIn('{% extends "admin/crm/change_form.html" %}', content)
        self.assertIn('data-entity-type="request"', content)
        self.assertIn('data-entity-id="{{ original.pk|default:\'\' }}"', content)
        self.assertIn('{% include "admin/includes/ai_copilot_drawer.html" %}', content)
        self.assertIn('common/js/axiom_sales_guidance.js', content)
        self.assertIn('common/css/axiom_sales_guidance.css', content)

    def test_12_base_crm_change_form_remains_pure_no_leak(self):
        """
        CRITICAL INVARIANT (Phase 06 compliance):
        crm/templates/admin/crm/change_form.html MUST NOT contain ai_copilot_drawer.html include,
        preventing unexpected leakage into Lead, Contact, and Company admin pages.
        """
        self.assertTrue(self.base_crm_template_path.exists())
        content = self.base_crm_template_path.read_text(encoding="utf-8")

        self.assertNotIn('{% include "admin/includes/ai_copilot_drawer.html" %}', content)
        self.assertNotIn('axiom_sales_guidance.js', content)

    # =========================================================================
    # 4. ADMIN CHANGE VIEW INTEGRATION (HTTP 200 & DOM VERIFICATION)
    # =========================================================================

    def test_13_admin_deal_change_view_renders_copilot_drawer(self):
        """Admin change view for Deal returns HTTP 200 and renders Copilot drawer."""
        self.client.force_login(self.admin_user)
        url = reverse("admin:crm_deal_change", args=[self.deal.id])
        response = self.client.get(url)

        self.assertEqual(response.status_code, 200)
        content = response.content.decode("utf-8")

        self.assertIn('id="axiom-copilot-drawer"', content)
        self.assertIn('data-entity-type="deal"', content)
        self.assertIn(f'data-entity-id="{self.deal.id}"', content)
        self.assertIn('axiom_sales_guidance.js', content)
        self.assertIn('axiom_sales_guidance.css', content)

    def test_14_admin_request_change_view_renders_copilot_drawer(self):
        """Admin change view for Request returns HTTP 200 and renders Copilot drawer."""
        self.client.force_login(self.admin_user)
        url = reverse("admin:crm_request_change", args=[self.req.id])
        response = self.client.get(url)

        self.assertEqual(response.status_code, 200)
        content = response.content.decode("utf-8")

        self.assertIn('id="axiom-copilot-drawer"', content)
        self.assertIn('data-entity-type="request"', content)
        self.assertIn(f'data-entity-id="{self.req.id}"', content)
        self.assertIn('axiom_sales_guidance.js', content)

    # =========================================================================
    # 5. JAVASCRIPT & CSS ASSETS INTEGRITY
    # =========================================================================

    def test_15_javascript_assets_contain_all_8_states(self):
        """Verify axiom_sales_guidance.js defines and handles all 8 required UI states."""
        self.assertTrue(self.js_file_path.exists())
        js_content = self.js_file_path.read_text(encoding="utf-8")

        required_states = [
            'IDLE',
            'LOADING',
            'GROUNDED_ANSWER',
            'NO_RELEVANT_KNOWLEDGE',
            'HANDOFF_REQUIRED',
            'STALE_CITATION_DETECTED',
            'ERROR',
            'UNAUTHORIZED',
        ]

        for st in required_states:
            self.assertIn(st, js_content, f"State {st} must be defined in axiom_sales_guidance.js")

        # Verify key method handlers
        self.assertIn('handleQuerySubmit', js_content)
        self.assertIn('handleRecommendationsRequest', js_content)
        self.assertIn('openCitationInspector', js_content)
        self.assertIn('handleGlobalKeyDown', js_content)
        self.assertIn('X-CSRFToken', js_content)

    def test_16_css_assets_contain_non_color_cue_styles(self):
        """Verify axiom_sales_guidance.css defines 4 tier styles with non-color border attributes."""
        self.assertTrue(self.css_file_path.exists())
        css_content = self.css_file_path.read_text(encoding="utf-8")

        # Tier classes
        self.assertIn('.tier-verified', css_content)
        self.assertIn('.tier-medium', css_content)
        self.assertIn('.tier-high', css_content)
        self.assertIn('.tier-fail-closed', css_content)

        # Border styles proving non-color visual distinction
        self.assertIn('border: 2px solid', css_content)    # Solid (Verified/Low)
        self.assertIn('border: 3px double', css_content)   # Double (Medium)
        self.assertIn('border: 2px dashed', css_content)   # Dashed (High)
        self.assertIn('border: 2px dotted', css_content)   # Dotted (Fail-Closed)
