"""
WP6 — Phase 05 E2E, Kill Switch Latency (<10ms), Audit Retention & HITL Loop Closure Suite.
Covers:
- Kill switch latency benchmark (< 10ms) across all Governance Cockpit endpoints
- Audit retention & legal hold invariant (deactivating users or toggling kill switch preserves 100% of AgentRun, ActionProposal, PolicyDecision, ToolInvocation, OutboxEvent records)
- Full End-to-End HITL Loop Closure: Ingress -> Proposal Ingest (WAITING_HUMAN) -> Queue Projection -> Detail Diff -> Approve -> Execution Ledger -> Outbox -> Sidecar Graph Resume -> COMPLETED
- Full End-to-End HITL Reject Closure: Proposal Ingest -> Reject -> Zero CRM Mutation -> Outbox -> Sidecar Graph Resume -> CANCELLED
"""

import hashlib
import json
import time
import uuid

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from langgraph.checkpoint.memory import MemorySaver

from agent_runtime.dispatcher import clear_domain_services, register_domain_service
from agent_runtime.kill_switch import (
    KillSwitchActiveError,
    check_governance_cockpit_enabled,
    is_governance_cockpit_enabled,
)
from agent_runtime.models import (
    ActionProposal,
    AgentRelease,
    AgentRun,
    LedgerStatus,
    OutboxEvent,
    PolicyDecision,
    PolicyVerdict,
    ProposalStatus,
    RiskTier,
    RunStatus,
    ToolInvocation,
)
from agent_runtime.policy import ActionDefinition, static_action_registry
from agent_runtime.services.approval import ApprovalService
from agent_runtime.services.proposal_ingest import ProposalIngestService
from agent_runtime.services.rejection import RejectionService
from common.models import Department
from crm.models import Company, Contact, Deal, Lead, Request
from sidecar.graph.builder import build_reasoning_graph
from sidecar.providers.mock import MockLLMProvider
from tasks.models import Task

User = get_user_model()


