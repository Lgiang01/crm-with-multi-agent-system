"""
Concurrent Approval Tests for ApprovalService (WP3).
Uses TransactionTestCase to execute multithreaded transactions on PostgreSQL.
Verifies INVAR-03 and row-locking concurrency isolation:
- test_concurrent_chiefs_only_one_wins
- test_concurrent_double_click_safety
"""

import hashlib
import threading
import time
from typing import Any, Dict, List
from unittest.mock import MagicMock

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.db import connection
from django.test import TransactionTestCase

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
    ProposalStatus,
    RiskTier,
    RunStatus,
    ToolInvocation,
)
from agent_runtime.services import (
    AlreadyClaimed,
    ApprovalService,
)
from common.models import Department

User = get_user_model()


class ConcurrentApprovalTestCase(TransactionTestCase):
    """Multithreaded concurrency tests against real PostgreSQL row locks."""

    def setUp(self):
        clear_domain_services()

        Group.objects.get_or_create(name='co-workers')
        self.chiefs_group, _ = Group.objects.get_or_create(name='chiefs')
        self.dept = Department.objects.create(name='Concurrent Dept')

        # Create 2 Chiefs in the same department
        self.chief_1 = User.objects.create_user(
            username='chief_thread_1',
            password='testpassword123',
            email='chief1@example.com'
        )
        self.chief_1.groups.add(self.chiefs_group, self.dept)

        self.chief_2 = User.objects.create_user(
            username='chief_thread_2',
            password='testpassword123',
            email='chief2@example.com'
        )
        self.chief_2.groups.add(self.chiefs_group, self.dept)

        self.release = AgentRelease.objects.create(
            name='Concurrent Approval Agent',
            version='v1.0.0',
            is_active=True,
            allowed_capabilities=['operations'],
        )

        self.run = AgentRun.objects.create(
            actor=self.chief_1,
            department=self.dept,
            idempotency_key_hash=hashlib.sha256(b'concurrent-run-key').hexdigest(),
            status=RunStatus.WAITING_HUMAN,
            release=self.release,
        )

        self.proposal = ActionProposal.objects.create(
            run=self.run,
            tool_call_id='call_concurrent_approval_01',
            action_key='concurrent_approval_action',
            risk_tier=RiskTier.HIGH,
            sanitized_input={'deal_id': 8801, 'stage': 'NEGOTIATION'},
            status=ProposalStatus.PROPOSED,
            revision=1,
        )

    def tearDown(self):
        clear_domain_services()

    def test_concurrent_chiefs_only_one_wins(self):
        """
        Two Chiefs in the same department simultaneously attempt to approve the exact same proposal.
        The domain service simulates 50ms processing latency to enforce a race condition.

        Invariants verified:
        - Exactly ONE chief executes the domain service (call_count == 1).
        - The competing chief receives the cached replay result (meta.replayed=True) or AlreadyClaimed.
        - Exactly ONE ToolInvocation is created in COMPLETED status.
        - Exactly ONE OutboxEvent is created.
        - Proposal status is EXECUTED.
        """
        execution_count = 0
        execution_lock = threading.Lock()

        def slow_domain_action(actor, payload):
            nonlocal execution_count
            with execution_lock:
                execution_count += 1
            # Simulate work under transaction lock
            time.sleep(0.05)
            return {
                'success': True,
                'deal_id': payload.get('deal_id'),
                'stage': payload.get('stage'),
                'execution_count': execution_count,
            }

        register_domain_service('concurrent_approval_action', slow_domain_action)

        num_threads = 2
        barrier = threading.Barrier(num_threads)
        results: List[Dict[str, Any]] = []
        errors: List[Exception] = []
        lock = threading.Lock()

        chiefs = [self.chief_1, self.chief_2]

        def chief_worker(idx: int):
            chief = chiefs[idx]
            mock_sidecar = MagicMock()
            service = ApprovalService(sidecar_client=mock_sidecar)

            # Close connection so thread gets dedicated DB connection
            connection.close()
            try:
                barrier.wait(timeout=5)
                res = service.approve(
                    proposal_id=self.proposal.id,
                    actor=chief,
                    expected_revision=1,
                    idempotency_key=f'idem-chief-{idx}',
                )
                with lock:
                    results.append(res)
            except AlreadyClaimed as err:
                with lock:
                    errors.append(err)
            except Exception as exc:
                with lock:
                    errors.append(exc)
            finally:
                connection.close()

        threads = [
            threading.Thread(target=chief_worker, args=(i,))
            for i in range(num_threads)
        ]

        for t in threads:
            t.start()
        for t in threads:
            t.join(timeout=10)

        # Invariant 1: Exactly 1 domain execution occurred
        self.assertEqual(execution_count, 1, f"Expected 1 execution, got {execution_count}")

        # Invariant 2: Total successful responses + AlreadyClaimed equals total threads
        total_handled = len(results) + len(errors)
        self.assertEqual(total_handled, num_threads)

        # Invariant 3: Exactly 1 fresh execution (replayed=False) among results
        fresh_executions = [r for r in results if not r.get('meta', {}).get('replayed', False)]
        self.assertEqual(len(fresh_executions), 1, "Exactly one thread must get fresh execution")

        # Invariant 4: Exactly 1 ToolInvocation in COMPLETED status
        inv_count = ToolInvocation.objects.filter(proposal=self.proposal, status=LedgerStatus.COMPLETED).count()
        self.assertEqual(inv_count, 1)

        # Invariant 5: Exactly 1 OutboxEvent for this proposal
        outbox_count = OutboxEvent.objects.filter(
            event_type='proposal.executed',
            payload__proposal_id=str(self.proposal.id),
        ).count()
        self.assertEqual(outbox_count, 1)

        # Invariant 6: Proposal status in DB is EXECUTED
        self.proposal.refresh_from_db()
        self.assertEqual(self.proposal.status, ProposalStatus.EXECUTED)

    def test_concurrent_double_click_safety(self):
        """
        Fast double-click by the same Chief on PostgreSQL.
        Both threads call approve concurrently: only 1 domain execution occurs.
        """
        execution_count = 0
        execution_lock = threading.Lock()

        def slow_action(actor, payload):
            nonlocal execution_count
            with execution_lock:
                execution_count += 1
            time.sleep(0.04)
            return {'success': True, 'deal_id': payload.get('deal_id')}

        register_domain_service('concurrent_approval_action', slow_action)

        num_threads = 2
        barrier = threading.Barrier(num_threads)
        results: List[Dict[str, Any]] = []
        lock = threading.Lock()

        def double_click_worker(worker_id: int):
            mock_sidecar = MagicMock()
            service = ApprovalService(sidecar_client=mock_sidecar)
            connection.close()
            try:
                barrier.wait(timeout=5)
                res = service.approve(
                    proposal_id=self.proposal.id,
                    actor=self.chief_1,
                    idempotency_key='fast-double-click-key',
                )
                with lock:
                    results.append(res)
            finally:
                connection.close()

        threads = [
            threading.Thread(target=double_click_worker, args=(i,))
            for i in range(num_threads)
        ]

        for t in threads:
            t.start()
        for t in threads:
            t.join(timeout=10)

        self.assertEqual(execution_count, 1)
        self.assertEqual(len(results), 2)
        replayed_count = sum(1 for r in results if r.get('meta', {}).get('replayed', False))
        fresh_count = sum(1 for r in results if not r.get('meta', {}).get('replayed', False))
        self.assertEqual(fresh_count, 1)
        self.assertEqual(replayed_count, 1)
