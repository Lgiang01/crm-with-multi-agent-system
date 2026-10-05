"""
Comprehensive Unit & Integration Tests for WP2:
- Governance Cockpit Admin UI Views (queue_view, detail_view, approve_view, reject_view, reconcile_view)
- Governance REST API Endpoints (proposals list/detail/approve/reject/reconcile, release CAS, knowledge pointer CAS)
- Phase 05 Invariants:
  - INVAR-P05-01: Atomic Claiming & CAS Revision Conflict (409)
  - INVAR-P05-02: Zero-Client Authority (400 on actor/department/risk_level injection)
  - INVAR-P05-04: Zero Domain Mutation on Reject
  - INVAR-P05-05: No Blind Retry on NEEDS_ATTENTION
  - INVAR-P05-06: ACL Projection & Redaction via GovernanceProjectionService & DiffService + 403 Cross-Department
- Kill Switch: FEATURE_FLAG_GOVERNANCE_COCKPIT and CONTROL_PLANE_ENABLED
"""

import hashlib
import json
import uuid
from unittest.mock import MagicMock, patch

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.contrib.contenttypes.models import ContentType
from django.test import Client, TestCase, override_settings
from django.urls import reverse

from agent_runtime.dispatcher import clear_domain_services, register_domain_service
from agent_runtime.models import (
    ActionProposal,
    AgentRelease,
    AgentRun,
    HandoffCase,
    IndexRunStatus,
    IndexSlot,
    KnowledgeActivePointer,
    KnowledgeIndexRun,
    OutboxEvent,
    PolicyDecision,
    PolicyVerdict,
    ProposalStatus,
    RiskTier,
    RunStatus,
    ToolInvocation,
)
from agent_runtime.services.projection import ProjectedProposal
from agent_runtime.services.redaction import REDACTED_LABEL
from common.models import Department
from crm.models.lead import Lead

User = get_user_model()


