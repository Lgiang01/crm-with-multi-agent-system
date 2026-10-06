"""
Phase 10 Baseline Characterisation Tests: AI Copilot Drawer Template State.
Captures the Phase 09 state of templates/admin/includes/ai_copilot_drawer.html,
verifying presence of Cited Sales Guidance elements and confirming ABSENCE of Phase 10
Deal Cockpit Stepper, Deal Stage Progress, and Dual Approval widgets.
"""

from pathlib import Path
from django.test import SimpleTestCase


class TestPhase10CopilotDrawerStateBaseline(SimpleTestCase):
    """
    Characterisation tests capturing the Phase 09 state of the AI Copilot Drawer template.
    """

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.project_root = Path(__file__).resolve().parent.parent.parent
        cls.copilot_template_path = (
            cls.project_root / "templates" / "admin" / "includes" / "ai_copilot_drawer.html"
        )

    def test_copilot_drawer_template_exists(self):
        """Verify that ai_copilot_drawer.html exists at the expected path."""
        self.assertTrue(
            self.copilot_template_path.exists(),
            f"Expected template at {self.copilot_template_path} does not exist.",
        )

    def test_phase09_cited_sales_guidance_elements_present(self):
        """
        Verify that Phase 09 Cited Sales Guidance components are present in the template:
        - Drawer shell & header
        - Context bar & WCAG uncertainty badge
        - Suggestion prompt chips
        - Results stream container & product-fit card
        - Input footer with Recommend (Draft) & Query buttons
        - Citation Inspector dialog
        - Floating trigger button
        """
        content = self.copilot_template_path.read_text(encoding="utf-8")

        # 1. Drawer Shell & Header
        self.assertIn('class="axiom-copilot-drawer"', content)
        self.assertIn('id="axiom-copilot-drawer"', content)
        self.assertIn('id="axiom-copilot-header-title"', content)
        self.assertIn('{% translate "Axiom Cited Sales Guidance" %}', content)
        self.assertIn('{% translate "Agent 4 Sales Intelligence · GraphRAG Grounded" %}', content)
        self.assertIn('id="axiom-close-copilot-btn"', content)

        # 2. Context & Uncertainty Bar
        self.assertIn('id="copilot-context-bar"', content)
        self.assertIn('id="copilot-entity-tag"', content)
        self.assertIn('id="copilot-current-entity-label"', content)
        self.assertIn('id="axiom-uncertainty-badge"', content)
        self.assertIn('class="uncertainty-badge tier-verified"', content)

        # 3. Suggestion Chips
        self.assertIn('id="axiom-copilot-chips"', content)
        self.assertIn('data-prompt="{% translate \'Chính sách cam kết SLA hỗ trợ 24/7\' %}"', content)
        self.assertIn('data-prompt="{% translate \'Sản phẩm đề xuất phù hợp với nhu cầu khách hàng\' %}"', content)
        self.assertIn('data-prompt="{% translate \'Chính sách chiết khấu và thanh toán\' %}"', content)
        self.assertIn('data-prompt="{% translate \'Quy định bảo mật và tích hợp hệ thống\' %}"', content)

        # 4. Results Stream & Product Fit Card
        self.assertIn('id="axiom-copilot-live-region"', content)
        self.assertIn('id="axiom-copilot-results"', content)
        self.assertIn('id="axiom-copilot-product-fit-card"', content)
        self.assertIn('class="product-fit-draft-card"', content)

        # 5. Input Footer
        self.assertIn('id="axiom-copilot-query-input"', content)
        self.assertIn('id="axiom-copilot-recommend-btn"', content)
        self.assertIn('id="axiom-copilot-submit-btn"', content)

        # 6. Safe Citation Inspector
        self.assertIn('id="citation-inspector-drawer"', content)
        self.assertIn('id="citation-drawer-title"', content)
        self.assertIn('id="citation-source-id"', content)
        self.assertIn('id="citation-drawer-close-btn"', content)
        self.assertIn('id="citation-snippet-text"', content)

        # 7. Floating Trigger
        self.assertIn('id="axiom-open-copilot-trigger"', content)
        self.assertIn('{% translate "AI Copilot" %}', content)

    def test_phase10_deal_cockpit_stepper_absence_before_implementation(self):
        """
        Verify that Phase 10 Deal Cockpit Stepper features do NOT exist in the drawer yet.
        Ensures baseline purity before Phase 10 implementation.
        """
        content = self.copilot_template_path.read_text(encoding="utf-8")

        # Prohibited Phase 10 Stepper identifiers
        prohibited_stepper_elements = [
            'id="axiom-deal-cockpit-stepper"',
            'id="deal-cockpit-stepper"',
            'class="deal-cockpit-stepper"',
            'class="axiom-deal-stepper"',
            'id="deal-stage-stepper"',
            'class="stage-stepper"',
            'class="deal-stage-progress"',
            'data-stage-step',
            'data-deal-cockpit',
            'class="stepper-step"',
        ]
        for element in prohibited_stepper_elements:
            self.assertNotIn(
                element,
                content,
                f"Phase 10 Deal Stepper element '{element}' must not exist prior to Phase 10 implementation!",
            )

    def test_phase10_dual_approval_ui_absence_before_implementation(self):
        """
        Verify that Phase 10 Dual Approval UI elements do NOT exist in the drawer yet.
        """
        content = self.copilot_template_path.read_text(encoding="utf-8")

        prohibited_dual_approval_elements = [
            'id="dual-approval-badge"',
            'class="dual-approval-badge"',
            'id="axiom-dual-approval"',
            'id="copilot-second-approve-btn"',
            'id="axiom-copilot-second-approve-btn"',
            'data-dual-approval',
            'dual-approval-confirm',
            'class="second-approver-badge"',
            'class="deal-guidance-card"',
            'class="deal-stage-checklist"',
        ]
        for element in prohibited_dual_approval_elements:
            self.assertNotIn(
                element,
                content,
                f"Phase 10 Dual Approval element '{element}' must not exist prior to Phase 10 implementation!",
            )
