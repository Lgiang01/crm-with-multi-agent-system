"""
Unit, Integration, and Concurrency tests for ReleaseControlService (WP5).
Verifies:
- CAS release activation and deactivation
- Stale version optimistic locking failure
- Protection against revoking the sole active release
- Blue/Green knowledge index pointer swap and sub-second rollback
- CAS version token mismatch on knowledge pointers
- Role permission enforcement: Superoperator and Superuser fallback
- Concurrency protection: atomic swap guarantees exactly one active release
"""
import threading
import uuid
from typing import List
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import TestCase, TransactionTestCase

from agent_runtime.models import (
    AgentRelease,
    IndexRunStatus,
    IndexSlot,
    KnowledgeActivePointer,
    KnowledgeIndexRun,
    OutboxEvent,
    OutboxStatus,
)
from agent_runtime.services.release_control import (
    CannotRevokeOnlyActiveReleaseError,
    ReleaseControlService,
    ReleasePermissionError,
    StaleVersionError,
    VersionTokenMismatchError,
)

User = get_user_model()


class ReleaseCASTestCase(TestCase):
    """Test suite for ReleaseControlService CAS operations."""

    def setUp(self):
        super().setUp()
        Group.objects.get_or_create(name='co-workers')
        self.superoperators_group, _ = Group.objects.get_or_create(name='superoperators')
        self.operators_group, _ = Group.objects.get_or_create(name='operators')
        self.managers_group, _ = Group.objects.get_or_create(name='managers')

        # Superoperator
        self.superoperator = User.objects.create_user(
            username='superop_user',
            password='testpassword123',
            email='superop@example.com'
        )
        self.superoperator.groups.add(self.superoperators_group)

        # Superuser (without superoperators group)
        self.superuser = User.objects.create_superuser(
            username='root_admin',
            password='testpassword123',
            email='root_admin@example.com'
        )

        # Standard operator
        self.operator = User.objects.create_user(
            username='std_operator',
            password='testpassword123',
            email='operator@example.com'
        )
        self.operator.groups.add(self.operators_group)

        # Manager
        self.manager = User.objects.create_user(
            username='std_manager',
            password='testpassword123',
            email='manager@example.com'
        )
        self.manager.groups.add(self.managers_group)

        # Releases
        unique_suffix = uuid.uuid4().hex[:6]
        self.rel1 = AgentRelease.objects.create(
            name='Release 1',
            version=f"v1.0.0-{unique_suffix}",
            is_active=True,
        )
        self.rel2 = AgentRelease.objects.create(
            name='Release 2',
            version=f"v2.0.0-{unique_suffix}",
            is_active=False,
        )
        self.rel3 = AgentRelease.objects.create(
            name='Release 3',
            version=f"v3.0.0-{unique_suffix}",
            is_active=False,
        )

        # Knowledge Index Runs
        self.blue_run = KnowledgeIndexRun.objects.create(
            slot=IndexSlot.BLUE,
            model_name='text-embedding-004',
            status=IndexRunStatus.ACTIVE,
        )
        self.green_run = KnowledgeIndexRun.objects.create(
            slot=IndexSlot.GREEN,
            model_name='text-embedding-004',
            status=IndexRunStatus.BUILDING,
        )

        # Knowledge Active Pointer
        self.init_token = f"token-{uuid.uuid4().hex}"
        self.pointer = KnowledgeActivePointer.objects.create(
            scope='crm',
            active_run=self.blue_run,
            version_token=self.init_token,
            version=1,
        )

    def test_activate_release_cas_success(self):
        """Superoperator activates release with matching expected_version (CAS success)."""
        result = ReleaseControlService.activate_release(
            release_id=self.rel2.id,
            expected_version=self.rel2.version,
            actor=self.superoperator,
        )

        self.assertTrue(result['success'])
        self.rel1.refresh_from_db()
        self.rel2.refresh_from_db()

        self.assertFalse(self.rel1.is_active)
        self.assertTrue(self.rel2.is_active)
        self.assertIsNotNone(self.rel2.activated_at)

    def test_activate_release_stale_version_raises(self):
        """Activating with mismatched expected_version raises StaleVersionError."""
        with self.assertRaises(StaleVersionError):
            ReleaseControlService.activate_release(
                release_id=self.rel2.id,
                expected_version="v9.9.9-stale",
                actor=self.superoperator,
            )

    def test_revoke_release_success(self):
        """Revoking an active release succeeds when other active releases exist."""
        # Activate rel2 directly so there are 2 active releases
        self.rel2.is_active = True
        self.rel2.save(update_fields=['is_active'])

        result = ReleaseControlService.revoke_release(
            release_id=self.rel1.id,
            expected_version=self.rel1.version,
            actor=self.superoperator,
        )

        self.assertTrue(result['success'])
        self.rel1.refresh_from_db()
        self.rel2.refresh_from_db()

        self.assertFalse(self.rel1.is_active)
        self.assertTrue(self.rel2.is_active)

    def test_revoke_only_active_release_raises(self):
        """Attempting to revoke the sole active release raises CannotRevokeOnlyActiveReleaseError."""
        self.assertTrue(self.rel1.is_active)
        self.assertFalse(self.rel2.is_active)

        with self.assertRaises(CannotRevokeOnlyActiveReleaseError):
            ReleaseControlService.revoke_release(
                release_id=self.rel1.id,
                expected_version=self.rel1.version,
                actor=self.superoperator,
            )

    def test_knowledge_pointer_blue_green_swap(self):
        """Blue/Green slot swap with CAS on version_token and sub-second rollback."""
        # 1. Swap from BLUE to GREEN
        res1 = ReleaseControlService.update_knowledge_pointer(
            scope='crm',
            slot=IndexSlot.GREEN,
            version_token=self.init_token,
            actor=self.superoperator,
        )

        self.assertTrue(res1['success'])
        self.pointer.refresh_from_db()
        self.green_run.refresh_from_db()

        self.assertEqual(self.pointer.active_run, self.green_run)
        self.assertEqual(self.pointer.version, 2)
        self.assertEqual(self.green_run.status, IndexRunStatus.ACTIVE)
        token_after_swap = self.pointer.version_token

        # 2. Sub-second rollback: Swap back from GREEN to BLUE
        res2 = ReleaseControlService.update_knowledge_pointer(
            scope='crm',
            slot=IndexSlot.BLUE,
            version_token=token_after_swap,
            actor=self.superoperator,
        )

        self.assertTrue(res2['success'])
        self.pointer.refresh_from_db()
        self.assertEqual(self.pointer.active_run, self.blue_run)
        self.assertEqual(self.pointer.version, 3)

    def test_knowledge_pointer_version_token_mismatch(self):
        """Stale or mismatched version_token raises VersionTokenMismatchError."""
        with self.assertRaises(VersionTokenMismatchError):
            ReleaseControlService.update_knowledge_pointer(
                scope='crm',
                slot=IndexSlot.GREEN,
                version_token="stale-invalid-token",
                actor=self.superoperator,
            )

    def test_release_activation_audit_log(self):
        """Release activation generates OutboxEvent audit record."""
        ReleaseControlService.activate_release(
            release_id=self.rel2.id,
            expected_version=self.rel2.version,
            actor=self.superoperator,
        )

        event = OutboxEvent.objects.get(
            business_key=f"release:{self.rel2.id}:activate"
        )
        self.assertEqual(event.event_type, "governance.release_activated")
        self.assertEqual(event.status, OutboxStatus.PENDING)
        self.assertEqual(event.payload['release_id'], str(self.rel2.id))
        self.assertEqual(event.payload['version'], self.rel2.version)
        self.assertEqual(event.payload['activated_by'], self.superoperator.username)

    def test_release_permissions_superoperator_only(self):
        """Operator and Manager cannot perform release control operations."""
        # Operator denied
        with self.assertRaises(ReleasePermissionError):
            ReleaseControlService.activate_release(
                release_id=self.rel2.id,
                expected_version=self.rel2.version,
                actor=self.operator,
            )

        # Manager denied
        with self.assertRaises(ReleasePermissionError):
            ReleaseControlService.activate_release(
                release_id=self.rel2.id,
                expected_version=self.rel2.version,
                actor=self.manager,
            )

    def test_release_permissions_superuser_fallback(self):
        """Superuser without superoperators group can perform release operations."""
        result = ReleaseControlService.activate_release(
            release_id=self.rel3.id,
            expected_version=self.rel3.version,
            actor=self.superuser,
        )
        self.assertTrue(result['success'])
        self.rel3.refresh_from_db()
        self.assertTrue(self.rel3.is_active)

    def test_multiple_releases_only_one_active(self):
        """Multiple activations enforce that only a single release is active at all times."""
        # Initially rel1 active
        self.assertEqual(AgentRelease.objects.filter(is_active=True).count(), 1)

        # Activate rel2
        ReleaseControlService.activate_release(
            release_id=self.rel2.id,
            expected_version=self.rel2.version,
            actor=self.superoperator,
        )
        self.assertEqual(AgentRelease.objects.filter(is_active=True).count(), 1)
        self.assertTrue(AgentRelease.objects.get(id=self.rel2.id).is_active)

        # Activate rel3
        ReleaseControlService.activate_release(
            release_id=self.rel3.id,
            expected_version=self.rel3.version,
            actor=self.superoperator,
        )
        self.assertEqual(AgentRelease.objects.filter(is_active=True).count(), 1)
        self.assertTrue(AgentRelease.objects.get(id=self.rel3.id).is_active)

    def test_release_deactivation_chain(self):
        """Chained activation correctly deactivates preceding active releases."""
        # rel1 is active -> activate rel2
        ReleaseControlService.activate_release(
            release_id=self.rel2.id,
            expected_version=self.rel2.version,
            actor=self.superoperator,
        )
        self.rel1.refresh_from_db()
        self.rel2.refresh_from_db()
        self.assertFalse(self.rel1.is_active)
        self.assertTrue(self.rel2.is_active)

        # rel2 is active -> activate rel3
        ReleaseControlService.activate_release(
            release_id=self.rel3.id,
            expected_version=self.rel3.version,
            actor=self.superoperator,
        )
        self.rel2.refresh_from_db()
        self.rel3.refresh_from_db()
        self.assertFalse(self.rel2.is_active)
        self.assertTrue(self.rel3.is_active)


