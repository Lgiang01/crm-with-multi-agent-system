"""
WP6 — Phase 05 Test Matrix: Function 3 — Evidence-Based Reconciliation (26 Tests).
Covers:
- 5 Unit tests (ResolutionType validation, Evidence note >= 10 chars INVAR-P05-05, Eligibility state NEEDS_ATTENTION, PolicyDecision append-only immutability, OutboxEvent formatting)
- 3 Contract tests (Reconcile API response contract, Legacy Reconcile API backward-compatibility contract, Reconcile admin view redirect & message contract)
- 5 Integration tests (OVERRIDE_APPROVE executes domain service -> EXECUTED, OVERRIDE_REJECT -> REJECTED/CANCELLED zero mutation, FORCE_CANCEL cancels orphaned run, Admin reconcile view end-to-end, PolicyDecision ADMIN_OVERRIDE reason code)
- 6 Security tests (Non-admin Chief/Operator blocked 403, Unauthenticated 401, Short evidence note < 10 chars 400 INVAR-P05-05, Zero-Client Authority spoofing 400, Cross-department manager blocked 403, OVERRIDE_REJECT zero CRM mutation INVAR-P05-04)
- 5 Recovery tests (Concurrent reconciliation race condition select_for_update, Reconciling non-NEEDS_ATTENTION rejected 400, FORCE_CANCEL idempotency, Kill switch blocks reconciliation, Audit trail & previous PolicyDecision history preserved)
- 2 Browser/UI tests (Detail page renders Reconcile panel ONLY when in NEEDS_ATTENTION with no blind retry button INVAR-P05-05, Reconcile form enforces evidence_note minlength='10' and >= 44px button height)
"""

import hashlib
import json
import threading
import uuid
from typing import Dict, List

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.exceptions import PermissionDenied
from django.db import connection
from django.db.utils import OperationalError
from django.test import Client, TestCase, TransactionTestCase, override_settings
from django.urls import reverse

from agent_runtime.dispatcher import clear_domain_services, register_domain_service
from agent_runtime.models import (
    ActionProposal,
    AgentRelease,
    AgentRun,
    OutboxEvent,
    OutboxStatus,
    PolicyDecision,
    PolicyVerdict,
    ProposalStatus,
    RiskTier,
    RunStatus,
    ToolInvocation,
)
from agent_runtime.policy.actor_context import ActorContext
from agent_runtime.services.projection import GovernanceProjectionService
from agent_runtime.services.reconciliation import (
    InsufficientEvidenceError,
    InvalidStateError,
    ReconciliationPermissionError,
    ReconciliationService,
    ResolutionType,
)
from common.models import Department
from crm.models import Company, Contact, Deal, Lead, Request
from tasks.models import Task

User = get_user_model()


