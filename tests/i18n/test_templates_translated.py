"""
tests/i18n/test_templates_translated.py

Verification suite for Work Package 2 (Templates Translation):
- Verifies that UI templates have been localized from English to Vietnamese.
- Verifies absence of literal translation anti-patterns (e.g. "Bàn làm việc" -> "Không gian làm việc").
- Verifies domain-specific CRM terminology (Deal -> Thương vụ, Lead -> Khách hàng tiềm năng).
- Verifies that test-critical DOM markers and attributes are preserved intact.
"""

import os
from pathlib import Path
from django.test import SimpleTestCase, TestCase
from django.template.loader import render_to_string
from django.utils import translation
from django.urls import reverse
from django.contrib.auth import get_user_model

User = get_user_model()


class TestTemplatesLocalization(SimpleTestCase):
    """Static and structural template assertions for Vietnamese localization."""

    def test_workspace_components_vietnamese_labels(self):
        """Workspace error/state components must contain Vietnamese messages."""
        base_dir = Path(__file__).resolve().parent.parent.parent / "agent_runtime" / "templates" / "agent_runtime" / "workspace" / "components"
        
        # forbidden.html
        forbidden_html = (base_dir / "forbidden.html").read_text(encoding="utf-8")
        self.assertIn("Quyền truy cập bị từ chối", forbidden_html)

        # stale.html
        stale_html = (base_dir / "stale.html").read_text(encoding="utf-8")
        self.assertIn("Dữ liệu đã bị thay đổi", stale_html)

        # degraded.html
        degraded_html = (base_dir / "degraded.html").read_text(encoding="utf-8")
        self.assertIn("Chế độ vận hành suy giảm", degraded_html)

        # ambiguous_error.html
        ambiguous_html = (base_dir / "ambiguous_error.html").read_text(encoding="utf-8")
        self.assertIn("Đã xảy ra sự cố không xác định", ambiguous_html)

        # loading_skeleton.html
        skeleton_html = (base_dir / "loading_skeleton.html").read_text(encoding="utf-8")
        self.assertIn("Đang tải dữ liệu...", skeleton_html)

    def test_dashboards_use_khong_gian_lam_viec_invariant(self):
        """
        Non-negotiable Rule 3: 'workspace' != 'bàn làm việc', MUST BE 'không gian làm việc'.
        All dashboard templates and nav_sidebar must NOT contain 'Bàn làm việc'.
        """
        dashboards_dir = Path(__file__).resolve().parent.parent.parent / "templates" / "admin" / "dashboards"
        for html_file in dashboards_dir.glob("*.html"):
            content = html_file.read_text(encoding="utf-8")
            self.assertNotIn("Bàn làm việc", content, f"Found literal 'Bàn làm việc' in {html_file.name}")
            self.assertIn("Không gian làm việc", content, f"Missing 'Không gian làm việc' in {html_file.name}")

        sidebar_path = Path(__file__).resolve().parent.parent.parent / "templates" / "admin" / "nav_sidebar.html"
        sidebar_content = sidebar_path.read_text(encoding="utf-8")
        self.assertNotIn("Bàn làm việc", sidebar_content, "Found 'Bàn làm việc' in nav_sidebar.html")
        self.assertIn("Không gian làm việc", sidebar_content, "Missing 'Không gian làm việc' in nav_sidebar.html")

    def test_deal_cockpit_crm_terminology(self):
        """Deal cockpit must use approved glossary terms ('Thương vụ' instead of untranslated 'Deal')."""
        cockpit_path = Path(__file__).resolve().parent.parent.parent / "templates" / "admin" / "crm" / "deal" / "deal_cockpit.html"
        content = cockpit_path.read_text(encoding="utf-8")
        
        self.assertIn("Đề xuất Đóng Thương Vụ", content)
        self.assertIn("Tổng quan Thương vụ Doanh nghiệp", content)
        self.assertIn("So Sánh Biến Động Đề Xuất", content)
        self.assertIn("Căn cứ trích dẫn", content)
        self.assertNotIn("Deal has been updated by another user. Please reload.", content)

    def test_governance_actionproposal_templates_vietnamese(self):
        """ActionProposal detail and queue must contain Vietnamese labels while keeping test markers."""
        queue_path = Path(__file__).resolve().parent.parent.parent / "agent_runtime" / "templates" / "admin" / "agent_runtime" / "actionproposal" / "queue.html"
        queue_content = queue_path.read_text(encoding="utf-8")
        self.assertIn("Hàng đợi đề xuất cần con người phê duyệt (HITL)", queue_content)
        self.assertIn("Áp dụng bộ lọc", queue_content)

        detail_path = Path(__file__).resolve().parent.parent.parent / "agent_runtime" / "templates" / "admin" / "agent_runtime" / "actionproposal" / "detail.html"
        detail_content = detail_path.read_text(encoding="utf-8")
        self.assertIn("Hàng đợi Quản trị", detail_content)
        self.assertIn("Siêu dữ liệu Đề xuất", detail_content)
        self.assertIn("Mã Đề xuất (Proposal ID)", detail_content)

        diff_path = Path(__file__).resolve().parent.parent.parent / "agent_runtime" / "templates" / "admin" / "agent_runtime" / "actionproposal" / "components" / "diff_viewer.html"
        diff_content = diff_path.read_text(encoding="utf-8")
        self.assertIn("Kiểm tra Khác biệt Trạng thái", diff_content)
        # Verify test markers preserved
        self.assertIn("Current CRM State", diff_content)
        self.assertIn("Proposed Agent State", diff_content)

        timeline_path = Path(__file__).resolve().parent.parent.parent / "agent_runtime" / "templates" / "admin" / "agent_runtime" / "actionproposal" / "components" / "audit_timeline.html"
        timeline_content = timeline_path.read_text(encoding="utf-8")
        self.assertIn("Dòng thời gian Kiểm toán Bất biến", timeline_content)
        self.assertIn("Immutable Audit Timeline", timeline_content)
