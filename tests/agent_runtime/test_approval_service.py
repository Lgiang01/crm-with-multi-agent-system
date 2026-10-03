"""
Unit & Integration Tests for ApprovalService (WP3).
Verifies:
- test_approve_happy_path
- test_approve_already_approved_returns_cached
- test_approve_wrong_status_raises
- test_approve_cross_department_chief_rejected
- test_approve_stale_revision_raises
- test_approve_zombie_claim_reclaimable
- test_approve_active_claim_by_other_raises
- test_approve_creates_outbox_in_same_tx
- test_double_click_returns_cached
"""

import hashlib
import uuid
from datetime import timedelta
from unittest.mock import MagicMock, patch

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import TestCase
from django.utils import timezone

from agent_runtime.dispatcher import (
    clear_domain_services,
    register_domain_service,
)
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
from agent_runtime.policy.actor_context import ActorContext
from agent_runtime.services import (
    AlreadyClaimed,
    ApprovalService,
    CrossDepartmentAccess,
    InsufficientPermission,
    ProposalNotClaimable,
    RevisionConflict,
)
from common.models import Department

User = get_user_model()


class ApprovalServiceTestCase(TestCase):
    """Test suite for 9-step atomic ApprovalService workflow."""

    def setUp(self):
        clear_domain_services()

        # Groups
        Group.objects.get_or_create(name='co-workers')
        self.chiefs_group, _ = Group.objects.get_or_create(name='chiefs')
        self.operators_group, _ = Group.objects.get_or_create(name='operators')
        self.superoperators_group, _ = Group.objects.get_or_create(name='superoperators')

        # Departments
        self.dept_sales = Department.objects.create(name='Sales Dept')
        self.dept_support = Department.objects.create(name='Support Dept')

        # Admin user
        self.admin_user = User.objects.create_superuser(
            username='admin_approver',
            password='testpassword123',
            email='admin@example.com'
        )

        # Chief user in Sales
        self.chief_sales = User.objects.create_user(
            username='chief_sales',
            password='testpassword123',
            email='chief_sales@example.com'
        )
        self.chief_sales.groups.add(self.chiefs_group, self.dept_sales)

        # Regular operator
        self.operator_user = User.objects.create_user(
            username='operator_user',
            password='testpassword123',
            email='operator@example.com'
        )
        self.operator_user.groups.add(self.operators_group, self.dept_sales)

        # Release & Run in Sales
        self.release = AgentRelease.objects.create(
            name='Approval Test Agent',
            version='v1.0.0',
            is_active=True,
            allowed_capabilities=['operations', 'sales'],
        )

        self.run = AgentRun.objects.create(
            actor=self.operator_user,
            department=self.dept_sales,
            idempotency_key_hash=hashlib.sha256(b'run-key-approval').hexdigest(),
            status=RunStatus.WAITING_HUMAN,
            release=self.release,
        )

        self.proposal = ActionProposal.objects.create(
            run=self.run,
            tool_call_id='call_approval_001',
            action_key='mock_approval_action',
            risk_tier=RiskTier.HIGH,
            sanitized_input={'order_id': 5001, 'amount': 2500000},
            status=ProposalStatus.PROPOSED,
            revision=1,
        )

        # Register mock domain service
        self.domain_call_count = 0

        def mock_service(actor, payload):
            self.domain_call_count += 1
            return {
                'success': True,
                'order_id': payload.get('order_id'),
                'approved': True,
                'count': self.domain_call_count,
            }

        register_domain_service('mock_approval_action', mock_service)

        # Mock SidecarClient
        self.mock_sidecar = MagicMock()
        self.service = ApprovalService(sidecar_client=self.mock_sidecar)

    def tearDown(self):
        clear_domain_services()

    def test_approve_happy_path(self):
        """Admin approves proposal; verifies ledger execution, status transitions, and sidecar resume."""
        result = self.service.approve(
            proposal_id=self.proposal.id,
            actor=self.admin_user,
            expected_revision=1,
        )

        self.assertTrue(result['success'])
        self.assertEqual(result['status'], LedgerStatus.COMPLETED)
        self.assertFalse(result['meta']['replayed'])
        self.assertEqual(self.domain_call_count, 1)

        # Check ActionProposal state
        self.proposal.refresh_from_db()
        self.assertEqual(self.proposal.status, ProposalStatus.EXECUTED)
        self.assertEqual(self.proposal.approved_by, self.admin_user)
        self.assertEqual(self.proposal.claimed_by, self.admin_user)
        self.assertEqual(self.proposal.revision, 2)

        # Check AgentRun state
        self.run.refresh_from_db()
        self.assertEqual(self.run.status, RunStatus.COMPLETED)

        # Check ToolInvocation
        inv = ToolInvocation.objects.get(proposal=self.proposal)
        self.assertEqual(inv.status, LedgerStatus.COMPLETED)
        self.assertEqual(inv.result_payload['order_id'], 5001)

        # Check SidecarClient called
        self.mock_sidecar.resume_run.assert_called_once()
        call_kwargs = self.mock_sidecar.resume_run.call_args.kwargs
        self.assertEqual(call_kwargs['run_id'], self.run.id)
        self.assertEqual(call_kwargs['resume_payload'].decision, 'APPROVED')

    def test_approve_already_approved_returns_cached(self):
        """Idempotent replay: approving an already executed proposal returns cached result."""
        # First execution
        first_result = self.service.approve(
            proposal_id=self.proposal.id,
            actor=self.admin_user,
        )
        self.assertFalse(first_result['meta']['replayed'])

        # Second execution
        second_result = self.service.approve(
            proposal_id=self.proposal.id,
            actor=self.admin_user,
        )
        self.assertTrue(second_result['meta']['replayed'])
        self.assertTrue(second_result['meta']['cached'])
        self.assertEqual(second_result['result_payload'], first_result['result_payload'])
        self.assertEqual(self.domain_call_count, 1)

    def test_approve_wrong_status_raises(self):
        """Proposals in terminal or invalid statuses cannot be approved."""
        self.proposal.status = ProposalStatus.REJECTED
        self.proposal.save()

        with self.assertRaises(ProposalNotClaimable):
            self.service.approve(
                proposal_id=self.proposal.id,
                actor=self.admin_user,
            )

        self.proposal.status = ProposalStatus.CANCELLED
        self.proposal.save()

        with self.assertRaises(ProposalNotClaimable):
            self.service.approve(
                proposal_id=self.proposal.id,
                actor=self.admin_user,
            )

    def test_approve_cross_department_chief_rejected(self):
        """Chief in Sales cannot approve proposal in Support (PERM-02)."""
        # Change proposal's run to Support department
        self.run.department = self.dept_support
        self.run.save()

        with self.assertRaises(CrossDepartmentAccess):
            self.service.approve(
                proposal_id=self.proposal.id,
                actor=self.chief_sales,
            )

        self.assertEqual(self.domain_call_count, 0)

    def test_approve_stale_revision_raises(self):
        """Revision conflict: passing outdated expected_revision raises RevisionConflict."""
        self.proposal.revision = 3
        self.proposal.save()

        with self.assertRaises(RevisionConflict) as ctx:
            self.service.approve(
                proposal_id=self.proposal.id,
                actor=self.admin_user,
                expected_revision=1,
            )

        self.assertEqual(ctx.exception.expected_revision, 1)
        self.assertEqual(ctx.exception.current_revision, 3)

    def test_approve_zombie_claim_reclaimable(self):
        """A claim older than 300 seconds is recognized as zombie and reclaimable."""
        other_user = User.objects.create_user(
            username='previous_claimer',
            password='testpassword123'
        )
        now = timezone.now()
        self.proposal.claimed_by = other_user
        self.proposal.claimed_at = now - timedelta(seconds=350)
        self.proposal.save()

        result = self.service.approve(
            proposal_id=self.proposal.id,
            actor=self.admin_user,
        )

        self.assertTrue(result['success'])
        self.proposal.refresh_from_db()
        self.assertEqual(self.proposal.claimed_by, self.admin_user)

    def test_approve_active_claim_by_other_raises(self):
        """An active claim by another user (< 300s) raises AlreadyClaimed."""
        other_user = User.objects.create_user(
            username='active_claimer',
            password='testpassword123'
        )
        now = timezone.now()
        self.proposal.claimed_by = other_user
        self.proposal.claimed_at = now - timedelta(seconds=60)
        self.proposal.save()

        with self.assertRaises(AlreadyClaimed) as ctx:
            self.service.approve(
                proposal_id=self.proposal.id,
                actor=self.admin_user,
            )

        self.assertEqual(ctx.exception.claimed_by, other_user.id)

    def test_approve_creates_outbox_in_same_tx(self):
        """Approval commits domain mutation and OutboxEvent in the same database transaction."""
        result = self.service.approve(
            proposal_id=self.proposal.id,
            actor=self.admin_user,
        )

        outbox = OutboxEvent.objects.filter(
            event_type='proposal.executed',
            payload__proposal_id=str(self.proposal.id),
        ).first()

        self.assertIsNotNone(outbox)
        self.assertEqual(str(outbox.event_id), result['outbox_event_id'])
        self.assertEqual(outbox.status, OutboxStatus.PENDING)
        self.assertEqual(outbox.payload['action_key'], 'mock_approval_action')

    def test_double_click_returns_cached(self):
        """Simulate fast double click: second call safely returns cached result."""
        res1 = self.service.approve(
            proposal_id=self.proposal.id,
            actor=self.admin_user,
            idempotency_key='click-1',
        )
        self.assertFalse(res1['meta']['replayed'])

        res2 = self.service.approve(
            proposal_id=self.proposal.id,
            actor=self.admin_user,
            idempotency_key='click-1',
        )
        self.assertTrue(res2['meta']['replayed'])
        self.assertEqual(self.domain_call_count, 1)

    def test_insufficient_permission_for_standard_operator(self):
        """Standard operator without Chief or Admin role cannot approve proposals."""
        with self.assertRaises(InsufficientPermission):
            self.service.approve(
                proposal_id=self.proposal.id,
                actor=self.operator_user,
            )
