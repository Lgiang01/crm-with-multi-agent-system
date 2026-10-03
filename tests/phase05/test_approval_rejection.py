"""
WP6 — Phase 05 Test Matrix: Function 2 — Human-in-the-Loop Approval & Rejection (31 Tests).
Covers:
- 6 Unit tests (Status eligibility, Rejection reason >= 10 chars, Optimistic revision check, Zombie claim > 300s, Idempotency replay, Exception hierarchy)
- 4 Contract tests (Approve API schema, Reject API schema, Sidecar resume DTO contract, OutboxEvent payload contract)
- 7 Integration tests (Full approve flow, Full reject flow, Admin approve view, Admin reject view, Modified payload approval, Same-dept Chief approval, Superuser cross-dept approval)
- 6 Security tests (Zero Domain DB Mutation INVAR-P05-04, Cross-dept Chief blocked 403 PERM-02, Zero-Client Authority 400 INVAR-P05-02, Inactive/revoked user blocked, Regular sales user blocked 403, Active claim blocks stealing 409)
- 5 Recovery tests (Concurrent double-click/multi-threaded approval INVAR-P05-01, Stale revision 409, Zombie claim > 300s reclaimed, Sidecar network failure non-blocking, Reject idempotency)
- 3 Browser/UI tests (Approve form CSRF + expected_revision, Reject form minlength='10', Terminal proposal hides forms)
"""

import hashlib
import json
import threading
import time
import uuid
from datetime import timedelta
from typing import Any, Dict, List
from unittest.mock import MagicMock, patch

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.db import connection
from django.test import Client, TestCase, TransactionTestCase
from django.urls import reverse
from django.utils import timezone
from pydantic import ValidationError

from agent_runtime.dispatcher import clear_domain_services, register_domain_service
from agent_runtime.dto.sidecar_dtos import AgentRunResumeRequestDTO
from agent_runtime.models import (
    ActionProposal,
    AgentRelease,
    AgentRun,
    LedgerStatus,
    OutboxEvent,
    OutboxStatus,
    ProposalStatus,
    RiskTier,
    RunStatus,
    ToolInvocation,
)
from agent_runtime.services import (
    AlreadyClaimed,
    ApprovalService,
    CrossDepartmentAccess,
    GovernanceError,
    InsufficientPermission,
    InvalidRejectionReason,
    ProposalNotClaimable,
    RejectionService,
    RevisionConflict,
)
from agent_runtime.sidecar_client.client import SidecarConnectionError
from common.models import Department
from crm.models import Company, Contact, Deal, Lead, Request
from tasks.models import Task

User = get_user_model()


