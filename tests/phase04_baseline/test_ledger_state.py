"""
Phase 04 Baseline Snapshot: Execution Ledger and Concurrency Control.
INVAR-P04-01: Baseline verification of ledger atomic claim contracts.
"""

import hashlib
import uuid
from datetime import timedelta
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import TestCase
from django.utils import timezone

from agent_runtime.ledger import (
    AlreadyClaimed,
    ProposalNotApproved,
    claim_and_execute,
)
from agent_runtime.models import (
    ActionProposal,
    AgentRelease,
    AgentRun,
    LedgerStatus,
    ProposalStatus,
    RiskTier,
    RunStatus,
    ToolInvocation,
)
from common.models import Department

User = get_user_model()


class LedgerBaselineTestCase(TestCase):
    """Snapshot tests verifying Phase 03 Execution Ledger contracts."""

    def setUp(self):
        Group.objects.get_or_create(name='co-workers')
        self.operators_group, _ = Group.objects.get_or_create(name='operators')
        self.dept = Department.objects.create(name='Ledger Dept')

        self.actor = User.objects.create_user(
            username='ledger_user',
            password='testpassword123',
            email='ledger@example.com'
        )
        self.actor.groups.add(self.operators_group, self.dept)

        self.release = AgentRelease.objects.create(
            name='Ledger Agent',
            version='v1.0.0',
            is_active=True,
        )

        raw_key = f"key-{uuid.uuid4()}"
        self.run = AgentRun.objects.create(
            actor=self.actor,
            department=self.dept,
            idempotency_key_hash=hashlib.sha256(raw_key.encode()).hexdigest(),
            status=RunStatus.EXECUTING,
            release=self.release,
        )

        self.proposal = ActionProposal.objects.create(
            run=self.run,
            tool_call_id="call-ledger-1",
            action_key="tasks.create_task",
            risk_tier=RiskTier.LOW,
            sanitized_input={"title": "Sync records"},
            status=ProposalStatus.APPROVED,
        )

    def test_unapproved_proposal_rejected(self):
        unapproved = ActionProposal.objects.create(
            run=self.run,
            tool_call_id="call-unapproved-1",
            action_key="tasks.create_task",
            risk_tier=RiskTier.HIGH,
            status=ProposalStatus.PROPOSED,
        )
        with self.assertRaises(ProposalNotApproved):
            claim_and_execute(unapproved.id)

    def test_active_claim_collision_raises_already_claimed(self):
        # Create active ToolInvocation leasing the proposal
        ToolInvocation.objects.create(
            run=self.run,
            proposal=self.proposal,
            claim_token="active-worker-token",
            claim_expires_at=timezone.now() + timedelta(seconds=30),
            status=LedgerStatus.CLAIMED,
        )
        with self.assertRaises(AlreadyClaimed):
            claim_and_execute(self.proposal.id)