class ReconciliationMatrixTestCase(TestCase):
    """25 TestCase-based tests for Reconciliation (plus 1 TransactionTestCase below = 26)."""

    def setUp(self):
        clear_domain_services()
        self.client = Client()

        # Standard groups
        Group.objects.get_or_create(name="co-workers")
        self.chiefs_group, _ = Group.objects.get_or_create(name="chiefs")
        self.managers_group, _ = Group.objects.get_or_create(name="managers")
        self.operators_group, _ = Group.objects.get_or_create(name="operators")
        self.superoperators_group, _ = Group.objects.get_or_create(name="superoperators")

        # Two isolated departments
        self.dept_a = Department.objects.create(name="Recon Dept Alpha P05")
        self.dept_b = Department.objects.create(name="Recon Dept Beta P05")

        # Superuser Admin
        self.admin_user = User.objects.create_superuser(
            username="p05_rec_admin",
            password="testpassword123",
            email="p05_rec_admin@example.com",
        )

        # Chief in Dept B (cross-department relative to Dept A proposals)
        self.chief_dept_b = User.objects.create_user(
            username="p05_rec_chief_b",
            password="testpassword123",
            email="p05_rec_chief_b@example.com",
            is_staff=True,
        )
        self.chief_dept_b.groups.add(self.chiefs_group, self.dept_b)

        # Manager in Dept A
        self.manager_a = User.objects.create_user(
            username="p05_rec_manager_a",
            password="testpassword123",
            email="p05_rec_manager_a@example.com",
            is_staff=True,
        )
        self.manager_a.groups.add(self.managers_group, self.dept_a)

        # Manager in Dept B
        self.manager_b = User.objects.create_user(
            username="p05_rec_manager_b",
            password="testpassword123",
            email="p05_rec_manager_b@example.com",
            is_staff=True,
        )
        self.manager_b.groups.add(self.managers_group, self.dept_b)

        # Regular Operator in Dept A
        self.operator_a = User.objects.create_user(
            username="p05_rec_operator_a",
            password="testpassword123",
            email="p05_rec_operator_a@example.com",
            is_staff=True,
        )
        self.operator_a.groups.add(self.operators_group, self.dept_a)

        # Release
        self.release = AgentRelease.objects.create(
            name="Phase 05 Reconcile Release",
            version="v5.2.0",
            is_active=True,
            allowed_capabilities=["sales", "operations"],
        )

        # Run in Dept A stuck in NEEDS_ATTENTION
        self.run = AgentRun.objects.create(
            actor=self.operator_a,
            department=self.dept_a,
            release=self.release,
            idempotency_key_hash=hashlib.sha256(b"rec-run-a-01").hexdigest(),
            status=RunStatus.NEEDS_ATTENTION,
        )
        self.proposal = ActionProposal.objects.create(
            run=self.run,
            tool_call_id="call_rec_001",
            action_key="crm.convert_request",
            risk_tier=RiskTier.HIGH,
            status=ProposalStatus.PROPOSED,
            revision=1,
            sanitized_input={"request_id": 5001},
        )
        self.initial_decision = PolicyDecision.objects.create(
            run=self.run,
            proposal=self.proposal,
            verdict=PolicyVerdict.NEEDS_ATTENTION,
            reason_code="DISPATCHER_LEASE_EXPIRED",
            policy_version="1.0.0",
        )

        # Mock domain service
        self.domain_executions = 0

        def mock_convert(actor, payload):
            self.domain_executions += 1
            return {
                "success": True,
                "deal_id": 9101,
                "request_id": payload.get("request_id"),
            }

        register_domain_service("crm.convert_request", mock_convert)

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
    # 1. UNIT TESTS (5 tests)
    # =========================================================================

    def test_unit_01_resolution_type_validation(self):
        """Unit 1: ResolutionType validates OVERRIDE_APPROVE, OVERRIDE_REJECT, FORCE_CANCEL and rejects unknown."""
        self.assertEqual(ResolutionType.OVERRIDE_APPROVE, "OVERRIDE_APPROVE")
        self.assertEqual(ResolutionType.OVERRIDE_REJECT, "OVERRIDE_REJECT")
        self.assertEqual(ResolutionType.FORCE_CANCEL, "FORCE_CANCEL")

        with self.assertRaises(ValueError):
            ReconciliationService.reconcile(
                proposal_id=self.proposal.id,
                resolution="BLIND_RETRY",
                actor=self.admin_user,
                evidence_note="Valid evidence note for resolution check.",
            )

    def test_unit_02_evidence_note_length_validation(self):
        """Unit 2: Evidence note validation enforces >= 10 non-whitespace characters (INVAR-P05-05)."""
        for invalid_note in ("", "     ", "short", "123456789"):
            with self.assertRaises(InsufficientEvidenceError):
                ReconciliationService.override_reject(
                    proposal_id=self.proposal.id,
                    actor=self.admin_user,
                    evidence_note=invalid_note,
                )

        # Exactly 10 chars succeeds
        res = ReconciliationService.override_reject(
            proposal_id=self.proposal.id,
            actor=self.admin_user,
            evidence_note="1234567890",
        )
        self.assertTrue(res["success"])

    def test_unit_03_eligibility_state_check_needs_attention(self):
        """Unit 3: ReconciliationService requires proposal or run to be in NEEDS_ATTENTION state."""
        normal_run = AgentRun.objects.create(
            actor=self.operator_a,
            department=self.dept_a,
            release=self.release,
            idempotency_key_hash=hashlib.sha256(b"rec-normal-unit-03").hexdigest(),
            status=RunStatus.WAITING_HUMAN,
        )
        normal_prop = ActionProposal.objects.create(
            run=normal_run,
            tool_call_id="call_rec_normal_03",
            action_key="crm.reconcile_target",
            risk_tier=RiskTier.HIGH,
            status=ProposalStatus.PROPOSED,
            revision=1,
            sanitized_input={"request_id": 5003},
        )
        PolicyDecision.objects.create(
            run=normal_run,
            proposal=normal_prop,
            verdict=PolicyVerdict.REQUIRE_APPROVAL,
            reason_code="STANDARD_HITL",
            policy_version="1.0.0",
        )

        with self.assertRaises(InvalidStateError):
            ReconciliationService.override_approve(
                proposal_id=normal_prop.id,
                actor=self.admin_user,
                evidence_note="Attempting to reconcile normal waiting proposal.",
            )

    def test_unit_04_policy_decision_append_only_immutability_on_override(self):
        """Unit 4: PolicyDecision is strictly append-only; updating or deleting raises PermissionDenied."""
        res = ReconciliationService.override_reject(
            proposal_id=self.proposal.id,
            actor=self.admin_user,
            evidence_note="Verified downstream state before override reject.",
        )
        new_decision = PolicyDecision.objects.get(id=res["policy_decision_id"])

        new_decision.reason_code = "TAMPERED"
        with self.assertRaises(PermissionDenied):
            new_decision.save()

        with self.assertRaises(PermissionDenied):
            new_decision.delete()

    def test_unit_05_outbox_event_formatting_for_reconciliation(self):
        """Unit 5: Reconciliation emits OutboxEvent with event_type='governance.proposal_reconciled'."""
        note = "Verified CRM DB has no duplicate deal; safe to force cancel."
        res = ReconciliationService.force_cancel(
            proposal_id=self.proposal.id,
            actor=self.admin_user,
            evidence_note=note,
        )
        outbox = OutboxEvent.objects.get(event_id=res["outbox_event_id"])
        self.assertEqual(outbox.event_type, "governance.proposal_reconciled")
        self.assertEqual(outbox.status, OutboxStatus.PENDING)
        self.assertEqual(outbox.payload["proposal_id"], str(self.proposal.id))
        self.assertEqual(outbox.payload["run_id"], str(self.run.id))
        self.assertEqual(outbox.payload["resolution"], ResolutionType.FORCE_CANCEL)
        self.assertEqual(outbox.payload["evidence_note"], note)
        self.assertTrue(len(outbox.payload_hash) == 64)

    # =========================================================================
    # 2. CONTRACT TESTS (3 tests)
    # =========================================================================

    def test_contract_01_reconcile_api_response_contract(self):
        """Contract 1: POST /api/v1/governance/proposals/{id}/reconcile returns canonical response schema."""
        self.client.force_login(self.admin_user)
        url = reverse(
            "agent_runtime:governance_proposal_reconcile",
            kwargs={"proposal_id": self.proposal.id},
        )
        resp = self.client.post(
            url,
            data=json.dumps(
                {
                    "resolution": "OVERRIDE_REJECT",
                    "evidence_note": "Confirmed timeout occurred prior to ledger commit.",
                }
            ),
            content_type="application/json",
        )
        self.assertEqual(resp.status_code, 200)
        body = resp.json()
        self.assertTrue(body["success"])
        self.assertTrue(body["meta"]["audit_logged"])
        data = body["data"]
        for key in (
            "success",
            "proposal_id",
            "run_id",
            "status",
            "run_status",
            "resolution",
            "reconciled_by",
            "evidence_note",
            "policy_decision_id",
            "outbox_event_id",
        ):
            self.assertIn(key, data)

    def test_contract_02_legacy_reconcile_api_backward_compatibility_contract(self):
        """Contract 2: Legacy POST /api/v1/governance/{id}/reconcile preserves Phase 03/04 response contract."""
        self.client.force_login(self.admin_user)
        url = reverse(
            "agent_runtime:governance_reconcile",
            kwargs={"proposal_id": self.proposal.id},
        )
        resp = self.client.post(
            url,
            data=json.dumps(
                {
                    "resolution": "FORCE_CANCEL",
                    "evidence_note": "Legacy endpoint backward compatibility verification.",
                }
            ),
            content_type="application/json",
        )
        self.assertEqual(resp.status_code, 200)
        body = resp.json()
        self.assertTrue(body["success"])
        data = body["data"]
        for key in (
            "proposal_id",
            "resolution",
            "status",
            "run_status",
            "reconciled_by",
        ):
            self.assertIn(key, data)
        self.assertEqual(data["status"], ProposalStatus.CANCELLED)
        self.assertEqual(data["run_status"], RunStatus.CANCELLED)

    def test_contract_03_reconcile_admin_view_redirect_and_message_contract(self):
        """Contract 3: Admin reconcile_view redirects (302) to detail view on success."""
        self.client.force_login(self.admin_user)
        reconcile_url = reverse(
            "admin:agent_runtime_actionproposal_reconcile",
            kwargs={"proposal_id": self.proposal.id},
        )
        resp = self.client.post(
            reconcile_url,
            {
                "resolution": "OVERRIDE_REJECT",
                "evidence_note": "Admin UI reconciliation redirect contract test.",
            },
        )
        self.assertEqual(resp.status_code, 302)
        expected_detail = reverse(
            "admin:agent_runtime_actionproposal_detail",
            kwargs={"proposal_id": self.proposal.id},
        )
        self.assertIn(expected_detail, resp["Location"])

    # =========================================================================
    # 3. INTEGRATION TESTS (5 tests)
    # =========================================================================

    def test_integration_01_override_approve_executes_domain_service_and_transitions_to_executed(self):
        """Integration 1: OVERRIDE_APPROVE executes domain service via ledger and transitions to EXECUTED."""
        res = ReconciliationService.override_approve(
            proposal_id=self.proposal.id,
            actor=self.admin_user,
            evidence_note="Verified CRM request 5001 is still pending; safe to execute override.",
            execute=True,
        )
        self.assertTrue(res["success"])
        self.assertEqual(self.domain_executions, 1)

        self.proposal.refresh_from_db()
        self.run.refresh_from_db()
        self.assertEqual(self.proposal.status, ProposalStatus.EXECUTED)
        self.assertEqual(self.run.status, RunStatus.COMPLETED)
        self.assertEqual(ToolInvocation.objects.filter(proposal=self.proposal).count(), 1)

    def test_integration_02_override_reject_transitions_rejected_and_cancelled_zero_mutation(self):
        """Integration 2: OVERRIDE_REJECT transitions proposal to REJECTED & run to CANCELLED with 0 executions."""
        res = ReconciliationService.override_reject(
            proposal_id=self.proposal.id,
            actor=self.admin_user,
            evidence_note="Target request was manually converted by sales rep; rejecting proposal.",
        )
        self.assertTrue(res["success"])
        self.assertEqual(self.domain_executions, 0)

        self.proposal.refresh_from_db()
        self.run.refresh_from_db()
        self.assertEqual(self.proposal.status, ProposalStatus.REJECTED)
        self.assertEqual(self.run.status, RunStatus.CANCELLED)

    def test_integration_03_force_cancel_cancels_orphaned_run_and_preserves_audit(self):
        """Integration 3: FORCE_CANCEL cancels orphaned run and preserves all prior audit records."""
        res = ReconciliationService.force_cancel(
            proposal_id=self.proposal.id,
            actor=self.admin_user,
            evidence_note="Worker crashed mid-flight; cancelling orphaned run.",
        )
        self.assertTrue(res["success"])

        self.proposal.refresh_from_db()
        self.run.refresh_from_db()
        self.assertEqual(self.proposal.status, ProposalStatus.CANCELLED)
        self.assertEqual(self.run.status, RunStatus.CANCELLED)
        self.assertEqual(PolicyDecision.objects.filter(proposal=self.proposal).count(), 2)

    def test_integration_04_admin_reconcile_view_end_to_end(self):
        """Integration 4: End-to-end admin reconcile_view updates proposal and renders timeline on detail GET."""
        self.client.force_login(self.admin_user)
        reconcile_url = reverse(
            "admin:agent_runtime_actionproposal_reconcile",
            kwargs={"proposal_id": self.proposal.id},
        )
        note = "End-to-end reconciliation verified against PostgreSQL ledger."
        post_resp = self.client.post(
            reconcile_url,
            {"resolution": "FORCE_CANCEL", "evidence_note": note},
            follow=True,
        )
        self.assertEqual(post_resp.status_code, 200)
        html = post_resp.content.decode("utf-8")
        self.assertIn("RECONCILED", html)
        self.assertIn(note, html)

    def test_integration_05_policy_decision_created_with_admin_override_reason_code(self):
        """Integration 5: OVERRIDE_APPROVE creates PolicyDecision with reason_code='ADMIN_OVERRIDE'."""
        note = "Admin override approval after manual audit."
        res = ReconciliationService.override_approve(
            proposal_id=self.proposal.id,
            actor=self.admin_user,
            evidence_note=note,
            execute=False,
        )
        decision = PolicyDecision.objects.get(id=res["policy_decision_id"])
        self.assertEqual(decision.reason_code, "ADMIN_OVERRIDE")
        self.assertEqual(decision.verdict, PolicyVerdict.ALLOW_BOUNDED)
        self.assertEqual(decision.violation_details["evidence_note"], note)
        self.assertEqual(decision.violation_details["actor"], self.admin_user.username)

    # =========================================================================
    # 4. SECURITY TESTS (6 tests)
    # =========================================================================

    def test_security_01_non_admin_chief_cannot_override_approve_or_reject_403(self):
        """Security 1: Non-admin Chief (projection & cross-dept API) and Operator cannot OVERRIDE_APPROVE/REJECT (403)."""
        # 1. Projection denies can_reconcile to non-admin Chief
        chief_ctx = ActorContext.from_user(self.chief_dept_b)
        projected = GovernanceProjectionService.project_proposal(self.proposal, chief_ctx)
        self.assertFalse(projected.can_reconcile)

        # 2. Non-admin Chief outside scope blocked with 403 on OVERRIDE_APPROVE & OVERRIDE_REJECT
        self.client.force_login(self.chief_dept_b)
        reconcile_url = reverse(
            "agent_runtime:governance_proposal_reconcile",
            kwargs={"proposal_id": self.proposal.id},
        )
        for res_type in ("OVERRIDE_APPROVE", "OVERRIDE_REJECT"):
            resp = self.client.post(
                reconcile_url,
                data=json.dumps(
                    {
                        "resolution": res_type,
                        "evidence_note": "Unauthorized override attempt by non-admin chief.",
                    }
                ),
                content_type="application/json",
            )
            self.assertEqual(resp.status_code, 403)

        # 3. Non-admin Operator in same department blocked with 403 on OVERRIDE_APPROVE & OVERRIDE_REJECT
        self.client.force_login(self.operator_a)
        for res_type in ("OVERRIDE_APPROVE", "OVERRIDE_REJECT"):
            resp_op = self.client.post(
                reconcile_url,
                data=json.dumps(
                    {
                        "resolution": res_type,
                        "evidence_note": "Operator attempting admin override.",
                    }
                ),
                content_type="application/json",
            )
            self.assertEqual(resp_op.status_code, 403)

    def test_security_02_unauthenticated_request_returns_401(self):
        """Security 2: Unauthenticated POST to reconcile API endpoints returns HTTP 401."""
        self.client.logout()
        url_v5 = reverse(
            "agent_runtime:governance_proposal_reconcile",
            kwargs={"proposal_id": self.proposal.id},
        )
        url_legacy = reverse(
            "agent_runtime:governance_reconcile",
            kwargs={"proposal_id": self.proposal.id},
        )
        for url in (url_v5, url_legacy):
            resp = self.client.post(
                url,
                data=json.dumps(
                    {
                        "resolution": "FORCE_CANCEL",
                        "evidence_note": "Unauthenticated reconciliation attempt.",
                    }
                ),
                content_type="application/json",
            )
            self.assertEqual(resp.status_code, 401)

    def test_security_03_short_evidence_note_rejected_with_400(self):
        """Security 3: Evidence note < 10 chars is rejected with HTTP 400 (INVAR-P05-05)."""
        self.client.force_login(self.admin_user)
        api_url = reverse(
            "agent_runtime:governance_proposal_reconcile",
            kwargs={"proposal_id": self.proposal.id},
        )
        api_resp = self.client.post(
            api_url,
            data=json.dumps({"resolution": "OVERRIDE_REJECT", "evidence_note": "too short"}),
            content_type="application/json",
        )
        self.assertEqual(api_resp.status_code, 400)
        self.assertEqual(api_resp.json()["error"]["code"], "INSUFFICIENT_EVIDENCE")

        ui_url = reverse(
            "admin:agent_runtime_actionproposal_reconcile",
            kwargs={"proposal_id": self.proposal.id},
        )
        ui_resp = self.client.post(
            ui_url,
            {"resolution": "OVERRIDE_REJECT", "evidence_note": "short"},
        )
        self.assertEqual(ui_resp.status_code, 400)

    def test_security_04_zero_client_authority_spoofing_in_reconcile_body_rejected_400(self):
        """Security 4: Spoofing client authority keys in reconcile payload returns HTTP 400 (INVAR-P05-02)."""
        self.client.force_login(self.admin_user)
        api_url = reverse(
            "agent_runtime:governance_proposal_reconcile",
            kwargs={"proposal_id": self.proposal.id},
        )
        for spoof_key in ("actor", "is_superuser", "department_id", "roles"):
            resp = self.client.post(
                api_url,
                data=json.dumps(
                    {
                        "resolution": "OVERRIDE_REJECT",
                        "evidence_note": "Valid evidence note with spoofed field.",
                        spoof_key: "spoofed",
                    }
                ),
                content_type="application/json",
            )
            self.assertEqual(resp.status_code, 400)
            self.assertEqual(resp.json()["error"]["code"], "VALIDATION_ERROR")

    def test_security_05_cross_department_manager_blocked_from_reconciling(self):
        """Security 5: Manager from Dept B is blocked (403) from reconciling Dept A proposal (PERM-02)."""
        self.client.force_login(self.manager_b)
        api_url = reverse(
            "agent_runtime:governance_proposal_reconcile",
            kwargs={"proposal_id": self.proposal.id},
        )
        resp = self.client.post(
            api_url,
            data=json.dumps(
                {
                    "resolution": "OVERRIDE_REJECT",
                    "evidence_note": "Cross-department manager attempting reconciliation.",
                }
            ),
            content_type="application/json",
        )
        self.assertEqual(resp.status_code, 403)

        with self.assertRaises(ReconciliationPermissionError):
            ReconciliationService.override_reject(
                proposal_id=self.proposal.id,
                actor=self.manager_b,
                evidence_note="Cross-department manager service call.",
            )

    def test_security_06_override_reject_verified_zero_crm_mutation(self):
        """Security 6: OVERRIDE_REJECT guarantees zero CRM and Task table mutations (INVAR-P05-04)."""
        counts_before = self._snapshot_domain_counts()

        ReconciliationService.override_reject(
            proposal_id=self.proposal.id,
            actor=self.admin_user,
            evidence_note="Confirmed zero mutation requirement on OVERRIDE_REJECT.",
        )

        counts_after = self._snapshot_domain_counts()
        self.assertEqual(counts_before, counts_after)
        self.assertEqual(self.domain_executions, 0)

    # =========================================================================
    # 5. RECOVERY TESTS (4 in TestCase + 1 in TransactionTestCase = 5 tests)
    # =========================================================================

    def test_recovery_02_reconciling_proposal_not_in_needs_attention_rejected(self):
        """Recovery 2: Reconciling a proposal not in NEEDS_ATTENTION returns HTTP 400 INVALID_STATE."""
        normal_run = AgentRun.objects.create(
            actor=self.operator_a,
            department=self.dept_a,
            release=self.release,
            idempotency_key_hash=hashlib.sha256(b"rec-normal-rec-02").hexdigest(),
            status=RunStatus.WAITING_HUMAN,
        )
        normal_prop = ActionProposal.objects.create(
            run=normal_run,
            tool_call_id="call_rec_normal_rec02",
            action_key="crm.reconcile_target",
            risk_tier=RiskTier.HIGH,
            status=ProposalStatus.PROPOSED,
            revision=1,
            sanitized_input={"request_id": 5004},
        )
        PolicyDecision.objects.create(
            run=normal_run,
            proposal=normal_prop,
            verdict=PolicyVerdict.REQUIRE_APPROVAL,
            reason_code="STANDARD_HITL",
            policy_version="1.0.0",
        )

        self.client.force_login(self.admin_user)
        api_url = reverse(
            "agent_runtime:governance_proposal_reconcile",
            kwargs={"proposal_id": normal_prop.id},
        )
        resp = self.client.post(
            api_url,
            data=json.dumps(
                {
                    "resolution": "OVERRIDE_REJECT",
                    "evidence_note": "Trying to reconcile non-NEEDS_ATTENTION proposal.",
                }
            ),
            content_type="application/json",
        )
        self.assertEqual(resp.status_code, 400)
        self.assertEqual(resp.json()["error"]["code"], "INVALID_STATE")

    def test_recovery_03_force_cancel_idempotency_on_already_cancelled_run(self):
        """Recovery 3: FORCE_CANCEL on an already cancelled run/proposal is idempotent."""
        note = "Initial force cancellation of stuck run."
        first = ReconciliationService.force_cancel(
            proposal_id=self.proposal.id,
            actor=self.admin_user,
            evidence_note=note,
        )
        self.assertFalse(first["idempotent"])

        second = ReconciliationService.force_cancel(
            proposal_id=self.proposal.id,
            actor=self.admin_user,
            evidence_note="Repeated force cancellation call.",
        )
        self.assertTrue(second["idempotent"])
        self.assertEqual(second["status"], ProposalStatus.CANCELLED)
        self.assertEqual(
            OutboxEvent.objects.filter(
                event_type="governance.proposal_reconciled",
                payload__proposal_id=str(self.proposal.id),
            ).count(),
            1,
        )

    @override_settings(FEATURE_FLAG_GOVERNANCE_COCKPIT=False)
    def test_recovery_04_kill_switch_blocks_reconciliation_when_disabled(self):
        """Recovery 4: FEATURE_FLAG_GOVERNANCE_COCKPIT=False blocks API and Admin reconciliation (503)."""
        self.client.force_login(self.admin_user)

        api_url = reverse(
            "agent_runtime:governance_proposal_reconcile",
            kwargs={"proposal_id": self.proposal.id},
        )
        api_resp = self.client.post(
            api_url,
            data=json.dumps(
                {
                    "resolution": "FORCE_CANCEL",
                    "evidence_note": "Kill switch active test note.",
                }
            ),
            content_type="application/json",
        )
        self.assertEqual(api_resp.status_code, 503)
        self.assertEqual(api_resp.json()["error"]["code"], "KILL_SWITCH_ACTIVE")

        ui_url = reverse(
            "admin:agent_runtime_actionproposal_reconcile",
            kwargs={"proposal_id": self.proposal.id},
        )
        ui_resp = self.client.post(
            ui_url,
            {"resolution": "FORCE_CANCEL", "evidence_note": "Kill switch active test note."},
        )
        self.assertEqual(ui_resp.status_code, 503)

    def test_recovery_05_audit_trail_and_previous_policy_decision_history_preserved(self):
        """Recovery 5: Initial PolicyDecision and audit history remain intact after reconciliation."""
        ReconciliationService.override_reject(
            proposal_id=self.proposal.id,
            actor=self.admin_user,
            evidence_note="Preserving full historical policy decisions on override.",
        )

        decisions = list(
            PolicyDecision.objects.filter(proposal=self.proposal).order_by("decided_at")
        )
        self.assertEqual(len(decisions), 2)
        self.assertEqual(decisions[0].id, self.initial_decision.id)
        self.assertEqual(decisions[0].verdict, PolicyVerdict.NEEDS_ATTENTION)
        self.assertEqual(decisions[1].reason_code, "ADMIN_OVERRIDE")

    # =========================================================================
    # 6. BROWSER / UI TESTS (2 tests)
    # =========================================================================

    def test_browser_01_detail_page_renders_reconcile_panel_only_when_needs_attention(self):
        """Browser/UI 1: Detail page shows Reconcile panel ONLY on NEEDS_ATTENTION with zero blind retry button."""
        self.client.force_login(self.admin_user)
        detail_url = reverse(
            "admin:agent_runtime_actionproposal_detail",
            kwargs={"proposal_id": self.proposal.id},
        )

        # In NEEDS_ATTENTION -> reconcile-panel & reconcile-form present, approve-form absent
        resp_attn = self.client.get(detail_url)
        html_attn = resp_attn.content.decode("utf-8")
        self.assertIn('data-testid="reconcile-panel"', html_attn)
        self.assertIn('data-testid="reconcile-form"', html_attn)
        self.assertNotIn('data-testid="approve-form"', html_attn)
        self.assertIn("blind retry is strictly prohibited", html_attn)

        # When in normal WAITING_HUMAN -> reconcile-panel absent, approve-form present
        normal_run = AgentRun.objects.create(
            actor=self.operator_a,
            department=self.dept_a,
            release=self.release,
            idempotency_key_hash=hashlib.sha256(b"rec-normal-ui-01").hexdigest(),
            status=RunStatus.WAITING_HUMAN,
        )
        normal_prop = ActionProposal.objects.create(
            run=normal_run,
            tool_call_id="call_rec_normal_ui01",
            action_key="crm.reconcile_target",
            risk_tier=RiskTier.HIGH,
            status=ProposalStatus.PROPOSED,
            revision=1,
            sanitized_input={"request_id": 5005},
        )
        PolicyDecision.objects.create(
            run=normal_run,
            proposal=normal_prop,
            verdict=PolicyVerdict.REQUIRE_APPROVAL,
            reason_code="STANDARD_HITL",
            policy_version="1.0.0",
        )
        normal_detail_url = reverse(
            "admin:agent_runtime_actionproposal_detail",
            kwargs={"proposal_id": normal_prop.id},
        )

        resp_normal = self.client.get(normal_detail_url)
        html_normal = resp_normal.content.decode("utf-8")
        self.assertNotIn('data-testid="reconcile-panel"', html_normal)
        self.assertIn('data-testid="approve-form"', html_normal)

    def test_browser_02_reconcile_form_enforces_evidence_note_minlength_10_and_44px_button(self):
        """Browser/UI 2: Reconcile form enforces evidence_note minlength='10', required, and >=44px button."""
        self.client.force_login(self.admin_user)
        detail_url = reverse(
            "admin:agent_runtime_actionproposal_detail",
            kwargs={"proposal_id": self.proposal.id},
        )
        resp = self.client.get(detail_url)
        html = resp.content.decode("utf-8")

        self.assertIn('name="evidence_note"', html)
        self.assertIn('minlength="10"', html)
        self.assertIn("required", html)
        self.assertIn('data-testid="submit-reconcile-btn"', html)
        self.assertIn("min-height: 44px;", html)


