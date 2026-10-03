"""
Unit, Integration, and Concurrency tests for ReconciliationService (WP5).
Verifies:
- OVERRIDE_APPROVE, OVERRIDE_REJECT, and FORCE_CANCEL workflows
- Permission enforcement (Admin / scoped Manager / Ops)
- Minimum 10 characters evidence note validation
- Zero domain mutation on rejection (INVAR-P05-04)
- Append-only PolicyDecision and OutboxEvent creation
- Concurrency protection: only one reconciliation wins
- Cross-department rejection
"""
import hashlib
import threading
import uuid
from typing import List
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.exceptions import PermissionDenied
from django.test import TestCase, TransactionTestCase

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
from agent_runtime.services.reconciliation import (
    InsufficientEvidenceError,
    InvalidStateError,
    ReconciliationPermissionError,
    ReconciliationService,
    ResolutionType,
)
from common.models import Department

User = get_user_model()


class ReconciliationTestCase(TestCase):
    """Test suite for ReconciliationService operations and invariant enforcement."""

    def setUp(self):
        super().setUp()
        clear_domain_services()

        # Register mock domain service for execution
        def mock_service(actor, payload):
            return {
                'success': True,
                'deal_id': 8801,
                'request_id': payload.get('request_id'),
                'message': 'Proposal reconciled and executed successfully',
            }

        register_domain_service('crm.convert_request', mock_service)
        register_domain_service('convert_request', mock_service)

        # Security groups and departments
        Group.objects.get_or_create(name='co-workers')
        self.operators_group, _ = Group.objects.get_or_create(name='operators')
        self.managers_group, _ = Group.objects.get_or_create(name='managers')
        self.superoperators_group, _ = Group.objects.get_or_create(name='superoperators')

        self.dept_a = Department.objects.create(name='Department Alpha')
        self.dept_b = Department.objects.create(name='Department Beta')

        # Admin user (Superuser)
        self.admin_user = User.objects.create_superuser(
            username='admin_recon',
            password='testpassword123',
            email='admin_recon@example.com'
        )

        # Manager in Dept A
        self.manager_a = User.objects.create_user(
            username='manager_a',
            password='testpassword123',
            email='manager_a@example.com'
        )
        self.manager_a.groups.add(self.managers_group, self.dept_a)

        # Manager in Dept B
        self.manager_b = User.objects.create_user(
            username='manager_b',
            password='testpassword123',
            email='manager_b@example.com'
        )
        self.manager_b.groups.add(self.managers_group, self.dept_b)

        # Regular operator in Dept A
        self.operator_a = User.objects.create_user(
            username='operator_a',
            password='testpassword123',
            email='operator_a@example.com'
        )
        self.operator_a.groups.add(self.operators_group, self.dept_a)

        # Release
        self.release = AgentRelease.objects.create(
            name='Governance Release',
            version=f"v1.0.0-{uuid.uuid4().hex[:6]}",
            is_active=True,
        )

        # Run in Dept A with NEEDS_ATTENTION
        raw_key = f"key-{uuid.uuid4()}"
        self.run = AgentRun.objects.create(
            actor=self.operator_a,
            department=self.dept_a,
            idempotency_key_hash=hashlib.sha256(raw_key.encode()).hexdigest(),
            status=RunStatus.NEEDS_ATTENTION,
            release=self.release,
        )

        # ActionProposal in PROPOSED
        self.proposal = ActionProposal.objects.create(
            run=self.run,
            tool_call_id=f"call-{uuid.uuid4()}",
            action_key='crm.convert_request',
            risk_tier=RiskTier.HIGH,
            status=ProposalStatus.PROPOSED,
            sanitized_input={'request_id': 1001},
        )

    def tearDown(self):
        clear_domain_services()
        super().tearDown()

    def test_override_approve_happy_path(self):
        """Admin force-approve proposal triggers claim_and_execute and updates to EXECUTED."""
        evidence = "Verified customer identity and approved high-risk conversion"
        result = ReconciliationService.override_approve(
            proposal_id=self.proposal.id,
            actor=self.admin_user,
            evidence_note=evidence,
            execute=True,
        )

        self.assertTrue(result['success'])
        self.proposal.refresh_from_db()
        self.run.refresh_from_db()

        self.assertEqual(self.proposal.status, ProposalStatus.EXECUTED)
        self.assertEqual(self.run.status, RunStatus.COMPLETED)
        self.assertEqual(self.proposal.approved_by, self.admin_user)
        self.assertEqual(self.proposal.reconciliation_note, evidence)
        self.assertIsNotNone(self.proposal.resolved_at)

        # Verifies append-only PolicyDecision created with reason_code="ADMIN_OVERRIDE"
        decision = PolicyDecision.objects.get(proposal=self.proposal)
        self.assertEqual(decision.reason_code, "ADMIN_OVERRIDE")
        self.assertEqual(decision.verdict, PolicyVerdict.ALLOW_BOUNDED)

        # Verifies OutboxEvent created
        event = OutboxEvent.objects.get(
            business_key=f"run:{self.run.id}:proposal:{self.proposal.id}:reconciliation"
        )
        self.assertEqual(event.event_type, "governance.proposal_reconciled")
        self.assertEqual(event.payload['resolution'], ResolutionType.OVERRIDE_APPROVE)

    def test_override_approve_short_evidence_raises(self):
        """Evidence note shorter than 10 characters raises InsufficientEvidenceError."""
        with self.assertRaises(InsufficientEvidenceError):
            ReconciliationService.override_approve(
                proposal_id=self.proposal.id,
                actor=self.admin_user,
                evidence_note="Short",
            )

    def test_override_approve_non_admin_raises(self):
        """Non-admin (operator) attempting OVERRIDE_APPROVE raises ReconciliationPermissionError."""
        evidence = "Attempting unauthorized approval"
        with self.assertRaises(ReconciliationPermissionError):
            ReconciliationService.override_approve(
                proposal_id=self.proposal.id,
                actor=self.operator_a,
                evidence_note=evidence,
            )

    def test_override_approve_not_needs_attention_raises(self):
        """Proposals not in NEEDS_ATTENTION cannot be reconciled."""
        self.run.status = RunStatus.RECEIVED
        self.run.save(update_fields=['status'])

        evidence = "Valid note for proposal not in needs attention"
        with self.assertRaises(InvalidStateError):
            ReconciliationService.override_approve(
                proposal_id=self.proposal.id,
                actor=self.admin_user,
                evidence_note=evidence,
            )

    def test_override_reject_zero_mutation(self):
        """Admin force-reject ensures zero domain mutation (INVAR-P05-04)."""
        evidence = "Risk too high: fraudulent documents suspected"
        result = ReconciliationService.override_reject(
            proposal_id=self.proposal.id,
            actor=self.admin_user,
            evidence_note=evidence,
        )

        self.assertTrue(result['success'])
        self.proposal.refresh_from_db()
        self.run.refresh_from_db()

        self.assertEqual(self.proposal.status, ProposalStatus.REJECTED)
        self.assertEqual(self.run.status, RunStatus.CANCELLED)
        self.assertEqual(self.proposal.rejected_by, self.admin_user)
        self.assertEqual(self.proposal.rejection_reason, evidence)

        # Zero domain mutation: no ToolInvocation created
        self.assertEqual(ToolInvocation.objects.filter(proposal=self.proposal).count(), 0)

    def test_override_reject_creates_audit_log(self):
        """OVERRIDE_REJECT creates PolicyDecision and OutboxEvent audit records."""
        evidence = "Rejection audit justification note"
        ReconciliationService.override_reject(
            proposal_id=self.proposal.id,
            actor=self.admin_user,
            evidence_note=evidence,
        )

        decision = PolicyDecision.objects.get(proposal=self.proposal)
        self.assertEqual(decision.verdict, PolicyVerdict.BLOCKED)
        self.assertEqual(decision.reason_code, "ADMIN_OVERRIDE")

        event = OutboxEvent.objects.get(
            business_key=f"run:{self.run.id}:proposal:{self.proposal.id}:reconciliation"
        )
        self.assertEqual(event.event_type, "governance.proposal_reconciled")
        self.assertEqual(event.payload['target_status'], ProposalStatus.REJECTED)

    def test_force_cancel_preserves_trail(self):
        """FORCE_CANCEL cancels run without proposal execution while preserving trail."""
        evidence = "Cancelling broken run after sidecar timeout"
        result = ReconciliationService.force_cancel(
            proposal_id=self.proposal.id,
            actor=self.admin_user,
            evidence_note=evidence,
        )

        self.assertTrue(result['success'])
        self.proposal.refresh_from_db()
        self.run.refresh_from_db()

        self.assertEqual(self.proposal.status, ProposalStatus.CANCELLED)
        self.assertEqual(self.run.status, RunStatus.CANCELLED)
        self.assertEqual(self.proposal.reconciliation_note, evidence)

        # Trail preserved: PolicyDecision and OutboxEvent exist
        self.assertTrue(PolicyDecision.objects.filter(proposal=self.proposal).exists())
        self.assertTrue(OutboxEvent.objects.filter(
            business_key=f"run:{self.run.id}:proposal:{self.proposal.id}:reconciliation"
        ).exists())

    def test_force_cancel_idempotent(self):
        """FORCE_CANCEL is idempotent when invoked repeatedly on an already cancelled run."""
        evidence = "First cancellation note here"
        ReconciliationService.force_cancel(
            proposal_id=self.proposal.id,
            actor=self.admin_user,
            evidence_note=evidence,
        )

        # Second call with same or different note
        result2 = ReconciliationService.force_cancel(
            proposal_id=self.proposal.id,
            actor=self.admin_user,
            evidence_note="Repeated cancellation call",
        )

        self.assertTrue(result2['success'])
        self.assertTrue(result2['idempotent'])
        self.assertEqual(result2['status'], ProposalStatus.CANCELLED)

    def test_reconciliation_outbox_event(self):
        """Reconciliation writes transactional OutboxEvent with correct payload."""
        evidence = "Reconciliation audit note checking payload"
        ReconciliationService.reconcile(
            proposal_id=self.proposal.id,
            resolution=ResolutionType.OVERRIDE_REJECT,
            actor=self.manager_a,
            evidence_note=evidence,
        )

        event = OutboxEvent.objects.get(
            business_key=f"run:{self.run.id}:proposal:{self.proposal.id}:reconciliation"
        )
        self.assertEqual(event.status, OutboxStatus.PENDING)
        self.assertEqual(event.event_type, "governance.proposal_reconciled")
        self.assertEqual(event.payload['proposal_id'], str(self.proposal.id))
        self.assertEqual(event.payload['reconciled_by'], self.manager_a.username)
        self.assertEqual(event.payload['evidence_note'], evidence)

    def test_reconciliation_policy_decision_append_only(self):
        """PolicyDecision created during reconciliation cannot be updated or deleted."""
        evidence = "Testing append-only policy decision behavior"
        ReconciliationService.override_reject(
            proposal_id=self.proposal.id,
            actor=self.admin_user,
            evidence_note=evidence,
        )

        decision = PolicyDecision.objects.get(proposal=self.proposal)
        with self.assertRaises(PermissionDenied):
            decision.reason_code = "TAMPERED_REASON"
            decision.save()

        with self.assertRaises(PermissionDenied):
            decision.delete()

    def test_reconciliation_cross_department_rejected(self):
        """Manager from Dept B attempting to reconcile a proposal in Dept A is rejected."""
        evidence = "Cross department reconciliation attempt"
        with self.assertRaises(ReconciliationPermissionError) as ctx:
            ReconciliationService.override_approve(
                proposal_id=self.proposal.id,
                actor=self.manager_b,
                evidence_note=evidence,
            )
        self.assertEqual(ctx.exception.reason_code, "CROSS_DEPARTMENT_DENIED")

    def test_reconciliation_evidence_note_min_length(self):
        """Boundary test: 9 chars fails, exactly 10 chars succeeds."""
        # 9 characters: failure
        with self.assertRaises(InsufficientEvidenceError):
            ReconciliationService.override_approve(
                proposal_id=self.proposal.id,
                actor=self.admin_user,
                evidence_note="123456789",
            )

        # 10 characters: success
        result = ReconciliationService.override_approve(
            proposal_id=self.proposal.id,
            actor=self.admin_user,
            evidence_note="1234567890",
            execute=False,
        )
        self.assertTrue(result['success'])


