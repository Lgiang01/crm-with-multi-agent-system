"""
Phase 05 Baseline Snapshot: Control Plane FSM, Ingestion Service, and Policy Evaluator.
Captures verbatim Phase 04 contracts before Phase 05 Human-in-the-Loop (HITL) extensions.

Every test captures:
1. INPUT (DTO payloads, actor context, proposal parameters)
2. OUTPUT (Service return dicts, PolicyDecision verdicts, exception details)
3. DB STATE (AgentRun FSM state, ActionProposal rows, PolicyDecision audit records, Outbox events)
"""

import hashlib
import uuid
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType
from django.test import TestCase

from agent_runtime.dto.sidecar_dtos import (
    ActionProposalDTO,
    AgentRunResponseDTO,
    ExecutionState,
    StepExecutionDTO,
)
from agent_runtime.models import (
    ActionProposal,
    AgentRelease,
    AgentRun,
    OutboxEvent,
    PolicyDecision,
    PolicyVerdict,
    ProposalStatus,
    RiskTier,
    RunStatus,
)
from agent_runtime.policy import (
    STATIC_DENY_MUTATIONS,
    ActorContext,
    PolicyEvaluator,
    is_static_denied,
)
from agent_runtime.services import (
    AgentRunNotFoundError,
    ProposalIngestService,
)
from common.models import Department
from crm.models import Request
from crm.services.dto import get_revision

User = get_user_model()