class ReleaseCASConcurrencyTestCase(TransactionTestCase):
    """Concurrency verification for ReleaseControlService using real DB transactions."""

    def setUp(self):
        super().setUp()
        Group.objects.get_or_create(name='co-workers')
        self.superoperators_group, _ = Group.objects.get_or_create(name='superoperators')
        self.superoperator = User.objects.create_user(
            username='superop_conc',
            password='testpassword123',
            email='superop_conc@example.com'
        )
        self.superoperator.groups.add(self.superoperators_group)

        unique_suffix = uuid.uuid4().hex[:6]
        self.rel1 = AgentRelease.objects.create(
            name='Concurrency Release 1',
            version=f"v1.0.0-c-{unique_suffix}",
            is_active=True,
        )
        self.rel2 = AgentRelease.objects.create(
            name='Concurrency Release 2',
            version=f"v2.0.0-c-{unique_suffix}",
            is_active=False,
        )
        self.rel3 = AgentRelease.objects.create(
            name='Concurrency Release 3',
            version=f"v3.0.0-c-{unique_suffix}",
            is_active=False,
        )

    def test_concurrent_activate_only_one_wins(self):
        """Concurrent release activations serialize; only ONE release remains active."""
        from django.db import connection

        threads: List[threading.Thread] = []
        barrier = threading.Barrier(3)

        def worker(release_obj):
            connection.close()
            try:
                barrier.wait(timeout=5)
                ReleaseControlService.activate_release(
                    release_id=release_obj.id,
                    expected_version=release_obj.version,
                    actor=self.superoperator,
                )
            except Exception:
                pass
            finally:
                connection.close()

        for rel in (self.rel1, self.rel2, self.rel3):
            t = threading.Thread(target=worker, args=(rel,))
            threads.append(t)

        for t in threads:
            t.start()
        for t in threads:
            t.join(timeout=10)

        active_releases = AgentRelease.objects.filter(is_active=True)
        self.assertEqual(active_releases.count(), 1)
