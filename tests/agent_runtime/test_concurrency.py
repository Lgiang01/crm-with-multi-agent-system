"""
Concurrency and Row Locking Tests for Execution Ledger (WP4).
Uses TransactionTestCase to execute real multithreaded transactions on PostgreSQL 16.

Verifies:
- Concurrent claim race: only 1 worker wins execution, others receive cached replay or AlreadyClaimed
- Double-click protection: second call returns cached result with meta.replayed=True
- select_for_update() locks ActionProposal row against concurrent modification
"""
import hashlib
import threading
import time
from typing import Any, Dict, List
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.db import connection, transaction
from django.db.utils import OperationalError
from django.test import TransactionTestCase

from agent_runtime.dispatcher import clear_domain_services, register_domain_service
from agent_runtime.ledger import (
    AlreadyClaimed,
    claim_and_execute,
)
from agent_runtime.models import (
    ActionProposal,
    AgentRelease,
    AgentRun,
    LedgerStatus,
    OutboxEvent,
    ProposalStatus,
    RiskTier,
    RunStatus,
    ToolInvocation,
)
from crm.services.dto import ActorContext

User = get_user_model()


class LedgerConcurrencyTestCase(TransactionTestCase):
    """Concurrency verification on PostgreSQL with real threads and row-level locks."""

    def setUp(self):
        clear_domain_services()
        Group.objects.get_or_create(name='co-workers')
        self.user = User.objects.create_user(
            username='concurrent_worker',
            password='testpassword123',
            email='concurrent_worker@example.com'
        )
        self.actor_context = ActorContext.from_user(self.user)
        self.release = AgentRelease.objects.create(
            name='Concurrency Test Release',
            version='v1.0.0-concurrency',
            is_active=True,
            allowed_capabilities=['operations', 'sales'],
            egress_allowlist=['https://example.com']
        )
        self.run = AgentRun.objects.create(
            actor=self.user,
            idempotency_key_hash=hashlib.sha256(b'concurrency-run-1').hexdigest(),
            context_hash=hashlib.sha256(b'context-payload').hexdigest(),
            release=self.release,
            status=RunStatus.PROPOSED
        )
        self.proposal = ActionProposal.objects.create(
            run=self.run,
            tool_call_id='call_concurrency_001',
            action_key='concurrent_slow_command',
            risk_tier=RiskTier.LOW,
            sanitized_input={'request_id': 202},
            status=ProposalStatus.APPROVED,
            approved_by=self.user
        )

    def tearDown(self):
        clear_domain_services()

    def test_concurrent_claim_race_only_one_worker_wins(self):
        """
        Simulate N worker threads simultaneously claiming the exact same ActionProposal.
        Domain service introduces simulated execution latency (0.05s) to guarantee race condition.

        Invariants verified:
        - Exactly 1 thread executes the domain service (meta.replayed=False).
        - Concurrent threads either receive cached result (meta.replayed=True) or AlreadyClaimed.
        - Exactly 1 ToolInvocation is persisted in COMPLETED status.
        - Exactly 1 OutboxEvent is created in DB.
        """
        execution_count = 0
        execution_lock = threading.Lock()

        def slow_domain_service(actor, payload):
            nonlocal execution_count
            with execution_lock:
                execution_count += 1
            # Simulate real work while holding transaction lock
            time.sleep(0.05)
            return {
                'success': True,
                'deal_id': 9901,
                'request_id': payload.get('request_id'),
            }

        register_domain_service('concurrent_slow_command', slow_domain_service)

        num_threads = 4
        barrier = threading.Barrier(num_threads)
        results: List[Dict[str, Any]] = []
        errors: List[Exception] = []
        threads_lock = threading.Lock()

        def worker_target(worker_id: int):
            # Close connection so thread gets its own PostgreSQL connection
            connection.close()
            try:
                # Synchronize start across all threads
                barrier.wait(timeout=5)
                res = claim_and_execute(
                    proposal_id=self.proposal.id,
                    idempotency_key=f'idem-worker-{worker_id}',
                    actor_context=self.actor_context
                )
                with threads_lock:
                    results.append(res)
            except AlreadyClaimed as err:
                with threads_lock:
                    errors.append(err)
            except Exception as exc:
                with threads_lock:
                    errors.append(exc)
            finally:
                connection.close()

        threads = [
            threading.Thread(target=worker_target, args=(i,))
            for i in range(num_threads)
        ]

        for t in threads:
            t.start()
        for t in threads:
            t.join(timeout=10)

        # Ensure all threads completed
        total_responses = len(results) + len(errors)
        self.assertEqual(total_responses, num_threads, f"Expected {num_threads} responses, got {total_responses}")

        # Check domain service execution count: MUST be exactly 1!
        self.assertEqual(execution_count, 1, f"Domain service was executed {execution_count} times, expected exactly 1!")

        # Exactly 1 thread got meta.replayed=False
        fresh_executions = [r for r in results if not r['meta']['replayed']]
        self.assertEqual(len(fresh_executions), 1, "Expected exactly 1 worker to execute fresh claim")

        # Any other successful threads got cached result with meta.replayed=True
        cached_replays = [r for r in results if r['meta']['replayed']]
        for rep in cached_replays:
            self.assertEqual(rep['result']['deal_id'], 9901)
            self.assertEqual(rep['invocation_id'], fresh_executions[0]['invocation_id'])

        # DB checks: exactly 1 ToolInvocation and 1 OutboxEvent
        self.assertEqual(ToolInvocation.objects.filter(proposal=self.proposal).count(), 1)
        inv = ToolInvocation.objects.get(proposal=self.proposal)
        self.assertEqual(inv.status, LedgerStatus.COMPLETED)
        self.assertEqual(inv.result_payload['deal_id'], 9901)

        self.assertEqual(OutboxEvent.objects.filter(business_key__contains=str(self.proposal.id)).count(), 1)

    def test_double_click_protection_cached_result(self):
        """
        Verify fast double-click protection:
        Worker 1 claims and executes.
        Worker 2 immediately requests with same proposal_id.
        Worker 2 receives cached result with meta.replayed=True.
        """
        call_times = []

        def quick_service(actor, payload):
            call_times.append(time.time())
            return {'success': True, 'deal_id': 777}

        register_domain_service('concurrent_slow_command', quick_service)

        res1 = claim_and_execute(self.proposal.id, idempotency_key='click-1')
        self.assertFalse(res1['meta']['replayed'])
        self.assertEqual(res1['result']['deal_id'], 777)

        res2 = claim_and_execute(self.proposal.id, idempotency_key='click-2')
        self.assertTrue(res2['meta']['replayed'])
        self.assertEqual(res2['result']['deal_id'], 777)
        self.assertEqual(res1['invocation_id'], res2['invocation_id'])
        self.assertEqual(len(call_times), 1)

    def test_select_for_update_row_locking(self):
        """
        Verify that select_for_update() enforces row-level exclusive lock on PostgreSQL.
        Thread 1 holds lock on ActionProposal.
        Thread 2 attempts select_for_update(nowait=True) on the same row and must fail with OperationalError.
        """
        lock_acquired_event = threading.Event()
        release_lock_event = threading.Event()
        thread2_error: List[Exception] = []

        def thread1_holder():
            connection.close()
            with transaction.atomic():
                # Acquire exclusive row lock
                prop = ActionProposal.objects.select_for_update().get(id=self.proposal.id)
                lock_acquired_event.set()
                # Hold the lock until told to release
                release_lock_event.wait(timeout=5)
            connection.close()

        def thread2_attempter():
            connection.close()
            lock_acquired_event.wait(timeout=5)
            try:
                with transaction.atomic():
                    # Attempt nowait lock on the same row; should raise OperationalError in PostgreSQL
                    ActionProposal.objects.select_for_update(nowait=True).get(id=self.proposal.id)
            except OperationalError as err:
                thread2_error.append(err)
            except Exception as exc:
                thread2_error.append(exc)
            finally:
                release_lock_event.set()
                connection.close()

        t1 = threading.Thread(target=thread1_holder)
        t2 = threading.Thread(target=thread2_attempter)

        t1.start()
        t2.start()

        t1.join(timeout=10)
        t2.join(timeout=10)

        self.assertEqual(len(thread2_error), 1, "Thread 2 should have encountered an OperationalError due to row lock")
        self.assertIsInstance(thread2_error[0], OperationalError)