class ReconciliationConcurrencyTestCase(TransactionTestCase):
    """Concurrency verification for ReconciliationService using real DB transactions."""

    def setUp(self):
        super().setUp()
        clear_domain_services()
        Group.objects.get_or_create(name='co-workers')
        self.admin_user = User.objects.create_superuser(
            username='admin_recon_conc',
            password='testpassword123',
            email='admin_recon_conc@example.com'
        )
        self.release = AgentRelease.objects.create(
            name='Concurrency Release',
            version=f"v1.0.0-{uuid.uuid4().hex[:6]}",
            is_active=True,
        )
        raw_key = f"key-{uuid.uuid4()}"
        self.run = AgentRun.objects.create(
            actor=self.admin_user,
            idempotency_key_hash=hashlib.sha256(raw_key.encode()).hexdigest(),
            status=RunStatus.NEEDS_ATTENTION,
            release=self.release,
        )
        self.proposal = ActionProposal.objects.create(
            run=self.run,
            tool_call_id=f"call-{uuid.uuid4()}",
            action_key='crm.convert_request',
            risk_tier=RiskTier.HIGH,
            status=ProposalStatus.PROPOSED,
            sanitized_input={'request_id': 1001},
        )

    def tearDown(self):
        clear_domain_services()
        super().tearDown()

    def test_concurrent_reconciliation_only_one_wins(self):
        """Concurrent reconciliation on the same proposal allows only one transaction to win."""
        from django.db import connection
        from django.db.utils import OperationalError

        if connection.vendor == 'sqlite':
            self.skipTest("Concurrent multithreaded row-lock testing requires PostgreSQL.")

        evidence = "Valid note for concurrent reconciliation race"
        errors: List[Exception] = []
        successes: List[dict] = []
        threads_lock = threading.Lock()
        barrier = threading.Barrier(2)

        def worker(resolution_type):
            connection.close()
            try:
                barrier.wait(timeout=5)
                res = ReconciliationService.reconcile(
                    proposal_id=self.proposal.id,
                    resolution=resolution_type,
                    actor=self.admin_user,
                    evidence_note=evidence,
                    execute=False,
                )
                with threads_lock:
                    successes.append(res)
            except Exception as exc:
                with threads_lock:
                    errors.append(exc)
            finally:
                connection.close()

        t1 = threading.Thread(target=worker, args=(ResolutionType.OVERRIDE_APPROVE,))
        t2 = threading.Thread(target=worker, args=(ResolutionType.OVERRIDE_REJECT,))

        t1.start()
        t2.start()
        t1.join(timeout=10)
        t2.join(timeout=10)

        # Exactly one thread succeeds, the other fails due to InvalidStateError (or lock conflict)
        self.assertEqual(len(successes), 1)
        self.assertEqual(len(errors), 1)
        self.assertTrue(isinstance(errors[0], (InvalidStateError, OperationalError)))
