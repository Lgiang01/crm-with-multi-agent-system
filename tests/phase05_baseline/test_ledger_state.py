"""
Phase 05 Baseline Snapshot: Execution Ledger, Atomic Claim, and Transactional Outbox.
Captures verbatim Phase 04 Ledger and Outbox contracts before Phase 05 Human-in-the-Loop (HITL) extensions.

Every test captures:
1. INPUT (Proposal IDs, ActorContext, Domain Service responses, Outbox payloads)
2. OUTPUT (claim_and_execute dicts, Outbox dispatch results, exception contracts)
3. DB STATE (ToolInvocation rows, OutboxEvent statuses, payload hashes, lease tokens)
"""

import hashlib
import uuid
from datetime import timedelta
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import TestCase
from django.utils import timezone

from agent_runtime.dispatcher import (
    clear_domain_services,
    register_domain_service,
)
from agent_runtime.ledger import (
    AlreadyClaimed,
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
    ProposalStatus,
    RiskTier,
    RunStatus,
    ToolInvocation,
)
from agent_runtime.outbox.dispatcher import DispatcherWorker
from crm.services.dto import ActorContext
from common.models import Department

User = get_user_model()


class TestPhase04LedgerBaseline(TestCase):
    """
    Baseline snapshot of Phase 04 Execution Ledger contracts and 9-step atomic claim flow.
    """

    def setUp(self):
        Group.objects.get_or_create(name='co-workers')
        self.operators_group, _ = Group.objects.get_or_create(name='operators')
        self.dept = Department.objects.create(name='Phase 04 Ledger Dept')

        self.actor = User.objects.create_user(
            username='p04_ledger_user',
            password='testpassword123',
            email='ledger_user@example.com'
        )
        self.actor.groups.add(self.operators_group, self.dept)
        self.actor_context = ActorContext.from_user(self.actor)

        self.release = AgentRelease.objects.create(
            name='Phase 04 Ledger Agent',
            version='v1.0.0',
            is_active=True,
            allowed_capabilities=['knowledge', 'operations', 'sales'],
        )

        self.run = AgentRun.objects.create(
            actor=self.actor,
            department=self.dept,
            idempotency_key_hash=hashlib.sha256(b'ledger-run-key-01').hexdigest(),
            status=RunStatus.EXECUTING,
            release=self.release,
        )

        self.proposal = ActionProposal.objects.create(
            run=self.run,
            tool_call_id='call-ledger-baseline-01',
            action_key='mock_ledger_action',
            risk_tier=RiskTier.LOW,
            sanitized_input={'item_id': 1001, 'action_label': 'Sync item'},
            status=ProposalStatus.APPROVED,
            approved_by=self.actor,
        )

        self.domain_call_count = 0

        def mock_service(actor, payload):
            self.domain_call_count += 1
            return {
                'success': True,
                'item_id': payload.get('item_id'),
                'processed_by': 'mock_service_engine',
                'call_count': self.domain_call_count,
            }

        register_domain_service('mock_ledger_action', mock_service)

    def tearDown(self):
        clear_domain_services()

    def test_claim_and_execute_happy_path(self):
        """
        Capture INPUT + OUTPUT + DB STATE for successful 9-step atomic claim and execution.
        """
        # 1. INPUT
        proposal_id = self.proposal.id
        idempotency_key = "idem-key-happy-001"
        initial_invocations_count = ToolInvocation.objects.filter(proposal=self.proposal).count()
        initial_outbox_count = OutboxEvent.objects.filter(business_key__contains=str(self.proposal.id)).count()
        self.assertEqual(initial_invocations_count, 0)
        self.assertEqual(initial_outbox_count, 0)

        # 2. OUTPUT
        result = claim_and_execute(
            proposal_id=proposal_id,
            idempotency_key=idempotency_key,
            actor_context=self.actor_context,
        )

        self.assertTrue(result['success'])
        self.assertEqual(result['status'], LedgerStatus.COMPLETED)
        self.assertFalse(result['meta']['replayed'])
        self.assertIsNotNone(result['outbox_event_id'])
        self.assertIsNotNone(result['invocation_id'])
        self.assertEqual(result['result']['item_id'], 1001)
        self.assertEqual(self.domain_call_count, 1)

        # 3. DB STATE
        # ToolInvocation DB STATE
        invocation = ToolInvocation.objects.get(id=result['invocation_id'])
        self.assertEqual(invocation.proposal_id, self.proposal.id)
        self.assertEqual(invocation.run_id, self.run.id)
        self.assertEqual(invocation.status, LedgerStatus.COMPLETED)
        self.assertIsNotNone(invocation.completed_at)
        expected_hash = canonical_json_hash(invocation.result_payload)
        self.assertEqual(invocation.result_payload_hash, expected_hash)
        self.assertEqual(result['result_hash'], expected_hash)

        # ActionProposal DB STATE
        self.proposal.refresh_from_db()
        self.assertEqual(self.proposal.status, ProposalStatus.EXECUTED)
        self.assertIsNotNone(self.proposal.resolved_at)

        # OutboxEvent DB STATE (INVAR-04 atomic outbox)
        outbox = OutboxEvent.objects.get(event_id=result['outbox_event_id'])
        self.assertEqual(outbox.status, OutboxStatus.PENDING)
        self.assertEqual(outbox.business_key, f"run:{self.run.id}:proposal:{self.proposal.id}")
        self.assertEqual(outbox.event_type, "proposal.executed")
        self.assertEqual(outbox.payload['result_hash'], expected_hash)
        self.assertEqual(invocation.outbox_event, outbox)

        # AgentRun DB STATE
        self.run.refresh_from_db()
        self.assertEqual(self.run.status, RunStatus.COMPLETED)

    def test_claim_and_execute_idempotency_replay(self):
        """
        Verify INVAR-03: Second invocation with same proposal_id returns cached result.
        No duplicate ToolInvocation or OutboxEvent is created, and domain service is not called again.
        """
        # 1. First execution
        res1 = claim_and_execute(
            proposal_id=self.proposal.id,
            idempotency_key="idem-key-replay-001",
            actor_context=self.actor_context,
        )
        self.assertFalse(res1['meta']['replayed'])
        self.assertEqual(self.domain_call_count, 1)

        # 2. Replay execution (INPUT: same proposal_id)
        res2 = claim_and_execute(
            proposal_id=self.proposal.id,
            idempotency_key="idem-key-replay-001",
            actor_context=self.actor_context,
        )

        # 2. OUTPUT: cached result
        self.assertTrue(res2['success'])
        self.assertEqual(res2['status'], LedgerStatus.COMPLETED)
        self.assertTrue(res2['meta']['replayed'])
        self.assertTrue(res2['meta']['cached'])
        self.assertEqual(res2['invocation_id'], res1['invocation_id'])
        self.assertEqual(res2['result_hash'], res1['result_hash'])
        # Domain service was NOT called a second time
        self.assertEqual(self.domain_call_count, 1)

        # 3. DB STATE: Exactly 1 invocation and 1 outbox event exist
        self.assertEqual(ToolInvocation.objects.filter(proposal=self.proposal).count(), 1)
        self.assertEqual(OutboxEvent.objects.filter(business_key=f"run:{self.run.id}:proposal:{self.proposal.id}").count(), 1)

    def test_unapproved_proposal_rejected(self):
        """
        Verify unapproved proposal cannot be claimed or executed.
        INPUT: Proposal in PROPOSED status
        OUTPUT: ProposalNotApproved exception raised
        DB STATE: No ToolInvocation created, status unchanged.
        """
        unapproved = ActionProposal.objects.create(
            run=self.run,
            tool_call_id='call-unapproved-test-01',
            action_key='mock_ledger_action',
            risk_tier=RiskTier.HIGH,
            status=ProposalStatus.PROPOSED,
        )

        with self.assertRaises(ProposalNotApproved):
            claim_and_execute(unapproved.id)

        # DB STATE
        unapproved.refresh_from_db()
        self.assertEqual(unapproved.status, ProposalStatus.PROPOSED)
        self.assertFalse(ToolInvocation.objects.filter(proposal=unapproved).exists())

    def test_active_claim_collision_raises_already_claimed(self):
        """
        Verify collision detection when another worker holds an active unexpired lease.
        INPUT: Active ToolInvocation with valid claim_expires_at in the future
        OUTPUT: AlreadyClaimed exception raised
        DB STATE: Lease remains untouched.
        """
        active_token = f"worker-token-{uuid.uuid4()}"
        ToolInvocation.objects.create(
            run=self.run,
            proposal=self.proposal,
            claim_token=active_token,
            claim_expires_at=timezone.now() + timedelta(seconds=45),
            status=LedgerStatus.CLAIMED,
        )

        with self.assertRaises(AlreadyClaimed):
            claim_and_execute(self.proposal.id)

        # DB STATE
        inv = ToolInvocation.objects.get(proposal=self.proposal)
        self.assertEqual(inv.claim_token, active_token)
        self.assertEqual(inv.status, LedgerStatus.CLAIMED)


