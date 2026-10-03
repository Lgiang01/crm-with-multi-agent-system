import datetime
import io
import threading
import uuid
from django.core.management import call_command
from django.db import connection, transaction
from django.test import TestCase, TransactionTestCase
from django.utils import timezone

from agent_runtime.models.enums import OutboxStatus
from agent_runtime.models.outbox_event import OutboxEvent
from agent_runtime.outbox import (
    DispatcherWorker,
    LeaseInfo,
    SafeLeasing,
    ZombieLeaseRecovery,
    clear_handlers,
    compute_backoff_delay,
    register_handler,
)


class SafeLeasingTestCase(TestCase):
    """Unit tests for SafeLeasing token generation and expiration calculation."""

    def setUp(self):
        self.leasing = SafeLeasing(default_duration_seconds=45)

    def test_generate_token_uniqueness_and_length(self):
        token1 = self.leasing.generate_token(worker_id="worker-node-1")
        token2 = self.leasing.generate_token(worker_id="worker-node-1")
        token3 = self.leasing.generate_token(worker_id=None)

        self.assertNotEqual(token1, token2)
        self.assertNotEqual(token1, token3)
        self.assertTrue(token1.startswith("worker-node-1_"))
        self.assertLessEqual(len(token1), 64)
        self.assertLessEqual(len(token2), 64)
        self.assertLessEqual(len(token3), 64)

    def test_compute_expiration(self):
        before = timezone.now()
        exp = self.leasing.compute_expiration(duration_seconds=30)
        after = timezone.now()

        expected_min = before + datetime.timedelta(seconds=29)
        expected_max = after + datetime.timedelta(seconds=31)
        self.assertGreaterEqual(exp, expected_min)
        self.assertLessEqual(exp, expected_max)

    def test_create_lease_and_is_expired(self):
        lease: LeaseInfo = self.leasing.create_lease(duration_seconds=60, worker_id="test_worker")
        self.assertFalse(self.leasing.is_expired(lease.expires_at))
        self.assertTrue(self.leasing.is_expired(None))

        past = timezone.now() - datetime.timedelta(seconds=5)
        self.assertTrue(self.leasing.is_expired(past))


class BackoffJitterTestCase(TestCase):
    """Exhaustive tests for exponential backoff calculation and jitter bounds."""

    def test_deterministic_exponential_progression_without_jitter(self):
        base = 2.0
        max_d = 300.0

        self.assertEqual(compute_backoff_delay(0, base, max_d, jitter=False), 0.0)
        self.assertEqual(compute_backoff_delay(1, base, max_d, jitter=False), 2.0)
        self.assertEqual(compute_backoff_delay(2, base, max_d, jitter=False), 4.0)
        self.assertEqual(compute_backoff_delay(3, base, max_d, jitter=False), 8.0)
        self.assertEqual(compute_backoff_delay(4, base, max_d, jitter=False), 16.0)
        self.assertEqual(compute_backoff_delay(5, base, max_d, jitter=False), 32.0)
        self.assertEqual(compute_backoff_delay(6, base, max_d, jitter=False), 64.0)
        self.assertEqual(compute_backoff_delay(7, base, max_d, jitter=False), 128.0)
        self.assertEqual(compute_backoff_delay(8, base, max_d, jitter=False), 256.0)
        # Cap at max_delay
        self.assertEqual(compute_backoff_delay(9, base, max_d, jitter=False), 300.0)
        self.assertEqual(compute_backoff_delay(15, base, max_d, jitter=False), 300.0)

    def test_jitter_within_expected_bounds_and_has_variance(self):
        base = 2.0
        max_d = 300.0
        retry_count = 3  # raw = 8.0s, jitter range = [4.0, 8.0]

        samples = [
            compute_backoff_delay(retry_count, base, max_d, jitter=True)
            for _ in range(50)
        ]

        for s in samples:
            self.assertGreaterEqual(s, 4.0)
            self.assertLessEqual(s, 8.0)

        # Check there is variance (samples are not all equal)
        unique_samples = set(samples)
        self.assertGreater(len(unique_samples), 10)

    def test_jitter_capped_at_max_delay(self):
        samples = [
            compute_backoff_delay(retry_count=12, base_delay=2.0, max_delay=300.0, jitter=True)
            for _ in range(30)
        ]
        for s in samples:
            self.assertLessEqual(s, 300.0)
            self.assertGreaterEqual(s, 150.0)


