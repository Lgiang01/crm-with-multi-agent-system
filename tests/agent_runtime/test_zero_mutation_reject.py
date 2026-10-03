"""
Zero Domain Mutation Verification for RejectionService (WP3).
Strictly enforces INVAR-P05-04: Rejection MUST NEVER mutate CRM or Task domain tables.
Asserts database table counts before == after rejection execution.
"""

import hashlib
import uuid
from unittest.mock import MagicMock

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import TestCase

from agent_runtime.models import (
    ActionProposal,
    AgentRelease,
    AgentRun,
    OutboxEvent,
    OutboxStatus,
    ProposalStatus,
    RiskTier,
    RunStatus,
)
from agent_runtime.services import (
    ProposalNotClaimable,
    RejectionService,
)
from common.models import Department
from crm.models import (
    Company,
    CrmEmail,
    Deal,
    Lead,
    Payment,
    Request,
    Shipment,
)
from tasks.models import (
    Memo,
    Task,
)

User = get_user_model()


class ZeroMutationRejectTestCase(TestCase):
    """Verifies that rejecting proposals causes exactly zero mutations across all domain tables."""

    def setUp(self):
        Group.objects.get_or_create(name='co-workers')
        self.chiefs_group, _ = Group.objects.get_or_create(name='chiefs')

        self.dept = Department.objects.create(name='Audit Sales Dept')

        self.admin = User.objects.create_superuser(
            username='audit_admin',
            password='testpassword123',
            email='audit_admin@example.com'
        )

        self.chief = User.objects.create_user(
            username='audit_chief',
            password='testpassword123',
            email='audit_chief@example.com'
        )
        self.chief.groups.add(self.chiefs_group, self.dept)

        self.release = AgentRelease.objects.create(
            name='Zero Mutation Agent',
            version='v1.0.0',
            is_active=True,
            allowed_capabilities=['operations', 'sales'],
        )

        self.run = AgentRun.objects.create(
            actor=self.chief,
            department=self.dept,
            idempotency_key_hash=hashlib.sha256(b'zero-mut-run').hexdigest(),
            status=RunStatus.WAITING_HUMAN,
            release=self.release,
        )

        self.proposal = ActionProposal.objects.create(
            run=self.run,
            tool_call_id='call_zero_mutation_01',
            action_key='crm.convert_request',
            risk_tier=RiskTier.HIGH,
            sanitized_input={
                'request_id': 1234,
                'deal_amount': 50000000,
                'company_name': 'Initech Corp',
            },
            status=ProposalStatus.PROPOSED,
            revision=1,
        )

        self.mock_sidecar = MagicMock()
        self.service = RejectionService(sidecar_client=self.mock_sidecar)

    def _snapshot_domain_counts(self):
        """Take a snapshot of all CRM and Task domain table record counts."""
        return {
            'request': Request.objects.count(),
            'deal': Deal.objects.count(),
            'lead': Lead.objects.count(),
            'company': Company.objects.count(),
            'payment': Payment.objects.count(),
            'shipment': Shipment.objects.count(),
            'crm_email': CrmEmail.objects.count(),
            'task': Task.objects.count(),
            'memo': Memo.objects.count(),
        }

    def test_reject_zero_crm_mutation(self):
        """CRITICAL: Rejection must produce zero mutations in CRM tables."""
        # Baseline snapshot before rejection
        counts_before = self._snapshot_domain_counts()

        reason = "Rejected: Prospect failed creditworthiness assessment. Do not convert."
        result = self.service.reject(
            proposal_id=self.proposal.id,
            actor=self.chief,
            rejection_reason=reason,
        )

        self.assertTrue(result['success'])
        self.assertEqual(result['status'], ProposalStatus.REJECTED)

        # Snapshot after rejection
        counts_after = self._snapshot_domain_counts()

        # Invariant INVAR-P05-04 assertion: every domain table count must match exactly
        self.assertEqual(
            counts_before,
            counts_after,
            f"Domain mutation detected during proposal rejection! Before: {counts_before}, After: {counts_after}"
        )

        # Control Plane audit outbox was created
        outbox = OutboxEvent.objects.filter(
            event_type='governance.proposal_rejected',
            payload__proposal_id=str(self.proposal.id),
        ).first()
        self.assertIsNotNone(outbox)
        self.assertEqual(outbox.status, OutboxStatus.PENDING)

    def test_reject_zero_tasks_mutation(self):
        """Rejection must produce zero mutations in Tasks tables."""
        task_count_before = Task.objects.count()
        memo_count_before = Memo.objects.count()

        reason = "Task creation proposal rejected by supervisor due to scheduling conflict."
        self.service.reject(
            proposal_id=self.proposal.id,
            actor=self.admin,
            rejection_reason=reason,
        )

        self.assertEqual(Task.objects.count(), task_count_before)
        self.assertEqual(Memo.objects.count(), memo_count_before)

    def test_reject_non_existent_proposal_raises(self):
        """Rejecting non-existent proposal raises ProposalNotClaimable and does zero domain mutation."""
        counts_before = self._snapshot_domain_counts()

        with self.assertRaises(ProposalNotClaimable):
            self.service.reject(
                proposal_id=uuid.uuid4(),
                actor=self.admin,
                rejection_reason="Rejection reason for non-existent proposal.",
            )

        counts_after = self._snapshot_domain_counts()
        self.assertEqual(counts_before, counts_after)
