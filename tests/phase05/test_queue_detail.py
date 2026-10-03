"""
WP6 — Phase 05 Test Matrix: Function 1 — Governance Queue & Detail Views (23 Tests).
Covers:
- 5 Unit tests (Projection mapping, PII redaction, DiffService comparison, DiffService redaction, New-record diff)
- 3 Contract tests (Queue API envelope, Detail API envelope, Admin context no raw QuerySet leak)
- 5 Integration tests (Filter tabs, Pagination 20/page, Detail 2-col diff + timeline, Chief dept scope, Admin all depts)
- 5 Security tests (Cross-dept 403 INVAR-P05-06, Unauthenticated 401/302, Non-chief 403, Sensitive masking, Client authority injection 400 INVAR-P05-02)
- 3 Recovery tests (Kill switch < 10ms & UI banner, Degraded missing CRM target object, Deactivated actor history preservation)
- 2 Browser/UI tests (Queue accessibility/touch targets/aria-live, Detail responsive diff grid & timeline structure)
"""

import hashlib
import time
import uuid

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.contrib.contenttypes.models import ContentType
from django.db.models.query import QuerySet
from django.test import Client, TestCase, override_settings
from django.urls import reverse

from agent_runtime.models import (
    ActionProposal,
    AgentRelease,
    AgentRun,
    PolicyDecision,
    PolicyVerdict,
    ProposalStatus,
    RiskTier,
    RunStatus,
)
from agent_runtime.policy.actor_context import ActorContext
from agent_runtime.services.diff import DiffService
from agent_runtime.services.projection import (
    GovernanceProjectionService,
    ProjectedProposal,
)
from agent_runtime.services.redaction import REDACTED_LABEL, RedactionService
from common.models import Department
from crm.models.lead import Lead

User = get_user_model()


