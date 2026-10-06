"""
tests/phase07_baseline/test_knowledge_state.py

Phase 07 Baseline Characterisation Suite: Knowledge Subsystem State.
Captures verbatim Phase 06 baseline behavior before Phase 07 GraphRAG-lite modifications:
1. KnowledgeIndexRun schema, field constraints, defaults, and choices.
2. KnowledgeActivePointer schema, optimistic lock token, sequential version, and PROTECT cascade.
3. Compare-And-Swap (CAS) atomic swap mechanism and rollback via ReleaseControlService.
"""

import uuid
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.db.models import ProtectedError
from django.test import TestCase

from agent_runtime.models import (
    IndexRunStatus,
    IndexSlot,
    KnowledgeActivePointer,
    KnowledgeIndexRun,
    OutboxEvent,
)
from agent_runtime.services.release_control import (
    KnowledgePointerNotFoundError,
    KnowledgeRunNotFoundError,
    ReleaseControlService,
    ReleasePermissionError,
    VersionTokenMismatchError,
)
from tests.phase07_baseline.conftest import (
    create_baseline_groups,
    create_baseline_users,
    create_sample_index_run_and_pointer,
)

User = get_user_model()


class TestPhase07KnowledgeStateBaseline(TestCase):
    """
    Verifies baseline state of KnowledgeIndexRun, KnowledgeActivePointer,
    and the ReleaseControlService CAS pointer swap mechanism.
    """

    def setUp(self):
        self.groups = create_baseline_groups()
        self.users = create_baseline_users(groups=self.groups)
        self.admin = self.users['admin']
        self.superoperator = self.users['superoperator']
        self.operator = self.users['operator']

    def test_knowledge_index_run_fields_and_defaults(self):
        """
        Verify KnowledgeIndexRun fields: id, slot, model_name, dimensions,
        status, manifest, validation_evidence, created_at, completed_at.
        """
        field_names = {f.name for f in KnowledgeIndexRun._meta.get_fields()}
        expected_fields = {
            'id',
            'slot',
            'model_name',
            'dimensions',
            'status',
            'manifest',
            'validation_evidence',
            'created_at',
            'completed_at',
            'active_pointers',  # reverse relation
        }
        self.assertTrue(expected_fields.issubset(field_names))

        # Check default values on fresh instance
        run = KnowledgeIndexRun.objects.create()
        self.assertIsInstance(run.id, uuid.UUID)
        self.assertEqual(run.slot, IndexSlot.BLUE)
        self.assertEqual(run.model_name, "text-embedding-004")
        self.assertEqual(run.dimensions, 768)
        self.assertEqual(run.status, IndexRunStatus.BUILDING)
        self.assertEqual(run.manifest, {})
        self.assertEqual(run.validation_evidence, {})
        self.assertIsNotNone(run.created_at)
        self.assertIsNone(run.completed_at)

        # Verify choices
        self.assertEqual(set(IndexSlot.values), {'BLUE', 'GREEN'})
        self.assertEqual(
            set(IndexRunStatus.values),
            {'BUILDING', 'VALIDATING', 'ACTIVE', 'RETIRED', 'FAILED', 'ROLLBACK'}
        )

        # Verify string representation
        expected_str = f"KnowledgeIndexRun {run.id} [BLUE] - BUILDING"
        self.assertEqual(str(run), expected_str)

    def test_knowledge_active_pointer_fields_and_defaults(self):
        """
        Verify KnowledgeActivePointer fields: scope (PK), active_run (FK),
        version_token (CAS token), version (integer), updated_at.
        """
        field_names = {f.name for f in KnowledgeActivePointer._meta.get_fields()}
        expected_fields = {'scope', 'active_run', 'version_token', 'version', 'updated_at'}
        self.assertTrue(expected_fields.issubset(field_names))

        run, pointer = create_sample_index_run_and_pointer(scope="global", slot=IndexSlot.BLUE)

        self.assertEqual(pointer.scope, "global")
        self.assertEqual(pointer.active_run_id, run.id)
        self.assertEqual(pointer.version, 1)
        self.assertTrue(bool(pointer.version_token))
        self.assertIsNotNone(pointer.updated_at)

        # Verify string representation
        expected_str = f"KnowledgeActivePointer [global] -> {run.id} (v1)"
        self.assertEqual(str(pointer), expected_str)

    def test_knowledge_active_pointer_protect_on_delete(self):
        """
        Active run referenced by KnowledgeActivePointer cannot be deleted (on_delete=models.PROTECT).
        """
        run, pointer = create_sample_index_run_and_pointer(scope="protected_test")
        with self.assertRaises(ProtectedError):
            run.delete()

    def test_cas_mechanism_success_blue_to_green_swap(self):
        """
        Verify CAS mechanism: atomic swap from BLUE to GREEN increments version,
        replaces version_token, marks target run ACTIVE, and records OutboxEvent.
        """
        blue_run = KnowledgeIndexRun.objects.create(
            slot=IndexSlot.BLUE,
            status=IndexRunStatus.ACTIVE,
        )
        green_run = KnowledgeIndexRun.objects.create(
            slot=IndexSlot.GREEN,
            status=IndexRunStatus.VALIDATING,
        )
        pointer = KnowledgeActivePointer.objects.create(
            scope="global",
            active_run=blue_run,
            version_token="initial_token_12345",
            version=1,
        )

        initial_token = pointer.version_token

        # Perform atomic CAS swap to GREEN using superoperator actor
        result = ReleaseControlService.update_knowledge_pointer(
            scope="global",
            slot=IndexSlot.GREEN,
            version_token=initial_token,
            target_run_id=green_run.id,
            actor=self.superoperator,
        )

        self.assertTrue(result['success'])
        self.assertEqual(result['scope'], 'global')
        self.assertEqual(result['slot'], IndexSlot.GREEN)
        self.assertEqual(result['previous_run_id'], str(blue_run.id))
        self.assertEqual(result['active_run_id'], str(green_run.id))
        self.assertEqual(result['version'], 2)
        self.assertNotEqual(result['version_token'], initial_token)
        self.assertEqual(result['updated_by'], self.superoperator.username)

        # Verify DB persistence
        pointer.refresh_from_db()
        self.assertEqual(pointer.active_run_id, green_run.id)
        self.assertEqual(pointer.version, 2)
        self.assertEqual(pointer.version_token, result['version_token'])

        green_run.refresh_from_db()
        self.assertEqual(green_run.status, IndexRunStatus.ACTIVE)

        # Verify Outbox event created for governance audit
        outbox_event = OutboxEvent.objects.get(event_id=result['outbox_event_id'])
        self.assertEqual(outbox_event.event_type, "governance.knowledge_pointer_updated")
        self.assertEqual(outbox_event.payload['scope'], "global")
        self.assertEqual(outbox_event.payload['slot'], IndexSlot.GREEN)
        self.assertEqual(outbox_event.payload['version'], 2)

    def test_cas_mechanism_version_token_mismatch(self):
        """
        CAS update fails with VersionTokenMismatchError when an outdated or wrong token is provided.
        """
        run, pointer = create_sample_index_run_and_pointer(scope="cas_mismatch_scope")
        stale_token = "stale_token_abc123"

        with self.assertRaises(VersionTokenMismatchError):
            ReleaseControlService.update_knowledge_pointer(
                scope="cas_mismatch_scope",
                slot=IndexSlot.GREEN,
                version_token=stale_token,
                actor=self.admin,
            )

        # Pointer must remain untouched
        pointer.refresh_from_db()
        self.assertEqual(pointer.version, 1)
        self.assertEqual(pointer.active_run_id, run.id)

    def test_cas_mechanism_scope_not_found(self):
        """
        CAS update fails with KnowledgePointerNotFoundError if scope does not exist.
        """
        with self.assertRaises(KnowledgePointerNotFoundError):
            ReleaseControlService.update_knowledge_pointer(
                scope="non_existent_scope",
                slot=IndexSlot.GREEN,
                version_token="dummy_token",
                actor=self.admin,
            )

    def test_cas_mechanism_permission_enforcement(self):
        """
        CAS update fails with ReleasePermissionError if actor lacks Superoperator or Superuser role.
        """
        run, pointer = create_sample_index_run_and_pointer(scope="perm_check_scope")

        # Standard operator cannot update knowledge pointer
        with self.assertRaises(ReleasePermissionError) as ctx:
            ReleaseControlService.update_knowledge_pointer(
                scope="perm_check_scope",
                slot=IndexSlot.GREEN,
                version_token=pointer.version_token,
                actor=self.operator,
            )
        self.assertEqual(ctx.exception.reason_code, "NOT_SUPEROPERATOR")

        # Unauthenticated / None actor is rejected
        with self.assertRaises(ReleasePermissionError) as ctx:
            ReleaseControlService.update_knowledge_pointer(
                scope="perm_check_scope",
                slot=IndexSlot.GREEN,
                version_token=pointer.version_token,
                actor=None,
            )
        self.assertEqual(ctx.exception.reason_code, "UNAUTHENTICATED_ACTOR")

    def test_cas_mechanism_target_run_validation(self):
        """
        Validates target_run_id existence and slot matching.
        """
        blue_run, pointer = create_sample_index_run_and_pointer(scope="target_val_scope")

        # 1. Non-existent target_run_id
        non_existent_id = uuid.uuid4()
        with self.assertRaises(KnowledgeRunNotFoundError):
            ReleaseControlService.update_knowledge_pointer(
                scope="target_val_scope",
                slot=IndexSlot.GREEN,
                version_token=pointer.version_token,
                target_run_id=non_existent_id,
                actor=self.admin,
            )

        # 2. Slot mismatch: target run is BLUE, but requested slot is GREEN
        with self.assertRaises(ValueError) as ctx:
            ReleaseControlService.update_knowledge_pointer(
                scope="target_val_scope",
                slot=IndexSlot.GREEN,
                version_token=pointer.version_token,
                target_run_id=blue_run.id,
                actor=self.admin,
            )
        self.assertIn("does not match requested slot", str(ctx.exception))

    def test_cas_mechanism_blue_green_rollback(self):
        """
        Verifies sub-second rollback:
        Swap BLUE -> GREEN, then Rollback GREEN -> BLUE with CAS checks.
        """
        run_blue = KnowledgeIndexRun.objects.create(slot=IndexSlot.BLUE, status=IndexRunStatus.ACTIVE)
        run_green = KnowledgeIndexRun.objects.create(slot=IndexSlot.GREEN, status=IndexRunStatus.VALIDATING)

        pointer = KnowledgeActivePointer.objects.create(
            scope="rollback_scope",
            active_run=run_blue,
            version_token="token_v1",
            version=1,
        )

        # Forward swap: BLUE (v1) -> GREEN (v2)
        res1 = ReleaseControlService.update_knowledge_pointer(
            scope="rollback_scope",
            slot=IndexSlot.GREEN,
            version_token=pointer.version_token,
            target_run_id=run_green.id,
            actor=self.admin,
        )
        self.assertEqual(res1['version'], 2)
        self.assertEqual(res1['active_run_id'], str(run_green.id))

        # Rollback swap: GREEN (v2) -> BLUE (v3) using new version_token
        res2 = ReleaseControlService.update_knowledge_pointer(
            scope="rollback_scope",
            slot=IndexSlot.BLUE,
            version_token=res1['version_token'],
            target_run_id=run_blue.id,
            actor=self.admin,
        )
        self.assertEqual(res2['version'], 3)
        self.assertEqual(res2['active_run_id'], str(run_blue.id))

        pointer.refresh_from_db()
        self.assertEqual(pointer.active_run_id, run_blue.id)
        self.assertEqual(pointer.version, 3)