class ApprovalAndRejectionTestCase(TestCase):
    """30 TestCase-based tests for HITL Approval & Rejection (plus 1 TransactionTestCase below = 31)."""

    def setUp(self):
        clear_domain_services()
        self.client = Client()

        # Groups
        self.coworkers_group, _ = Group.objects.get_or_create(name="co-workers")
        self.chiefs_group, _ = Group.objects.get_or_create(name="chiefs")
        self.managers_group, _ = Group.objects.get_or_create(name="managers")
        self.operators_group, _ = Group.objects.get_or_create(name="operators")
        self.superoperators_group, _ = Group.objects.get_or_create(name="superoperators")

        # Departments
        self.dept_sales = Department.objects.create(name="Sales Dept AR P05")
        self.dept_support = Department.objects.create(name="Support Dept AR P05")

        # Superuser
        self.admin_user = User.objects.create_superuser(
            username="p05_ar_admin",
            password="testpassword123",
            email="p05_ar_admin@example.com",
        )

        # Two Chiefs in Sales
        self.chief_sales = User.objects.create_user(
            username="p05_ar_chief_sales_1",
            password="testpassword123",
            email="p05_ar_chief_sales_1@example.com",
            is_staff=True,
        )
        self.chief_sales.groups.add(self.chiefs_group, self.dept_sales)

        self.chief_sales_2 = User.objects.create_user(
            username="p05_ar_chief_sales_2",
            password="testpassword123",
            email="p05_ar_chief_sales_2@example.com",
            is_staff=True,
        )
        self.chief_sales_2.groups.add(self.chiefs_group, self.dept_sales)

        # Chief in Support
        self.chief_support = User.objects.create_user(
            username="p05_ar_chief_support",
            password="testpassword123",
            email="p05_ar_chief_support@example.com",
            is_staff=True,
        )
        self.chief_support.groups.add(self.chiefs_group, self.dept_support)

        # Regular Sales Operator
        self.operator_sales = User.objects.create_user(
            username="p05_ar_operator_sales",
            password="testpassword123",
            email="p05_ar_operator_sales@example.com",
            is_staff=True,
        )
        self.operator_sales.groups.add(self.operators_group, self.dept_sales)

        # Active Release
        self.release = AgentRelease.objects.create(
            name="Phase 05 Approval Release",
            version="v5.1.0",
            is_active=True,
            allowed_capabilities=["sales", "operations"],
        )

        # Sales Run & Proposal
        self.run = AgentRun.objects.create(
            actor=self.operator_sales,
            department=self.dept_sales,
            release=self.release,
            idempotency_key_hash=hashlib.sha256(b"ar-run-sales-01").hexdigest(),
            status=RunStatus.WAITING_HUMAN,
        )
        self.proposal = ActionProposal.objects.create(
            run=self.run,
            tool_call_id="call_ar_001",
            action_key="crm.approve_deal_action",
            risk_tier=RiskTier.HIGH,
            status=ProposalStatus.PROPOSED,
            revision=1,
            sanitized_input={"deal_id": 7001, "amount": 120000},
        )

        # Support Run & Proposal
        self.run_support = AgentRun.objects.create(
            actor=self.chief_support,
            department=self.dept_support,
            release=self.release,
            idempotency_key_hash=hashlib.sha256(b"ar-run-support-01").hexdigest(),
            status=RunStatus.WAITING_HUMAN,
        )
        self.proposal_support = ActionProposal.objects.create(
            run=self.run_support,
            tool_call_id="call_ar_support_001",
            action_key="crm.approve_deal_action",
            risk_tier=RiskTier.HIGH,
            status=ProposalStatus.PROPOSED,
            revision=1,
            sanitized_input={"deal_id": 8001, "amount": 95000},
        )

        # Register mock domain service
        self.domain_call_count = 0
        self.last_domain_payload = None

        def mock_deal_service(actor, payload):
            self.domain_call_count += 1
            self.last_domain_payload = dict(payload)
            return {
                "success": True,
                "deal_id": payload.get("deal_id"),
                "amount": payload.get("amount"),
                "call_number": self.domain_call_count,
            }

        register_domain_service("crm.approve_deal_action", mock_deal_service)

        self.mock_sidecar = MagicMock()
        self.approval_service = ApprovalService(sidecar_client=self.mock_sidecar)
        self.rejection_service = RejectionService(sidecar_client=self.mock_sidecar)

    def tearDown(self):
        clear_domain_services()

    def _snapshot_domain_counts(self) -> Dict[str, int]:
        return {
            "crm_lead": Lead.objects.count(),
            "crm_contact": Contact.objects.count(),
            "crm_company": Company.objects.count(),
            "crm_deal": Deal.objects.count(),
            "crm_request": Request.objects.count(),
            "tasks_task": Task.objects.count(),
        }

    # =========================================================================
    # 1. UNIT TESTS (6 tests)
    # =========================================================================

    def test_unit_01_approval_status_eligibility_check(self):
        """Unit 1: ApprovalService rejects non-claimable terminal statuses with ProposalNotClaimable."""
        for bad_status in (
            ProposalStatus.REJECTED,
            ProposalStatus.CANCELLED,
            ProposalStatus.EXPIRED,
        ):
            self.proposal.status = bad_status
            self.proposal.save(update_fields=["status"])
            with self.assertRaises(ProposalNotClaimable):
                self.approval_service.approve(
                    proposal_id=self.proposal.id,
                    actor=self.admin_user,
                )

    def test_unit_02_rejection_reason_min_length_validation(self):
        """Unit 2: RejectionService enforces rejection_reason >= 10 non-whitespace characters."""
        for short_reason in ("", "   ", "too short", "123456789"):
            with self.assertRaises(InvalidRejectionReason):
                self.rejection_service.reject(
                    proposal_id=self.proposal.id,
                    actor=self.admin_user,
                    rejection_reason=short_reason,
                )

        # Exactly 10 characters succeeds
        res = self.rejection_service.reject(
            proposal_id=self.proposal.id,
            actor=self.admin_user,
            rejection_reason="1234567890",
        )
        self.assertEqual(res["status"], ProposalStatus.REJECTED)

    def test_unit_03_optimistic_locking_revision_check(self):
        """Unit 3: Optimistic locking raises RevisionConflict when expected_revision != proposal.revision."""
        self.proposal.revision = 4
        self.proposal.save(update_fields=["revision"])

        with self.assertRaises(RevisionConflict) as approve_ctx:
            self.approval_service.approve(
                proposal_id=self.proposal.id,
                actor=self.admin_user,
                expected_revision=1,
            )
        self.assertEqual(approve_ctx.exception.expected_revision, 1)
        self.assertEqual(approve_ctx.exception.current_revision, 4)

        with self.assertRaises(RevisionConflict) as reject_ctx:
            self.rejection_service.reject(
                proposal_id=self.proposal.id,
                actor=self.admin_user,
                rejection_reason="Valid rejection reason over 10 chars",
                expected_revision=2,
            )
        self.assertEqual(reject_ctx.exception.expected_revision, 2)
        self.assertEqual(reject_ctx.exception.current_revision, 4)

    def test_unit_04_zombie_claim_expiration_calculation(self):
        """Unit 4: Claim <= 300s raises AlreadyClaimed; claim > 300s is treated as expired zombie claim."""
        now = timezone.now()
        # Active claim at 120s (< 300s) -> raises AlreadyClaimed
        self.proposal.claimed_by = self.chief_sales
        self.proposal.claimed_at = now - timedelta(seconds=120)
        self.proposal.save(update_fields=["claimed_by", "claimed_at"])

        with self.assertRaises(AlreadyClaimed):
            self.approval_service.approve(
                proposal_id=self.proposal.id,
                actor=self.chief_sales_2,
            )

        # Zombie claim at 305s (> 300s) -> reclaim succeeds
        self.proposal.claimed_at = now - timedelta(seconds=305)
        self.proposal.save(update_fields=["claimed_at"])

        res = self.approval_service.approve(
            proposal_id=self.proposal.id,
            actor=self.chief_sales_2,
        )
        self.assertTrue(res["success"])

    def test_unit_05_idempotency_replay_detection(self):
        """Unit 5: Repeated approval with same idempotency_key returns cached result without re-execution."""
        r1 = self.approval_service.approve(
            proposal_id=self.proposal.id,
            actor=self.chief_sales,
            idempotency_key="unit-idem-key-01",
        )
        self.assertFalse(r1["meta"]["replayed"])
        self.assertEqual(self.domain_call_count, 1)

        r2 = self.approval_service.approve(
            proposal_id=self.proposal.id,
            actor=self.chief_sales,
            idempotency_key="unit-idem-key-01",
        )
        self.assertTrue(r2["meta"]["replayed"])
        self.assertEqual(self.domain_call_count, 1)
        self.assertEqual(r1["invocation_id"], r2["invocation_id"])

    def test_unit_06_exception_hierarchy_mapping(self):
        """Unit 6: All governance approval/rejection exceptions inherit from GovernanceError."""
        for exc_cls in (
            ProposalNotClaimable,
            RevisionConflict,
            AlreadyClaimed,
            InsufficientPermission,
            CrossDepartmentAccess,
            InvalidRejectionReason,
        ):
            self.assertTrue(issubclass(exc_cls, GovernanceError))
        self.assertTrue(issubclass(CrossDepartmentAccess, InsufficientPermission))

    # =========================================================================
    # 2. CONTRACT TESTS (4 tests)
    # =========================================================================

    @patch("agent_runtime.services.approval.SidecarClient.resume_run")
    def test_contract_01_approve_api_request_response_schema(self, mock_resume):
        """Contract 1: Approve API returns canonical envelope with ledger execution metadata."""
        self.client.force_login(self.chief_sales)
        url = reverse(
            "agent_runtime:governance_proposal_approve",
            kwargs={"proposal_id": self.proposal.id},
        )
        resp = self.client.post(
            url,
            data=json.dumps({"expected_revision": 1, "idempotency_key": "contract-app-01"}),
            content_type="application/json",
        )
        self.assertEqual(resp.status_code, 200)
        body = resp.json()
        self.assertTrue(body["success"])
        data = body["data"]
        for key in (
            "proposal_id",
            "run_id",
            "status",
            "invocation_id",
            "outbox_event_id",
            "result_payload",
            "meta",
        ):
            self.assertIn(key, data)
        self.assertEqual(data["proposal_id"], str(self.proposal.id))
        self.assertEqual(data["status"], LedgerStatus.COMPLETED)

    @patch("agent_runtime.services.rejection.SidecarClient.resume_run")
    def test_contract_02_reject_api_request_response_schema(self, mock_resume):
        """Contract 2: Reject API returns canonical envelope with rejection audit metadata."""
        self.client.force_login(self.chief_sales)
        url = reverse(
            "agent_runtime:governance_proposal_reject",
            kwargs={"proposal_id": self.proposal.id},
        )
        reason = "Customer requested cancellation of deal proposal."
        resp = self.client.post(
            url,
            data=json.dumps({"rejection_reason": reason, "expected_revision": 1}),
            content_type="application/json",
        )
        self.assertEqual(resp.status_code, 200)
        body = resp.json()
        self.assertTrue(body["success"])
        data = body["data"]
        for key in (
            "status",
            "success",
            "proposal_id",
            "run_id",
            "rejected_by",
            "rejection_reason",
            "outbox_event_id",
            "revision",
            "meta",
        ):
            self.assertIn(key, data)
        self.assertEqual(data["status"], ProposalStatus.REJECTED)
        self.assertEqual(data["rejection_reason"], reason)

    def test_contract_03_sidecar_resume_payload_contract(self):
        """Contract 3: AgentRunResumeRequestDTO enforces strict schema and forbids extra fields."""
        valid_approve = AgentRunResumeRequestDTO(
            run_id=self.run.id,
            proposal_id=self.proposal.id,
            tool_call_id="call_ar_001",
            decision="APPROVED",
            ledger_status="COMPLETED",
            result_payload={"deal_id": 7001},
        )
        self.assertEqual(valid_approve.decision, "APPROVED")

        valid_reject = AgentRunResumeRequestDTO(
            run_id=self.run.id,
            proposal_id=self.proposal.id,
            tool_call_id="call_ar_001",
            decision="REJECTED",
            rejection_reason="Rejected by Chief with valid reason.",
        )
        self.assertEqual(valid_reject.decision, "REJECTED")

        # Extra fields or invalid decision fail closed
        with self.assertRaises(ValidationError):
            AgentRunResumeRequestDTO(
                run_id=self.run.id,
                proposal_id=self.proposal.id,
                tool_call_id="call_ar_001",
                decision="APPROVED",
                extra_forbidden_field="not_allowed",
            )

    def test_contract_04_outbox_event_payload_contract_on_approve_and_reject(self):
        """Contract 4: OutboxEvents emitted on approve and reject satisfy schema & hash contracts."""
        # 1. Approve proposal -> proposal.executed
        res_app = self.approval_service.approve(
            proposal_id=self.proposal.id,
            actor=self.chief_sales,
        )
        outbox_app = OutboxEvent.objects.get(event_id=res_app["outbox_event_id"])
        self.assertEqual(outbox_app.event_type, "proposal.executed")
        self.assertEqual(outbox_app.status, OutboxStatus.PENDING)
        self.assertEqual(outbox_app.payload["proposal_id"], str(self.proposal.id))
        self.assertTrue(len(outbox_app.payload_hash) == 64)

        # 2. Reject support proposal -> governance.proposal_rejected
        res_rej = self.rejection_service.reject(
            proposal_id=self.proposal_support.id,
            actor=self.chief_support,
            rejection_reason="Support ticket does not qualify for conversion.",
        )
        outbox_rej = OutboxEvent.objects.get(event_id=res_rej["outbox_event_id"])
        self.assertEqual(outbox_rej.event_type, "governance.proposal_rejected")
        self.assertEqual(outbox_rej.schema_version, "1.0.0")
        self.assertEqual(outbox_rej.producer, "django_control_plane")
        self.assertEqual(outbox_rej.redaction_class, "STRICT_PII")
        self.assertEqual(outbox_rej.payload["decision"], "REJECTED")

    # =========================================================================
    # 3. INTEGRATION TESTS (7 tests)
    # =========================================================================

    def test_integration_01_full_approve_flow_end_to_end(self):
        """Integration 1: Full approve flow locks DB, executes ledger, creates Outbox, and resumes sidecar."""
        res = self.approval_service.approve(
            proposal_id=self.proposal.id,
            actor=self.chief_sales,
            expected_revision=1,
        )
        self.assertTrue(res["success"])

        self.proposal.refresh_from_db()
        self.run.refresh_from_db()
        self.assertEqual(self.proposal.status, ProposalStatus.EXECUTED)
        self.assertEqual(self.proposal.approved_by, self.chief_sales)
        self.assertEqual(self.run.status, RunStatus.COMPLETED)

        inv = ToolInvocation.objects.filter(proposal=self.proposal).first()
        self.assertIsNotNone(inv)
        self.assertEqual(inv.status, LedgerStatus.COMPLETED)

        self.mock_sidecar.resume_run.assert_called_once()
        resume_dto = self.mock_sidecar.resume_run.call_args.kwargs["resume_payload"]
        self.assertEqual(resume_dto.decision, "APPROVED")

    def test_integration_02_full_reject_flow_end_to_end(self):
        """Integration 2: Full reject flow marks REJECTED, cancels run, creates Outbox, and resumes sidecar."""
        reason = "Pricing discount exceeds quarterly department ceiling."
        res = self.rejection_service.reject(
            proposal_id=self.proposal.id,
            actor=self.chief_sales,
            rejection_reason=reason,
            expected_revision=1,
        )
        self.assertTrue(res["success"])

        self.proposal.refresh_from_db()
        self.run.refresh_from_db()
        self.assertEqual(self.proposal.status, ProposalStatus.REJECTED)
        self.assertEqual(self.proposal.rejected_by, self.chief_sales)
        self.assertEqual(self.run.status, RunStatus.CANCELLED)
        self.assertEqual(self.domain_call_count, 0)

        self.mock_sidecar.resume_run.assert_called_once()
        resume_dto = self.mock_sidecar.resume_run.call_args.kwargs["resume_payload"]
        self.assertEqual(resume_dto.decision, "REJECTED")
        self.assertEqual(resume_dto.rejection_reason, reason)

    @patch("agent_runtime.services.approval.SidecarClient.resume_run")
    def test_integration_03_admin_approve_via_admin_governance_view(self, mock_resume):
        """Integration 3: Admin approve_view executes proposal and redirects to detail view."""
        self.client.force_login(self.chief_sales)
        approve_url = reverse(
            "site:agent_runtime_actionproposal_approve",
            kwargs={"proposal_id": self.proposal.id},
        )
        resp = self.client.post(approve_url, {"expected_revision": "1"})
        self.assertEqual(resp.status_code, 302)

        self.proposal.refresh_from_db()
        self.assertEqual(self.proposal.status, ProposalStatus.EXECUTED)
        self.assertEqual(self.domain_call_count, 1)

    @patch("agent_runtime.services.rejection.SidecarClient.resume_run")
    def test_integration_04_admin_reject_via_admin_governance_view(self, mock_resume):
        """Integration 4: Admin reject_view rejects proposal with zero domain mutation and redirects."""
        self.client.force_login(self.chief_sales)
        reject_url = reverse(
            "site:agent_runtime_actionproposal_reject",
            kwargs={"proposal_id": self.proposal.id},
        )
        resp = self.client.post(
            reject_url,
            {
                "rejection_reason": "Rejected via Admin Governance Cockpit UI.",
                "expected_revision": "1",
            },
        )
        self.assertEqual(resp.status_code, 302)

        self.proposal.refresh_from_db()
        self.run.refresh_from_db()
        self.assertEqual(self.proposal.status, ProposalStatus.REJECTED)
        self.assertEqual(self.run.status, RunStatus.CANCELLED)
        self.assertEqual(self.domain_call_count, 0)

    def test_integration_05_modified_payload_approval(self):
        """Integration 5: Modified sanitized_input payload is passed accurately to domain service."""
        modified_input = {"deal_id": 7001, "amount": 99500, "tier": "ENTERPRISE_CUSTOM"}
        self.proposal.sanitized_input = modified_input
        self.proposal.save(update_fields=["sanitized_input"])

        res = self.approval_service.approve(
            proposal_id=self.proposal.id,
            actor=self.chief_sales,
        )
        self.assertTrue(res["success"])
        self.assertEqual(self.last_domain_payload, modified_input)

    def test_integration_06_same_department_chief_approval(self):
        """Integration 6: Chief in Sales can approve Sales proposal."""
        res = self.approval_service.approve(
            proposal_id=self.proposal.id,
            actor=self.chief_sales,
            expected_revision=1,
        )
        self.assertTrue(res["success"])
        self.proposal.refresh_from_db()
        self.assertEqual(self.proposal.approved_by, self.chief_sales)

    def test_integration_07_superuser_cross_department_approval(self):
        """Integration 7: Superuser can approve proposals across both Sales and Support departments."""
        res_sales = self.approval_service.approve(
            proposal_id=self.proposal.id,
            actor=self.admin_user,
        )
        res_support = self.approval_service.approve(
            proposal_id=self.proposal_support.id,
            actor=self.admin_user,
        )
        self.assertTrue(res_sales["success"])
        self.assertTrue(res_support["success"])
        self.assertEqual(self.domain_call_count, 2)

    # =========================================================================
    # 4. SECURITY TESTS (6 tests)
    # =========================================================================

    def test_security_01_zero_domain_db_mutation_on_reject(self):
        """Security 1: INVAR-P05-04 — Reject leaves crm_lead, crm_contact, crm_company, crm_deal, crm_request, tasks_task unchanged."""
        counts_before = self._snapshot_domain_counts()

        res = self.rejection_service.reject(
            proposal_id=self.proposal.id,
            actor=self.chief_sales,
            rejection_reason="Strict compliance check failed — must not mutate CRM tables.",
            expected_revision=1,
        )
        self.assertEqual(res["status"], ProposalStatus.REJECTED)

        counts_after = self._snapshot_domain_counts()
        self.assertEqual(counts_before, counts_after)
        self.assertEqual(self.domain_call_count, 0)

    def test_security_02_cross_department_chief_approve_reject_blocked(self):
        """Security 2: Cross-department Chief approve and reject are blocked with HTTP 403 (PERM-02)."""
        self.client.force_login(self.chief_sales)

        # Chief in Sales attempting to approve/reject Support proposal -> 403
        approve_url = reverse(
            "agent_runtime:governance_proposal_approve",
            kwargs={"proposal_id": self.proposal_support.id},
        )
        r_app = self.client.post(
            approve_url,
            data=json.dumps({"expected_revision": 1}),
            content_type="application/json",
        )
        self.assertEqual(r_app.status_code, 403)

        reject_url = reverse(
            "agent_runtime:governance_proposal_reject",
            kwargs={"proposal_id": self.proposal_support.id},
        )
        r_rej = self.client.post(
            reject_url,
            data=json.dumps(
                {
                    "rejection_reason": "Attempting cross-department rejection.",
                    "expected_revision": 1,
                }
            ),
            content_type="application/json",
        )
        self.assertEqual(r_rej.status_code, 403)

    def test_security_03_zero_client_authority_body_spoofing_rejected(self):
        """Security 3: Spoofing actor_id, department, is_superuser, or risk_tier in body returns 400 (INVAR-P05-02)."""
        self.client.force_login(self.chief_sales)
        approve_url = reverse(
            "agent_runtime:governance_proposal_approve",
            kwargs={"proposal_id": self.proposal.id},
        )
        reject_url = reverse(
            "agent_runtime:governance_proposal_reject",
            kwargs={"proposal_id": self.proposal.id},
        )

        for spoof_key, spoof_val in (
            ("actor_id", 1),
            ("department", "Sales"),
            ("is_superuser", True),
            ("risk_tier", "LOW"),
        ):
            r_app = self.client.post(
                approve_url,
                data=json.dumps({"expected_revision": 1, spoof_key: spoof_val}),
                content_type="application/json",
            )
            self.assertEqual(r_app.status_code, 400)
            self.assertEqual(r_app.json()["error"]["code"], "VALIDATION_ERROR")

            r_rej = self.client.post(
                reject_url,
                data=json.dumps(
                    {
                        "rejection_reason": "Valid rejection reason text.",
                        "expected_revision": 1,
                        spoof_key: spoof_val,
                    }
                ),
                content_type="application/json",
            )
            self.assertEqual(r_rej.status_code, 400)

    def test_security_04_inactive_or_revoked_user_blocked(self):
        """Security 4: User with revoked Chief role or inactive account is blocked from approving/rejecting."""
        # 1. Revoke 'chiefs' group from chief_sales_2 -> 403 Forbidden
        self.chief_sales_2.groups.remove(self.chiefs_group)
        self.client.force_login(self.chief_sales_2)

        approve_url = reverse(
            "agent_runtime:governance_proposal_approve",
            kwargs={"proposal_id": self.proposal.id},
        )
        r_revoked = self.client.post(
            approve_url,
            data=json.dumps({"expected_revision": 1}),
            content_type="application/json",
        )
        self.assertEqual(r_revoked.status_code, 403)

        # 2. Deactivate user account -> login rejected & request returns 401
        self.chief_sales_2.is_active = False
        self.chief_sales_2.save(update_fields=["is_active"])
        self.client.logout()
        logged_in = self.client.login(username="p05_ar_chief_sales_2", password="testpassword123")
        self.assertFalse(logged_in)

        r_inactive = self.client.post(
            approve_url,
            data=json.dumps({"expected_revision": 1}),
            content_type="application/json",
        )
        self.assertEqual(r_inactive.status_code, 401)

    def test_security_05_regular_sales_user_blocked_403(self):
        """Security 5: Regular sales operator without Chief/Admin role is blocked with HTTP 403."""
        self.client.force_login(self.operator_sales)
        approve_url = reverse(
            "agent_runtime:governance_proposal_approve",
            kwargs={"proposal_id": self.proposal.id},
        )
        reject_url = reverse(
            "agent_runtime:governance_proposal_reject",
            kwargs={"proposal_id": self.proposal.id},
        )

        r_app = self.client.post(
            approve_url,
            data=json.dumps({"expected_revision": 1}),
            content_type="application/json",
        )
        self.assertEqual(r_app.status_code, 403)

        r_rej = self.client.post(
            reject_url,
            data=json.dumps(
                {
                    "rejection_reason": "Operator attempting unauthorized reject.",
                    "expected_revision": 1,
                }
            ),
            content_type="application/json",
        )
        self.assertEqual(r_rej.status_code, 403)

    def test_security_06_active_claim_by_another_user_blocks_stealing_409(self):
        """Security 6: Active claim (< 300s) by another Chief blocks stealing with HTTP 409 ALREADY_CLAIMED."""
        self.proposal.claimed_by = self.chief_sales
        self.proposal.claimed_at = timezone.now() - timedelta(seconds=45)
        self.proposal.save(update_fields=["claimed_by", "claimed_at"])

        self.client.force_login(self.chief_sales_2)
        approve_url = reverse(
            "agent_runtime:governance_proposal_approve",
            kwargs={"proposal_id": self.proposal.id},
        )
        resp = self.client.post(
            approve_url,
            data=json.dumps({"expected_revision": 1}),
            content_type="application/json",
        )
        self.assertEqual(resp.status_code, 409)
        self.assertEqual(resp.json()["error"]["code"], "ALREADY_CLAIMED")

    # =========================================================================
    # 5. RECOVERY TESTS (4 in TestCase + 1 in TransactionTestCase = 5 tests)
    # =========================================================================

    def test_recovery_02_stale_revision_conflict_returns_409(self):
        """Recovery 2: Stale expected_revision returns HTTP 409 REVISION_CONFLICT on approve and reject."""
        self.proposal.revision = 5
        self.proposal.save(update_fields=["revision"])

        self.client.force_login(self.chief_sales)
        approve_url = reverse(
            "agent_runtime:governance_proposal_approve",
            kwargs={"proposal_id": self.proposal.id},
        )
        r_app = self.client.post(
            approve_url,
            data=json.dumps({"expected_revision": 1}),
            content_type="application/json",
        )
        self.assertEqual(r_app.status_code, 409)
        self.assertEqual(r_app.json()["error"]["code"], "REVISION_CONFLICT")

        reject_url = reverse(
            "agent_runtime:governance_proposal_reject",
            kwargs={"proposal_id": self.proposal.id},
        )
        r_rej = self.client.post(
            reject_url,
            data=json.dumps(
                {
                    "rejection_reason": "Stale revision rejection check.",
                    "expected_revision": 1,
                }
            ),
            content_type="application/json",
        )
        self.assertEqual(r_rej.status_code, 409)
        self.assertEqual(r_rej.json()["error"]["code"], "REVISION_CONFLICT")

    def test_recovery_03_zombie_claim_reclaimed_by_another_chief(self):
        """Recovery 3: Zombie claim (> 300s) is safely reclaimed and executed by another Chief in same dept."""
        self.proposal.claimed_by = self.chief_sales
        self.proposal.claimed_at = timezone.now() - timedelta(seconds=420)
        self.proposal.save(update_fields=["claimed_by", "claimed_at"])

        res = self.approval_service.approve(
            proposal_id=self.proposal.id,
            actor=self.chief_sales_2,
            expected_revision=1,
        )
        self.assertTrue(res["success"])
        self.proposal.refresh_from_db()
        self.assertEqual(self.proposal.claimed_by, self.chief_sales_2)
        self.assertEqual(self.proposal.approved_by, self.chief_sales_2)
        self.assertEqual(self.proposal.status, ProposalStatus.EXECUTED)

    def test_recovery_04_sidecar_resume_network_failure_non_blocking(self):
        """Recovery 4: Sidecar resume network failure does not roll back committed ledger & outbox state."""
        failing_sidecar = MagicMock()
        failing_sidecar.resume_run.side_effect = SidecarConnectionError("Sidecar unreachable")
        service = ApprovalService(sidecar_client=failing_sidecar)

        res = service.approve(
            proposal_id=self.proposal.id,
            actor=self.chief_sales,
            expected_revision=1,
        )
        self.assertTrue(res["success"])

        self.proposal.refresh_from_db()
        self.assertEqual(self.proposal.status, ProposalStatus.EXECUTED)
        self.assertEqual(ToolInvocation.objects.filter(proposal=self.proposal).count(), 1)
        self.assertEqual(
            OutboxEvent.objects.filter(
                event_type="proposal.executed",
                payload__proposal_id=str(self.proposal.id),
            ).count(),
            1,
        )

    def test_recovery_05_reject_idempotency_when_already_rejected(self):
        """Recovery 5: Rejecting an already REJECTED proposal returns cached result without duplicate Outbox."""
        reason = "Initial rejection reason for idempotency verification."
        first = self.rejection_service.reject(
            proposal_id=self.proposal.id,
            actor=self.chief_sales,
            rejection_reason=reason,
        )
        self.assertFalse(first["meta"]["replayed"])

        second = self.rejection_service.reject(
            proposal_id=self.proposal.id,
            actor=self.chief_sales,
            rejection_reason="Second duplicate rejection call.",
        )
        self.assertTrue(second["meta"]["replayed"])
        self.assertTrue(second["meta"]["cached"])
        self.assertEqual(second["status"], ProposalStatus.REJECTED)
        self.assertEqual(
            OutboxEvent.objects.filter(
                event_type="governance.proposal_rejected",
                payload__proposal_id=str(self.proposal.id),
            ).count(),
            1,
        )

    # =========================================================================
    # 6. BROWSER / UI TESTS (3 tests)
    # =========================================================================

    def test_browser_01_detail_page_approve_form_csrf_and_expected_revision(self):
        """Browser/UI 1: Detail page approve form includes CSRF token and expected_revision hidden input."""
        self.client.force_login(self.chief_sales)
        resp = self.client.get(
            reverse(
                "site:agent_runtime_actionproposal_detail",
                kwargs={"proposal_id": self.proposal.id},
            )
        )
        self.assertEqual(resp.status_code, 200)
        html = resp.content.decode("utf-8")

        self.assertIn('data-testid="approve-form"', html)
        self.assertIn('name="csrfmiddlewaretoken"', html)
        self.assertIn('<input type="hidden" name="expected_revision" value="1">', html)
        self.assertIn('data-testid="submit-approve-btn"', html)

    def test_browser_02_reject_form_enforces_minlength_10_on_reason(self):
        """Browser/UI 2: Detail page reject form enforces minlength='10' and required on rejection_reason."""
        self.client.force_login(self.chief_sales)
        resp = self.client.get(
            reverse(
                "site:agent_runtime_actionproposal_detail",
                kwargs={"proposal_id": self.proposal.id},
            )
        )
        self.assertEqual(resp.status_code, 200)
        html = resp.content.decode("utf-8")

        self.assertIn('data-testid="reject-form"', html)
        self.assertIn('name="rejection_reason"', html)
        self.assertIn('minlength="10"', html)
        self.assertIn('data-testid="submit-reject-btn"', html)

    def test_browser_03_terminal_proposal_hides_approve_reject_forms(self):
        """Browser/UI 3: Terminal proposals (EXECUTED / REJECTED) hide approve and reject forms."""
        self.client.force_login(self.chief_sales)
        detail_url = reverse(
            "site:agent_runtime_actionproposal_detail",
            kwargs={"proposal_id": self.proposal.id},
        )

        for terminal_status in (ProposalStatus.EXECUTED, ProposalStatus.REJECTED):
            self.proposal.status = terminal_status
            self.proposal.save(update_fields=["status"])

            resp = self.client.get(detail_url)
            self.assertEqual(resp.status_code, 200)
            html = resp.content.decode("utf-8")
            self.assertNotIn('data-testid="approve-form"', html)
            self.assertNotIn('data-testid="reject-form"', html)
            self.assertIn('data-testid="resolved-status-banner"', html)