class GovernanceQueueAndDetailTestCase(TestCase):
    """23 mandatory test cases for Governance Queue & Detail functionality."""

    def setUp(self):
        self.client = Client()

        # Standard CRM & Governance groups
        self.coworkers_group, _ = Group.objects.get_or_create(name="co-workers")
        self.chiefs_group, _ = Group.objects.get_or_create(name="chiefs")
        self.managers_group, _ = Group.objects.get_or_create(name="managers")
        self.operators_group, _ = Group.objects.get_or_create(name="operators")
        self.superoperators_group, _ = Group.objects.get_or_create(name="superoperators")

        # Two isolated departments
        self.dept_sales = Department.objects.create(name="Sales Department P05")
        self.dept_support = Department.objects.create(name="Support Department P05")

        # Superuser (Administrator)
        self.admin_user = User.objects.create_superuser(
            username="p05_qd_admin",
            password="testpassword123",
            email="p05_qd_admin@example.com",
        )

        # Chief in Sales
        self.chief_sales = User.objects.create_user(
            username="p05_qd_chief_sales",
            password="testpassword123",
            email="p05_qd_chief_sales@example.com",
            is_staff=True,
        )
        self.chief_sales.groups.add(self.chiefs_group, self.dept_sales)

        # Chief in Support
        self.chief_support = User.objects.create_user(
            username="p05_qd_chief_support",
            password="testpassword123",
            email="p05_qd_chief_support@example.com",
            is_staff=True,
        )
        self.chief_support.groups.add(self.chiefs_group, self.dept_support)

        # Operator in Sales
        self.operator_sales = User.objects.create_user(
            username="p05_qd_operator_sales",
            password="testpassword123",
            email="p05_qd_operator_sales@example.com",
            is_staff=True,
        )
        self.operator_sales.groups.add(self.operators_group, self.dept_sales)

        # Regular co-worker without any governance role
        self.regular_coworker = User.objects.create_user(
            username="p05_qd_coworker",
            password="testpassword123",
            email="p05_qd_coworker@example.com",
            is_staff=True,
        )
        self.regular_coworker.groups.add(self.coworkers_group, self.dept_sales)

        # Active Release
        self.release = AgentRelease.objects.create(
            name="Phase 05 Queue Release",
            version="v5.0.0",
            is_active=True,
            allowed_capabilities=["sales", "operations"],
        )

        # Target CRM Lead in Sales
        self.lead = Lead.objects.create(
            first_name="Nguyen",
            last_name="Van A",
            email="nguyenvana@customer.vn",
            phone="+84912345678",
            company_name="VietCorp",
            description="Existing lead description",
            department=self.dept_sales,
            owner=self.operator_sales,
        )
        self.lead_ct = ContentType.objects.get_for_model(Lead)

        # 1. Sales Run & Proposal in WAITING_HUMAN
        self.run_sales_waiting = AgentRun.objects.create(
            actor=self.operator_sales,
            department=self.dept_sales,
            release=self.release,
            idempotency_key_hash=hashlib.sha256(b"qd-run-sales-waiting").hexdigest(),
            status=RunStatus.WAITING_HUMAN,
            target_content_type=self.lead_ct,
            target_object_id=str(self.lead.pk),
            target_revision="1",
        )
        self.proposal_sales_waiting = ActionProposal.objects.create(
            run=self.run_sales_waiting,
            tool_call_id="call_qd_waiting_01",
            action_key="crm.update_lead",
            risk_tier=RiskTier.HIGH,
            status=ProposalStatus.PROPOSED,
            revision=1,
            target_content_type=self.lead_ct,
            target_object_id=str(self.lead.pk),
            target_revision="1",
            evidence_revision_ids=["ev-101", "ev-102"],
            sanitized_input={
                "first_name": "Nguyen Updated",
                "company_name": "VietCorp",
                "description": None,
                "new_tag": "VIP_ENTERPRISE",
                "email": "new_contact@customer.vn",
                "phone": "0987654321",
                "api_key": "sk-live-super-secret-999",
                "salary": 150000,
                "department_notes": "Sales internal margin 18%",
            },
        )
        PolicyDecision.objects.create(
            run=self.run_sales_waiting,
            proposal=self.proposal_sales_waiting,
            verdict=PolicyVerdict.REQUIRE_APPROVAL,
            reason_code="HIGH_RISK_LEAD_MUTATION",
            policy_version="1.0.0",
        )

        # 2. Sales Run & Proposal in BLOCKED / REJECTED (also claimed/rejected by chief_sales for MY_APPROVALS)
        self.run_sales_blocked = AgentRun.objects.create(
            actor=self.operator_sales,
            department=self.dept_sales,
            release=self.release,
            idempotency_key_hash=hashlib.sha256(b"qd-run-sales-blocked").hexdigest(),
            status=RunStatus.BLOCKED,
        )
        self.proposal_sales_blocked = ActionProposal.objects.create(
            run=self.run_sales_blocked,
            tool_call_id="call_qd_blocked_01",
            action_key="crm.delete_lead",
            risk_tier=RiskTier.CRITICAL,
            status=ProposalStatus.REJECTED,
            rejected_by=self.chief_sales,
            rejection_reason="Deletion of active lead is prohibited by policy.",
            revision=2,
            sanitized_input={"lead_id": self.lead.pk},
        )
        PolicyDecision.objects.create(
            run=self.run_sales_blocked,
            proposal=self.proposal_sales_blocked,
            verdict=PolicyVerdict.BLOCKED,
            reason_code="DENY_LIST_ACTION",
            policy_version="1.0.0",
        )

        # 3. Sales Run & Proposal in NEEDS_ATTENTION
        self.run_sales_attention = AgentRun.objects.create(
            actor=self.operator_sales,
            department=self.dept_sales,
            release=self.release,
            idempotency_key_hash=hashlib.sha256(b"qd-run-sales-attn").hexdigest(),
            status=RunStatus.NEEDS_ATTENTION,
        )
        self.proposal_sales_attention = ActionProposal.objects.create(
            run=self.run_sales_attention,
            tool_call_id="call_qd_attn_01",
            action_key="crm.convert_request",
            risk_tier=RiskTier.HIGH,
            status=ProposalStatus.PROPOSED,
            revision=1,
            sanitized_input={"request_id": 404},
        )
        PolicyDecision.objects.create(
            run=self.run_sales_attention,
            proposal=self.proposal_sales_attention,
            verdict=PolicyVerdict.NEEDS_ATTENTION,
            reason_code="AMBIGUOUS_DOWNSTREAM_TIMEOUT",
            policy_version="1.0.0",
        )

        # 4. Support Department Run & Proposal
        self.run_support = AgentRun.objects.create(
            actor=self.chief_support,
            department=self.dept_support,
            release=self.release,
            idempotency_key_hash=hashlib.sha256(b"qd-run-support-01").hexdigest(),
            status=RunStatus.WAITING_HUMAN,
        )
        self.proposal_support = ActionProposal.objects.create(
            run=self.run_support,
            tool_call_id="call_qd_support_01",
            action_key="crm.update_ticket",
            risk_tier=RiskTier.MEDIUM,
            status=ProposalStatus.PROPOSED,
            revision=1,
            sanitized_input={"ticket_id": 9001, "priority": "URGENT"},
        )

    # =========================================================================
    # 1. UNIT TESTS (5 tests)
    # =========================================================================

    def test_unit_01_projection_fields_mapping(self):
        """Unit 1: GovernanceProjectionService maps fields, permissions, and dict access accurately."""
        chief_ctx = ActorContext.from_user(self.chief_sales)
        projected = GovernanceProjectionService.project_proposal(
            self.proposal_sales_waiting, chief_ctx
        )

        self.assertIsInstance(projected, ProjectedProposal)
        self.assertEqual(projected.id, str(self.proposal_sales_waiting.id))
        self.assertEqual(projected.run_id, str(self.run_sales_waiting.id))
        self.assertEqual(projected.action_key, "crm.update_lead")
        self.assertEqual(projected.risk_tier, RiskTier.HIGH)
        self.assertEqual(projected.status, ProposalStatus.PROPOSED)
        self.assertEqual(projected.policy_verdict, PolicyVerdict.REQUIRE_APPROVAL)
        self.assertEqual(projected.policy_reason_code, "HIGH_RISK_LEAD_MUTATION")
        self.assertEqual(projected.evidence_revision_ids, ["ev-101", "ev-102"])
        self.assertTrue(projected.can_claim)
        self.assertTrue(projected.can_approve)
        self.assertTrue(projected.can_reject)
        self.assertFalse(projected.can_reconcile)

        # Dict-like interface for templates & JSON serialization
        self.assertEqual(projected["action_key"], "crm.update_lead")
        self.assertEqual(projected.get("revision"), 1)
        self.assertIn("sanitized_input", projected)
        as_dict = projected.to_dict()
        self.assertIsInstance(as_dict["diff_fields"], list)

    def test_unit_02_pii_redaction_patterns(self):
        """Unit 2: RedactionService masks VN phone, email, CCCD (9/12 digits), and credit card."""
        raw_text = (
            "Contact email is alice.nguyen@vietcorp.vn, VN phone +84912345678 or 0987654321, "
            "CCCD 079099001234, CMND 123456789, Card 4532-0151-1283-0366."
        )
        redacted = RedactionService.redact_text(raw_text)

        self.assertNotIn("alice.nguyen@vietcorp.vn", redacted)
        self.assertNotIn("+84912345678", redacted)
        self.assertNotIn("0987654321", redacted)
        self.assertNotIn("079099001234", redacted)
        self.assertNotIn("123456789", redacted)
        self.assertNotIn("4532-0151-1283-0366", redacted)
        self.assertIn(REDACTED_LABEL, redacted)

        # Admin sees unredacted dict; non-admin gets PII and sensitive keys masked
        admin_ctx = ActorContext.from_user(self.admin_user)
        chief_ctx = ActorContext.from_user(self.chief_sales)
        sample = {"note": raw_text, "password": "secret-password"}

        admin_view = RedactionService.redact_dict(sample, actor=admin_ctx)
        chief_view = RedactionService.redact_dict(sample, actor=chief_ctx)

        self.assertEqual(admin_view["password"], "secret-password")
        self.assertIn("alice.nguyen@vietcorp.vn", admin_view["note"])
        self.assertEqual(chief_view["password"], REDACTED_LABEL)
        self.assertNotIn("alice.nguyen@vietcorp.vn", chief_view["note"])

    def test_unit_03_diff_service_field_comparison(self):
        """Unit 3: DiffService accurately classifies ADDED, MODIFIED, REMOVED, and UNCHANGED fields."""
        admin_ctx = ActorContext.from_user(self.admin_user)
        diff = DiffService.compute_diff(
            target_content_type=self.lead_ct,
            target_id=self.lead.pk,
            proposed_changes={
                "first_name": "Nguyen Updated",      # MODIFIED ("Nguyen" -> "Nguyen Updated")
                "company_name": "VietCorp",          # UNCHANGED ("VietCorp" == "VietCorp")
                "description": None,                 # REMOVED ("Existing lead description" -> None)
                "new_custom_field": "Added Value",   # ADDED (None -> "Added Value")
            },
            actor=admin_ctx,
            target_department_id=self.dept_sales.id,
        )

        self.assertFalse(diff.is_new_record)
        self.assertTrue(diff.has_changes)
        by_name = {f.field_name: f for f in diff.fields}

        self.assertEqual(by_name["first_name"].change_type, "MODIFIED")
        self.assertTrue(by_name["first_name"].is_changed)
        self.assertEqual(by_name["company_name"].change_type, "UNCHANGED")
        self.assertFalse(by_name["company_name"].is_changed)
        self.assertEqual(by_name["description"].change_type, "REMOVED")
        self.assertTrue(by_name["description"].is_changed)
        self.assertEqual(by_name["new_custom_field"].change_type, "ADDED")
        self.assertTrue(by_name["new_custom_field"].is_changed)

    def test_unit_04_diff_service_redacted_fields(self):
        """Unit 4: DiffService masks sensitive fields for non-admin and dept-restricted fields for cross-dept."""
        chief_sales_ctx = ActorContext.from_user(self.chief_sales)
        chief_support_ctx = ActorContext.from_user(self.chief_support)

        # Chief in same department: api_key is REDACTED, department_notes is visible
        diff_same_dept = DiffService.compute_proposal_diff(
            self.proposal_sales_waiting, actor=chief_sales_ctx
        )
        fields_same = {f.field_name: f for f in diff_same_dept.fields}
        self.assertTrue(fields_same["api_key"].is_redacted)
        self.assertEqual(fields_same["api_key"].change_type, "REDACTED")
        self.assertEqual(fields_same["api_key"].proposed_value, REDACTED_LABEL)
        self.assertFalse(fields_same["department_notes"].is_redacted)

        # Chief in different department: both api_key and department_notes are REDACTED
        diff_cross_dept = DiffService.compute_proposal_diff(
            self.proposal_sales_waiting, actor=chief_support_ctx
        )
        fields_cross = {f.field_name: f for f in diff_cross_dept.fields}
        self.assertTrue(fields_cross["api_key"].is_redacted)
        self.assertTrue(fields_cross["department_notes"].is_redacted)
        self.assertEqual(fields_cross["department_notes"].proposed_value, REDACTED_LABEL)

    def test_unit_05_empty_target_new_record_diff(self):
        """Unit 5: DiffService with empty target_id treats proposal as a new record with ADDED fields."""
        admin_ctx = ActorContext.from_user(self.admin_user)
        diff = DiffService.compute_diff(
            target_content_type="crm.lead",
            target_id=None,
            proposed_changes={"first_name": "BrandNew", "company_name": "Acme"},
            actor=admin_ctx,
        )
        self.assertTrue(diff.is_new_record)
        self.assertTrue(diff.has_changes)
        for field in diff.fields:
            self.assertIsNone(field.current_value)
            self.assertEqual(field.change_type, "ADDED")

    # =========================================================================
    # 2. CONTRACT TESTS (3 tests)
    # =========================================================================

    def test_contract_01_queue_api_response_envelope_schema(self):
        """Contract 1: Queue API and Admin Queue context adhere strictly to pagination and tab_counts contract."""
        self.client.force_login(self.admin_user)

        # REST API envelope
        api_resp = self.client.get(reverse("agent_runtime:governance_proposal_list"))
        self.assertEqual(api_resp.status_code, 200)
        body = api_resp.json()
        self.assertTrue(body["success"])
        data = body["data"]
        for key in ("proposals", "total", "page", "num_pages", "page_size"):
            self.assertIn(key, data)
        self.assertIsInstance(data["proposals"], list)

        # Admin Queue View context contract (items, pagination, tab_counts)
        ui_resp = self.client.get(reverse("admin:agent_runtime_actionproposal_queue"))
        self.assertEqual(ui_resp.status_code, 200)
        self.assertIn("proposals", ui_resp.context)
        self.assertIn("paginator", ui_resp.context)
        self.assertIn("page_obj", ui_resp.context)
        self.assertIn("tab_counts", ui_resp.context)
        tab_counts = ui_resp.context["tab_counts"]
        for tab_key in ("ALL", "WAITING_HUMAN", "BLOCKED", "NEEDS_ATTENTION", "MY_APPROVALS"):
            self.assertIn(tab_key, tab_counts)

    def test_contract_02_detail_api_response_envelope_schema(self):
        """Contract 2: Detail API response envelope contains proposal, diff, diff_fields, and timeline."""
        self.client.force_login(self.admin_user)
        detail_url = reverse(
            "agent_runtime:governance_proposal_detail",
            kwargs={"proposal_id": self.proposal_sales_waiting.id},
        )
        resp = self.client.get(detail_url)
        self.assertEqual(resp.status_code, 200)
        payload = resp.json()
        self.assertTrue(payload["success"])
        data = payload["data"]

        self.assertIn("proposal", data)
        self.assertIn("diff", data)
        self.assertIn("diff_fields", data)
        self.assertIn("timeline", data)

        self.assertEqual(data["proposal"]["id"], str(self.proposal_sales_waiting.id))
        for diff_key in ("is_new_record", "target_type", "target_id", "fields", "has_changes"):
            self.assertIn(diff_key, data["diff"])
        self.assertTrue(len(data["timeline"]) >= 2)
        self.assertEqual(data["timeline"][0]["step"], "CREATED")

    def test_contract_03_admin_context_no_raw_queryset_leaked(self):
        """Contract 3: Queue and Detail admin contexts never expose raw ActionProposal QuerySets (INVAR-P05-06)."""
        self.client.force_login(self.chief_sales)

        queue_resp = self.client.get(reverse("site:agent_runtime_actionproposal_queue"))
        self.assertEqual(queue_resp.status_code, 200)
        proposals_ctx = queue_resp.context["proposals"]
        self.assertNotIsInstance(proposals_ctx, QuerySet)
        self.assertTrue(all(isinstance(item, ProjectedProposal) for item in proposals_ctx))
        self.assertTrue(
            all(isinstance(item, ProjectedProposal) for item in queue_resp.context["page_obj"].object_list)
        )

        detail_resp = self.client.get(
            reverse(
                "site:agent_runtime_actionproposal_detail",
                kwargs={"proposal_id": self.proposal_sales_waiting.id},
            )
        )
        self.assertEqual(detail_resp.status_code, 200)
        self.assertIsInstance(detail_resp.context["proposal"], ProjectedProposal)
        self.assertNotIsInstance(detail_resp.context["proposal"], ActionProposal)

    # =========================================================================
    # 3. INTEGRATION TESTS (5 tests)
    # =========================================================================

    def test_integration_01_queue_filter_tabs(self):
        """Integration 1: Queue filter tabs (WAITING_HUMAN, BLOCKED, NEEDS_ATTENTION, MY_APPROVALS, ALL)."""
        self.client.force_login(self.chief_sales)
        queue_url = reverse("site:agent_runtime_actionproposal_queue")

        # WAITING_HUMAN -> proposal_sales_waiting
        r_wait = self.client.get(queue_url, {"tab": "WAITING_HUMAN"})
        self.assertEqual([p.id for p in r_wait.context["proposals"]], [str(self.proposal_sales_waiting.id)])

        # BLOCKED -> proposal_sales_blocked
        r_blk = self.client.get(queue_url, {"tab": "BLOCKED"})
        self.assertEqual([p.id for p in r_blk.context["proposals"]], [str(self.proposal_sales_blocked.id)])

        # NEEDS_ATTENTION -> proposal_sales_attention
        r_attn = self.client.get(queue_url, {"tab": "NEEDS_ATTENTION"})
        self.assertEqual([p.id for p in r_attn.context["proposals"]], [str(self.proposal_sales_attention.id)])

        # MY_APPROVALS -> proposal_sales_blocked (rejected_by=chief_sales)
        r_mine = self.client.get(queue_url, {"tab": "MY_APPROVALS"})
        self.assertEqual([p.id for p in r_mine.context["proposals"]], [str(self.proposal_sales_blocked.id)])

        # ALL -> all 3 Sales proposals
        r_all = self.client.get(queue_url, {"tab": "ALL"})
        self.assertEqual(len(r_all.context["proposals"]), 3)

    def test_integration_02_pagination_20_items_per_page(self):
        """Integration 2: Queue paginates deterministically at 20 items per page."""
        for idx in range(22):
            ActionProposal.objects.create(
                run=self.run_sales_waiting,
                tool_call_id=f"call_bulk_page_{idx}",
                action_key="crm.update_lead",
                risk_tier=RiskTier.LOW,
                status=ProposalStatus.PROPOSED,
            )

        self.client.force_login(self.chief_sales)
        queue_url = reverse("site:agent_runtime_actionproposal_queue")

        page1 = self.client.get(queue_url, {"tab": "ALL", "page": 1})
        self.assertEqual(page1.status_code, 200)
        self.assertEqual(len(page1.context["proposals"]), 20)
        self.assertTrue(page1.context["page_obj"].has_next())

        page2 = self.client.get(queue_url, {"tab": "ALL", "page": 2})
        self.assertEqual(page2.status_code, 200)
        self.assertEqual(len(page2.context["proposals"]), 5)
        self.assertTrue(page2.context["page_obj"].has_previous())

    def test_integration_03_detail_view_renders_2col_diff_and_timeline(self):
        """Integration 3: Detail view renders 2-column side-by-side diff and chronological timeline."""
        self.client.force_login(self.chief_sales)
        detail_url = reverse(
            "site:agent_runtime_actionproposal_detail",
            kwargs={"proposal_id": self.proposal_sales_waiting.id},
        )
        resp = self.client.get(detail_url)
        self.assertEqual(resp.status_code, 200)
        html = resp.content.decode("utf-8")

        self.assertIn("Current CRM State", html)
        self.assertIn("Proposed Agent State", html)
        self.assertIn("Nguyen Updated", html)
        self.assertIn("Immutable Audit Timeline", html)
        self.assertIn("HIGH_RISK_LEAD_MUTATION", html)

    def test_integration_04_chief_sees_only_own_department_proposals_in_queue(self):
        """Integration 4: Chief sees only proposals belonging to their own department in Queue UI and API."""
        self.client.force_login(self.chief_sales)

        ui_resp = self.client.get(reverse("site:agent_runtime_actionproposal_queue"))
        ui_ids = {p.id for p in ui_resp.context["proposals"]}
        self.assertIn(str(self.proposal_sales_waiting.id), ui_ids)
        self.assertNotIn(str(self.proposal_support.id), ui_ids)

        api_resp = self.client.get(reverse("agent_runtime:governance_proposal_list"))
        api_ids = {p["id"] for p in api_resp.json()["data"]["proposals"]}
        self.assertEqual(len(api_ids), 3)
        self.assertNotIn(str(self.proposal_support.id), api_ids)

    def test_integration_05_admin_sees_all_departments(self):
        """Integration 5: Superuser Admin sees proposals across all departments in Queue UI and API."""
        self.client.force_login(self.admin_user)

        ui_resp = self.client.get(reverse("admin:agent_runtime_actionproposal_queue"))
        ui_ids = {p.id for p in ui_resp.context["proposals"]}
        self.assertEqual(len(ui_ids), 4)
        self.assertIn(str(self.proposal_sales_waiting.id), ui_ids)
        self.assertIn(str(self.proposal_support.id), ui_ids)

        api_resp = self.client.get(reverse("agent_runtime:governance_proposal_list"))
        self.assertEqual(api_resp.json()["data"]["total"], 4)

    # =========================================================================
    # 4. SECURITY TESTS (5 tests)
    # =========================================================================

    def test_security_01_cross_department_chief_detail_returns_403(self):
        """Security 1: Cross-department Chief access to proposal detail returns 403 (INVAR-P05-06 / PERM-02)."""
        self.client.force_login(self.chief_support)

        ui_url = reverse(
            "site:agent_runtime_actionproposal_detail",
            kwargs={"proposal_id": self.proposal_sales_waiting.id},
        )
        ui_resp = self.client.get(ui_url)
        self.assertEqual(ui_resp.status_code, 403)

        api_url = reverse(
            "agent_runtime:governance_proposal_detail",
            kwargs={"proposal_id": self.proposal_sales_waiting.id},
        )
        api_resp = self.client.get(api_url)
        self.assertEqual(api_resp.status_code, 403)
        self.assertEqual(api_resp.json()["error"]["code"], "FORBIDDEN")

    def test_security_02_unauthenticated_access_rejected(self):
        """Security 2: Unauthenticated requests to Queue and Detail are rejected (401 API, 302 Admin)."""
        self.client.logout()

        api_list = self.client.get(reverse("agent_runtime:governance_proposal_list"))
        self.assertEqual(api_list.status_code, 401)

        api_detail = self.client.get(
            reverse(
                "agent_runtime:governance_proposal_detail",
                kwargs={"proposal_id": self.proposal_sales_waiting.id},
            )
        )
        self.assertEqual(api_detail.status_code, 401)

        ui_queue = self.client.get(reverse("admin:agent_runtime_actionproposal_queue"))
        self.assertIn(ui_queue.status_code, (302, 403))

    def test_security_03_regular_non_chief_coworker_blocked(self):
        """Security 3: Regular co-worker without governance role is blocked with HTTP 403."""
        self.client.force_login(self.regular_coworker)

        ui_queue = self.client.get(reverse("site:agent_runtime_actionproposal_queue"))
        self.assertEqual(ui_queue.status_code, 403)

        api_list = self.client.get(reverse("agent_runtime:governance_proposal_list"))
        self.assertEqual(api_list.status_code, 403)

        api_detail = self.client.get(
            reverse(
                "agent_runtime:governance_proposal_detail",
                kwargs={"proposal_id": self.proposal_sales_waiting.id},
            )
        )
        self.assertEqual(api_detail.status_code, 403)

    def test_security_04_sensitive_fields_masked_for_non_admin(self):
        """Security 4: Sensitive fields and PII are masked as [REDACTED] for non-admin Chief in UI and API."""
        self.client.force_login(self.chief_sales)

        api_detail = self.client.get(
            reverse(
                "agent_runtime:governance_proposal_detail",
                kwargs={"proposal_id": self.proposal_sales_waiting.id},
            )
        )
        self.assertEqual(api_detail.status_code, 200)
        raw_json = api_detail.content.decode("utf-8")
        self.assertNotIn("sk-live-super-secret-999", raw_json)
        self.assertNotIn("new_contact@customer.vn", raw_json)
        self.assertNotIn("0987654321", raw_json)
        self.assertIn(REDACTED_LABEL, raw_json)

        ui_detail = self.client.get(
            reverse(
                "site:agent_runtime_actionproposal_detail",
                kwargs={"proposal_id": self.proposal_sales_waiting.id},
            )
        )
        html = ui_detail.content.decode("utf-8")
        self.assertNotIn("sk-live-super-secret-999", html)
        self.assertIn(REDACTED_LABEL, html)

    def test_security_05_client_authority_injection_rejected(self):
        """Security 5: Client authority injection in query params is rejected with HTTP 400 (INVAR-P05-02)."""
        self.client.force_login(self.chief_sales)

        for forbidden_param in ("actor_id", "department_id", "is_superuser", "risk_level"):
            api_resp = self.client.get(
                reverse("agent_runtime:governance_proposal_list"),
                {forbidden_param: "1"},
            )
            self.assertEqual(api_resp.status_code, 400)
            self.assertEqual(api_resp.json()["error"]["code"], "VALIDATION_ERROR")

            ui_resp = self.client.get(
                reverse("site:agent_runtime_actionproposal_queue"),
                {forbidden_param: "1"},
            )
            self.assertEqual(ui_resp.status_code, 400)

    # =========================================================================
    # 5. RECOVERY TESTS (3 tests)
    # =========================================================================

    @override_settings(FEATURE_FLAG_GOVERNANCE_COCKPIT=False)
    def test_recovery_01_kill_switch_hides_buttons_and_returns_503_sub_10ms(self):
        """Recovery 1: FEATURE_FLAG_GOVERNANCE_COCKPIT=False hides UI buttons & returns 503 on API in < 10ms."""
        self.client.force_login(self.chief_sales)

        # Measure API kill-switch latency (< 10ms)
        list_url = reverse("agent_runtime:governance_proposal_list")
        t0 = time.perf_counter()
        api_resp = self.client.get(list_url)
        elapsed_ms = (time.perf_counter() - t0) * 1000.0

        self.assertEqual(api_resp.status_code, 503)
        self.assertEqual(api_resp.json()["error"]["code"], "KILL_SWITCH_ACTIVE")
        self.assertLess(elapsed_ms, 10.0, f"Kill switch took {elapsed_ms:.2f}ms (expected < 10ms)")

        # UI detail view hides action forms and renders kill-switch alert banner
        detail_url = reverse(
            "site:agent_runtime_actionproposal_detail",
            kwargs={"proposal_id": self.proposal_sales_waiting.id},
        )
        ui_resp = self.client.get(detail_url)
        self.assertEqual(ui_resp.status_code, 200)
        html = ui_resp.content.decode("utf-8")
        self.assertIn('data-testid="kill-switch-banner"', html)
        self.assertNotIn('data-testid="approve-form"', html)
        self.assertNotIn('data-testid="reject-form"', html)

    def test_recovery_02_degraded_missing_target_crm_object_renders_gracefully(self):
        """Recovery 2: Missing/deleted target CRM object renders detail gracefully without 500 error."""
        # Delete the underlying Lead record so target_object_id points to a missing row
        self.lead.delete()

        self.client.force_login(self.chief_sales)
        detail_url = reverse(
            "site:agent_runtime_actionproposal_detail",
            kwargs={"proposal_id": self.proposal_sales_waiting.id},
        )
        ui_resp = self.client.get(detail_url)
        self.assertEqual(ui_resp.status_code, 200)
        self.assertTrue(ui_resp.context["diff"].is_new_record)

        api_url = reverse(
            "agent_runtime:governance_proposal_detail",
            kwargs={"proposal_id": self.proposal_sales_waiting.id},
        )
        api_resp = self.client.get(api_url)
        self.assertEqual(api_resp.status_code, 200)
        self.assertTrue(api_resp.json()["data"]["diff"]["is_new_record"])

    def test_recovery_03_deactivated_actor_history_preserved_in_queue_and_detail(self):
        """Recovery 3: Deactivating an actor (is_active=False) preserves audit history in queue & detail."""
        self.operator_sales.is_active = False
        self.operator_sales.save(update_fields=["is_active"])

        self.client.force_login(self.admin_user)
        detail_url = reverse(
            "admin:agent_runtime_actionproposal_detail",
            kwargs={"proposal_id": self.proposal_sales_blocked.id},
        )
        resp = self.client.get(detail_url)
        self.assertEqual(resp.status_code, 200)
        html = resp.content.decode("utf-8")
        self.assertIn("p05_qd_operator_sales", html)
        self.assertIn("p05_qd_chief_sales", html)

    # =========================================================================
    # 6. BROWSER / UI TESTS (2 tests)
    # =========================================================================

    def test_browser_01_queue_html_accessibility_and_touch_targets(self):
        """Browser/UI 1: Queue HTML includes aria-live='polite', >=44px touch targets, and tablist roles."""
        self.client.force_login(self.chief_sales)
        resp = self.client.get(reverse("site:agent_runtime_actionproposal_queue"))
        self.assertEqual(resp.status_code, 200)
        html = resp.content.decode("utf-8")

        self.assertIn('id="governance-queue-region" aria-live="polite"', html)
        self.assertIn("min-height: 44px;", html)
        self.assertIn("min-width: 44px;", html)
        self.assertIn('role="tablist"', html)
        self.assertIn('role="tab"', html)
        self.assertIn('data-tab="WAITING_HUMAN"', html)
        self.assertIn('data-tab="NEEDS_ATTENTION"', html)

    def test_browser_02_detail_html_responsive_diff_grid_and_timeline_structure(self):
        """Browser/UI 2: Detail HTML includes 2-column diff grid, responsive media query, and timeline."""
        self.client.force_login(self.chief_sales)
        resp = self.client.get(
            reverse(
                "site:agent_runtime_actionproposal_detail",
                kwargs={"proposal_id": self.proposal_sales_waiting.id},
            )
        )
        self.assertEqual(resp.status_code, 200)
        html = resp.content.decode("utf-8")

        self.assertIn("gov-diff-columns", html)
        self.assertIn("grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);", html)
        self.assertIn("@media (max-width: 767px)", html)
        self.assertIn('aria-labelledby="diff-section-heading"', html)
        self.assertIn('<ol class="gov-timeline-list" aria-label="Proposal lifecycle events">', html)
