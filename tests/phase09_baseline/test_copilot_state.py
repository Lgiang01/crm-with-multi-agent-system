"""
Phase 09 Baseline Characterisation Tests: AI Copilot Drawer State.
Captures the Phase 08 prototype/mockup state of the Contextual AI Copilot drawer
BEFORE any Phase 09 Cited Sales Guidance changes are introduced.
"""

from pathlib import Path
from django.test import SimpleTestCase


class TestPhase09CopilotStateBaseline(SimpleTestCase):
    """
    Characterisation tests capturing the static prototype state of the Copilot drawer.
    Verifies that templates/admin/includes/ai_copilot_drawer.html currently contains
    hardcoded mockup widgets and static copy without dynamic Phase 09 Cited Sales Guidance bindings.
    """

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.project_root = Path(__file__).resolve().parent.parent.parent
        cls.copilot_template_path = cls.project_root / "templates" / "admin" / "includes" / "ai_copilot_drawer.html"
        cls.deal_change_form_path = cls.project_root / "crm" / "templates" / "admin" / "crm" / "deal" / "change_form.html"
        cls.request_change_form_path = cls.project_root / "crm" / "templates" / "admin" / "crm" / "request" / "change_form.html"

    def test_copilot_drawer_template_exists_and_mockup_structure(self):
        """Verify templates/admin/includes/ai_copilot_drawer.html exists with baseline markup."""
        self.assertTrue(self.copilot_template_path.exists(), "ai_copilot_drawer.html must exist in templates")

        content = self.copilot_template_path.read_text(encoding="utf-8")

        # Container and Header elements
        self.assertIn('class="axiom-copilot-drawer"', content)
        self.assertIn('id="axiom-copilot-drawer"', content)
        self.assertIn('id="axiom-close-copilot-btn"', content)
        self.assertIn('class="copilot-sparkle-icon"', content)
        self.assertIn('{% translate "Axiom AI Copilot" %}', content)

        # 4 Baseline Navigation Tabs
        self.assertIn('data-tab="brief"', content)
        self.assertIn('data-tab="nextaction"', content)
        self.assertIn('data-tab="smartreply"', content)
        self.assertIn('data-tab="citations"', content)

        # 4 Baseline Panes
        self.assertIn('id="pane-brief"', content)
        self.assertIn('id="pane-nextaction"', content)
        self.assertIn('id="pane-smartreply"', content)
        self.assertIn('id="pane-citations"', content)

        # Floating trigger button
        self.assertIn('id="axiom-open-copilot-trigger"', content)
        self.assertIn('class="floating-badge">3</span>', content)

    def test_copilot_drawer_pane_brief_contains_static_mock_data(self):
        """
        Verify Tab 1 (Brief) contains static prototype score (88/100) and mock health descriptions,
        confirming absence of dynamic Phase 09 Cited Guidance variables.
        """
        content = self.copilot_template_path.read_text(encoding="utf-8")

        # Hardcoded score widgets from Phase 06/08 prototype
        self.assertIn('<span class="meter-score">88</span>', content)
        self.assertIn('<span class="meter-total">/100</span>', content)
        self.assertIn("Khách hàng có tỷ lệ tương tác cao qua email", content)
        self.assertIn("Enterprise", content)

        # Governance queue link reference
        self.assertIn("agent_runtime_actionproposal_queue", content)

        # Confirms absence of dynamic Phase 09 cited guidance bindings
        self.assertNotIn("{{ cited_guidance }}", content)
        self.assertNotIn("{{ sales_guidance }}", content)
        self.assertNotIn("{{ deal_health_score }}", content)
        self.assertNotIn("{{ copilot_guidance }}", content)

    def test_copilot_drawer_pane_nextaction_contains_mock_actions(self):
        """
        Verify Tab 2 (Next Action) contains static hardcoded recommendations.
        """
        content = self.copilot_template_path.read_text(encoding="utf-8")

        self.assertIn("Gửi Bản kế hoạch Triển khai Mẫu", content)
        self.assertIn("Độ phù hợp: 94%", content)
        self.assertIn("Đặt lịch Demo Kỹ thuật (30 phút)", content)
        self.assertIn("Độ phù hợp: 88%", content)
        self.assertIn("Khách hàng quan tâm đến tiến độ bàn giao", content)
        self.assertIn("btn-apply-action", content)

        # Confirms absence of dynamic action loops
        self.assertNotIn("{% for action in next_actions %}", content)
        self.assertNotIn("{% for recommendation in recommendations %}", content)

    def test_copilot_drawer_pane_smartreply_contains_mock_draft(self):
        """
        Verify Tab 3 (Smart Reply) contains static boilerplate sales draft.
        """
        content = self.copilot_template_path.read_text(encoding="utf-8")

        # Tone selectors
        self.assertIn('data-tone="formal"', content)
        self.assertIn('data-tone="friendly"', content)
        self.assertIn('data-tone="direct"', content)

        # Static draft content
        self.assertIn("V/v Kế hoạch triển khai & Demo kỹ thuật giải pháp Axiom CRM", content)
        self.assertIn("id=\"copilot-reply-text\"", content)
        self.assertIn("Kính gửi Anh/Chị", content)
        self.assertIn("Đội ngũ Tư vấn Giải pháp Axiom CRM", content)
        self.assertIn("id=\"copilot-copy-reply-btn\"", content)

        # Absence of dynamic draft template variable
        self.assertNotIn("{{ smart_reply_draft }}", content)
        self.assertNotIn("{{ generated_reply }}", content)

    def test_copilot_drawer_pane_citations_contains_static_mock_citations(self):
        """
        Verify Tab 4 (Citations) contains hardcoded static citations rather than live GraphRAG citations.
        """
        content = self.copilot_template_path.read_text(encoding="utf-8")

        # Static prototype citation entries
        self.assertIn("Tài liệu #KB-04", content)
        self.assertIn("Chính sách tích hợp & API Rate Limit", content)
        self.assertIn("10,000 requests/phút đối với gói Enterprise", content)
        self.assertIn("Chính sách #KB-11", content)
        self.assertIn("Mô hình bảo vệ dữ liệu & Rollback", content)
        self.assertIn("Knowledge Index Run #20260925-01", content)

        # Absence of dynamic GraphRAG citation iteration
        self.assertNotIn("{% for citation in citations %}", content)
        self.assertNotIn("{{ citation.safe_snippet }}", content)
        self.assertNotIn("{{ citation.citation_id }}", content)

    def test_phase09_template_overrides_absence_before_implementation(self):
        """
        Confirm that model-specific change_form templates for Deal and Request
        do not yet exist in Phase 08 baseline (ensuring no pre-existing divergence).
        """
        self.assertFalse(
            self.deal_change_form_path.exists(),
            "crm/templates/admin/crm/deal/change_form.html must not exist prior to Phase 09 implementation."
        )
        self.assertFalse(
            self.request_change_form_path.exists(),
            "crm/templates/admin/crm/request/change_form.html must not exist prior to Phase 09 implementation."
        )
