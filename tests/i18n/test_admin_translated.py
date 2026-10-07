"""
tests/i18n/test_admin_translated.py

Verification suite for Work Package 3 (Django Admin, Models, Forms & PO/MO Catalog):
- Tests model verbose_name and verbose_name_plural resolution in Vietnamese.
- Asserts strict compliance with approved glossary (Deal -> Thương vụ, Lead -> Khách hàng tiềm năng).
- Asserts absence of anti-patterns ("Giao dịch" for Deal, "Bàn làm việc" for Workspace).
- Tests translatable short_descriptions on Admin classes under active Vietnamese locale.
"""

from django.test import SimpleTestCase
from django.utils import translation
from django.utils.translation import gettext as _

from crm.models import Deal, Lead, Request, Company, Contact, ClosingReason
from agent_runtime.models import (
    ActionProposal, AgentRelease, AgentRun,
    GraphRAGChunk, GraphRAGEntity, GraphRAGRelation,
    HandoffCase, KnowledgeIndexRun, KnowledgeActivePointer,
    OutboxEvent, PolicyDecision, ProposalApproval, ToolInvocation,
)
from agent_runtime.admin import (
    ActionProposalAdmin, AgentRunAdmin, KnowledgeIndexRunAdmin,
)


class TestAdminAndModelsLocalization(SimpleTestCase):
    """Assertions for Vietnamese localization of Django Admin, Models, and PO/MO catalog."""

    def setUp(self):
        super().setUp()
        translation.activate('vi')

    def tearDown(self):
        translation.deactivate()
        super().tearDown()

    def test_crm_models_verbose_name_vietnamese(self):
        """Core CRM models must have Vietnamese verbose_names matching the approved glossary."""
        # Deal -> Thương vụ (NOT "Giao dịch", NOT "Thỏa thuận")
        self.assertEqual(str(Deal._meta.verbose_name), "Thương vụ")
        self.assertEqual(str(Deal._meta.verbose_name_plural), "Thương vụ")

        # Lead -> Khách hàng tiềm năng
        self.assertEqual(str(Lead._meta.verbose_name), "Khách hàng tiềm năng")
        self.assertEqual(str(Lead._meta.verbose_name_plural), "Khách hàng tiềm năng")

        # Request -> Yêu cầu
        self.assertEqual(str(Request._meta.verbose_name), "Yêu cầu")
        self.assertEqual(str(Request._meta.verbose_name_plural), "Yêu cầu")

        # Company -> Doanh nghiệp (or Công ty)
        self.assertIn(str(Company._meta.verbose_name), ["Doanh nghiệp", "Công ty"])

        # Contact person -> Người liên hệ
        self.assertEqual(str(Contact._meta.verbose_name), "Người liên hệ")

        # Closing reason -> Lý do đóng thương vụ (NOT "Lý do đóng giao dịch")
        self.assertEqual(str(ClosingReason._meta.verbose_name), "Lý do đóng thương vụ")

    def test_multi_agent_models_verbose_name_vietnamese(self):
        """Multi-agent governance and runtime models must have Vietnamese verbose_names."""
        self.assertEqual(str(ActionProposal._meta.verbose_name), "Đề xuất hành động")
        self.assertEqual(str(ActionProposal._meta.verbose_name_plural), "Đề xuất hành động")

        self.assertEqual(str(AgentRelease._meta.verbose_name), "Bản phát hành Agent")
        self.assertEqual(str(AgentRun._meta.verbose_name), "Lượt chạy Agent")

        self.assertEqual(str(GraphRAGChunk._meta.verbose_name), "Phân đoạn GraphRAG")
        self.assertEqual(str(GraphRAGEntity._meta.verbose_name), "Thực thể GraphRAG")
        self.assertEqual(str(GraphRAGRelation._meta.verbose_name), "Quan hệ GraphRAG")

        self.assertEqual(str(HandoffCase._meta.verbose_name), "Hồ sơ bàn giao")
        self.assertEqual(str(KnowledgeIndexRun._meta.verbose_name), "Lượt chạy chỉ mục tri thức")
        self.assertEqual(str(KnowledgeActivePointer._meta.verbose_name), "Con trỏ tri thức hiệu lực")

        self.assertEqual(str(OutboxEvent._meta.verbose_name), "Sự kiện Outbox")
        self.assertEqual(str(PolicyDecision._meta.verbose_name), "Quyết định chính sách")
        self.assertEqual(str(ProposalApproval._meta.verbose_name), "Phê duyệt đề xuất")
        self.assertEqual(str(ToolInvocation._meta.verbose_name), "Lời gọi công cụ")

    def test_glossary_invariants_via_gettext(self):
        """Direct gettext lookups must satisfy non-negotiable rules."""
        # Non-negotiable Rule 3: Workspace != 'bàn làm việc'
        self.assertEqual(_("Workspace"), "Không gian làm việc")
        self.assertEqual(_("Workspaces"), "Không gian làm việc")
        self.assertNotEqual(_("Workspace"), "Bàn làm việc")

        # Non-negotiable Rule 5: Deal in CRM == 'Thương vụ'
        self.assertEqual(_("Deal"), "Thương vụ")
        self.assertEqual(_("Deals"), "Thương vụ")
        self.assertNotEqual(_("Deal"), "Giao dịch")
        self.assertNotEqual(_("Deal"), "Thỏa thuận")

        # Technical terms
        self.assertEqual(_("Reconciliation"), "Đối soát")
        self.assertEqual(_("Audit Trail"), "Nhật ký kiểm toán")
        self.assertEqual(_("Execution Ledger"), "Sổ cái thực thi")
        self.assertEqual(_("Kill Switch"), "Khóa ngắt khẩn cấp")

    def test_admin_column_short_descriptions_translated(self):
        """Admin class list_display short_descriptions must resolve to Vietnamese."""
        self.assertEqual(str(ActionProposalAdmin.id_short.short_description), "Mã Đề xuất")
        self.assertEqual(str(ActionProposalAdmin.run_short.short_description), "Mã Lượt chạy")
        self.assertEqual(str(ActionProposalAdmin.risk_tier_badge.short_description), "Mức độ rủi ro")
        self.assertEqual(str(ActionProposalAdmin.status_badge.short_description), "Trạng thái")

        self.assertEqual(str(AgentRunAdmin.id_short.short_description), "Mã Lượt chạy")
        self.assertEqual(str(AgentRunAdmin.actor_display.short_description), "Tác tử / Người thực hiện")

        self.assertEqual(str(KnowledgeIndexRunAdmin.slot_badge.short_description), "Ngăn Blue/Green")
        self.assertEqual(str(KnowledgeIndexRunAdmin.chunks_count.short_description), "Phân đoạn")
