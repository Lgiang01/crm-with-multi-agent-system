"""
Unit and Integration Tests for Execution Ledger (WP4).
Verifies:
- 9-step atomic claim_and_execute flow
- Idempotency and double-click protection (INVAR-03)
- Transactional Outbox atomic creation (INVAR-04)
- Zombie claim recovery and active claim collision detection
- Domain service dispatching and error handling
"""
import datetime
import hashlib
from unittest.mock import patch
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import TestCase
from django.utils import timezone

from agent_runtime.dispatcher import (
    clear_domain_services,
    invoke_domain_service,
    register_domain_service,
)
from agent_runtime.ledger import (
    AlreadyClaimed,
    AmbiguousExecutionError,
    ConflictError,
    ProposalNotApproved,
    canonical_json_dumps,
    canonical_json_hash,
    claim_and_execute,
)
from agent_runtime.models import (
    ActionProposal,
    AgentRelease,
    AgentRun,
    LedgerStatus,
    OutboxEvent,
    OutboxStatus,
    PolicyDecision,
    PolicyVerdict,
    ProposalStatus,
    RiskTier,
    RunStatus,
    ToolInvocation,
)
from crm.services.dto import ActorContext, StaleRevisionError

User = get_user_model()


class ExecutionLedgerTestCase(TestCase):
    """Test suite for claim_and_execute and Execution Ledger mechanics."""

    def setUp(self):
        clear_domain_services()
        Group.objects.get_or_create(name='co-workers')
        self.user = User.objects.create_user(
            username='ledger_operator',
            password='testpassword123',
            email='ledger_operator@example.com'
        )
        self.actor_context = ActorContext.from_user(self.user)
        self.release = AgentRelease.objects.create(
            name='Test Release v1',
            version='v1.0.0-ledger',
            is_active=True,
            allowed_capabilities=['operations', 'sales'],
            egress_allowlist=['https://example.com']
        )
        self.run = AgentRun.objects.create(
            actor=self.user,
            idempotency_key_hash=hashlib.sha256(b'ledger-run-key-1').hexdigest(),
            context_hash=hashlib.sha256(b'context-payload').hexdigest(),
            release=self.release,
            status=RunStatus.PROPOSED
        )
        self.proposal = ActionProposal.objects.create(
            run=self.run,
            tool_call_id='call_ledger_001',
            action_key='mock_convert_request',
            risk_tier=RiskTier.LOW,
            sanitized_input={'request_id': 101, 'target_stage_id': 2},
            status=ProposalStatus.APPROVED,
            approved_by=self.user
        )

        # Register mock domain service for 'mock_convert_request'
        def mock_service(actor, payload):
            return {
                'success': True,
                'deal_id': 5001,
                'request_id': payload.get('request_id'),
                'stage_id': payload.get('target_stage_id', 1),
                'message': 'Converted successfully by mock service',
            }

        register_domain_service('mock_convert_request', mock_service)

    def tearDown(self):
        clear_domain_services()

    def test_claim_and_execute_successful_flow(self):
        """
        Verify complete 9-step atomic execution flow:
        - ToolInvocation created as COMPLETED
        - Result payload and result_payload_hash stored
        - ActionProposal updated to EXECUTED
        - OutboxEvent created in PENDING status
        - AgentRun updated to COMPLETED
        """
        result = claim_and_execute(
            proposal_id=self.proposal.id,
            idempotency_key='idem-key-abc',
            actor_context=self.actor_context
        )

        self.assertTrue(result['success'])
        self.assertEqual(result['status'], LedgerStatus.COMPLETED)
        self.assertFalse(result['meta']['replayed'])
        self.assertIsNotNone(result['outbox_event_id'])
        self.assertIsNotNone(result['invocation_id'])
        self.assertEqual(result['result']['deal_id'], 5001)

        # Verify DB state of ToolInvocation
        invocation = ToolInvocation.objects.get(id=result['invocation_id'])
        self.assertEqual(invocation.proposal, self.proposal)
        self.assertEqual(invocation.run, self.run)
        self.assertEqual(invocation.status, LedgerStatus.COMPLETED)
        self.assertNotEqual(invocation.claim_token, '')
        self.assertIsNotNone(invocation.completed_at)
        self.assertEqual(invocation.result_payload['deal_id'], 5001)
        expected_hash = canonical_json_hash(invocation.result_payload)
        self.assertEqual(invocation.result_payload_hash, expected_hash)
        self.assertEqual(result['result_hash'], expected_hash)

        # Verify DB state of ActionProposal
        self.proposal.refresh_from_db()
        self.assertEqual(self.proposal.status, ProposalStatus.EXECUTED)
        self.assertIsNotNone(self.proposal.resolved_at)

        # Verify DB state of OutboxEvent (INVAR-04)
        outbox = OutboxEvent.objects.get(event_id=result['outbox_event_id'])
        self.assertEqual(outbox.status, OutboxStatus.PENDING)
        self.assertEqual(outbox.business_key, f"run:{self.run.id}:proposal:{self.proposal.id}")
        self.assertEqual(outbox.payload['result_hash'], expected_hash)
        self.assertEqual(outbox.payload['result']['deal_id'], 5001)
        self.assertEqual(invocation.outbox_event, outbox)

        # Verify AgentRun updated
        self.run.refresh_from_db()
        self.assertEqual(self.run.status, RunStatus.COMPLETED)

    def test_idempotency_double_click_returns_cached_result(self):
        """
        Verify INVAR-03 & Step 1:
        Second invocation with same proposal_id returns cached result with meta.replayed=True.
        Domain service must NOT be called again.
        """
        call_count = 0

        def counting_service(actor, payload):
            nonlocal call_count
            call_count += 1
            return {'success': True, 'count': call_count}

        register_domain_service('mock_convert_request', counting_service)

        # First execution
        res1 = claim_and_execute(self.proposal.id, idempotency_key='key-double-click')
        self.assertFalse(res1['meta']['replayed'])
        self.assertEqual(res1['result']['count'], 1)
        self.assertEqual(call_count, 1)

        # Second execution (simulating double-click or replay)
        res2 = claim_and_execute(self.proposal.id, idempotency_key='key-double-click')
        self.assertTrue(res2['meta']['replayed'])
        self.assertTrue(res2['meta']['cached'])
        self.assertEqual(res2['result']['count'], 1)
        self.assertEqual(call_count, 1)  # NOT incremented!
        self.assertEqual(res1['invocation_id'], res2['invocation_id'])
        self.assertEqual(res1['result_hash'], res2['result_hash'])

        # DB must have exactly 1 ToolInvocation and 1 OutboxEvent
        self.assertEqual(ToolInvocation.objects.filter(proposal=self.proposal).count(), 1)
        self.assertEqual(OutboxEvent.objects.filter(business_key__contains=str(self.proposal.id)).count(), 1)

    def test_unapproved_proposal_raises_proposal_not_approved(self):
        """Verify Step 3: Proposals not in APPROVED or ALLOW_BOUNDED are rejected."""
        unapproved = ActionProposal.objects.create(
            run=self.run,
            tool_call_id='call_unapproved_001',
            action_key='mock_convert_request',
            risk_tier=RiskTier.HIGH,
            status=ProposalStatus.PROPOSED
        )

        with self.assertRaises(ProposalNotApproved):
            claim_and_execute(unapproved.id)

        self.assertFalse(ToolInvocation.objects.filter(proposal=unapproved).exists())

    def test_allow_bounded_policy_verdict_allows_execution(self):
        """Verify Step 3: Proposal with ALLOW_BOUNDED PolicyDecision can be claimed and executed."""
        bounded_prop = ActionProposal.objects.create(
            run=self.run,
            tool_call_id='call_bounded_001',
            action_key='mock_convert_request',
            risk_tier=RiskTier.LOW,
            status=ProposalStatus.PROPOSED
        )
        PolicyDecision.objects.create(
            run=self.run,
            proposal=bounded_prop,
            verdict=PolicyVerdict.ALLOW_BOUNDED,
            reason_code='WITHIN_PREAPPROVED_BOUNDS',
            policy_version='1.0.0'
        )

        res = claim_and_execute(bounded_prop.id)
        self.assertTrue(res['success'])
        self.assertEqual(res['status'], LedgerStatus.COMPLETED)
        bounded_prop.refresh_from_db()
        self.assertEqual(bounded_prop.status, ProposalStatus.EXECUTED)

    def test_expired_proposal_raises_proposal_not_approved(self):
        """Verify proposal with expires_at in the past is rejected and transitioned to EXPIRED."""
        expired_prop = ActionProposal.objects.create(
            run=self.run,
            tool_call_id='call_expired_001',
            action_key='mock_convert_request',
            risk_tier=RiskTier.LOW,
            status=ProposalStatus.APPROVED,
            expires_at=timezone.now() - datetime.timedelta(seconds=10)
        )

        with self.assertRaises(ProposalNotApproved):
            claim_and_execute(expired_prop.id)

        expired_prop.refresh_from_db()
        self.assertEqual(expired_prop.status, ProposalStatus.EXPIRED)

    def test_active_claim_raises_already_claimed(self):
        """Verify Step 4: When a claim is active (unexpired), concurrent claim raises AlreadyClaimed."""
        ToolInvocation.objects.create(
            run=self.run,
            proposal=self.proposal,
            tool_call_id=self.proposal.tool_call_id,
            claim_token='active-claim-token-123',
            claim_expires_at=timezone.now() + datetime.timedelta(seconds=25),
            command_name=self.proposal.action_key,
            status=LedgerStatus.CLAIMED
        )

        with self.assertRaises(AlreadyClaimed) as ctx:
            claim_and_execute(self.proposal.id)

        self.assertEqual(ctx.exception.claim_token, 'active-claim-token-123')

    def test_zombie_claim_recovery_succeeds(self):
        """
        Verify Step 4: When an existing claim has expired (zombie claim),
        claim_and_execute recovers it, leases with a new token, and executes successfully.
        """
        old_token = 'zombie-claim-token-dead'
        ToolInvocation.objects.create(
            run=self.run,
            proposal=self.proposal,
            tool_call_id=self.proposal.tool_call_id,
            claim_token=old_token,
            claim_expires_at=timezone.now() - datetime.timedelta(seconds=15),
            command_name=self.proposal.action_key,
            status=LedgerStatus.CLAIMED
        )

        res = claim_and_execute(self.proposal.id)
        self.assertTrue(res['success'])
        self.assertEqual(res['status'], LedgerStatus.COMPLETED)
        self.assertNotEqual(res['meta']['claim_token'], old_token)

        invocation = ToolInvocation.objects.get(proposal=self.proposal)
        self.assertEqual(invocation.status, LedgerStatus.COMPLETED)
        self.assertEqual(invocation.claim_token, res['meta']['claim_token'])

    def test_domain_conflict_error_handling(self):
        """
        Verify Step 6: When domain service raises StaleRevisionError,
        claim_and_execute raises ConflictError and transaction rolls back.
        """
        def conflicting_service(actor, payload):
            raise StaleRevisionError("REQ-04: Stale revision detected")

        register_domain_service('mock_convert_request', conflicting_service)

        with self.assertRaises(ConflictError):
            claim_and_execute(self.proposal.id)

        # Due to transaction rollback, proposal remains APPROVED (not EXECUTED)
        self.proposal.refresh_from_db()
        self.assertEqual(self.proposal.status, ProposalStatus.APPROVED)
        self.assertFalse(OutboxEvent.objects.filter(business_key__contains=str(self.proposal.id)).exists())

    def test_unexpected_domain_error_raises_ambiguous_execution_error(self):
        """Verify unexpected runtime exception raises AmbiguousExecutionError."""
        def crashing_service(actor, payload):
            raise RuntimeError("Database connection suddenly dropped")

        register_domain_service('mock_convert_request', crashing_service)

        with self.assertRaises(AmbiguousExecutionError):
            claim_and_execute(self.proposal.id)

    def test_canonical_json_hash_invariance(self):
        """Verify canonical_json_hash produces deterministic SHA-256 regardless of dict key order."""
        dict1 = {'b': 2, 'a': 1, 'nested': {'z': 100, 'x': 50}}
        dict2 = {'nested': {'x': 50, 'z': 100}, 'a': 1, 'b': 2}

        self.assertEqual(canonical_json_hash(dict1), canonical_json_hash(dict2))
        self.assertEqual(canonical_json_dumps(dict1), canonical_json_dumps(dict2))

    def test_dispatcher_rejects_unknown_command(self):
        """Verify dispatcher raises ValueError for unregistered command."""
        with self.assertRaises(ValueError):
            invoke_domain_service(
                command_name='completely_unknown_command_xyz',
                sanitized_input={},
                actor_context=self.actor_context
            )
