"""
Unit & Integration Tests for RejectionService (WP3).
Verifies:
- test_reject_happy_path
- test_reject_short_reason_raises
- test_reject_creates_audit_outbox
- test_reject_idempotent_when_already_rejected
- test_reject_cross_department_chief_rejected
- test_reject_stale_revision_raises
- test_reject_wrong_status_raises
- test_reject_insufficient_permission_for_operator
"""

import hashlib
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
    CrossDepartmentAccess,
    InsufficientPermission,
    InvalidRejectionReason,
    ProposalNotClaimable,
    RejectionService,
    RevisionConflict,
)
from common.models import Department

User = get_user_model()


class RejectionServiceTestCase(TestCase):
    """Test suite for RejectionService."""

    def setUp(self):
        Group.objects.get_or_create(name='co-workers')
        self.chiefs_group, _ = Group.objects.get_or_create(name='chiefs')
        self.operators_group, _ = Group.objects.get_or_create(name='operators')

        self.dept_sales = Department.objects.create(name='Sales Dept')
        self.dept_support = Department.objects.create(name='Support Dept')

        self.admin_user = User.objects.create_superuser(
            username='admin_rejector',
            password='testpassword123',
            email='admin_rej@example.com'
        )

        self.chief_sales = User.objects.create_user(
            username='chief_sales_rej',
            password='testpassword123',
            email='chief_sales_rej@example.com'
        )
        self.chief_sales.groups.add(self.chiefs_group, self.dept_sales)

        self.operator_user = User.objects.create_user(
            username='operator_user_rej',
            password='testpassword123',
            email='operator_rej@example.com'
        )
        self.operator_user.groups.add(self.operators_group, self.dept_sales)

        self.release = AgentRelease.objects.create(
            name='Rejection Test Agent',
            version='v1.0.0',
            is_active=True,
            allowed_capabilities=['operations'],
        )

        self.run = AgentRun.objects.create(
            actor=self.operator_user,
            department=self.dept_sales,
            idempotency_key_hash=hashlib.sha256(b'run-key-rejection').hexdigest(),
            status=RunStatus.WAITING_HUMAN,
            release=self.release,
        )

        self.proposal = ActionProposal.objects.create(
            run=self.run,
            tool_call_id='call_rejection_001',
            action_key='crm.convert_request',
            risk_tier=RiskTier.HIGH,
            sanitized_input={'request_id': 9001},
            status=ProposalStatus.PROPOSED,
            revision=1,
        )

        self.mock_sidecar = MagicMock()
        self.service = RejectionService(sidecar_client=self.mock_sidecar)

    def test_reject_happy_path(self):
        """Admin rejects proposal with valid reason (> 10 chars); status -> REJECTED, run -> CANCELLED."""
        valid_reason = "Customer budget is below the required minimum threshold for Deal conversion."
        result = self.service.reject(
            proposal_id=self.proposal.id,
            actor=self.admin_user,
            rejection_reason=valid_reason,
            expected_revision=1,
        )

        self.assertTrue(result['success'])
        self.assertEqual(result['status'], ProposalStatus.REJECTED)
        self.assertEqual(result['rejection_reason'], valid_reason)
        self.assertEqual(result['revision'], 2)

        # Verify DB updates
        self.proposal.refresh_from_db()
        self.assertEqual(self.proposal.status, ProposalStatus.REJECTED)
        self.assertEqual(self.proposal.rejected_by, self.admin_user)
        self.assertEqual(self.proposal.rejection_reason, valid_reason)
        self.assertEqual(self.proposal.revision, 2)
        self.assertIsNotNone(self.proposal.resolved_at)

        self.run.refresh_from_db()
        self.assertEqual(self.run.status, RunStatus.CANCELLED)
        self.assertIsNotNone(self.run.completed_at)

        # Verify sidecar call
        self.mock_sidecar.resume_run.assert_called_once()
        call_kwargs = self.mock_sidecar.resume_run.call_args.kwargs
        self.assertEqual(call_kwargs['run_id'], self.run.id)
        self.assertEqual(call_kwargs['resume_payload'].decision, 'REJECTED')
        self.assertEqual(call_kwargs['resume_payload'].rejection_reason, valid_reason)

    def test_reject_short_reason_raises(self):
        """Rejection reasons shorter than 10 characters raise InvalidRejectionReason."""
        with self.assertRaises(InvalidRejectionReason):
            self.service.reject(
                proposal_id=self.proposal.id,
                actor=self.admin_user,
                rejection_reason="No",
            )

        with self.assertRaises(InvalidRejectionReason):
            self.service.reject(
                proposal_id=self.proposal.id,
                actor=self.admin_user,
                rejection_reason="         ",
            )

        # Verify proposal remains untouched
        self.proposal.refresh_from_db()
        self.assertEqual(self.proposal.status, ProposalStatus.PROPOSED)

    def test_reject_creates_audit_outbox(self):
        """Rejection produces an OutboxEvent with event_type 'governance.proposal_rejected'."""
        reason = "Rejected due to missing customer consent documentation."
        result = self.service.reject(
            proposal_id=self.proposal.id,
            actor=self.admin_user,
            rejection_reason=reason,
        )

        outbox = OutboxEvent.objects.filter(
            event_type='governance.proposal_rejected',
            payload__proposal_id=str(self.proposal.id),
        ).first()

        self.assertIsNotNone(outbox)
        self.assertEqual(str(outbox.event_id), result['outbox_event_id'])
        self.assertEqual(outbox.status, OutboxStatus.PENDING)
        self.assertEqual(outbox.payload['decision'], 'REJECTED')
        self.assertEqual(outbox.payload['rejected_by'], self.admin_user.id)
        self.assertEqual(outbox.payload['rejection_reason'], reason)

    def test_reject_idempotent_when_already_rejected(self):
        """Calling reject on an already REJECTED proposal is idempotent and returns cached result."""
        reason = "Valid rejection reason exceeding ten characters."
        first_result = self.service.reject(
            proposal_id=self.proposal.id,
            actor=self.admin_user,
            rejection_reason=reason,
        )
        self.assertFalse(first_result['meta']['replayed'])

        # Second call
        second_result = self.service.reject(
            proposal_id=self.proposal.id,
            actor=self.admin_user,
            rejection_reason="Another reason exceeding ten characters.",
        )
        self.assertTrue(second_result['meta']['replayed'])
        self.assertTrue(second_result['meta']['cached'])
        self.assertEqual(second_result['status'], ProposalStatus.REJECTED)

    def test_reject_cross_department_chief_rejected(self):
        """Chief cannot reject proposals of other departments."""
        self.run.department = self.dept_support
        self.run.save()

        with self.assertRaises(CrossDepartmentAccess):
            self.service.reject(
                proposal_id=self.proposal.id,
                actor=self.chief_sales,
                rejection_reason="Valid rejection reason exceeding ten characters.",
            )

    def test_reject_stale_revision_raises(self):
        """Passing stale expected_revision raises RevisionConflict."""
        self.proposal.revision = 3
        self.proposal.save()

        with self.assertRaises(RevisionConflict):
            self.service.reject(
                proposal_id=self.proposal.id,
                actor=self.admin_user,
                rejection_reason="Valid rejection reason exceeding ten characters.",
                expected_revision=1,
            )

    def test_reject_wrong_status_raises(self):
        """Proposals in non-rejectable statuses (e.g. EXECUTED, CANCELLED) raise ProposalNotClaimable."""
        self.proposal.status = ProposalStatus.EXECUTED
        self.proposal.save()

        with self.assertRaises(ProposalNotClaimable):
            self.service.reject(
                proposal_id=self.proposal.id,
                actor=self.admin_user,
                rejection_reason="Valid rejection reason exceeding ten characters.",
            )

    def test_reject_insufficient_permission_for_operator(self):
        """Standard operators cannot reject proposals."""
        with self.assertRaises(InsufficientPermission):
            self.service.reject(
                proposal_id=self.proposal.id,
                actor=self.operator_user,
                rejection_reason="Valid rejection reason exceeding ten characters.",
            )
