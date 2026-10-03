"""
Phase 04 Baseline Snapshot: Control Plane Models, Policies, and Lifecycles.
INVAR-P04-01: Baseline verification ensuring zero regression from Phase 03.
"""

import hashlib
import uuid
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import TestCase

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
)
from common.models import Department

User = get_user_model()


class ControlPlaneBaselineTestCase(TestCase):
    """Snapshot tests verifying Phase 03 Control Plane contracts."""

    def setUp(self):
        Group.objects.get_or_create(name='co-workers')
        self.operators_group, _ = Group.objects.get_or_create(name='operators')
        self.dept_alpha = Department.objects.create(name='Baseline Dept')

        self.actor = User.objects.create_user(
            username='baseline_user',
            password='testpassword123',
            email='baseline@example.com'
        )
        self.actor.groups.add(self.operators_group, self.dept_alpha)

        self.release = AgentRelease.objects.create(
            name='Baseline Agent',
            version='v1.0.0',
            is_active=True,
        )

        raw_key = f"key-{uuid.uuid4()}"
        self.run = AgentRun.objects.create(
            actor=self.actor,
            department=self.dept_alpha,
            idempotency_key_hash=hashlib.sha256(raw_key.encode()).hexdigest(),
            status=RunStatus.RECEIVED,
            release=self.release,
        )

    def test_agent_run_creation_contract(self):
        self.assertIsNotNone(self.run.id)
        self.assertEqual(self.run.status, RunStatus.RECEIVED)
        self.assertEqual(self.run.actor, self.actor)
        self.assertEqual(self.run.department, self.dept_alpha)

    def test_action_proposal_persistence_contract(self):
        proposal = ActionProposal.objects.create(
            run=self.run,
            tool_call_id="call-proposal-1",
            action_key="tasks.create_task",
            risk_tier=RiskTier.LOW,
            sanitized_input={"title": "Follow up with client", "due_days": 2},
            status=ProposalStatus.PROPOSED,
        )
        self.assertIsNotNone(proposal.id)
        self.assertEqual(proposal.status, ProposalStatus.PROPOSED)
        self.assertEqual(proposal.run_id, self.run.id)

    def test_policy_engine_static_deny_blocks(self):
        proposal = ActionProposal.objects.create(
            run=self.run,
            tool_call_id="call-deny-1",
            action_key="crm.delete_deal",
            risk_tier=RiskTier.CRITICAL,
            sanitized_input={"deal_id": 123},
            status=ProposalStatus.PROPOSED,
        )
        actor_ctx = ActorContext.from_user(self.actor)
        decision = PolicyEvaluator.evaluate(
            proposal=proposal,
            run=self.run,
            actor=actor_ctx,
            action_key="crm.delete_deal",
        )
        self.assertEqual(decision.verdict, PolicyVerdict.BLOCKED)

    def test_outbox_event_creation_contract(self):
        event = OutboxEvent.objects.create(
            business_key=f"run-{self.run.id}",
            event_type="agent_run.created",
            payload={"run_id": str(self.run.id)},
        )
        self.assertIsNotNone(event.event_id)
        self.assertEqual(event.event_type, "agent_run.created")
        self.assertEqual(event.retry_count, 0)