class ReconciliationConcurrencyRecoveryTestCase(TransactionTestCase):
    """Recovery 1: Real PostgreSQL multithreaded row-lock test for concurrent reconciliation."""

    def setUp(self):
        clear_domain_services()
        Group.objects.get_or_create(name="co-workers")
        self.admin_user = User.objects.create_superuser(
            username="p05_rec_conc_admin",
            password="testpassword123",
            email="p05_rec_conc_admin@example.com",
        )
        self.release = AgentRelease.objects.create(
            name="Concurrent Reconcile Release",
            version=f"v5.2.1-{uuid.uuid4().hex[:6]}",
            is_active=True,
        )
        self.run = AgentRun.objects.create(
            actor=self.admin_user,
            release=self.release,
            idempotency_key_hash=hashlib.sha256(b"conc-rec-run-p05").hexdigest(),
            status=RunStatus.NEEDS_ATTENTION,
        )
        self.proposal = ActionProposal.objects.create(
            run=self.run,
            tool_call_id="call_conc_rec_p05",
            action_key="crm.convert_request",
            risk_tier=RiskTier.HIGH,
            status=ProposalStatus.PROPOSED,
            sanitized_input={"request_id": 7701},
        )

    def tearDown(self):
        clear_domain_services()

    def test_recovery_01_concurrent_reconciliation_race_condition_only_one_wins(self):
        """Recovery 1: Concurrent OVERRIDE_APPROVE vs OVERRIDE_REJECT allows exactly 1 winner."""
        if connection.vendor == "sqlite":
            self.skipTest("PostgreSQL required for concurrent row lock verification.")

        barrier = threading.Barrier(2)
        successes: List[dict] = []
        errors: List[Exception] = []
        lock = threading.Lock()

        def worker(res_type: str):
            connection.close()
            try:
                barrier.wait(timeout=5)
                res = ReconciliationService.reconcile(
                    proposal_id=self.proposal.id,
                    resolution=res_type,
                    actor=self.admin_user,
                    evidence_note="Concurrent reconciliation race test with valid note.",
                    execute=False,
                )
                with lock:
                    successes.append(res)
            except Exception as exc:
                with lock:
                    errors.append(exc)
            finally:
                connection.close()

        t1 = threading.Thread(target=worker, args=(ResolutionType.OVERRIDE_APPROVE,))
        t2 = threading.Thread(target=worker, args=(ResolutionType.OVERRIDE_REJECT,))
        t1.start()
        t2.start()
        t1.join(timeout=10)
        t2.join(timeout=10)

        self.assertEqual(len(successes), 1)
        self.assertEqual(len(errors), 1)
        self.assertIsInstance(errors[0], (InvalidStateError, OperationalError))
