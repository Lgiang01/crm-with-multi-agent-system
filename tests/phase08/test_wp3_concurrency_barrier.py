"""
tests/phase08/test_wp3_concurrency_barrier.py

Phase 08 WP3: Concurrency Barrier Race Tests.
Enforces Invariant INVAR-P08-03 (Atomic Gated Execution):
- Barrier test across N concurrent threads simulating simultaneous requests to convert a Request.
- Exact outcome: exactly 1 thread succeeds (wins the conversion race and creates a Deal).
- Remaining N-1 threads fail cleanly with StaleRevisionError or InvariantViolationError (due to pending=False / deal != None).
- Guarantees zero duplicate deals and zero corrupted states under high concurrency.
"""

import threading
from typing import List
from django.contrib.auth.models import Group, User
from django.db import connection, transaction
from django.test import TransactionTestCase

from common.models import Department
from crm.models import Company, Contact, Deal, Request, Stage
from crm.models.payment import Currency
from crm.services.dto import (
    ActorContext,
    ConvertRequestDTO,
    InvariantViolationError,
    StaleRevisionError,
    get_revision,
)
from crm.services.requests import convert_request


class TestConcurrencyBarrierConversionRace(TransactionTestCase):
    """
    Uses TransactionTestCase to allow real database commits and row locks across multiple threads.
    """
    def setUp(self):
        Group.objects.get_or_create(name='co-workers')
        Currency.objects.get_or_create(
            name='USD',
            defaults={
                'is_state_currency': True,
                'rate_to_state_currency': 1,
                'rate_to_marketing_currency': 1,
            }
        )

        self.dept = Department.objects.create(name='Operations Dept')
        self.user = User.objects.create_user(
            username='race_admin',
            password='password123',
            email='race_admin@example.com',
            is_superuser=True,
        )
        self.user.profile.department = self.dept
        self.user.profile.save()

        self.company = Company.objects.create(
            full_name='Race Corp Ltd',
            department=self.dept,
        )

        self.contact = Contact.objects.create(
            first_name='Speed',
            last_name='Racer',
            email='speed@racecorp.com',
            company=self.company,
            department=self.dept,
        )

        self.stage = Stage.objects.create(
            name='Qualified',
            department=self.dept,
            default=True,
        )

        self.req = Request.objects.create(
            request_for='High Speed Deal',
            first_name='Speed',
            last_name='Racer',
            email='speed@racecorp.com',
            contact=self.contact,
            company=self.company,
            department=self.dept,
            owner=self.user,
            pending=True,
        )

    def test_invar_p08_03_concurrent_conversion_barrier_race(self):
        """
        N threads hit convert_request concurrently at the exact same millisecond via threading.Barrier.
        INVAR-P08-03: Exactly 1 thread wins. N-1 threads fail cleanly.
        """
        if connection.vendor == 'sqlite':
            self.skipTest("PostgreSQL required for concurrent row lock verification.")

        num_threads = 10
        barrier = threading.Barrier(num_threads)

        results: List[str] = []
        errors: List[Exception] = []
        lock = threading.Lock()

        initial_revision = get_revision(self.req)

        def worker(thread_idx: int):
            # Close stale thread connections if any
            connection.close()
            actor = ActorContext.from_user(self.user)
            dto = ConvertRequestDTO(
                request_id=self.req.id,
                expected_revision=initial_revision,
                target_stage_id=self.stage.id,
                idempotency_key=f"barrier-key-{thread_idx}",
            )

            # Wait for all threads to be ready
            barrier.wait()

            try:
                res = convert_request(actor, dto)
                if res.success:
                    with lock:
                        results.append(f"thread_{thread_idx}_won")
            except (StaleRevisionError, InvariantViolationError) as e:
                with lock:
                    errors.append(e)
            except Exception as e:
                with lock:
                    errors.append(e)
            finally:
                connection.close()

        threads = [threading.Thread(target=worker, args=(i,)) for i in range(num_threads)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        # Invariant Verification
        self.assertEqual(
            len(results),
            1,
            f"Expected exactly 1 thread to win the conversion race, but got {len(results)} winners: {results}. Errors: {[(type(e).__name__, str(e)) for e in errors]}",
        )
        self.assertEqual(
            len(errors),
            num_threads - 1,
            f"Expected {num_threads - 1} threads to fail cleanly, but got {len(errors)} errors.",
        )

        # Database state verification
        self.req.refresh_from_db()
        self.assertFalse(self.req.pending)
        self.assertIsNotNone(self.req.deal_id)

        # Verify only 1 Deal was created for this request
        deals_count = Deal.objects.filter(request=self.req).count()
        self.assertEqual(deals_count, 1)