class TestPhase04ControlPlaneBaseline(TestCase):
    """
    Baseline snapshot of Phase 04 Django Control Plane FSM and ProposalIngestService.
    Captures INPUT, OUTPUT, and DB STATE for all lifecycle state transitions.
    """

    def setUp(self):
        Group.objects.get_or_create(name='co-workers')
        self.operators_group, _ = Group.objects.get_or_create(name='operators')
        self.dept = Department.objects.create(name='Phase 04 Control Dept')

        self.actor = User.objects.create_user(
            username='p04_cp_user',
            password='testpassword123',
            email='p04_cp@example.com'
        )
        self.actor.groups.add(self.operators_group, self.dept)

        self.release = AgentRelease.objects.create(
            name='Phase 04 Baseline Agent',
            version='v1.0.0',
            is_active=True,
            allowed_capabilities=['knowledge', 'operations', 'sales'],
        )

        self.raw_idempotency_key = f"key-p04-baseline-{uuid.uuid4()}"
        self.run = AgentRun.objects.create(
            actor=self.actor,
            department=self.dept,
            idempotency_key_hash=hashlib.sha256(self.raw_idempotency_key.encode()).hexdigest(),
            status=RunStatus.RECEIVED,
            release=self.release,
        )

    def test_agent_run_initial_received_state(self):
        """Capture initial INPUT and DB STATE of newly created AgentRun."""
        # INPUT
        expected_actor_id = self.actor.id
        expected_dept_id = self.dept.id
        expected_release_id = self.release.id
        expected_hash = hashlib.sha256(self.raw_idempotency_key.encode()).hexdigest()

        # DB STATE
        run = AgentRun.objects.get(id=self.run.id)
        self.assertEqual(run.status, RunStatus.RECEIVED)
        self.assertEqual(run.actor_id, expected_actor_id)
        self.assertEqual(run.department_id, expected_dept_id)
        self.assertEqual(run.release_id, expected_release_id)
        self.assertEqual(run.idempotency_key_hash, expected_hash)
        self.assertEqual(run.tokens_used, 0)
        self.assertEqual(run.error_message, '')

    def test_ingest_completed_transitions_run_to_proposed(self):
        """
        Capture INPUT + OUTPUT + DB STATE when sidecar returns COMPLETED execution.
        FSM: RECEIVED -> PROPOSED
        """
        prop_id = uuid.uuid4()
        # 1. INPUT
        input_dto = AgentRunResponseDTO(
            run_id=self.run.id,
            execution_state=ExecutionState.COMPLETED,
            output_text="Analyzed customer request and proposed task.",
            proposals=[
                ActionProposalDTO(
                    proposal_id=prop_id,
                    action_key="tasks.create_task",
                    sanitized_payload={"title": "Follow up with client", "due_days": 2},
                    evidence_ids=["evidence-doc-01"],
                    estimated_risk="LOW",
                )
            ],
            steps=[
                StepExecutionDTO(
                    step_index=0,
                    node_name="route",
                    tokens_consumed=20,
                    duration_ms=5.0,
                ),
                StepExecutionDTO(
                    step_index=1,
                    node_name="operations_agent",
                    tokens_consumed=80,
                    duration_ms=120.0,
                ),
            ],
            total_tokens_used=100,
        )

        # 2. OUTPUT
        output = ProposalIngestService.ingest_response(self.run.id, input_dto)

        self.assertEqual(output["run_id"], str(self.run.id))
        self.assertEqual(output["status"], RunStatus.PROPOSED)
        self.assertEqual(output["proposals_ingested"], 1)
        self.assertEqual(len(output["verdicts"]), 1)
        self.assertEqual(output["verdicts"][0]["proposal_id"], str(prop_id))
        self.assertEqual(output["verdicts"][0]["action_key"], "tasks.create_task")

        # 3. DB STATE
        self.run.refresh_from_db()
        self.assertEqual(self.run.status, RunStatus.PROPOSED)
        self.assertEqual(self.run.tokens_used, 100)
        self.assertEqual(self.run.error_message, '')

        # ActionProposal DB STATE
        proposal = ActionProposal.objects.get(id=prop_id)
        self.assertEqual(proposal.run_id, self.run.id)
        self.assertEqual(proposal.action_key, "tasks.create_task")
        self.assertEqual(proposal.risk_tier, RiskTier.LOW)
        self.assertEqual(proposal.status, ProposalStatus.PROPOSED)
        self.assertEqual(proposal.sanitized_input, {"title": "Follow up with client", "due_days": 2})

        # PolicyDecision DB STATE
        decision = PolicyDecision.objects.get(proposal=proposal)
        self.assertEqual(decision.run_id, self.run.id)
        self.assertEqual(decision.proposal.action_key, "tasks.create_task")
        self.assertIsNotNone(decision.verdict)
        self.assertIsNotNone(decision.scope_hash)

        # OutboxEvent DB STATE
        outbox = OutboxEvent.objects.get(business_key=f"run-{self.run.id}")
        self.assertEqual(outbox.event_type, "agent_run.proposals_ingested")
        self.assertEqual(outbox.payload["execution_state"], "COMPLETED")
        self.assertEqual(outbox.payload["proposals_count"], 1)
        self.assertEqual(outbox.payload["total_tokens_used"], 100)

    def test_ingest_waiting_human_transitions_run_to_waiting_human(self):
        """
        Capture INPUT + OUTPUT + DB STATE when sidecar requires human approval.
        FSM: RECEIVED -> WAITING_HUMAN
        """
        prop_id = uuid.uuid4()
        # 1. INPUT
        input_dto = AgentRunResponseDTO(
            run_id=self.run.id,
            execution_state=ExecutionState.WAITING_HUMAN,
            output_text="Sales outreach proposed high-risk lead creation.",
            proposals=[
                ActionProposalDTO(
                    proposal_id=prop_id,
                    action_key="crm.create_lead",
                    sanitized_payload={"source": "AGENT_OUTREACH", "note": "VIP Lead"},
                    evidence_ids=["evidence-scoring-01"],
                    estimated_risk="HIGH",
                )
            ],
            steps=[],
            total_tokens_used=120,
        )

        # 2. OUTPUT
        output = ProposalIngestService.ingest_response(self.run.id, input_dto)
        self.assertEqual(output["status"], RunStatus.WAITING_HUMAN)
        self.assertEqual(output["proposals_ingested"], 1)

        # 3. DB STATE
        self.run.refresh_from_db()
        self.assertEqual(self.run.status, RunStatus.WAITING_HUMAN)
        self.assertEqual(self.run.tokens_used, 120)

        proposal = ActionProposal.objects.get(id=prop_id)
        self.assertEqual(proposal.status, ProposalStatus.PROPOSED)
        self.assertEqual(proposal.risk_tier, RiskTier.HIGH)

    def test_ingest_failed_transitions_run_to_needs_attention(self):
        """
        Capture INPUT + OUTPUT + DB STATE when sidecar encounters budget/execution failure.
        FSM: RECEIVED -> NEEDS_ATTENTION
        """
        # 1. INPUT
        input_dto = AgentRunResponseDTO(
            run_id=self.run.id,
            execution_state=ExecutionState.FAILED,
            output_text="",
            proposals=[],
            steps=[],
            total_tokens_used=15,
            error_message="Exceeded maximum recursion limit of 10 steps.",
        )

        # 2. OUTPUT
        output = ProposalIngestService.ingest_response(self.run.id, input_dto)
        self.assertEqual(output["status"], RunStatus.NEEDS_ATTENTION)
        self.assertEqual(output["proposals_ingested"], 0)

        # 3. DB STATE
        self.run.refresh_from_db()
        self.assertEqual(self.run.status, RunStatus.NEEDS_ATTENTION)
        self.assertEqual(self.run.error_message, "Exceeded maximum recursion limit of 10 steps.")
        self.assertEqual(self.run.tokens_used, 15)

    def test_ingest_cancelled_transitions_run_to_cancelled(self):
        """
        Capture INPUT + OUTPUT + DB STATE when sidecar reports cancelled run.
        FSM: RECEIVED -> CANCELLED
        """
        # 1. INPUT
        input_dto = AgentRunResponseDTO(
            run_id=self.run.id,
            execution_state=ExecutionState.CANCELLED,
            output_text="Run cancelled by caller.",
            proposals=[],
            steps=[],
            total_tokens_used=0,
        )

        # 2. OUTPUT
        output = ProposalIngestService.ingest_response(self.run.id, input_dto)
        self.assertEqual(output["status"], RunStatus.CANCELLED)

        # 3. DB STATE
        self.run.refresh_from_db()
        self.assertEqual(self.run.status, RunStatus.CANCELLED)


