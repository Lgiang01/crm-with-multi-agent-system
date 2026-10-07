"""
tests/i18n/test_js_translated.py

Verification suite for Work Package 4 (JavaScript & Static Content Localization):
- Verifies client-side dictionary vi.js structure, terms, and currency/date formatters.
- Asserts that client scripts (axiom_deal_guidance.js, axiom_sales_guidance.js, axiom_ai_interactions.js)
  use Vietnamese announcements and adhere to approved CRM terminology.
"""

from pathlib import Path
from django.test import SimpleTestCase


class TestJavaScriptLocalization(SimpleTestCase):
    """Static analysis and structure assertions for localized frontend JavaScript."""

    def setUp(self):
        super().setUp()
        self.repo_root = Path(__file__).resolve().parent.parent.parent

    def test_vi_js_client_dictionary_contents(self):
        """common/static/common/js/i18n/vi.js must exist and implement approved glossary and formatting."""
        vi_js_path = self.repo_root / "common" / "static" / "common" / "js" / "i18n" / "vi.js"
        self.assertTrue(vi_js_path.exists(), "vi.js does not exist")
        content = vi_js_path.read_text(encoding="utf-8")

        # Invariant: Deal -> Thương vụ
        self.assertIn("'deal': 'Thương vụ'", content)
        self.assertIn("'workspace': 'Không gian làm việc'", content)
        self.assertNotIn("Bàn làm việc", content)

        # Formatting invariants
        self.assertIn("1.000.000 ₫", content)
        self.assertIn("dd/mm/yyyy", content)
        self.assertIn("window.AxiomI18n", content)

    def test_axiom_deal_guidance_js_vietnamese(self):
        """axiom_deal_guidance.js must use approved Vietnamese terms for Deal and Workspace."""
        deal_js_path = self.repo_root / "crm" / "static" / "crm" / "js" / "axiom_deal_guidance.js"
        self.assertTrue(deal_js_path.exists(), "axiom_deal_guidance.js not found")
        content = deal_js_path.read_text(encoding="utf-8")

        # Check announcements & alerts
        self.assertIn("Trạng thái Khoang thương vụ", content)
        self.assertIn("Đã mở hộp thoại đề xuất đóng Thương vụ", content)
        self.assertIn("Vui lòng chọn lý do đóng Thương vụ.", content)
        self.assertNotIn("Vui lòng chọn lý do đóng Deal.", content)
        self.assertNotIn("Bàn làm việc", content)

    def test_axiom_sales_guidance_js_vietnamese(self):
        """axiom_sales_guidance.js must provide Vietnamese feedback and error states."""
        sales_js_path = self.repo_root / "common" / "static" / "common" / "js" / "axiom_sales_guidance.js"
        self.assertTrue(sales_js_path.exists(), "axiom_sales_guidance.js not found")
        content = sales_js_path.read_text(encoding="utf-8")

        self.assertIn("Hỏi đáp Trợ lý Tri thức", content)
        self.assertIn("Chưa Đủ Bằng Chứng (Fail-Closed)", content)
        self.assertIn("Yêu Cầu Chuyển Giao Giám Sát (Handoff)", content)
        self.assertNotIn("Bàn làm việc", content)

    def test_axiom_ai_interactions_js_vietnamese(self):
        """axiom_ai_interactions.js must provide Vietnamese feedback for HITL approvals and handoff."""
        ai_js_path = self.repo_root / "common" / "static" / "common" / "js" / "axiom_ai_interactions.js"
        self.assertTrue(ai_js_path.exists(), "axiom_ai_interactions.js not found")
        content = ai_js_path.read_text(encoding="utf-8")

        self.assertIn("Đã chấp thuận đề xuất & ghi sổ thành công (Execution Ledger)", content)
        self.assertIn("Đã từ chối đề xuất", content)
        self.assertIn("AI đang hỗ trợ tự động (HITL Gated)", content)
        self.assertNotIn("Bàn làm việc", content)