class ZombieLeaseRecoveryTestCase(TestCase):
    """Test ZombieLeaseRecovery reclaiming stale worker leases."""

    def setUp(self):
        self.now = timezone.now()

    def test_recovers_expired_lease_and_resets_to_pending(self):
        # 1. Expired zombie event
        zombie = OutboxEvent.objects.create(
            business_key="order:1001",
            event_type="order.placed",
            status=OutboxStatus.LEASED,
            lease_token="crashed_worker_token",
            lease_expires_at=self.now - datetime.timedelta(seconds=20),
            retry_count=0,
            available_at=self.now - datetime.timedelta(minutes=2)
        )
        # 2. Active lease event (must NOT be touched)
        active = OutboxEvent.objects.create(
            business_key="order:1002",
            event_type="order.placed",
            status=OutboxStatus.LEASED,
            lease_token="healthy_worker_token",
            lease_expires_at=self.now + datetime.timedelta(seconds=90),
            retry_count=0
        )
        # 3. Normal pending event (must NOT be touched)
        pending = OutboxEvent.objects.create(
            business_key="order:1003",
            event_type="order.placed",
            status=OutboxStatus.PENDING,
            retry_count=0
        )

        recovery = ZombieLeaseRecovery(max_retries=5, base_delay=2.0, max_delay=300.0)
        res = recovery.recover_zombies()

        self.assertEqual(res.recovered_count, 1)
        self.assertEqual(res.dead_letter_count, 0)
        self.assertEqual(res.total_inspected, 1)

        zombie.refresh_from_db()
        self.assertEqual(zombie.status, OutboxStatus.PENDING)
        self.assertEqual(zombie.retry_count, 1)
        self.assertIsNone(zombie.lease_token)
        self.assertIsNone(zombie.lease_expires_at)
        self.assertGreater(zombie.available_at, self.now)
        self.assertIn("Zombie lease expired (worker crash recovery)", zombie.error_log)

        # Active event intact
        active.refresh_from_db()
        self.assertEqual(active.status, OutboxStatus.LEASED)
        self.assertEqual(active.lease_token, "healthy_worker_token")
        self.assertEqual(active.retry_count, 0)

        # Pending event intact
        pending.refresh_from_db()
        self.assertEqual(pending.status, OutboxStatus.PENDING)
        self.assertEqual(pending.retry_count, 0)

    def test_zombie_escalates_to_dead_letter_after_max_retries(self):
        zombie = OutboxEvent.objects.create(
            business_key="order:1004",
            event_type="order.placed",
            status=OutboxStatus.LEASED,
            lease_token="repeatedly_crashed_worker",
            lease_expires_at=self.now - datetime.timedelta(seconds=10),
            retry_count=4  # Will reach 5 on next recovery
        )

        recovery = ZombieLeaseRecovery(max_retries=5)
        res = recovery.recover_zombies()

        self.assertEqual(res.recovered_count, 0)
        self.assertEqual(res.dead_letter_count, 1)

        zombie.refresh_from_db()
        self.assertEqual(zombie.status, OutboxStatus.DEAD_LETTER)
        self.assertEqual(zombie.retry_count, 5)
        self.assertIsNone(zombie.lease_token)
        self.assertIsNone(zombie.lease_expires_at)
        self.assertIn("Reached max retries (5). Transitioned to DEAD_LETTER", zombie.error_log)