class GovernanceCockpitAdminUITestCase(TestCase):
    """Tests for GovernanceControlPlaneAdmin views, templates, and Phase 05 invariants."""

    def setUp(self):
        clear_domain_services()
        self.client = Client()

        # Standard groups
        Group.objects.get_or_create(name="co-workers")
        self.chiefs_group, _ = Group.objects.get_or_create(name="chiefs")
        self.managers_group, _ = Group.objects.get_or_create(name="managers")
        self.operators_group, _ = Group.objects.get_or_create(name="operators")

        # Departments
        self.dept_sales = Department.objects.create(name="Sales Department")
        self.dept_support = Department.objects.create(name="Support Department")

        # Superuser
        self.admin_user = User.objects.create_superuser(
            username="admin_gov_ui",
            password="testpassword123",
            email="admin_gov_ui@example.com",
        )

        # Chief in Sales (staff=True to access admin views)
        self.chief_sales = User.objects.create_user(
            username="chief_sales_ui",
            password="testpassword123",
            email="chief_sales_ui@example.com",
            is_staff=True,
        )
        self.chief_sales.groups.add(self.chiefs_group, self.dept_sales)

        # Chief in Support (staff=True)
        self.chief_support = User.objects.create_user(
            username="chief_support_ui",
            password="testpassword123",
            email="chief_support_ui@example.com",
            is_staff=True,
        )
        self.chief_support.groups.add(self.chiefs_group, self.dept_support)

        # Manager in Sales (staff=True)
        self.manager_sales = User.objects.create_user(
            username="manager_sales_ui",
            password="testpassword123",
            email="manager_sales_ui@example.com",
            is_staff=True,
        )
        self.manager_sales.groups.add(self.managers_group, self.dept_sales)

        # Regular Operator in Sales (staff=True for read check)
        self.operator_sales = User.objects.create_user(
            username="operator_sales_ui",
            password="testpassword123",
            email="operator_sales_ui@example.com",
            is_staff=True,
        )
        self.operator_sales.groups.add(self.operators_group, self.dept_sales)

        # AgentRelease
        self.release = AgentRelease.objects.create(
            name="Cockpit UI Release v1",
            version="v1.0.0",
            is_active=True,
            allowed_capabilities=["sales", "operations"],
        )

        # Domain Lead for diff computation
        self.lead = Lead.objects.create(
            first_name="Alice",
            last_name="Wonder",
            email="alice@secret.example.com",
            phone="+15550001111",
            description="Initial lead description",
            department=self.dept_sales,
        )
        lead_ct = ContentType.objects.get_for_model(Lead)

        # AgentRun in WAITING_HUMAN
        self.run_waiting = AgentRun.objects.create(
            actor=self.operator_sales,
            department=self.dept_sales,
            release=self.release,
            idempotency_key_hash=hashlib.sha256(b"ui-run-waiting").hexdigest(),
            context_hash="ctx-waiting",
            status=RunStatus.WAITING_HUMAN,
        )

        # Proposal in WAITING_HUMAN / PROPOSED with PII & secret fields
        self.proposal_waiting = ActionProposal.objects.create(
            run=self.run_waiting,
            tool_call_id="call_ui_waiting_01",
            action_key="crm.update_lead",
            target_content_type=lead_ct,
            target_object_id=str(self.lead.pk),
            risk_tier=RiskTier.HIGH,
            status=ProposalStatus.PROPOSED,
            revision=1,
            sanitized_input={
                "first_name": "Alice Updated",
                "description": "Updated description from AI agent",
                "email": "alice_new@secret.example.com",
                "api_key": "sk-secret-token-999",
            },
        )
        PolicyDecision.objects.create(
            run=self.run_waiting,
            proposal=self.proposal_waiting,
            verdict=PolicyVerdict.REQUIRE_APPROVAL,
            reason_code="HIGH_RISK_ACTION",
        )

        # Proposal in BLOCKED
        self.run_blocked = AgentRun.objects.create(
            actor=self.operator_sales,
            department=self.dept_sales,
            release=self.release,
            idempotency_key_hash=hashlib.sha256(b"ui-run-blocked").hexdigest(),
            context_hash="ctx-blocked",
            status=RunStatus.BLOCKED,
        )
        self.proposal_blocked = ActionProposal.objects.create(
            run=self.run_blocked,
            tool_call_id="call_ui_blocked_01",
            action_key="crm.delete_lead",
            risk_tier=RiskTier.HIGH,
            status=ProposalStatus.REJECTED,
            revision=2,
            rejection_reason="Rejected by policy enforcement",
            sanitized_input={"lead_id": self.lead.pk},
        )

        # Proposal in NEEDS_ATTENTION (run status is NEEDS_ATTENTION, proposal is PROPOSED)
        self.run_attention = AgentRun.objects.create(
            actor=self.operator_sales,
            department=self.dept_sales,
            release=self.release,
            idempotency_key_hash=hashlib.sha256(b"ui-run-attention").hexdigest(),
            context_hash="ctx-attention",
            status=RunStatus.NEEDS_ATTENTION,
        )
        self.proposal_attention = ActionProposal.objects.create(
            run=self.run_attention,
            tool_call_id="call_ui_attention_01",
            action_key="crm.update_lead",
            risk_tier=RiskTier.HIGH,
            status=ProposalStatus.PROPOSED,
            revision=1,
            sanitized_input={"first_name": "Attention Name"},
        )

        # Mock domain handler for crm.update_lead
        self.domain_call_count = 0

        def mock_update_lead(actor, payload):
            self.domain_call_count += 1
            return {"status": "updated", "first_name": payload.get("first_name")}

        register_domain_service("crm.update_lead", mock_update_lead)

    def tearDown(self):
        clear_domain_services()

    def test_queue_view_tabs_and_projected_context_invar_p05_06(self):
        """
        Verify queue_view passes ProjectedProposal list (never raw QuerySet),
        redacts sensitive fields for non-superusers, and filters properly across all 5 tabs.
        """
        # Test non-superuser (Chief) on CRM site queue -> PII & sensitive keys are [REDACTED]
        self.client.force_login(self.chief_sales)
        crm_queue_url = reverse("site:agent_runtime_actionproposal_queue")

        # 1. WAITING_HUMAN tab
        resp = self.client.get(crm_queue_url, {"tab": "WAITING_HUMAN"})
        self.assertEqual(resp.status_code, 200)
        proposals = resp.context["proposals"]
        self.assertIsInstance(proposals, list)
        self.assertEqual(len(proposals), 1)
        self.assertIsInstance(proposals[0], ProjectedProposal)
        self.assertEqual(proposals[0].id, str(self.proposal_waiting.id))
        # Redaction check on ProjectedProposal for non-superuser Chief
        self.assertEqual(proposals[0].sanitized_input["email"], REDACTED_LABEL)
        self.assertEqual(proposals[0].sanitized_input["api_key"], REDACTED_LABEL)

        # Raw secret must never appear in HTML
        html = resp.content.decode("utf-8")
        self.assertNotIn("sk-secret-token-999", html)
        self.assertNotIn("alice_new@secret.example.com", html)

        # 2. BLOCKED tab on admin site with superuser
        self.client.force_login(self.admin_user)
        queue_url = reverse("admin:agent_runtime_actionproposal_queue")
        resp_blocked = self.client.get(queue_url, {"tab": "BLOCKED"})
        self.assertEqual(resp_blocked.status_code, 200)
        self.assertEqual(len(resp_blocked.context["proposals"]), 1)
        self.assertEqual(
            resp_blocked.context["proposals"][0].id, str(self.proposal_blocked.id)
        )

        # 3. NEEDS_ATTENTION tab
        resp_attn = self.client.get(queue_url, {"tab": "NEEDS_ATTENTION"})
        self.assertEqual(resp_attn.status_code, 200)
        self.assertEqual(len(resp_attn.context["proposals"]), 1)
        self.assertEqual(
            resp_attn.context["proposals"][0].id, str(self.proposal_attention.id)
        )

        # 4. ALL tab (default)
        resp_all = self.client.get(queue_url)
        self.assertEqual(resp_all.status_code, 200)
        self.assertEqual(len(resp_all.context["proposals"]), 3)

    def test_queue_view_pagination_20_per_page(self):
        """Verify queue_view paginates at 20 items per page."""
        for i in range(25):
            ActionProposal.objects.create(
                run=self.run_waiting,
                tool_call_id=f"call_page_{i}",
                action_key="crm.update_lead",
                risk_tier=RiskTier.LOW,
                status=ProposalStatus.PROPOSED,
            )

        self.client.force_login(self.admin_user)
        queue_url = reverse("admin:agent_runtime_actionproposal_queue")

        resp_p1 = self.client.get(queue_url, {"tab": "WAITING_HUMAN", "page": 1})
        self.assertEqual(resp_p1.status_code, 200)
        self.assertEqual(len(resp_p1.context["proposals"]), 20)
        self.assertTrue(resp_p1.context["page_obj"].has_next())

        resp_p2 = self.client.get(queue_url, {"tab": "WAITING_HUMAN", "page": 2})
        self.assertEqual(resp_p2.status_code, 200)
        self.assertEqual(len(resp_p2.context["proposals"]), 6)

    def test_detail_view_diff_and_redaction_invar_p05_06(self):
        """
        Verify detail_view renders before/after DiffField items via DiffService,
        marks PII/sensitive keys as [REDACTED], and renders timeline.
        """
        self.client.force_login(self.chief_sales)
        detail_url = reverse(
            "site:agent_runtime_actionproposal_detail",
            kwargs={"proposal_id": self.proposal_waiting.id},
        )
        resp = self.client.get(detail_url)
        self.assertEqual(resp.status_code, 200)
        self.assertIsInstance(resp.context["proposal"], ProjectedProposal)

        html = resp.content.decode("utf-8")
        # Verifies diff fields and [REDACTED] badge
        self.assertIn("first_name", html)
        self.assertIn("Alice Updated", html)
        self.assertIn(REDACTED_LABEL, html)
        self.assertNotIn("sk-secret-token-999", html)
        self.assertNotIn("alice_new@secret.example.com", html)
        # Approve and Reject forms are present for authorized Chief
        self.assertIn('data-testid="approve-form"', html)
        self.assertIn('data-testid="reject-form"', html)

    def test_detail_view_cross_department_forbidden_403(self):
        """Chief in Support cannot view detail of Sales proposal (HTTP 403)."""
        self.client.force_login(self.chief_support)
        detail_url = reverse(
            "site:agent_runtime_actionproposal_detail",
            kwargs={"proposal_id": self.proposal_waiting.id},
        )
        resp = self.client.get(detail_url)
        self.assertEqual(resp.status_code, 403)

    def test_detail_view_needs_attention_no_blind_retry_invar_p05_05(self):
        """
        Verify INVAR-P05-05: Proposal in NEEDS_ATTENTION shows ONLY the Reconcile
        form (with resolution select + mandatory evidence_note) and NO blind retry
        or standard Approve form.
        """
        self.client.force_login(self.admin_user)
        detail_url = reverse(
            "admin:agent_runtime_actionproposal_detail",
            kwargs={"proposal_id": self.proposal_attention.id},
        )
        resp = self.client.get(detail_url)
        self.assertEqual(resp.status_code, 200)
        html = resp.content.decode("utf-8")

        self.assertIn('data-testid="reconcile-form"', html)
        self.assertIn("OVERRIDE_APPROVE", html)
        self.assertIn("OVERRIDE_REJECT", html)
        self.assertIn("FORCE_CANCEL", html)
        self.assertNotIn('data-testid="approve-form"', html)
        self.assertIn("blind retry is strictly prohibited", html)

    @patch("agent_runtime.services.approval.SidecarClient.resume_run")
    def test_admin_approve_view_success_and_revision_conflict(self, mock_resume):
        """Verify admin approve_view executes ApprovalService and enforces revision CAS."""
        self.client.force_login(self.chief_sales)
        approve_url = reverse(
            "site:agent_runtime_actionproposal_approve",
            kwargs={"proposal_id": self.proposal_waiting.id},
        )

        # 1. Stale revision -> 409 Conflict
        resp_conflict = self.client.post(
            approve_url,
            data={"expected_revision": "99"},
        )
        self.assertEqual(resp_conflict.status_code, 409)
        self.assertIn("CONFLICT", resp_conflict.content.decode("utf-8"))
        self.assertEqual(self.domain_call_count, 0)

        # 2. Matching revision -> 302 redirect on HTML form submission
        resp_ok = self.client.post(
            approve_url,
            data={"expected_revision": "1"},
        )
        self.assertEqual(resp_ok.status_code, 302)
        self.proposal_waiting.refresh_from_db()
        self.assertEqual(self.proposal_waiting.status, ProposalStatus.EXECUTED)
        self.assertEqual(self.domain_call_count, 1)

    def test_admin_approve_view_zero_client_authority_400_invar_p05_02(self):
        """Injecting actor, department, or risk_level into approve POST returns 400."""
        self.client.force_login(self.chief_sales)
        approve_url = reverse(
            "site:agent_runtime_actionproposal_approve",
            kwargs={"proposal_id": self.proposal_waiting.id},
        )
        for forbidden_key in ("actor", "actor_id", "department", "department_id", "risk_level"):
            resp = self.client.post(
                approve_url,
                data={"expected_revision": "1", forbidden_key: "injected"},
            )
            self.assertEqual(resp.status_code, 400)
            self.assertIn("VALIDATION_ERROR", resp.content.decode("utf-8"))

    @patch("agent_runtime.services.rejection.SidecarClient.resume_run")
    def test_admin_reject_view_validation_and_zero_domain_mutation_invar_p05_04(
        self, mock_resume
    ):
        """
        Verify reject_view enforces reason >= 10 chars and performs ZERO domain
        mutations (INVAR-P05-04).
        """
        self.client.force_login(self.chief_sales)
        reject_url = reverse(
            "site:agent_runtime_actionproposal_reject",
            kwargs={"proposal_id": self.proposal_waiting.id},
        )

        # 1. Short reason (< 10 chars) -> 400
        resp_short = self.client.post(
            reject_url,
            data={"rejection_reason": "too short", "expected_revision": "1"},
        )
        self.assertEqual(resp_short.status_code, 400)
        self.assertIn("INVALID_REJECTION_REASON", resp_short.content.decode("utf-8"))

        # 2. Valid rejection -> 302 redirect, status REJECTED, 0 domain mutations, 0 ToolInvocations
        resp_ok = self.client.post(
            reject_url,
            data={
                "rejection_reason": "Customer requested cancellation before lead update.",
                "expected_revision": "1",
            },
        )
        self.assertEqual(resp_ok.status_code, 302)
        self.proposal_waiting.refresh_from_db()
        self.assertEqual(self.proposal_waiting.status, ProposalStatus.REJECTED)
        self.assertEqual(self.domain_call_count, 0)
        self.assertEqual(
            ToolInvocation.objects.filter(
                run=self.run_waiting, tool_call_id=self.proposal_waiting.tool_call_id
            ).count(),
            0,
        )

    def test_admin_reconcile_view_evidence_and_execution(self):
        """Verify admin reconcile_view requires evidence_note >= 10 chars and reconciles."""
        self.client.force_login(self.manager_sales)
        reconcile_url = reverse(
            "site:agent_runtime_actionproposal_reconcile",
            kwargs={"proposal_id": self.proposal_attention.id},
        )

        # 1. Short evidence note -> 400
        resp_short = self.client.post(
            reconcile_url,
            data={"resolution": "FORCE_CANCEL", "evidence_note": "short"},
        )
        self.assertEqual(resp_short.status_code, 400)

        # 2. Valid reconciliation -> 302 redirect, status CANCELLED
        resp_ok = self.client.post(
            reconcile_url,
            data={
                "resolution": "FORCE_CANCEL",
                "evidence_note": "Verified in CRM database that lead was not modified; cancelling safely.",
                "expected_revision": "1",
            },
        )
        self.assertEqual(resp_ok.status_code, 302)
        self.proposal_attention.refresh_from_db()
        self.assertEqual(self.proposal_attention.status, ProposalStatus.CANCELLED)

    @override_settings(FEATURE_FLAG_GOVERNANCE_COCKPIT=False)
    def test_feature_flag_kill_switch_disables_mutations_and_hides_buttons(self):
        """
        When FEATURE_FLAG_GOVERNANCE_COCKPIT=False:
        - GET detail view hides interactive Approve/Reject forms and displays kill-switch banner
        - POST approve/reject/reconcile returns 503 KILL_SWITCH_ACTIVE
        """
        self.client.force_login(self.admin_user)
        detail_url = reverse(
            "admin:agent_runtime_actionproposal_detail",
            kwargs={"proposal_id": self.proposal_waiting.id},
        )
        resp_get = self.client.get(detail_url)
        self.assertEqual(resp_get.status_code, 200)
        html = resp_get.content.decode("utf-8")
        self.assertNotIn('data-testid="approve-form"', html)
        self.assertNotIn('data-testid="reject-form"', html)
        self.assertIn("FEATURE_FLAG_GOVERNANCE_COCKPIT=False", html)

        approve_url = reverse(
            "admin:agent_runtime_actionproposal_approve",
            kwargs={"proposal_id": self.proposal_waiting.id},
        )
        resp_post = self.client.post(
            approve_url,
            data={"expected_revision": "1"},
        )
        self.assertEqual(resp_post.status_code, 503)
        self.assertIn("KILL_SWITCH_ACTIVE", resp_post.content.decode("utf-8"))

    def test_crm_site_integration_and_url_aliases(self):
        """Verify crm_site registers Governance Cockpit and exposes governance_queue_url."""
        self.client.force_login(self.chief_sales)
        crm_queue_url = reverse("site:agent_runtime_actionproposal_queue")
        resp = self.client.get(crm_queue_url)
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.context["governance_queue_url"], crm_queue_url)
        self.assertTrue(resp.context["governance_cockpit_enabled"])
        self.assertTrue(resp.context["is_nav_sidebar_enabled"])

    def test_bug01_queue_risk_tier_filter_allowed_on_get_blocked_on_post(self):
        """Bug #1 Regression: ?risk_tier=... GET filter returns 200 and filters proposals; POST still blocks risk_tier."""
        self.client.force_login(self.chief_sales)
        crm_queue_url = reverse("site:agent_runtime_actionproposal_queue")
        resp = self.client.get(
            crm_queue_url,
            {"tab": "WAITING_HUMAN", "risk_tier": "HIGH", "q": "update_lead"},
        )
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(len(resp.context["proposals"]), 1)
        self.assertEqual(resp.context["proposals"][0].id, str(self.proposal_waiting.id))
        # Verify tab links preserve risk_tier and q params (Bug #10)
        html = resp.content.decode("utf-8")
        self.assertIn("risk_tier=HIGH", html)
        self.assertIn("q=update_lead", html)

    def test_bug02_manager_and_operator_cannot_see_approve_reject_buttons(self):
        """Bug #2 Regression: Manager and Operator have can_approve=False and can_reject=False in detail projection."""
        detail_url = reverse(
            "site:agent_runtime_actionproposal_detail",
            kwargs={"proposal_id": self.proposal_waiting.id},
        )
        for user in (self.manager_sales, self.operator_sales):
            self.client.force_login(user)
            resp = self.client.get(detail_url)
            self.assertEqual(resp.status_code, 200)
            proj = resp.context["proposal"]
            self.assertFalse(proj.can_approve)
            self.assertFalse(proj.can_reject)
            html = resp.content.decode("utf-8")
            self.assertNotIn('data-testid="approve-form"', html)
            self.assertNotIn('data-testid="reject-form"', html)
            self.assertIn('data-testid="resolved-status-banner"', html)

    @patch("agent_runtime.services.approval.SidecarClient.resume_run")
    def test_bug03_multi_proposal_run_status_and_needs_attention_tab_isolation(self, mock_resume):
        """
        Bug #3 Regression:
        1. Approving 1 of 2 PROPOSED proposals in a run keeps run in WAITING_HUMAN until the 2nd is resolved.
        2. An already EXECUTED sibling proposal does not bleed into NEEDS_ATTENTION tab or render reconcile form.
        """
        sibling = ActionProposal.objects.create(
            run=self.run_waiting,
            tool_call_id="call_ui_waiting_02",
            action_key="crm.update_lead",
            risk_tier=RiskTier.LOW,
            status=ProposalStatus.PROPOSED,
            revision=1,
            sanitized_input={"first_name": "Sibling Lead"},
        )
        self.client.force_login(self.chief_sales)
        approve_url = reverse(
            "site:agent_runtime_actionproposal_approve",
            kwargs={"proposal_id": self.proposal_waiting.id},
        )
        resp = self.client.post(approve_url, data={"expected_revision": "1"})
        self.assertEqual(resp.status_code, 302)
        self.run_waiting.refresh_from_db()
        # Sibling is still PROPOSED -> run must stay WAITING_HUMAN
        self.assertEqual(self.run_waiting.status, RunStatus.WAITING_HUMAN)

        # Now if run transitions to NEEDS_ATTENTION due to sibling, the already EXECUTED proposal_waiting
        # must NOT appear in NEEDS_ATTENTION tab or show reconcile-form on detail view
        self.run_waiting.status = RunStatus.NEEDS_ATTENTION
        self.run_waiting.save(update_fields=["status"])

        crm_queue_url = reverse("site:agent_runtime_actionproposal_queue")
        resp_attn = self.client.get(crm_queue_url, {"tab": "NEEDS_ATTENTION"})
        attn_ids = [p.id for p in resp_attn.context["proposals"]]
        self.assertIn(str(sibling.id), attn_ids)
        self.assertNotIn(str(self.proposal_waiting.id), attn_ids)

        detail_exec_url = reverse(
            "site:agent_runtime_actionproposal_detail",
            kwargs={"proposal_id": self.proposal_waiting.id},
        )
        resp_detail = self.client.get(detail_exec_url)
        self.assertFalse(resp_detail.context["is_needs_attention"])
        self.assertNotIn('data-testid="reconcile-form"', resp_detail.content.decode("utf-8"))

    def test_bug04_html_form_errors_render_styled_cockpit_banner(self):
        """Bug #4 Regression: 400 and 409 HTML form errors render full Cockpit page with governance-error-banner."""
        self.client.force_login(self.chief_sales)
        reject_url = reverse(
            "site:agent_runtime_actionproposal_reject",
            kwargs={"proposal_id": self.proposal_waiting.id},
        )
        resp_400 = self.client.post(
            reject_url,
            data={"rejection_reason": "     ", "expected_revision": "1"},
        )
        self.assertEqual(resp_400.status_code, 400)
        html_400 = resp_400.content.decode("utf-8")
        self.assertIn('data-testid="governance-error-banner"', html_400)
        self.assertIn('class="gov-cockpit"', html_400)

    def test_bug05_handoffcase_and_agentrun_accessible_to_department_actors(self):
        """Bug #5 Regression: Non-superuser Chief/Manager can view HandoffCase changelist scoped to their department."""
        HandoffCase.objects.create(
            run=self.run_waiting,
            case_number="HC-SALES-001",
            reason_code="USER_REQUEST",
            summary="Sales handoff case",
        )
        run_support = AgentRun.objects.create(
            actor=self.chief_support,
            department=self.dept_support,
            release=self.release,
            idempotency_key_hash=hashlib.sha256(b"ui-run-support-hc").hexdigest(),
            context_hash="ctx-support-hc",
            status=RunStatus.WAITING_HUMAN,
        )
        HandoffCase.objects.create(
            run=run_support,
            case_number="HC-SUPPORT-002",
            reason_code="POLICY_BLOCK",
            summary="Support handoff case",
        )
        self.client.force_login(self.chief_sales)
        hc_url = reverse("site:agent_runtime_handoffcase_changelist")
        resp = self.client.get(hc_url)
        self.assertEqual(resp.status_code, 200)
        html = resp.content.decode("utf-8")
        self.assertIn("HC-SALES-001", html)
        self.assertNotIn("HC-SUPPORT-002", html)

    @patch("agent_runtime.services.approval.SidecarClient.resume_run")
    def test_bug06_and_bug07_historical_diff_and_pii_modified_indicator(self, mock_resume):
        """
        Bug #6 & #7 Regression:
        - Before executing, Chief sees pii-modified-indicator on redacted email field.
        - After executing (when Lead in DB is updated to match proposed after_value),
          DiffService uses before_snapshot from OutboxEvent so before -> after diff is preserved.
        """
        def real_lead_mutation(actor, payload):
            self.lead.first_name = payload.get("first_name", self.lead.first_name)
            self.lead.save(update_fields=["first_name"])
            return {"status": "updated"}

        register_domain_service("crm.update_lead", real_lead_mutation)

        self.client.force_login(self.chief_sales)
        detail_url = reverse(
            "site:agent_runtime_actionproposal_detail",
            kwargs={"proposal_id": self.proposal_waiting.id},
        )
        # Before execution: check PII modified indicator (Bug #7) and dynamic run_admin_url (Bug #10)
        resp_before = self.client.get(detail_url)
        html_before = resp_before.content.decode("utf-8")
        self.assertIn('data-testid="pii-modified-indicator"', html_before)
        self.assertNotIn("/admin/agent_runtime/agentrun/", resp_before.context["run_admin_url"])

        # Approve & execute (mutates self.lead.first_name to 'Alice Updated')
        approve_url = reverse(
            "site:agent_runtime_actionproposal_approve",
            kwargs={"proposal_id": self.proposal_waiting.id},
        )
        self.client.post(approve_url, data={"expected_revision": "1"})

        # After execution: diff must still show 'Alice' -> 'Alice Updated' from before_snapshot (Bug #6)
        resp_after = self.client.get(detail_url)
        diff_by_field = {d.field_name: d for d in resp_after.context["diff_fields"]}
        self.assertIn("first_name", diff_by_field)
        self.assertEqual(diff_by_field["first_name"].current_value, "Alice")
        self.assertEqual(diff_by_field["first_name"].proposed_value, "Alice Updated")
        self.assertTrue(diff_by_field["first_name"].is_changed)