class TestPhase04PolicyBaseline(TestCase):
    """
    Baseline snapshot of Phase 04 Agent 0 Deterministic Policy Evaluator.
    Captures INPUT, OUTPUT, and DB STATE for:
    - STATIC_DENY mutations
    - Stale revision detection
    - Risk Tier routing (LOW -> ALLOW_BOUNDED, HIGH -> REQUIRE_APPROVAL)
    """

    def setUp(self):
        Group.objects.get_or_create(name='co-workers')
        self.operators_group, _ = Group.objects.get_or_create(name='operators')
        self.dept_alpha = Department.objects.create(name='Policy Dept Alpha')
        self.dept_beta = Department.objects.create(name='Policy Dept Beta')

        self.operator = User.objects.create_user(
            username='p04_policy_operator',
            password='testpassword123',
            email='operator@example.com'
        )
        self.operator.groups.add(self.operators_group, self.dept_alpha)

        # Add add_task permission for task creation test
        perm_add_task = Permission.objects.get(codename='add_task')
        self.operator.user_permissions.add(perm_add_task)

        self.release = AgentRelease.objects.create(
            name='Policy Evaluator Release',
            version='v1.0.0',
            is_active=True,
            allowed_capabilities=['knowledge', 'operations', 'sales'],
        )

        self.run = AgentRun.objects.create(
            actor=self.operator,
            department=self.dept_alpha,
            idempotency_key_hash=hashlib.sha256(b'policy-run-001').hexdigest(),
            status=RunStatus.RECEIVED,
            release=self.release,
        )

        self.request_alpha = Request.objects.create(
            request_for='Policy Alpha Request',
            first_name='AlphaClient',
            email='alphaclient@example.com',
            department=self.dept_alpha,
            owner=self.operator,
        )

    def test_static_deny_strictly_blocks_forbidden_mutations(self):
        """
        Verify STATIC_DENY_MUTATIONS unconditionally blocks crm.delete_deal.
        INPUT: action_key='crm.delete_deal', payload={'deal_id': 999}
        OUTPUT: PolicyDecision verdict=BLOCKED, reason_code='STATIC_DENY_LIST_MATCH'
        DB STATE: PolicyDecision persisted in database with audit scope hash.
        """
        # 1. INPUT
        action_key = 'crm.delete_deal'
        payload = {'deal_id': 999}
        self.assertTrue(is_static_denied(action_key))
        self.assertIn(action_key, STATIC_DENY_MUTATIONS)

        # 2. OUTPUT
        decision = PolicyEvaluator.evaluate(
            run=self.run,
            action_key=action_key,
            payload=payload,
            persist_decision=True,
        )

        self.assertEqual(decision.verdict, PolicyVerdict.BLOCKED)
        self.assertEqual(decision.reason_code, 'STATIC_DENY_LIST_MATCH')
        self.assertEqual(decision.violation_details['rule'], 'STATIC_DENY_MUTATIONS')

        # 3. DB STATE
        saved_decision = PolicyDecision.objects.get(id=decision.id)
        self.assertEqual(saved_decision.run_id, self.run.id)
        self.assertEqual(saved_decision.verdict, PolicyVerdict.BLOCKED)
        self.assertIn(action_key, saved_decision.violation_details.get('action_key', ''))
        self.assertIsNotNone(saved_decision.scope_hash)

    def test_stale_revision_strictly_blocked_by_req_04(self):
        """
        Verify REQ-04: Outdated target revision strictly triggers PolicyVerdict.BLOCKED.
        INPUT: Proposal targeting request_alpha with fake stale revision 'stale-token-9999'
        OUTPUT: PolicyVerdict.BLOCKED, reason_code='STALE_REVISION'
        DB STATE: PolicyDecision recorded with expected vs current revision mismatch.
        """
        real_revision = get_revision(self.request_alpha)
        stale_revision = 'stale-token-9999'
        self.assertNotEqual(real_revision, stale_revision)

        # 1. INPUT
        proposal = ActionProposal.objects.create(
            run=self.run,
            tool_call_id='call-stale-p04-01',
            action_key='request.convert',
            target_content_type=ContentType.objects.get_for_model(Request),
            target_object_id=str(self.request_alpha.pk),
            target_revision=stale_revision,
            evidence_revision_ids=['evidence-p04-doc'],
            status=ProposalStatus.PROPOSED,
        )

        # 2. OUTPUT
        decision = PolicyEvaluator.evaluate(proposal=proposal, persist_decision=True)

        self.assertEqual(decision.verdict, PolicyVerdict.BLOCKED)
        self.assertEqual(decision.reason_code, 'STALE_REVISION')
        self.assertEqual(decision.violation_details['rule'], 'REQ-04')
        self.assertEqual(decision.violation_details['expected_revision'], stale_revision)
        self.assertEqual(decision.violation_details['current_revision'], real_revision)

        # 3. DB STATE
        saved_decision = PolicyDecision.objects.get(id=decision.id)
        self.assertEqual(saved_decision.verdict, PolicyVerdict.BLOCKED)
        self.assertEqual(saved_decision.proposal_id, proposal.id)

    def test_risk_tier_low_allows_bounded_execution(self):
        """
        Verify RiskTier.LOW actions evaluate to PolicyVerdict.ALLOW_BOUNDED.
        INPUT: task.create proposal with RiskTier.LOW
        OUTPUT: PolicyVerdict.ALLOW_BOUNDED, reason_code='LOW_RISK_BOUNDED_AUTO'
        DB STATE: PolicyDecision recorded with execution_mode='BOUNDED_AUTO'.
        """
        # 1. INPUT
        proposal = ActionProposal.objects.create(
            run=self.run,
            tool_call_id='call-low-risk-001',
            action_key='task.create',
            risk_tier=RiskTier.LOW,
            sanitized_input={
                'name': 'Routine follow-up task',
                'department_id': self.dept_alpha.id,
            },
            status=ProposalStatus.PROPOSED,
        )

        # 2. OUTPUT
        decision = PolicyEvaluator.evaluate(proposal=proposal, persist_decision=True)

        self.assertEqual(decision.verdict, PolicyVerdict.ALLOW_BOUNDED)
        self.assertEqual(decision.reason_code, 'LOW_RISK_BOUNDED_AUTO')
        self.assertEqual(decision.violation_details['risk_tier'], RiskTier.LOW)
        self.assertEqual(decision.violation_details['execution_mode'], 'BOUNDED_AUTO')

        # 3. DB STATE
        saved_decision = PolicyDecision.objects.get(id=decision.id)
        self.assertEqual(saved_decision.verdict, PolicyVerdict.ALLOW_BOUNDED)
        self.assertEqual(saved_decision.proposal_id, proposal.id)

    def test_risk_tier_high_requires_human_approval(self):
        """
        Verify RiskTier.HIGH actions evaluate to PolicyVerdict.REQUIRE_APPROVAL.
        INPUT: request.convert proposal with RiskTier.HIGH, valid revision and evidence
        OUTPUT: PolicyVerdict.REQUIRE_APPROVAL, reason_code='RISK_TIER_REQUIRES_APPROVAL'
        DB STATE: PolicyDecision recorded with execution_mode='HITL_APPROVAL'.
        """
        # Assign required permissions to operator for request conversion
        change_req_perm = Permission.objects.get(codename='change_request')
        add_deal_perm = Permission.objects.get(codename='add_deal')
        self.operator.user_permissions.add(change_req_perm, add_deal_perm)

        # 1. INPUT
        proposal = ActionProposal.objects.create(
            run=self.run,
            tool_call_id='call-high-risk-001',
            action_key='request.convert',
            risk_tier=RiskTier.HIGH,
            target_content_type=ContentType.objects.get_for_model(Request),
            target_object_id=str(self.request_alpha.pk),
            target_revision=get_revision(self.request_alpha),
            evidence_revision_ids=['quote_pdf_rev_004', 'client_consent_token_88'],
            status=ProposalStatus.PROPOSED,
        )

        # 2. OUTPUT
        decision = PolicyEvaluator.evaluate(proposal=proposal, persist_decision=True)

        self.assertEqual(decision.verdict, PolicyVerdict.REQUIRE_APPROVAL)
        self.assertEqual(decision.reason_code, 'RISK_TIER_REQUIRES_APPROVAL')
        self.assertEqual(decision.violation_details['execution_mode'], 'HITL_APPROVAL')

        # 3. DB STATE
        saved_decision = PolicyDecision.objects.get(id=decision.id)
        self.assertEqual(saved_decision.verdict, PolicyVerdict.REQUIRE_APPROVAL)
        self.assertEqual(saved_decision.proposal_id, proposal.id)