class Phase05ReleaseGateE2ETestCase(TestCase):
    """End-to-End HITL Lifecycle, Kill-Switch Sub-10ms Benchmark & Audit Retention Suite."""

    def setUp(self):
        clear_domain_services()
        self.client = Client()

        Group.objects.get_or_create(name="co-workers")
        self.chiefs_group, _ = Group.objects.get_or_create(name="chiefs")
        self.operators_group, _ = Group.objects.get_or_create(name="operators")
        self.superoperators_group, _ = Group.objects.get_or_create(name="superoperators")

        self.dept_sales = Department.objects.create(name="E2E Sales Dept P05")

        self.admin_user = User.objects.create_superuser(
            username="p05_e2e_admin",
            password="testpassword123",
            email="p05_e2e_admin@example.com",
        )
        self.chief_sales = User.objects.create_user(
            username="p05_e2e_chief_sales",
            password="testpassword123",
            email="p05_e2e_chief_sales@example.com",
            is_staff=True,
        )
        self.chief_sales.groups.add(self.chiefs_group, self.dept_sales)

        self.operator_sales = User.objects.create_user(
            username="p05_e2e_operator_sales",
            password="testpassword123",
            email="p05_e2e_operator_sales@example.com",
            is_staff=True,
        )
        self.operator_sales.groups.add(self.operators_group, self.dept_sales)

        self.release = AgentRelease.objects.create(
            name="Phase 05 E2E Release",
            version="v5.9.0",
            is_active=True,
            allowed_capabilities=["sales", "operations"],
        )

        self.run = AgentRun.objects.create(
            actor=self.operator_sales,
            department=self.dept_sales,
            release=self.release,
            idempotency_key_hash=hashlib.sha256(b"e2e-run-01").hexdigest(),
            status=RunStatus.WAITING_HUMAN,
        )
        self.proposal = ActionProposal.objects.create(
            run=self.run,
            tool_call_id="call_e2e_01",
            action_key="crm.e2e_convert_lead",
            risk_tier=RiskTier.HIGH,
            status=ProposalStatus.PROPOSED,
            revision=1,
            sanitized_input={"lead_name": "MegaCorp VN", "deal_value": 500000},
        )
        PolicyDecision.objects.create(
            run=self.run,
            proposal=self.proposal,
            verdict=PolicyVerdict.REQUIRE_APPROVAL,
            reason_code="HIGH_VALUE_CONVERSION",
            policy_version="1.0.0",
        )

        self.executed_payloads = []

        def e2e_domain_service(actor, payload):
            self.executed_payloads.append(payload)
            return {"converted": True, "deal_id": 10501, "lead_name": payload.get("lead_name", "Outreach Lead")}

        register_domain_service("crm.e2e_convert_lead", e2e_domain_service)
        register_domain_service("crm.create_lead", e2e_domain_service)
        static_action_registry["crm.create_lead"] = ActionDefinition(
            action_key="crm.create_lead",
            risk_tier=RiskTier.HIGH,
            target_model_name=None,
            required_permissions=(),
            requires_evidence=False,
            description="Create lead from sales outreach",
        )

    def tearDown(self):
        clear_domain_services()
        static_action_registry.pop("crm.create_lead", None)

    @override_settings(FEATURE_FLAG_GOVERNANCE_COCKPIT=False)
    def test_e2e_01_kill_switch_latency_benchmark_sub_10ms(self):
        """E2E 1: FEATURE_FLAG_GOVERNANCE_COCKPIT=False responds with 503 KILL_SWITCH_ACTIVE in < 10ms."""
        self.assertFalse(is_governance_cockpit_enabled())
        with self.assertRaises(KillSwitchActiveError):
            check_governance_cockpit_enabled()

        self.client.force_login(self.admin_user)
        endpoints = [
            ("GET", reverse("agent_runtime:governance_proposal_list")),
            (
                "GET",
                reverse(
                    "agent_runtime:governance_proposal_detail",
                    kwargs={"proposal_id": self.proposal.id},
                ),
            ),
            (
                "POST",
                reverse(
                    "agent_runtime:governance_proposal_approve",
                    kwargs={"proposal_id": self.proposal.id},
                ),
            ),
            (
                "POST",
                reverse(
                    "agent_runtime:governance_proposal_reject",
                    kwargs={"proposal_id": self.proposal.id},
                ),
            ),
            (
                "POST",
                reverse(
                    "agent_runtime:governance_proposal_reconcile",
                    kwargs={"proposal_id": self.proposal.id},
                ),
            ),
        ]

        # Warm up URL resolver and Django test client session middleware
        for method, url in endpoints:
            if method == "GET":
                self.client.get(url)
            else:
                self.client.post(url, data="{}", content_type="application/json")

        for method, url in endpoints:
            samples = []
            resp = None
            for _ in range(3):
                t0 = time.perf_counter()
                if method == "GET":
                    resp = self.client.get(url)
                else:
                    resp = self.client.post(url, data="{}", content_type="application/json")
                samples.append((time.perf_counter() - t0) * 1000.0)
            elapsed_ms = min(samples)

            self.assertEqual(resp.status_code, 503)
            self.assertEqual(resp.json()["error"]["code"], "KILL_SWITCH_ACTIVE")
            self.assertLess(
                elapsed_ms,
                10.0,
                f"Kill switch on {method} {url} took {elapsed_ms:.2f}ms (exceeds 10ms SLA)",
            )

    def test_e2e_02_audit_retention_on_user_deactivation_and_kill_switch_toggle(self):
        """E2E 2: Disabling users or toggling kill switch preserves 100% of control-plane & ledger records."""
        # Execute approval first so all 5 tables have linked audit records
        svc = ApprovalService(sidecar_client=None)
        svc.approve(proposal_id=self.proposal.id, actor=self.chief_sales, expected_revision=1)

        counts_before = {
            "runs": AgentRun.objects.count(),
            "proposals": ActionProposal.objects.count(),
            "decisions": PolicyDecision.objects.count(),
            "invocations": ToolInvocation.objects.count(),
            "outbox": OutboxEvent.objects.count(),
        }
        self.assertGreaterEqual(counts_before["invocations"], 1)
        self.assertGreaterEqual(counts_before["outbox"], 1)

        # Deactivate both operator and approving chief
        self.operator_sales.is_active = False
        self.operator_sales.save(update_fields=["is_active"])
        self.chief_sales.is_active = False
        self.chief_sales.save(update_fields=["is_active"])

        # Toggle kill switches off and back on
        with override_settings(FEATURE_FLAG_GOVERNANCE_COCKPIT=False, CONTROL_PLANE_ENABLED=False):
            counts_during_kill_switch = {
                "runs": AgentRun.objects.count(),
                "proposals": ActionProposal.objects.count(),
                "decisions": PolicyDecision.objects.count(),
                "invocations": ToolInvocation.objects.count(),
                "outbox": OutboxEvent.objects.count(),
            }
            self.assertEqual(counts_before, counts_during_kill_switch)

        # Verify historical actor references remain intact
        self.proposal.refresh_from_db()
        self.assertEqual(self.proposal.approved_by.username, "p05_e2e_chief_sales")
        self.assertEqual(self.proposal.run.actor.username, "p05_e2e_operator_sales")

    def test_e2e_03_full_hitl_loop_closure_approve_to_completed(self):
        """E2E 3: Full HITL lifecycle from Sidecar WAITING_HUMAN -> Queue -> Approve -> Ledger -> Sidecar Resume -> COMPLETED."""
        checkpointer = MemorySaver()
        provider = MockLLMProvider(default_text="Proposing high-risk lead conversion.", simulated_tokens=64)
        graph = build_reasoning_graph(provider=provider, checkpointer=checkpointer)

        run_uuid = uuid.uuid4()
        config = {"configurable": {"thread_id": str(run_uuid)}}

        # Step 1: Sidecar SALES_OUTREACH graph enters WAITING_HUMAN state with a proposal
        initial_state = {
            "run_id": str(run_uuid),
            "agent_type": "SALES_OUTREACH",
            "prompt": "Convert lead MegaCorp VN into enterprise deal",
            "context": {"lead_name": "MegaCorp VN"},
            "budget_max_steps": 10,
            "budget_tool_limit": 5,
            "budget_token_ceiling": 15000,
            "current_step": 0,
            "tools_invoked_count": 0,
            "total_tokens_used": 0,
            "proposals": [],
            "steps_history": [],
        }
        state_after_init = graph.invoke(initial_state, config=config)
        self.assertEqual(state_after_init["execution_state"], "WAITING_HUMAN")
        proposal_uuid = uuid.UUID(state_after_init["proposals"][0]["proposal_id"])

        # Step 2: Django Control Plane ingests proposal from sidecar response
        django_run = AgentRun.objects.create(
            id=run_uuid,
            actor=self.operator_sales,
            department=self.dept_sales,
            release=self.release,
            idempotency_key_hash=hashlib.sha256(str(run_uuid).encode()).hexdigest(),
            status=RunStatus.RECEIVED,
        )
        ingest_res = ProposalIngestService.ingest_response(
            run_id=django_run.id,
            response_dto={
                "run_id": str(run_uuid),
                "execution_state": state_after_init["execution_state"],
                "output_text": state_after_init.get("output_text") or "Awaiting human approval",
                "proposals": state_after_init["proposals"],
                "steps": [],
                "total_tokens_used": state_after_init.get("total_tokens_used", 64),
            },
        )
        self.assertEqual(ingest_res["proposals_ingested"], 1)
        django_proposal = ActionProposal.objects.get(id=proposal_uuid)
        django_run.refresh_from_db()
        self.assertEqual(django_run.status, RunStatus.WAITING_HUMAN)

        # Step 3: Chief views Queue & approves proposal, bridging resume back to Sidecar graph
        class InProcessSidecarBridge:
            def resume_run(self_bridge, run_id, resume_payload):
                return graph.invoke(
                    {
                        "decision": resume_payload.decision,
                        "proposal_id": str(resume_payload.proposal_id),
                        "tool_call_id": resume_payload.tool_call_id,
                        "ledger_status": resume_payload.ledger_status,
                        "result_payload": resume_payload.result_payload,
                        "rejection_reason": resume_payload.rejection_reason,
                    },
                    config={"configurable": {"thread_id": str(run_id)}},
                )

        approval_svc = ApprovalService(sidecar_client=InProcessSidecarBridge())
        result = approval_svc.approve(
            proposal_id=django_proposal.id,
            actor=self.chief_sales,
            expected_revision=django_proposal.revision,
        )
        self.assertTrue(result["success"])

        # Step 4: Verify Control Plane, Ledger, Outbox, and Sidecar Checkpointer all reached COMPLETED
        django_proposal.refresh_from_db()
        django_run.refresh_from_db()
        self.assertEqual(django_proposal.status, ProposalStatus.EXECUTED)
        self.assertEqual(django_run.status, RunStatus.COMPLETED)
        self.assertEqual(
            ToolInvocation.objects.filter(
                proposal=django_proposal, status=LedgerStatus.COMPLETED
            ).count(),
            1,
        )

        final_snapshot = graph.get_state(config)
        self.assertEqual(final_snapshot.values["execution_state"], "COMPLETED")
        self.assertEqual(final_snapshot.values["tool_result"]["deal_id"], 10501)

    def test_e2e_04_full_hitl_loop_closure_reject_to_cancelled_zero_mutation(self):
        """E2E 4: Full HITL rejection closes loop in Sidecar as CANCELLED with zero CRM mutations."""
        checkpointer = MemorySaver()
        provider = MockLLMProvider(default_text="Proposing high-risk lead conversion.", simulated_tokens=64)
        graph = build_reasoning_graph(provider=provider, checkpointer=checkpointer)

        run_uuid = self.run.id
        config = {"configurable": {"thread_id": str(run_uuid)}}
        state_after_init = graph.invoke(
            {
                "run_id": str(run_uuid),
                "agent_type": "SALES_OUTREACH",
                "prompt": "Convert unverified lead",
                "context": {"lead_name": "Suspect Corp"},
                "budget_max_steps": 10,
                "budget_tool_limit": 5,
                "budget_token_ceiling": 15000,
                "current_step": 0,
                "tools_invoked_count": 0,
                "total_tokens_used": 0,
                "proposals": [],
                "steps_history": [],
            },
            config=config,
        )
        self.assertEqual(state_after_init["execution_state"], "WAITING_HUMAN")

        class InProcessSidecarBridge:
            def resume_run(self_bridge, run_id, resume_payload):
                return graph.invoke(
                    {
                        "decision": resume_payload.decision,
                        "proposal_id": str(resume_payload.proposal_id),
                        "tool_call_id": resume_payload.tool_call_id,
                        "rejection_reason": resume_payload.rejection_reason,
                    },
                    config={"configurable": {"thread_id": str(run_id)}},
                )

        crm_counts_before = (
            Lead.objects.count(),
            Contact.objects.count(),
            Company.objects.count(),
            Deal.objects.count(),
            Request.objects.count(),
            Task.objects.count(),
        )

        rejection_svc = RejectionService(sidecar_client=InProcessSidecarBridge())
        reason = "Rejected by Chief: customer failed KYC verification."
        res = rejection_svc.reject(
            proposal_id=self.proposal.id,
            actor=self.chief_sales,
            rejection_reason=reason,
            expected_revision=1,
        )
        self.assertEqual(res["status"], ProposalStatus.REJECTED)

        crm_counts_after = (
            Lead.objects.count(),
            Contact.objects.count(),
            Company.objects.count(),
            Deal.objects.count(),
            Request.objects.count(),
            Task.objects.count(),
        )
        self.assertEqual(crm_counts_before, crm_counts_after)
        self.assertEqual(len(self.executed_payloads), 0)

        final_snapshot = graph.get_state(config)
        self.assertEqual(final_snapshot.values["execution_state"], "CANCELLED")
        self.assertEqual(final_snapshot.values["output_text"], reason)