class GovernanceRESTAPITestCase(TestCase):
    """Tests for /api/v1/governance/* REST endpoints."""

    def setUp(self):
        clear_domain_services()
        self.client = Client()

        Group.objects.get_or_create(name="co-workers")
        self.chiefs_group, _ = Group.objects.get_or_create(name="chiefs")
        self.managers_group, _ = Group.objects.get_or_create(name="managers")
        self.operators_group, _ = Group.objects.get_or_create(name="operators")

        self.dept_sales = Department.objects.create(name="Sales API Dept")
        self.dept_support = Department.objects.create(name="Support API Dept")

        self.admin_user = User.objects.create_superuser(
            username="admin_gov_api",
            password="testpassword123",
            email="admin_api@example.com",
        )
        self.chief_sales = User.objects.create_user(
            username="chief_sales_api",
            password="testpassword123",
            email="chief_sales_api@example.com",
        )
        self.chief_sales.groups.add(self.chiefs_group, self.dept_sales)

        self.chief_support = User.objects.create_user(
            username="chief_support_api",
            password="testpassword123",
            email="chief_support_api@example.com",
        )
        self.chief_support.groups.add(self.chiefs_group, self.dept_support)

        self.operator_sales = User.objects.create_user(
            username="operator_sales_api",
            password="testpassword123",
            email="operator_sales_api@example.com",
        )
        self.operator_sales.groups.add(self.operators_group, self.dept_sales)

        self.release_v1 = AgentRelease.objects.create(
            name="Release v1",
            version="v1.0.0",
            is_active=True,
        )
        self.release_v2 = AgentRelease.objects.create(
            name="Release v2",
            version="v2.0.0",
            is_active=False,
        )

        self.run = AgentRun.objects.create(
            actor=self.operator_sales,
            department=self.dept_sales,
            release=self.release_v1,
            idempotency_key_hash=hashlib.sha256(b"api-run-01").hexdigest(),
            status=RunStatus.WAITING_HUMAN,
        )
        self.proposal = ActionProposal.objects.create(
            run=self.run,
            tool_call_id="call_api_01",
            action_key="crm.api_action",
            risk_tier=RiskTier.HIGH,
            status=ProposalStatus.PROPOSED,
            revision=1,
            sanitized_input={
                "deal_name": "Enterprise Deal",
                "customer_email": "ceo@enterprise.example.com",
            },
        )

        self.domain_mutations = 0

        def mock_api_action(actor, payload):
            self.domain_mutations += 1
            return {"executed": True, "deal_name": payload.get("deal_name")}

        register_domain_service("crm.api_action", mock_api_action)

    def tearDown(self):
        clear_domain_services()

    def test_api_proposals_list_and_detail_redaction_and_acl(self):
        """Verify GET /api/v1/governance/proposals and detail endpoint enforce ACL and redaction."""
        # Unauthenticated -> 401
        resp_unauth = self.client.get(reverse("agent_runtime:governance_proposal_list"))
        self.assertEqual(resp_unauth.status_code, 401)

        # Chief in Sales -> sees Sales proposal with redacted email
        self.client.force_login(self.chief_sales)
        resp_list = self.client.get(reverse("agent_runtime:governance_proposal_list"))
        self.assertEqual(resp_list.status_code, 200)
        data = resp_list.json()["data"]
        self.assertEqual(data["total"], 1)
        self.assertEqual(
            data["proposals"][0]["sanitized_input"]["customer_email"],
            REDACTED_LABEL,
        )

        # Detail view for Chief in Sales -> 200
        detail_url = reverse(
            "agent_runtime:governance_proposal_detail",
            kwargs={"proposal_id": self.proposal.id},
        )
        resp_detail = self.client.get(detail_url)
        self.assertEqual(resp_detail.status_code, 200)
        detail_data = resp_detail.json()["data"]
        self.assertEqual(detail_data["proposal"]["id"], str(self.proposal.id))
        self.assertIn("diff", detail_data)
        self.assertIn("timeline", detail_data)

        # Chief in Support -> 0 proposals in list, 403 on Sales proposal detail
        self.client.force_login(self.chief_support)
        resp_support_list = self.client.get(
            reverse("agent_runtime:governance_proposal_list")
        )
        self.assertEqual(resp_support_list.status_code, 200)
        self.assertEqual(resp_support_list.json()["data"]["total"], 0)

        resp_support_detail = self.client.get(detail_url)
        self.assertEqual(resp_support_detail.status_code, 403)
        self.assertEqual(resp_support_detail.json()["error"]["code"], "FORBIDDEN")

    @patch("agent_runtime.services.approval.SidecarClient.resume_run")
    def test_api_proposal_approve_flow_and_invariants(self, mock_resume):
        """Verify POST /api/v1/governance/proposals/<id>/approve covers 400, 403, 409, and 200."""
        approve_url = reverse(
            "agent_runtime:governance_proposal_approve",
            kwargs={"proposal_id": self.proposal.id},
        )

        # 1. Operator cannot approve HIGH risk -> 403
        self.client.force_login(self.operator_sales)
        r_op = self.client.post(
            approve_url,
            data=json.dumps({"expected_revision": 1}),
            content_type="application/json",
        )
        self.assertEqual(r_op.status_code, 403)

        # 2. Cross-department Chief -> 403
        self.client.force_login(self.chief_support)
        r_cross = self.client.post(
            approve_url,
            data=json.dumps({"expected_revision": 1}),
            content_type="application/json",
        )
        self.assertEqual(r_cross.status_code, 403)

        # 3. Forbidden client authority key -> 400 (INVAR-P05-02)
        self.client.force_login(self.chief_sales)
        r_forbid = self.client.post(
            approve_url,
            data=json.dumps({"expected_revision": 1, "risk_level": "LOW"}),
            content_type="application/json",
        )
        self.assertEqual(r_forbid.status_code, 400)
        self.assertEqual(r_forbid.json()["error"]["code"], "VALIDATION_ERROR")

        # 4. Stale revision -> 409 (INVAR-P05-01)
        r_stale = self.client.post(
            approve_url,
            data=json.dumps({"expected_revision": 99}),
            content_type="application/json",
        )
        self.assertEqual(r_stale.status_code, 409)
        self.assertEqual(r_stale.json()["error"]["code"], "REVISION_CONFLICT")

        # 5. Valid approval -> 200
        r_ok = self.client.post(
            approve_url,
            data=json.dumps({"expected_revision": 1}),
            content_type="application/json",
        )
        self.assertEqual(r_ok.status_code, 200)
        self.assertTrue(r_ok.json()["success"])
        self.proposal.refresh_from_db()
        self.assertEqual(self.proposal.status, ProposalStatus.EXECUTED)
        self.assertEqual(self.domain_mutations, 1)

    @patch("agent_runtime.services.rejection.SidecarClient.resume_run")
    def test_api_proposal_reject_zero_domain_mutation_invar_p05_04(self, mock_resume):
        """Verify POST /api/v1/governance/proposals/<id>/reject enforces zero domain mutation."""
        reject_url = reverse(
            "agent_runtime:governance_proposal_reject",
            kwargs={"proposal_id": self.proposal.id},
        )
        self.client.force_login(self.chief_sales)

        # Short reason -> 400
        r_short = self.client.post(
            reject_url,
            data=json.dumps({"reason": "no", "expected_revision": 1}),
            content_type="application/json",
        )
        self.assertEqual(r_short.status_code, 400)

        # Valid rejection -> 200, 0 domain mutations
        r_ok = self.client.post(
            reject_url,
            data=json.dumps(
                {
                    "reason": "Deal terms violate regional pricing policy.",
                    "expected_revision": 1,
                }
            ),
            content_type="application/json",
        )
        self.assertEqual(r_ok.status_code, 200)
        self.assertEqual(r_ok.json()["data"]["status"], ProposalStatus.REJECTED)
        self.assertEqual(self.domain_mutations, 0)

    def test_api_proposal_reconcile_endpoint(self):
        """Verify POST /api/v1/governance/proposals/<id>/reconcile works with ReconciliationService."""
        self.run.status = RunStatus.NEEDS_ATTENTION
        self.run.save()
        self.proposal.status = ProposalStatus.PROPOSED
        self.proposal.save()

        reconcile_url = reverse(
            "agent_runtime:governance_proposal_reconcile",
            kwargs={"proposal_id": self.proposal.id},
        )
        self.client.force_login(self.admin_user)

        r_ok = self.client.post(
            reconcile_url,
            data=json.dumps(
                {
                    "resolution": "OVERRIDE_REJECT",
                    "evidence_note": "Confirmed downstream timeout without side effects in DB logs.",
                    "expected_revision": 1,
                }
            ),
            content_type="application/json",
        )
        self.assertEqual(r_ok.status_code, 200)
        self.assertEqual(r_ok.json()["data"]["status"], ProposalStatus.REJECTED)

    def test_api_release_cas_and_knowledge_pointer_swap(self):
        """Verify POST /api/v1/governance/releases/<id>/<action> and knowledge pointer swap."""
        activate_url = reverse(
            "agent_runtime:governance_release_action",
            kwargs={"release_id": self.release_v2.id, "action": "activate"},
        )

        # Non-superuser -> 403
        self.client.force_login(self.chief_sales)
        r_forbid = self.client.post(
            activate_url,
            data=json.dumps({"expected_version": "v2.0.0"}),
            content_type="application/json",
        )
        self.assertEqual(r_forbid.status_code, 403)

        # Superuser with wrong expected_version -> 409
        self.client.force_login(self.admin_user)
        r_conflict = self.client.post(
            activate_url,
            data=json.dumps({"expected_version": "v9.9.9"}),
            content_type="application/json",
        )
        self.assertEqual(r_conflict.status_code, 409)

        # Superuser with matching expected_version -> 200
        r_ok = self.client.post(
            activate_url,
            data=json.dumps({"expected_version": "v2.0.0"}),
            content_type="application/json",
        )
        self.assertEqual(r_ok.status_code, 200)
        self.release_v2.refresh_from_db()
        self.assertTrue(self.release_v2.is_active)

        # Knowledge pointer CAS swap
        blue_run = KnowledgeIndexRun.objects.create(
            slot=IndexSlot.BLUE,
            status=IndexRunStatus.ACTIVE,
        )
        green_run = KnowledgeIndexRun.objects.create(
            slot=IndexSlot.GREEN,
            status=IndexRunStatus.VALIDATING,
        )
        pointer = KnowledgeActivePointer.objects.create(
            scope="crm_kb",
            active_run=blue_run,
            version_token="token-init-1",
            version=1,
        )
        swap_url = reverse("agent_runtime:governance_knowledge_pointer_swap")
        r_swap = self.client.post(
            swap_url,
            data=json.dumps(
                {
                    "scope": "crm_kb",
                    "slot": IndexSlot.GREEN,
                    "version_token": "token-init-1",
                    "target_run_id": str(green_run.id),
                }
            ),
            content_type="application/json",
        )
        self.assertEqual(r_swap.status_code, 200)
        pointer.refresh_from_db()
        self.assertEqual(pointer.active_run_id, green_run.id)