class DispatcherWorkerTestCase(TestCase):
    """Test DispatcherWorker batch execution, retry handling, and dead-letter logic."""

    def setUp(self):
        clear_handlers()

    def tearDown(self):
        clear_handlers()

    def test_dispatch_success_marks_processed(self):
        dispatched_events = []

        def sample_handler(evt):
            dispatched_events.append(evt.event_id)

        event = OutboxEvent.objects.create(
            business_key="run:2001",
            event_type="agent.completed",
            payload={"run_id": "2001"},
            status=OutboxStatus.PENDING,
            available_at=timezone.now() - datetime.timedelta(seconds=1)
        )

        worker = DispatcherWorker(handler=sample_handler, batch_size=10)
        batch_res = worker.process_batch()

        self.assertEqual(batch_res.total_fetched, 1)
        self.assertEqual(batch_res.processed_count, 1)
        self.assertEqual(batch_res.failed_count, 0)
        self.assertEqual(batch_res.dead_letter_count, 0)
        self.assertEqual(dispatched_events, [event.event_id])

        event.refresh_from_db()
        self.assertEqual(event.status, OutboxStatus.PROCESSED)
        self.assertIsNotNone(event.processed_at)
        self.assertIsNone(event.lease_token)
        self.assertIsNone(event.lease_expires_at)

    def test_dispatch_failure_applies_backoff_and_resets_to_pending(self):
        def failing_handler(evt):
            raise ConnectionError("Downstream CRM webhook timed out")

        event = OutboxEvent.objects.create(
            business_key="run:2002",
            event_type="agent.step_failed",
            status=OutboxStatus.PENDING,
            retry_count=1,
            available_at=timezone.now() - datetime.timedelta(seconds=5)
        )

        worker = DispatcherWorker(handler=failing_handler, max_retries=5)
        batch_res = worker.process_batch()

        self.assertEqual(batch_res.total_fetched, 1)
        self.assertEqual(batch_res.processed_count, 0)
        self.assertEqual(batch_res.failed_count, 1)
        self.assertEqual(batch_res.dead_letter_count, 0)

        event.refresh_from_db()
        self.assertEqual(event.status, OutboxStatus.PENDING)
        self.assertEqual(event.retry_count, 2)
        self.assertIsNone(event.lease_token)
        self.assertIsNone(event.lease_expires_at)
        self.assertGreater(event.available_at, timezone.now())
        self.assertIn("Downstream CRM webhook timed out", event.error_log)

    def test_transitions_to_dead_letter_after_5_failed_attempts(self):
        """Verify event is moved to DEAD_LETTER when retry_count reaches max_retries (5)."""
        def fatal_handler(evt):
            raise ValueError("Unrecoverable downstream payload error")

        event = OutboxEvent.objects.create(
            business_key="run:2003",
            event_type="proposal.approved",
            status=OutboxStatus.PENDING,
            retry_count=4,  # Attempt 5 will trigger DEAD_LETTER
            available_at=timezone.now() - datetime.timedelta(seconds=1)
        )

        worker = DispatcherWorker(handler=fatal_handler, max_retries=5)
        batch_res = worker.process_batch()

        self.assertEqual(batch_res.total_fetched, 1)
        self.assertEqual(batch_res.processed_count, 0)
        self.assertEqual(batch_res.failed_count, 0)
        self.assertEqual(batch_res.dead_letter_count, 1)

        event.refresh_from_db()
        self.assertEqual(event.status, OutboxStatus.DEAD_LETTER)
        self.assertEqual(event.retry_count, 5)
        self.assertIsNone(event.lease_token)
        self.assertIsNone(event.lease_expires_at)
        self.assertIn("Reached max retries (5). Moved to DEAD_LETTER", event.error_log)
        self.assertIn("Unrecoverable downstream payload error", event.error_log)

    def test_ignores_events_with_future_available_at(self):
        OutboxEvent.objects.create(
            business_key="future:001",
            event_type="test.future",
            status=OutboxStatus.PENDING,
            available_at=timezone.now() + datetime.timedelta(minutes=10)
        )

        worker = DispatcherWorker(batch_size=10)
        batch_res = worker.process_batch()
        self.assertEqual(batch_res.total_fetched, 0)