class ConcurrentApprovalRecoveryTestCase(TransactionTestCase):
    """Recovery 1: Real PostgreSQL multithreaded row-lock test for INVAR-P05-01."""

    def setUp(self):
        clear_domain_services()
        Group.objects.get_or_create(name="co-workers")
        self.chiefs_group, _ = Group.objects.get_or_create(name="chiefs")
        self.dept = Department.objects.create(name="Concurrent Sales P05")

        self.chief_1 = User.objects.create_user(
            username="p05_conc_chief_1",
            password="testpassword123",
            email="p05_conc_chief_1@example.com",
        )
        self.chief_1.groups.add(self.chiefs_group, self.dept)

        self.chief_2 = User.objects.create_user(
            username="p05_conc_chief_2",
            password="testpassword123",
            email="p05_conc_chief_2@example.com",
        )
        self.chief_2.groups.add(self.chiefs_group, self.dept)

        self.release = AgentRelease.objects.create(
            name="Concurrent Approval Release",
            version=f"v5.1.1-{uuid.uuid4().hex[:6]}",
            is_active=True,
            allowed_capabilities=["operations", "sales"],
        )
        self.run = AgentRun.objects.create(
            actor=self.chief_1,
            department=self.dept,
            release=self.release,
            idempotency_key_hash=hashlib.sha256(b"conc-ar-run-p05").hexdigest(),
            status=RunStatus.WAITING_HUMAN,
        )
        self.proposal = ActionProposal.objects.create(
            run=self.run,
            tool_call_id="call_conc_ar_p05",
            action_key="crm.concurrent_approve_action",
            risk_tier=RiskTier.HIGH,
            status=ProposalStatus.PROPOSED,
            revision=1,
            sanitized_input={"deal_id": 9901},
        )

    def tearDown(self):
        clear_domain_services()

    def test_recovery_01_concurrent_multithreaded_approval_only_one_wins(self):
        """Recovery 1: Concurrent approval threads serialize via select_for_update; only 1 executes."""
        execution_count = 0
        exec_lock = threading.Lock()

        def slow_domain_service(actor, payload):
            nonlocal execution_count
            with exec_lock:
                execution_count += 1
            time.sleep(0.04)
            return {"success": True, "deal_id": payload.get("deal_id")}

        register_domain_service("crm.concurrent_approve_action", slow_domain_service)

        barrier = threading.Barrier(2)
        results: List[Dict[str, Any]] = []
        errors: List[Exception] = []
        res_lock = threading.Lock()
        chiefs = [self.chief_1, self.chief_2]

        def worker(idx: int):
            connection.close()
            try:
                barrier.wait(timeout=5)
                svc = ApprovalService(sidecar_client=MagicMock())
                res = svc.approve(
                    proposal_id=self.proposal.id,
                    actor=chiefs[idx],
                    expected_revision=1,
                    idempotency_key=f"conc-key-{idx}",
                )
                with res_lock:
                    results.append(res)
            except Exception as exc:
                with res_lock:
                    errors.append(exc)
            finally:
                connection.close()

        threads = [threading.Thread(target=worker, args=(i,)) for i in range(2)]
        for t in threads:
            t.start()
        for t in threads:
            t.join(timeout=10)

        self.assertEqual(execution_count, 1)
        self.assertEqual(len(results) + len(errors), 2)
        fresh = [r for r in results if not r.get("meta", {}).get("replayed", False)]
        self.assertEqual(len(fresh), 1)
        self.assertEqual(
            ToolInvocation.objects.filter(
                proposal=self.proposal, status=LedgerStatus.COMPLETED
            ).count(),
            1,
        )