class TestPhase04OutboxBaseline(TestCase):
    """
    Baseline snapshot of Phase 04 Transactional Outbox pattern, payload hashing, and worker leasing.
    """

    def setUp(self):
        self.dispatcher = DispatcherWorker(
            worker_id="test_worker_alpha",
            batch_size=5,
            lease_duration=30,
        )

    def test_outbox_payload_hashing_contract(self):
        """
        Verify canonical payload SHA-256 hash invariant on OutboxEvent.
        INPUT: Arbitrary structured payload dictionary
        OUTPUT: computed payload_hash matches hashlib.sha256(canonical_json_dumps(payload))
        DB STATE: OutboxEvent persisted with identical hash.
        """
        # 1. INPUT
        payload = {
            "entity": "deal",
            "deal_id": 90210,
            "stage": "NEGOTIATION",
            "amount": "50000.00",
            "tags": ["vip", "q4"],
        }
        expected_hash = hashlib.sha256(canonical_json_dumps(payload).encode('utf-8')).hexdigest()
        self.assertEqual(canonical_json_hash(payload), expected_hash)

        # 2. OUTPUT & 3. DB STATE
        event = OutboxEvent.objects.create(
            business_key="deal:90210:update",
            event_type="deal.updated",
            schema_version="1.0.0",
            producer="test_suite",
            payload=payload,
            payload_hash=expected_hash,
            status=OutboxStatus.PENDING,
        )

        saved_event = OutboxEvent.objects.get(event_id=event.event_id)
        self.assertEqual(saved_event.payload_hash, expected_hash)
        self.assertEqual(saved_event.status, OutboxStatus.PENDING)

    def test_outbox_worker_leasing_and_dispatch_lifecycle(self):
        """
        Verify OutboxEvent state transitions:
        PENDING -> LEASED (via fetch_and_lease_batch) -> PROCESSED (via dispatch_single_event)
        """
        # 1. INPUT: Create PENDING outbox event
        dispatched_events = []

        def custom_handler(evt):
            dispatched_events.append(evt.event_id)

        custom_dispatcher = DispatcherWorker(
            worker_id="worker_lifecycle_test",
            batch_size=5,
            lease_duration=30,
            handler=custom_handler,
        )

        event = OutboxEvent.objects.create(
            business_key="lifecycle:test:01",
            event_type="test.event",
            payload={"action": "test_lifecycle"},
            payload_hash=canonical_json_hash({"action": "test_lifecycle"}),
            status=OutboxStatus.PENDING,
            available_at=timezone.now() - timedelta(seconds=1),
        )

        # 2. LEASING (PENDING -> LEASED)
        leased_batch = custom_dispatcher.fetch_and_lease_batch(batch_size=1)
        self.assertEqual(len(leased_batch), 1)
        leased_event = leased_batch[0]
        self.assertEqual(leased_event.event_id, event.event_id)

        # DB STATE: LEASED
        event.refresh_from_db()
        self.assertEqual(event.status, OutboxStatus.LEASED)
        self.assertIsNotNone(event.lease_token)
        self.assertIsNotNone(event.lease_expires_at)
        self.assertGreater(event.lease_expires_at, timezone.now())

        # 3. DISPATCHING (LEASED -> PROCESSED)
        success = custom_dispatcher.dispatch_single_event(event)
        self.assertTrue(success)
        self.assertIn(event.event_id, dispatched_events)

        # DB STATE: PROCESSED
        event.refresh_from_db()
        self.assertEqual(event.status, OutboxStatus.PROCESSED)
        self.assertIsNotNone(event.processed_at)
        self.assertIsNone(event.lease_token)
        self.assertIsNone(event.lease_expires_at)

    def test_worker_leasing_concurrency_isolation(self):
        """
        Verify that once an event is leased by Worker 1, Worker 2 cannot re-lease it.
        """
        worker_1 = DispatcherWorker(worker_id="worker_one", lease_duration=60)
        worker_2 = DispatcherWorker(worker_id="worker_two", lease_duration=60)

        # 1. INPUT: Pending event
        event = OutboxEvent.objects.create(
            business_key="concurrency:test:01",
            event_type="test.concurrency",
            payload={"token": "concurrency_test"},
            payload_hash=canonical_json_hash({"token": "concurrency_test"}),
            status=OutboxStatus.PENDING,
            available_at=timezone.now() - timedelta(seconds=1),
        )

        # 2. Worker 1 leases the event
        batch_1 = worker_1.fetch_and_lease_batch(batch_size=10)
        self.assertEqual(len(batch_1), 1)
        self.assertEqual(batch_1[0].event_id, event.event_id)

        # 3. Worker 2 attempts to lease while Worker 1 lease is active
        batch_2 = worker_2.fetch_and_lease_batch(batch_size=10)
        self.assertEqual(len(batch_2), 0)

        # DB STATE: Remains leased to Worker 1
        event.refresh_from_db()
        self.assertEqual(event.status, OutboxStatus.LEASED)