class ConcurrencySafeLeasingTestCase(TransactionTestCase):
    """
    Integration tests on PostgreSQL verifying select_for_update(skip_locked=True)
    allows concurrent workers to lease disjoint event batches without blocking.
    """

    def test_concurrent_workers_skip_locked_without_blocking(self):
        # Create 10 pending events
        events = [
            OutboxEvent.objects.create(
                business_key=f"concurrent:{i}",
                event_type="concurrent.test",
                status=OutboxStatus.PENDING,
                available_at=timezone.now() - datetime.timedelta(seconds=10)
            )
            for i in range(10)
        ]
        created_ids = {e.event_id for e in events}

        worker1_acquired = []
        worker2_acquired = []
        worker1_holding = threading.Event()
        worker2_finished = threading.Event()
        errors = []

        def worker1_job():
            try:
                # Open separate DB connection in thread
                with transaction.atomic():
                    w1 = DispatcherWorker(worker_id="worker_1", batch_size=5)
                    batch1 = w1.fetch_and_lease_batch()
                    worker1_acquired.extend([e.event_id for e in batch1])

                    # Signal Worker 2 that Worker 1 is holding its lease locks
                    worker1_holding.set()
                    # Wait for Worker 2 to complete its fetch before committing
                    worker2_finished.wait(timeout=10.0)
            except Exception as e:
                errors.append(f"Worker 1 error: {e}")
            finally:
                connection.close()

        def worker2_job():
            try:
                # Wait until Worker 1 has locked its batch
                worker1_holding.wait(timeout=10.0)

                with transaction.atomic():
                    w2 = DispatcherWorker(worker_id="worker_2", batch_size=5)
                    # skip_locked=True must immediately skip Worker 1's rows and grab remaining 5
                    batch2 = w2.fetch_and_lease_batch()
                    worker2_acquired.extend([e.event_id for e in batch2])
            except Exception as e:
                errors.append(f"Worker 2 error: {e}")
            finally:
                worker2_finished.set()
                connection.close()

        t1 = threading.Thread(target=worker1_job)
        t2 = threading.Thread(target=worker2_job)

        t1.start()
        t2.start()

        t1.join(timeout=15.0)
        t2.join(timeout=15.0)

        self.assertEqual(errors, [], f"Encountered concurrency errors: {errors}")
        self.assertEqual(len(worker1_acquired), 5)
        self.assertEqual(len(worker2_acquired), 5)

        set1 = set(worker1_acquired)
        set2 = set(worker2_acquired)

        # Invariant: Disjoint sets, no overlapping leases
        intersection = set1.intersection(set2)
        self.assertEqual(
            len(intersection),
            0,
            f"Workers must acquire disjoint sets, found overlap: {intersection}"
        )

        # Invariant: All 10 created events were processed
        union = set1.union(set2)
        self.assertEqual(union, created_ids)


class ManagementCommandTestCase(TestCase):
    """Test run_outbox_dispatcher management command execution."""

    def test_run_outbox_dispatcher_once_processes_events(self):
        for i in range(3):
            OutboxEvent.objects.create(
                business_key=f"cmd:{i}",
                event_type="cmd.execution",
                payload={"index": i},
                status=OutboxStatus.PENDING,
                available_at=timezone.now() - datetime.timedelta(seconds=5)
            )

        out = io.StringIO()
        call_command(
            'run_outbox_dispatcher',
            once=True,
            lease_duration=60,
            batch_size=20,
            stdout=out
        )

        output = out.getvalue()
        self.assertIn("Starting Outbox Dispatcher (once=True", output)
        self.assertIn("Outbox Dispatcher cycle complete", output)
        self.assertIn("processed=3", output)

        # Verify all events are marked PROCESSED
        processed_count = OutboxEvent.objects.filter(
            business_key__startswith="cmd:",
            status=OutboxStatus.PROCESSED
        ).count()
        self.assertEqual(processed_count, 3)
